from aiogram import Router, types, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import LabeledPrice, PreCheckoutQuery

from database.db import get_or_create_user, add_generations
from keyboards.reply import get_main_menu
from keyboards.inline import get_buy_stars_keyboard

from utils import delete_last_message, last_bot_message

router = Router()

@router.message(F.text == "💎 Баланс и Оплата")
async def btn_balance(message: types.Message, bot: Bot, state: FSMContext):
    user_id = message.from_user.id
    chat_id = message.chat.id
    await state.clear()
    
    try: await bot.delete_message(chat_id=chat_id, message_id=message.message_id)
    except Exception: pass
    await delete_last_message(bot, chat_id, user_id)

    gens, _ = get_or_create_user(user_id)
    balance_text = (
        f"💎 <b>Ваш профиль и баланс:</b>\n\n"
        f"• Доступно генераций: <b>{gens}</b>\n\n"
        f"🚀 <b>Тарифы пополнения:</b>\n"
        f"📦 <b>Пакет «10 сценариев»:</b> всего <b>50 ⭐️ Telegram Stars (~1$)</b>\n\n"
        f"<i>Нажмите кнопку ниже для быстрой оплаты:</i>"
    )
    sent_msg = await message.answer(balance_text, parse_mode="HTML", reply_markup=get_buy_stars_keyboard())
    last_bot_message[user_id] = sent_msg.message_id

@router.callback_query(F.data == "buy_10_pack")
async def process_buy_pack(callback: types.CallbackQuery):
    await callback.answer()
    prices = [LabeledPrice(label="10 AI-сценариев", amount=50)]
    await callback.message.answer_invoice(
        title="Пакет: 10 AI-Сценариев",
        description="Пополнение баланса на 10 генераций полных SEO-сценариев с VidIQ-аналитикой и озвучкой.",
        prices=prices,
        provider_token="",
        currency="XTR",
        payload="pack_10_generations"
    )

@router.pre_checkout_query()
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery, bot: Bot):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@router.message(F.successful_payment)
async def process_successful_payment(message: types.Message):
    user_id = message.from_user.id
    add_generations(user_id, amount=10)
    new_balance, _ = get_or_create_user(user_id)
    
    await message.answer(
        f"🎉 <b>Оплата прошла успешно!</b>\n\n"
        f"Вам начислено <b>+10 сценариев</b>.\n"
        f"💎 Текущий баланс: <b>{new_balance} генераций</b>.",
        parse_mode="HTML",
        reply_markup=get_main_menu()
    )