"""Pre-rendered images of the private SGK/VBT PDFs, for backends without those PDFs.

scripts/upload_source_images.py renders them with the same functions the backend
uses, on a computer that has the PDFs. Every key carries the PDF's sha256, so a
stored image is used only for the exact PDF the catalog pins.
"""
from __future__ import annotations

from psycopg import Error as PsycopgError

from app.core.errors import APIError
from app.db.client import get_connection

# Errors meaning "the PDF is not on this computer"; anything else (changed PDF,
# wrong page) must still surface instead of being hidden by a stored copy.
MISSING_SOURCE = {'textbook_source_unavailable', 'workbook_source_unavailable'}


def page_key(pdf_sha256: str, index: int) -> str:
    """Zero-based page index inside the SGK PDF."""
    return f'sgk:{pdf_sha256}:{index}'


def region_key(pdf_sha256: str, region) -> str:
    """[page, x0, y0, x1, y1] crop of a VBT PDF."""
    return f'vbt:{pdf_sha256}:' + ':'.join(format(float(v), 'g') for v in region)


def get_many(keys: list[str]) -> dict[str, bytes]:
    """Stored images by key; empty when the database or table is unavailable."""
    if not keys:
        return {}
    try:
        with get_connection() as conn:
            rows = conn.execute('SELECT key, data FROM public.source_images WHERE key = ANY(%s)',
                                (list(keys),)).fetchall()
    except (APIError, PsycopgError):
        return {}
    return {key: bytes(data) for key, data in rows}


def get(key: str) -> bytes | None:
    return get_many([key]).get(key)


def stored_keys(keys: list[str]) -> set[str]:
    if not keys:
        return set()
    try:
        with get_connection() as conn:
            rows = conn.execute('SELECT key FROM public.source_images WHERE key = ANY(%s)',
                                (list(keys),)).fetchall()
    except (APIError, PsycopgError):
        return set()
    return {row[0] for row in rows}


def put(key: str, media_type: str, data: bytes) -> bool:
    """Insert one image; False if the key is already stored (never overwritten)."""
    with get_connection() as conn:
        inserted = conn.execute(
            'INSERT INTO public.source_images(key, media_type, data) VALUES (%s, %s, %s) '
            'ON CONFLICT (key) DO NOTHING', (key, media_type, data))
        return inserted.rowcount == 1
