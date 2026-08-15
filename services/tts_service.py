import requests
from config import YANDEX_API_KEY

def tts_yandex(text: str) -> bytes:
    if not YANDEX_API_KEY:
        raise ValueError("YANDEX_API_KEY не установлен!")

    url = "https://tts.api.cloud.yandex.net/speech/v1/tts:synthesize"
    headers = {
        "Authorization": f"Api-Key {YANDEX_API_KEY}"
    }
    data = {
        "text": text,
        "lang": "ru-RU",
        "voice": "filipp",
        "emotion": "good",
        "format": "oggopus"
    }

    response = requests.post(url, headers=headers, data=data)
    if response.status_code == 200:
        return response.content
    else:
        raise Exception(f"Yandex SpeechKit Error {response.status_code}: {response.text}")