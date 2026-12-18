from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.keyboards.admin_kb import get_admin_cancel_kb
from bot.keyboards.client_kb import (
    BTN_HOME,
    get_main_menu_kb,
    get_master_procedures_kb,
    get_photo_done_kb,
    get_returning_kb,
)
from bot.states.forms import AdminState, ClientRegistration, ColoringFlow, SpecificMasterFlow

router = Router(name="fallback")


async def _send_recovery_hint(message: Message, state: FSMContext) -> None:
    current_state = await state.get_state()
    user_id = message.from_user.id if message.from_user else None
    reply_markup = get_main_menu_kb(user_id=user_id)

    if current_state == ClientRegistration.waiting_for_name.state:
        text = "Пожалуйста, отправьте своё имя текстом."
    elif current_state == SpecificMasterFlow.waiting_for_master_name.state:
        text = "Пожалуйста, напишите имя мастера текстом."
    elif current_state == SpecificMasterFlow.waiting_for_procedure.state:
        text = "Пожалуйста, выберите процедуру кнопкой ниже."
        reply_markup = get_master_procedures_kb()
    elif current_state == ColoringFlow.waiting_returning_choice.state:
        text = "Пожалуйста, выберите один из вариантов кнопками ниже."
        reply_markup = get_returning_kb()
    elif current_state == ColoringFlow.waiting_for_photos.state:
        text = "Пожалуйста, отправьте фото волос и желаемого результата."
        reply_markup = get_photo_done_kb()
    elif current_state == ColoringFlow.waiting_for_history.state:
        text = "Пожалуйста, опишите историю волос текстом."
    elif current_state == ColoringFlow.waiting_for_returning_procedures.state:
        text = "Пожалуйста, напишите, были ли после окрашивания другие процедуры."
    elif current_state == AdminState.waiting_for_text_value.state:
        text = "Отправьте новое значение текстом или отмените редактирование кнопкой ниже."
        reply_markup = get_admin_cancel_kb()
    elif current_state == ClientRegistration.waiting_for_service.state:
        text = "Пожалуйста, выберите действие одной из кнопок меню."
    else:
        text = "Не совсем поняла сообщение. Выберите действие в меню."

    text += (
        f"\n\nЧтобы начать заново, нажмите «{BTN_HOME}» или отправьте /start. "
        "Если нужна помощь, нажмите «💬 Администратор» внизу."
    )
    await message.answer(text, reply_markup=reply_markup)


@router.message()
async def handle_unexpected_message(message: Message, state: FSMContext) -> None:
    await _send_recovery_hint(message, state)


@router.callback_query()
async def handle_unexpected_callback(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer("Эта кнопка не подходит к текущему шагу.")
    if isinstance(callback.message, Message):
        await _send_recovery_hint(callback.message, state)
