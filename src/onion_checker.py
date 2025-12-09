import logging
from selenium.common.exceptions import WebDriverException

logger = logging.getLogger(__name__)

class OnionChecker:
    def __init__(self, state_store):
        self.state_store = state_store

    def check_onion_url_active(self, driver, url):
        """
        Returns 1 if the onion link is reachable and responsive,
        0 if the link fails or times out.
        """
        logger.info(f"Checking connectivity for {url}")
        try:
            driver.set_page_load_timeout(60) # 60 seconds timeout for Tor
            driver.get(url)
            
            # Basic check: if title exists, we assume some success.
            # Can be refined to check for specific HTTP status codes if available via JS or proxy logs,
            # but Selenium mostly relies on DOM.
            if driver.title:
                logger.info(f"URL {url} is active. Title: {driver.title}")
                self.state_store.update_onion_status(url, True)
                return 1
            else:
                logger.warning(f"URL {url} loaded but has no title.")
                self.state_store.update_onion_status(url, True) # Still technically active
                return 1
                
        except WebDriverException as e:
            logger.warning(f"URL {url} failed to load: {e}")
            self.state_store.update_onion_status(url, False)
            return 0
        except Exception as e:
            logger.error(f"Unexpected error checking {url}: {e}")
            self.state_store.update_onion_status(url, False)
            return 0
