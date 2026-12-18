from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.keyboards.client_kb import (
    get_main_menu_kb,
    get_master_procedures_kb,
    get_returning_kb,
    get_transfer_to_admin_kb,
)
from bot.handlers.common import get_client_name
from bot.services.handoff import send_handoff_to_admins, send_price_files
from bot.states.forms import ClientRegistration, SpecificMasterFlow, ColoringFlow
from bot.texts import templates

router = Router(name="specific_master")


@router.callback_query(F.data == "service_specific_master")
async def process_specific_master_start(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    user = callback.from_user
    user_id = user.id
    data = await state.get_data()
    client_name = await get_client_name(user_id, state)
    if not client_name:
        await callback.message.answer("⚠️ Пожалуйста, введите своё имя, чтобы продолжить.", reply_markup=get_main_menu_kb())
        await state.set_state(ClientRegistration.waiting_for_name)
        return
    data = await state.get_data()
    client_name = data.get("client_name", "Дарья")

    prompt = (await templates.get_text("choose_master", templates.CHOOSE_MASTER_PROMPT)).format(name=client_name)
    master_list = await templates.get_text("choose_master_list", templates.CHOOSE_MASTER_LIST)
    await callback.message.answer(prompt)
    await callback.message.answer(master_list)
    await state.set_state(SpecificMasterFlow.waiting_for_master_name)


@router.message(SpecificMasterFlow.waiting_for_master_name, F.text, ~F.text.startswith("/"))
async def process_master_name(message: Message, state: FSMContext) -> None:
    master_name = message.text.strip() if message.text else "Мастер"
    await state.update_data(master_name=master_name)
    user = message.from_user
    user_id = user.id
    client_name = await get_client_name(user_id, state)

    prices_notice = await templates.get_text("prices_notice", templates.PRICES_NOTICE_TEXT)
    await message.answer(prices_notice)

    prices_scroll = await templates.get_text("prices_scroll", templates.PRICES_SCROLL_TEXT)
    await message.answer(prices_scroll)
    await send_price_files(message.bot, message.chat.id)

    proc_prompt = (await templates.get_text("choose_master_proc", templates.CHOOSE_PROCEDURE_FOR_MASTER_PROMPT)).format(name=client_name)
    await message.answer(
        proc_prompt,
        reply_markup=get_master_procedures_kb(),
    )
    await state.set_state(SpecificMasterFlow.waiting_for_procedure)


@router.callback_query(SpecificMasterFlow.waiting_for_procedure, F.data.in_(["master_proc_care", "master_proc_haircut"]))
@router.callback_query(ColoringFlow.waiting_returning_choice, F.data.in_(["master_proc_care", "master_proc_haircut"]))
async def process_master_care_haircut(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    user = callback.from_user
    user_id = user.id
    client_name = await get_client_name(user_id, state)
    if not client_name:
        await callback.message.answer("⚠️ Пожалуйста, введите своё имя, чтобы продолжить.", reply_markup=get_main_menu_kb())
        await state.set_state(ClientRegistration.waiting_for_name)
        return
    data = await state.get_data()
    master_name = data.get("master_name", "Не указан")
    proc_name = "Уход" if callback.data == "master_proc_care" else "Стрижка"
    bot = callback.bot

    care_desc = await templates.get_text("care_desc", templates.CARE_DESCRIPTION_TEXT)
    await callback.message.answer(care_desc)

    transfer_text = (await templates.get_text("transfer_admin", templates.TRANSFER_TO_ADMIN_TEXT)).format(name=client_name)
    await callback.message.answer(
        transfer_text,
        reply_markup=get_transfer_to_admin_kb(),
    )

    user = callback.from_user
    await send_handoff_to_admins(
        bot=bot,
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        client_name=client_name,
        branch=f"Запись к мастеру ({proc_name})",
        master_name=master_name,
    )
    await state.clear()
    await state.update_data(client_name=client_name)


@router.callback_query(SpecificMasterFlow.waiting_for_procedure, F.data.in_(["master_proc_coloring", "master_proc_toning"]))
@router.callback_query(ColoringFlow.waiting_returning_choice, F.data.in_(["master_proc_coloring", "master_proc_toning"]))
async def process_master_coloring_toning(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    selected_service = "Окрашивание" if callback.data == "master_proc_coloring" else "Тонирование"
    await state.update_data(selected_service=selected_service)
    returning_q = await templates.get_text("returning_question", templates.RETURNING_QUESTION_TEXT)
    await callback.message.answer(
        returning_q,
        reply_markup=get_returning_kb(),
    )
    await state.set_state(ColoringFlow.waiting_returning_choice)
