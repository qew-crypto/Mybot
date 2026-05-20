from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command

import database as db
import messages as msg
import keyboards as kb

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    """Handle /start command."""
    await db.create_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
    )
    await db.add_log(message.from_user.id, "start", "Bot started")
    await message.answer(msg.WELCOME, reply_markup=kb.main_menu(), parse_mode="MarkdownV2")


@router.callback_query(F.data == "back_main")
async def back_to_main(callback: CallbackQuery):
    """Return to main menu."""
    await callback.answer()
    await callback.message.answer(msg.MAIN_MENU, reply_markup=kb.main_menu(), parse_mode="MarkdownV2")


@router.callback_query(F.data == "support")
async def support_callback(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer(msg.SUPPORT, parse_mode="MarkdownV2")


@router.message(Command("support"))
async def cmd_support(message: Message):
    await message.answer(msg.SUPPORT, parse_mode="MarkdownV2")
