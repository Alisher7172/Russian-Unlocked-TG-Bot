from typing import List, Optional, Dict, Any
from fastapi import FastAPI, Header, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from database import crud
from database.connection import async_session_factory
from services.quiz_engine import evaluate_mcq_answer
from services.text_evaluator import evaluate_free_text_answer
from api.auth import (
    verify_telegram_init_data,
    consume_web_login_code,
    create_session_token,
    verify_session_token
)

# Runtime toggle so Admin can turn the Web API on/off live without stopping the Telegram Bot
_web_api_enabled: bool = settings.enable_web_api


def is_web_api_enabled() -> bool:
    return _web_api_enabled


def set_web_api_enabled(enabled: bool) -> None:
    global _web_api_enabled
    _web_api_enabled = enabled


app = FastAPI(title="Russian Unlocked Local API", version="1.0.0")

origins = [o.strip() for o in settings.allowed_web_origins.split(",") if o.strip()] or ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def web_toggle_guard(request: Request, call_next):
    if not _web_api_enabled and request.url.path != "/api/health" and request.method != "OPTIONS":
        return JSONResponse(
            status_code=503,
            content={"detail": "Web access is currently paused by the administrator."}
        )
    return await call_next(request)


async def get_db():
    async with async_session_factory() as session:
        yield session


def get_optional_user_id(authorization: Optional[str] = Header(default=None)) -> Optional[int]:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization[7:].strip()
    return verify_session_token(token)


def require_user_id(authorization: Optional[str] = Header(default=None)) -> int:
    uid = get_optional_user_id(authorization)
    if uid is None:
        raise HTTPException(status_code=401, detail="Login required to save or view synced progress.")
    return uid


# ---------------------------------------------------------
# Request Schemas
# ---------------------------------------------------------

class TelegramAuthRequest(BaseModel):
    init_data: str = Field(..., min_length=1)


class CodeAuthRequest(BaseModel):
    code: str = Field(..., min_length=4, max_length=12)


class StartQuizRequest(BaseModel):
    difficulty: str = Field(default="beginner")
    topic_id: Optional[int] = Field(default=None)
    limit: int = Field(default=5, ge=1, le=50)
    include_solved: bool = Field(default=False)
    guest_excluded_ids: List[int] = Field(default_factory=list)


class AnswerRequest(BaseModel):
    question_id: int
    submitted_answer: str


class MarkDoneRequest(BaseModel):
    question_id: int


class CompleteQuizAnswerItem(BaseModel):
    question_id: int
    submitted_answer: str
    is_correct: bool


class CompleteQuizRequest(BaseModel):
    topic_id: Optional[int] = None
    category: str
    difficulty: str
    total_questions: int
    correct_answers: int
    time_elapsed_seconds: float
    answers_data: List[CompleteQuizAnswerItem] = Field(default_factory=list)


class ResetSolvedRequest(BaseModel):
    difficulty: Optional[str] = None
    topic_id: Optional[int] = None


# ---------------------------------------------------------
# Endpoints
# ---------------------------------------------------------

@app.get("/api/health")
async def health_check():
    return {
        "status": "ok" if _web_api_enabled else "paused",
        "web_enabled": _web_api_enabled
    }


@app.post("/api/auth/telegram")
async def auth_telegram_miniapp(
    body: TelegramAuthRequest,
    session: AsyncSession = Depends(get_db)
):
    tg_user = verify_telegram_init_data(body.init_data)
    if not tg_user:
        raise HTTPException(status_code=401, detail="Invalid or expired Telegram Mini App initData.")

    tg_id = int(tg_user["id"])
    username = tg_user.get("username")
    first_name = tg_user.get("first_name", "")
    last_name = tg_user.get("last_name", "")
    full_name = f"{first_name} {last_name}".strip() or username or f"User {tg_id}"

    user = await crud.get_or_create_user(session, tg_id, username, full_name)
    token = create_session_token(user.telegram_id)
    return {
        "token": token,
        "user": {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "full_name": user.full_name
        }
    }


@app.post("/api/auth/code")
async def auth_via_bot_code(
    body: CodeAuthRequest,
    session: AsyncSession = Depends(get_db)
):
    consumed = consume_web_login_code(body.code)
    if not consumed:
        raise HTTPException(status_code=401, detail="Invalid or expired login code. Send /weblogin to the bot.")

    tg_id, username, full_name = consumed
    user = await crud.get_or_create_user(session, tg_id, username, full_name)
    token = create_session_token(user.telegram_id)
    return {
        "token": token,
        "user": {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "full_name": user.full_name
        }
    }


@app.get("/api/grammar/overview")
async def grammar_overview(
    difficulty: Optional[str] = None,
    user_id: Optional[int] = Depends(get_optional_user_id),
    session: AsyncSession = Depends(get_db)
):
    effective_uid = user_id if user_id is not None else -1
    categories = await crud.get_categories_with_counts(
        session=session,
        user_id=effective_uid,
        difficulty=difficulty
    )
    summary = await crud.get_available_questions_summary(
        session=session,
        user_id=user_id
    )
    return {
        "authenticated": user_id is not None,
        "difficulty": difficulty or "all",
        "categories": categories,
        "summary": summary
    }


@app.post("/api/grammar/quiz/start")
async def start_grammar_quiz(
    body: StartQuizRequest,
    user_id: Optional[int] = Depends(get_optional_user_id),
    session: AsyncSession = Depends(get_db)
):
    if user_id is not None:
        questions = await crud.get_questions_for_quiz(
            session=session,
            user_id=user_id,
            difficulty=body.difficulty,
            topic_id=body.topic_id,
            limit=body.limit,
            exclude_solved=not body.include_solved
        )
    else:
        # Guest mode: fetch pool and optionally filter out locally-solved IDs
        pool = await crud.get_questions_for_quiz(
            session=session,
            user_id=-1,
            difficulty=body.difficulty,
            topic_id=body.topic_id,
            limit=max(body.limit * 3, 50),
            exclude_solved=False
        )
        if not body.include_solved and body.guest_excluded_ids:
            excluded = set(body.guest_excluded_ids)
            pool = [q for q in pool if q.id not in excluded]
        questions = pool[:body.limit]

    return {
        "authenticated": user_id is not None,
        "questions": [
            {
                "id": q.id,
                "topic_id": q.topic_id,
                "category": q.topic.name if q.topic else "Grammar",
                "difficulty": q.difficulty,
                "question_type": q.question_type,
                "question_text": q.question_text,
                "option_a": q.option_a,
                "option_b": q.option_b,
                "option_c": q.option_c,
                "option_d": q.option_d,
            }
            for q in questions
        ]
    }


@app.post("/api/grammar/quiz/answer")
async def submit_quiz_answer(
    body: AnswerRequest,
    user_id: Optional[int] = Depends(get_optional_user_id),
    session: AsyncSession = Depends(get_db)
):
    question = await crud.get_question_by_id(session, body.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")

    if question.question_type in {"mcq", "audio_mcq"}:
        is_correct, _ = evaluate_mcq_answer(body.submitted_answer, question)
        feedback = (
            f"Correct! Option {question.correct_answer.strip().upper()} is right."
            if is_correct
            else f"Incorrect. The correct option was {question.correct_answer.strip().upper()}."
        )
    else:
        is_correct, feedback = evaluate_free_text_answer(
            body.submitted_answer, question.correct_answer
        )

    saved_to_account = False
    if is_correct and user_id is not None:
        await crud.mark_question_solved(session, user_id, question.id)
        await session.commit()
        saved_to_account = True

    return {
        "question_id": question.id,
        "is_correct": is_correct,
        "feedback": feedback,
        "correct_answer": question.correct_answer,
        "explanation": question.explanation,
        "saved_to_account": saved_to_account
    }


@app.post("/api/grammar/quiz/mark-done")
async def mark_question_done_endpoint(
    body: MarkDoneRequest,
    user_id: int = Depends(require_user_id),
    session: AsyncSession = Depends(get_db)
):
    await crud.mark_question_solved(session, user_id, body.question_id)
    await session.commit()
    return {"status": "ok", "question_id": body.question_id}


@app.post("/api/grammar/quiz/complete")
async def complete_quiz_endpoint(
    body: CompleteQuizRequest,
    user_id: Optional[int] = Depends(get_optional_user_id),
    session: AsyncSession = Depends(get_db)
):
    if user_id is None:
        return {"saved": False, "detail": "Guest session — log in with Telegram to save history."}

    result = await crud.save_quiz_result(
        session=session,
        user_id=user_id,
        topic_id=body.topic_id,
        category=body.category,
        difficulty=body.difficulty,
        total_questions=body.total_questions,
        correct_answers=body.correct_answers,
        time_elapsed_seconds=body.time_elapsed_seconds,
        answers_data=[item.model_dump() for item in body.answers_data]
    )
    return {"saved": True, "quiz_result_id": result.id, "accuracy_rate": result.accuracy_rate}


@app.get("/api/profile")
async def get_profile_endpoint(
    user_id: int = Depends(require_user_id),
    session: AsyncSession = Depends(get_db)
):
    stats = await crud.get_user_statistics(session, user_id)
    return {
        "telegram_id": user_id,
        "total_quizzes": stats["total_quizzes"],
        "total_questions": stats["total_questions"],
        "total_correct": stats["total_correct"],
        "accuracy": stats["accuracy"],
        "categories": stats["categories"],
        "grammar_progress": stats["grammar_progress"]
    }


@app.post("/api/profile/reset-solved")
async def reset_solved_endpoint(
    body: ResetSolvedRequest,
    user_id: int = Depends(require_user_id),
    session: AsyncSession = Depends(get_db)
):
    cleared = await crud.reset_user_solved_questions(
        session=session,
        user_id=user_id,
        difficulty=body.difficulty,
        topic_id=body.topic_id
    )
    return {"cleared": cleared}
