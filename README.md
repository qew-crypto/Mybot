# ◆ Vox NFT Market Bot

Premium Telegram NFT Buyback Service — автоматический выкуп NFT-подарков.

## Установка

```bash
# Клонируйте репозиторий
git clone <repo_url>
cd Mybot

# Создайте виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Установите зависимости
pip install -r requirements.txt

# Создайте .env файл
cp .env.example .env
# Заполните BOT_TOKEN и ADMIN_IDS в .env
```

## Запуск

```bash
python bot.py
```

## Структура проекта

```
Mybot/
├── bot.py              # Главный файл запуска
├── config.py           # Конфигурация (из .env)
├── database.py         # SQLite база данных (aiosqlite)
├── keyboards.py        # Inline-клавиатуры
├── messages.py         # Тексты сообщений (MarkdownV2)
├── handlers/
│   ├── start.py        # /start, главное меню
│   ├── sell.py         # Продажа NFT
│   ├── profile.py      # Профиль пользователя
│   ├── reviews.py      # Отзывы
│   ├── withdraw.py     # Вывод средств
│   └── admin.py        # Админ-панель
├── utils/
│   ├── nft.py          # Парсинг и оценка NFT (GetGems)
│   └── currency.py     # Конвертация TON → RUB
├── data/               # SQLite DB (создаётся автоматически)
├── requirements.txt
├── .env.example
└── .gitignore
```

## Команды бота

| Команда | Описание |
|---------|----------|
| `/start` | Запуск бота |
| `/sell` | Продать NFT |
| `/profile` | Профиль |
| `/reviews` | Отзывы |
| `/support` | Поддержка |
| `/admin` | Админ-панель |

## Конфигурация (.env)

- `BOT_TOKEN` — токен от @BotFather
- `ADMIN_IDS` — Telegram ID администраторов (через запятую)
- `NFT_RECEIVER_USERNAME` — аккаунт для получения NFT
- `BUYBACK_PERCENT` — процент выкупа (0.85 = 85%)
- `TON_TO_RUB` — курс TON/RUB (обновляется автоматически)

## Технологии

- Python 3.11+
- aiogram 3.x
- aiosqlite
- aiohttp
- GetGems GraphQL API
