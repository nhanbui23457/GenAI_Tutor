from __future__ import annotations

from datetime import datetime
from typing import Annotated, Generic, Literal, TypeVar
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from app.schemas.validation import database_text

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    next_cursor: str | None


class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["lesson", "practice", "quiz", "free_chat"] = "free_chat"
    current_lesson_id: UUID | None = None

    @model_validator(mode="after")
    def require_lesson(self) -> SessionCreate:
        if self.mode != "free_chat" and self.current_lesson_id is None:
            raise ValueError("Chế độ học/luyện tập cần current_lesson_id.")
        return self


class SessionClose(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["completed", "abandoned"]


class SessionView(BaseModel):
    id: UUID
    current_lesson_id: UUID | None
    mode: str
    status: str
    started_at: datetime
    ended_at: datetime | None


class MessageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    content: Annotated[str, AfterValidator(database_text)] = Field(min_length=1, max_length=4000)


class MessageView(BaseModel):
    id: UUID
    session_id: UUID
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
    is_demo: bool


class MessageResult(BaseModel):
    messages: list[MessageView]
    reply_mode: Literal["demo", "none"]
