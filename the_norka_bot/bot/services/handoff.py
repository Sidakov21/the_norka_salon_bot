from typing import Optional
from pathlib import Path
from aiogram import Bot
from aiogram.types import FSInputFile, InputMediaPhoto

from bot.config import settings
from bot.database.queries import save_request


async def send_price_files(bot: Bot, chat_id: int) -> None:
    media_dir = settings.media_path
    smolenskaya = media_dir / "price_smolenskaya.pdf"
    tulskaya = media_dir / "price_tulskaya.pdf"

    sent = False
    for price_path, caption in [
        (smolenskaya, "📍 Прайс — филиал м. Смоленская"),
        (tulskaya, "📍 Прайс — филиал м. Тульская"),
    ]:
        if price_path.exists():
            await bot.send_document(
                chat_id=chat_id,
                document=FSInputFile(price_path),
                caption=caption,
            )
            sent = True

    if not sent:
        await bot.send_message(
            chat_id=chat_id,
            text="📄 *Прайс-листы филиалов:*\n• м. Смоленская (Трубниковский пер., 4, стр. 2)\n• м. Тульская (Автозаводская, 26/1)\n\n*(Файлы прайсов будут загружены в ближайшее время)*",
            parse_mode="Markdown",
        )


async def send_handoff_to_admins(
    bot: Bot,
    user_id: int,
    username: Optional[str],
    full_name: Optional[str],
    client_name: str,
    branch: str,
    master_name: Optional[str] = None,
    is_returning: Optional[bool] = None,
    hair_history: Optional[str] = None,
    photo_file_ids: Optional[list[str]] = None,
) -> None:
    photos = photo_file_ids or []
    
    # Сохраняем в БД
    await save_request(
        user_id=user_id,
        branch=branch,
        master_name=master_name,
        is_returning=is_returning,
        hair_history=hair_history,
        photos_count=len(photos),
    )

    user_link = f"@{username}" if username else f'<a href="tg://user?id={user_id}">{full_name or "Клиент"}</a>'
    returning_str = "Не указано"
    if is_returning is True:
        returning_str = "Постоянный клиент (уже была)"
    elif is_returning is False:
        returning_str = "Новый клиент (впервые)"

    card_text = (
        "<b>🔔 Новая заявка из бота!</b>\n\n"
        f"<b>Имя клиента:</b> {client_name}\n"
        f"<b>Telegram:</b> {user_link} (ID: <code>{user_id}</code>)\n"
        f"<b>Направление / Ветка:</b> {branch}\n"
    )

    if master_name:
        card_text += f"<b>Желаемый мастер:</b> {master_name}\n"

    card_text += f"<b>Статус клиента:</b> {returning_str}\n"

    if hair_history:
        card_text += f"\n<b>История / комментарий:</b>\n{hair_history}\n"

    if photos:
        card_text += f"\n<b>Прикреплено фото:</b> {len(photos)} шт."

    target_chat = settings.MANAGER_CHAT_ID

    async def _send_to(chat_id: int) -> None:
        if photos:
            if len(photos) == 1:
                await bot.send_photo(
                    chat_id=chat_id,
                    photo=photos[0],
                    caption=card_text,
                    parse_mode="HTML",
                )
            else:
                media_group = [
                    InputMediaPhoto(media=pid, caption=card_text if idx == 0 else None, parse_mode="HTML" if idx == 0 else None)
                    for idx, pid in enumerate(photos[:10])
                ]
                await bot.send_media_group(chat_id=chat_id, media=media_group)
        else:
            await bot.send_message(
                chat_id=chat_id,
                text=card_text,
                parse_mode="HTML",
            )

    sent = False
    if target_chat is not None:
        try:
            await _send_to(target_chat)
            sent = True
        except Exception as e:
            print(f"Не удалось отправить карточку в MANAGER_CHAT_ID={target_chat}: {e}")

    if not sent:
        # Запасной вариант: отправляем админам из ADMIN_IDS
        for admin_id in settings.admin_ids_list:
            try:
                await _send_to(admin_id)
                print(f"Карточка заявки отправлена админу {admin_id}")
                break
            except Exception as e2:
                print(f"Не удалось отправить админу {admin_id}: {e2}")
