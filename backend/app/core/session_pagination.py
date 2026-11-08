"""Versioned, account-scoped cursors for a list ordered by mutable activity.

A changed list must be restarted, never silently appended with missing sessions.
Message cursors keep their existing format and immutable created_at ordering.
"""
import base64
import binascii
import json
import re
from datetime import datetime
from uuid import UUID

from app.core.errors import APIError
from app.core.pagination import decode_cursor, encode_cursor


def encode_session_cursor(timestamp: datetime, item_id: UUID, student_id: UUID, revision: str) -> str:
    data = ["activity-v1", str(student_id), revision, encode_cursor(timestamp, item_id)]
    return base64.urlsafe_b64encode(json.dumps(data, separators=(",", ":")).encode()).decode().rstrip("=")


def decode_session_cursor(value: str | None, student_id: UUID) -> tuple[str, tuple[datetime, UUID]] | None:
    if value is None:
        return None
    try:
        if not 1 <= len(value) <= 512:
            raise ValueError
        data = json.loads(base64.b64decode(value + "=" * (-len(value) % 4), altchars=b"-_", validate=True))
        if not isinstance(data, list) or len(data) != 4:
            raise ValueError
        version, owner, revision, boundary = data
        if version != "activity-v1" or owner != str(student_id):
            raise ValueError
        if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{32}", revision):
            raise ValueError
        before = decode_cursor(boundary)
        if before is None:
            raise ValueError
        return revision, before
    except (ValueError, TypeError, AttributeError, binascii.Error, UnicodeError) as exc:
        raise APIError(422, "invalid_cursor", "Con trỏ phân trang không hợp lệ. Hãy tải lại danh sách.") from exc
