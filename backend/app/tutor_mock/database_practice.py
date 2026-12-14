"""Reviewed database exercises for the persistent practice API.

The question bank is empty until an editor explicitly approves complete rows.
Draft exercises, missing answer keys, and unapproved hints never enter a plan.
"""
from __future__ import annotations

from collections import Counter
from contextvars import ContextVar
from uuid import NAMESPACE_URL, UUID, uuid5

from psycopg.rows import dict_row
from pydantic import TypeAdapter, ValidationError

from app.db.client import get_connection

from .domain import FixturePolicy, LearningState, PrivateExercise, TutorError, validate_answer, validate_plan
from .schemas import Answer, PublicQuestion, Scope, SolutionDisplay

POLICY_VERSION = 'db_approved_D01_D02_v1'
REVISION = 'db_approved_v1'
ANSWER = TypeAdapter(Answer)
REQUIRED = {'recognition': 3, 'understanding': 3, 'application': 2}


def _unavailable():
    return TutorError('practice_content_not_approved', 503)


def _rows(cursor, *, lesson_id=None, session_id=None):
    if (lesson_id is None) == (session_id is None):
        raise ValueError('Exactly one practice scope is required')
    if lesson_id is not None:
        cursor.execute("""SELECT e.* FROM public.exercises e
            WHERE e.lesson_id=%s AND e.review_status='approved' AND e.is_active
              AND e.is_reusable AND e.auto_gradable
              AND e.cognitive_level_source='human_reviewed'
            ORDER BY e.cognitive_level, e.id""", (lesson_id,))
        exercises = cursor.fetchall()
    else:
        cursor.execute("""SELECT e.* FROM public.session_exercises se
            JOIN public.exercises e ON e.id=se.exercise_id
            WHERE se.session_id=%s ORDER BY se.sequence_no""", (session_id,))
        exercises = cursor.fetchall()
    # Phiên đã tạo giữ nguyên bộ câu lúc bắt đầu: admin gỡ duyệt câu sau đó không làm hỏng phiên
    # (trang kết quả vẫn mở được). Phiên còn đang làm thì PostgresStore báo practice_outdated.
    return _validated_rows(cursor, exercises, require_approved=lesson_id is not None)


def _validated_rows(cursor, exercises, *, require_approved=True):
    if not exercises:
        return []
    cursor.execute("""SELECT exercise_id,hint_level,hint_text,review_status
        FROM public.exercise_hints WHERE exercise_id=ANY(%s) ORDER BY exercise_id,hint_level""",
        ([row['id'] for row in exercises],))
    by_id = {}
    for hint in cursor.fetchall():
        by_id.setdefault(hint['exercise_id'], []).append(hint)
    result = []
    for row in exercises:
        hints = by_id.get(row['id'], [])
        approved = (row['review_status'] == 'approved' and row['is_active'] and row['is_reusable']
                    and all(h['review_status'] == 'approved' for h in hints))
        if ((require_approved and not approved)
                or not row['auto_gradable'] or row['cognitive_level_source'] != 'human_reviewed'
                or [h['hint_level'] for h in hints] != [1, 2, 3]
                or any(not h['hint_text'].strip() for h in hints)
                or not row['explanation']):
            continue
        try:
            answer = ANSWER.validate_python(row['answer_key'])
            public = PublicQuestion(session_exercise_id=UUID(int=0),
                question_type=row['question_type'], response_mode=row['response_mode'],
                prompt_text=row['prompt_text'], question_payload=row['question_payload'])
            # A complete, visible solution is required before a row is eligible.
            solution = _solution(public, answer, row['explanation'])
            validate_answer(PrivateExercise(public=public, answer_key=answer,
                solution=solution, cognition=row['cognitive_level'], lesson_id=row['lesson_id']), answer)
        except (ValidationError, ValueError, TypeError, KeyError, StopIteration, TutorError):
            continue
        result.append((row, hints, answer, public, solution))
    return result


def _solution(public, answer, explanation):
    if answer.kind == 'single_choice':
        choices = (public.question_payload.image_options if public.question_type == 'image'
                   else public.question_payload.options)
        selected = next(item for item in choices if item.id == answer.option_id)
        answer_text = getattr(selected, 'text', None) or selected.label
    elif answer.kind == 'boolean':
        answer_text = 'Đúng' if answer.value else 'Sai'
    elif answer.kind == 'short_text':
        answer_text = answer.text
    elif answer.kind == 'matching':
        answer_text = ', '.join(f'{pair.left_id} → {pair.right_id}' for pair in answer.pairs)
    else:
        answer_text = ' → '.join(answer.item_ids)
    return SolutionDisplay(answer_text=answer_text, explanation=explanation,
        answer_view=answer if answer.kind in {'matching', 'ordering'} else None)


class DatabasePracticeCatalog:
    def __init__(self):
        # initialize() and PostgresStore.initialize() share a transaction. A
        # second connection cannot see its assignments until commit.
        self._pending = ContextVar('practice_pending_plan', default=None)

    @staticmethod
    def outdated(cursor, session_id) -> bool:
        """Có câu trong phiên đã bị admin gỡ duyệt / sửa / ẩn kể từ lúc tạo phiên."""
        cursor.execute("""SELECT count(*) AS n FROM public.session_exercises se
            JOIN public.exercises e ON e.id=se.exercise_id
            WHERE se.session_id=%s AND (e.review_status<>'approved' OR NOT e.is_active)""", (session_id,))
        return cursor.fetchone()['n'] > 0

    @staticmethod
    def revision_fields():
        return {'catalog_kind': REVISION, 'policy_version': POLICY_VERSION}

    @staticmethod
    def _plan(session_id, rows):
        plan = []
        for row, hints, answer, public, solution in rows:
            assignment = uuid5(NAMESPACE_URL, f'genai:practice:{REVISION}:{session_id}:{row["id"]}')
            plan.append(PrivateExercise(public=public.model_copy(update={'session_exercise_id': assignment}),
                answer_key=answer, solution=solution, cognition=row['cognitive_level'],
                lesson_id=row['lesson_id'], hints=tuple(h['hint_text'] for h in hints),
                grading_rubric='', provenance=REVISION, revision=REVISION))
        return tuple(plan)

    def initialize(self, cursor, session_id, scope: Scope):
        if scope.lesson_id is None:
            raise _unavailable()
        candidates = _rows(cursor, lesson_id=scope.lesson_id)
        chosen = []
        for cognition in REQUIRED:
            matching = [item for item in candidates if item[0]['cognitive_level'] == cognition]
            if len(matching) < REQUIRED[cognition]:
                raise _unavailable()
            chosen.extend(matching[:REQUIRED[cognition]])
        plan = self._plan(session_id, chosen)
        self._pending.set((session_id, plan))
        policy = FixturePolicy(version=POLICY_VERSION)
        validate_plan(LearningState(session_id=session_id, owner_id=UUID(int=0),
            mode='practice', context=scope, plan=plan))
        for sequence, (item, exercise) in enumerate(zip(chosen, plan), 1):
            cursor.execute("""INSERT INTO public.session_exercises
                (id, session_id, exercise_id, sequence_no, status)
                VALUES (%s,%s,%s,%s,'assigned')""",
                (exercise.public.session_exercise_id, session_id, item[0]['id'], sequence))
        return plan, policy

    def load(self, session_id, revisions):
        if any(revisions.get(key) != value for key, value in self.revision_fields().items()):
            raise TutorError('data_revision_conflict')
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            rows = _rows(cur, session_id=session_id)
        if not rows:
            pending = self._pending.get()
            if pending is not None and pending[0] == session_id:
                return pending[1]
        if len(rows) != 8:
            raise TutorError('data_revision_conflict')
        return self._plan(session_id, rows)

    def available_scopes(self, grade: int, series: str):
        """Expose a practice link only for lessons with a complete approved plan."""
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute("""SELECT x.*,l.code AS lesson_code FROM public.exercises x
                JOIN public.lessons l ON l.id=x.lesson_id
                JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id
                JOIN public.textbook_editions e ON e.id=t.textbook_edition_id
                JOIN public.book_series s ON s.id=e.book_series_id
                WHERE e.subject_code='TIN_HOC' AND e.grade_level=%s AND s.code=%s
                  AND t.is_active AND l.is_active AND x.review_status='approved'
                  AND x.is_active AND x.is_reusable AND x.auto_gradable
                  AND x.cognitive_level_source='human_reviewed'
                ORDER BY x.lesson_id,x.cognitive_level,x.id""",
                (grade, series))
            rows = _validated_rows(cur, cur.fetchall())
            counts_by_lesson = {}
            codes = {}
            for row, *_ in rows:
                counts_by_lesson.setdefault(row['lesson_id'], Counter())[row['cognitive_level']] += 1
                codes[row['lesson_id']] = row['lesson_code']
            available = {(grade, series, codes[lesson_id]): str(lesson_id)
                for lesson_id, counts in counts_by_lesson.items()
                if all(counts[level] >= count for level, count in REQUIRED.items())}
        return available
