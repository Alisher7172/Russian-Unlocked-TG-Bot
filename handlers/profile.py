import html
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from sqlalchemy.ext.asyncio import AsyncSession
from database.crud import get_user_statistics, get_or_create_user, reset_user_solved_questions

router = Router(name="profile_router")


def get_profile_keyboard(has_solved: bool) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="📘 Start Grammar Quiz", callback_data="grammar:menu")]
    ]
    if has_solved:
        rows.append([
            InlineKeyboardButton(text="🔄 Reset Solved Questions", callback_data="profile:reset_ask")
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _format_profile_text(first_name: str, stats: dict) -> tuple[str, bool]:
    total_quizzes = stats["total_quizzes"]
    total_q = stats["total_questions"]
    total_corr = stats["total_correct"]
    acc = stats["accuracy"]
    categories = stats["categories"]
    grammar_progress = stats.get("grammar_progress", {})

    lines = [
        f"👤 <b>Learning Profile: {html.escape(first_name)}</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        f"📊 <b>Quizzes Completed:</b> {total_quizzes}",
        f"📝 <b>Questions Answered:</b> {total_q}",
        f"🎯 <b>Overall Accuracy:</b> {acc}% ({total_corr}/{total_q})",
        ""
    ]

    total_solved = 0
    if grammar_progress:
        lines.append("<b>📘 Grammar Mastery by Level:</b>")
        level_emojis = {"beginner": "🟢", "intermediate": "🟡", "advanced": "🔴"}
        for diff in ("beginner", "intermediate", "advanced"):
            info = grammar_progress.get(diff, {"solved": 0, "total": 0})
            total_solved += info["solved"]
            pct = (info["solved"] / info["total"] * 100.0) if info["total"] > 0 else 0.0
            lines.append(
                f"{level_emojis[diff]} <b>{diff.capitalize()}:</b> "
                f"{info['solved']}/{info['total']} solved ({pct:.0f}%)"
            )
        lines.append("")

    if categories:
        lines.append("<b>Category Breakdown:</b>")
        for cat, data in categories.items():
            lines.append(
                f"• <b>{html.escape(str(cat))}:</b> {data['quizzes']} quizzes, "
                f"avg accuracy: {data['avg_accuracy']}%"
            )
        lines.append("")
    else:
        lines.append("<i>No quizzes completed yet. Start your first Grammar quiz below!</i>\n")

    return "\n".join(lines), (total_solved > 0)


@router.message(Command("profile"))
@router.message(F.text.in_({"👤 My Profile", "⚙️ My Profile", "⚙️ Settings / My Profile"}))
async def handle_user_profile(message: Message, session: AsyncSession):
    user = message.from_user
    if not user:
        return

    await get_or_create_user(session, user.id, user.username, user.full_name)
    stats = await get_user_statistics(session, user.id)
    text, has_solved = _format_profile_text(user.first_name or "Learner", stats)

    await message.answer(text, reply_markup=get_profile_keyboard(has_solved))


@router.callback_query(F.data == "profile:view")
async def handle_profile_callback(callback: CallbackQuery, session: AsyncSession):
    await callback.answer()
    user = callback.from_user
    if not user:
        return
    stats = await get_user_statistics(session, user.id)
    text, has_solved = _format_profile_text(user.first_name or "Learner", stats)
    await callback.message.edit_text(text, reply_markup=get_profile_keyboard(has_solved))


@router.callback_query(F.data == "profile:reset_ask")
async def handle_profile_reset_ask(callback: CallbackQuery):
    await callback.answer()
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Yes, Reset All", callback_data="profile:reset_confirm"),
                InlineKeyboardButton(text="❌ Cancel", callback_data="profile:view")
            ]
        ]
    )
    await callback.message.edit_text(
        "⚠️ <b>Reset Solved Questions?</b>\n\n"
        "This will clear your solved-question markers across all Grammar levels so you can practice all questions again. "
        "Your quiz history and statistics will remain intact.",
        reply_markup=kb
    )


@router.callback_query(F.data == "profile:reset_confirm")
async def handle_profile_reset_confirm(callback: CallbackQuery, session: AsyncSession):
    user = callback.from_user
    if not user:
        return
    cleared = await reset_user_solved_questions(session, user.id)
    await callback.answer(f"Reset {cleared} solved question(s).", show_alert=True)
    stats = await get_user_statistics(session, user.id)
    text, has_solved = _format_profile_text(user.first_name or "Learner", stats)
    await callback.message.edit_text(text, reply_markup=get_profile_keyboard(has_solved))
