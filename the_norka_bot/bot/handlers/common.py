from aiogram import Bot, Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from bot.config import settings
from bot.database.queries import upsert_user, get_user_full_name
from bot.keyboards.admin_kb import get_admin_main_kb
from bot.keyboards.client_kb import (
    BTN_ADMIN_CONTACT,
    BTN_ADMIN_PANEL,
    BTN_HOME,
    BTN_PORTFOLIO,
    BTN_PRICE,
    get_bottom_menu_kb,
    get_main_menu_kb,
    get_portfolio_back_kb,
    get_transfer_to_admin_kb,
)
from bot.services.handoff import send_price_files
from bot.states.forms import ClientRegistration
from bot.texts import templates

# Функция для получения имени клиента из состояния или БД
async def get_client_name(user_id: int, state: FSMContext) -> str:
    data = await state.get_data()
    if data.get("client_name"):
        return data["client_name"]
    full_name = await get_user_full_name(user_id)
    return full_name if full_name else ""

router = Router(name="common")


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = message.from_user
    if user:
        await upsert_user(
            user_id=user.id,
            username=user.username,
            full_name=user.full_name,
        )

    welcome_text = await templates.get_text("welcome", templates.WELCOME_TEXT)
    await message.answer(
        welcome_text,
        reply_markup=get_bottom_menu_kb(user_id=user.id if user else None),
    )
    await state.set_state(ClientRegistration.waiting_for_name)


# --- Нижняя панель кнопок (reply-клавиатура под полем ввода) ---
# Эти обработчики зарегистрированы ДО process_name и других сценарных
# обработчиков: нажатие кнопки работает из любого состояния и служит
# выходом в главное меню. Роутер common подключён в main.py раньше
# сценарных роутеров, поэтому кнопки перехватываются и посреди флоу.

@router.message(F.text == BTN_HOME)
async def bottom_home(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    client_name = data.get("client_name", "Гость")
    await state.set_state(ClientRegistration.waiting_for_service)
    user_id = message.from_user.id if message.from_user else None
    await message.answer(
        f"{client_name}, выберите направление услуги:",
        reply_markup=get_main_menu_kb(user_id=user_id),
    )


@router.message(F.text == BTN_PORTFOLIO)
async def bottom_portfolio(message: Message, state: FSMContext) -> None:
    current_state = await state.get_state()
    await state.update_data(saved_state_before_portfolio=current_state)
    portfolio_text = await templates.get_text("portfolio", templates.PORTFOLIO_TEXT)
    await message.answer(
        portfolio_text,
        reply_markup=get_portfolio_back_kb(),
        disable_web_page_preview=False,
    )


@router.message(F.text == BTN_PRICE)
async def bottom_price(message: Message, bot: Bot) -> None:
    await send_price_files(bot, message.chat.id)


@router.message(F.text == BTN_ADMIN_CONTACT)
async def bottom_admin_contact(message: Message) -> None:
    await message.answer(
        "💬 Напишите администратору салона — он подскажет и поможет с записью:",
        reply_markup=get_transfer_to_admin_kb(),
    )


@router.message(F.text == BTN_ADMIN_PANEL)
async def bottom_admin_panel(message: Message, state: FSMContext) -> None:
    user_id = message.from_user.id if message.from_user else None
    if user_id is None or user_id not in settings.admin_ids_list:
        return
    await state.clear()
    await message.answer(
        "🛠 <b>Админ-панель салона «The Norka»</b>\n\nВыберите действие:",
        reply_markup=get_admin_main_kb(),
        parse_mode="HTML",
    )


@router.message(ClientRegistration.waiting_for_name, F.text, ~F.text.startswith("/"))
async def process_name(message: Message, state: FSMContext) -> None:
    client_name = message.text.strip() if message.text else "Гость"
    await state.update_data(client_name=client_name)

    user = message.from_user
    if user:
        await upsert_user(
            user_id=user.id,
            username=user.username,
            full_name=user.full_name,
            client_name=client_name,
        )

    await message.answer(
        f"Приятно познакомиться, {client_name}! 🌸\nВыберите интересующую вас услугу или действие:",
        reply_markup=get_main_menu_kb(user_id=user.id if user else None),
    )
    await state.set_state(ClientRegistration.waiting_for_service)


@router.callback_query(F.data == "back_to_main")
async def cb_back_to_main(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    data = await state.get_data()
    if not data.get("client_name"):
        await callback.message.answer("⚠️ Пожалуйста, введите своё имя, чтобы продолжить.", reply_markup=get_main_menu_kb())
        await state.set_state(ClientRegistration.waiting_for_name)
        return
    data = await state.get_data()
    client_name = data.get("client_name", "Гость")
    await state.set_state(ClientRegistration.waiting_for_service)
    await callback.message.answer(
        f"{client_name}, выберите направление услуги:",
        reply_markup=get_main_menu_kb(user_id=callback.from_user.id if callback.from_user else None),
    )


@router.callback_query(F.data == "show_portfolio")
async def cb_show_portfolio(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    current_state = await state.get_state()
    await state.update_data(saved_state_before_portfolio=current_state)

    portfolio_text = await templates.get_text("portfolio", templates.PORTFOLIO_TEXT)
    await callback.message.answer(
        portfolio_text,
        reply_markup=get_portfolio_back_kb(),
        disable_web_page_preview=False,
    )


@router.callback_query(F.data == "close_portfolio")
async def cb_close_portfolio(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    data = await state.get_data()
    if not data.get("client_name"):
        await callback.message.answer("⚠️ Пожалуйста, введите своё имя, чтобы продолжить.", reply_markup=get_main_menu_kb())
        await state.set_state(ClientRegistration.waiting_for_name)
        return
    saved_state = data.get("saved_state_before_portfolio")
    if saved_state:
        await state.set_state(saved_state)

    await callback.message.answer(
        "Возвращаемся к диалогу 🌸 Продолжайте с шага, на котором остановились, либо перейдите в меню.",
        reply_markup=get_main_menu_kb(user_id=callback.from_user.id if callback.from_user else None),
    )
