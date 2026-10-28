from uuid import UUID

from fastapi import APIRouter, Query

from app.api.dependencies import CurrentStudent
from app.schemas.session import MessageCreate, MessageResult, MessageView, Page, SessionClose, SessionCreate, SessionView
from app.services import session_service

router = APIRouter(prefix="/api/v1/learning-sessions", tags=["learning-sessions"])


@router.post("", response_model=SessionView, status_code=201)
def create(body: SessionCreate, student: CurrentStudent) -> dict:
    return session_service.create_session(student["id"], body.mode, body.current_lesson_id)


@router.get("", response_model=Page[SessionView])
def list_sessions(student: CurrentStudent, limit: int = Query(20, ge=1, le=100),
                  cursor: str | None = Query(None, max_length=512)) -> dict:
    return session_service.list_sessions(student["id"], limit, cursor)


@router.get("/{session_id}", response_model=SessionView)
def detail(session_id: UUID, student: CurrentStudent) -> dict:
    return session_service.get_session(student["id"], session_id)


@router.patch("/{session_id}", response_model=SessionView)
def close(session_id: UUID, body: SessionClose, student: CurrentStudent) -> dict:
    return session_service.close_session(student["id"], session_id, body.status)


@router.get("/{session_id}/messages", response_model=Page[MessageView])
def messages(session_id: UUID, student: CurrentStudent, limit: int = Query(50, ge=1, le=100),
             cursor: str | None = Query(None, max_length=512)) -> dict:
    return session_service.list_messages(student["id"], session_id, limit, cursor)


@router.post("/{session_id}/messages", response_model=MessageResult, status_code=201)
def send(session_id: UUID, body: MessageCreate, student: CurrentStudent) -> dict:
    return session_service.add_message(student["id"], session_id, body.content)
