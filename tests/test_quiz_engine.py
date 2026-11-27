from database.models import Question
from services.quiz_engine import (
    format_question_message,
    evaluate_mcq_answer,
    evaluate_question_answer,
    format_quiz_summary
)


def test_format_question_message_html_escaping():
    q = Question(
        id=1,
        category="reading",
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

    msg = format_question_message(q, current_index=0, total_count=5)

    # Must be escaped: no unescaped user-supplied angle brackets
    assert "&lt;tag&gt; &amp; that" in msg
    assert "&lt;b&gt;Bold&lt;/b&gt;" in msg
    assert "<b>Question 1 of 5</b>" in msg


def test_evaluate_mcq_answer():
    q = Question(
        id=1,
        category="reading",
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

    is_corr_lower, fb_lower = evaluate_mcq_answer("b", q)
    assert is_corr_lower is True

    is_corr_wrong, fb_wrong = evaluate_mcq_answer("A", q)
    assert is_corr_wrong is False
    assert "❌" in fb_wrong


def test_format_quiz_summary():
    summary = format_quiz_summary(
        category="writing",
        difficulty="intermediate",
        total_questions=10,
        correct_count=9,
        elapsed_seconds=75.5
    )

    assert "9 / 10" in summary
    assert "90.0%" in summary
    assert "1m 15s" in summary
    assert "Writing" in summary
