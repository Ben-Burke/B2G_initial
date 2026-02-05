import os
from pathlib import Path
from dotenv import load_dotenv

# Load the .env file
load_dotenv()

class Config:
    """B2G System Configuration"""
    CLIENT_ID = os.getenv("B2G_CLIENT_ID")
    ORG_ID = os.getenv("B2G_ORG_ID")
    BASE_URL = os.getenv("B2G_BASE_URL")
    
    # Resolve the path to ensure it exists
    KEY_PATH = Path(os.getenv("B2G_PRIVATE_KEY_PATH", "")).expanduser()

    @classmethod
    def validate(cls):
        """Basic sanity check before starting cron jobs"""
        if not cls.KEY_PATH.exists():
            raise FileNotFoundError(f"FATAL: Private key not found at {cls.KEY_PATH}")
        if not cls.CLIENT_ID:
            raise ValueError("FATAL: B2G_CLIENT_ID is not set.")
        print(f"[*] Config Loaded: Targeting {cls.BASE_URL}")

# Initialize for use in other scripts
config = Config()