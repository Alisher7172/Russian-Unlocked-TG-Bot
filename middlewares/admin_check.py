from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from config.settings import settings


class AdminCheckMiddleware(BaseMiddleware):
    """
    Ensures that only users present in settings.admin_ids can execute
    admin-router events.
    """
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        user = data.get("event_from_user")
        if not user or user.id not in settings.admin_ids:
            if isinstance(event, CallbackQuery):
                await event.answer("⛔ Access denied: Administrator permissions required.", show_alert=True)
            elif isinstance(event, Message):
                await event.answer("⛔ <b>Access Denied</b>: This command is restricted to administrators.")
            return

        return await handler(event, data)
