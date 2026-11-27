from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
from typing import List
import os


class Settings(BaseSettings):
    bot_token: str = Field(default="YOUR_BOT_TOKEN_HERE", description="Telegram Bot API Token")
    admin_ids: List[int] = Field(default_factory=list, description="List of Telegram Admin User IDs")
    database_url: str = Field(
        default="sqlite+aiosqlite:///russian_unlocked.db",
        description="Async SQLAlchemy database connection URL"
    )
    quiz_questions_per_session: int = Field(
        default=5,
        description="Default number of questions sampled per quiz session"
    )
    media_audio_dir: str = Field(
        default="media/audio",
        description="Directory storing listening audio files"
    )
    max_excel_file_size_mb: int = Field(
        default=10,
        description="Maximum accepted size in MB for uploaded Excel files"
    )

    @field_validator("database_url", mode="before")
    @classmethod
    def sanitize_database_url(cls, v: str) -> str:
        if not v or "USER:PASSWORD" in v or "HOST:PORT" in v:
            return "sqlite+aiosqlite:///russian_unlocked.db"
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
