"""Local, mounted image storage for teacher-authored lesson covers."""
from base64 import b64decode
from binascii import Error as Base64Error
from io import BytesIO
from pathlib import Path
from uuid import UUID, uuid4

from PIL import Image, UnidentifiedImageError

from app.core.config import get_settings
from app.core.errors import APIError

MAX_BYTES = 2_000_000
FORMATS = {'PNG': 'png', 'JPEG': 'jpg', 'WEBP': 'webp'}


def media_root() -> Path:
    settings = get_settings()
    value = settings.curriculum_media_dir
    if not value and settings.app_env not in {'development', 'test'}:
        raise APIError(503, 'lesson_media_unconfigured', 'Chưa cấu hình thư mục lưu ảnh bài học.')
    root = Path(value) if value else Path(__file__).resolve().parents[3] / 'tmp' / 'lesson-media'
    return root.resolve() / 'lesson-images'


def save_image(encoded: str) -> dict[str, str]:
    try:
        blob = b64decode(encoded, validate=True)
        if not blob or len(blob) > MAX_BYTES:
            raise ValueError
        with Image.open(BytesIO(blob)) as image:
            image_format = image.format
            width, height = image.size
            if image_format not in FORMATS or width < 1 or height < 1 or width > 4096 or height > 4096:
                raise ValueError
            image.verify()
    except (Base64Error, ValueError, UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise APIError(422, 'lesson_image_invalid', 'Ảnh phải là PNG, JPEG hoặc WebP hợp lệ, tối đa 2 MB và 4096 px mỗi chiều.') from exc
    root = media_root()
    root.mkdir(parents=True, exist_ok=True)
    name = f'{uuid4()}.{FORMATS[image_format]}'
    target = root / name
    with target.open('xb') as output:
        output.write(blob)
    return {'path': f'lesson-images/{name}', 'url': f'/api/v1/curriculum/images/{name}'}


def image_bytes(name: str) -> tuple[bytes, str]:
    try:
        stem, extension = name.rsplit('.', 1)
        UUID(stem)
        if extension not in FORMATS.values() or str(UUID(stem)) != stem:
            raise ValueError
    except (ValueError, TypeError) as exc:
        raise APIError(404, 'lesson_image_not_found', 'Không tìm thấy ảnh bài học.') from exc
    path = media_root() / name
    try:
        return path.read_bytes(), {'png': 'image/png', 'jpg': 'image/jpeg', 'webp': 'image/webp'}[extension]
    except OSError as exc:
        raise APIError(404, 'lesson_image_not_found', 'Không tìm thấy ảnh bài học.') from exc
