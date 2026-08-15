import urllib.parse
from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_scenario_inline_keyboard(topic: str, project_id: int):
    builder = InlineKeyboardBuilder()
    builder.button(text="⏭ Сгенерировать ещё тему", callback_data="next_topic")
    builder.button(text="🎨 Сгенерировать превью", callback_data="gen_cover")
    builder.button(text="🔊 Озвучить сценарий (Yandex)", callback_data=f"tts_{project_id}")
    
    pixabay_hook_url = "https://pixabay.com/music/search/rnb%20type%20beat%20with%20hook/"
    builder.button(text="🎵 Музыка с хуком", url=pixabay_hook_url)
    
    encoded_topic = urllib.parse.quote(f"{topic} footage no copyright")
    yt_url = f"https://www.youtube.com/results?search_query={encoded_topic}"
    builder.button(text="🎥 Футажи на YT", url=yt_url)

    builder.adjust(1, 2, 2)
    return builder.as_markup()

def get_buy_stars_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="⭐️ Купить 10 сценариев ($1 / 50 Stars)", callback_data="buy_10_pack")
    return builder.as_markup()

def get_share_keyboard(bot_username: str, user_id: int):
    ref_url = f"https://t.me/{bot_username}?start=ref_{user_id}"
    share_text = "🔥 Создавай сценарии для Shorts и озвучивай их нейросетью бесплатно!"
    tg_share_url = f"https://t.me/share/url?url={ref_url}&text={urllib.parse.quote(share_text)}"
    
    builder = InlineKeyboardBuilder()
    builder.button(text="↗️ Поделиться с другом", url=tg_share_url)
    return builder.as_markup()