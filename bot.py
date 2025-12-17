import asyncio
import logging
import os
from logging.handlers import RotatingFileHandler
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config_reader import BOT_TOKEN
import database.sqlite_db as db
import handlers.user_handlers as user_handlers
import handlers.admin_handlers as admin_handlers
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

def setup_logging():
    if not os.path.exists("logs"):
        os.makedirs("logs")

    log_format = "%(asctime)s - %(levelname)s - %(name)s - %(message)s"
    
    logging.basicConfig(
        level=logging.INFO, 
        format=log_format,
        handlers=[
            # Вивід у консоль
            logging.StreamHandler(),
            # Вивід у файл (макс 5 МБ, зберігаємо 2 попередні файли)
            RotatingFileHandler("logs/bot.log", maxBytes=5*1024*1024, backupCount=2, encoding="utf-8")
        ]
    )
    
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)

async def main():
    setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("🚀 Запуск бота...")

    try:
        await db.db_start()
        logger.info("✅ База даних підключена")
    except Exception as e:
        logger.critical(f"❌ Помилка підключення БД: {e}")
        return

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher(storage=MemoryStorage())
    
    dp.include_router(admin_handlers.admin_router)
    dp.include_router(user_handlers.user_router)

    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот вимкнено.")