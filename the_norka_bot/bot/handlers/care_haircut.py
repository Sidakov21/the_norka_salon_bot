from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from bot.keyboards.client_kb import get_main_menu_kb, get_record_application_kb
from bot.handlers.common import get_client_name
from bot.states.forms import ClientRegistration
from bot.services.handoff import send_price_files
from bot.texts import templates

router = Router(name="care_haircut")


@router.callback_query(F.data.in_(["service_care", "service_haircut", "service_care_haircut"]))
async def process_care_haircut(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    user = callback.from_user
    user_id = user.id
    client_name = await get_client_name(user_id, state)
    if not client_name:
        await callback.message.answer(
            "⚠️ Пожалуйста, введите своё имя, чтобы продолжить.",
            reply_markup=get_main_menu_kb(),
        )
        await state.set_state(ClientRegistration.waiting_for_name)
        return
    bot = callback.bot
    service_name = {
        "service_care": "Уход",
        "service_haircut": "Стрижка",
        "service_care_haircut": "Уход / стрижка",
    }.get(callback.data or "", "Уход")

    prices_notice = await templates.get_text("prices_notice", templates.PRICES_NOTICE_TEXT)
    await callback.message.answer(prices_notice)

    # Показываем описание ухода только если услуга включает «Уход»
    if service_name != "Стрижка":
        care_desc = await templates.get_text("care_desc", templates.CARE_DESCRIPTION_TEXT)
        await callback.message.answer(care_desc)

    prices_scroll = await templates.get_text("prices_scroll", templates.PRICES_SCROLL_TEXT)
    await callback.message.answer(prices_scroll)
    await send_price_files(bot, callback.message.chat.id)

    # Сохраняем контекст заявки в состоянии — отправим только по кнопке «Записаться»
    await state.update_data(
        client_name=client_name,
        branch=service_name,
        master_name=None,
        is_returning=None,
        hair_history=None,
        photos=None,
    )

    # Показываем единый блок с кнопками
    await callback.message.answer(
        f"{client_name}, нажмите «Записаться 🌸», если хотите оформить заявку на эту услугу, "
        "или «Перейти к администратору 💬», чтобы связаться напрямую 🤍",
        reply_markup=get_record_application_kb(),
    )
