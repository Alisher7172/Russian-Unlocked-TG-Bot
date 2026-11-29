from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy import select, func, and_, desc, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from database.models import (
    User, Topic, Question, QuizResult, UserAnswer, UserSolvedQuestion, WebVisit
)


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


async def get_all_user_ids(session: AsyncSession) -> List[int]:
    stmt = select(User.telegram_id)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_active_topics(session: AsyncSession) -> List[Topic]:
    stmt = select(Topic).where(Topic.is_active == True).order_by(Topic.name)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_topic_by_id(session: AsyncSession, topic_id: int) -> Optional[Topic]:
    stmt = select(Topic).where(Topic.id == topic_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_or_create_topic(session: AsyncSession, name: str) -> Topic:
    clean_name = name.strip()
    stmt = select(Topic).where(func.lower(Topic.name) == clean_name.lower())
    result = await session.execute(stmt)
    topic = result.scalar_one_or_none()
    if not topic:
        topic = Topic(name=clean_name, is_active=True)
        session.add(topic)
        await session.flush()
    return topic


async def get_categories_with_counts(
    session: AsyncSession,
    user_id: int,
    difficulty: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Returns active Grammar categories with total and unsolved question counts
    for the given difficulty (or all difficulties if None/'all').
    """
    topics = await get_active_topics(session)
    if not topics:
        return []

    solved_subq = select(UserSolvedQuestion.question_id).where(
        UserSolvedQuestion.user_id == user_id
    )

    items: List[Dict[str, Any]] = []
    for topic in topics:
        filters = [Question.topic_id == topic.id]
        if difficulty and difficulty.lower() != "all":
            filters.append(Question.difficulty == difficulty.lower())

        total_stmt = select(func.count(Question.id)).where(and_(*filters))
        total_cnt = (await session.execute(total_stmt)).scalar() or 0
        if total_cnt == 0:
            continue

        unsolved_stmt = select(func.count(Question.id)).where(
            and_(*filters, Question.id.notin_(solved_subq))
        )
        unsolved_cnt = (await session.execute(unsolved_stmt)).scalar() or 0

        items.append({
            "id": topic.id,
            "name": topic.name,
            "total": total_cnt,
            "unsolved": unsolved_cnt
        })

    return items


async def get_available_questions_summary(
    session: AsyncSession,
    user_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Returns a breakdown of available questions by category and difficulty,
    optionally including unsolved counts for a user.
    """
    topics = await get_active_topics(session)
    solved_ids: set[int] = set()
    if user_id is not None:
        s_res = await session.execute(
            select(UserSolvedQuestion.question_id).where(UserSolvedQuestion.user_id == user_id)
        )
        solved_ids = set(s_res.scalars().all())

    q_res = await session.execute(
        select(Question.id, Question.topic_id, Question.difficulty)
    )
    rows = q_res.all()

    topic_map = {t.id: t.name for t in topics}
    by_category: Dict[str, Dict[str, Any]] = {}
    by_difficulty: Dict[str, int] = {"beginner": 0, "intermediate": 0, "advanced": 0}
    total_all = 0
    unsolved_all = 0

    for q_id, t_id, diff in rows:
        if t_id not in topic_map:
            continue
        t_name = topic_map[t_id]
        if t_name not in by_category:
            by_category[t_name] = {
                "total": 0,
                "unsolved": 0,
                "beginner": 0,
                "intermediate": 0,
                "advanced": 0
            }
        is_unsolved = q_id not in solved_ids
        by_category[t_name]["total"] += 1
        if is_unsolved:
            by_category[t_name]["unsolved"] += 1
            unsolved_all += 1
        if diff in by_category[t_name]:
            by_category[t_name][diff] += 1
        if diff in by_difficulty:
            by_difficulty[diff] += 1
        total_all += 1

    return {
        "total": total_all,
        "unsolved": unsolved_all,
        "by_category": by_category,
        "by_difficulty": by_difficulty
    }


async def get_questions_for_quiz(
    session: AsyncSession,
    user_id: int,
    difficulty: str,
    topic_id: Optional[int] = None,
    limit: int = 5,
    exclude_solved: bool = True
) -> List[Question]:
    """
    Fetches random questions for a Grammar quiz.
    If topic_id is None, mixes questions across all active categories.
    If exclude_solved is True, skips questions already solved by user_id.
    """
    filters = []
    if difficulty and difficulty.lower() != "all":
        filters.append(Question.difficulty == difficulty.lower())

    if topic_id is not None:
        filters.append(Question.topic_id == topic_id)
    else:
        active_subq = select(Topic.id).where(Topic.is_active == True)
        filters.append(Question.topic_id.in_(active_subq))

    if exclude_solved:
        solved_subq = select(UserSolvedQuestion.question_id).where(
            UserSolvedQuestion.user_id == user_id
        )
        filters.append(Question.id.notin_(solved_subq))

    stmt = (
        select(Question)
        .options(selectinload(Question.topic))
        .where(and_(*filters) if filters else True)
        .order_by(func.random())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def mark_question_solved(
    session: AsyncSession,
    user_id: int,
    question_id: int
) -> bool:
    """Marks a question as solved for the user. Returns True if newly marked."""
    stmt = select(UserSolvedQuestion).where(
        and_(
            UserSolvedQuestion.user_id == user_id,
            UserSolvedQuestion.question_id == question_id
        )
    )
    existing = (await session.execute(stmt)).scalar_one_or_none()
    if existing:
        return False

    record = UserSolvedQuestion(
        user_id=user_id,
        question_id=question_id,
        solved_at=datetime.now(timezone.utc)
    )
    session.add(record)
    await session.flush()
    return True


async def get_user_grammar_progress(session: AsyncSession, user_id: int) -> Dict[str, Dict[str, int]]:
    """Returns solved/total question counts per difficulty level for a user."""
    solved_subq = select(UserSolvedQuestion.question_id).where(
        UserSolvedQuestion.user_id == user_id
    )
    progress: Dict[str, Dict[str, int]] = {}
    for diff in ("beginner", "intermediate", "advanced"):
        total = (await session.execute(
            select(func.count(Question.id)).where(Question.difficulty == diff)
        )).scalar() or 0
        solved = (await session.execute(
            select(func.count(Question.id)).where(
                and_(Question.difficulty == diff, Question.id.in_(solved_subq))
            )
        )).scalar() or 0
        progress[diff] = {"solved": solved, "total": total}
    return progress


async def reset_user_solved_questions(
    session: AsyncSession,
    user_id: int,
    difficulty: Optional[str] = None,
    topic_id: Optional[int] = None
) -> int:
    """Clears solved-question markers for the user (optionally filtered by difficulty/topic)."""
    if difficulty is None and topic_id is None:
        stmt = delete(UserSolvedQuestion).where(UserSolvedQuestion.user_id == user_id)
    else:
        q_filters = []
        if difficulty and difficulty.lower() != "all":
            q_filters.append(Question.difficulty == difficulty.lower())
        if topic_id is not None:
            q_filters.append(Question.topic_id == topic_id)
        q_subq = select(Question.id).where(and_(*q_filters))
        stmt = delete(UserSolvedQuestion).where(
            and_(
                UserSolvedQuestion.user_id == user_id,
                UserSolvedQuestion.question_id.in_(q_subq)
            )
        )
    res = await session.execute(stmt)
    await session.commit()
    return res.rowcount or 0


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
    count_stmt = select(func.count(QuizResult.id)).where(QuizResult.user_id == user_id)
    total_quizzes = (await session.execute(count_stmt)).scalar() or 0

    sum_stmt = select(
        func.sum(QuizResult.total_questions),
        func.sum(QuizResult.correct_answers)
    ).where(QuizResult.user_id == user_id)
    sum_res = (await session.execute(sum_stmt)).one_or_none()
    total_q = sum_res[0] if sum_res and sum_res[0] else 0
    total_correct = sum_res[1] if sum_res and sum_res[1] else 0
    accuracy = (total_correct / total_q * 100.0) if total_q > 0 else 0.0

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

    recent_stmt = (
        select(QuizResult)
        .where(QuizResult.user_id == user_id)
        .order_by(desc(QuizResult.completed_at))
        .limit(5)
    )
    recent_res = (await session.execute(recent_stmt)).scalars().all()
    grammar_progress = await get_user_grammar_progress(session, user_id)

    return {
        "total_quizzes": total_quizzes,
        "total_questions": total_q,
        "total_correct": total_correct,
        "accuracy": round(accuracy, 1),
        "categories": categories_breakdown,
        "grammar_progress": grammar_progress,
        "recent": list(recent_res)
    }


async def get_admin_overview_stats(session: AsyncSession) -> Dict[str, Any]:
    total_users = (await session.execute(select(func.count(User.telegram_id)))).scalar() or 0
    total_questions = (await session.execute(select(func.count(Question.id)))).scalar() or 0
    total_topics = (await session.execute(select(func.count(Topic.id)))).scalar() or 0
    total_quizzes = (await session.execute(select(func.count(QuizResult.id)))).scalar() or 0

    cat_counts = (
        await session.execute(
            select(Topic.name, func.count(Question.id))
            .join(Question, Question.topic_id == Topic.id)
            .group_by(Topic.name)
            .order_by(Topic.name)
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


async def record_web_visit(
    session: AsyncSession,
    visitor_id: str,
    path: str = "/",
    source: str = "web",
    user_id: Optional[int] = None
) -> None:
    visit = WebVisit(
        visitor_id=visitor_id[:64],
        user_id=user_id,
        path=path[:128],
        source=source[:32],
        visited_at=datetime.now(timezone.utc)
    )
    session.add(visit)
    await session.commit()


async def get_admin_web_analytics(session: AsyncSession) -> Dict[str, Any]:
    overview = await get_admin_overview_stats(session)

    now = datetime.now(timezone.utc)
    start_of_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    seven_days_ago = start_of_today - timedelta(days=6)

    total_visits = (await session.execute(select(func.count(WebVisit.id)))).scalar() or 0
    unique_visitors = (
        await session.execute(select(func.count(func.distinct(WebVisit.visitor_id))))
    ).scalar() or 0

    visits_today = (
        await session.execute(
            select(func.count(WebVisit.id)).where(WebVisit.visited_at >= start_of_today)
        )
    ).scalar() or 0
    unique_today = (
        await session.execute(
            select(func.count(func.distinct(WebVisit.visitor_id))).where(
                WebVisit.visited_at >= start_of_today
            )
        )
    ).scalar() or 0

    visits_7d = (
        await session.execute(
            select(func.count(WebVisit.id)).where(WebVisit.visited_at >= seven_days_ago)
        )
    ).scalar() or 0

    active_users_7d = (
        await session.execute(
            select(func.count(User.telegram_id)).where(User.last_active_at >= seven_days_ago)
        )
    ).scalar() or 0

    avg_accuracy = (
        await session.execute(select(func.avg(QuizResult.accuracy_rate)))
    ).scalar() or 0.0

    # Source breakdown (web vs mini_app)
    src_rows = (
        await session.execute(
            select(WebVisit.source, func.count(WebVisit.id)).group_by(WebVisit.source)
        )
    ).all()
    source_breakdown = {"web": 0, "mini_app": 0}
    for src, cnt in src_rows:
        source_breakdown[src] = cnt

    # Daily visits for the last 7 days
    recent_visits = (
        await session.execute(
            select(WebVisit.visited_at, WebVisit.visitor_id).where(
                WebVisit.visited_at >= seven_days_ago
            )
        )
    ).all()

    daily_map: Dict[str, Dict[str, Any]] = {}
    for offset in range(7):
        day_dt = (seven_days_ago + timedelta(days=offset)).strftime("%Y-%m-%d")
        daily_map[day_dt] = {"date": day_dt, "total": 0, "visitors": set()}

    for visited_at, v_id in recent_visits:
        if visited_at:
            day_key = visited_at.strftime("%Y-%m-%d")
            if day_key in daily_map:
                daily_map[day_key]["total"] += 1
                daily_map[day_key]["visitors"].add(v_id)

    daily_visits = [
        {"date": d["date"], "total": d["total"], "unique": len(d["visitors"])}
        for d in daily_map.values()
    ]

    return {
        **overview,
        "active_users_7d": active_users_7d,
        "avg_quiz_accuracy": round(float(avg_accuracy), 1),
        "total_visits": total_visits,
        "unique_visitors": unique_visitors,
        "visits_today": visits_today,
        "unique_today": unique_today,
        "visits_7d": visits_7d,
        "source_breakdown": source_breakdown,
        "daily_visits": daily_visits,
    }


async def insert_or_update_question(
    session: AsyncSession,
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
    topic = await get_or_create_topic(session, topic_name)

    stmt = select(Question).where(
        and_(
            Question.topic_id == topic.id,
            Question.question_text == question_text.strip()
        )
    )
    existing = (await session.execute(stmt)).scalar_one_or_none()

    if existing:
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
        new_q = Question(
            topic_id=topic.id,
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
