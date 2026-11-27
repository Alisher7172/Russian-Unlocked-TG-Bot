from datetime import datetime, timezone
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User, Topic, Question, QuizResult, UserAnswer


async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    username: Optional[str] = None,
    full_name: Optional[str] = None
) -> User:
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name,
            created_at=datetime.now(timezone.utc),
            last_active_at=datetime.now(timezone.utc)
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
    else:
        # Update metadata and activity
        changed = False
        if username and user.username != username:
            user.username = username
            changed = True
        if full_name and user.full_name != full_name:
            user.full_name = full_name
            changed = True
        user.last_active_at = datetime.now(timezone.utc)
        if changed:
            await session.commit()
            await session.refresh(user)
    return user


async def get_active_topics(session: AsyncSession, category: str) -> List[Topic]:
    stmt = (
        select(Topic)
        .where(and_(Topic.category == category.lower(), Topic.is_active == True))
        .order_by(Topic.name)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_topic_by_id(session: AsyncSession, topic_id: int) -> Optional[Topic]:
    stmt = select(Topic).where(Topic.id == topic_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_or_create_topic(session: AsyncSession, category: str, name: str) -> Topic:
    clean_cat = category.strip().lower()
    clean_name = name.strip()
    stmt = select(Topic).where(
        and_(Topic.category == clean_cat, Topic.name == clean_name)
    )
    result = await session.execute(stmt)
    topic = result.scalar_one_or_none()
    if not topic:
        topic = Topic(category=clean_cat, name=clean_name, is_active=True)
        session.add(topic)
        await session.flush()
    return topic


async def get_questions_for_quiz(
    session: AsyncSession,
    category: str,
    topic_id: int,
    difficulty: str,
    limit: int = 5
) -> List[Question]:
    stmt = (
        select(Question)
        .where(
            and_(
                Question.category == category.lower(),
                Question.topic_id == topic_id,
                Question.difficulty == difficulty.lower()
            )
        )
        .order_by(func.random())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_question_by_id(session: AsyncSession, question_id: int) -> Optional[Question]:
    stmt = select(Question).where(Question.id == question_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def save_quiz_result(
    session: AsyncSession,
    user_id: int,
    topic_id: Optional[int],
    category: str,
    difficulty: str,
    total_questions: int,
    correct_answers: int,
    time_elapsed_seconds: float,
    answers_data: List[Dict[str, Any]]
) -> QuizResult:
    accuracy = (correct_answers / total_questions * 100.0) if total_questions > 0 else 0.0

    quiz_result = QuizResult(
        user_id=user_id,
        topic_id=topic_id,
        category=category,
        difficulty=difficulty,
        total_questions=total_questions,
        correct_answers=correct_answers,
        accuracy_rate=round(accuracy, 2),
        time_elapsed_seconds=round(time_elapsed_seconds, 1),
        completed_at=datetime.now(timezone.utc)
    )
    session.add(quiz_result)
    await session.flush()

    for item in answers_data:
        ans = UserAnswer(
            quiz_result_id=quiz_result.id,
            question_id=item.get("question_id"),
            user_submitted_answer=str(item.get("submitted_answer", "")),
            is_correct=bool(item.get("is_correct", False)),
            answered_at=datetime.now(timezone.utc)
        )
        session.add(ans)

    await session.commit()
    await session.refresh(quiz_result)
    return quiz_result


async def get_user_statistics(session: AsyncSession, user_id: int) -> Dict[str, Any]:
    # Total quizzes completed
    count_stmt = select(func.count(QuizResult.id)).where(QuizResult.user_id == user_id)
    total_quizzes = (await session.execute(count_stmt)).scalar() or 0

    # Total questions and correct answers
    sum_stmt = select(
        func.sum(QuizResult.total_questions),
        func.sum(QuizResult.correct_answers)
    ).where(QuizResult.user_id == user_id)
    sum_res = (await session.execute(sum_stmt)).one_or_none()
    total_q = sum_res[0] if sum_res and sum_res[0] else 0
    total_correct = sum_res[1] if sum_res and sum_res[1] else 0
    accuracy = (total_correct / total_q * 100.0) if total_q > 0 else 0.0

    # Breakdown by category
    cat_stmt = (
        select(
            QuizResult.category,
            func.count(QuizResult.id),
            func.avg(QuizResult.accuracy_rate)
        )
        .where(QuizResult.user_id == user_id)
        .group_by(QuizResult.category)
    )
    cat_res = (await session.execute(cat_stmt)).all()
    categories_breakdown = {
        row[0]: {"quizzes": row[1], "avg_accuracy": round(row[2] or 0.0, 1)}
        for row in cat_res
    }

    # Recent quizzes
    recent_stmt = (
        select(QuizResult)
        .where(QuizResult.user_id == user_id)
        .order_by(desc(QuizResult.completed_at))
        .limit(5)
    )
    recent_res = (await session.execute(recent_stmt)).scalars().all()

    return {
        "total_quizzes": total_quizzes,
        "total_questions": total_q,
        "total_correct": total_correct,
        "accuracy": round(accuracy, 1),
        "categories": categories_breakdown,
        "recent": list(recent_res)
    }


async def get_admin_overview_stats(session: AsyncSession) -> Dict[str, Any]:
    total_users = (await session.execute(select(func.count(User.telegram_id)))).scalar() or 0
    total_questions = (await session.execute(select(func.count(Question.id)))).scalar() or 0
    total_topics = (await session.execute(select(func.count(Topic.id)))).scalar() or 0
    total_quizzes = (await session.execute(select(func.count(QuizResult.id)))).scalar() or 0

    cat_counts = (
        await session.execute(
            select(Question.category, func.count(Question.id)).group_by(Question.category)
        )
    ).all()
    breakdown = {row[0]: row[1] for row in cat_counts}

    return {
        "total_users": total_users,
        "total_questions": total_questions,
        "total_topics": total_topics,
        "total_quizzes": total_quizzes,
        "category_questions": breakdown
    }


async def insert_or_update_question(
    session: AsyncSession,
    category: str,
    topic_name: str,
    difficulty: str,
    question_type: str,
    question_text: str,
    option_a: Optional[str],
    option_b: Optional[str],
    option_c: Optional[str],
    option_d: Optional[str],
    correct_answer: str,
    explanation: Optional[str] = None,
    media_ref: Optional[str] = None
) -> Tuple[Question, bool]:
    topic = await get_or_create_topic(session, category, topic_name)

    # Check deduplication: same category, topic_id, and question_text
    stmt = select(Question).where(
        and_(
            Question.topic_id == topic.id,
            Question.category == category.lower(),
            Question.question_text == question_text.strip()
        )
    )
    existing = (await session.execute(stmt)).scalar_one_or_none()

    if existing:
        # Update existing
        existing.difficulty = difficulty.lower()
        existing.question_type = question_type.lower()
        existing.option_a = option_a
        existing.option_b = option_b
        existing.option_c = option_c
        existing.option_d = option_d
        existing.correct_answer = correct_answer.strip()
        existing.explanation = explanation
        existing.media_ref = media_ref
        return existing, False
    else:
        # Create new
        new_q = Question(
            topic_id=topic.id,
            category=category.lower(),
            difficulty=difficulty.lower(),
            question_type=question_type.lower(),
            question_text=question_text.strip(),
            media_ref=media_ref,
            option_a=option_a,
            option_b=option_b,
            option_c=option_c,
            option_d=option_d,
            correct_answer=correct_answer.strip(),
            explanation=explanation,
            created_at=datetime.now(timezone.utc)
        )
        session.add(new_q)
        await session.flush()
        return new_q, True
