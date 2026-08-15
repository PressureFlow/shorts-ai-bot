from aiogram.utils.keyboard import ReplyKeyboardBuilder
from aiogram.types import KeyboardButton

def get_main_menu():
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="🎬 Создать сценарий + SEO"))
    builder.add(KeyboardButton(text="🎁 Пригласить друга (+3)"))
    builder.add(KeyboardButton(text="📥 Скачать с YouTube"))
    builder.add(KeyboardButton(text="💎 Баланс и Оплата"))
    builder.add(KeyboardButton(text="📁 Мои проекты"))
    builder.add(KeyboardButton(text="🔥 Трендовые темы (VidIQ)"))
    builder.add(KeyboardButton(text="ℹ️ Как работать с ботом"))
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup(resize_keyboard=True, is_persistent=True)