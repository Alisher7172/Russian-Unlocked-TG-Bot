import pytest
from unittest.mock import AsyncMock, MagicMock
from database import crud
from middlewares.admin_check import AdminCheckMiddleware
from config.settings import settings


@pytest.mark.asyncio
async def test_user_creation_solved_tracking_and_mix(async_session):
    user = await crud.get_or_create_user(
        async_session,
        telegram_id=999888,
        username="teststudent",
        full_name="Ivan Petrov"
    )
    assert user.telegram_id == 999888
    assert await crud.get_all_user_ids(async_session) == [999888]

    topic_food = await crud.get_or_create_topic(async_session, "Food")
    topic_person = await crud.get_or_create_topic(async_session, "Person")

    q1, _ = await crud.insert_or_update_question(
        async_session,
        topic_name="Food",
        difficulty="beginner",
        question_type="mcq",
        question_text="Food Q1?",
        option_a="A", option_b="B", option_c="C", option_d="D",
        correct_answer="A"
    )
    q2, _ = await crud.insert_or_update_question(
        async_session,
        topic_name="Person",
        difficulty="beginner",
        question_type="mcq",
        question_text="Person Q1?",
        option_a="A", option_b="B", option_c="C", option_d="D",
        correct_answer="B"
    )
    await async_session.commit()

    # Check available counts
    cats = await crud.get_categories_with_counts(async_session, 999888, "beginner")
    assert len(cats) == 2
    assert sum(c["unsolved"] for c in cats) == 2

    summary = await crud.get_available_questions_summary(async_session, 999888)
    assert summary["total"] == 2
    assert summary["unsolved"] == 2
    assert "Food" in summary["by_category"]
    assert "Person" in summary["by_category"]

    # Mark q1 as solved -> should be excluded from unsolved queries
    newly_marked = await crud.mark_question_solved(async_session, 999888, q1.id)
    assert newly_marked is True
    assert await crud.mark_question_solved(async_session, 999888, q1.id) is False
    await async_session.commit()

    # Mix query with exclude_solved=True should only return q2
    mix_unsolved = await crud.get_questions_for_quiz(
        async_session, user_id=999888, difficulty="beginner", topic_id=None, limit=10, exclude_solved=True
    )
    assert [q.id for q in mix_unsolved] == [q2.id]

    # Single Food query with exclude_solved=True should return []
    food_unsolved = await crud.get_questions_for_quiz(
        async_session, user_id=999888, difficulty="beginner", topic_id=topic_food.id, limit=10, exclude_solved=True
    )
    assert food_unsolved == []

    # With exclude_solved=False, q1 is returned again
    food_all = await crud.get_questions_for_quiz(
        async_session, user_id=999888, difficulty="beginner", topic_id=topic_food.id, limit=10, exclude_solved=False
    )
    assert [q.id for q in food_all] == [q1.id]

    # Reset solved questions
    cleared = await crud.reset_user_solved_questions(async_session, 999888)
    assert cleared == 1
    food_after_reset = await crud.get_questions_for_quiz(
        async_session, user_id=999888, difficulty="beginner", topic_id=topic_food.id, limit=10, exclude_solved=True
    )
    assert [q.id for q in food_after_reset] == [q1.id]

    # Save a quiz result & verify stats
    result = await crud.save_quiz_result(
        session=async_session,
        user_id=999888,
        topic_id=topic_person.id,
        category="Person",
        difficulty="beginner",
        total_questions=1,
        correct_answers=1,
        time_elapsed_seconds=12.4,
        answers_data=[{"question_id": q2.id, "submitted_answer": "B", "is_correct": True}]
    )
    assert result.accuracy_rate == 100.0

    stats = await crud.get_user_statistics(async_session, 999888)
    assert stats["total_quizzes"] == 1
    assert stats["total_correct"] == 1
    assert stats["accuracy"] == 100.0
    assert stats["grammar_progress"]["beginner"]["total"] == 2


@pytest.mark.asyncio
async def test_admin_middleware_blocks_unauthorized():
    middleware = AdminCheckMiddleware()
    settings.admin_ids = [111, 222]

    handler = AsyncMock()
    event = MagicMock()
    data = {"event_from_user": MagicMock(id=999)}

    await middleware(handler, event, data)
    assert handler.call_count == 0

    data_admin = {"event_from_user": MagicMock(id=111)}
    await middleware(handler, event, data_admin)
    assert handler.call_count == 1
