from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Response

from app.api.dependencies import CurrentStudent
from app.core.errors import APIError
from app.services.lesson_service import list_lessons
from app.services.textbook_catalog import textbook
from app.services.workbook_catalog import workbook_catalog_with_manual
from app.services.workbook_service import (WorkbookEvent, WorkbookLessonSubmit, apply_ai_grade, apply_event,
                                           apply_lesson_submit, lesson_workbook, learning_progress)

router = APIRouter(prefix='/api/v1/workbook', tags=['workbook'])


def _require_lesson(grade: int, series: str, code: str) -> None:
    # Bài trong sách gốc hoặc bài admin tự thêm (đang hiện) đều mở được; bài chưa có câu thì trả danh sách rỗng.
    book = textbook(grade, series)
    if not book:  # lớp/bộ sách không hỗ trợ: không cần hỏi DB
        raise APIError(404, 'lesson_not_found', 'Không tìm thấy bài học.')
    if code in {item['lesson_code'] for item in book['lessons']}:
        return
    if any(row['code'] == code for row in list_lessons(grade, series)):
        return
    raise APIError(404, 'lesson_not_found', 'Không tìm thấy bài học.')


@router.get('/progress')
def progress(student: CurrentStudent):
    return learning_progress(student['id'])


@router.get('/lessons/{grade}/{series}/{code}')
def lesson(grade: int, series: Literal['CD', 'CTST', 'KNTT'], code: str, student: CurrentStudent):
    _require_lesson(grade, series, code)
    return lesson_workbook(student['id'], grade, series, code)


@router.post('/lessons/{grade}/{series}/{code}/submit')
def submit_lesson(grade: int, series: Literal['CD', 'CTST', 'KNTT'], code: str,
                  body: WorkbookLessonSubmit, student: CurrentStudent):
    _require_lesson(grade, series, code)
    return apply_lesson_submit(student['id'], grade, series, code, body)


@router.post('/questions/{qid}/events')
def event(qid: UUID, body: WorkbookEvent, student: CurrentStudent):
    return apply_event(student['id'], str(qid), body)


@router.post('/questions/{qid}/ai-grade')
def ai_grade(qid: UUID, student: CurrentStudent):
    # Tí Bot chấm câu tự luận sau khi em đã nộp cả bài; chấm rồi thì trả lại kết quả cũ.
    return apply_ai_grade(student['id'], str(qid))


@router.get('/questions/{qid}/images/{index}')
def image(qid: UUID, index: int):
    # Only public question images. Solution IDs and arbitrary paths cannot resolve.
    catalog = workbook_catalog_with_manual()
    images = catalog.get(str(qid))['question']['images']
    if index < 0 or index >= len(images):
        raise APIError(404, 'workbook_image_missing', 'Không tìm thấy hình của câu hỏi.')
    return Response(catalog.asset(images[index]), media_type='image/png',
                    headers={'X-Content-Type-Options': 'nosniff'})
