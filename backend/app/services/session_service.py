from datetime import datetime, timedelta, timezone
from uuid import UUID

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.core.config import get_settings
from app.core.errors import APIError
from app.core.pagination import decode_cursor, encode_cursor
from app.db.client import get_connection

SESSION_COLUMNS = "id, current_lesson_id, mode, status, started_at, ended_at"
MESSAGE_COLUMNS = """id, session_id,
    CASE WHEN role = 'student' THEN 'user' ELSE role END AS role,
    content, created_at, COALESCE(metadata->>'is_demo' = 'true', FALSE) AS is_demo"""


def _owned_session(cursor, student_id: UUID, session_id: UUID, *, lock: bool = False) -> dict:
    cursor.execute(
        f"SELECT {SESSION_COLUMNS} FROM public.learning_sessions "
        "WHERE id = %s AND student_id = %s" + (" FOR UPDATE" if lock else ""),
        (session_id, student_id),
    )
    row = cursor.fetchone()
    if row is None:
        raise APIError(404, "session_not_found", "Không tìm thấy phiên học.")
    return row


def create_session(student_id: UUID, mode: str, lesson_id: UUID | None) -> dict:
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        if lesson_id is not None:
            cursor.execute("SELECT id FROM public.lessons WHERE id = %s FOR KEY SHARE", (lesson_id,))
            if cursor.fetchone() is None:
                raise APIError(404, "lesson_not_found", "Không tìm thấy bài học.")
        cursor.execute(
            "INSERT INTO public.learning_sessions (student_id, current_lesson_id, mode) "
            f"VALUES (%s, %s, %s) RETURNING {SESSION_COLUMNS}",
            (student_id, lesson_id, mode),
        )
        return cursor.fetchone()


def list_sessions(student_id: UUID, limit: int, page_cursor: str | None) -> dict:
    before = decode_cursor(page_cursor)
    condition = " AND (started_at, id) < (%s, %s)" if before else ""
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            f"SELECT {SESSION_COLUMNS} FROM public.learning_sessions WHERE student_id = %s"
            + condition + " ORDER BY started_at DESC, id DESC LIMIT %s",
            [student_id, *(before or ()), limit + 1],
        )
        rows = cursor.fetchall()
    items = rows[:limit]
    next_cursor = encode_cursor(items[-1]["started_at"], items[-1]["id"]) if len(rows) > limit else None
    return {"items": items, "next_cursor": next_cursor}


def get_session(student_id: UUID, session_id: UUID) -> dict:
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        return _owned_session(cursor, student_id, session_id)


def close_session(student_id: UUID, session_id: UUID, status: str) -> dict:
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        row = _owned_session(cursor, student_id, session_id, lock=True)
        if row["status"] == status:
            return row
        if row["status"] != "active":
            raise APIError(409, "session_closed", "Phiên học đã kết thúc.")
        cursor.execute(
            "UPDATE public.learning_sessions SET status = %s, ended_at = clock_timestamp() "
            f"WHERE id = %s AND student_id = %s RETURNING {SESSION_COLUMNS}",
            (status, session_id, student_id),
        )
        return cursor.fetchone()


def list_messages(student_id: UUID, session_id: UUID, limit: int, page_cursor: str | None) -> dict:
    before = decode_cursor(page_cursor)
    condition = " AND (created_at, id) < (%s, %s)" if before else ""
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        _owned_session(cursor, student_id, session_id)
        cursor.execute(
            f"SELECT {MESSAGE_COLUMNS} FROM public.chat_messages "
            "WHERE session_id = %s AND role IN ('student', 'assistant')"
            + condition + " ORDER BY created_at DESC, id DESC LIMIT %s",
            [session_id, *(before or ()), limit + 1],
        )
        rows = cursor.fetchall()
    items = rows[:limit]
    next_cursor = encode_cursor(items[-1]["created_at"], items[-1]["id"]) if len(rows) > limit else None
    return {"items": list(reversed(items)), "next_cursor": next_cursor}


def _insert_message(cursor, session_id: UUID, role: str, content: str, when: datetime, demo: bool) -> dict:
    cursor.execute(
        "INSERT INTO public.chat_messages (session_id, role, content, created_at, metadata) "
        f"VALUES (%s, %s, %s, %s, %s) RETURNING {MESSAGE_COLUMNS}",
        (session_id, role, content, when, Jsonb({"is_demo": True, "generator": "week4_demo"} if demo else {})),
    )
    return cursor.fetchone()


def add_message(student_id: UUID, session_id: UUID, content: str) -> dict:
    demo = get_settings().demo_replies
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        session = _owned_session(cursor, student_id, session_id, lock=True)
        if session["status"] != "active":
            raise APIError(409, "session_closed", "Phiên học đã kết thúc.")
        cursor.execute("SELECT MAX(created_at) AS latest FROM public.chat_messages WHERE session_id = %s", (session_id,))
        latest = cursor.fetchone()["latest"]
        when = datetime.now(timezone.utc)
        if latest is not None:
            when = max(when, latest + timedelta(microseconds=1))
        messages = [_insert_message(cursor, session_id, "student", content, when, False)]
        if demo:
            messages.append(_insert_message(
                cursor, session_id, "assistant",
                "Đây là phản hồi thử nghiệm. Câu hỏi của em đã được lưu; gia sư AI sẽ trả lời khi được kết nối.",
                when + timedelta(microseconds=1), True,
            ))
    return {"messages": messages, "reply_mode": "demo" if demo else "none"}
