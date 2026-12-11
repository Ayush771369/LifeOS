"""Environment-driven application configuration."""

from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


def is_in_memory_sqlite(database_url: str) -> bool:
    """Return True when the SQLite URL points to an in-memory database."""
    return database_url in ("sqlite://", "sqlite:///:memory:") or ":memory:" in database_url


def resolve_database_url(database_url: str, base_dir: Path = BACKEND_DIR) -> str:
    """Resolve relative file-backed SQLite URLs against the backend root directory."""
    if is_in_memory_sqlite(database_url):
        return database_url
    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        return database_url

    raw_path = database_url[len(prefix) :]
    path = Path(raw_path)
    if not path.is_absolute():
        path = (base_dir / path).resolve()
    return f"{prefix}{path.as_posix()}"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or `.env`."""

    app_name: str = "LifeOS"
    app_env: Literal["development", "test", "production"] = "development"
    api_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./data/lifeos.db"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    schema_version: int = 1

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("api_prefix")
    @classmethod
    def normalize_api_prefix(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not cleaned.startswith("/"):
            cleaned = f"/{cleaned}"
        return cleaned

    @property
    def resolved_database_url(self) -> str:
        """Return the database URL with relative SQLite paths anchored to `backend/`."""
        return resolve_database_url(self.database_url)
