import base64
import binascii
import json
from datetime import datetime
from uuid import UUID

from app.core.errors import APIError


def encode_cursor(timestamp: datetime, item_id: UUID) -> str:
    payload = json.dumps([timestamp.isoformat(), str(item_id)]).encode()
    return base64.urlsafe_b64encode(payload).decode().rstrip("=")


def decode_cursor(value: str | None) -> tuple[datetime, UUID] | None:
    if value is None:
        return None
    try:
        if not 1 <= len(value) <= 512:
            raise ValueError
        raw = base64.b64decode(value + "=" * (-len(value) % 4), altchars=b"-_", validate=True)
        parts = json.loads(raw)
        if not isinstance(parts, list) or len(parts) != 2:
            raise ValueError
        timestamp, item_id = datetime.fromisoformat(parts[0]), UUID(parts[1])
        if timestamp.tzinfo is None:
            raise ValueError
        return timestamp, item_id
    except (ValueError, TypeError, AttributeError, binascii.Error, UnicodeError) as exc:
        raise APIError(422, "invalid_cursor", "Con trỏ phân trang không hợp lệ.") from exc
