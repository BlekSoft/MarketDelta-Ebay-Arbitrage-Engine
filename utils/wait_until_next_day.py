from datetime import datetime
import time
from loguru import logger

def wait_until_next_day() -> None:
    """Blocks execution and polls the system clock until the calendar day changes to reset API quotas."""
    start_day = datetime.now().day
    logger.info("API_LIMIT erreicht warte bis zum nächsten Tag...")
    while True:
        now_day = datetime.now().day
        if now_day != start_day:
            logger.info("Nächster Tag erreicht, API_LIMIT reset")
            return
        time.sleep(70)