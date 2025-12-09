import random
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class Scheduler:
    def __init__(self, min_logins=3, max_logins=4):
        self.min_logins = min_logins
        self.max_logins = max_logins

    def generate_schedule_for_7_days(self, start_time=None):
        """
        Generates a list of random login times for a 7-day window.
        """
        if start_time is None:
            start_time = datetime.utcnow()

        # Step 1: Choose N in {min, max}
        # Using random.randint is inclusive, so randint(3, 4) gives 3 or 4.
        n_logins = random.randint(self.min_logins, self.max_logins)
        
        logger.info(f"Scheduling {n_logins} logins for the next 7 days starting {start_time}")

        # Step 2: Create N random offsets (in seconds) over 7 days
        seven_days_seconds = 7 * 24 * 60 * 60
        # We avoid the very first second and very last second to be safe
        offsets = [random.uniform(60, seven_days_seconds - 60) for _ in range(n_logins)]

        # Step 3: Build datetimes and sort
        times = sorted([start_time + timedelta(seconds=o) for o in offsets])
        
        return times

    def get_next_window_start(self, last_schedule_times, window_start_time):
        """
        Determines when the next 7-day window should start.
        Strategy: strict 7-day windows to ensure distribution requirements are met over long term.
        """
        return window_start_time + timedelta(days=7)
