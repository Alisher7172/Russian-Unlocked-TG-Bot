import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import event, text
from config.settings import settings
from database.models import Base

logger = logging.getLogger(__name__)

# Ensure SQLite URL compatibility and async driver
db_url = settings.database_url
if db_url.startswith("sqlite:///"):
    db_url = db_url.replace("sqlite:///", "sqlite+aiosqlite:///")

engine = create_async_engine(
    db_url,
    echo=False,
    future=True,
    connect_args={"timeout": 30.0} if "sqlite" in db_url else {}
)


@event.listens_for(engine.sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA busy_timeout=30000;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.execute("PRAGMA foreign_keys=ON;")
    finally:
        cursor.close()


async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def _migrate_legacy_skill_categories_sync(conn) -> None:
    """
    If an existing SQLite DB still has the legacy `category` column
    (speaking/writing/reading/listening) on `topics` or `questions`,
    migrates all rows to the new thematic Grammar schema without losing data.
    """
    topics_cols = {
        row[1] for row in conn.execute(text("PRAGMA table_info(topics)")).fetchall()
    }
    questions_cols = {
        row[1] for row in conn.execute(text("PRAGMA table_info(questions)")).fetchall()
    }

    if "category" not in topics_cols and "category" not in questions_cols:
        return

    logger.info("Migrating legacy skill categories in SQLite to thematic Grammar schema...")
    conn.execute(text("PRAGMA foreign_keys=OFF;"))

    try:
        # 1. Rebuild topics without `category`, merging duplicate topic names
        if "category" in topics_cols:
            conn.execute(text("""
                CREATE TABLE topics_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR(128) NOT NULL UNIQUE,
                    is_active BOOLEAN NOT NULL DEFAULT 1
                );
            """))
            conn.execute(text("""
                INSERT INTO topics_new (name, is_active)
                SELECT name, MAX(is_active) FROM topics GROUP BY name;
            """))

            # Map old topic_id -> new topic_id
            old_to_new = {}
            rows = conn.execute(text("""
                SELECT t_old.id, t_new.id
                FROM topics t_old
                JOIN topics_new t_new ON t_old.name = t_new.name
            """)).fetchall()
            for old_id, new_id in rows:
                old_to_new[old_id] = new_id
        else:
            old_to_new = None

        # 2. Rebuild questions without `category`
        if "category" in questions_cols or old_to_new is not None:
            conn.execute(text("""
                CREATE TABLE questions_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
                    difficulty VARCHAR(32) NOT NULL,
                    question_type VARCHAR(32) NOT NULL DEFAULT 'mcq',
                    question_text TEXT NOT NULL,
                    media_ref VARCHAR(512),
                    option_a TEXT,
                    option_b TEXT,
                    option_c TEXT,
                    option_d TEXT,
                    correct_answer TEXT NOT NULL,
                    explanation TEXT,
                    created_at DATETIME NOT NULL
                );
            """))
            q_rows = conn.execute(text("""
                SELECT id, topic_id, difficulty, question_type, question_text, media_ref,
                       option_a, option_b, option_c, option_d, correct_answer, explanation, created_at
                FROM questions
            """)).fetchall()
            for row in q_rows:
                new_topic_id = old_to_new.get(row[1], row[1]) if old_to_new is not None else row[1]
                conn.execute(
                    text("""
                        INSERT INTO questions_new (
                            id, topic_id, difficulty, question_type, question_text, media_ref,
                            option_a, option_b, option_c, option_d, correct_answer, explanation, created_at
                        ) VALUES (
                            :id, :topic_id, :difficulty, :question_type, :question_text, :media_ref,
                            :option_a, :option_b, :option_c, :option_d, :correct_answer, :explanation, :created_at
                        )
                    """),
                    {
                        "id": row[0],
                        "topic_id": new_topic_id,
                        "difficulty": row[2],
                        "question_type": row[3],
                        "question_text": row[4],
                        "media_ref": row[5],
                        "option_a": row[6],
                        "option_b": row[7],
                        "option_c": row[8],
                        "option_d": row[9],
                        "correct_answer": row[10],
                        "explanation": row[11],
                        "created_at": row[12],
                    }
                )

            # Update quiz_results.topic_id if topics were merged
            if old_to_new is not None:
                for old_id, new_id in old_to_new.items():
                    if old_id != new_id:
                        conn.execute(
                            text("UPDATE quiz_results SET topic_id = :new_id WHERE topic_id = :old_id"),
                            {"new_id": new_id, "old_id": old_id}
                        )

            conn.execute(text("DROP TABLE questions;"))
            conn.execute(text("ALTER TABLE questions_new RENAME TO questions;"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_questions_topic_id ON questions (topic_id);"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_questions_difficulty ON questions (difficulty);"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_questions_question_type ON questions (question_type);"))

        if "category" in topics_cols:
            conn.execute(text("DROP TABLE topics;"))
            conn.execute(text("ALTER TABLE topics_new RENAME TO topics;"))
            conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_topics_name ON topics (name);"))

        logger.info("Legacy SQLite migration completed successfully.")
    finally:
        conn.execute(text("PRAGMA foreign_keys=ON;"))


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_migrate_legacy_skill_categories_sync)
