from __future__ import annotations

from datetime import datetime
from typing import Annotated, Generic, Literal, TypeVar
from uuid import UUID
import unicodedata

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, model_validator

from app.schemas.validation import database_text

T = TypeVar("T")
DEFAULT_SESSION_TITLE = "Cuộc trò chuyện mới"


def normalize_title(value: object) -> object:
    if isinstance(value, str):
        database_text(value)
        if any(unicodedata.category(char) == "Cc" for char in value):
            raise ValueError("Tên cuộc trò chuyện không được chứa ký tự điều khiển.")
        return value.strip()
    return value


SessionTitle = Annotated[str, BeforeValidator(normalize_title), Field(min_length=1, max_length=120)]


class Page(BaseModel, Generic[T]):
    items: list[T]
    next_cursor: str | None


class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["lesson", "practice", "quiz", "free_chat"] = "free_chat"
    current_lesson_id: UUID | None = None
    title: SessionTitle | None = None

    @model_validator(mode="after")
    def require_lesson(self) -> SessionCreate:
        if self.mode != "free_chat" and self.current_lesson_id is None:
            raise ValueError("Chế độ học/luyện tập cần current_lesson_id.")
        return self


class SessionClose(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["completed", "abandoned"]


class SessionRename(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: SessionTitle


class SessionView(BaseModel):
    id: UUID
    current_lesson_id: UUID | None
    mode: str
    status: str
    started_at: datetime
    ended_at: datetime | None
    title: str
    updated_at: datetime


class MessageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    content: Annotated[str, AfterValidator(database_text)] = Field(min_length=1, max_length=4000)


class MessageSource(BaseModel):
    chunk_id: str
    title: str | None
    series_code: str
    page_start: int | None
    page_end: int | None
    # Số trang in trên sách; tin nhắn lưu trước đây không có.
    book_title: str | None = None
    book_page_start: int | None = None
    book_page_end: int | None = None


class MessageAttribution(BaseModel):
    # A narrow public projection, never the full stored event metadata.
    generator: Literal['mock', 'backend', 'gemini', 'freellmapi', 'ollama']
    source_refs: list[MessageSource] = Field(max_length=5)


class MessageView(BaseModel):
    id: UUID
    session_id: UUID
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
    is_demo: bool
    tutor: MessageAttribution | None = None


class MessageResult(BaseModel):
    messages: list[MessageView]
    reply_mode: Literal["demo", "none"]
