from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from bot.keyboards.client_kb import get_transfer_to_admin_kb
from bot.services.handoff import send_price_files, send_handoff_to_admins
from bot.texts import templates

router = Router(name="care_haircut")


@router.callback_query(F.data == "service_care_haircut")
async def process_care_haircut(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    data = await state.get_data()
    if not data.get("client_name"):
        await callback.message.answer("⚠️ Пожалуйста, введите своё имя, чтобы продолжить.", reply_markup=get_main_menu_kb())
        await state.set_state(ClientRegistration.waiting_for_name)
        return
    data = await state.get_data()
    client_name = data.get("client_name", "Дарья")
    bot = callback.bot

    prices_notice = await templates.get_text("prices_notice", templates.PRICES_NOTICE_TEXT)
    await callback.message.answer(prices_notice)

    care_desc = await templates.get_text("care_desc", templates.CARE_DESCRIPTION_TEXT)
    await callback.message.answer(care_desc)

    prices_scroll = await templates.get_text("prices_scroll", templates.PRICES_SCROLL_TEXT)
    await callback.message.answer(prices_scroll)

    await send_price_files(bot, callback.message.chat.id)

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
        branch="Уход / стрижка",
    )
