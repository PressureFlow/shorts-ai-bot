import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
AITUNNEL_API_KEY = os.getenv("AITUNNEL_API_KEY")
YANDEX_API_KEY = os.getenv("YANDEX_API_KEY")

if not BOT_TOKEN or not AITUNNEL_API_KEY:
    raise ValueError("Проверьте .env! Отсутствует BOT_TOKEN или AITUNNEL_API_KEY")

ai_client = OpenAI(
    api_key=AITUNNEL_API_KEY,
    base_url="https://api.aitunnel.ru/v1/"
)