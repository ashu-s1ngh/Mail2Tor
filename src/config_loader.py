import os
import yaml
import logging

logger = logging.getLogger(__name__)

class ConfigLoader:
    def __init__(self, config_path="config/config.yaml"):
        self.config_path = config_path
        self.config = self._load_config()

    def _load_config(self):
        if not os.path.exists(self.config_path):
            logger.error(f"Config file not found at {self.config_path}")
            raise FileNotFoundError(f"Config file not found at {self.config_path}")

        with open(self.config_path, 'r') as f:
            try:
                config = yaml.safe_load(f)
                return config
            except yaml.YAMLError as e:
                logger.error(f"Error parsing config file: {e}")
                raise

    def get_tor_config(self):
        return self.config.get('tor', {})

    def get_mail_config(self):
        return self.config.get('mail_service', {})

    def get_accounts(self):
        # In a real scenario, passwords might be decrypted here or fetched from env vars
        accounts = self.config.get('accounts', [])
        for account in accounts:
            # Check for env var overrides for passwords
            env_pass_key = f"MAIL2TOR_PASS_{account.get('username', '').upper()}"
            if env_pass_key in os.environ:
                account['password'] = os.environ[env_pass_key]
        return accounts

    def get_scheduler_config(self):
        return self.config.get('scheduling', {})

    def get_onion_candidates(self):
        return self.config.get('onion_url_candidates', [])
