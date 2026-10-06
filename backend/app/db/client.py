from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg import Connection

from app.core.config import get_settings


@contextmanager
def get_connection() -> Iterator[Connection]:
    """Open a short-lived PostgreSQL connection using DATABASE_URL."""
    settings = get_settings()
    if not settings.database_configured:
        raise RuntimeError("DATABASE_URL is not configured")

    connection = psycopg.connect(settings.database_url, connect_timeout=5)
    try:
        yield connection
    finally:
        connection.close()


def check_database() -> bool:
    """Return True when PostgreSQL is reachable and can execute a query."""
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            row = cursor.fetchone()
    return bool(row and row[0] == 1)
