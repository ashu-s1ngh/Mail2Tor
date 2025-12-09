from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
import logging
import os

logger = logging.getLogger(__name__)

class TorClient:
    def __init__(self, socks_host="127.0.0.1", socks_port=9050, headless=False):
        self.socks_host = socks_host
        self.socks_port = socks_port
        self.headless = headless

    def get_driver(self):
        """
        Configures and returns a Firefox WebDriver instance routed through Tor.
        """
        options = Options()
        
        # Network Proxy Settings for Tor (SOCKS5)
        options.set_preference("network.proxy.type", 1)
        options.set_preference("network.proxy.socks", self.socks_host)
        options.set_preference("network.proxy.socks_port", self.socks_port)
        options.set_preference("network.proxy.socks_version", 5)
        
        # DNS over SOCKS (Critical for onion resolution)
        options.set_preference("network.proxy.socks_remote_dns", True)
        
        # Privacy / Anti-fingerprinting
        options.set_preference("privacy.resistFingerprinting", True)

        if self.headless:
            options.add_argument("--headless")

        try:
            # Assuming geckodriver is in PATH. If not, Service needs executable_path.
            service = Service() 
            driver = webdriver.Firefox(service=service, options=options)
            
            # Set timeouts for slow Tor connections
            driver.set_page_load_timeout(180)
            driver.set_script_timeout(180)
            
            logger.info("Tor-enabled WebDriver initialized successfully.")
            return driver
        except Exception as e:
            logger.error(f"Failed to initialize WebDriver: {e}")
            raise
