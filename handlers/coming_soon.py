from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

router = Router(name="coming_soon_router")

COMING_SOON_TEXTS = {
    "🗣️ Speaking (Coming Soon)": ("🗣️ Speaking Practice", "Interactive voice & pronunciation training is under development and will be released soon!"),
    "🗣️ Speaking": ("🗣️ Speaking Practice", "Interactive voice & pronunciation training is under development and will be released soon!"),
    "✍️ Writing (Coming Soon)": ("✍️ Writing Practice", "Dedicated Russian writing & composition exercises are under development and will be released soon!"),
    "✍️ Writing": ("✍️ Writing Practice", "Dedicated Russian writing & composition exercises are under development and will be released soon!"),
    "📖 Reading (Coming Soon)": ("📖 Reading Comprehension", "Guided Russian reading passages and comprehension drills are under development and will be released soon!"),
    "📖 Reading": ("📖 Reading Comprehension", "Guided Russian reading passages and comprehension drills are under development and will be released soon!"),
    "🎧 Listening (Coming Soon)": ("🎧 Listening Practice", "Audio dialogue comprehension training is under development and will be released soon!"),
    "🎧 Listening": ("🎧 Listening Practice", "Audio dialogue comprehension training is under development and will be released soon!"),
    "📚 Books (Coming Soon)": ("📚 Russian Readers & Books", "Graded Russian stories, articles, and folklore with interactive translations are under development and will be released soon!"),
    "📚 Books": ("📚 Russian Readers & Books", "Graded Russian stories, articles, and folklore with interactive translations are under development and will be released soon!")
}


@router.message(F.text.in_(COMING_SOON_TEXTS.keys()))
async def handle_module_coming_soon(message: Message):
    title, desc = COMING_SOON_TEXTS[message.text]
    await message.answer(
        f"<b>{title}</b>\n\n"
        f"🚀 <i>This section is currently under development and will be available soon!</i>\n\n"
        f"{desc}\n\n"
        f"In the meantime, check out <b>📘 Grammar</b> to keep practicing!"
    )


@router.callback_query(F.data.startswith("coming_soon:"))
async def handle_coming_soon_callback(callback: CallbackQuery):
    section = callback.data.split(":")[1].capitalize()
    await callback.answer(
        f"🚀 The {section} module is coming soon! Stay tuned.",
        show_alert=True
    )
