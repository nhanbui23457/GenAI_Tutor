"""Read the approved study texts without exposing questions or answer keys."""
from collections import defaultdict
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel

from app.core.config import get_settings
from app.services.retrieval_catalog import ApprovedCorpus, ContextUnavailable
from app.services.textbook_catalog import book_reference, textbook, source_available, lesson_document, lesson_page
from app.services.lesson_service import list_lessons
from app.services.lesson_media import image_bytes

router = APIRouter(prefix='/api/v1/curriculum', tags=['curriculum'])


class StudySection(BaseModel):
    id: str
    title: str
    content: str
    content_type: Literal['theory', 'summary']
    source_title: str
    # Số trang in trên sách (dữ liệu nguồn đếm theo trang của tệp PDF).
    page_start: int | None
    page_end: int | None


class StudyLesson(BaseModel):
    grade_level: int
    series_code: Literal['CD', 'CTST', 'KNTT']
    lesson_code: str
    topic_code: str
    title: str
    section_count: int
    practice_lesson_id: str | None = None
    workbook_question_count: int = 0
    workbook_auto_count: int = 0
    workbook_source_kind: Literal['VBT', 'SGK'] = 'VBT'
    page_start: int | None = None
    page_end: int | None = None
    document_url: str | None = None
    cover_image_url: str | None = None
    tutor_provider: Literal['fake', 'gemini', 'freellmapi', 'ollama'] = 'fake'


class StudyDetail(StudyLesson):
    sections: list[StudySection]
    content_md: str | None = None


def study_section(part: dict) -> StudySection:
    reference = book_reference(part['grade_level'], part['series_code'], part['source'])
    _, page_start, page_end = reference or (None, None, None)
    return StudySection(id=part['chunk_id'], title=part['title'], content=part['content'],
        content_type=part['content_type'], source_title=part['source']['title'],
        page_start=page_start, page_end=page_end)


def study_catalog(grade: int, series: str) -> list[StudyDetail]:
    if grade not in {3, 4, 5} or series not in ({'CD', 'CTST', 'KNTT'} if grade == 3 else {'CD'}):
        return []
    settings = get_settings()
    corpus = ApprovedCorpus()
    if getattr(settings, 'week6_api_enabled', False) and getattr(settings, 'app_env', '') == 'test':
        from app.services.study_corpus import LocalStudyCorpus
        corpus = LocalStudyCorpus()
    groups = defaultdict(list)
    for cid in corpus.allowed(grade, series):
        # Do not expand question/solution bundles, including their images.
        if corpus._chunks[cid]['content_type'] not in {'theory', 'summary'}:
            continue
        try:
            part = corpus.bundle(cid)
        except ContextUnavailable:
            continue
        if part['context'] or part['images'] or part['parent_question_id']:
            continue
        meta = part['metadata']
        groups[(meta['topic_code'], meta['lesson_code'])].append(part)

    practice_scope = None
    practice_scopes = {}
    if settings.week6_practice_approved_enabled:
        from app.tutor_mock.approved_practice import ApprovedPracticeCatalog
        practice_scope = ApprovedPracticeCatalog()._document()['scope']
    elif settings.week6_api_enabled:
        from app.tutor_mock.database_practice import DatabasePracticeCatalog
        practice_scopes = DatabasePracticeCatalog().available_scopes(grade, series)

    book = textbook(grade, series)
    if not book:
        return []
    has_source = source_available(book)
    source_entries = {item['lesson_code']: item for item in book['lessons']}
    from app.services.workbook_catalog import workbook_catalog_with_manual
    workbook = workbook_catalog_with_manual() if getattr(settings, 'week6_api_enabled', False) else None
    lessons = []
    for db_lesson in list_lessons(grade, series):
        code = db_lesson['code']
        entry = source_entries.get(code, {})
        parts = [part for (topic, key), rows in groups.items() if key == code for part in rows]
        parts.sort(key=lambda p: (p['source']['page_start'] or 0, p['content_type'] == 'summary', p['title']))
        sections = [study_section(part) for part in parts]
        practice_id = None
        if practice_scope and (grade, series, code) == (practice_scope['grade_level'], practice_scope['series_code'], practice_scope['lesson_code']):
            practice_id = practice_scope['lesson_id']
        elif (grade, series, code) in practice_scopes:
            practice_id = practice_scopes[(grade, series, code)]
        lessons.append(StudyDetail(grade_level=grade, series_code=series, lesson_code=code,
            topic_code=db_lesson['topic_code'], title=db_lesson['title'], section_count=len(sections),
            practice_lesson_id=practice_id, sections=sections,
            content_md=db_lesson['content_md'],
            workbook_question_count=len(workbook.lesson(grade, series, code)) if workbook else 0,
            workbook_auto_count=sum(workbook.get(qid)['rule'] is not None for qid in workbook.lesson(grade, series, code)) if workbook else 0,
            workbook_source_kind=('SGK' if workbook and workbook.lesson(grade, series, code)
                                  and all(workbook.get(qid)['question']['metadata'].get('source_kind') == 'SGK'
                                          for qid in workbook.lesson(grade, series, code)) else 'VBT'),
            tutor_provider=settings.tutor_provider,
            cover_image_url=(f"/api/v1/curriculum/images/{db_lesson['cover_image_path'].split('/')[-1]}"
                             if db_lesson['cover_image_path'] else None),
            page_start=entry.get('page_start'), page_end=entry.get('page_end'),
            document_url=f'/api/v1/curriculum/{grade}/{series}/{code}/document' if has_source and entry else None))
    return lessons


@router.get('/images/{filename}')
def lesson_image(filename: str):
    blob, content_type = image_bytes(filename)
    return Response(blob, media_type=content_type,
                    headers={'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'private, max-age=3600'})


@router.get('', response_model=list[StudyLesson])
def catalog(grade_level: int = Query(ge=3, le=5), series_code: Literal['CD', 'CTST', 'KNTT'] = 'CD'):
    return study_catalog(grade_level, series_code)


@router.get('/{grade}/{series}/{code}', response_model=StudyDetail)
def detail(grade: int, series: Literal['CD', 'CTST', 'KNTT'], code: str):
    if grade not in {3, 4, 5}:
        raise HTTPException(404, 'Không tìm thấy bài học.')
    for lesson in study_catalog(grade, series):
        if lesson.lesson_code == code:
            return lesson
    raise HTTPException(404, 'Bài này chưa có nội dung đã duyệt.')


@router.get('/{grade}/{series}/{code}/document')
def document(grade: int, series: Literal['CD', 'CTST', 'KNTT'], code: str):
    return Response(lesson_document(grade, series, code), media_type='application/pdf',
                    headers={'Content-Disposition': 'inline; filename="lesson.pdf"',
                             'X-Content-Type-Options': 'nosniff'})


@router.get('/{grade}/{series}/{code}/pages/{number}')
def page_image(grade: int, series: Literal['CD', 'CTST', 'KNTT'], code: str, number: int):
    return Response(lesson_page(grade, series, code, number), media_type='image/jpeg',
                    headers={'X-Content-Type-Options': 'nosniff'})
