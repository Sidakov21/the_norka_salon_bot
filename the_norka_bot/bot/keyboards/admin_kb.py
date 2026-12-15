from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def get_admin_main_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📋 Последние заявки", callback_data="admin_recent_requests")],
            [InlineKeyboardButton(text="✏️ Редактировать текст", callback_data="admin_edit_texts")],
            [InlineKeyboardButton(text="❌ Закрыть", callback_data="admin_close")],
        ]
    )


def get_admin_texts_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Приветствие (адреса)", callback_data="edit_text_welcome")],
            [InlineKeyboardButton(text="Описание уходов", callback_data="edit_text_care_desc")],
            [InlineKeyboardButton(text="Инстаграм / портфолио", callback_data="edit_text_portfolio")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="admin_main")],
        ]
    )


def get_admin_cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Отмена", callback_data="admin_cancel_edit")]
        ]
    )
