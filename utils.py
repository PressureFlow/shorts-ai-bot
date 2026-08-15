# utils.py
from aiogram import Bot

last_bot_message = {}

async def delete_last_message(bot: Bot, chat_id: int, user_id: int):
    """Удаляет предыдущее сообщение бота, если оно есть"""
    if user_id in last_bot_message:
        try:
            await bot.delete_message(chat_id=chat_id, message_id=last_bot_message[user_id])
        except Exception:
            pass