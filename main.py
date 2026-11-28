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
        BotCommand(command="weblogin", description="Get a 6-digit code to sync with the website"),
        BotCommand(command="admin", description="Admin control panel (admins only)")
    ]
    await bot.set_my_commands(commands, scope=BotCommandScopeDefault())


async def run_web_api_isolated() -> None:
    """
    Runs the local FastAPI server in an isolated background task.
    Any failure here is logged and contained so the Telegram bot continues running unaffected.
    """
    try:
        import uvicorn
        from api.server import app

        config = uvicorn.Config(
            app=app,
            host=settings.web_api_host,
            port=settings.web_api_port,
            log_level="warning",
            access_log=False
        )
        server = uvicorn.Server(config)
        logger.info(
            f"Local Web API listening on http://{settings.web_api_host}:{settings.web_api_port}"
        )
        await server.serve()
    except asyncio.CancelledError:
        logger.info("Local Web API stopped.")
    except Exception as exc:
        logger.error(
            f"Local Web API encountered an error ({exc}). Telegram bot remains fully operational."
        )


async def main() -> None:
    logger.info("Initializing Russian Unlocked Bot...")

    await init_db()
    logger.info("Database initialized with WAL mode.")

    if not settings.bot_token or settings.bot_token == "YOUR_BOT_TOKEN_HERE":
        logger.warning(
            "BOT_TOKEN is not configured! Please provide a valid token in the .env file before polling."
        )

    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    dp.update.middleware(ThrottlingMiddleware(cooldown=0.3))
    dp.update.middleware(DbSessionMiddleware(session_pool=async_session_factory))

    dp.include_router(start_router)
    dp.include_router(coming_soon_router)
    dp.include_router(profile_router)
    dp.include_router(admin_router)
    dp.include_router(quiz_router)

    logger.info("Routers and middlewares registered successfully.")

    try:
        await set_bot_commands(bot)
    except Exception as e:
        logger.warning(f"Could not set bot commands: {e}")

    # Launch Web API in an isolated background task if enabled
    web_task = None
    if settings.enable_web_api:
        web_task = asyncio.create_task(run_web_api_isolated())
    else:
        logger.info("Local Web API is disabled (ENABLE_WEB_API=false). Bot-only mode active.")

    logger.info("Russian Unlocked Bot is ready and listening for events...")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        if web_task and not web_task.done():
            web_task.cancel()
            try:
                await web_task
            except asyncio.CancelledError:
                pass
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot execution terminated.")
