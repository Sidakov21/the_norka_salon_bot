from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import settings
from bot.database.queries import get_recent_requests, set_custom_text
from bot.keyboards.admin_kb import (
    get_admin_main_kb,
    get_admin_texts_kb,
    get_admin_cancel_kb,
)
from bot.states.forms import AdminState

router = Router(name="admin")


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids_list


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return

    await state.clear()
    await message.answer(
        "🛠 <b>Админ-панель салона «The Norka»</b>\n\nВыберите действие:",
        reply_markup=get_admin_main_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "admin_main")
async def cb_admin_main(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return

    await state.clear()
    await callback.message.edit_text(
        "🛠 <b>Админ-панель салона «The Norka»</b>\n\nВыберите действие:",
        reply_markup=get_admin_main_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "admin_recent_requests")
async def cb_recent_requests(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return

    await callback.answer()
    requests = await get_recent_requests(limit=5)
    if not requests:
        await callback.message.answer("Заявок пока нет.")
        return

    lines = ["<b>📋 Последние 5 заявок:</b>\n"]
    for r in requests:
        client_label = r.get("client_name") or r.get("full_name") or "Без имени"
        uname = f"@{r['username']}" if r.get("username") else f"ID: {r['user_id']}"
        master = f" (Мастер: {r['master_name']})" if r.get("master_name") else ""
        date = r.get("created_at", "")
        lines.append(
            f"• <b>#{r['id']}</b> | {date}\n"
            f"  Клиент: {client_label} ({uname})\n"
            f"  Ветка: {r['branch']}{master}\n"
            f"  Фото: {r['photos_count']} шт.\n"
        )

    await callback.message.answer("\n".join(lines), parse_mode="HTML")


@router.callback_query(F.data == "admin_edit_texts")
async def cb_admin_edit_texts(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return

    await callback.answer()
    await callback.message.edit_text(
        "✏️ Выберите текст для редактирования:",
        reply_markup=get_admin_texts_kb(),
    )


@router.callback_query(F.data.startswith("edit_text_"))
async def cb_select_text_to_edit(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return

    await callback.answer()
    key_map = {
        "edit_text_welcome": "welcome",
        "edit_text_care_desc": "care_desc",
        "edit_text_portfolio": "portfolio",
    }
    key = key_map.get(callback.data)
    if not key:
        return

    await state.update_data(editing_text_key=key)
    await state.set_state(AdminState.waiting_for_text_value)
    await callback.message.answer(
        f"Отправьте новое значение для текста <code>{key}</code> следующим сообщением:",
        reply_markup=get_admin_cancel_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "admin_cancel_edit")
async def cb_cancel_edit(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer("Редактирование отменено")
    await state.clear()
    await callback.message.answer("Редактирование отменено.", reply_markup=get_admin_main_kb())


@router.message(AdminState.waiting_for_text_value, F.text, ~F.text.startswith("/"))
@router.message(AdminState.waiting_for_text_value, F.caption)
async def process_new_text_value(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return

    data = await state.get_data()
    key = data.get("editing_text_key")
    if not key:
        await state.clear()
        return

    new_value = message.text or message.caption or ""
    await set_custom_text(key, new_value)
    await state.clear()
    await message.answer(
        f"✅ Текст для <code>{key}</code> успешно обновлен!",
        reply_markup=get_admin_main_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "admin_close")
async def cb_admin_close(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.clear()
    await callback.message.delete()
