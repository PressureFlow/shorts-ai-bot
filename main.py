import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from config import BOT_TOKEN
from database.db import init_db
from handlers import common, scenario, downloader, payment

logging.basicConfig(level=logging.INFO)

async def set_bot_commands(bot: Bot):
    commands = [
        BotCommand(command="start", description="🚀 Главное меню"),
        BotCommand(command="reset", description="🔄 Сбросить и очистить диалог"),
    ]
    await bot.set_my_commands(commands)

async def main():
    init_db()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # ВАЖНО: common.router обязательно идет первым
    dp.include_router(common.router)
    dp.include_router(payment.router)
    dp.include_router(downloader.router)
    dp.include_router(scenario.router)

    await set_bot_commands(bot)
    
    print("🤖 Бот с рабочей реферальной системой запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())