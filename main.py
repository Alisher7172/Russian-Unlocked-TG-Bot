import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeDefault

from config.settings import settings
from database.connection import init_db, async_session_factory
from middlewares import DbSessionMiddleware, ThrottlingMiddleware
from handlers import (
    start_router,
    coming_soon_router,
    profile_router,
    admin_router,
    quiz_router
)

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("russian_unlocked")


async def set_bot_commands(bot: Bot) -> None:
    """Sets Telegram command suggestions in the chat menu."""
    commands = [
        BotCommand(command="start", description="Start bot & show main menu"),
        BotCommand(command="profile", description="View your learning progress & statistics"),
        BotCommand(command="admin", description="Admin control panel (admins only)")
    ]
    await bot.set_my_commands(commands, scope=BotCommandScopeDefault())


async def main() -> None:
    logger.info("Initializing Russian Unlocked Bot...")

    # 1. Initialize SQLite Database & tables
    await init_db()
    logger.info("Database initialized with WAL mode.")

    # 2. Check Bot Token
    if not settings.bot_token or settings.bot_token == "YOUR_BOT_TOKEN_HERE":
        logger.warning(
            "BOT_TOKEN is not configured! Please provide a valid token in the .env file before polling."
        )

    # 3. Create Bot and Dispatcher
    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    # 4. Register Global Middlewares
    dp.update.middleware(ThrottlingMiddleware(cooldown=0.3))
    dp.update.middleware(DbSessionMiddleware(session_pool=async_session_factory))

    # 5. Register Routers
    # Specific handlers first, general quiz and fallback handlers last
    dp.include_router(start_router)
    dp.include_router(coming_soon_router)
    dp.include_router(profile_router)
    dp.include_router(admin_router)
    dp.include_router(quiz_router)

    logger.info("Routers and middlewares registered successfully.")

    # 6. Set commands menu
    try:
        await set_bot_commands(bot)
    except Exception as e:
        logger.warning(f"Could not set bot commands: {e}")

    # 7. Start Long Polling
    logger.info("Russian Unlocked Bot is ready and listening for events...")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot execution terminated.")
