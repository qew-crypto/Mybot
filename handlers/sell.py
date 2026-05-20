from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database as db
import messages as msg
import keyboards as kb
from utils.nft import evaluate_nft, check_nft_owner, parse_nft_url
from config import ADMIN_IDS

router = Router()


class SellStates(StatesGroup):
    awaiting_link = State()


@router.message(Command("sell"))
async def cmd_sell(message: Message, state: FSMContext):
    """Handle /sell command."""
    await state.set_state(SellStates.awaiting_link)
    await message.answer(msg.SELL_PROMPT, parse_mode="MarkdownV2")


@router.callback_query(F.data == "sell_nft")
async def sell_nft_callback(callback: CallbackQuery, state: FSMContext):
    """Handle sell NFT button."""
    await callback.answer()
    await state.set_state(SellStates.awaiting_link)
    await callback.message.answer(msg.SELL_PROMPT, parse_mode="MarkdownV2")


@router.message(SellStates.awaiting_link)
async def handle_nft_link(message: Message, state: FSMContext, bot: Bot):
    """Process NFT link from user."""
    url = message.text.strip()
    user_id = message.from_user.id

    # Clear state
    await state.clear()

    # Validate URL
    parsed = parse_nft_url(url)
    if not parsed["valid"]:
        await message.answer(msg.ERROR_INVALID_LINK, parse_mode="MarkdownV2")
        return

    # Check blacklist
    if await db.is_nft_blacklisted(url):
        await message.answer(msg.ERROR_ALREADY_SOLD, parse_mode="MarkdownV2")
        return

    # Send "checking" message
    await message.answer(msg.CHECKING_OWNER, parse_mode="MarkdownV2")

    # Evaluate NFT
    result = await evaluate_nft(url)

    if not result["success"]:
        error_map = {
            "invalid_link": msg.ERROR_INVALID_LINK,
            "nft_not_found": msg.ERROR_NFT_NOT_FOUND,
            "getgems_unavailable": msg.ERROR_GETGEMS_DOWN,
        }
        error_msg = error_map.get(result["error"], msg.ERROR_GENERAL)
        await message.answer(error_msg, parse_mode="MarkdownV2")
        return

    data = result["data"]

    # Create deal
    deal_id = await db.create_deal(user_id, url, parsed["nft_address"])
    await db.update_deal(
        deal_id,
        nft_model=data["model"],
        nft_collection=data["collection"],
        nft_rarity=data["rarity"],
        price_ton=data["buyback_ton"],
        price_rub=data["price_rub"],
        status="awaiting_transfer",
        owner_before=data["owner"],
    )

    # Log
    await db.add_log(user_id, "nft_evaluated", f"Deal #{deal_id}: {data['model']} — {data['price_rub']} ₽")

    # Send offer
    text = msg.nft_found(data["model"], data["collection"], data["rarity"], data["price_rub"])
    await message.answer(text, reply_markup=kb.sell_confirm(deal_id), parse_mode="MarkdownV2")


@router.callback_query(F.data.startswith("check_transfer_"))
async def check_transfer(callback: CallbackQuery, bot: Bot):
    """Check if NFT was transferred."""
    await callback.answer()

    deal_id = int(callback.data.split("_")[-1])
    deal = await db.get_deal(deal_id)

    if not deal:
        await callback.message.answer(msg.ERROR_GENERAL, parse_mode="MarkdownV2")
        return

    if deal["status"] == "confirmed":
        await callback.message.answer("◆ Эта сделка уже завершена\\.", parse_mode="MarkdownV2")
        return

    # Update status
    await db.update_deal(deal_id, status="checking_owner")
    await callback.message.answer(msg.CHECKING_OWNER, parse_mode="MarkdownV2")

    # Parse NFT address
    parsed = parse_nft_url(deal["nft_url"])
    if not parsed["valid"]:
        await callback.message.answer(msg.ERROR_GENERAL, parse_mode="MarkdownV2")
        return

    # Check current owner
    current_owner = await check_nft_owner(parsed["nft_address"])

    if not current_owner:
        await db.update_deal(deal_id, status="awaiting_transfer")
        await callback.message.answer(
            msg.TRANSFER_NOT_FOUND, reply_markup=kb.sell_confirm(deal_id), parse_mode="MarkdownV2"
        )
        return

    # Check if owner changed
    if current_owner != deal["owner_before"]:
        # Confirmed!
        from datetime import datetime

        await db.update_deal(
            deal_id,
            status="confirmed",
            owner_after=current_owner,
            confirmed_at=datetime.now().isoformat(),
        )

        # Credit balance
        await db.update_balance(deal["user_id"], deal["price_rub"])

        # Blacklist NFT
        await db.blacklist_nft(deal["nft_url"], deal_id)

        # Log
        await db.add_log(deal["user_id"], "transfer_confirmed", f"Deal #{deal_id}: +{deal['price_rub']} ₽")

        # Notify admins
        for admin_id in ADMIN_IDS:
            try:
                await bot.send_message(
                    admin_id,
                    f"◆ Новая сделка подтверждена\n\n"
                    f"Пользователь: {deal['user_id']}\n"
                    f"NFT: {deal['nft_model']}\n"
                    f"Сумма: {deal['price_rub']} ₽",
                )
            except Exception:
                pass

        await callback.message.answer(
            msg.transfer_confirmed(deal["price_rub"]),
            reply_markup=kb.after_transfer(),
            parse_mode="MarkdownV2",
        )
    else:
        # Not transferred yet
        await db.update_deal(deal_id, status="awaiting_transfer")
        await callback.message.answer(
            msg.TRANSFER_NOT_FOUND, reply_markup=kb.sell_confirm(deal_id), parse_mode="MarkdownV2"
        )


@router.callback_query(F.data.startswith("cancel_deal_"))
async def cancel_deal(callback: CallbackQuery):
    """Cancel a deal."""
    await callback.answer()

    deal_id = int(callback.data.split("_")[-1])
    deal = await db.get_deal(deal_id)

    if not deal or deal["user_id"] != callback.from_user.id:
        await callback.message.answer(msg.ERROR_GENERAL, parse_mode="MarkdownV2")
        return

    await db.update_deal(deal_id, status="cancelled")
    await db.add_log(callback.from_user.id, "deal_cancelled", f"Deal #{deal_id}")

    await callback.message.answer(
        "◆ Продажа отменена\\.", reply_markup=kb.main_menu(), parse_mode="MarkdownV2"
    )
