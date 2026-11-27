from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from database.crud import get_or_create_user
from keyboards.main_menu import get_main_menu_keyboard, get_category_inline_keyboard

router = Router(name="start_router")


@router.message(CommandStart())
async def handle_start(message: Message, session: AsyncSession, state: FSMContext):
    # Clear any active FSM state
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
        "Unlock the Russian language through focused, interactive practice modules:\n\n"
        "🗣️ <b>Speaking</b> — Voice pronunciation & conversational prompts\n"
        "✍️ <b>Writing</b> — Free-text Russian sentence construction & grammar\n"
        "📖 <b>Reading</b> — Reading comprehension & vocabulary quizzes\n"
        "🎧 <b>Listening</b> — Audio comprehension & dialogue training\n"
        "📚 <b>Books</b> — Graded Russian readers <i>(Coming Soon 🚀)</i>\n\n"
        "Select a skill category below or open <b>👤 My Profile</b> to track your progress!"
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
        "🏠 <b>Main Menu</b>\nChoose a practice category or view your profile:",
        reply_markup=get_main_menu_keyboard(user.id if user else 0)
    )
