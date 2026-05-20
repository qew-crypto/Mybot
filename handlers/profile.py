from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command

import database as db
import messages as msg
import keyboards as kb

router = Router()


@router.message(Command("profile"))
async def cmd_profile(message: Message):
    """Handle /profile command."""
    await show_profile(message.from_user.id, message)


@router.callback_query(F.data == "profile")
async def profile_callback(callback: CallbackQuery):
    """Handle profile button."""
    await callback.answer()
    await show_profile(callback.from_user.id, callback.message, edit=False)


async def show_profile(user_id: int, target, edit: bool = False):
    """Show user profile."""
    user = await db.get_user(user_id)
    if not user:
        user = await db.create_user(user_id)

    text = msg.profile_text(
        user_id=user["telegram_id"],
        balance=user["balance"],
        sold_count=user["sold_count"],
        total_earned=user["total_earned"],
        registered_at=user["registered_at"] or "—",
    )

    await target.answer(text, reply_markup=kb.profile_menu(), parse_mode="MarkdownV2")


@router.callback_query(F.data == "sales_history")
async def sales_history(callback: CallbackQuery):
    """Show sales history."""
    await callback.answer()

    deals = await db.get_user_deals(callback.from_user.id)

    if not deals:
        await callback.message.answer(
            "◆ История продаж пуста\\.", reply_markup=kb.profile_menu(), parse_mode="MarkdownV2"
        )
        return

    text = "◆ *История продаж*\n"
    for d in deals[:10]:
        status_emoji = {
            "confirmed": "✓",
            "cancelled": "✕",
            "awaiting_transfer": "⏳",
            "checking_owner": "◎",
        }.get(d["status"], "•")

        text += f"\n{status_emoji} {msg._escape(d['nft_model'] or 'NFT')} — {d['price_rub'] or 0} ₽ _\\({msg._escape(d['status'])}\\)_"

    await callback.message.answer(text, reply_markup=kb.profile_menu(), parse_mode="MarkdownV2")
