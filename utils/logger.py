import logging
import os
import sys

def setup_logger():
    # Create logs folder if not exists
    if not os.path.exists("logs"):
        os.makedirs("logs")

    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.INFO)

    # جلوگیری duplicate handler (important when restarting)
    if logger.hasHandlers():
        logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s"
    )

    # ✅ File handler (UTF-8 support for emoji)
    file_handler = logging.FileHandler(
        "logs/bot.log", encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    # ✅ Console handler (safe for Windows)
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # Python 3.7+
    except:
        pass

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger