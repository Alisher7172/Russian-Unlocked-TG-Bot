import os
import io
import time
from typing import Dict, Any, List, Optional
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, FSInputFile, URLInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from database import crud
from keyboards.main_menu import get_category_inline_keyboard
from keyboards.quiz_kb import (
    get_topics_keyboard,
    get_difficulty_keyboard,
    get_mcq_answer_keyboard,
    get_next_question_keyboard,
    get_post_quiz_keyboard
)
from services import (
    format_question_message,
    evaluate_question_answer,
    evaluate_free_text_answer,
    transcribe_and_evaluate_voice,
    format_quiz_summary
)

router = Router(name="quiz_router")


class QuizSessionState(StatesGroup):
    waiting_answer = State()
    viewing_explanation = State()


# ---------------------------------------------------------
# 1. Category Selection Trigger
# ---------------------------------------------------------

CATEGORY_MAP = {
    "🗣️ Speaking": "speaking",
    "✍️ Writing": "writing",
    "📖 Reading": "reading",
    "🎧 Listening": "listening"
}


@router.message(F.text.in_(CATEGORY_MAP.keys()))
async def handle_category_text_selection(message: Message, session: AsyncSession, state: FSMContext):
    category = CATEGORY_MAP[message.text]
    await initiate_category_topics(message, session, state, category)


@router.callback_query(F.data.startswith("cat:"))
async def handle_category_callback(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await callback.answer()
    category = callback.data.split(":")[1]
    await initiate_category_topics(callback.message, session, state, category)


@router.callback_query(F.data == "nav:categories")
@router.callback_query(F.data.startswith("nav:categories:"))
async def handle_back_to_topics(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await callback.answer()
    parts = callback.data.split(":")
    category = parts[2] if len(parts) > 2 else None
    if not category:
        data = await state.get_data()
        category = data.get("category")

    if category:
        await initiate_category_topics(callback.message, session, state, category, edit=True)
    else:
        await state.clear()
        await callback.message.edit_text(
            "📚 <b>Select a Skill Category:</b>",
            reply_markup=get_category_inline_keyboard()
        )


async def initiate_category_topics(
    target_msg: Message,
    session: AsyncSession,
    state: FSMContext,
    category: str,
    edit: bool = False
):
    await state.clear()
    topics = await crud.get_active_topics(session, category)

    category_names = {
        "speaking": "🗣️ Speaking",
        "writing": "✍️ Writing",
        "reading": "📖 Reading",
        "listening": "🎧 Listening"
    }
    cat_label = category_names.get(category, category.capitalize())

    if not topics:
        text = (
            f"ℹ️ <b>{cat_label}</b>\n\n"
            f"No active topics are currently available for this section.\n"
            f"Please check back soon or try another module!"
        )
        if edit:
            await target_msg.edit_text(text, reply_markup=None)
        else:
            await target_msg.answer(text, reply_markup=None)
        return

    await state.update_data(category=category)
    text = (
        f"<b>{cat_label} — Select a Topic:</b>\n"
        f"Choose a specific skill or grammar area to practice:"
    )
    kb = get_topics_keyboard(topics, category)
    if edit:
        await target_msg.edit_text(text, reply_markup=kb)
    else:
        await target_msg.answer(text, reply_markup=kb)


# ---------------------------------------------------------
# 2. Topic & Difficulty Selection
# ---------------------------------------------------------

@router.callback_query(F.data.startswith("topic:"))
async def handle_topic_selection(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await callback.answer()
    topic_id = int(callback.data.split(":")[1])
    topic = await crud.get_topic_by_id(session, topic_id)

    if not topic:
        await callback.message.answer("Topic not found. Please choose again.")
        return

    await state.update_data(topic_id=topic.id, topic_name=topic.name, category=topic.category)

    await callback.message.edit_text(
        f"📌 <b>Topic: {topic.name}</b>\n\n"
        f"Select your difficulty tier to begin:",
        reply_markup=get_difficulty_keyboard(topic.id, category=topic.category)
    )


@router.callback_query(F.data.startswith("diff:"))
async def handle_difficulty_selection(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await callback.answer()
    parts = callback.data.split(":")
    topic_id = int(parts[1])
    difficulty = parts[2]

    topic = await crud.get_topic_by_id(session, topic_id)
    category = topic.category if topic else "reading"

    # Fetch questions
    questions = await crud.get_questions_for_quiz(
        session=session,
        category=category,
        topic_id=topic_id,
        difficulty=difficulty,
        limit=settings.quiz_questions_per_session
    )

    if not questions:
        await callback.message.answer(
            f"⚠️ <b>No Questions Found</b>\n"
            f"There are currently no {difficulty} questions available for <i>{topic.name if topic else 'this topic'}</i>.\n"
            f"Please select another difficulty or topic.",
            reply_markup=get_difficulty_keyboard(topic_id, category=category)
        )
        return

    # Convert questions to serializable dictionary for FSM state storage
    q_data = [
        {
            "id": q.id,
            "category": q.category,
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
        category=category,
        topic_id=topic_id,
        difficulty=difficulty,
        questions=q_data,
        current_index=0,
        correct_count=0,
        answers_data=[],
        start_time=time.time()
    )

    await send_current_question(callback.message, state, callback.bot)


# ---------------------------------------------------------
# 3. Question Dispatcher
# ---------------------------------------------------------

async def send_current_question(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    q_list = data["questions"]
    idx = data["current_index"]
    q_info = q_list[idx]

    # Create dummy question object for formatting
    from database.models import Question
    q_obj = Question(**q_info)

    # Deliver media if present (for Listening or Speaking)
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
            # Assume Telegram file_id
            try:
                await message.answer_voice(voice=media_ref, caption="🎧 <i>Listen to the audio clip:</i>")
            except Exception:
                pass

    text_msg = format_question_message(q_obj, idx, len(q_list))

    if q_obj.question_type in {"mcq", "audio_mcq"}:
        kb = get_mcq_answer_keyboard(q_obj.id)
        await message.answer(text_msg, reply_markup=kb)
    else:
        # Text or Voice input
        await message.answer(text_msg)

    await state.set_state(QuizSessionState.waiting_answer)


# ---------------------------------------------------------
# 4. Answer Handlers (MCQ, Text, Voice)
# ---------------------------------------------------------

@router.callback_query(QuizSessionState.waiting_answer, F.data.startswith("ans:"))
async def handle_mcq_answer(callback: CallbackQuery, state: FSMContext):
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

    from database.models import Question
    q_obj = Question(**current_q)
    is_correct, feedback = evaluate_question_answer(submitted_option, q_obj)

    # Update session metrics
    correct_count = data["correct_count"] + (1 if is_correct else 0)
    answers_data = data["answers_data"]
    answers_data.append({
        "question_id": current_q["id"],
        "submitted_answer": submitted_option,
        "is_correct": is_correct
    })

    await state.update_data(correct_count=correct_count, answers_data=answers_data)
    await state.set_state(QuizSessionState.viewing_explanation)

    is_last = (idx + 1 >= len(q_list))
    await callback.message.edit_text(
        text=feedback,
        reply_markup=get_next_question_keyboard(is_last=is_last)
    )


@router.message(QuizSessionState.waiting_answer, F.text)
async def handle_text_answer(message: Message, state: FSMContext):
    data = await state.get_data()
    q_list = data["questions"]
    idx = data["current_index"]
    current_q = q_list[idx]

    if current_q["question_type"] != "text_input":
        return

    from database.models import Question
    q_obj = Question(**current_q)
    is_correct, feedback = evaluate_question_answer(message.text, q_obj)

    correct_count = data["correct_count"] + (1 if is_correct else 0)
    answers_data = data["answers_data"]
    answers_data.append({
        "question_id": current_q["id"],
        "submitted_answer": message.text,
        "is_correct": is_correct
    })

    await state.update_data(correct_count=correct_count, answers_data=answers_data)
    await state.set_state(QuizSessionState.viewing_explanation)

    is_last = (idx + 1 >= len(q_list))
    await message.answer(
        text=feedback,
        reply_markup=get_next_question_keyboard(is_last=is_last)
    )


@router.message(QuizSessionState.waiting_answer, F.voice)
async def handle_voice_answer(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    q_list = data["questions"]
    idx = data["current_index"]
    current_q = q_list[idx]

    # Download voice bytes into memory
    file_io = io.BytesIO()
    await bot.download(message.voice, destination=file_io)
    voice_bytes = file_io.getvalue()

    is_correct, feedback, transcribed = await transcribe_and_evaluate_voice(
        voice_bytes=voice_bytes,
        target_phrase=current_q["correct_answer"]
    )

    correct_count = data["correct_count"] + (1 if is_correct else 0)
    answers_data = data["answers_data"]
    answers_data.append({
        "question_id": current_q["id"],
        "submitted_answer": transcribed or "[Voice Note]",
        "is_correct": is_correct
    })

    await state.update_data(correct_count=correct_count, answers_data=answers_data)
    await state.set_state(QuizSessionState.viewing_explanation)

    is_last = (idx + 1 >= len(q_list))
    await message.answer(
        text=feedback,
        reply_markup=get_next_question_keyboard(is_last=is_last)
    )


# ---------------------------------------------------------
# 5. Next Question & Quiz Completion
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
        # Quiz completed!
        elapsed = time.time() - data.get("start_time", time.time())
        category = data["category"]
        difficulty = data["difficulty"]
        topic_id = data["topic_id"]
        total_q = len(q_list)
        correct_count = data["correct_count"]

        # Save to database
        user = callback.from_user
        if user:
            await crud.save_quiz_result(
                session=session,
                user_id=user.id,
                topic_id=topic_id,
                category=category,
                difficulty=difficulty,
                total_questions=total_q,
                correct_answers=correct_count,
                time_elapsed_seconds=elapsed,
                answers_data=data["answers_data"]
            )

        summary_text = format_quiz_summary(
            category=category,
            difficulty=difficulty,
            total_questions=total_q,
            correct_count=correct_count,
            elapsed_seconds=elapsed
        )

        await callback.message.answer(
            text=summary_text,
            reply_markup=get_post_quiz_keyboard(category, topic_id, difficulty)
        )
        await state.clear()


@router.callback_query(F.data == "quiz:cancel")
async def handle_quiz_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer("Quiz cancelled.")
    await callback.message.edit_text("⏹️ <i>Quiz session ended. You can start a new session anytime from the main menu!</i>")
