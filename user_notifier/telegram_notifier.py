from core.interfaces import UserNotifier
import os
from dotenv import load_dotenv
import requests
import time
from loguru import logger

load_dotenv(dotenv_path=r"C:\Users\User\Documents\flip_profit_calculator\.env")

class TelegramNotifier(UserNotifier):
    def __init__(self, telegram_user_list: list[str]) -> None:
        super().__init__()
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.telegram_user_list = telegram_user_list

    def notifier_user(self, message_list: list[str]) -> None:
        """Iterates through registered recipient accounts to dispatch a compiled sequence of notification updates sequentially."""
        logger.info(f"User Informier gestartet mit {len(message_list)} Nachrichten...")
        message_count = 0
        message_count_per_user = 0
        for user_id in self.telegram_user_list:
            message_count_per_user = 0
            for message in message_list:
                result = self.bot_send_api(user_id, message)
                if not result:
                    logger.error(f"Senden für User: {user_id} abgebrochen. Springe zum nächsten User.")
                    break
                message_count_per_user += 1
                message_count += 1
                time.sleep(2)
        logger.success(f"{message_count} Nachrichten wurden insgesamt verschickt")
        logger.success(f"{message_count_per_user} Nachrichten wurden pro User gesendet")

    def bot_send_api(self, user_id: str, message: str) -> bool:
        """Executes network requests to the Telegram API with a linear backoff retry strategy for transient connection failures."""
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"

        payload = {
            "chat_id": user_id,
            "text": message,
            "parse_mode": "HTML"
        }

        max_tries = 10
        for t in range(max_tries):
            try:
                response_bot = requests.post(url, json=payload, timeout=5)  # Es wird gesendet
                if response_bot.status_code == 200:
                    data = response_bot.json()
                    if data.get("ok"):
                        return True
                    else:
                        logger.error(f"Telegram Fehler: {data.get("description")}")
                        break
                else:
                    logger.error(f"HTTP Fehler: {response_bot.status_code}")
            except Exception as e:
                logger.error(f"Fehler beim senden an die Telegram API: {e}")

            time.sleep(min(2 ** t, 30))
        logger.error("Fehler beim Senden:", response_bot.text if 'response_bot' in locals() else "Keine Response")
        return False