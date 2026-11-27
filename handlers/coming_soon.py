from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

router = Router(name="coming_soon_router")


@router.message(F.text.in_({"📚 Books", "📚 Books (Coming Soon)"}))
async def handle_books_coming_soon(message: Message):
    await message.answer(
        "📚 <b>Russian Readers & Books</b>\n\n"
        "🚀 <i>This section is currently under development and will be available soon!</i>\n\n"
        "You will be able to read graded Russian classic stories, articles, and folklore with interactive translations. Stay tuned!"
    )


@router.callback_query(F.data.startswith("coming_soon:"))
async def handle_coming_soon_callback(callback: CallbackQuery):
    section = callback.data.split(":")[1].capitalize()
    await callback.answer(
        f"🚀 The {section} module is coming soon! Stay tuned.",
        show_alert=True
    )
