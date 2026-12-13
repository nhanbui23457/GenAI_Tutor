from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@dataclass(frozen=True)
class Settings:
    app_name: str = field(default_factory=lambda: os.getenv("APP_NAME", "GenAI Tutor Backend"))
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    app_host: str = field(default_factory=lambda: os.getenv("APP_HOST", "0.0.0.0"))
    app_port: int = field(default_factory=lambda: int(os.getenv("APP_PORT", "8000")))
    curriculum_source_dir: str = field(default_factory=lambda: os.getenv("CURRICULUM_SOURCE_DIR", ""))
    curriculum_media_dir: str = field(default_factory=lambda: os.getenv("CURRICULUM_MEDIA_DIR", ""))
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", ""), repr=False)
    jwt_secret: str = field(default_factory=lambda: os.getenv("JWT_SECRET", ""), repr=False)
    access_token_minutes: int = field(default_factory=lambda: int(os.getenv("ACCESS_TOKEN_MINUTES", "30")))
    demo_replies: bool = field(default_factory=lambda: os.getenv("DEMO_REPLIES", "false").lower() == "true")
    week6_api_enabled: bool = field(default_factory=lambda: os.getenv("WEEK6_API_ENABLED", "false").strip().lower() == "true")
    week6_practice_approved_enabled: bool = field(default_factory=lambda: os.getenv("WEEK6_PRACTICE_APPROVED_ENABLED", "false").strip().lower() == "true")
    week6_lesson_rag_enabled: bool = field(default_factory=lambda: os.getenv("WEEK6_LESSON_RAG_ENABLED", "false").strip().lower() == "true")
    tutor_provider: str = field(default_factory=lambda: os.getenv("TUTOR_PROVIDER", "fake").strip().lower())
    free_chat_general_ai_enabled: bool = field(default_factory=lambda: os.getenv("FREE_CHAT_GENERAL_AI_ENABLED", "false").strip().lower() == "true")
    ollama_base_url: str = field(default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip())
    ollama_model: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "qwen2.5:3b").strip())
    freellm_base_url: str = field(default_factory=lambda: os.getenv("FREELLM_BASE_URL", "http://127.0.0.1:3001/v1").strip())
    freellm_api_key: str = field(default_factory=lambda: os.getenv("FREELLM_API_KEY", "").strip(), repr=False)
    freellm_model: str = field(default_factory=lambda: os.getenv("FREELLM_MODEL", "").strip())
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", "").strip(), repr=False)
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "").strip())
    # Models tried in order when GEMINI_MODEL is rate-limited or unavailable (free-tier quota is per model).
    gemini_fallback_models: tuple[str, ...] = field(default_factory=lambda: tuple(
        name.strip() for name in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",") if name.strip()))
    embedding_model: str = field(default_factory=lambda: os.getenv("EMBEDDING_MODEL", "").strip())
    embedding_dimensions: int = field(default_factory=lambda: int(os.getenv("EMBEDDING_DIMENSIONS", "0")))
    embedding_version: str = field(default_factory=lambda: os.getenv("EMBEDDING_VERSION", "").strip())
    embedding_provider: str = field(default_factory=lambda: os.getenv("EMBEDDING_PROVIDER", "none").strip().lower())
    embedding_local_model_dir: str = field(default_factory=lambda: os.getenv("EMBEDDING_LOCAL_MODEL_DIR", "").strip())
    embedding_cpu_threads: int = field(default_factory=lambda: int(os.getenv("EMBEDDING_CPU_THREADS", "2")))
    retrieval_min_score: float = field(default_factory=lambda: float(os.getenv("RETRIEVAL_MIN_SCORE", "0.3")))
    cors_origins: tuple[str, ...] = field(default_factory=lambda: tuple(
        origin.strip() for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",") if origin.strip()
    ))

    def __post_init__(self) -> None:
        if self.week6_practice_approved_enabled:
            if self.app_env != "test":
                raise ValueError("WEEK6_PRACTICE_APPROVED_ENABLED is allowed only in test")
            if urlsplit(self.database_url).hostname not in {"localhost", "127.0.0.1", "::1"}:
                raise ValueError("Approved Practice installer requires an explicitly configured local test PostgreSQL URL")
        if self.week6_lesson_rag_enabled and self.app_env != "test":
            raise ValueError("WEEK6_LESSON_RAG_ENABLED is allowed only in test")
        if self.tutor_provider not in {"fake", "gemini", "freellmapi", "ollama"}:
            raise ValueError("TUTOR_PROVIDER must be fake, gemini, freellmapi or ollama")
        if self.tutor_provider == "freellmapi" and self.app_env != "test":
            raise ValueError("FreeLLMAPI integration currently requires APP_ENV=test")
        if self.embedding_provider not in {"none", "onnx_e5"}:
            raise ValueError("EMBEDDING_PROVIDER must be none or onnx_e5")
        if not 1 <= self.embedding_cpu_threads <= 16:
            raise ValueError("EMBEDDING_CPU_THREADS must be between 1 and 16")
        if not 0 <= self.embedding_dimensions <= 16000:
            raise ValueError("EMBEDDING_DIMENSIONS must be between 0 (not configured) and 16000")
        if not 0 <= self.retrieval_min_score <= 1:
            raise ValueError("RETRIEVAL_MIN_SCORE must be between 0 and 1")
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
