from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database as db
import messages as msg
import keyboards as kb

router = Router()


class ReviewStates(StatesGroup):
    awaiting_review = State()


@router.message(Command("reviews"))
async def cmd_reviews(message: Message):
    """Handle /reviews command."""
    await show_reviews(message)


@router.callback_query(F.data == "reviews")
async def reviews_callback(callback: CallbackQuery):
    """Handle reviews button."""
    await callback.answer()
    await show_reviews(callback.message)


async def show_reviews(target):
    """Display reviews section."""
    avg, count = await db.get_average_rating()
    reviews = await db.get_reviews(10)

    text = msg.reviews_header(avg, count)

    for r in reviews:
        date_str = r["created_at"][:10] if r["created_at"] else "—"
        text += msg.review_item(r["text"] or "", r["rating"], date_str)

    await target.answer(text, reply_markup=kb.reviews_menu(), parse_mode="MarkdownV2")


@router.callback_query(F.data == "leave_review")
async def leave_review_callback(callback: CallbackQuery, state: FSMContext):
    """Prompt user to leave a review."""
    await callback.answer()
    await state.set_state(ReviewStates.awaiting_review)
    await callback.message.answer(msg.REVIEW_PROMPT, parse_mode="MarkdownV2")


@router.message(ReviewStates.awaiting_review)
async def handle_review(message: Message, state: FSMContext):
    """Process user review."""
    await state.clear()

    text = message.text.strip()
    parts = text.split(maxsplit=1)

    if len(parts) < 2:
        await message.answer(
            "◆ Формат: `5 Текст отзыва`", parse_mode="MarkdownV2"
        )
        return

    try:
        rating = int(parts[0])
        if rating < 1 or rating > 5:
            raise ValueError
    except ValueError:
        await message.answer(
            "◆ Оценка должна быть от 1 до 5\\.", parse_mode="MarkdownV2"
        )
        return

    review_text = parts[1]
    await db.add_review(message.from_user.id, rating, review_text)
    await db.add_log(message.from_user.id, "review_added", f"Rating: {rating}")

    await message.answer(msg.REVIEW_THANKS, reply_markup=kb.main_menu(), parse_mode="MarkdownV2")
