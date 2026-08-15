import asyncio
import logging
import re
from aiogram import Router, types, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile

from database.db import get_or_create_user, deduct_generation, save_project, get_project_by_id
from keyboards.reply import get_main_menu
from keyboards.inline import get_scenario_inline_keyboard, get_buy_stars_keyboard
from services.ai_service import call_aitunnel
from services.tts_service import tts_yandex
from utils import delete_last_message, last_bot_message

router = Router()

# 1. Добавляем состояние ожидания темы
class ScenarioState(StatesGroup):
    waiting_for_topic = State()

# Список всех системных кнопок нижнего меню (чтобы бот никогда не генерил сценарии по ним)
MENU_BUTTONS = [
    "🎬 Создать сценарий + SEO",
    "🎁 Пригласить друга (+3)",
    "📥 Скачать с YouTube",
    "💎 Баланс и Оплата",
    "📁 Мои проекты",
    "🔥 Трендовые темы (VidIQ)",
    "ℹ️ Как работать с ботом"
]

@router.message(F.text == "🎬 Создать сценарий + SEO")
async def btn_create_scenario(message: types.Message, bot: Bot, state: FSMContext):
    user_id = message.from_user.id
    chat_id = message.chat.id
    
    try: await bot.delete_message(chat_id=chat_id, message_id=message.message_id)
    except Exception: pass
    await delete_last_message(bot, chat_id, user_id)

    gens, _ = get_or_create_user(user_id)
    if gens <= 0:
        await state.clear()
        sent_msg = await message.answer(
            "🔒 <b>Генерации закончились!</b>\n\n"
            "Пополните баланс или пригласите друга (+3 генерации):\n\n"
            "📦 <b>Пакет «10 сценариев» — всего 50 ⭐️ ($1)</b>",
            parse_mode="HTML",
            reply_markup=get_buy_stars_keyboard()
        )
        last_bot_message[user_id] = sent_msg.message_id
        return

    # Включаем режим ожидания темы!
    await state.set_state(ScenarioState.waiting_for_topic)

    sent_msg = await message.answer(
        f"✍️ <b>Отправьте тему для ролика.</b> (Осталось генераций: {gens})\n\n"
        "Примеры:\n"
        "• <i>3 ошибки при выборе первого авто</i>\n"
        "• <i>Как начать кодить на Python с нуля</i>\n"
        "• <i>Секреты высокого CTR на YouTube</i>",
        parse_mode="HTML",
        reply_markup=get_main_menu()
    )
    last_bot_message[user_id] = sent_msg.message_id


# Обрабатываем ввод темы ТОЛЬКО если активен стейт и это не нажатие другой кнопки
@router.message(ScenarioState.waiting_for_topic, F.text & ~F.text.in_(MENU_BUTTONS) & ~F.text.startswith("/"))
async def generate_scenario(message: types.Message, bot: Bot, state: FSMContext):
    user_id = message.from_user.id
    chat_id = message.chat.id
    topic = message.text

    # Сбрасываем состояние, чтобы следующий произвольный текст не триггерил повторную генерацию
    await state.clear()

    try: await bot.delete_message(chat_id=chat_id, message_id=message.message_id)
    except Exception: pass
    await delete_last_message(bot, chat_id, user_id)

    gens, _ = get_or_create_user(user_id)
    if gens <= 0:
        sent_msg = await message.answer(
            "🔒 <b>Лимит генераций исчерпан!</b>\n\n"
            "Пополните баланс, чтобы продолжить создавать сценарии:\n\n"
            "📦 <b>Пакет «10 сценариев» — всего 50 ⭐️ ($1)</b>",
            parse_mode="HTML",
            reply_markup=get_buy_stars_keyboard()
        )
        last_bot_message[user_id] = sent_msg.message_id
        return

    status_msg = await message.answer("🧠 <i>ИИ анализирует тему и готовит SEO-пак...</i>", parse_mode="HTML")
    full_prompt = f"Проанализируй и сгенерируй SEO-пак + сценарий на тему: {topic}"

    try:
        loop = asyncio.get_event_loop()
        scenario_text = await loop.run_in_executor(None, call_aitunnel, full_prompt)

        deduct_generation(user_id)
        project_id = save_project(user_id, topic, scenario_text)
        current_left, _ = get_or_create_user(user_id)

        await status_msg.delete()

        try:
            sent_msg = await message.answer(
                f"{scenario_text}\n\n<i>💎 Осталось генераций: {current_left}</i>", 
                parse_mode="HTML",
                reply_markup=get_scenario_inline_keyboard(topic, project_id)
            )
            last_bot_message[user_id] = sent_msg.message_id
        except Exception:
            sent_msg = await message.answer(
                f"{scenario_text}\n\nОсталось генераций: {current_left}", 
                reply_markup=get_scenario_inline_keyboard(topic, project_id)
            )
            last_bot_message[user_id] = sent_msg.message_id

        await message.answer("👇 Выберите следующее действие в меню:", reply_markup=get_main_menu())

    except Exception as e:
        logging.error(f"Ошибка AITunnel: {e}")
        await status_msg.delete()
        sent_msg = await message.answer("❌ Произошла ошибка при генерации. Попробуйте снова.", reply_markup=get_main_menu())
        last_bot_message[user_id] = sent_msg.message_id

@router.callback_query(F.data == "next_topic")
async def process_next_topic(callback: types.CallbackQuery, bot: Bot, state: FSMContext):
    await callback.answer()
    user_id = callback.from_user.id
    chat_id = callback.message.chat.id

    await state.set_state(ScenarioState.waiting_for_topic)
    await delete_last_message(bot, chat_id, user_id)
    sent_msg = await callback.message.answer(
        "✍️ <b>Отправьте новую тему сообщением</b> или нажмите «🔥 Трендовые темы (VidIQ)» в меню!",
        parse_mode="HTML",
        reply_markup=get_main_menu()
    )
    last_bot_message[user_id] = sent_msg.message_id

@router.callback_query(F.data == "gen_cover")
async def process_gen_cover(callback: types.CallbackQuery, bot: Bot):
    await callback.answer()
    user_id = callback.from_user.id
    chat_id = callback.message.chat.id

    await delete_last_message(bot, chat_id, user_id)
    sent_msg = await callback.message.answer(
        "🎨 Скопируйте английский промпт из блока выше и вставьте его в любой генератор картинок (Midjourney, Flux, Kandinsky)!",
        reply_markup=get_main_menu()
    )
    last_bot_message[user_id] = sent_msg.message_id

@router.callback_query(F.data.startswith("open_proj_"))
async def process_open_project(callback: types.CallbackQuery, bot: Bot):
    user_id = callback.from_user.id
    chat_id = callback.message.chat.id

    project_id = int(callback.data.split("_")[2])
    project = get_project_by_id(project_id)
    
    if project:
        await delete_last_message(bot, chat_id, user_id)
        topic, content = project
        sent_msg = await callback.message.answer(
            content, 
            parse_mode="HTML", 
            reply_markup=get_scenario_inline_keyboard(topic, project_id)
        )
        last_bot_message[user_id] = sent_msg.message_id
        await callback.message.answer("👇 Меню действий:", reply_markup=get_main_menu())
    await callback.answer()

@router.callback_query(F.data.startswith("tts_"))
async def process_tts(callback: types.CallbackQuery):
    project_id = int(callback.data.split("_")[1])
    project = get_project_by_id(project_id)
    
    if not project:
        await callback.answer("Проект не найден!", show_alert=True)
        return

    await callback.answer("Озвучиваю закадровый текст...")
    status_msg = await callback.message.answer("🎙 <i>Yandex SpeechKit генерирует закадровый голос...</i>", parse_mode="HTML")

    try:
        topic, content = project
        clean_text = re.sub(r'<[^>]+>', '', content)
        
        if "Сценарий" in clean_text:
            scenario_part = clean_text.split("Сценарий")[1]
            for stop_word in ["Призыв к действию", "CTA", "Ключевые слова", "Промпт"]:
                if stop_word in scenario_part:
                    scenario_part = scenario_part.split(stop_word)[0]
        else:
            scenario_part = clean_text

        clean_voice_text = re.sub(r'\([^)]*\)', '', scenario_part)
        clean_voice_text = re.sub(r'\[[^\]]*\]', '', clean_voice_text)
        
        lines = clean_voice_text.split('\n')
        filtered_lines = []
        for line in lines:
            line_str = line.strip()
            if not line_str or re.match(r'^(Сцена|Кадр|Сценарий|Хук)\s*\d*:', line_str, re.IGNORECASE):
                continue
            line_str = re.sub(r'^(Диктор|Голос за кадром|Голос|Текст|Озвучка):\s*', '', line_str, flags=re.IGNORECASE)
            filtered_lines.append(line_str)

        final_speech_text = " ".join(filtered_lines).strip()
        if not final_speech_text:
            final_speech_text = f"Сценарий на тему {topic}"

        final_speech_text = final_speech_text[:1000]

        loop = asyncio.get_event_loop()
        audio_bytes = await loop.run_in_executor(None, tts_yandex, final_speech_text)

        await status_msg.delete()
        
        voice_file = BufferedInputFile(audio_bytes, filename="voice.ogg")
        await callback.message.answer_voice(voice=voice_file, caption=f"🎙 Закадровая озвучка: {topic[:30]}")

    except Exception as e:
        logging.error(f"Ошибка TTS: {e}")
        await status_msg.edit_text(f"❌ <b>Не удалось озвучить:</b> {e}", parse_mode="HTML")