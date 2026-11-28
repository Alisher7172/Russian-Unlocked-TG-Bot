import html
import io
import os
import time
from typing import Optional
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, FSInputFile, URLInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from database import crud
from database.models import Question
from keyboards.quiz_kb import (
    get_grammar_menu_keyboard,
    get_grammar_categories_keyboard,
    get_question_count_keyboard,
    get_all_solved_keyboard,
    get_mcq_answer_keyboard,
    get_next_question_keyboard,
    get_post_quiz_keyboard
)
from services import (
    format_question_message,
    evaluate_question_answer,
    transcribe_and_evaluate_voice,
    format_quiz_summary
)

router = Router(name="quiz_router")


class QuizSessionState(StatesGroup):
    waiting_answer = State()
    viewing_explanation = State()


# ---------------------------------------------------------
# 1. Grammar Entry & Level Selection
# ---------------------------------------------------------

@router.message(F.text == "📘 Grammar")
async def handle_grammar_entry(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "📘 <b>Grammar Practice</b>\n\n"
        "Select your difficulty level to view categories and start a quiz, "
        "or tap <b>📊 Available Questions</b> to inspect the question bank:",
        reply_markup=get_grammar_menu_keyboard()
    )


@router.callback_query(F.data == "grammar:menu")
async def handle_grammar_menu_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer()
    await callback.message.edit_text(
        "📘 <b>Grammar Practice</b>\n\n"
        "Select your difficulty level to view categories and start a quiz, "
        "or tap <b>📊 Available Questions</b> to inspect the question bank:",
        reply_markup=get_grammar_menu_keyboard()
    )


@router.callback_query(F.data == "grammar:available")
async def handle_available_questions(callback: CallbackQuery, session: AsyncSession):
    await callback.answer()
    user_id = callback.from_user.id if callback.from_user else None
    summary = await crud.get_available_questions_summary(session, user_id=user_id)

    lines = [
        "📊 <b>Available Grammar Questions</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        f"📝 <b>Total Questions:</b> {summary['total']}",
        f"🆕 <b>Unsolved for You:</b> {summary['unsolved']}",
        "",
        "<b>By Level:</b>",
        f"• 🟢 Beginner: {summary['by_difficulty'].get('beginner', 0)}",
        f"• 🟡 Intermediate: {summary['by_difficulty'].get('intermediate', 0)}",
        f"• 🔴 Advanced: {summary['by_difficulty'].get('advanced', 0)}",
        ""
    ]

    by_cat = summary.get("by_category", {})
    if by_cat:
        lines.append("<b>By Category:</b>")
        for cat_name, info in by_cat.items():
            lines.append(
                f"• <b>{html.escape(cat_name)}:</b> {info['unsolved']} new / {info['total']} total "
                f"(🟢{info['beginner']} | 🟡{info['intermediate']} | 🔴{info['advanced']})"
            )
    else:
        lines.append("<i>No questions uploaded yet. Ask an administrator to upload an .xlsx bank!</i>")

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Back to Grammar Levels", callback_data="grammar:menu")]
        ]
    )
    await callback.message.edit_text("\n".join(lines), reply_markup=kb)


# ---------------------------------------------------------
# 2. Level -> Category / Mix Selection
# ---------------------------------------------------------

@router.callback_query(F.data.startswith("glevel:"))
async def handle_level_selection(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await callback.answer()
    difficulty = callback.data.split(":")[1]
    user_id = callback.from_user.id if callback.from_user else 0

    categories = await crud.get_categories_with_counts(
        session=session,
        user_id=user_id,
        difficulty=difficulty
    )

    level_label = "All Levels" if difficulty == "all" else difficulty.capitalize()

    if not categories:
        await callback.message.edit_text(
            f"⚠️ <b>No Questions Found ({level_label})</b>\n\n"
            f"There are currently no questions available for this level.\n"
            f"Please choose another level or check back later!",
            reply_markup=get_grammar_menu_keyboard()
        )
        return

    await state.update_data(difficulty=difficulty)
    await callback.message.edit_text(
        f"📘 <b>Grammar — {level_label}</b>\n\n"
        f"Pick a category below or choose <b>🎲 Mix All Categories</b>:",
        reply_markup=get_grammar_categories_keyboard(categories, difficulty)
    )


# ---------------------------------------------------------
# 3. Category / Mix -> Question Count Selection
# ---------------------------------------------------------

@router.callback_query(F.data.startswith("gcat:"))
async def handle_category_selection(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await callback.answer()
    _, difficulty, topic_key = callback.data.split(":")
    user_id = callback.from_user.id if callback.from_user else 0

    categories = await crud.get_categories_with_counts(
        session=session,
        user_id=user_id,
        difficulty=difficulty
    )

    if topic_key == "mix":
        cat_label = "Mix (All Categories)"
        unsolved_count = sum(c["unsolved"] for c in categories)
        total_count = sum(c["total"] for c in categories)
    else:
        topic_id = int(topic_key)
        match = next((c for c in categories if c["id"] == topic_id), None)
        if not match:
            await callback.message.edit_text(
                "⚠️ Category not found or has no questions for this level.",
                reply_markup=get_grammar_menu_keyboard()
            )
            return
        cat_label = match["name"]
        unsolved_count = match["unsolved"]
        total_count = match["total"]

    level_label = "All Levels" if difficulty == "all" else difficulty.capitalize()

    if unsolved_count == 0 and total_count > 0:
        await callback.message.edit_text(
            f"🎉 <b>All Done in {html.escape(cat_label)} ({level_label})!</b>\n\n"
            f"You have already solved all <b>{total_count}</b> available question(s) here.\n"
            f"You can practice them again or reset your solved progress:",
            reply_markup=get_all_solved_keyboard(difficulty, topic_key)
        )
        return

    await state.update_data(difficulty=difficulty, topic_key=topic_key, category_label=cat_label)
    await callback.message.edit_text(
        f"📘 <b>{html.escape(cat_label)}</b> | <i>{level_label}</i>\n"
        f"🆕 <b>{unsolved_count}</b> unsolved question(s) available.\n\n"
        f"How many questions would you like in this quiz?",
        reply_markup=get_question_count_keyboard(difficulty, topic_key, unsolved_count)
    )


@router.callback_query(F.data.startswith("gretry:"))
async def handle_retry_solved(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await callback.answer()
    _, difficulty, topic_key = callback.data.split(":")
    user_id = callback.from_user.id if callback.from_user else 0

    categories = await crud.get_categories_with_counts(session, user_id, difficulty)
    if topic_key == "mix":
        cat_label = "Mix (All Categories)"
        total_count = sum(c["total"] for c in categories)
    else:
        topic_id = int(topic_key)
        match = next((c for c in categories if c["id"] == topic_id), None)
        cat_label = match["name"] if match else "Grammar"
        total_count = match["total"] if match else 0

    if total_count == 0:
        await callback.message.edit_text("⚠️ No questions available.", reply_markup=get_grammar_menu_keyboard())
        return

    # Build count keyboard with include_solved=1
    preset_counts = [5, 10, 15, 20]
    row_buttons = [
        InlineKeyboardButton(
            text=f"📝 {n}",
            callback_data=f"gcount:{difficulty}:{topic_key}:{n}:1"
        )
        for n in preset_counts if n < total_count
    ]
    rows = []
    if row_buttons:
        rows.append(row_buttons)
    rows.append([
        InlineKeyboardButton(
            text=f"🔥 All ({total_count})",
            callback_data=f"gcount:{difficulty}:{topic_key}:{total_count}:1"
        )
    ])
    rows.append([InlineKeyboardButton(text="🔙 Change Category", callback_data=f"glevel:{difficulty}")])

    await state.update_data(difficulty=difficulty, topic_key=topic_key, category_label=cat_label)
    await callback.message.edit_text(
        f"🔄 <b>Practice Again: {html.escape(cat_label)}</b>\n"
        f"Total questions in pool: <b>{total_count}</b>\n\n"
        f"Choose the number of questions:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )


@router.callback_query(F.data.startswith("greset:"))
async def handle_reset_level_progress(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    _, difficulty, topic_key = callback.data.split(":")
    user_id = callback.from_user.id if callback.from_user else 0
    topic_id = None if topic_key == "mix" else int(topic_key)

    cleared = await crud.reset_user_solved_questions(
        session=session,
        user_id=user_id,
        difficulty=difficulty,
        topic_id=topic_id
    )
    await callback.answer(f"♻️ Reset {cleared} solved question(s)!", show_alert=True)

    # Re-open category count selection cleanly
    callback.data = f"gcat:{difficulty}:{topic_key}"
    await handle_category_selection(callback, session, state)


# ---------------------------------------------------------
# 4. Start Quiz & Question Dispatcher
# ---------------------------------------------------------

@router.callback_query(F.data.startswith("gcount:"))
async def handle_start_quiz_with_count(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await callback.answer()
    _, difficulty, topic_key, limit_str, include_solved_str = callback.data.split(":")
    limit = int(limit_str)
    exclude_solved = (include_solved_str == "0")
    topic_id = None if topic_key == "mix" else int(topic_key)
    user_id = callback.from_user.id if callback.from_user else 0

    if topic_id is not None:
        topic = await crud.get_topic_by_id(session, topic_id)
        cat_label = topic.name if topic else "Grammar"
    else:
        cat_label = "Mix (All Categories)"

    questions = await crud.get_questions_for_quiz(
        session=session,
        user_id=user_id,
        difficulty=difficulty,
        topic_id=topic_id,
        limit=limit,
        exclude_solved=exclude_solved
    )

    if not questions:
        await callback.message.edit_text(
            "⚠️ No matching questions found. Please try another selection.",
            reply_markup=get_grammar_menu_keyboard()
        )
        return

    q_data = [
        {
            "id": q.id,
            "topic_name": q.topic.name if q.topic else cat_label,
            "difficulty": q.difficulty,
            "question_type": q.question_type,
            "question_text": q.question_text,
            "media_ref": q.media_ref,
            "option_a": q.option_a,
            "option_b": q.option_b,
            "option_c": q.option_c,
            "option_d": q.option_d,
            "correct_answer": q.correct_answer,
            "explanation": q.explanation
        }
        for q in questions
    ]

    await state.update_data(
        difficulty=difficulty,
        topic_key=topic_key,
        topic_id=topic_id,
        category_label=cat_label,
        questions=q_data,
        current_index=0,
        correct_count=0,
        answers_data=[],
        start_time=time.time()
    )

    await send_current_question(callback.message, state, callback.bot)


async def send_current_question(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    q_list = data["questions"]
    idx = data["current_index"]
    q_info = q_list[idx]

    q_obj = Question(
        id=q_info["id"],
        difficulty=q_info["difficulty"],
        question_type=q_info["question_type"],
        question_text=q_info["question_text"],
        media_ref=q_info.get("media_ref"),
        option_a=q_info.get("option_a"),
        option_b=q_info.get("option_b"),
        option_c=q_info.get("option_c"),
        option_d=q_info.get("option_d"),
        correct_answer=q_info["correct_answer"],
        explanation=q_info.get("explanation")
    )

    media_ref = q_info.get("media_ref")
    if media_ref:
        local_path = os.path.join(settings.media_audio_dir, media_ref)
        if os.path.exists(local_path):
            try:
                audio_file = FSInputFile(local_path)
                await message.answer_voice(voice=audio_file, caption="🎧 <i>Listen to the audio clip:</i>")
            except Exception:
                await message.answer_audio(audio=audio_file, caption="🎧 <i>Listen to the audio clip:</i>")
        elif media_ref.startswith("http://") or media_ref.startswith("https://"):
            try:
                audio_file = URLInputFile(media_ref)
                await message.answer_audio(audio=audio_file, caption="🎧 <i>Listen to the audio clip:</i>")
            except Exception:
                pass
        else:
            try:
                await message.answer_voice(voice=media_ref, caption="🎧 <i>Listen to the audio clip:</i>")
            except Exception:
                pass

    text_msg = format_question_message(
        q_obj,
        idx,
        len(q_list),
        category_name=q_info.get("topic_name")
    )

    if q_obj.question_type in {"mcq", "audio_mcq"}:
        kb = get_mcq_answer_keyboard(q_obj.id)
        await message.answer(text_msg, reply_markup=kb)
    else:
        await message.answer(text_msg)

    await state.set_state(QuizSessionState.waiting_answer)


# ---------------------------------------------------------
# 5. Answer Handlers (MCQ, Text, Voice)
# ---------------------------------------------------------

async def _record_answer_and_prompt_next(
    state: FSMContext,
    session: AsyncSession,
    user_id: int,
    current_q: dict,
    submitted_value: str,
    is_correct: bool,
    feedback: str,
    idx: int,
    total_q: int
):
    if is_correct and user_id:
        await crud.mark_question_solved(session, user_id, current_q["id"])
        feedback += "\n\n✅ <i>Marked as solved!</i>"

    data = await state.get_data()
    correct_count = data["correct_count"] + (1 if is_correct else 0)
    answers_data = data["answers_data"]
    answers_data.append({
        "question_id": current_q["id"],
        "submitted_answer": submitted_value,
        "is_correct": is_correct
    })

    await state.update_data(correct_count=correct_count, answers_data=answers_data)
    await state.set_state(QuizSessionState.viewing_explanation)

    is_last = (idx + 1 >= total_q)
    kb = get_next_question_keyboard(
        question_id=current_q["id"],
        is_last=is_last,
        is_marked_done=is_correct
    )
    return feedback, kb


@router.callback_query(QuizSessionState.waiting_answer, F.data.startswith("ans:"))
async def handle_mcq_answer(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await callback.answer()
    parts = callback.data.split(":")
    question_id = int(parts[1])
    submitted_option = parts[2]

    data = await state.get_data()
    q_list = data["questions"]
    idx = data["current_index"]
    current_q = q_list[idx]

    if current_q["id"] != question_id:
        return

    q_obj = Question(
        id=current_q["id"],
        difficulty=current_q["difficulty"],
        question_type=current_q["question_type"],
        question_text=current_q["question_text"],
        correct_answer=current_q["correct_answer"],
        explanation=current_q.get("explanation")
    )
    is_correct, feedback = evaluate_question_answer(submitted_option, q_obj)

    user_id = callback.from_user.id if callback.from_user else 0
    feedback, kb = await _record_answer_and_prompt_next(
        state, session, user_id, current_q, submitted_option, is_correct, feedback, idx, len(q_list)
    )
    await callback.message.edit_text(text=feedback, reply_markup=kb)


@router.message(QuizSessionState.waiting_answer, F.text)
async def handle_text_answer(message: Message, session: AsyncSession, state: FSMContext):
    data = await state.get_data()
    q_list = data["questions"]
    idx = data["current_index"]
    current_q = q_list[idx]

    if current_q["question_type"] != "text_input":
        return

    q_obj = Question(
        id=current_q["id"],
        difficulty=current_q["difficulty"],
        question_type=current_q["question_type"],
        question_text=current_q["question_text"],
        correct_answer=current_q["correct_answer"],
        explanation=current_q.get("explanation")
    )
    is_correct, feedback = evaluate_question_answer(message.text, q_obj)

    user_id = message.from_user.id if message.from_user else 0
    feedback, kb = await _record_answer_and_prompt_next(
        state, session, user_id, current_q, message.text, is_correct, feedback, idx, len(q_list)
    )
    await message.answer(text=feedback, reply_markup=kb)


@router.message(QuizSessionState.waiting_answer, F.voice)
async def handle_voice_answer(message: Message, session: AsyncSession, state: FSMContext, bot: Bot):
    data = await state.get_data()
    q_list = data["questions"]
    idx = data["current_index"]
    current_q = q_list[idx]

    file_io = io.BytesIO()
    await bot.download(message.voice, destination=file_io)
    voice_bytes = file_io.getvalue()

    is_correct, feedback, transcribed = await transcribe_and_evaluate_voice(
        voice_bytes=voice_bytes,
        target_phrase=current_q["correct_answer"]
    )

    user_id = message.from_user.id if message.from_user else 0
    feedback, kb = await _record_answer_and_prompt_next(
        state, session, user_id, current_q, transcribed or "[Voice Note]", is_correct, feedback, idx, len(q_list)
    )
    await message.answer(text=feedback, reply_markup=kb)


@router.callback_query(QuizSessionState.viewing_explanation, F.data.startswith("quiz:mark_done:"))
async def handle_manual_mark_done(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    question_id = int(callback.data.split(":")[2])
    user_id = callback.from_user.id if callback.from_user else 0
    if user_id:
        await crud.mark_question_solved(session, user_id, question_id)
    await callback.answer("✅ Marked as done! This question won't repeat.", show_alert=False)

    data = await state.get_data()
    idx = data["current_index"]
    is_last = (idx + 1 >= len(data["questions"]))
    await callback.message.edit_reply_markup(
        reply_markup=get_next_question_keyboard(
            question_id=question_id,
            is_last=is_last,
            is_marked_done=True
        )
    )


# ---------------------------------------------------------
# 6. Next Question & Quiz Completion
# ---------------------------------------------------------

@router.callback_query(QuizSessionState.viewing_explanation, F.data == "quiz:next")
async def handle_quiz_next(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    idx = data["current_index"] + 1
    q_list = data["questions"]

    if idx < len(q_list):
        await state.update_data(current_index=idx)
        await send_current_question(callback.message, state, callback.bot)
    else:
        elapsed = time.time() - data.get("start_time", time.time())
        cat_label = data.get("category_label", "Grammar")
        difficulty = data["difficulty"]
        topic_id = data.get("topic_id")
        topic_key = data.get("topic_key", "mix")
        total_q = len(q_list)
        correct_count = data["correct_count"]

        user = callback.from_user
        if user:
            await crud.save_quiz_result(
                session=session,
                user_id=user.id,
                topic_id=topic_id,
                category=cat_label,
                difficulty=difficulty,
                total_questions=total_q,
                correct_answers=correct_count,
                time_elapsed_seconds=elapsed,
                answers_data=data["answers_data"]
            )

        summary_text = format_quiz_summary(
            category=cat_label,
            difficulty=difficulty,
            total_questions=total_q,
            correct_count=correct_count,
            elapsed_seconds=elapsed
        )

        await callback.message.answer(
            text=summary_text,
            reply_markup=get_post_quiz_keyboard(difficulty, topic_key)
        )
        await state.clear()


@router.callback_query(F.data == "quiz:cancel")
async def handle_quiz_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer("Quiz cancelled.")
    await callback.message.edit_text("⏹️ <i>Quiz session ended. You can start a new session anytime from 📘 Grammar!</i>")
