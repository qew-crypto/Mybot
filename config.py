import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()]
NFT_RECEIVER = os.getenv("NFT_RECEIVER_USERNAME", "VoxManagerNFT")
BUYBACK_PERCENT = float(os.getenv("BUYBACK_PERCENT", "0.85"))
TON_TO_RUB = float(os.getenv("TON_TO_RUB", "450"))
GETGEMS_API_URL = os.getenv("GETGEMS_API_URL", "https://api.getgems.io/graphql")
CHECK_INTERVAL_SEC = int(os.getenv("CHECK_INTERVAL_SEC", "10"))
MAX_CHECK_ATTEMPTS = int(os.getenv("MAX_CHECK_ATTEMPTS", "60"))
