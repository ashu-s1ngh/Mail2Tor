import logging
import sys
import os
import time

# Ensure imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config_loader import ConfigLoader
from state_store import StateStore
from tor_client import TorClient
from mail_client import MailClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s %(name)s %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/force_run.log", mode='w')
    ]
)
logger = logging.getLogger("force_run")

def force_run():
    logger.info("Starting FORCE RUN...")

    # 1. Load Config
    config_loader = ConfigLoader(config_path="config/config.yaml")
    tor_config = config_loader.get_tor_config()
    mail_config = config_loader.get_mail_config()
    accounts = config_loader.get_accounts()

    if not accounts:
        logger.error("No accounts found in config!")
        return

    # 2. Initialize
    state_store = StateStore()
    tor_client = TorClient(
        socks_host=tor_config.get('socks_host', '127.0.0.1'),
        socks_port=tor_config.get('socks_port', 9050),
        headless=False # Browser will be visible
    )

    # 3. Run for FIRST account only
    account = accounts[0]
    username = account['username']
    logger.info(f"Forcing run for account: {username}")

    try:
        driver = tor_client.get_driver()
        mail_client = MailClient(driver, state_store)
        
        mail_client.perform_login_and_checks(account, mail_config.get('onion_url'))
        
        logger.info("Force run completed successfully.")
        logger.info("Keeping browser open for 30 seconds so you can see it...")
        time.sleep(30)
        driver.quit()
    except Exception as e:
        logger.error(f"Force run failed: {e}")
        if 'driver' in locals():
            try: driver.quit()
            except: pass

if __name__ == "__main__":
    force_run()
