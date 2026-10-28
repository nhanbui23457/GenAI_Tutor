from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@dataclass(frozen=True)
class Settings:
    app_name: str = field(default_factory=lambda: os.getenv("APP_NAME", "GenAI Tutor Backend"))
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    app_host: str = field(default_factory=lambda: os.getenv("APP_HOST", "0.0.0.0"))
    app_port: int = field(default_factory=lambda: int(os.getenv("APP_PORT", "8000")))
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", ""), repr=False)
    jwt_secret: str = field(default_factory=lambda: os.getenv("JWT_SECRET", ""), repr=False)
    access_token_minutes: int = field(default_factory=lambda: int(os.getenv("ACCESS_TOKEN_MINUTES", "30")))
    demo_replies: bool = field(default_factory=lambda: os.getenv("DEMO_REPLIES", "false").lower() == "true")
    cors_origins: tuple[str, ...] = field(default_factory=lambda: tuple(
        origin.strip() for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",") if origin.strip()
    ))

    def __post_init__(self) -> None:
        if not 1 <= self.access_token_minutes <= 60:
            raise ValueError("ACCESS_TOKEN_MINUTES must be between 1 and 60")
        if "*" in self.cors_origins:
            raise ValueError("CORS_ORIGINS must list explicit origins")
        if self.demo_replies and self.app_env not in {"development", "test"}:
            raise ValueError("DEMO_REPLIES is allowed only in development/test")

    @property
    def database_configured(self) -> bool:
        return bool(self.database_url.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
