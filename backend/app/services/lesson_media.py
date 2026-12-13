"""Teacher-authored lesson images, stored in PostgreSQL so every backend serves the same files."""
from base64 import b64decode
from binascii import Error as Base64Error
from io import BytesIO
from pathlib import Path
from uuid import UUID, uuid4

from PIL import Image, UnidentifiedImageError
from psycopg.errors import UndefinedTable

from app.core.config import get_settings
from app.core.errors import APIError
from app.db.client import get_connection

MAX_BYTES = 2_000_000
FORMATS = {'PNG': 'png', 'JPEG': 'jpg', 'WEBP': 'webp'}
CONTENT_TYPES = {'png': 'image/png', 'jpg': 'image/jpeg', 'webp': 'image/webp'}


def legacy_root() -> Path | None:
    """Folder where older versions saved uploads on the uploader's own disk.

    Read only as a fallback for images not yet copied into the database
    (scripts/upload_lesson_images.py copies them).
    """
    settings = get_settings()
    if settings.curriculum_media_dir:
        return Path(settings.curriculum_media_dir).resolve() / 'lesson-images'
    if settings.app_env in {'development', 'test'}:
        return Path(__file__).resolve().parents[3] / 'tmp' / 'lesson-media' / 'lesson-images'
    return None


def check_image(blob: bytes) -> str:
    """Return the file extension of a valid PNG/JPEG/WebP image, or raise lesson_image_invalid."""
    try:
        if not blob or len(blob) > MAX_BYTES:
            raise ValueError
        with Image.open(BytesIO(blob)) as image:
            image_format = image.format
            width, height = image.size
            if image_format not in FORMATS or width < 1 or height < 1 or width > 4096 or height > 4096:
                raise ValueError
            image.verify()
    except (ValueError, UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise APIError(422, 'lesson_image_invalid', 'Ảnh phải là PNG, JPEG hoặc WebP hợp lệ, tối đa 2 MB và 4096 px mỗi chiều.') from exc
    return FORMATS[image_format]


def store_image(name: str, blob: bytes) -> bool:
    """Insert one image row; False if that name is already stored."""
    try:
        with get_connection() as conn:
            inserted = conn.execute(
                'INSERT INTO public.lesson_images(name, content_type, data) VALUES (%s, %s, %s) '
                'ON CONFLICT (name) DO NOTHING', (name, CONTENT_TYPES[name.rsplit('.', 1)[1]], blob))
            return inserted.rowcount == 1
    except UndefinedTable as exc:
        raise APIError(503, 'lesson_media_unconfigured',
                       'Database chưa có bảng lưu ảnh (cần chạy migration 015).') from exc


def save_image(encoded: str) -> dict[str, str]:
    try:
        blob = b64decode(encoded, validate=True)
    except (Base64Error, ValueError) as exc:
        raise APIError(422, 'lesson_image_invalid', 'Ảnh phải là PNG, JPEG hoặc WebP hợp lệ, tối đa 2 MB và 4096 px mỗi chiều.') from exc
    name = f'{uuid4()}.{check_image(blob)}'
    store_image(name, blob)
    return {'path': f'lesson-images/{name}', 'url': f'/api/v1/curriculum/images/{name}'}


def valid_name(name: str) -> bool:
    try:
        stem, extension = name.rsplit('.', 1)
        return extension in CONTENT_TYPES and str(UUID(stem)) == stem
    except (ValueError, TypeError):
        return False


def image_bytes(name: str) -> tuple[bytes, str]:
    if not valid_name(name):
        raise APIError(404, 'lesson_image_not_found', 'Không tìm thấy ảnh bài học.')
    try:
        with get_connection() as conn:
            row = conn.execute('SELECT data, content_type FROM public.lesson_images WHERE name=%s', (name,)).fetchone()
    except UndefinedTable:
        row = None  # Migration 015 not applied yet: serve from this computer's disk as before.
    if row:
        return bytes(row[0]), row[1]
    root = legacy_root()
    try:
        if root is None:
            raise OSError
        return (root / name).read_bytes(), CONTENT_TYPES[name.rsplit('.', 1)[1]]
    except OSError as exc:
        raise APIError(404, 'lesson_image_not_found', 'Không tìm thấy ảnh bài học.') from exc
