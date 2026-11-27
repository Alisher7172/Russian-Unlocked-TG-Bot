import time
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery

# Rate limiting: max requests per user within cooldown period
COOLDOWN_SECONDS = 0.5


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, cooldown: float = COOLDOWN_SECONDS):
        super().__init__()
        self.cooldown = cooldown
        self.user_timestamps: Dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        user = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        now = time.monotonic()
        last_time = self.user_timestamps.get(user.id, 0.0)

        if now - last_time < self.cooldown:
            if isinstance(event, CallbackQuery):
                await event.answer("⚠️ Please do not click so quickly!", show_alert=False)
            elif isinstance(event, Message):
                # Optionally warn or silently ignore flood
                pass
            return

        self.user_timestamps[user.id] = now

        # Periodic garbage collection of old cache entries
        if len(self.user_timestamps) > 10000:
            threshold = now - 60.0
            self.user_timestamps = {
                uid: ts for uid, ts in self.user_timestamps.items() if ts > threshold
            }

        return await handler(event, data)
