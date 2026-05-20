import aiosqlite
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "vox.db")

DEMO_REVIEWS = [
    (5, "Продал подарок быстро, деньги пришли без задержек."),
    (5, "Удобный бот, всё понятно с первого раза."),
    (4, "Оценка нормальная, вывод занял пару минут."),
    (4, "Сначала сомневался, но сделка прошла успешно."),
    (5, "Интерфейс красивый, пользоваться приятно."),
    (5, "Быстрая проверка NFT и понятный профиль."),
    (5, "Продал несколько подарков, баланс начислился сразу."),
    (4, "Выплата пришла на карту, всё ок."),
    (5, "Хороший сервис для быстрой продажи NFT."),
    (5, "Удобно, что бот сам проверяет передачу."),
]


async def init_db():
    """Initialize database and create tables."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA foreign_keys=ON")

        await db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                first_name TEXT,
                balance REAL DEFAULT 0,
                sold_count INTEGER DEFAULT 0,
                total_earned REAL DEFAULT 0,
                status TEXT DEFAULT 'active',
                registered_at TEXT DEFAULT (datetime('now')),
                banned INTEGER DEFAULT 0,
                ban_reason TEXT
            );

            CREATE TABLE IF NOT EXISTS deals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                nft_url TEXT NOT NULL,
                nft_address TEXT,
                nft_model TEXT,
                nft_collection TEXT,
                nft_rarity TEXT,
                price_ton REAL,
                price_rub REAL,
                status TEXT DEFAULT 'pending_link',
                owner_before TEXT,
                owner_after TEXT,
                created_at TEXT DEFAULT (datetime('now')),
                confirmed_at TEXT
            );

            CREATE TABLE IF NOT EXISTS withdrawals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                method TEXT NOT NULL,
                details TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT (datetime('now')),
                processed_at TEXT,
                admin_note TEXT
            );

            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                deal_id INTEGER,
                rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
                text TEXT,
                created_at TEXT DEFAULT (datetime('now')),
                is_demo INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                details TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS nft_blacklist (
                nft_url TEXT PRIMARY KEY,
                deal_id INTEGER,
                added_at TEXT DEFAULT (datetime('now'))
            );
        """)

        # Default settings
        defaults = {
            "buyback_percent": "0.85",
            "ton_to_rub": "450",
            "nft_receiver": "VoxManagerNFT",
            "check_interval_sec": "10",
            "max_check_attempts": "60",
        }
        for key, value in defaults.items():
            await db.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (key, value),
            )

        # Insert demo reviews if none
        cursor = await db.execute("SELECT COUNT(*) FROM reviews")
        row = await cursor.fetchone()
        if row[0] == 0:
            for rating, text in DEMO_REVIEWS:
                await db.execute(
                    "INSERT INTO reviews (user_id, rating, text, is_demo) VALUES (?, ?, ?, 1)",
                    (0, rating, text),
                )

        await db.commit()


# ─── Helper to get connection ───────────────────────────────────────

async def get_db():
    return await aiosqlite.connect(DB_PATH)


# ─── User Operations ────────────────────────────────────────────────

async def get_user(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
        )
        return await cursor.fetchone()


async def create_user(telegram_id: int, username: str = None, first_name: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (telegram_id, username, first_name) VALUES (?, ?, ?)",
            (telegram_id, username, first_name),
        )
        await db.commit()
    return await get_user(telegram_id)


async def update_balance(telegram_id: int, amount: float):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET balance = balance + ?, total_earned = total_earned + ?, sold_count = sold_count + 1 WHERE telegram_id = ?",
            (amount, amount, telegram_id),
        )
        await db.commit()


async def deduct_balance(telegram_id: int, amount: float):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET balance = balance - ? WHERE telegram_id = ?",
            (amount, telegram_id),
        )
        await db.commit()


async def ban_user(telegram_id: int, reason: str = "Нарушение правил"):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET banned = 1, ban_reason = ? WHERE telegram_id = ?",
            (reason, telegram_id),
        )
        await db.commit()


async def unban_user(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET banned = 0, ban_reason = NULL WHERE telegram_id = ?",
            (telegram_id,),
        )
        await db.commit()


async def get_all_users():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users ORDER BY registered_at DESC")
        return await cursor.fetchall()


async def get_user_count():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM users")
        row = await cursor.fetchone()
        return row[0]


# ─── Deal Operations ────────────────────────────────────────────────

async def create_deal(user_id: int, nft_url: str, nft_address: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO deals (user_id, nft_url, nft_address, status) VALUES (?, ?, ?, 'pending_link')",
            (user_id, nft_url, nft_address),
        )
        await db.commit()
        return cursor.lastrowid


async def update_deal(deal_id: int, **kwargs):
    async with aiosqlite.connect(DB_PATH) as db:
        sets = ", ".join(f"{k} = ?" for k in kwargs)
        values = list(kwargs.values())
        await db.execute(f"UPDATE deals SET {sets} WHERE id = ?", values + [deal_id])
        await db.commit()


async def get_deal(deal_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM deals WHERE id = ?", (deal_id,))
        return await cursor.fetchone()


async def get_active_deals():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM deals WHERE status NOT IN ('confirmed', 'cancelled', 'error') ORDER BY created_at DESC"
        )
        return await cursor.fetchall()


async def get_user_deals(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM deals WHERE user_id = ? ORDER BY created_at DESC", (telegram_id,)
        )
        return await cursor.fetchall()


async def is_nft_blacklisted(nft_url: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT 1 FROM nft_blacklist WHERE nft_url = ?", (nft_url,))
        return await cursor.fetchone() is not None


async def blacklist_nft(nft_url: str, deal_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO nft_blacklist (nft_url, deal_id) VALUES (?, ?)",
            (nft_url, deal_id),
        )
        await db.commit()


async def get_active_deals_count():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM deals WHERE status NOT IN ('confirmed', 'cancelled', 'error')"
        )
        row = await cursor.fetchone()
        return row[0]


async def get_total_volume():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT COALESCE(SUM(price_rub), 0) FROM deals WHERE status = 'confirmed'"
        )
        row = await cursor.fetchone()
        return row[0]


# ─── Withdrawal Operations ──────────────────────────────────────────

async def create_withdrawal(user_id: int, amount: float, method: str, details: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO withdrawals (user_id, amount, method, details) VALUES (?, ?, ?, ?)",
            (user_id, amount, method, details),
        )
        await db.commit()
        return cursor.lastrowid


async def get_pending_withdrawals():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM withdrawals WHERE status = 'pending' ORDER BY created_at DESC"
        )
        return await cursor.fetchall()


async def update_withdrawal(wd_id: int, status: str, admin_note: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE withdrawals SET status = ?, processed_at = datetime('now'), admin_note = ? WHERE id = ?",
            (status, admin_note, wd_id),
        )
        await db.commit()


async def get_withdrawals_count():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM withdrawals WHERE status = 'pending'"
        )
        row = await cursor.fetchone()
        return row[0]


async def get_user_withdrawals(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM withdrawals WHERE user_id = ? ORDER BY created_at DESC",
            (telegram_id,),
        )
        return await cursor.fetchall()


# ─── Review Operations ──────────────────────────────────────────────

async def get_reviews(limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM reviews ORDER BY created_at DESC LIMIT ?", (limit,)
        )
        return await cursor.fetchall()


async def add_review(user_id: int, rating: int, text: str, deal_id: int = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO reviews (user_id, deal_id, rating, text) VALUES (?, ?, ?, ?)",
            (user_id, deal_id, rating, text),
        )
        await db.commit()


async def get_average_rating():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT AVG(rating), COUNT(*) FROM reviews")
        row = await cursor.fetchone()
        avg = round(row[0], 1) if row[0] else 0.0
        return avg, row[1]


# ─── Settings Operations ────────────────────────────────────────────

async def get_setting(key: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = await cursor.fetchone()
        return row[0] if row else None


async def set_setting(key: str, value: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value)
        )
        await db.commit()


# ─── Log Operations ─────────────────────────────────────────────────

async def add_log(user_id: int, action: str, details: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO logs (user_id, action, details) VALUES (?, ?, ?)",
            (user_id, action, details),
        )
        await db.commit()


async def get_logs(limit: int = 50):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM logs ORDER BY created_at DESC LIMIT ?", (limit,)
        )
        return await cursor.fetchall()
