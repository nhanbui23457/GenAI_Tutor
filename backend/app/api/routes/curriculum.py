"""Read the approved study texts without exposing questions or answer keys."""
from collections import defaultdict
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel

from app.core.config import get_settings
from app.services.retrieval_catalog import ApprovedCorpus, ContextUnavailable
from app.services.textbook_catalog import textbook, source_available, lesson_document, lesson_page

router = APIRouter(prefix='/api/v1/curriculum', tags=['curriculum'])


class StudySection(BaseModel):
    id: str
    title: str
    content: str
    content_type: Literal['theory', 'summary']
    source_title: str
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
    tutor_provider: Literal['fake', 'gemini', 'freellmapi'] = 'fake'


class StudyDetail(StudyLesson):
    sections: list[StudySection]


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
    if settings.week6_practice_approved_enabled:
        from app.tutor_mock.approved_practice import ApprovedPracticeCatalog
        practice_scope = ApprovedPracticeCatalog()._document()['scope']

    book = textbook(grade, series)
    if not book:
        return []
    has_source = source_available(book)
    from app.services.workbook_catalog import workbook_catalog
    workbook = workbook_catalog() if getattr(settings, 'week6_api_enabled', False) else None
    lessons = []
    for entry in book['lessons']:
        code = entry['lesson_code']
        parts = [part for (topic, key), rows in groups.items() if key == code for part in rows]
        parts.sort(key=lambda p: (p['source']['page_start'] or 0, p['content_type'] == 'summary', p['title']))
        sections = [StudySection(id=p['chunk_id'], title=p['title'], content=p['content'],
            content_type=p['content_type'], source_title=p['source']['title'],
            page_start=p['source']['page_start'], page_end=p['source']['page_end']) for p in parts]
        practice_id = None
        if practice_scope and (grade, series, code) == (practice_scope['grade_level'], practice_scope['series_code'], practice_scope['lesson_code']):
            practice_id = practice_scope['lesson_id']
        lessons.append(StudyDetail(grade_level=grade, series_code=series, lesson_code=code,
            topic_code=entry['topic_code'], title=entry['title'], section_count=len(sections),
            practice_lesson_id=practice_id, sections=sections,
            workbook_question_count=len(workbook.lesson(grade, series, code)) if workbook else 0,
            workbook_auto_count=sum(workbook.get(qid)['rule'] is not None for qid in workbook.lesson(grade, series, code)) if workbook else 0,
            workbook_source_kind=('SGK' if workbook and workbook.lesson(grade, series, code)
                                  and all(workbook.get(qid)['question']['metadata'].get('source_kind') == 'SGK'
                                          for qid in workbook.lesson(grade, series, code)) else 'VBT'),
            tutor_provider=settings.tutor_provider,
            page_start=entry['page_start'], page_end=entry['page_end'],
            document_url=f'/api/v1/curriculum/{grade}/{series}/{code}/document' if has_source else None))
    return lessons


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
