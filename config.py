import os
from dotenv import load_dotenv

load_dotenv()

# =====================
# TELEGRAM
# =====================
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# =====================
# SETTINGS
# =====================
SYMBOL = "BTC/USDT"
TIMEFRAME = "1m"
FETCH_INTERVAL = 10  # seconds

SIMULATION_MODE = True