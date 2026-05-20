"""
◆ Vox NFT Market Bot
Premium Telegram NFT Buyback Service

Start with: python bot.py
"""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN
import database as db

# Import routers
from handlers.start import router as start_router
from handlers.sell import router as sell_router
from handlers.profile import router as profile_router
from handlers.reviews import router as reviews_router
from handlers.withdraw import router as withdraw_router
from handlers.admin import router as admin_router


# ─── Middleware: Check ban on every update ──────────────────────────

from aiogram import BaseMiddleware
from aiogram.types import Update, Message, CallbackQuery
from typing import Callable, Dict, Any, Awaitable
import messages as msg


class BanCheckMiddleware(BaseMiddleware):
    """Check if user is banned before processing."""

    async def __call__(
        self,
        handler: Callable[[Message | CallbackQuery, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any],
    ) -> Any:
        user_id = None
        if isinstance(event, Message) and event.from_user:
            user_id = event.from_user.id
        elif isinstance(event, CallbackQuery) and event.from_user:
            user_id = event.from_user.id

        if user_id:
            user = await db.get_user(user_id)
            if user and user["banned"]:
                if isinstance(event, Message):
                    await event.answer(msg.ERROR_BANNED, parse_mode="MarkdownV2")
                elif isinstance(event, CallbackQuery):
                    await event.answer("Аккаунт ограничен", show_alert=True)
                return
            # Auto-register user
            if not user:
                from_user = event.from_user
                await db.create_user(
                    from_user.id,
                    from_user.username,
                    from_user.first_name,
                )

        return await handler(event, data)


# ─── Main ───────────────────────────────────────────────────────────

async def main():
    # Logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        stream=sys.stdout,
    )

    # Initialize database
    await db.init_db()
    logging.info("◆ Database initialized")

    # Create bot and dispatcher
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN_V2),
    )
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Register middleware
    dp.message.middleware(BanCheckMiddleware())
    dp.callback_query.middleware(BanCheckMiddleware())

    # Register routers
    dp.include_router(start_router)
    dp.include_router(sell_router)
    dp.include_router(profile_router)
    dp.include_router(reviews_router)
    dp.include_router(withdraw_router)
    dp.include_router(admin_router)

    # Start polling
    logging.info("◆ Vox NFT Market Bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
