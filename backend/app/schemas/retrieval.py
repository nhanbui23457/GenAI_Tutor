from __future__ import annotations

from typing import Any, Literal
import unicodedata

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.validation import database_text


class RetrievalQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=4000)
    grade_level: int | None = Field(default=None, ge=3, le=5, strict=True)
    series_code: Literal["CD", "CTST", "KNTT"] | None = None
    lesson_code: str | None = Field(default=None, pattern=r'^[A-Za-z0-9-]{1,40}$')
    limit: int = Field(default=5, ge=1, le=20, strict=True)

    @field_validator("question")
    @classmethod
    def normalize_question(cls, value: str) -> str:
        value = " ".join(unicodedata.normalize("NFC", database_text(value)).split())
        if not value:
            raise ValueError("Vui lòng nhập câu hỏi.")
        return value

    @field_validator("series_code", mode="before")
    @classmethod
    def normalize_series(cls, value):
        return value.strip().upper() if isinstance(value, str) else value


class ApprovedKULink(BaseModel):
    # These are editorial keys, not invented database knowledge_unit UUIDs.
    proposal_key: str
    role: Literal["primary", "supporting"]


class RetrievedContent(BaseModel):
    chunk_id: str
    title: str | None
    content: str
    content_type: str
    content_sha256: str
    grade_level: int
    series_code: str
    knowledge_units: list[ApprovedKULink]
    source: dict[str, Any]
    metadata: dict[str, Any]
    parent_question_id: str | None
    context_chunk_ids: list[str]
    requires_visual_context: bool
    images: list[dict[str, Any]]


class ContextContent(RetrievedContent):
    usage: Literal["linked_context_only"] = "linked_context_only"


class RetrievalHit(RetrievedContent):
    score: float
    context: list[ContextContent]


class RetrievalResult(BaseModel):
    status: Literal["ok", "no_match"]
    query: str
    grade_level: int | None
    series_code: str | None
    score_kind: Literal["cosine_similarity"] = "cosine_similarity"
    ranking_kind: Literal["cosine_similarity", "hybrid_rrf"] = "cosine_similarity"
    items: list[RetrievalHit]
