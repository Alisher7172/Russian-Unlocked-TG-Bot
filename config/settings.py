from typing import Annotated, Any, List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    bot_token: str = Field(default="YOUR_BOT_TOKEN_HERE", description="Telegram Bot API Token")
    admin_ids: Annotated[List[int], NoDecode] = Field(
        default_factory=list,
        description="List of Telegram Admin User IDs"
    )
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

    @field_validator("admin_ids", mode="before")
    @classmethod
    def parse_admin_ids(cls, v: Any) -> List[int]:
        if v is None or v == "":
            return []
        if isinstance(v, int):
            return [v]
        if isinstance(v, (list, tuple, set)):
            return [int(x) for x in v]
        if isinstance(v, str):
            cleaned = v.strip().lstrip("[").rstrip("]")
            if not cleaned:
                return []
            return [int(item.strip()) for item in cleaned.split(",") if item.strip()]
        raise ValueError(f"Invalid ADMIN_IDS format: {v!r}")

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
