import asyncio
import logging
import os
from aiogram import Router, types, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import FSInputFile

from keyboards.reply import get_main_menu
from services.yt_service import download_youtube_video

from utils import delete_last_message, last_bot_message

router = Router()

class DownloaderState(StatesGroup):
    waiting_for_yt_url = State()

@router.message(F.text == "📥 Скачать с YouTube")
async def btn_download_yt(message: types.Message, bot: Bot, state: FSMContext):
    user_id = message.from_user.id
    chat_id = message.chat.id
    
    try: await bot.delete_message(chat_id=chat_id, message_id=message.message_id)
    except Exception: pass
    await delete_last_message(bot, chat_id, user_id)

    await state.set_state(DownloaderState.waiting_for_yt_url)
    sent_msg = await message.answer(
        "🔗 <b>Отправьте ссылку на YouTube видео или Shorts:</b>\n\n"
        "<i>Например: https://youtube.com/shorts/... или https://youtu.be/...</i>",
        parse_mode="HTML",
        reply_markup=get_main_menu()
    )
    last_bot_message[user_id] = sent_msg.message_id

@router.message(DownloaderState.waiting_for_yt_url)
@router.message(F.text.regexp(r'(https?://(?:www\.)?(?:youtube\.com|youtu\.be)/[^\s]+)'))
async def handle_youtube_download(message: types.Message, bot: Bot, state: FSMContext):
    await state.clear()
    url = message.text.strip()
    user_id = message.from_user.id
    chat_id = message.chat.id

    try: await bot.delete_message(chat_id=chat_id, message_id=message.message_id)
    except Exception: pass
    await delete_last_message(bot, chat_id, user_id)

    status_msg = await message.answer("⏳ <i>Скачиваю видео с YouTube... Пожалуйста, подождите.</i>", parse_mode="HTML")

    try:
        loop = asyncio.get_event_loop()
        video_data = await loop.run_in_executor(None, download_youtube_video, url)
        
        file_path = video_data["file_path"]
        title = video_data["title"]

        file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
        if file_size_mb > 49.5:
            await status_msg.delete()
            sent_msg = await message.answer("❌ Видео превышает лимит Telegram (50 МБ).", reply_markup=get_main_menu())
            last_bot_message[user_id] = sent_msg.message_id
            if os.path.exists(file_path): os.remove(file_path)
            return

        video_file = FSInputFile(file_path)
        await status_msg.delete()
        
        sent_msg = await message.answer_video(
            video=video_file, 
            caption=f"🎬 <b>{title}</b>",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )
        last_bot_message[user_id] = sent_msg.message_id

        if os.path.exists(file_path):
            os.remove(file_path)

    except Exception as e:
        logging.error(f"Ошибка YouTube: {e}")
        try: await status_msg.delete()
        except Exception: pass
        sent_msg = await message.answer("❌ Не удалось скачать видео. Проверьте ссылку и попробуйте снова.", reply_markup=get_main_menu())
        last_bot_message[user_id] = sent_msg.message_id