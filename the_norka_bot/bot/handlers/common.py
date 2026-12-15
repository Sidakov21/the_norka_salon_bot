from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from bot.database.queries import upsert_user
from bot.keyboards.client_kb import (
    get_main_menu_kb,
    get_portfolio_back_kb,
)
from bot.states.forms import ClientRegistration
from bot.texts import templates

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
    await message.answer(welcome_text)
    await state.set_state(ClientRegistration.waiting_for_name)


@router.message(ClientRegistration.waiting_for_name)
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
    saved_state = data.get("saved_state_before_portfolio")
    if saved_state:
        await state.set_state(saved_state)

    await callback.message.answer(
        "Возвращаемся к диалогу 🌸 Продолжайте с шага, на котором остановились, либо перейдите в меню.",
        reply_markup=get_main_menu_kb(user_id=callback.from_user.id if callback.from_user else None),
    )
