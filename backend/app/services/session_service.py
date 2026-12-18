from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from uuid import UUID

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.core.config import get_settings
from app.core.errors import APIError
from app.core.pagination import decode_cursor, encode_cursor
from app.core.session_pagination import decode_session_cursor, encode_session_cursor
from app.db.client import get_connection
from app.schemas.session import DEFAULT_SESSION_TITLE

SESSION_COLUMNS = "id, current_lesson_id, mode, status, started_at, ended_at, title, updated_at"
MESSAGE_COLUMNS = """id, session_id,
    CASE WHEN role = 'student' THEN 'user' ELSE role END AS role,
    content, created_at, COALESCE(metadata->>'is_demo' = 'true', FALSE) AS is_demo,
    metadata->'tutor' AS tutor"""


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


def create_session(student_id: UUID, mode: str, lesson_id: UUID | None, title: str | None = None,
                   *, connection=None) -> dict:
    # B6 may join parent creation to tutor state initialization; legacy callers own their transaction.
    with (get_connection() if connection is None else nullcontext(connection)) as connection, connection.cursor(row_factory=dict_row) as cursor:
        if lesson_id is not None:
            cursor.execute("SELECT id FROM public.lessons WHERE id = %s FOR KEY SHARE", (lesson_id,))
            if cursor.fetchone() is None:
                raise APIError(404, "lesson_not_found", "Không tìm thấy bài học.")
        cursor.execute(
            "INSERT INTO public.learning_sessions (student_id, current_lesson_id, mode, title) "
            f"VALUES (%s, %s, %s, %s) RETURNING {SESSION_COLUMNS}",
            (student_id, lesson_id, mode, title if title is not None else DEFAULT_SESSION_TITLE),
        )
        return cursor.fetchone()


def list_sessions(student_id: UUID, limit: int, page_cursor: str | None, *, week6_free_chat: bool = False,
                  skip_empty_chats: bool = False) -> dict:
    decoded = decode_session_cursor(page_cursor, student_id)
    before = decoded[1] if decoded else None
    condition = " AND (updated_at, id) < (%s, %s)" if before else ""
    # Trang Tiến độ: bỏ cuộc trò chuyện Gia sư em chưa hỏi câu nào (chỉ mở trang rồi rời đi).
    # Tính là "đã hỏi" khi có tin nhắn của em không phải thao tác hệ thống (week6 ghi
    # set_context... thành tin nhắn "Thao tác: ..."; tin nhắn kiểu cũ không có sự kiện vẫn tính).
    # Phiên học bài, luyện tập giữ nguyên.
    empty_chats = (" AND (mode <> 'free_chat' OR EXISTS (SELECT 1 FROM public.chat_messages m"
                   " WHERE m.session_id = public.learning_sessions.id AND m.role = 'student'"
                   " AND NOT EXISTS (SELECT 1 FROM public.tutor_events e WHERE e.user_message_id = m.id"
                   " AND e.request_payload->>'action' <> 'chat')))") if skip_empty_chats else ""
    # Lịch sử Gia sư chỉ liệt kê cuộc trò chuyện em đã hỏi ít nhất một câu (sự kiện "chat"):
    # mở trang rồi rời đi không để lại mục rỗng. Phiên rỗng vẫn mở lại được theo id.
    scope = (" AND mode = 'free_chat' AND current_lesson_id IS NULL"
             " AND EXISTS (SELECT 1 FROM public.session_tutor_state t"
             " WHERE t.session_id = public.learning_sessions.id)"
             " AND EXISTS (SELECT 1 FROM public.tutor_events e"
             " WHERE e.session_id = public.learning_sessions.id"
             " AND e.request_payload->>'action' = 'chat')") if week6_free_chat else ""
    scope += empty_chats
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        # Revision and page see the same MVCC snapshot even with concurrent writes.
        cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        cursor.execute(
            "SELECT md5(COALESCE(string_agg(id::text || ':' || updated_at::text, ',' ORDER BY id), '')) "
            "AS revision FROM public.learning_sessions WHERE student_id = %s" + scope, (student_id,),
        )
        revision = cursor.fetchone()["revision"]
        if decoded and decoded[0] != revision:
            raise APIError(409, "session_list_changed", "Danh sách đã có hoạt động mới. Hãy tải lại từ trang đầu.")
        cursor.execute(
            f"SELECT {SESSION_COLUMNS} FROM public.learning_sessions WHERE student_id = %s" + scope
            + condition + " ORDER BY updated_at DESC, id DESC LIMIT %s",
            [student_id, *(before or ()), limit + 1],
        )
        rows = cursor.fetchall()
    items = rows[:limit]
    next_cursor = encode_session_cursor(items[-1]["updated_at"], items[-1]["id"], student_id, revision) if len(rows) > limit else None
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


def rename_session(student_id: UUID, session_id: UUID, title: str) -> dict:
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        row = _owned_session(cursor, student_id, session_id, lock=True)
        if row["title"] == title:
            return row
        cursor.execute(
            "UPDATE public.learning_sessions SET title = %s "
            f"WHERE id = %s AND student_id = %s RETURNING {SESSION_COLUMNS}",
            (title, session_id, student_id),
        )
        return cursor.fetchone()


def resume_session(student_id: UUID, session_id: UUID) -> dict:
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        row = _owned_session(cursor, student_id, session_id, lock=True)
        if row["status"] == "active":
            return row
        cursor.execute(
            "UPDATE public.learning_sessions SET status = 'active', ended_at = NULL "
            f"WHERE id = %s AND student_id = %s RETURNING {SESSION_COLUMNS}",
            (session_id, student_id),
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
