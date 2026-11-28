import pytest
from unittest.mock import AsyncMock, MagicMock
from database import crud
from database.models import Question
from services.quiz_engine import (
    format_question_message,
    evaluate_mcq_answer,
    format_quiz_summary
)
from keyboards.quiz_kb import (
    get_grammar_categories_keyboard,
    get_question_count_keyboard
)
from handlers.quiz import handle_available_questions


def test_format_question_message_html_escaping():
    q = Question(
        id=1,
        difficulty="beginner",
        question_type="mcq",
        question_text="Look at this <tag> & that",
        option_a="<b>Bold</b> text",
        option_b="Normal",
        option_c="Option & C",
        option_d="Option D",
        correct_answer="A",
        explanation="Test <explanation>"
    )

    msg = format_question_message(q, current_index=0, total_count=5, category_name="Food & Drink")

    assert "&lt;tag&gt; &amp; that" in msg
    assert "&lt;b&gt;Bold&lt;/b&gt;" in msg
    assert "Food &amp; Drink" in msg
    assert "<b>Question 1 of 5</b>" in msg


def test_evaluate_mcq_answer():
    q = Question(
        id=1,
        difficulty="beginner",
        question_type="mcq",
        question_text="Sample?",
        correct_answer="B",
        explanation="Because B is right."
    )

    is_corr, fb = evaluate_mcq_answer("B", q)
    assert is_corr is True
    assert "✅" in fb
    assert "Because B is right" in fb

    is_corr_lower, _ = evaluate_mcq_answer("b", q)
    assert is_corr_lower is True

    is_corr_wrong, fb_wrong = evaluate_mcq_answer("A", q)
    assert is_corr_wrong is False
    assert "❌" in fb_wrong


def test_format_quiz_summary():
    summary = format_quiz_summary(
        category="Food",
        difficulty="intermediate",
        total_questions=10,
        correct_count=9,
        elapsed_seconds=75.5
    )

    assert "9 / 10" in summary
    assert "90.0%" in summary
    assert "1m 15s" in summary
    assert "Food" in summary


def test_grammar_keyboards_have_counts_and_mix():
    cats = [
        {"id": 1, "name": "Food", "unsolved": 6, "total": 8},
        {"id": 2, "name": "Person", "unsolved": 4, "total": 5},
    ]
    kb = get_grammar_categories_keyboard(cats, difficulty="beginner")
    texts = [row[0].text for row in kb.inline_keyboard]
    assert any("Food (6 new / 8 total)" in t for t in texts)
    assert any("Mix All Categories (10 new / 13 total)" in t for t in texts)

    count_kb = get_question_count_keyboard("beginner", "mix", max_available=12)
    count_callbacks = [btn.callback_data for row in count_kb.inline_keyboard for btn in row]
    assert "gcount:beginner:mix:5:0" in count_callbacks
    assert "gcount:beginner:mix:10:0" in count_callbacks
    assert "gcount:beginner:mix:12:0" in count_callbacks


@pytest.mark.asyncio
async def test_handle_available_questions(async_session):
    await crud.insert_or_update_question(
        async_session,
        topic_name="Food",
        difficulty="beginner",
        question_type="mcq",
        question_text="Coffee?",
        option_a="Кофе", option_b="Чай", option_c="Сок", option_d="Вода",
        correct_answer="A"
    )
    await async_session.commit()

    callback = MagicMock()
    callback.from_user = MagicMock(id=12345)
    callback.answer = AsyncMock()
    callback.message = MagicMock()
    callback.message.edit_text = AsyncMock()

    await handle_available_questions(callback, async_session)

    callback.answer.assert_awaited_once()
    callback.message.edit_text.assert_awaited_once()
    text_arg = callback.message.edit_text.call_args[0][0]
    assert "Available Grammar Questions" in text_arg
    assert "Food:" in text_arg
    assert "1 new / 1 total" in text_arg
