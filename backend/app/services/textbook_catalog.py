"""Lesson/page index from the five supplied SGKs; never serves VBT answer PDFs."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from app.core.config import get_settings
from app.core.errors import APIError

INDEX = Path(__file__).with_name('data') / 'textbook_catalog.json'
ROOT = Path(__file__).resolve().parents[3]
SERIES_NAMES = {'CD': 'Cánh Diều', 'CTST': 'Chân trời sáng tạo', 'KNTT': 'Kết nối tri thức'}


def textbook(grade: int, series: str) -> dict | None:
    data = json.loads(INDEX.read_text(encoding='utf-8'))
    return next((book for book in data['books']
                 if (book['grade_level'], book['series_code']) == (grade, series)), None)


def book_reference(grade: int, series: str, source: dict) -> tuple[str, int | None, int | None] | None:
    """Tên sách và số trang in trên sách của một đoạn kiến thức, để học sinh mở sách xem lại.

    Trang trong dữ liệu RAG đếm theo tệp PDF, lệch với số in. Chỉ quy đổi khi đúng tệp PDF
    đã đối chiếu mục lục; nguồn khác (Vở bài tập...) trả về None.
    """
    book = textbook(grade, series)
    if book is None or source.get('file_checksum') != book['sha256']:
        return None
    offset = 0 if source.get('page_numbering') == 'printed' else book['pdf_page_offset']

    def printed(name):
        value = source.get(name)
        return value - offset if type(value) is int and value > offset else None

    return f'SGK Tin học {grade} {SERIES_NAMES[series]}', printed('page_start'), printed('page_end')


def source_path(book: dict) -> Path:
    root = Path(get_settings().curriculum_source_dir or ROOT / 'tài liệu gốc sgk, vbt').resolve()
    matches = [p.resolve() for p in root.rglob(book['file_name'])
               if p.is_file() and p.resolve().is_relative_to(root)]
    if len(matches) != 1:
        raise APIError(503, 'textbook_source_unavailable', 'Chưa tìm thấy đúng tệp SGK của bài học.')
    return matches[0]


@lru_cache(maxsize=5)
def _verified_pdf(path: str, modified: int, size: int, expected: str) -> bytes:
    blob = Path(path).read_bytes()
    if len(blob) != size or sha256(blob).hexdigest() != expected:
        raise APIError(503, 'textbook_source_changed', 'Tệp SGK đã thay đổi, cần đối chiếu lại mục lục.')
    return blob


def source_bytes(book: dict) -> bytes:
    try:
        path = source_path(book)
        stat = path.stat()
        return _verified_pdf(str(path), stat.st_mtime_ns, stat.st_size, book['sha256'])
    except OSError as exc:
        raise APIError(503, 'textbook_source_unavailable', 'Chưa đọc được tệp SGK của bài học.') from exc


def book_page_indexes(book: dict) -> list[int]:
    """Zero-based PDF page indexes of every lesson page in the catalog."""
    return sorted({number + book['pdf_page_offset'] - 1 for lesson in book['lessons']
                   for number in range(lesson['page_start'], lesson['page_end'] + 1)})


def source_available(book: dict) -> bool:
    try:
        source_bytes(book)
        return True
    except APIError:
        pass
    # Without the PDF, pages pre-rendered into the database still serve every lesson.
    from app.services.source_images import page_key, stored_keys
    keys = [page_key(book['sha256'], index) for index in book_page_indexes(book)]
    return len(stored_keys(keys)) == len(keys)


def _stored_page(book: dict, index: int, error: APIError) -> bytes:
    """Pre-rendered page when only the PDF itself is missing; otherwise re-raise."""
    from app.services.source_images import MISSING_SOURCE, get, page_key
    stored = get(page_key(book['sha256'], index)) if error.code in MISSING_SOURCE else None
    if stored is None:
        raise error
    return stored


def _document_from_pages(title: str, pages: list[bytes]) -> bytes:
    from PIL import Image
    images = [Image.open(BytesIO(page)).convert('RGB') for page in pages]
    output = BytesIO()
    images[0].save(output, format='PDF', save_all=True, append_images=images[1:], title=title)
    return output.getvalue()


def lesson_document(grade: int, series: str, code: str) -> bytes:
    book = textbook(grade, series)
    lesson = next((item for item in book['lessons'] if item['lesson_code'] == code), None) if book else None
    if lesson is None:
        raise APIError(404, 'lesson_not_found', 'Không tìm thấy bài học.')
    from pypdf import PdfReader, PdfWriter
    first = lesson['page_start'] + book['pdf_page_offset'] - 1
    last = lesson['page_end'] + book['pdf_page_offset']
    try:
        blob = source_bytes(book)
    except APIError as error:
        return _document_from_pages(lesson['title'], [_stored_page(book, index, error)
                                                      for index in range(first, last)])
    reader = PdfReader(BytesIO(blob))
    if not 0 <= first < last <= len(reader.pages):
        raise APIError(503, 'textbook_pages_invalid', 'Trang SGK chưa khớp mục lục của bài học.')
    writer = PdfWriter()
    for index in range(first, last):
        page = writer.add_page(reader.pages[index])
        # Retain only the study page, without external links or PDF actions.
        for key in ('/Annots', '/AA'):
            page.pop(key, None)
    writer.add_metadata({'/Title': lesson['title']})
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


@lru_cache(maxsize=32)
def _page_image(blob: bytes, index: int) -> bytes:
    import pymupdf
    with pymupdf.open(stream=blob, filetype='pdf') as document:
        if not 0 <= index < len(document):
            raise APIError(503, 'textbook_pages_invalid', 'Trang SGK chưa khớp mục lục.')
        page = document[index]
        scale = 1400 / page.rect.width
        return page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False).tobytes('jpeg', jpg_quality=85)


def lesson_page(grade: int, series: str, code: str, number: int) -> bytes:
    book = textbook(grade, series)
    lesson = next((item for item in book['lessons'] if item['lesson_code'] == code), None) if book else None
    if lesson is None or not lesson['page_start'] <= number <= lesson['page_end']:
        raise APIError(404, 'lesson_page_not_found', 'Không tìm thấy trang trong bài học.')
    index = number + book['pdf_page_offset'] - 1
    try:
        blob = source_bytes(book)
    except APIError as error:
        return _stored_page(book, index, error)
    return _page_image(blob, index)
