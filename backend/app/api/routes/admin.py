"""Server-owned curriculum and account administration.

Every route rechecks the live admin role. Content deletion is soft so past
answers and lesson references remain intact.
"""
from typing import Any, Literal
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Query
from psycopg import sql
from psycopg.errors import ForeignKeyViolation, UniqueViolation
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, SecretStr, TypeAdapter, field_validator

from app.api.dependencies import CurrentAdmin
from app.core.errors import APIError
from app.core.security import hash_secret
from app.db.client import get_connection
from app.services.workbook_catalog import (workbook_catalog, workbook_catalog_with_manual,
    manual_workbook_rule, source_override_id)
from app.services.workbook_rules import valid_rule
from app.services.lesson_media import image_bytes, save_image
from app.services.workbook_ai import AiUnavailable, available as ai_available, draft_solution
from app.tutor_mock.domain import PrivateExercise, TutorError, validate_answer
from app.tutor_mock.schemas import Answer, PublicQuestion, SolutionDisplay

router = APIRouter(prefix='/api/v1/admin', tags=['admin'])
ANSWER = TypeAdapter(Answer)


class StrictBody(BaseModel):
    model_config = ConfigDict(extra='forbid')

    @field_validator('*', mode='before')
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class TopicCreate(StrictBody):
    textbook_edition_id: UUID
    parent_id: UUID | None = None
    code: str = Field(min_length=1, max_length=40, pattern=r'^[A-Za-z0-9-]+$')
    title: str = Field(min_length=1, max_length=200)
    # Vị trí 1, 2, 3… trong bộ sách; bỏ trống hoặc 0 = xếp cuối.
    sort_order: int | None = Field(default=None, ge=0)


class ConceptCreate(StrictBody):
    code: str = Field(min_length=1, max_length=80, pattern=r'^[A-Za-z0-9-]+$')
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)


class KnowledgeUnitCreate(StrictBody):
    code: str = Field(min_length=1, max_length=80, pattern=r'^[A-Za-z0-9-]+$')
    grade_level: int = Field(ge=3, le=5)
    domain_code: str = Field(min_length=1, max_length=40)
    concept_id: UUID
    title: str = Field(min_length=1, max_length=200)
    learning_objective: str = Field(min_length=1, max_length=2000)


class TopicPatch(StrictBody):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    sort_order: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class LessonCreate(StrictBody):
    curriculum_topic_id: UUID
    code: str = Field(min_length=1, max_length=40, pattern=r'^[A-Za-z0-9-]+$')
    title: str = Field(min_length=1, max_length=200)
    # Vị trí 1, 2, 3… trong chủ đề; bỏ trống hoặc 0 = xếp cuối.
    sort_order: int | None = Field(default=None, ge=0)
    content_md: str | None = Field(default=None, max_length=100000)
    cover_image_path: str | None = Field(default=None, pattern=r'^lesson-images/[0-9a-f-]{36}\.(png|jpg|webp)$')


class LessonPatch(StrictBody):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    sort_order: int | None = Field(default=None, ge=0)
    content_md: str | None = Field(default=None, max_length=100000)
    cover_image_path: str | None = Field(default=None, pattern=r'^lesson-images/[0-9a-f-]{36}\.(png|jpg|webp)$')
    is_active: bool | None = None


class OrderMove(StrictBody):
    direction: Literal['up', 'down']


class ImageUpload(StrictBody):
    data_base64: str = Field(min_length=1, max_length=3_000_000)


class ExerciseCreate(StrictBody):
    lesson_id: UUID
    question_type: Literal['multiple_choice','true_false','image','matching','drag_drop',
                           'fill_answer','ordering','scenario']
    response_mode: Literal['single_choice','boolean','matching','ordering','short_text']
    cognitive_level: Literal['recognition','understanding','application']
    prompt_text: str = Field(min_length=1, max_length=4000)
    question_payload: dict[str, Any] = Field(default_factory=dict)
    answer_key: dict[str, Any] = Field(default_factory=dict)
    explanation: str | None = Field(default=None, max_length=4000)
    primary_knowledge_unit_id: UUID | None = None


class ExercisePatch(StrictBody):
    prompt_text: str | None = Field(default=None, min_length=1, max_length=4000)
    question_payload: dict[str, Any] | None = None
    answer_key: dict[str, Any] | None = None
    explanation: str | None = Field(default=None, max_length=4000)
    cognitive_level: Literal['recognition','understanding','application'] | None = None
    primary_knowledge_unit_id: UUID | None = None
    review_status: Literal['draft','pending_review','approved','rejected'] | None = None
    is_active: bool | None = None


class HintsReplace(StrictBody):
    hints: list[str] = Field(min_length=3, max_length=3)


class StudentPatch(StrictBody):
    is_active: bool | None = None


class ResetPassword(StrictBody):
    new_password: SecretStr = Field(min_length=8, max_length=128)


class WorkbookKnowledgeApproval(StrictBody):
    knowledge_unit_id: UUID
    confirmed: Literal[True]


class SourceWorkbookQuestionPatch(StrictBody):
    prompt_text: str = Field(min_length=1, max_length=10000)
    rule: dict[str, Any] | None
    solution_text: str | None = Field(max_length=100000)


def _required(cur, query, params):
    cur.execute(query, params)
    row = cur.fetchone()
    if row is None:
        raise APIError(404, 'admin_record_not_found', 'Không tìm thấy dữ liệu cần sửa.')
    return row


def _update(cur, table: str, identifier: UUID, fields: dict, allowed: set[str]):
    if not fields or set(fields) - allowed or any(value is None and key not in {'content_md','cover_image_path','explanation'}
                                                for key, value in fields.items()):
        raise APIError(422, 'admin_update_invalid', 'Nội dung cập nhật không hợp lệ.')
    statement = sql.SQL('UPDATE public.{} SET {} WHERE id=%s RETURNING *').format(
        sql.Identifier(table), sql.SQL(', ').join(
            sql.SQL('{}=%s').format(sql.Identifier(key)) for key in fields))
    values = [Jsonb(value) if key in {'question_payload','answer_key'} else value
              for key, value in fields.items()]
    return _required(cur, statement, (*values, identifier))


# Thứ tự hiển thị: chủ đề xếp trong một bộ sách (lớp + bộ sách), bài học xếp trong một chủ đề.
# Mỗi lần admin lưu, cả nhóm được đánh số lại 1, 2, 3… nên không có hai mục cùng số.
# Nhập một số đã có thì mục đó chèn vào vị trí ấy, các mục từ vị trí đó lùi xuống một bậc.
ORDER_SCOPES = {'curriculum_topics': 'textbook_edition_id', 'lessons': 'curriculum_topic_id'}


def _ordered_ids(cur, table: str, scope_id) -> list[dict]:
    cur.execute(sql.SQL('SELECT id, is_active FROM public.{} WHERE {}=%s ORDER BY sort_order, code, id FOR UPDATE')
                .format(sql.Identifier(table), sql.Identifier(ORDER_SCOPES[table])), (scope_id,))
    return cur.fetchall()


def _write_order(cur, table: str, ids: list) -> None:
    cur.execute(sql.SQL('UPDATE public.{} AS t SET sort_order=o.n::int '
                        'FROM unnest(%s::uuid[]) WITH ORDINALITY AS o(id, n) '
                        'WHERE t.id=o.id AND t.sort_order IS DISTINCT FROM o.n::int')
                .format(sql.Identifier(table)), (ids,))


def _place(cur, table: str, scope_id, item_id, position: int | None) -> None:
    """Đặt một mục vào vị trí `position` (1 = đầu; None/0 = cuối) và đánh số lại cả nhóm."""
    ids = [row['id'] for row in _ordered_ids(cur, table, scope_id) if row['id'] != item_id]
    index = len(ids) if not position else min(position, len(ids) + 1) - 1
    ids.insert(index, item_id)
    _write_order(cur, table, ids)


def _move(cur, table: str, item_id: UUID, direction: str):
    item = _required(cur, sql.SQL('SELECT {} AS scope_id, is_active FROM public.{} WHERE id=%s').format(
        sql.Identifier(ORDER_SCOPES[table]), sql.Identifier(table)), (item_id,))
    rows = _ordered_ids(cur, table, item['scope_id'])
    ids = [row['id'] for row in rows]
    index = ids.index(item_id)
    steps = range(index - 1, -1, -1) if direction == 'up' else range(index + 1, len(ids))
    # Mục đang hiện thì đổi chỗ với mục đang hiện gần nhất, để bấm một lần là thấy thay đổi.
    target = next((step for step in steps if rows[step]['is_active'] or not item['is_active']), None)
    if target is not None:
        ids.insert(target, ids.pop(index))
    _write_order(cur, table, ids)
    return _required(cur, sql.SQL('SELECT * FROM public.{} WHERE id=%s').format(sql.Identifier(table)), (item_id,))


def _edition_lock(cur, edition_id) -> None:
    """Hai admin cùng tạo bài/chủ đề trong một bộ sách thì lần lượt, để kiểm tra trùng mã không bị lọt."""
    cur.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))', (f'admin-edition:{edition_id}',))


@router.get('/topics')
def topics(_admin: CurrentAdmin, edition_id: UUID | None = None):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute('SELECT t.*,e.grade_level,s.code AS series_code FROM public.curriculum_topics t '
                    'JOIN public.textbook_editions e ON e.id=t.textbook_edition_id '
                    'JOIN public.book_series s ON s.id=e.book_series_id '
                    'WHERE (%s::uuid IS NULL OR t.textbook_edition_id=%s) '
                    'ORDER BY e.grade_level,s.code,t.sort_order,t.code', (edition_id, edition_id))
        return cur.fetchall()


@router.get('/knowledge-units')
def knowledge_units(_admin: CurrentAdmin, grade_level: int | None = Query(default=None, ge=3, le=5)):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute('SELECT id,code,title,grade_level FROM public.knowledge_units '
                    'WHERE is_active AND (%s::smallint IS NULL OR grade_level=%s) ORDER BY grade_level,code',
                    (grade_level, grade_level))
        return cur.fetchall()


@router.get('/knowledge-concepts')
def knowledge_concepts(_admin: CurrentAdmin):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute('SELECT id,code,name FROM public.knowledge_concepts WHERE is_active ORDER BY code')
        return cur.fetchall()


@router.post('/knowledge-concepts', status_code=201)
def create_knowledge_concept(body: ConceptCreate, _admin: CurrentAdmin):
    try:
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute('INSERT INTO public.knowledge_concepts(code,name,description) '
                        'VALUES (%s,%s,%s) RETURNING id,code,name',
                        (body.code, body.name, body.description))
            return cur.fetchone()
    except UniqueViolation as exc:
        raise APIError(409, 'concept_exists', 'Mã khái niệm đã tồn tại.') from exc


@router.post('/knowledge-units', status_code=201)
def create_knowledge_unit(body: KnowledgeUnitCreate, _admin: CurrentAdmin):
    try:
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            _required(cur, 'SELECT id FROM public.knowledge_concepts WHERE id=%s AND is_active',
                      (body.concept_id,))
            cur.execute('INSERT INTO public.knowledge_units '
                        '(code,grade_level,domain_code,concept_id,title,learning_objective) '
                        'VALUES (%s,%s,%s,%s,%s,%s) RETURNING id,code,title,grade_level',
                        (body.code,body.grade_level,body.domain_code,body.concept_id,
                         body.title,body.learning_objective))
            return cur.fetchone()
    except UniqueViolation as exc:
        raise APIError(409, 'knowledge_unit_exists', 'Mã kiến thức đã tồn tại.') from exc


@router.post('/topics', status_code=201)
def create_topic(body: TopicCreate, _admin: CurrentAdmin):
    try:
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            _required(cur, 'SELECT id FROM public.textbook_editions WHERE id=%s', (body.textbook_edition_id,))
            if body.parent_id:
                parent = _required(cur, 'SELECT textbook_edition_id FROM public.curriculum_topics WHERE id=%s',
                                   (body.parent_id,))
                if parent['textbook_edition_id'] != body.textbook_edition_id:
                    raise APIError(422, 'topic_parent_mismatch', 'Chủ đề cha phải thuộc cùng bộ sách.')
            _edition_lock(cur, body.textbook_edition_id)
            cur.execute('SELECT code, title FROM public.curriculum_topics '
                        'WHERE textbook_edition_id=%s AND lower(code)=lower(%s)',
                        (body.textbook_edition_id, body.code))
            same = cur.fetchone()
            if same:
                raise APIError(409, 'topic_exists',
                               f'Mã chủ đề "{same["code"]}" đã dùng cho chủ đề "{same["title"]}". Hãy chọn mã khác.')
            cur.execute('INSERT INTO public.curriculum_topics '
                        '(textbook_edition_id,parent_id,code,title,sort_order) '
                        'VALUES (%s,%s,%s,%s,0) RETURNING id',
                        (body.textbook_edition_id, body.parent_id, body.code, body.title))
            topic_id = cur.fetchone()['id']
            _place(cur, 'curriculum_topics', body.textbook_edition_id, topic_id, body.sort_order)
            return _required(cur, 'SELECT * FROM public.curriculum_topics WHERE id=%s', (topic_id,))
    except UniqueViolation as exc:
        raise APIError(409, 'topic_exists', 'Mã chủ đề đã tồn tại.') from exc


@router.patch('/topics/{topic_id}')
def update_topic(topic_id: UUID, body: TopicPatch, _admin: CurrentAdmin):
    fields = body.model_dump(exclude_unset=True)
    position = fields.pop('sort_order', None)
    if 'sort_order' in body.model_fields_set and position is None:
        raise APIError(422, 'admin_update_invalid', 'Nội dung cập nhật không hợp lệ.')
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        if fields or position is None:
            row = _update(cur, 'curriculum_topics', topic_id, fields, {'title','is_active'})
        else:
            row = _required(cur, 'SELECT * FROM public.curriculum_topics WHERE id=%s', (topic_id,))
        if position is not None:
            _place(cur, 'curriculum_topics', row['textbook_edition_id'], topic_id, position)
            row = _required(cur, 'SELECT * FROM public.curriculum_topics WHERE id=%s', (topic_id,))
        return row


@router.post('/topics/{topic_id}/move')
def move_topic(topic_id: UUID, body: OrderMove, _admin: CurrentAdmin):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        return _move(cur, 'curriculum_topics', topic_id, body.direction)


@router.delete('/topics/{topic_id}', status_code=204)
def delete_topic(topic_id: UUID, _admin: CurrentAdmin):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        _required(cur, 'UPDATE public.curriculum_topics SET is_active=false WHERE id=%s RETURNING id', (topic_id,))


@router.get('/lessons')
def lessons(_admin: CurrentAdmin, grade_level: int | None = Query(default=None, ge=3, le=5),
            series_code: str | None = None):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("""SELECT l.*, t.code AS topic_code, e.grade_level, s.code AS series_code
            FROM public.lessons l JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id
            JOIN public.textbook_editions e ON e.id=t.textbook_edition_id
            JOIN public.book_series s ON s.id=e.book_series_id
            WHERE (%s::smallint IS NULL OR e.grade_level=%s)
              AND (%s::text IS NULL OR s.code=%s)
            ORDER BY e.grade_level,s.code,l.sort_order,l.code""",
            (grade_level,grade_level,series_code,series_code))
        return cur.fetchall()


@router.post('/uploads', status_code=201)
def upload_image(body: ImageUpload, _admin: CurrentAdmin):
    return save_image(body.data_base64)


@router.post('/lessons', status_code=201)
def create_lesson(body: LessonCreate, _admin: CurrentAdmin):
    if body.cover_image_path:
        image_bytes(body.cover_image_path.split('/')[-1])
    try:
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            topic = _required(cur, 'SELECT id, textbook_edition_id FROM public.curriculum_topics WHERE id=%s AND is_active',
                              (body.curriculum_topic_id,))
            # Trang học sinh, vở bài tập và tài liệu tìm bài theo lớp + bộ sách + mã bài,
            # nên mã bài không được trùng trong cả bộ sách (không chỉ trong một chủ đề).
            _edition_lock(cur, topic['textbook_edition_id'])
            cur.execute("""SELECT l.code, l.title, t.title AS topic_title FROM public.lessons l
                JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id
                WHERE t.textbook_edition_id=%s AND lower(l.code)=lower(%s) LIMIT 1""",
                (topic['textbook_edition_id'], body.code))
            same = cur.fetchone()
            if same:
                raise APIError(409, 'lesson_exists',
                               f'Mã bài "{same["code"]}" đã dùng cho bài "{same["title"]}" '
                               f'(chủ đề "{same["topic_title"]}"). Hãy chọn mã khác.')
            cur.execute('INSERT INTO public.lessons '
                        '(curriculum_topic_id,code,title,sort_order,content_md,cover_image_path) '
                        'VALUES (%s,%s,%s,0,%s,%s) RETURNING id',
                        (body.curriculum_topic_id,body.code,body.title,
                         body.content_md,body.cover_image_path))
            lesson_id = cur.fetchone()['id']
            _place(cur, 'lessons', body.curriculum_topic_id, lesson_id, body.sort_order)
            return _required(cur, 'SELECT * FROM public.lessons WHERE id=%s', (lesson_id,))
    except UniqueViolation as exc:
        raise APIError(409, 'lesson_exists', 'Mã bài học đã tồn tại trong chủ đề.') from exc


@router.patch('/lessons/{lesson_id}')
def update_lesson(lesson_id: UUID, body: LessonPatch, _admin: CurrentAdmin):
    if body.cover_image_path:
        image_bytes(body.cover_image_path.split('/')[-1])
    fields = body.model_dump(exclude_unset=True)
    position = fields.pop('sort_order', None)
    if 'sort_order' in body.model_fields_set and position is None:
        raise APIError(422, 'admin_update_invalid', 'Nội dung cập nhật không hợp lệ.')
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        if fields or position is None:
            row = _update(cur, 'lessons', lesson_id, fields,
                          {'title','content_md','cover_image_path','is_active'})
        else:
            row = _required(cur, 'SELECT * FROM public.lessons WHERE id=%s', (lesson_id,))
        if position is not None:
            _place(cur, 'lessons', row['curriculum_topic_id'], lesson_id, position)
            row = _required(cur, 'SELECT * FROM public.lessons WHERE id=%s', (lesson_id,))
        return row


@router.post('/lessons/{lesson_id}/move')
def move_lesson(lesson_id: UUID, body: OrderMove, _admin: CurrentAdmin):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        return _move(cur, 'lessons', lesson_id, body.direction)


@router.delete('/lessons/{lesson_id}', status_code=204)
def delete_lesson(lesson_id: UUID, _admin: CurrentAdmin):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        _required(cur, 'UPDATE public.lessons SET is_active=false WHERE id=%s RETURNING id', (lesson_id,))


@router.get('/lessons/{lesson_id}/exercises')
def exercises(lesson_id: UUID, _admin: CurrentAdmin):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        _required(cur, 'SELECT id FROM public.lessons WHERE id=%s', (lesson_id,))
        cur.execute("""SELECT e.*, m.knowledge_unit_id AS primary_knowledge_unit_id
            FROM public.exercises e LEFT JOIN public.exercise_knowledge_map m
              ON m.exercise_id=e.id AND m.role='primary'
            WHERE e.lesson_id=%s ORDER BY e.created_at,e.id""", (lesson_id,))
        return cur.fetchall()


@router.post('/exercises', status_code=201)
def create_exercise(body: ExerciseCreate, _admin: CurrentAdmin):
    try:
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            lesson = _required(cur, 'SELECT e.grade_level FROM public.lessons l '
                'JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id '
                'JOIN public.textbook_editions e ON e.id=t.textbook_edition_id '
                'WHERE l.id=%s AND l.is_active AND t.is_active', (body.lesson_id,))
            if body.primary_knowledge_unit_id:
                unit = _required(cur, 'SELECT grade_level FROM public.knowledge_units WHERE id=%s AND is_active',
                                 (body.primary_knowledge_unit_id,))
                if unit['grade_level'] != lesson['grade_level']:
                    raise APIError(422, 'knowledge_grade_mismatch', 'Kiến thức chính phải cùng lớp với bài học.')
            cur.execute("""INSERT INTO public.exercises
                (lesson_id,source_type,question_type,response_mode,cognitive_level,
                 prompt_text,question_payload,answer_key,explanation,review_status)
                VALUES (%s,'ai',%s,%s,%s,%s,%s,%s,%s,'draft') RETURNING *""",
                (body.lesson_id,body.question_type,body.response_mode,body.cognitive_level,
                 body.prompt_text,Jsonb(body.question_payload),Jsonb(body.answer_key),body.explanation))
            row = cur.fetchone()
            if body.primary_knowledge_unit_id:
                cur.execute("INSERT INTO public.exercise_knowledge_map VALUES (%s,%s,'primary')",
                            (row['id'], body.primary_knowledge_unit_id))
            return row
    except ForeignKeyViolation as exc:
        raise APIError(422, 'exercise_mapping_invalid', 'Liên kết kiến thức không hợp lệ.') from exc


def _validate_for_approval(cur, row):
    # Phần luyện tập bỏ qua câu không có giải thích (database_practice._validated_rows),
    # nên không cho duyệt câu thiếu giải thích kẻo admin tưởng câu đã dùng được.
    if not (row['explanation'] or '').strip():
        raise APIError(422, 'exercise_explanation_missing', 'Câu hỏi cần có giải thích trước khi duyệt.')
    try:
        public = PublicQuestion(session_exercise_id=UUID(int=0),
            question_type=row['question_type'], response_mode=row['response_mode'],
            prompt_text=row['prompt_text'], question_payload=row['question_payload'])
        answer = ANSWER.validate_python(row['answer_key'])
        solution = SolutionDisplay(answer_text='Đáp án đã duyệt', explanation=row['explanation'])
        validate_answer(PrivateExercise(public=public, answer_key=answer, solution=solution,
                        cognition=row['cognitive_level'], lesson_id=row['lesson_id']), answer)
    except (ValueError, TypeError, KeyError, TutorError) as exc:
        raise APIError(422, 'exercise_invalid', 'Câu hỏi hoặc đáp án chưa hợp lệ.') from exc
    cur.execute("SELECT count(*) AS n FROM public.exercise_knowledge_map WHERE exercise_id=%s AND role='primary'",
                (row['id'],))
    if cur.fetchone()['n'] != 1:
        raise APIError(422, 'exercise_knowledge_missing', 'Câu hỏi cần liên kết một kiến thức chính.')
    cur.execute('SELECT hint_level,hint_text FROM public.exercise_hints WHERE exercise_id=%s ORDER BY hint_level',
                (row['id'],))
    hints = cur.fetchall()
    if [h['hint_level'] for h in hints] != [1,2,3] or any(not h['hint_text'].strip() for h in hints):
        raise APIError(422, 'exercise_hints_missing', 'Câu hỏi cần đủ ba gợi ý.')


@router.patch('/exercises/{exercise_id}')
def update_exercise(exercise_id: UUID, body: ExercisePatch, _admin: CurrentAdmin):
    fields = body.model_dump(exclude_unset=True)
    if not fields:
        raise APIError(422, 'admin_update_invalid', 'Nội dung cập nhật không hợp lệ.')
    knowledge_supplied = 'primary_knowledge_unit_id' in fields
    knowledge_id = fields.pop('primary_knowledge_unit_id', None)
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        original = _required(cur, 'SELECT * FROM public.exercises WHERE id=%s FOR UPDATE', (exercise_id,))
        if knowledge_supplied:
            cur.execute("SELECT knowledge_unit_id FROM public.exercise_knowledge_map "
                        "WHERE exercise_id=%s AND role='primary'", (exercise_id,))
            mapped = cur.fetchone()
            previous_id = mapped['knowledge_unit_id'] if mapped else None
            if knowledge_id != previous_id:
                if knowledge_id is not None:
                    lesson = _required(cur, '''SELECT e.grade_level FROM public.lessons l
                        JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id
                        JOIN public.textbook_editions e ON e.id=t.textbook_edition_id
                        WHERE l.id=%s AND l.is_active AND t.is_active''', (original['lesson_id'],))
                    unit = _required(cur, 'SELECT grade_level FROM public.knowledge_units '
                        'WHERE id=%s AND is_active', (knowledge_id,))
                    if unit['grade_level'] != lesson['grade_level']:
                        raise APIError(422, 'knowledge_grade_mismatch', 'Kiến thức chính phải cùng lớp với bài học.')
                cur.execute("DELETE FROM public.exercise_knowledge_map "
                            "WHERE exercise_id=%s AND role='primary'", (exercise_id,))
                if knowledge_id is not None:
                    cur.execute("""INSERT INTO public.exercise_knowledge_map
                        (exercise_id,knowledge_unit_id,role) VALUES (%s,%s,'primary')
                        ON CONFLICT (exercise_id,knowledge_unit_id) DO UPDATE SET role='primary'""",
                        (exercise_id, knowledge_id))
                if original['review_status'] == 'approved' and fields.get('review_status') != 'approved':
                    fields['review_status'] = 'draft'
                    fields['is_reusable'] = False
        content_fields = {'prompt_text','question_payload','answer_key','explanation','cognitive_level'}
        if original['review_status'] == 'approved' and content_fields & fields.keys():
            fields['review_status'] = 'draft'
        approving = fields.get('review_status') == 'approved'
        if approving:
            fields.update(cognitive_level_source='human_reviewed', is_reusable=True)
        row = _update(cur, 'exercises', exercise_id, fields,
                       content_fields | {'review_status','is_active','cognitive_level_source','is_reusable'}) if fields else original
        if approving:
            _validate_for_approval(cur, row)
            cur.execute("UPDATE public.exercise_hints SET review_status='approved' WHERE exercise_id=%s",
                        (exercise_id,))
        if knowledge_supplied:
            row['primary_knowledge_unit_id'] = knowledge_id
        return row


@router.get('/exercises/{exercise_id}/hints')
def get_hints(exercise_id: UUID, _admin: CurrentAdmin):
    """Gợi ý đã lưu (cấp 1→3) để form Sửa câu hỏi điền sẵn."""
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        _required(cur, 'SELECT id FROM public.exercises WHERE id=%s', (exercise_id,))
        cur.execute('SELECT hint_text FROM public.exercise_hints WHERE exercise_id=%s ORDER BY hint_level',
                    (exercise_id,))
        return {'exercise_id': exercise_id, 'hints': [row['hint_text'] for row in cur.fetchall()]}


@router.put('/exercises/{exercise_id}/hints')
def replace_hints(exercise_id: UUID, body: HintsReplace, _admin: CurrentAdmin):
    if any(not text.strip() or len(text) > 4000 for text in body.hints):
        raise APIError(422, 'exercise_hints_invalid', 'Gợi ý không hợp lệ.')
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        _required(cur, 'SELECT id FROM public.exercises WHERE id=%s FOR UPDATE', (exercise_id,))
        cur.execute("UPDATE public.exercises SET review_status='draft' WHERE id=%s", (exercise_id,))
        for level, text in enumerate(body.hints, 1):
            cur.execute("""INSERT INTO public.exercise_hints
                (exercise_id,hint_level,hint_text,source,review_status)
                VALUES (%s,%s,%s,'manual','draft')
                ON CONFLICT (exercise_id,hint_level) DO UPDATE
                SET hint_text=EXCLUDED.hint_text,source='manual',review_status='draft'""",
                (exercise_id,level,text.strip()))
        return {'exercise_id': exercise_id, 'hints': body.hints}


@router.delete('/exercises/{exercise_id}', status_code=204)
def delete_exercise(exercise_id: UUID, _admin: CurrentAdmin):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        _required(cur, "UPDATE public.exercises SET is_active=false,review_status='rejected' "
                   'WHERE id=%s RETURNING id', (exercise_id,))


@router.get('/students')
def students(_admin: CurrentAdmin):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("""SELECT s.id,s.login_code AS email,s.nickname AS name,
            s.is_active,p.grade_level,p.school,
            count(lp.lesson_id)::int AS lessons_started,
            count(lp.lesson_id) FILTER (WHERE lp.status='completed')::int AS lessons_completed
            FROM public.students s LEFT JOIN public.student_profiles p ON p.student_id=s.id
            LEFT JOIN public.student_lesson_progress lp ON lp.student_id=s.id
            WHERE s.account_role='student'
            GROUP BY s.id,p.grade_level,p.school ORDER BY s.created_at DESC LIMIT 500""")
        return cur.fetchall()


@router.patch('/students/{student_id}')
def update_student(student_id: UUID, body: StudentPatch, _admin: CurrentAdmin):
    fields = body.model_dump(exclude_unset=True)
    if not fields:
        raise APIError(422, 'admin_update_invalid', 'Nội dung cập nhật không hợp lệ.')
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        student = _required(cur, 'SELECT account_role FROM public.students WHERE id=%s FOR UPDATE', (student_id,))
        if student['account_role'] != 'student':
            raise APIError(403, 'admin_account_protected', 'Không thể sửa tài khoản quản trị ở đây.')
        row = _update(cur, 'students', student_id, {**fields, 'updated_at': datetime.now(timezone.utc)},
                      {'is_active','updated_at'})
        return {'id': row['id'], 'is_active': row['is_active']}


@router.post('/students/{student_id}/reset-password', status_code=204)
def reset_student_password(student_id: UUID, body: ResetPassword, _admin: CurrentAdmin):
    digest = hash_secret(body.new_password.get_secret_value())
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        _required(cur, """UPDATE public.students SET pin_hash=%s,token_version=token_version+1,failed_login_count=0,
            locked_until=NULL,updated_at=clock_timestamp()
            WHERE id=%s AND account_role='student' RETURNING id""", (digest,student_id))


@router.get('/workbook/questions')
def workbook_questions(_admin: CurrentAdmin):
    catalog = workbook_catalog_with_manual()
    rows = list(catalog.questions.items())
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute('SELECT question_id,question_revision,knowledge_unit_id,review_status '
                    'FROM public.workbook_knowledge_map WHERE question_id=ANY(%s)',
                    ([UUID(qid) for qid, _ in rows],))
        mapped = {str(row['question_id']): row for row in cur.fetchall()}
    return [dict(id=qid, title=row['question']['title'], prompt=row['question']['content'],
                 images=catalog.public(qid)['images'],
                 source_title=row['question']['source']['title'],
                 grade_level=row['question']['metadata']['grade_level'],
                 series_code=row['question']['metadata']['series_code'],
                 lesson_code=row['question']['metadata']['lesson_code'],
                 revision=row['revision'],
                 manual=row['question']['metadata']['unit_key'].startswith('manual-'),
                 graded=row['rule'] is not None,
                 has_solution=row['solution'] is not None,
                 knowledge_unit_id=str(mapped[qid]['knowledge_unit_id'])
                    if qid in mapped and mapped[qid]['question_revision'] == row['revision']
                    and mapped[qid]['review_status'] == 'approved' else None)
            for qid, row in rows]


@router.post('/workbook/questions', status_code=201)
def create_workbook_question(body: ExerciseCreate, _admin: CurrentAdmin):
    payload = {**body.question_payload, 'catalog': 'workbook.v1'}
    candidate = dict(source_locator='admin_workbook', question_type=body.question_type,
        question_payload=payload, answer_key=body.answer_key, explanation=body.explanation or '')
    try:
        manual_workbook_rule(candidate)
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise APIError(422, 'workbook_question_invalid', 'Câu hỏi, đáp án hoặc giải thích chưa hợp lệ.') from exc
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        _required(cur, '''SELECT l.id FROM public.lessons l
            JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id
            WHERE l.id=%s AND l.is_active AND t.is_active''', (body.lesson_id,))
        cur.execute('''INSERT INTO public.exercises
            (lesson_id,source_type,source_locator,question_type,response_mode,cognitive_level,
             prompt_text,question_payload,answer_key,explanation,review_status,is_reusable)
            VALUES (%s,'vbt','admin_workbook',%s,%s,%s,%s,%s,%s,%s,'approved',false)
            RETURNING *''', (body.lesson_id,body.question_type,body.response_mode,
                body.cognitive_level,body.prompt_text,Jsonb(payload),Jsonb(body.answer_key),body.explanation))
        return cur.fetchone()


@router.patch('/workbook/questions/{question_id}')
def update_workbook_question(question_id: UUID, body: ExercisePatch, _admin: CurrentAdmin):
    fields = body.model_dump(exclude_unset=True)
    if not fields or set(fields) - {'prompt_text','question_payload','answer_key','explanation','cognitive_level'}:
        raise APIError(422, 'workbook_update_invalid', 'Nội dung cập nhật không hợp lệ.')
    if 'question_payload' in fields and fields['question_payload'] is None:
        raise APIError(422, 'workbook_update_invalid', 'Nội dung câu hỏi không hợp lệ.')
    if 'question_payload' in fields:
        fields['question_payload'] = {**fields['question_payload'], 'catalog': 'workbook.v1'}
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        _required(cur, "SELECT id FROM public.exercises WHERE id=%s AND source_type='vbt' "
            "AND source_locator='admin_workbook' AND is_active FOR UPDATE", (question_id,))
        row = _update(cur, 'exercises', question_id, fields,
            {'prompt_text','question_payload','answer_key','explanation','cognitive_level'})
        try:
            manual_workbook_rule(row)
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            raise APIError(422, 'workbook_question_invalid', 'Câu hỏi, đáp án hoặc giải thích chưa hợp lệ.') from exc
        return row


@router.delete('/workbook/questions/{question_id}', status_code=204)
def delete_workbook_question(question_id: UUID, _admin: CurrentAdmin):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        _required(cur, "UPDATE public.exercises SET is_active=false,review_status='rejected' "
            "WHERE id=%s AND source_type='vbt' AND source_locator='admin_workbook' RETURNING id",
            (question_id,))


def _save_source_workbook_override(question_id: UUID, prompt: str, hidden: bool,
                                   rule: dict | None, solution_text: str | None):
    source = workbook_catalog().get(str(question_id))
    meta = source['question']['metadata']
    payload = dict(catalog='workbook.source_override.v1', target_question_id=str(question_id),
                   hidden=hidden, rule=rule, solution_text=solution_text)
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        override_id = source_override_id(str(question_id))
        cur.execute('SELECT question_payload FROM public.exercises WHERE id=%s FOR UPDATE',
                    (override_id,))
        existing = cur.fetchone()
        same_question = not hidden and prompt == source['question']['content'] and rule == source['rule']
        if same_question and (existing is None or existing['question_payload'].get('preserve_source_revision') is True):
            payload['preserve_source_revision'] = True
        lesson = _required(cur, '''SELECT l.id FROM public.lessons l
            JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id
            JOIN public.textbook_editions e ON e.id=t.textbook_edition_id
            JOIN public.book_series s ON s.id=e.book_series_id
            WHERE e.grade_level=%s AND s.code=%s AND l.code=%s AND l.is_active AND t.is_active''',
            (meta['grade_level'], meta['series_code'], meta['lesson_code']))
        cur.execute('''INSERT INTO public.exercises
            (id,lesson_id,source_type,source_locator,question_type,response_mode,cognitive_level,
             prompt_text,question_payload,answer_key,review_status,is_reusable,is_active)
            VALUES (%s,%s,'vbt','admin_workbook_source_override','fill_answer','short_text',
                    'recognition',%s,%s,'{}'::jsonb,'draft',false,%s)
            ON CONFLICT (id) DO UPDATE SET prompt_text=EXCLUDED.prompt_text,
                question_payload=EXCLUDED.question_payload,is_active=EXCLUDED.is_active,
                updated_at=clock_timestamp()
            WHERE exercises.source_type='vbt'
              AND exercises.source_locator='admin_workbook_source_override'
              AND exercises.lesson_id=EXCLUDED.lesson_id
            RETURNING id''', (override_id, lesson['id'], prompt,
                Jsonb(payload), not hidden))
        result = cur.fetchone()
        if result is None:
            raise APIError(409, 'workbook_override_conflict', 'Không thể lưu thay đổi của câu hỏi nguồn.')
        return result


@router.get('/workbook/source-questions/{question_id}')
def source_workbook_question_for_edit(question_id: UUID, _admin: CurrentAdmin):
    if str(question_id) not in workbook_catalog().questions:
        raise APIError(404, 'workbook_question_not_found', 'Không tìm thấy câu hỏi nguồn.')
    catalog = workbook_catalog_with_manual()
    row = catalog.get(str(question_id))
    # Ảnh lời giải gốc để admin đối chiếu (trước đây admin chỉ thấy ô chữ trống).
    try:
        shown = catalog.answer_display(str(question_id))
    except APIError:
        shown = None
    return dict(id=question_id, prompt_text=row['question']['content'], rule=row['rule'],
                solution_text=row['solution']['content'] if row['solution'] else None,
                solution_images=shown['images'] if shown else [],
                revision=row['revision'], ai_available=ai_available())


@router.post('/workbook/source-questions/{question_id}/ai-solution')
def draft_source_workbook_solution(question_id: UUID, _admin: CurrentAdmin):
    """Tí Bot soạn nháp lời giải (chép từ ảnh lời giải gốc, hoặc tự giải). Chưa lưu: admin xem rồi bấm Lưu."""
    if str(question_id) not in workbook_catalog().questions:
        raise APIError(404, 'workbook_question_not_found', 'Không tìm thấy câu hỏi nguồn.')
    catalog = workbook_catalog_with_manual()
    try:
        text = draft_solution(catalog, catalog.get(str(question_id)))
    except AiUnavailable as exc:
        raise APIError(503, 'ai_solution_unavailable',
                       'Tí Bot chưa soạn được lời giải (AI chưa được cấu hình hoặc tạm hết lượt). Thử lại sau.') from exc
    return {'solution_text': text}


@router.patch('/workbook/source-questions/{question_id}')
def update_source_workbook_question(question_id: UUID, body: SourceWorkbookQuestionPatch, _admin: CurrentAdmin):
    if not body.prompt_text.strip():
        raise APIError(422, 'workbook_update_invalid', 'Nội dung câu hỏi không được để trống.')
    source = workbook_catalog().get(str(question_id))
    if source['rule'] is None and body.rule is not None:
        raise APIError(422, 'workbook_rule_invalid', 'Câu tự luận không có đáp án chấm tự động.')
    if source['rule'] is not None and (body.rule is None or body.rule.get('mode') != source['rule']['mode']):
        raise APIError(422, 'workbook_rule_invalid', 'Không thể đổi dạng chấm của câu nguồn.')
    if body.rule is not None and not valid_rule(body.rule):
        raise APIError(422, 'workbook_rule_invalid', 'Lựa chọn hoặc đáp án chưa hợp lệ.')
    if body.rule is None and source['rule'] is not None:
        raise APIError(422, 'workbook_rule_invalid', 'Câu nguồn cần giữ đáp án chấm tự động.')
    _save_source_workbook_override(question_id, body.prompt_text.strip(), False,
        body.rule, body.solution_text)
    return {'id': question_id, 'prompt': body.prompt_text.strip()}


@router.delete('/workbook/source-questions/{question_id}', status_code=204)
def delete_source_workbook_question(question_id: UUID, _admin: CurrentAdmin):
    source = workbook_catalog().get(str(question_id))
    _save_source_workbook_override(question_id, source['question']['content'], True,
        source['rule'], source['solution']['content'] if source['solution'] else None)


@router.put('/workbook/questions/{question_id}/knowledge')
def approve_workbook_knowledge(question_id: UUID, body: WorkbookKnowledgeApproval, _admin: CurrentAdmin):
    question = workbook_catalog_with_manual().get(str(question_id))
    if question['rule'] is None:
        raise APIError(422, 'workbook_not_graded', 'Chỉ gắn kiến thức với câu đã được chấm tự động.')
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        unit = _required(cur, 'SELECT grade_level FROM public.knowledge_units WHERE id=%s AND is_active',
                         (body.knowledge_unit_id,))
        if unit['grade_level'] != question['question']['metadata']['grade_level']:
            raise APIError(422, 'knowledge_grade_mismatch', 'Kiến thức phải cùng lớp với câu hỏi.')
        cur.execute("""INSERT INTO public.workbook_knowledge_map
            (question_id,question_revision,knowledge_unit_id,review_status)
            VALUES (%s,%s,%s,'approved') ON CONFLICT (question_id) DO UPDATE
            SET question_revision=EXCLUDED.question_revision,
                knowledge_unit_id=EXCLUDED.knowledge_unit_id,
                review_status='approved',reviewed_at=clock_timestamp()
            RETURNING question_id,question_revision,knowledge_unit_id,review_status""",
            (question_id,question['revision'],body.knowledge_unit_id))
        return cur.fetchone()


@router.delete('/workbook/questions/{question_id}/knowledge', status_code=204)
def reject_workbook_knowledge(question_id: UUID, _admin: CurrentAdmin):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        _required(cur, "UPDATE public.workbook_knowledge_map SET review_status='rejected',"
                   'reviewed_at=clock_timestamp() WHERE question_id=%s RETURNING question_id',
                   (question_id,))
