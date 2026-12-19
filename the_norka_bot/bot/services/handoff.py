import logging
from typing import Optional
from pathlib import Path
from aiogram import Bot
from aiogram.types import FSInputFile, InputMediaPhoto

from bot.config import settings
from bot.database.queries import save_request

logger = logging.getLogger(__name__)

# Кэш file_id уже загруженных прайсов: {ключ: file_id}.
# Ключ включает путь, mtime и размер файла — если PDF на сервере
# заменят, ключ изменится и файл переотправится по-новому.
# Повторная отправка по file_id не загружает байты файла заново,
# поэтому прайс уходит практически мгновенно.
_price_file_id_cache: dict[str, str] = {}


def _price_caption(price_path: Path) -> str:
    name = price_path.name.lower()
    if "smolenskaya" in name or "смоленск" in name:
        return "📍 Прайс — филиал м. Смоленская"
    if "tulskaya" in name or "тульск" in name:
        return "📍 Прайс — филиал м. Тульская"
    return f"📄 Прайс: {price_path.name}"


def _price_cache_key(price_path: Path) -> Optional[str]:
    try:
        stat = price_path.stat()
    except OSError:
        return None
    return f"{price_path.resolve()}:{stat.st_mtime_ns}:{stat.st_size}"


async def _send_price_file(bot: Bot, chat_id: int, price_path: Path) -> None:
    caption = _price_caption(price_path)
    cache_key = _price_cache_key(price_path)

    cached_file_id = _price_file_id_cache.get(cache_key) if cache_key else None
    if cached_file_id:
        await bot.send_document(
            chat_id=chat_id,
            document=cached_file_id,
            caption=caption,
        )
        return

    message = await bot.send_document(
        chat_id=chat_id,
        document=FSInputFile(price_path),
        caption=caption,
    )
    if cache_key and message.document:
        _price_file_id_cache[cache_key] = message.document.file_id


async def send_price_files(bot: Bot, chat_id: int) -> None:
    media_dir = settings.media_path
    price_files = sorted(media_dir.glob("*.pdf")) if media_dir.is_dir() else []

    if not price_files:
        await bot.send_message(
            chat_id=chat_id,
            text="📄 *Прайс-листы временно недоступны.*",
            parse_mode="Markdown",
        )
        return

    # Уведомляем пользователя перед отправкой крупных файлов.
    await bot.send_message(
        chat_id=chat_id,
        text="🌻 *Отправляю файлы по филиалам...*\n\nЗагрузка может занять несколько минут.",
        parse_mode="Markdown",
    )

    for price_path in price_files:
        await _send_price_file(bot, chat_id, price_path)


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
) -> bool:
    photos = photo_file_ids or []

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
        except Exception:
            logger.exception(
                "Не удалось отправить карточку заявки в MANAGER_CHAT_ID=%s",
                target_chat,
            )

    if not sent:
        # Запасной вариант: отправляем админам из ADMIN_IDS
        for admin_id in settings.admin_ids_list:
            try:
                await _send_to(admin_id)
                sent = True
                break
            except Exception:
                logger.exception(
                    "Не удалось отправить карточку заявки админу %s",
                    admin_id,
                )

    if not sent:
        logger.error(
            "Заявка пользователя %s не доставлена ни одному администратору",
            user_id,
        )
        return False

    await save_request(
        user_id=user_id,
        branch=branch,
        master_name=master_name,
        is_returning=is_returning,
        hair_history=hair_history,
        photos_count=len(photos),
    )
    return True
