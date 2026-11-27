import pytest
from database import crud
from middlewares.admin_check import AdminCheckMiddleware
from config.settings import settings
from unittest.mock import AsyncMock, MagicMock


@pytest.mark.asyncio
async def test_user_creation_and_stats(async_session):
    # Create user
    user = await crud.get_or_create_user(
        async_session,
        telegram_id=999888,
        username="teststudent",
        full_name="Ivan Petrov"
    )
    assert user.telegram_id == 999888
    assert user.username == "teststudent"

    # Save a quiz result
    topic = await crud.get_or_create_topic(async_session, "reading", "Cases")
    q, _ = await crud.insert_or_update_question(
        async_session,
        category="reading",
        topic_name="Cases",
        difficulty="beginner",
        question_type="mcq",
        question_text="Sample Q?",
        option_a="A",
        option_b="B",
        option_c="C",
        option_d="D",
        correct_answer="A"
    )

    result = await crud.save_quiz_result(
        session=async_session,
        user_id=999888,
        topic_id=topic.id,
        category="reading",
        difficulty="beginner",
        total_questions=1,
        correct_answers=1,
        time_elapsed_seconds=12.4,
        answers_data=[{"question_id": q.id, "submitted_answer": "A", "is_correct": True}]
    )
    assert result.accuracy_rate == 100.0

    # Verify user statistics
    stats = await crud.get_user_statistics(async_session, 999888)
    assert stats["total_quizzes"] == 1
    assert stats["total_correct"] == 1
    assert stats["accuracy"] == 100.0


@pytest.mark.asyncio
async def test_admin_middleware_blocks_unauthorized():
    middleware = AdminCheckMiddleware()
    settings.admin_ids = [111, 222]

    # Mock non-admin user
    handler = AsyncMock()
    event = MagicMock()
    data = {"event_from_user": MagicMock(id=999)}

    await middleware(handler, event, data)
    # Handler must NOT have been called
    assert handler.call_count == 0

    # Mock admin user
    data_admin = {"event_from_user": MagicMock(id=111)}
    await middleware(handler, event, data_admin)
    # Handler MUST have been called
    assert handler.call_count == 1
