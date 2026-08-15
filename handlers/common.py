import asyncio
from aiogram import Router, types, F, Bot
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.fsm.context import FSMContext
from database.db import get_or_create_user, add_generations, get_referral_stats, get_user_projects
from keyboards.reply import get_main_menu
from keyboards.inline import get_share_keyboard, InlineKeyboardBuilder
from services.ai_service import call_aitunnel
from utils import delete_last_message, last_bot_message

router = Router()

@router.message(CommandStart())
@router.message(Command("reset", "clear"))
async def cmd_start(message: types.Message, bot: Bot, state: FSMContext, command: CommandObject = None):
    await state.clear()
    user_id = message.from_user.id
    chat_id = message.chat.id
    
    try:
        await bot.delete_message(chat_id=chat_id, message_id=message.message_id)
    except Exception:
        pass
    await delete_last_message(bot, chat_id, user_id)

    # Проверяем реферальный код
    referrer_id = None
    if command and command.args and command.args.startswith("ref_"):
        try:
            potential_ref = int(command.args.split("_")[1])
            if potential_ref != user_id:
                referrer_id = potential_ref
        except (IndexError, ValueError):
            pass

    # Регистрируем или получаем пользователя
    gens, is_new = get_or_create_user(user_id, referrer_id)

    # Если пользователь новый и пришел по ссылке — начисляем пригласившему +3
    if is_new and referrer_id:
        add_generations(referrer_id, amount=3)
        try:
            await bot.send_message(
                chat_id=referrer_id,
                text="🎉 <b>По вашей ссылке зарегистрировался друг!</b>\nВам начислено <b>+3 генерации</b> 🚀",
                parse_mode="HTML"
            )
        except Exception:
            pass

    welcome_text = (
        "👋 <b>Привет! Я твой AI-VidIQ ассистент для Shorts, Reels и TikTok.</b>\n\n"
        f"💎 <b>Ваш доступный баланс:</b> {gens} генераций.\n\n"
        "👇 Выберите действие в меню ниже или напишите тему для видео!"
    )
    sent_msg = await message.answer(welcome_text, parse_mode="HTML", reply_markup=get_main_menu())
    last_bot_message[user_id] = sent_msg.message_id

@router.message(F.text == "🎁 Пригласить друга (+3)")
async def btn_referral(message: types.Message, bot: Bot, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    chat_id = message.chat.id

    try: 
        await bot.delete_message(chat_id=chat_id, message_id=message.message_id)
    except Exception: 
        pass
    await delete_last_message(bot, chat_id, user_id)

    # Получаем актуальный username бота для формирования ссылки
    bot_info = await bot.get_me()
    invited_count, balance = get_referral_stats(user_id)
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{user_id}"

    ref_text = (
        "🎁 <b>Реферальная программа: Получай бесплатные сценарии!</b>\n\n"
        "Приглашай друзей и получай <b>+3 генерации</b> за каждого нового пользователя.\n\n"
        f"👥 Вы пригласили: <b>{invited_count} чел.</b>\n"
        f"💎 Ваш текущий баланс: <b>{balance} генераций</b>\n\n"
        f"🔗 <b>Ваша персональная ссылка:</b>\n"
        f"<code>{ref_link}</code>\n\n"
        "<i>Нажмите кнопку ниже, чтобы переслать ссылку другу в 1 клик:</i>"
    )
    sent_msg = await message.answer(
        ref_text,
        parse_mode="HTML",
        reply_markup=get_share_keyboard(bot_info.username, user_id)
    )
    last_bot_message[user_id] = sent_msg.message_id

@router.message(F.text == "📁 Мои проекты")
async def btn_my_projects(message: types.Message, bot: Bot, state: FSMContext):
    user_id = message.from_user.id
    chat_id = message.chat.id
    await state.clear()
    
    try: await bot.delete_message(chat_id=chat_id, message_id=message.message_id)
    except Exception: pass
    await delete_last_message(bot, chat_id, user_id)

    projects = get_user_projects(user_id)
    if not projects:
        sent_msg = await message.answer(
            "📁 У вас пока нет сохраненных проектов. Напишите тему, чтобы создать первый!",
            reply_markup=get_main_menu()
        )
        last_bot_message[user_id] = sent_msg.message_id
        return

    builder = InlineKeyboardBuilder()
    for proj_id, topic in projects:
        short_topic = topic[:30] + "..." if len(topic) > 30 else topic
        builder.button(text=f"📜 {short_topic}", callback_data=f"open_proj_{proj_id}")
    
    builder.adjust(1)
    sent_msg = await message.answer(
        "📁 <b>Ваши последние сохраненные проекты:</b>", 
        parse_mode="HTML", 
        reply_markup=builder.as_markup()
    )
    last_bot_message[user_id] = sent_msg.message_id

@router.message(F.text == "🔥 Трендовые темы (VidIQ)")
async def btn_get_ideas(message: types.Message, bot: Bot, state: FSMContext):
    user_id = message.from_user.id
    chat_id = message.chat.id
    await state.clear()
    
    try: await bot.delete_message(chat_id=chat_id, message_id=message.message_id)
    except Exception: pass
    await delete_last_message(bot, chat_id, user_id)

    status_msg = await message.answer("🧠 <i>Анализирую тренды и поисковые запросы...</i>", parse_mode="HTML")
    try:
        prompt = "Напиши 5 высокочастотных и виральных тем для коротких видео (Shorts/Reels) с высоким поисковым объемом. Укажи для каждой темы примерный VidIQ Score (например 85/100)."
        loop = asyncio.get_event_loop()
        ideas_text = await loop.run_in_executor(None, call_aitunnel, prompt)
        
        await status_msg.delete()
        sent_msg = await message.answer(
            f"🔥 <b>ТОП-5 Трендовых тем по аналитике VidIQ:</b>\n\n{ideas_text}\n\n"
            "<i>Пришлите любую тему в чат для генерации полного сценария!</i>",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )
        last_bot_message[user_id] = sent_msg.message_id
    except Exception:
        await status_msg.delete()
        sent_msg = await message.answer("❌ Ошибка при получении тем.", reply_markup=get_main_menu())
        last_bot_message[user_id] = sent_msg.message_id

@router.message(F.text == "ℹ️ Как работать с ботом")
async def btn_info(message: types.Message, bot: Bot, state: FSMContext):
    user_id = message.from_user.id
    chat_id = message.chat.id
    await state.clear()
    
    try: await bot.delete_message(chat_id=chat_id, message_id=message.message_id)
    except Exception: pass
    await delete_last_message(bot, chat_id, user_id)

    instruction_text = (
        "📖 <b>Как работать с VidIQ AI-ботом:</b>\n\n"
        "1️⃣ <b>Сценарий:</b> Нажмите «🎬 Создать сценарий + SEO» и отправьте тему.\n"
        "2️⃣ <b>Озвучка:</b> Нажмите «🔊 Озвучить сценарий» для закадровой речи.\n"
        "3️⃣ <b>Скачивание:</b> Нажмите «📥 Скачать с YouTube» или пришлите ссылку.\n"
        "4️⃣ <b>Рефералы:</b> Нажмите «🎁 Пригласить друга (+3)» и отправьте ссылку друзьям!\n\n"
        "🔄 <i>Сбросить диалог — команда /reset</i>"
    )
    sent_msg = await message.answer(instruction_text, parse_mode="HTML", reply_markup=get_main_menu())
    last_bot_message[user_id] = sent_msg.message_id