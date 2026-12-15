from uuid import UUID
import json
from fastapi.responses import StreamingResponse
from fastapi import APIRouter, Query

from app.api.dependencies import CurrentStudent
from app.schemas.session import MessageCreate, MessageResult, MessageView, Page, SessionClose, SessionCreate, SessionRename, SessionView
from app.services import session_service

router = APIRouter(prefix="/api/v1/learning-sessions", tags=["learning-sessions"])


@router.post("", response_model=SessionView, status_code=201)
def create(body: SessionCreate, student: CurrentStudent) -> dict:
    return session_service.create_session(student["id"], body.mode, body.current_lesson_id, body.title)


@router.get("", response_model=Page[SessionView])
def list_sessions(student: CurrentStudent, limit: int = Query(20, ge=1, le=100),
                  cursor: str | None = Query(None, max_length=512),
                  skip_empty_chats: bool = Query(False, description="Bỏ cuộc trò chuyện Gia sư chưa có câu hỏi nào (trang Tiến độ).")) -> dict:
    return session_service.list_sessions(student["id"], limit, cursor, skip_empty_chats=skip_empty_chats)


@router.get("/{session_id}", response_model=SessionView)
def detail(session_id: UUID, student: CurrentStudent) -> dict:
    return session_service.get_session(student["id"], session_id)


@router.patch("/{session_id}", response_model=SessionView)
def close(session_id: UUID, body: SessionClose, student: CurrentStudent) -> dict:
    return session_service.close_session(student["id"], session_id, body.status)


@router.patch("/{session_id}/title", response_model=SessionView)
def rename(session_id: UUID, body: SessionRename, student: CurrentStudent) -> dict:
    return session_service.rename_session(student["id"], session_id, body.title)


@router.post("/{session_id}/resume", response_model=SessionView)
def resume(session_id: UUID, student: CurrentStudent) -> dict:
    return session_service.resume_session(student["id"], session_id)


@router.get("/{session_id}/messages", response_model=Page[MessageView])
def messages(session_id: UUID, student: CurrentStudent, limit: int = Query(50, ge=1, le=100),
             cursor: str | None = Query(None, max_length=512)) -> dict:
    return session_service.list_messages(student["id"], session_id, limit, cursor)


@router.post("/{session_id}/messages", response_model=MessageResult, status_code=201,
             deprecated=True, description='Legacy free-chat history; use /api/v1/week6/sessions for the AI tutor.')
def send(session_id: UUID, body: MessageCreate, student: CurrentStudent) -> dict:
    return session_service.add_message(student["id"], session_id, body.content)

@router.post("/{session_id}/messages/stream", deprecated=True,
             description='Legacy demo stream; use /api/v1/week6/sessions for the AI tutor.')
def send_stream(
    session_id: UUID,
    body: MessageCreate,
    student: CurrentStudent,
) -> StreamingResponse:
    result = session_service.add_message(
        student["id"],
        session_id,
        body.content,
    )

    # Lấy phản hồi assistant nếu chế độ demo đang bật.
    assistant_message = next(
        (
            message
            for message in result["messages"]
            if message["role"] == "assistant"
        ),
        None,
    )

    def event(data: dict) -> str:
        return f"data: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"

    def generate():
        if assistant_message is None:
            yield event({
                "type": "error",
                "message": (
                    "Chưa có phản hồi từ gia sư AI. "
                    "Hãy kiểm tra cấu hình demo_replies hoặc kết nối AI."
                ),
            })
            return

        content = assistant_message["content"]

        # Chia nội dung thành các đoạn nhỏ để frontend hiển thị dần.
        chunk_size = 8
        for index in range(0, len(content), chunk_size):
            yield event({
                "type": "delta",
                "content": content[index:index + chunk_size],
            })

        yield event({
            "type": "done",
            "message": assistant_message,
        })

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
