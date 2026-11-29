from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import (
    BigInteger, Integer, String, Text, Boolean, Float, DateTime,
    ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    full_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    last_active_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now)

    quiz_results: Mapped[List["QuizResult"]] = relationship(
        "QuizResult", back_populates="user", cascade="all, delete-orphan"
    )
    solved_questions: Mapped[List["UserSolvedQuestion"]] = relationship(
        "UserSolvedQuestion", back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User {self.telegram_id} ({self.username})>"


class Topic(Base):
    """Represents a thematic Grammar category (e.g. Food, Person, General Questions)."""
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    questions: Mapped[List["Question"]] = relationship(
        "Question", back_populates="topic", cascade="all, delete-orphan"
    )
    quiz_results: Mapped[List["QuizResult"]] = relationship(
        "QuizResult", back_populates="topic"
    )

    def __repr__(self) -> str:
        return f"<Topic {self.name}>"


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    topic_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("topics.id", ondelete="CASCADE"), index=True
    )
    difficulty: Mapped[str] = mapped_column(String(32), index=True)
    question_type: Mapped[str] = mapped_column(String(32), default="mcq", index=True)
    question_text: Mapped[str] = mapped_column(Text)
    media_ref: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    option_a: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    option_b: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    option_c: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    option_d: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    correct_answer: Mapped[str] = mapped_column(Text)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

    topic: Mapped["Topic"] = relationship("Topic", back_populates="questions")
    answers: Mapped[List["UserAnswer"]] = relationship("UserAnswer", back_populates="question")
    solved_by: Mapped[List["UserSolvedQuestion"]] = relationship(
        "UserSolvedQuestion", back_populates="question", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Question {self.id} [{self.difficulty}]>"


class UserSolvedQuestion(Base):
    """Tracks questions that a user has solved / marked as done."""
    __tablename__ = "user_solved_questions"
    __table_args__ = (
        UniqueConstraint("user_id", "question_id", name="uq_user_solved_question"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), index=True
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("questions.id", ondelete="CASCADE"), index=True
    )
    solved_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

    user: Mapped["User"] = relationship("User", back_populates="solved_questions")
    question: Mapped["Question"] = relationship("Question", back_populates="solved_by")


class QuizResult(Base):
    __tablename__ = "quiz_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), index=True
    )
    topic_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True
    )
    category: Mapped[str] = mapped_column(String(128))
    difficulty: Mapped[str] = mapped_column(String(32))
    total_questions: Mapped[int] = mapped_column(Integer)
    correct_answers: Mapped[int] = mapped_column(Integer)
    accuracy_rate: Mapped[float] = mapped_column(Float)
    time_elapsed_seconds: Mapped[float] = mapped_column(Float)
    completed_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

    user: Mapped["User"] = relationship("User", back_populates="quiz_results")
    topic: Mapped[Optional["Topic"]] = relationship("Topic", back_populates="quiz_results")
    user_answers: Mapped[List["UserAnswer"]] = relationship(
        "UserAnswer", back_populates="quiz_result", cascade="all, delete-orphan"
    )


class UserAnswer(Base):
    __tablename__ = "user_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    quiz_result_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("quiz_results.id", ondelete="CASCADE"), index=True
    )
    question_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("questions.id", ondelete="SET NULL"), nullable=True
    )
    user_submitted_answer: Mapped[str] = mapped_column(Text)
    is_correct: Mapped[bool] = mapped_column(Boolean)
    answered_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

    quiz_result: Mapped["QuizResult"] = relationship("QuizResult", back_populates="user_answers")
    question: Mapped[Optional["Question"]] = relationship("Question", back_populates="answers")


class WebVisit(Base):
    """Tracks page visits on the Web App and Telegram Mini App."""
    __tablename__ = "web_visits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    visitor_id: Mapped[str] = mapped_column(String(64), index=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="SET NULL"), nullable=True, index=True
    )
    path: Mapped[str] = mapped_column(String(128), default="/")
    source: Mapped[str] = mapped_column(String(32), default="web")
    visited_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, index=True)
