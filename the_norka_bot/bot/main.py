import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, BotCommandScopeChat, BotCommandScopeDefault

from bot.config import settings
from bot.database.db import init_db
from bot.handlers import common, care_haircut, coloring, specific_master, admin, fallback


async def main() -> None:
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        stream=sys.stdout,
    )
    logger = logging.getLogger("the_norka_bot")
    logger.info("Инициализация базы данных SQLite...")
    await init_db()

    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    # Подключаем роутеры
    dp.include_router(admin.router)
    dp.include_router(common.router)
    dp.include_router(care_haircut.router)
    dp.include_router(coloring.router)
    dp.include_router(specific_master.router)
    dp.include_router(fallback.router)

    # Команды по кнопке меню в Telegram: /start — всем,
    # /admin — только персонально админам из ADMIN_IDS.
    try:
        await bot.set_my_commands(
            [BotCommand(command="start", description="🏠 Главное меню")],
            scope=BotCommandScopeDefault(),
        )
        for admin_id in settings.admin_ids_list:
            await bot.set_my_commands(
                [
                    BotCommand(command="start", description="🏠 Главное меню"),
                    BotCommand(command="admin", description="🛠 Админ-панель"),
                ],
                scope=BotCommandScopeChat(chat_id=admin_id),
            )
    except Exception as e:
        logger.warning(f"Не удалось установить команды бота: {e}")

    logger.info("Запуск поллинга Telegram-бота «The Norka»...")
    await bot.delete_webhook(drop_pending_updates=False)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("Бот остановлен.")
