from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database as db
import messages as msg
import keyboards as kb
from config import ADMIN_IDS

router = Router()


class AdminStates(StatesGroup):
    broadcast_text = State()
    ban_user = State()
    unban_user = State()
    set_rate = State()
    set_percent = State()
    set_receiver = State()
    add_balance = State()
    deduct_balance = State()


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


# ─── Admin Panel Entry ──────────────────────────────────────────────

@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer(msg.ADMIN_NO_ACCESS, parse_mode="MarkdownV2")
        return
    await show_admin_panel(message)


@router.callback_query(F.data == "adm_back")
async def admin_back(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    if not is_admin(callback.from_user.id):
        return
    await show_admin_panel(callback.message)


async def show_admin_panel(target):
    users_count = await db.get_user_count()
    active_deals = await db.get_active_deals_count()
    withdraw_requests = await db.get_withdrawals_count()
    total_volume = await db.get_total_volume()

    text = msg.admin_panel(users_count, active_deals, withdraw_requests, round(total_volume))
    await target.answer(text, reply_markup=kb.admin_menu(), parse_mode="MarkdownV2")


# ─── Users ──────────────────────────────────────────────────────────

@router.callback_query(F.data == "adm_users")
async def admin_users(callback: CallbackQuery):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return

    users = await db.get_all_users()
    text = f"◆ *Пользователи* \\({len(users)}\\)\n"

    for u in users[:20]:
        ban_mark = "🚫" if u["banned"] else "✓"
        text += f"\n{ban_mark} `{u['telegram_id']}` — {u['balance']} ₽ — {u['sold_count']} NFT"

    if len(users) > 20:
        text += f"\n\n_\\.\\.\\.и ещё {len(users) - 20}_"

    await callback.message.answer(text, reply_markup=kb.admin_menu(), parse_mode="MarkdownV2")


# ─── Withdrawals ────────────────────────────────────────────────────

@router.callback_query(F.data == "adm_withdrawals")
async def admin_withdrawals(callback: CallbackQuery):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return

    wds = await db.get_pending_withdrawals()

    if not wds:
        await callback.message.answer(
            "◆ Нет активных заявок\\.", reply_markup=kb.admin_menu(), parse_mode="MarkdownV2"
        )
        return

    for w in wds[:10]:
        text = (
            f"◆ Заявка \\#{w['id']}\n\n"
            f"Пользователь: `{w['user_id']}`\n"
            f"Сумма: {w['amount']} ₽\n"
            f"Способ: {msg._escape(w['method'])}\n"
            f"Реквизиты: `{msg._escape(w['details'])}`\n"
            f"Дата: {msg._escape(w['created_at'] or '—')}"
        )
        await callback.message.answer(
            text, reply_markup=kb.withdrawal_actions(w["id"]), parse_mode="MarkdownV2"
        )


@router.callback_query(F.data.startswith("adm_wd_done_"))
async def wd_done(callback: CallbackQuery, bot: Bot):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return

    wd_id = int(callback.data.split("_")[-1])
    await db.update_withdrawal(wd_id, "done")
    await db.add_log(callback.from_user.id, "wd_approved", f"#{wd_id}")

    await callback.message.answer("◆ Заявка отмечена как выплаченная\\.", parse_mode="MarkdownV2")


@router.callback_query(F.data.startswith("adm_wd_reject_"))
async def wd_reject(callback: CallbackQuery, bot: Bot):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return

    wd_id = int(callback.data.split("_")[-1])
    await db.update_withdrawal(wd_id, "rejected")
    await db.add_log(callback.from_user.id, "wd_rejected", f"#{wd_id}")

    await callback.message.answer("◆ Заявка отклонена\\.", parse_mode="MarkdownV2")


# ─── Deals ──────────────────────────────────────────────────────────

@router.callback_query(F.data == "adm_deals")
async def admin_deals(callback: CallbackQuery):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return

    deals = await db.get_active_deals()

    if not deals:
        await callback.message.answer(
            "◆ Нет активных сделок\\.", reply_markup=kb.admin_menu(), parse_mode="MarkdownV2"
        )
        return

    text = f"◆ *Активные сделки* \\({len(deals)}\\)\n"
    for d in deals[:15]:
        text += f"\n• \\#{d['id']} — `{d['user_id']}` — {msg._escape(d['nft_model'] or '?')} — {d['price_rub'] or 0} ₽ — _{msg._escape(d['status'])}_"

    await callback.message.answer(text, reply_markup=kb.admin_menu(), parse_mode="MarkdownV2")


# ─── Broadcast ──────────────────────────────────────────────────────

@router.callback_query(F.data == "adm_broadcast")
async def admin_broadcast_start(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return

    await state.set_state(AdminStates.broadcast_text)
    await callback.message.answer(msg.ADMIN_BROADCAST_PROMPT)


@router.message(AdminStates.broadcast_text)
async def admin_broadcast_input(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    text = message.text.strip()
    await state.update_data(broadcast_text=text)
    await state.clear()

    # Store in session-like data for confirm step
    await message.answer(
        msg.admin_broadcast_preview(text),
        reply_markup=kb.admin_broadcast_confirm(),
        parse_mode="MarkdownV2",
    )
    # We'll store the text temporarily
    await state.update_data(broadcast_text=text)


@router.callback_query(F.data == "adm_broadcast_send")
async def admin_broadcast_send(callback: CallbackQuery, state: FSMContext, bot: Bot):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return

    data = await state.get_data()
    text = data.get("broadcast_text", "")
    await state.clear()

    if not text:
        await callback.message.answer("◆ Текст рассылки не найден\\.", parse_mode="MarkdownV2")
        return

    users = await db.get_all_users()
    sent = 0

    for u in users:
        try:
            await bot.send_message(u["telegram_id"], f"◆ {text}")
            sent += 1
        except Exception:
            pass

    await db.add_log(callback.from_user.id, "broadcast", f"Sent to {sent} users")
    await callback.message.answer(
        msg.admin_broadcast_done(sent), reply_markup=kb.admin_menu(), parse_mode="MarkdownV2"
    )


# ─── Bans ───────────────────────────────────────────────────────────

@router.callback_query(F.data == "adm_bans")
async def admin_bans_menu(callback: CallbackQuery):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return
    await callback.message.answer("◆ *Управление банами*", reply_markup=kb.admin_bans(), parse_mode="MarkdownV2")


@router.callback_query(F.data == "adm_ban")
async def admin_ban_start(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.ban_user)
    await callback.message.answer(msg.ADMIN_BAN_PROMPT)


@router.message(AdminStates.ban_user)
async def admin_ban_input(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()

    try:
        uid = int(message.text.strip())
    except ValueError:
        await message.answer("◆ Некорректный ID\\.", parse_mode="MarkdownV2")
        return

    await db.ban_user(uid)
    await db.add_log(message.from_user.id, "ban_user", str(uid))
    await message.answer(msg.admin_ban_done(uid), reply_markup=kb.admin_menu(), parse_mode="MarkdownV2")


@router.callback_query(F.data == "adm_unban")
async def admin_unban_start(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.unban_user)
    await callback.message.answer(msg.ADMIN_UNBAN_PROMPT)


@router.message(AdminStates.unban_user)
async def admin_unban_input(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()

    try:
        uid = int(message.text.strip())
    except ValueError:
        await message.answer("◆ Некорректный ID\\.", parse_mode="MarkdownV2")
        return

    await db.unban_user(uid)
    await db.add_log(message.from_user.id, "unban_user", str(uid))
    await message.answer(msg.admin_unban_done(uid), reply_markup=kb.admin_menu(), parse_mode="MarkdownV2")


# ─── Settings ───────────────────────────────────────────────────────

@router.callback_query(F.data == "adm_settings")
async def admin_settings_menu(callback: CallbackQuery):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return
    await callback.message.answer("◆ *Настройки*", reply_markup=kb.admin_settings(), parse_mode="MarkdownV2")


@router.callback_query(F.data == "adm_set_rate")
async def admin_set_rate_start(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.set_rate)
    await callback.message.answer(msg.ADMIN_RATE_PROMPT)


@router.message(AdminStates.set_rate)
async def admin_set_rate_input(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()

    try:
        rate = float(message.text.strip())
    except ValueError:
        await message.answer("◆ Некорректное значение\\.", parse_mode="MarkdownV2")
        return

    await db.set_setting("ton_to_rub", str(rate))
    await db.add_log(message.from_user.id, "set_rate", str(rate))
    await message.answer(msg.admin_rate_done(rate), reply_markup=kb.admin_menu(), parse_mode="MarkdownV2")


@router.callback_query(F.data == "adm_set_percent")
async def admin_set_percent_start(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.set_percent)
    await callback.message.answer(msg.ADMIN_PERCENT_PROMPT)


@router.message(AdminStates.set_percent)
async def admin_set_percent_input(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()

    try:
        pct = float(message.text.strip())
        if not (0.01 <= pct <= 1.0):
            raise ValueError
    except ValueError:
        await message.answer("◆ Значение должно быть от 0\\.01 до 1\\.0", parse_mode="MarkdownV2")
        return

    await db.set_setting("buyback_percent", str(pct))
    await db.add_log(message.from_user.id, "set_percent", str(pct))
    await message.answer(msg.admin_percent_done(pct), reply_markup=kb.admin_menu(), parse_mode="MarkdownV2")


@router.callback_query(F.data == "adm_set_receiver")
async def admin_set_receiver_start(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.set_receiver)
    await callback.message.answer(msg.ADMIN_RECEIVER_PROMPT)


@router.message(AdminStates.set_receiver)
async def admin_set_receiver_input(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()

    username = message.text.strip().lstrip("@")
    await db.set_setting("nft_receiver", username)
    await db.add_log(message.from_user.id, "set_receiver", username)
    await message.answer(msg.admin_receiver_done(username), reply_markup=kb.admin_menu(), parse_mode="MarkdownV2")


# ─── Balance Management ─────────────────────────────────────────────

@router.callback_query(F.data == "adm_add_balance")
async def admin_add_balance_start(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.add_balance)
    await callback.message.answer(msg.ADMIN_BALANCE_PROMPT, parse_mode="MarkdownV2")


@router.message(AdminStates.add_balance)
async def admin_add_balance_input(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()

    parts = message.text.strip().split()
    if len(parts) != 2:
        await message.answer("◆ Формат: `ID сумма`", parse_mode="MarkdownV2")
        return

    try:
        uid = int(parts[0])
        amount = float(parts[1])
    except ValueError:
        await message.answer("◆ Некорректные данные\\.", parse_mode="MarkdownV2")
        return

    await db.update_balance(uid, amount)
    await db.add_log(message.from_user.id, "manual_credit", f"{uid}: +{amount}")
    await message.answer(msg.admin_balance_done(uid, amount), reply_markup=kb.admin_menu(), parse_mode="MarkdownV2")


@router.callback_query(F.data == "adm_deduct_balance")
async def admin_deduct_balance_start(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.deduct_balance)
    await callback.message.answer(msg.ADMIN_DEDUCT_PROMPT, parse_mode="MarkdownV2")


@router.message(AdminStates.deduct_balance)
async def admin_deduct_balance_input(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()

    parts = message.text.strip().split()
    if len(parts) != 2:
        await message.answer("◆ Формат: `ID сумма`", parse_mode="MarkdownV2")
        return

    try:
        uid = int(parts[0])
        amount = float(parts[1])
    except ValueError:
        await message.answer("◆ Некорректные данные\\.", parse_mode="MarkdownV2")
        return

    await db.deduct_balance(uid, amount)
    await db.add_log(message.from_user.id, "manual_deduct", f"{uid}: -{amount}")
    await message.answer(msg.admin_deduct_done(uid, amount), reply_markup=kb.admin_menu(), parse_mode="MarkdownV2")


# ─── Logs ───────────────────────────────────────────────────────────

@router.callback_query(F.data == "adm_logs")
async def admin_logs(callback: CallbackQuery):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        return

    logs = await db.get_logs(30)

    if not logs:
        await callback.message.answer(
            "◆ Логи пусты\\.", reply_markup=kb.admin_menu(), parse_mode="MarkdownV2"
        )
        return

    text = "◆ *Последние логи*\n"
    for log in logs[:20]:
        text += f"\n`{msg._escape(log['created_at'] or '')}` — {msg._escape(log['action'])} — `{log['user_id']}`"

    await callback.message.answer(text, reply_markup=kb.admin_menu(), parse_mode="MarkdownV2")
