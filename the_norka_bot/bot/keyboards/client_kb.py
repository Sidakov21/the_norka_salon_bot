from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from bot.config import settings

# Тексты кнопок нижней (reply) панели — по ним common.py ловит сообщения.
BTN_HOME = "🏠 Главное меню"
BTN_PORTFOLIO = "📸 Работы мастеров"
BTN_PRICE = "📄 Прайс"
BTN_ADMIN_CONTACT = "💬 Администратор"
BTN_ADMIN_PANEL = "🛠 Админ-панель"


def get_bottom_menu_kb(user_id: int | None = None) -> ReplyKeyboardMarkup:
    """Постоянная панель под полем ввода: главное меню, портфолио, прайс
    и связь с администратором — чтобы не приходилось вводить команды вручную.
    Кнопку админки показываем только админам из ADMIN_IDS."""
    keyboard = [
        [KeyboardButton(text=BTN_HOME), KeyboardButton(text=BTN_PORTFOLIO)],
        [KeyboardButton(text=BTN_PRICE), KeyboardButton(text=BTN_ADMIN_CONTACT)],
    ]
    if user_id is not None and user_id in settings.admin_ids_list:
        keyboard.append([KeyboardButton(text=BTN_ADMIN_PANEL)])
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder="Выберите действие 👇",
    )


def get_main_menu_kb(user_id: int | None = None) -> InlineKeyboardMarkup:
    keyboard = [
        [InlineKeyboardButton(text="💆 Уход", callback_data="service_care")],
        [InlineKeyboardButton(text="✂️ Стрижка", callback_data="service_haircut")],
        [InlineKeyboardButton(text="🎨 Окрашивание", callback_data="service_coloring")],
        [InlineKeyboardButton(text="🌿 Тонирование", callback_data="service_toning")],
        [InlineKeyboardButton(text="⭐ Запись к конкретному мастеру", callback_data="service_specific_master")],
        [InlineKeyboardButton(text="📸 Работы мастеров", callback_data="show_portfolio")],
    ]
    # Кнопку админки показываем только пользователям из ADMIN_IDS.
    # Сам переход дополнительно защищён проверкой is_admin в обработчике admin_main.
    if user_id is not None and user_id in settings.admin_ids_list:
        keyboard.append(
            [InlineKeyboardButton(text="🛠 Админ-панель", callback_data="admin_main")]
        )
    keyboard.append(
        [InlineKeyboardButton(text="💬 Написать администратору", url=settings.admin_url)]
    )
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_returning_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Да, уже была", callback_data="client_returning_yes"),
                InlineKeyboardButton(text="Нет, впервые", callback_data="client_returning_no"),
            ],
            [InlineKeyboardButton(text="📸 Работы мастеров", callback_data="show_portfolio")],
            [InlineKeyboardButton(text="◀️ В главное меню", callback_data="back_to_main")],
        ]
    )


def get_master_procedures_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Уход", callback_data="master_proc_care"),
                InlineKeyboardButton(text="Стрижка", callback_data="master_proc_haircut"),
            ],
            [
                InlineKeyboardButton(text="Окрашивание", callback_data="master_proc_coloring"),
                InlineKeyboardButton(text="Тонирование", callback_data="master_proc_toning"),
            ],
            [InlineKeyboardButton(text="📸 Работы мастеров", callback_data="show_portfolio")],
            [InlineKeyboardButton(text="◀️ В главное меню", callback_data="back_to_main")],
        ]
    )


def get_photo_done_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Готово, перейти к описанию", callback_data="photos_done")],
            [InlineKeyboardButton(text="📸 Работы мастеров", callback_data="show_portfolio")],
            [InlineKeyboardButton(text="◀️ В главное меню", callback_data="back_to_main")],
        ]
    )


def get_record_application_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Записаться 🌸", callback_data="record_application")],
            [InlineKeyboardButton(text="Перейти к администратору 💬", url=settings.admin_url)],
            [InlineKeyboardButton(text="◀️ В главное меню", callback_data="back_to_main")],
        ]
    )


def get_transfer_to_admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Перейти 🌸", url=settings.admin_url)],
            [InlineKeyboardButton(text="◀️ В главное меню", callback_data="back_to_main")],
        ]
    )


def get_portfolio_back_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Вернуться к диалогу", callback_data="close_portfolio")],
            [InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_main")],
        ]
    )
