"""Student-owned knowledge areas needing review."""
from uuid import UUID

from fastapi import APIRouter
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

from app.api.dependencies import CurrentStudent
from app.core.errors import APIError
from app.db.client import get_connection

router = APIRouter(prefix='/api/v1/me', tags=['progress'])


class ReviewQuestion(BaseModel):
    question_id: UUID
    grade_level: int
    series_code: str
    lesson_code: str


class WeakPoint(BaseModel):
    knowledge_unit_id: UUID
    code: str
    title: str
    grade_level: int
    status: str
    mastery_score: float = Field(ge=0, le=1)
    attempts_count: int
    correct_count: int
    review_question: ReviewQuestion | None = None


@router.get('/weak-points', response_model=list[WeakPoint])
def weak_points(student: CurrentStudent):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("""SELECT p.knowledge_unit_id, k.code, k.title, k.grade_level,
            p.status, p.mastery_score, p.attempts_count, p.correct_count
            FROM public.student_knowledge_progress p
            JOIN public.knowledge_units k ON k.id=p.knowledge_unit_id
            WHERE p.student_id=%s AND k.is_active AND p.attempts_count>=2
              AND p.mastery_score<0.8
            ORDER BY p.mastery_score, p.last_practiced_at DESC, k.code
            LIMIT 50""", (student['id'],))
        points = cur.fetchall()
        if not points:
            return points
        cur.execute("""SELECT question_id,question_revision,knowledge_unit_id
            FROM public.workbook_knowledge_map
            WHERE review_status='approved' AND knowledge_unit_id=ANY(%s)
            ORDER BY question_id""", ([point['knowledge_unit_id'] for point in points],))
        mappings = cur.fetchall()
    if mappings:
        from app.services.workbook_catalog import workbook_catalog_with_manual
        try:
            catalog = workbook_catalog_with_manual()
        except (APIError, OSError):
            # Keep the measured weak points visible when source files cannot
            # safely provide a current question to revisit.
            return points
        by_unit = {}
        for mapping in mappings:
            question = catalog.questions.get(str(mapping['question_id']))
            if not question or not question['rule'] or question['revision'] != mapping['question_revision']:
                continue
            meta = question['question']['metadata']
            by_unit.setdefault(mapping['knowledge_unit_id'], dict(
                question_id=mapping['question_id'], grade_level=meta['grade_level'],
                series_code=meta['series_code'], lesson_code=meta['lesson_code']))
        for point in points:
            point['review_question'] = by_unit.get(point['knowledge_unit_id'])
    return points
