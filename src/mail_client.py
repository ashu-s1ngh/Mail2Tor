import os
import time
import logging
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

logger = logging.getLogger(__name__)

class MailClient:
    def __init__(self, driver, state_store, screenshots_dir="screenshots"):
        self.driver = driver
        self.state_store = state_store
        self.screenshots_dir = screenshots_dir

    def _save_screenshot(self, username, context_label):
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"{username}_{context_label}_{timestamp}.png"
        filepath = os.path.join(self.screenshots_dir, username, filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        try:
            self.driver.save_screenshot(filepath)
            logger.info(f"Screenshot saved: {filepath}")
            self.state_store.log_screenshot(username, filepath, context_label)
        except Exception as e:
            logger.error(f"Failed to save screenshot: {e}")

    def perform_login_and_checks(self, account, mail2tor_url):
        username = account['username']
        password = account['password']
        
        logger.info(f"Starting login sequence for {username}")
        
        try:
            # 1. Navigate to Login with Retry Logic
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    logger.info(f"Navigating to {mail2tor_url} (Attempt {attempt+1}/{max_retries})")
                    self.driver.get(mail2tor_url)
                    
                    # Check for common browser error pages title
                    if "Problem loading page" in self.driver.title or "Unable to connect" in self.driver.title:
                        raise Exception("Browser showed error page")
                        
                    break # Success
                except Exception as e:
                    logger.warning(f"Connection attempt {attempt+1} failed: {e}")
                    if attempt < max_retries - 1:
                        time.sleep(10) # Wait 10s before retrying
                    else:
                        raise Exception(f"Failed to connect after {max_retries} attempts")
            
            # Wait for login form
            wait = WebDriverWait(self.driver, 60)
            
            logger.info("Looking for username field...")
            user_field = wait.until(EC.presence_of_element_located((By.NAME, "login_username"))) 
            
            logger.info("Looking for password field...")
            pass_field = self.driver.find_element(By.NAME, "secretkey")
            
            user_field.clear()
            user_field.send_keys(username)
            pass_field.clear()
            pass_field.send_keys(password)
            
            # Submit
            logger.info("Submitting login form...")
            pass_field.submit() 
            
            # Wait for Inbox
            # The interface uses FRAMES. We need to switch to the main frame.
            # Usually in a 2-column layout, index 0 is nav, index 1 is content.
            try:
                logger.info("Attempting to switch to content frame (index 1)...")
                wait.until(EC.frame_to_be_available_and_switch_to_it(1))
            except:
                logger.warning("Could not switch to frame 1, trying 'right'...")
                try:
                    self.driver.switch_to.default_content()
                    wait.until(EC.frame_to_be_available_and_switch_to_it("right"))
                except:
                    logger.warning("Could not switch to frame 'right', staying in default context.")

            logger.info("Waiting for Inbox (targetMailbox)...")
            wait.until(EC.presence_of_element_located((By.NAME, "targetMailbox"))) 
            
            logger.info(f"Login successful for {username}")
            self._save_screenshot(username, "login_success_inbox")
            
            # 2. Check Inbox
            self._check_folder(username, "inbox")
            
            # 3. Check Sent
            # Navigate to Sent folder
            try:
                # "Sent" link is in the navigation frame (left). 
                # We are currently in the content frame (right).
                logger.info("Switching to navigation frame to find 'Sent' link...")
                self.driver.switch_to.default_content()
                
                # Assuming Nav is frame 0 or just in default context if frameset
                # If it's a frame, we might need to switch to it explicitly if default_content isn't enough
                # But usually default_content gets us to the frameset parent, and we can find the link if it's there?
                # Actually, if it's a frame, we need to switch to THAT frame.
                # Let's try switching to frame 0 (Nav)
                try:
                    wait.until(EC.frame_to_be_available_and_switch_to_it(0))
                except:
                    logger.warning("Could not switch to frame 0 (Nav), trying default content...")
                    self.driver.switch_to.default_content()

                sent_link = self.driver.find_element(By.LINK_TEXT, "Sent")
                sent_link.click()
                
                # Now switch BACK to content frame to read the list
                logger.info("Switching back to content frame to read Sent messages...")
                self.driver.switch_to.default_content()
                wait.until(EC.frame_to_be_available_and_switch_to_it(1))
                
                wait.until(EC.presence_of_element_located((By.NAME, "targetMailbox")))
                self._check_folder(username, "sent")
            except Exception as e:
                logger.warning(f"Could not navigate to Sent folder: {e}")

            # 4. Logout
            try:
                # Based on screenshot: "Sign Out" is the link text in top right
                logout_link = self.driver.find_element(By.LINK_TEXT, "Sign Out")
                logout_link.click()
                
                # Just wait a moment for the request to fire. 
                # We don't strictly need to verify the text because driver.quit() will close the session.
                # This avoids issues if the success message is inside a frame.
                time.sleep(3)
                logger.info(f"Logged out {username}")
            except Exception as e:
                logger.warning(f"Logout failed: {e}")

            # Update last login time
            self.state_store.update_last_login(username, datetime.utcnow())

        except Exception as e:
            logger.error(f"Error during mail session for {username}: {e}")
            self._save_screenshot(username, "error_session")
            with open("last_error.txt", "w") as f:
                f.write(str(e))
            raise

    def _check_folder(self, username, folder_name):
        logger.info(f"Checking {folder_name} for {username}")
        
        # Extract current messages
        current_messages = set()
        
        try:
            # Based on screenshot: Messages have a checkbox with id="msgN" (e.g., msg1)
            # We can find all inputs where id starts with 'msg'
            message_checkboxes = self.driver.find_elements(By.CSS_SELECTOR, "input[id^='msg']")
            
            for checkbox in message_checkboxes:
                # The value seems to be an ID like "1"
                msg_id = checkbox.get_attribute("value")
                if msg_id:
                    current_messages.add(f"{folder_name}_{msg_id}")
                    
            # Fallback: If no checkboxes found, maybe check for rows if structure differs
            if not current_messages:
                 # Try finding rows in the main table if checkboxes aren't picked up
                 rows = self.driver.find_elements(By.XPATH, "//tr[td/input[contains(@id, 'msg')]]")
                 for i, row in enumerate(rows):
                     current_messages.add(f"{folder_name}_row_{i}")

        except Exception as e:
            logger.warning(f"Failed to parse message list in {folder_name}: {e}")
            return

        # Compare with known
        known_messages = self.state_store.get_known_messages(username)
        new_messages = current_messages - known_messages
        
        if new_messages:
            logger.info(f"Found {len(new_messages)} new messages in {folder_name}")
            self._save_screenshot(username, f"new_{folder_name}")
            
            # Update state
            updated_known = known_messages.union(new_messages)
            self.state_store.update_known_messages(username, updated_known)
        else:
            logger.info(f"No new messages in {folder_name}")
