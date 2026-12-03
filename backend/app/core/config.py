import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, List

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


def _default_database_url() -> str:
    if os.environ.get("VERCEL"):
        return "sqlite:////tmp/shopping_system.db"
    return f"sqlite:///{(BASE_DIR / 'data' / 'shopping_system.db').as_posix()}"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    APP_NAME: str = "AI-Based Shopping System API"
    APP_ENV: str = "development"
    DEBUG: bool = True
    AUTO_SEED: bool = True
    API_V1_PREFIX: str = "/api/v1"
    DATABASE_URL: str = _default_database_url()
    SECRET_KEY: str = "dev-secret-change-in-production-ai-shop-2026"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    CORS_ORIGINS: Annotated[List[str], NoDecode] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
    DEFAULT_LANGUAGE: str = "en"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: Any) -> List[str]:
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                return [str(x).strip() for x in json.loads(raw) if str(x).strip()]
            return [item.strip() for item in raw.split(",") if item.strip()]
        return value

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
