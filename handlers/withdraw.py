from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database as db
import messages as msg
import keyboards as kb
from config import ADMIN_IDS

router = Router()


class WithdrawStates(StatesGroup):
    choosing_method = State()
    entering_amount = State()
    entering_details = State()


WITHDRAW_METHODS = {
    "wd_sbp": ("СБП", msg.WITHDRAW_SBP),
    "wd_card": ("Банковская карта", msg.WITHDRAW_CARD),
    "wd_usdt": ("USDT", msg.WITHDRAW_USDT),
    "wd_ton": ("TON", msg.WITHDRAW_TON),
    "wd_foreign": ("Зарубежная карта", msg.WITHDRAW_FOREIGN),
}


@router.callback_query(F.data == "withdraw")
async def withdraw_menu(callback: CallbackQuery, state: FSMContext):
    """Show withdrawal methods."""
    await callback.answer()

    user = await db.get_user(callback.from_user.id)
    if not user or user["balance"] <= 0:
        await callback.message.answer(msg.WITHDRAW_NO_BALANCE, parse_mode="MarkdownV2")
        return

    await callback.message.answer(msg.WITHDRAW_MENU, reply_markup=kb.withdraw_methods(), parse_mode="MarkdownV2")


@router.callback_query(F.data.in_(WITHDRAW_METHODS.keys()))
async def choose_method(callback: CallbackQuery, state: FSMContext):
    """Handle withdrawal method selection."""
    await callback.answer()

    method_key = callback.data
    method_name, prompt_text = WITHDRAW_METHODS[method_key]

    await state.set_state(WithdrawStates.entering_amount)
    await state.update_data(method=method_name)

    await callback.message.answer(msg.WITHDRAW_ENTER_AMOUNT, parse_mode="MarkdownV2")


@router.message(WithdrawStates.entering_amount)
async def enter_amount(message: Message, state: FSMContext):
    """Handle withdrawal amount input."""
    try:
        amount = float(message.text.strip().replace(",", "."))
    except ValueError:
        await message.answer("◆ Введите корректную сумму\\.", parse_mode="MarkdownV2")
        return

    user = await db.get_user(message.from_user.id)
    if not user or user["balance"] < amount:
        await message.answer(msg.WITHDRAW_NO_BALANCE, parse_mode="MarkdownV2")
        await state.clear()
        return

    if amount <= 0:
        await message.answer("◆ Сумма должна быть больше нуля\\.", parse_mode="MarkdownV2")
        return

    await state.update_data(amount=amount)
    await state.set_state(WithdrawStates.entering_details)

    data = await state.get_data()
    method = data["method"]

    # Send appropriate prompt based on method
    prompt_map = {
        "СБП": msg.WITHDRAW_SBP,
        "Банковская карта": msg.WITHDRAW_CARD,
        "USDT": msg.WITHDRAW_USDT,
        "TON": msg.WITHDRAW_TON,
        "Зарубежная карта": msg.WITHDRAW_FOREIGN,
    }
    prompt = prompt_map.get(method, "Введите реквизиты:")
    await message.answer(prompt, parse_mode="MarkdownV2")


@router.message(WithdrawStates.entering_details)
async def enter_details(message: Message, state: FSMContext, bot):
    """Handle withdrawal details input and create request."""
    details = message.text.strip()
    data = await state.get_data()
    await state.clear()

    amount = data["amount"]
    method = data["method"]
    user_id = message.from_user.id

    # Deduct balance
    await db.deduct_balance(user_id, amount)

    # Create withdrawal
    wd_id = await db.create_withdrawal(user_id, amount, method, details)

    # Log
    await db.add_log(user_id, "withdrawal_created", f"#{wd_id}: {amount} ₽ via {method}")

    # Notify admins
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                f"◆ Новая заявка на вывод #{wd_id}\n\n"
                f"Пользователь: {user_id}\n"
                f"Сумма: {amount} ₽\n"
                f"Способ: {method}\n"
                f"Реквизиты: {details}",
                reply_markup=kb.withdrawal_actions(wd_id),
            )
        except Exception:
            pass

    await message.answer(
        msg.withdraw_created(amount, method), reply_markup=kb.main_menu(), parse_mode="MarkdownV2"
    )
