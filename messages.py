# ─── Vox NFT Market — Premium Messages (Python) ─────────────────────


# ─── Welcome & Menu ─────────────────────────────────────────────────

WELCOME = (
    "◆ *Vox NFT Market*\n\n"
    "Автоматический выкуп NFT\\-подарков\\.\n"
    "Быстро\\. Безопасно\\. Премиум\\.\n\n"
    "Отправьте NFT — получите деньги\\."
)

MAIN_MENU = "◆ *Главное меню*\n\nВыберите действие:"


# ─── Sell Flow ──────────────────────────────────────────────────────

SELL_PROMPT = (
    "◆ *Продажа NFT*\n\n"
    "Отправьте ссылку на NFT\\-подарок, который хотите продать\\.\n\n"
    "Формат: `https://getgems.io/collection/.../nft/...`"
)

CHECKING_OWNER = "◆ Проверяю владельца NFT\\.\\.\\."

TRANSFER_NOT_FOUND = (
    "◆ Передача пока не найдена\\.\n\n"
    "Убедитесь, что NFT отправлен на @VoxManagerNFT\\."
)


def nft_found(model, collection, rarity, price_rub):
    return (
        f"◆ *NFT найден*\n\n"
        f"┌ Модель: *{_escape(model)}*\n"
        f"├ Коллекция: *{_escape(collection)}*\n"
        f"├ Редкость: *{_escape(rarity)}*\n"
        f"└ Оценка: *{price_rub} ₽*\n\n"
        f"Для продажи передайте NFT на аккаунт:\n"
        f"@VoxManagerNFT\n\n"
        f"После передачи бот автоматически проверит смену владельца "
        f"и начислит средства на ваш баланс\\."
    )


def transfer_confirmed(price_rub):
    return (
        f"◆ *Передача подтверждена*\n\n"
        f"На ваш баланс начислено: *{price_rub} ₽*"
    )


# ─── Profile ────────────────────────────────────────────────────────

def profile_text(user_id, balance, sold_count, total_earned, registered_at):
    return (
        f"◆ *Ваш профиль*\n\n"
        f"┌ ID: `{user_id}`\n"
        f"├ Баланс: *{balance} ₽*\n"
        f"├ Продано NFT: *{sold_count}*\n"
        f"├ Всего получено: *{total_earned} ₽*\n"
        f"├ Статус: Активен\n"
        f"└ Регистрация: {_escape(registered_at)}"
    )


# ─── Withdrawal ─────────────────────────────────────────────────────

WITHDRAW_MENU = "◆ *Вывод средств*\n\nВыберите способ выплаты:"

WITHDRAW_SBP = "Введите номер телефона и банк для выплаты\\.\n\nФормат: `+7XXXXXXXXXX Сбербанк`"
WITHDRAW_CARD = "Введите номер карты\\.\n\nФормат: `XXXX XXXX XXXX XXXX`"
WITHDRAW_USDT = "Введите USDT\\-адрес и сеть\\.\n\nФормат: `адрес TRC20`"
WITHDRAW_TON = "Введите TON\\-кошелёк\\."
WITHDRAW_FOREIGN = "Введите данные для международного перевода\\."


def withdraw_created(amount, method):
    return (
        f"◆ *Заявка создана*\n\n"
        f"┌ Сумма: *{amount} ₽*\n"
        f"├ Способ: *{_escape(method)}*\n"
        f"└ Ожидайте выплату в течение 5 минут\\."
    )


WITHDRAW_NO_BALANCE = "◆ Недостаточно средств на балансе\\."
WITHDRAW_ENTER_AMOUNT = "◆ Введите сумму для вывода:"


# ─── Reviews ────────────────────────────────────────────────────────

def reviews_header(avg, count):
    return (
        f"◆ *Отзывы пользователей*\n\n"
        f"┌ Общая оценка: *{avg} / 5*\n"
        f"└ Всего отзывов: *{count}\\+*\n\n"
        f"Последние отзывы:"
    )


def review_item(text, rating, date):
    stars = "★" * rating + "☆" * (5 - rating)
    return (
        f"\n┌ {stars}\n"
        f"├ {_escape(text)}\n"
        f"└ _{_escape(date)}_"
    )


REVIEW_PROMPT = "Оцените сервис от 1 до 5 и напишите отзыв\\.\n\nФормат: `5 Отличный сервис!`"
REVIEW_THANKS = "◆ Спасибо за отзыв\\!"


# ─── Support ────────────────────────────────────────────────────────

SUPPORT = (
    "◆ *Поддержка*\n\n"
    "По любым вопросам обращайтесь:\n"
    "@VoxManagerNFT\n\n"
    "Среднее время ответа: 5 минут\\."
)


# ─── Errors ─────────────────────────────────────────────────────────

ERROR_INVALID_LINK = "◆ Не удалось открыть NFT\\. Проверьте ссылку и попробуйте снова\\."
ERROR_NFT_NOT_FOUND = "◆ NFT не найден или ссылка недоступна\\."
ERROR_GETGEMS_DOWN = "◆ Оценка временно недоступна\\. Попробуйте чуть позже\\."
ERROR_ALREADY_SOLD = "◆ Этот NFT уже участвовал в сделке\\."
ERROR_BANNED = "◆ Ваш аккаунт ограничен\\. Обратитесь в поддержку\\."
ERROR_GENERAL = "◆ Произошла ошибка\\. Попробуйте позже\\."


# ─── Admin ──────────────────────────────────────────────────────────

def admin_panel(users_count, active_deals, withdraw_requests, total_volume):
    return (
        f"◆ *Админ\\-панель*\n\n"
        f"┌ Пользователей: *{users_count}*\n"
        f"├ Активных сделок: *{active_deals}*\n"
        f"├ Заявок на вывод: *{withdraw_requests}*\n"
        f"└ Оборот: *{total_volume} ₽*"
    )


ADMIN_NO_ACCESS = "◆ Доступ запрещён\\."
ADMIN_BROADCAST_PROMPT = "Введите текст рассылки:"
ADMIN_BAN_PROMPT = "Введите Telegram ID пользователя для бана:"
ADMIN_UNBAN_PROMPT = "Введите Telegram ID пользователя для разбана:"
ADMIN_BALANCE_PROMPT = "Введите ID и сумму для начисления\\.\n\nФормат: `ID сумма`"
ADMIN_DEDUCT_PROMPT = "Введите ID и сумму для списания\\.\n\nФормат: `ID сумма`"
ADMIN_RATE_PROMPT = "Введите новый курс TON → RUB:"
ADMIN_PERCENT_PROMPT = "Введите процент оценки \\(0\\.01 – 1\\.0\\):"
ADMIN_RECEIVER_PROMPT = "Введите username аккаунта\\-получателя \\(без @\\):"


def admin_broadcast_preview(text):
    return f"◆ *Предпросмотр рассылки:*\n\n{_escape(text)}"


def admin_broadcast_done(count):
    return f"◆ Рассылка отправлена: {count} пользователей\\."


def admin_ban_done(uid):
    return f"◆ Пользователь `{uid}` заблокирован\\."


def admin_unban_done(uid):
    return f"◆ Пользователь `{uid}` разблокирован\\."


def admin_balance_done(uid, amount):
    return f"◆ Начислено {amount} ₽ пользователю `{uid}`\\."


def admin_deduct_done(uid, amount):
    return f"◆ Списано {amount} ₽ у пользователя `{uid}`\\."


def admin_rate_done(rate):
    return f"◆ Курс обновлён: 1 TON \\= {rate} ₽"


def admin_percent_done(pct):
    return f"◆ Процент оценки: {int(float(pct) * 100)}%"


def admin_receiver_done(username):
    return f"◆ Получатель NFT: @{_escape(username)}"


# ─── Utility ────────────────────────────────────────────────────────

def _escape(text: str) -> str:
    """Escape special characters for MarkdownV2."""
    if not text:
        return ""
    special = r"_*[]()~`>#+-=|{}.!\\"
    result = ""
    for ch in str(text):
        if ch in special:
            result += f"\\{ch}"
        else:
            result += ch
    return result
