from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.keyboards.client_kb import (
    get_main_menu_kb,
    get_returning_kb,
    get_photo_done_kb,
    get_transfer_to_admin_kb,
)
from bot.handlers.common import get_client_name
from bot.services.handoff import send_handoff_to_admins, send_price_files
from bot.states.forms import ClientRegistration, ColoringFlow
from bot.texts import templates

router = Router(name="coloring")


@router.callback_query(F.data.in_(["service_coloring", "service_toning"]))
async def process_coloring_start(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    user = callback.from_user
    user_id = user.id
    client_name = await get_client_name(user_id, state)  # берёт имя из state или БД
    if not client_name:
        await callback.message.answer("⚠️ Пожалуйста, введите своё имя, чтобы продолжить.", reply_markup=get_main_menu_kb())
        await state.set_state(ClientRegistration.waiting_for_name)
        return

    selected_service = "Окрашивание" if callback.data == "service_coloring" else "Тонирование"
    await state.clear()
    await state.update_data(client_name=client_name, selected_service=selected_service)

    prices_notice = await templates.get_text("prices_notice", templates.PRICES_NOTICE_TEXT)
    await callback.message.answer(prices_notice)

    prices_scroll = await templates.get_text("prices_scroll", templates.PRICES_SCROLL_TEXT)
    await callback.message.answer(prices_scroll)
    await send_price_files(callback.bot, callback.message.chat.id)

    returning_q = await templates.get_text("returning_question", templates.RETURNING_QUESTION_TEXT)
    await callback.message.answer(
        returning_q,
        reply_markup=get_returning_kb(),
    )
    await state.set_state(ColoringFlow.waiting_returning_choice)


@router.callback_query(ColoringFlow.waiting_returning_choice, F.data == "client_returning_no")
async def process_new_client(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    user = callback.from_user
    user_id = user.id
    client_name = await get_client_name(user_id, state)
    if not client_name:
        await callback.message.answer("⚠️ Пожалуйста, введите своё имя, чтобы продолжить.", reply_markup=get_main_menu_kb())
        await state.set_state(ClientRegistration.waiting_for_name)
        return
    await state.update_data(is_returning=False, photos=[])

    photos_prompt = await templates.get_text("new_client_photos", templates.NEW_CLIENT_PHOTOS_PROMPT)
    await callback.message.answer(
        photos_prompt,
        reply_markup=get_photo_done_kb(),
    )
    await state.set_state(ColoringFlow.waiting_for_photos)


@router.message(ColoringFlow.waiting_for_photos, F.photo)
async def process_photo_received(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    photos = data.get("photos", [])
    largest_photo = message.photo[-1].file_id
    photos.append(largest_photo)
    await state.update_data(photos=photos)

    await message.answer(
        f"📸 Фото получено ({len(photos)} шт.)! Вы можете отправить ещё фото или нажать кнопку ниже, чтобы продолжить.",
        reply_markup=get_photo_done_kb(),
    )


@router.callback_query(ColoringFlow.waiting_for_photos, F.data == "photos_done")
async def process_photos_done(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    data = await state.get_data()
    if not data.get("photos"):
        await callback.message.answer(
            "Сначала отправьте хотя бы одно фото волос, затем нажмите кнопку продолжения.",
            reply_markup=get_photo_done_kb(),
        )
        return
    user = callback.from_user
    user_id = user.id
    client_name = await get_client_name(user_id, state)
    if not client_name:
        await callback.message.answer("⚠️ Пожалуйста, введите своё имя, чтобы продолжить.", reply_markup=get_main_menu_kb())
        await state.set_state(ClientRegistration.waiting_for_name)
        return
    history_prompt = await templates.get_text("new_client_history", templates.NEW_CLIENT_HISTORY_PROMPT)
    await callback.message.answer(history_prompt)
    await state.set_state(ColoringFlow.waiting_for_history)


@router.message(ColoringFlow.waiting_for_history, F.text, ~F.text.startswith("/"))
@router.message(ColoringFlow.waiting_for_history, F.caption)
async def process_history_received(message: Message, state: FSMContext) -> None:
    hair_history = message.text or message.caption or "Клиент прислал сообщение без текста"
    data = await state.get_data()
    user = message.from_user
    user_id = user.id
    client_name = await get_client_name(user_id, state)  # берём из state или БД
    if not client_name:
        await message.answer("⚠️ Пожалуйста, введите своё имя, чтобы продолжить.", reply_markup=get_main_menu_kb())
        await state.set_state(ClientRegistration.waiting_for_name)
        return
    photos = data.get("photos", [])
    master_name = data.get("master_name")
    selected_service = data.get("selected_service", "Окрашивание / тонирование")
    branch = f"{selected_service} (мастер: {master_name})" if master_name else selected_service

    user = message.from_user
    await send_handoff_to_admins(
        bot=message.bot,
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        client_name=client_name,
        branch=branch,
        master_name=master_name,
        is_returning=False,
        hair_history=hair_history,
        photo_file_ids=photos,
    )

    confirm_text = await templates.get_text("admin_will_contact", templates.ADMIN_WILL_CONTACT_TEXT)
    await message.answer(confirm_text)

    transfer_text = (await templates.get_text("transfer_admin", templates.TRANSFER_TO_ADMIN_TEXT)).format(name=client_name)
    await message.answer(
        transfer_text,
        reply_markup=get_transfer_to_admin_kb(),
    )
    await state.clear()
    await state.update_data(client_name=client_name)


@router.callback_query(ColoringFlow.waiting_returning_choice, F.data == "client_returning_yes")
async def process_returning_client(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    user = callback.from_user
    user_id = user.id
    client_name = await get_client_name(user_id, state)
    if not client_name:
        await callback.message.answer("⚠️ Пожалуйста, введите своё имя, чтобы продолжить.", reply_markup=get_main_menu_kb())
        await state.set_state(ClientRegistration.waiting_for_name)
        return
    await state.update_data(is_returning=True)

    proc_prompt = await templates.get_text("returning_procedures", templates.RETURNING_CLIENT_PROCEDURES_PROMPT)
    await callback.message.answer(proc_prompt)
    await state.set_state(ColoringFlow.waiting_for_returning_procedures)


@router.message(ColoringFlow.waiting_for_returning_procedures, F.text, ~F.text.startswith("/"))
@router.message(ColoringFlow.waiting_for_returning_procedures, F.caption)
async def process_returning_procedures_answer(message: Message, state: FSMContext) -> None:
    procedures_history = message.text or message.caption or "Клиент не указал процедуры"
    data = await state.get_data()
    user = message.from_user
    user_id = user.id
    client_name = await get_client_name(user_id, state)
    if not client_name:
        await message.answer("⚠️ Пожалуйста, введите своё имя, чтобы продолжить.", reply_markup=get_main_menu_kb())
        await state.set_state(ClientRegistration.waiting_for_name)
        return
    master_name = data.get("master_name")
    selected_service = data.get("selected_service", "Окрашивание / тонирование")
    branch = f"{selected_service} (мастер: {master_name})" if master_name else selected_service

    user = message.from_user
    await send_handoff_to_admins(
        bot=message.bot,
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        client_name=client_name,
        branch=branch,
        master_name=master_name,
        is_returning=True,
        hair_history=procedures_history,
    )

    confirm_text = await templates.get_text("admin_will_contact", templates.ADMIN_WILL_CONTACT_TEXT)
    await message.answer(confirm_text)

    transfer_text = (await templates.get_text("transfer_admin", templates.TRANSFER_TO_ADMIN_TEXT)).format(name=client_name)
    await message.answer(
        transfer_text,
        reply_markup=get_transfer_to_admin_kb(),
    )
    await state.clear()
    await state.update_data(client_name=client_name)
