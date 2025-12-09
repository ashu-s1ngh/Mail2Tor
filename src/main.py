import os
import sys
import time
import logging
from datetime import datetime, timedelta

from config_loader import ConfigLoader
from state_store import StateStore
from scheduler import Scheduler
from tor_client import TorClient
from onion_checker import OnionChecker
from mail_client import MailClient

# Ensure logs directory exists
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s %(name)s %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "app.log")),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("main")

def main():
    logger.info("Starting Mail2Tor Monitor...")

    # 1. Load Config
    try:
        config_loader = ConfigLoader()
        tor_config = config_loader.get_tor_config()
        mail_config = config_loader.get_mail_config()
        accounts = config_loader.get_accounts()
        sched_config = config_loader.get_scheduler_config()
    except Exception as e:
        logger.critical(f"Initialization failed: {e}")
        return

    # 2. Initialize Components
    state_store = StateStore()
    scheduler = Scheduler(
        min_logins=sched_config.get('min_logins_per_7_days', 3),
        max_logins=sched_config.get('max_logins_per_7_days', 4)
    )
    
    # 3. Schedule Initialization
    # Check if we need to generate schedules for accounts
    for account in accounts:
        username = account['username']
        pending = state_store.get_pending_schedule()
        user_pending = [p for p in pending if p[1] == username]
        
        if not user_pending:
            logger.info(f"No pending schedule for {username}. Generating new schedule.")
            # TODO: Logic to determine start time based on last window could be more complex
            # For now, we start a new 7-day window from NOW if empty
            new_times = scheduler.generate_schedule_for_7_days(datetime.utcnow())
            for t in new_times:
                state_store.add_scheduled_event(username, t)

    # 4. Main Loop
    onion_check_interval = 3600 # 1 hour
    last_onion_check = 0
    
    tor_client = TorClient(
        socks_host=tor_config.get('socks_host', '127.0.0.1'),
        socks_port=tor_config.get('socks_port', 9050)
    )
    
    # We keep the driver alive or restart it? 
    # Requirement says "Maintains the Mail2Tor onion URL as part of a general onion URL checker"
    # and "Runs scheduled logins". 
    # We can instantiate the driver once, or per task. Per task is safer for long-running stability.
    # But for onion checking we might want a persistent one or just spin up.
    # Let's spin up a driver for the active tasks to avoid memory leaks over 24/7 run.

    while True:
        try:
            now = datetime.utcnow()
            
            # A. Check Schedule
            pending = state_store.get_pending_schedule()
            
            if pending:
                next_event = pending[0] # (id, username, scheduled_at)
                event_id, username, scheduled_at_str = next_event
                
                # Parse sqlite timestamp
                if isinstance(scheduled_at_str, str):
                    scheduled_at = datetime.fromisoformat(scheduled_at_str)
                else:
                    scheduled_at = scheduled_at_str

                time_diff = (scheduled_at - now).total_seconds()
                
                if time_diff <= 0:
                    # EXECUTE LOGIN
                    logger.info(f"Executing scheduled login for {username}")
                    
                    account = next(a for a in accounts if a['username'] == username)
                    
                    try:
                        driver = tor_client.get_driver()
                        mail_client = MailClient(driver, state_store)
                        mail_client.perform_login_and_checks(account, mail_config.get('onion_url'))
                        driver.quit()
                        
                        state_store.mark_schedule_executed(event_id)
                        
                        # Check if this was the last event, if so, generate next batch?
                        # Actually, we can just check if pending is empty for this user next loop.
                        
                    except Exception as e:
                        logger.error(f"Login failed: {e}")
                        if 'driver' in locals():
                            try: driver.quit()
                            except: pass
                        # Retry logic could go here, or just mark executed to avoid infinite loop
                        # For now, we mark executed so we don't get stuck
                        state_store.mark_schedule_executed(event_id)

                else:
                    logger.info(f"Next login for {username} in {time_diff:.2f} seconds.")
                    # We don't sleep the whole time, we loop to allow onion checks
            else:
                logger.info("No pending schedules. Checking if regeneration needed...")
                for account in accounts:
                    username = account['username']
                    # If no pending, generate new
                    # In a real app, we'd check the 'end' of the last window.
                    # Simplified: if empty, generate from now.
                    new_times = scheduler.generate_schedule_for_7_days(datetime.utcnow())
                    for t in new_times:
                        state_store.add_scheduled_event(username, t)
            
            # B. Periodic Onion Checks
            if time.time() - last_onion_check > onion_check_interval:
                logger.info("Running periodic onion checks...")
                try:
                    driver = tor_client.get_driver()
                    checker = OnionChecker(state_store)
                    
                    # Check Mail2Tor
                    checker.check_onion_url_active(driver, mail_config.get('onion_url'))
                    
                    # Check others
                    for url in config_loader.get_onion_candidates():
                        checker.check_onion_url_active(driver, url)
                        
                    driver.quit()
                    last_onion_check = time.time()
                except Exception as e:
                    logger.error(f"Onion check failed: {e}")
                    if 'driver' in locals():
                        try: driver.quit()
                        except: pass

            # Sleep briefly to prevent CPU spin
            time.sleep(60) 

        except KeyboardInterrupt:
            logger.info("Stopping...")
            break
        except Exception as e:
            logger.error(f"Unexpected error in main loop: {e}")
            time.sleep(60)

if __name__ == "__main__":
    main()
