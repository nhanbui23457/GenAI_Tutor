from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg import Connection

from app.core.config import get_settings
from app.core.errors import APIError


@contextmanager
def get_connection() -> Iterator[Connection]:
    """Commit on success, rollback on failure, and always close the connection."""
    settings = get_settings()
    if not settings.database_configured:
        raise APIError(503, "database_unavailable", "Chưa cấu hình dịch vụ dữ liệu.")
    with psycopg.connect(settings.database_url, connect_timeout=5) as connection:
        yield connection


def check_database() -> bool:
    with get_connection() as connection, connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        row = cursor.fetchone()
    return bool(row and row[0] == 1)
