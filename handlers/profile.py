from aiogram import Router, F
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession
from database.crud import get_user_statistics, get_or_create_user
from keyboards.main_menu import get_category_inline_keyboard

router = Router(name="profile_router")


@router.message(F.text.in_({"👤 My Profile", "⚙️ My Profile", "⚙️ Settings / My Profile"}))
async def handle_user_profile(message: Message, session: AsyncSession):
    user = message.from_user
    if not user:
        return

    # Ensure user exists
    await get_or_create_user(session, user.id, user.username, user.full_name)

    stats = await get_user_statistics(session, user.id)

    total_quizzes = stats["total_quizzes"]
    total_q = stats["total_questions"]
    total_corr = stats["total_correct"]
    acc = stats["accuracy"]
    categories = stats["categories"]

    lines = [
        f"👤 <b>Learning Profile: {user.first_name}</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        f"📊 <b>Quizzes Completed:</b> {total_quizzes}",
        f"📝 <b>Questions Answered:</b> {total_q}",
        f"🎯 <b>Overall Accuracy:</b> {acc}% ({total_corr}/{total_q})",
        ""
    ]

    if categories:
        lines.append("<b>Skill Breakdown:</b>")
        for cat, data in categories.items():
            lines.append(f"• <b>{cat.capitalize()}:</b> {data['quizzes']} quizzes, avg accuracy: {data['avg_accuracy']}%")
        lines.append("")
    else:
        lines.append("<i>No quizzes completed yet. Start your first practice session below!</i>\n")

    lines.append("Ready to practice? Choose a module:")

    await message.answer(
        "\n".join(lines),
        reply_markup=get_category_inline_keyboard()
    )
