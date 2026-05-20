from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


# ─── Main Menu ──────────────────────────────────────────────────────

def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◆ Продать NFT", callback_data="sell_nft")],
        [InlineKeyboardButton(text="◆ Профиль", callback_data="profile")],
        [InlineKeyboardButton(text="◆ Отзывы", callback_data="reviews")],
        [InlineKeyboardButton(text="◆ Поддержка", callback_data="support")],
    ])


# ─── Sell Flow ──────────────────────────────────────────────────────

def sell_confirm(deal_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◆ Проверить передачу", callback_data=f"check_transfer_{deal_id}")],
        [InlineKeyboardButton(text="✕ Отменить продажу", callback_data=f"cancel_deal_{deal_id}")],
    ])


def after_transfer() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◆ Перейти в профиль", callback_data="profile")],
        [InlineKeyboardButton(text="◆ Продать ещё NFT", callback_data="sell_nft")],
    ])


# ─── Profile ────────────────────────────────────────────────────────

def profile_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◆ Вывести", callback_data="withdraw")],
        [InlineKeyboardButton(text="◆ История продаж", callback_data="sales_history")],
        [InlineKeyboardButton(text="← Назад", callback_data="back_main")],
    ])


# ─── Withdraw Methods ──────────────────────────────────────────────

def withdraw_methods() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="СБП", callback_data="wd_sbp")],
        [InlineKeyboardButton(text="Банковская карта", callback_data="wd_card")],
        [InlineKeyboardButton(text="USDT", callback_data="wd_usdt")],
        [InlineKeyboardButton(text="TON", callback_data="wd_ton")],
        [InlineKeyboardButton(text="Зарубежная карта", callback_data="wd_foreign")],
        [InlineKeyboardButton(text="← Назад", callback_data="profile")],
    ])


# ─── Reviews ────────────────────────────────────────────────────────

def reviews_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◆ Оставить отзыв", callback_data="leave_review")],
        [InlineKeyboardButton(text="← Назад", callback_data="back_main")],
    ])


# ─── Admin Panel ────────────────────────────────────────────────────

def admin_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Пользователи", callback_data="adm_users"),
            InlineKeyboardButton(text="Заявки", callback_data="adm_withdrawals"),
        ],
        [
            InlineKeyboardButton(text="Сделки", callback_data="adm_deals"),
            InlineKeyboardButton(text="Рассылка", callback_data="adm_broadcast"),
        ],
        [
            InlineKeyboardButton(text="Баны", callback_data="adm_bans"),
            InlineKeyboardButton(text="Настройки", callback_data="adm_settings"),
        ],
        [InlineKeyboardButton(text="Логи", callback_data="adm_logs")],
    ])


def admin_settings() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Курс TON/RUB", callback_data="adm_set_rate")],
        [InlineKeyboardButton(text="Процент оценки", callback_data="adm_set_percent")],
        [InlineKeyboardButton(text="Получатель NFT", callback_data="adm_set_receiver")],
        [InlineKeyboardButton(text="Начислить баланс", callback_data="adm_add_balance")],
        [InlineKeyboardButton(text="Списать баланс", callback_data="adm_deduct_balance")],
        [InlineKeyboardButton(text="← Назад", callback_data="adm_back")],
    ])


def admin_bans() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Забанить", callback_data="adm_ban")],
        [InlineKeyboardButton(text="Разбанить", callback_data="adm_unban")],
        [InlineKeyboardButton(text="← Назад", callback_data="adm_back")],
    ])


def admin_broadcast_confirm() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◆ Отправить всем", callback_data="adm_broadcast_send")],
        [InlineKeyboardButton(text="✕ Отмена", callback_data="adm_back")],
    ])


def withdrawal_actions(wd_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✓ Выплачено", callback_data=f"adm_wd_done_{wd_id}")],
        [InlineKeyboardButton(text="✕ Отклонить", callback_data=f"adm_wd_reject_{wd_id}")],
    ])
