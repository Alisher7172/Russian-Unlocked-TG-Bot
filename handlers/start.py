from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from api.auth import generate_web_login_code
from database.crud import get_or_create_user
from keyboards.main_menu import get_main_menu_keyboard

router = Router(name="start_router")


@router.message(CommandStart())
async def handle_start(message: Message, session: AsyncSession, state: FSMContext):
    await state.clear()

    user = message.from_user
    if user:
        await get_or_create_user(
            session=session,
            telegram_id=user.id,
            username=user.username,
            full_name=user.full_name
        )

    welcome_text = (
        f"👋 <b>Welcome to Russian Unlocked, {user.first_name if user else 'Learner'}!</b>\n\n"
        "Unlock the Russian language with interactive practice:\n\n"
        "📘 <b>Grammar</b> — Active! Practice by level, category, or mixed quizzes\n"
        "🗣️ <b>Speaking</b> — <i>Coming Soon 🚀</i>\n"
        "✍️ <b>Writing</b> — <i>Coming Soon 🚀</i>\n"
        "📖 <b>Reading</b> — <i>Coming Soon 🚀</i>\n"
        "🎧 <b>Listening</b> — <i>Coming Soon 🚀</i>\n"
        "📚 <b>Books</b> — <i>Coming Soon 🚀</i>\n\n"
        "Tap <b>📘 Grammar</b> below to start a quiz or open <b>👤 My Profile</b> to track your progress!"
    )

    await message.answer(
        text=welcome_text,
        reply_markup=get_main_menu_keyboard(user.id if user else 0)
    )


@router.callback_query(F.data == "nav:main_menu")
async def handle_nav_main_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer()
    user = callback.from_user
    await callback.message.answer(
        "🏠 <b>Main Menu</b>\nTap <b>📘 Grammar</b> to start practicing or view your profile:",
        reply_markup=get_main_menu_keyboard(user.id if user else 0)
    )


@router.message(Command("weblogin"))
async def handle_weblogin(message: Message, session: AsyncSession):
    user = message.from_user
    if not user:
        return
    await get_or_create_user(session, user.id, user.username, user.full_name)
    code = generate_web_login_code(user.id, user.username, user.full_name)
    await message.answer(
        "🔐 <b>Web Login Code</b>\n\n"
        f"Enter this 6-digit code on the Russian Unlocked website to sync your Telegram progress:\n\n"
        f"<code>{code}</code>\n\n"
        "⏳ <i>This code expires in 5 minutes and can be used once.</i>"
    )
