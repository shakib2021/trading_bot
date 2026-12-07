import requests
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID


class TelegramLogger:
    def __init__(self):
        self.token = TELEGRAM_BOT_TOKEN
        self.chat_id = TELEGRAM_CHAT_ID
        self.base_url = f"https://api.telegram.org/bot{self.token}"
        self.session = requests.Session()

    def send_message(self, message, chat_id=None):
        try:
            url = f"{self.base_url}/sendMessage"

            payload = {
                "chat_id": chat_id if chat_id else self.chat_id,
                "text": message
            }

            response = self.session.post(url, data=payload)
            data = response.json()
            
            if data.get("ok"):
                return data["result"]["message_id"]
            
            return None

        except Exception as e:
            print(f"[TELEGRAM ERROR] {e}")
            return None

    def delete_message(self, chat_id, message_id):
        try:
            url = f"{self.base_url}/deleteMessage"

            payload = {
                "chat_id": chat_id,
                "message_id": message_id
            }

            self.session.post(url, data=payload)

        except Exception as e:
            print(f"[TELEGRAM ERROR] {e}")