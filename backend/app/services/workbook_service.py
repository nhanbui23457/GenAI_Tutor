"""Account-scoped, transactional practice; no provider calls or inferred scores."""
from copy import deepcopy
from hashlib import sha256
from uuid import UUID

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Literal

from app.core.errors import APIError
from app.db.client import get_connection
from app.services.workbook_catalog import workbook_catalog
from app.services.workbook_rules import grade_fill


class WorkbookEvent(BaseModel):
    model_config = ConfigDict(extra='forbid')
    event_id: UUID
    revision: str = Field(pattern=r'^[0-9a-f]{64}$')
    expected_version: int = Field(ge=0)
    action: Literal['submit', 'reveal']
    selected: list[str] = Field(default_factory=list, max_length=30)
    text: str = Field(default='', max_length=6000)

    @model_validator(mode='after')
    def check(self):
        if self.action == 'reveal' and (self.selected or self.text):
            raise ValueError('reveal has no answer')
        return self


def initial():
    return dict(version=0, attempts=0, status='not_started', last_answer=None,
                is_correct=None, revealed=False)


def revision_state(saved, revision):
    """Keep prior answers while requiring a fresh attempt after a source/key edit."""
    if not saved:
        return initial()
    if saved['revision'] == revision:
        return saved['state']
    old = saved['state']
    previous = {key: deepcopy(old.get(key, value)) for key, value in initial().items()}
    return dict(**initial(), previous_submissions=[
        *deepcopy(old.get('previous_submissions', [])),
        dict(revision=saved['revision'], **previous),
    ])


def eligible(row, state):
    return bool(row['solution'] and (state['is_correct'] is True or state['attempts'] >= 3
                                    or (row['rule'] is None and state['attempts'] > 0)))


def transition(row, state, event: WorkbookEvent):
    if row['revision'] != event.revision or state['version'] != event.expected_version:
        raise APIError(409, 'workbook_state_changed', 'Bài làm đã thay đổi. Em hãy tải lại bài.')
    result = deepcopy(state)
    if event.action == 'reveal':
        if not eligible(row, state):
            raise APIError(409, 'workbook_reveal_locked', 'Em cần làm bài trước khi xem lời giải.')
        result['revealed'] = True
    else:
        rule = row['rule']
        selected = event.selected
        correct = None
        if rule and rule['mode'] == 'fill':
            try:
                if event.text:
                    raise ValueError('Fill has no free text payload')
                correct = grade_fill(rule, selected)
            except ValueError:
                raise APIError(422, 'workbook_answer_invalid', 'Em hãy điền đủ các ô trả lời hợp lệ.') from None
        elif rule:
            ids = {o['id'] for o in rule['options']}
            groups = {o['group'] for o in rule['options'] if 'group' in o}
            complete_groups = all(sum(o['id'] in selected for o in rule['options']
                                      if o.get('group') == group) == 1 for group in groups)
            if (event.text or not selected or len(set(selected)) != len(selected) or not set(selected) <= ids
                    or (rule['mode'] == 'single_choice' and len(selected) != 1)
                    or (rule['mode'] == 'ordering' and set(selected) != ids) or not complete_groups):
                raise APIError(422, 'workbook_answer_invalid', 'Em hãy chọn câu trả lời hợp lệ.')
            correct = (selected in [rule['answer'], *rule.get('alternative_orders', [])]
                       if rule['mode'] == 'ordering' else set(selected) == set(rule['answer']))
        elif selected or not event.text.strip():
            raise APIError(422, 'workbook_answer_invalid', 'Em hãy viết câu trả lời hoặc mô tả cách đã thực hành.')
        result.update(attempts=state['attempts'] + 1, last_answer=dict(selected=selected, text=event.text.strip()),
                      is_correct=correct, status='needs_review' if correct is None else 'correct' if correct else 'incorrect')
    result['version'] += 1
    return result


def view(qid, state):
    catalog = workbook_catalog()
    return {**state, 'reveal_eligible': eligible(catalog.get(qid), state),
            'solution': catalog.answer_display(qid) if state['revealed'] else None}


def lesson_workbook(student_id: UUID, grade: int, series: str, code: str):
    catalog = workbook_catalog()
    ids = catalog.lesson(grade, series, code)
    states = {}
    if ids:
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute('SELECT question_id, revision, state FROM public.workbook_progress '
                        'WHERE student_id=%s AND question_id=ANY(%s)', (student_id, [UUID(q) for q in ids]))
            for row in cur.fetchall():
                qid = str(row['question_id'])
                states[qid] = revision_state(row, catalog.get(qid)['revision'])
    return [dict(**catalog.public(qid), progress=view(qid, states.get(qid, initial()))) for qid in ids]


def learning_progress(student_id: UUID):
    """Summarize current workbook revisions without exporting answers or solutions."""
    from app.services.textbook_catalog import INDEX
    import json

    catalog = workbook_catalog()
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute('SELECT question_id, revision, state, updated_at FROM public.workbook_progress '
                    'WHERE student_id=%s', (student_id,))
        saved = {str(row['question_id']): row for row in cur.fetchall()}
        cur.execute("SELECT s.id, s.title, s.current_lesson_id, s.status, s.updated_at, "
                    "t.learning_state->'questions' AS questions FROM public.learning_sessions s "
                    "JOIN public.session_tutor_state t ON t.session_id=s.id "
                    "WHERE s.student_id=%s AND s.mode='practice' "
                    "ORDER BY s.updated_at DESC, s.id DESC LIMIT 20", (student_id,))
        practice = []
        for row in cur.fetchall():
            phases = [q['phase'] for q in row['questions']]
            correct, revealed = phases.count('resolved_correct'), phases.count('resolved_revealed')
            practice.append(dict(session_id=row['id'], lesson_id=row['current_lesson_id'],
                title=row['title'], status=row['status'], updated_at=row['updated_at'],
                total=len(phases), completed=correct + revealed, correct=correct, revealed=revealed))
    lessons = []
    for book in json.loads(INDEX.read_text(encoding='utf-8'))['books']:
        for entry in book['lessons']:
            ids = catalog.lesson(book['grade_level'], book['series_code'], entry['lesson_code'])
            counts = dict(answered=0, correct=0, incorrect=0, needs_review=0, outdated=0)
            updated = None
            for qid in ids:
                row = saved.get(qid)
                if not row:
                    continue
                if row['revision'] != catalog.get(qid)['revision']:
                    counts['outdated'] += 1
                    continue
                state = row['state']
                if state.get('attempts', 0) < 1:
                    continue
                counts['answered'] += 1
                if state.get('status') in {'correct', 'incorrect', 'needs_review'}:
                    counts[state['status']] += 1
                updated = max(updated, row['updated_at']) if updated else row['updated_at']
            lessons.append(dict(grade_level=book['grade_level'], series_code=book['series_code'],
                lesson_code=entry['lesson_code'], title=entry['title'], total=len(ids),
                **counts, updated_at=updated))
    return dict(lessons=lessons, practice_sessions=practice, totals={key: sum(row[key] for row in lessons)
                for key in ('total', 'answered', 'correct', 'incorrect', 'needs_review', 'outdated')})


def apply_event(student_id: UUID, qid: str, event: WorkbookEvent):
    row = workbook_catalog().get(qid)
    body = event.model_dump(mode='json')
    lock = int.from_bytes(sha256(f'workbook:{student_id}'.encode()).digest()[:8], 'big', signed=True)
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SET LOCAL lock_timeout = '5s'")
        cur.execute('SELECT pg_advisory_xact_lock(%s)', (lock,))
        cur.execute('SELECT question_id, request, result FROM public.workbook_events WHERE student_id=%s AND event_id=%s',
                    (student_id, event.event_id))
        existing = cur.fetchone()
        if existing:
            if str(existing['question_id']) != qid or existing['request'] != body or row['revision'] != event.revision:
                raise APIError(409, 'workbook_event_conflict', 'Yêu cầu này đã được dùng cho một bài làm khác.')
            return dict(progress=view(qid, existing['result']), replayed=True)
        cur.execute('SELECT revision, state FROM public.workbook_progress WHERE student_id=%s AND question_id=%s FOR UPDATE',
                    (student_id, UUID(qid)))
        existing = cur.fetchone()
        state = transition(row, revision_state(existing, row['revision']), event)
        cur.execute('INSERT INTO public.workbook_progress(student_id, question_id, revision, version, state) '
                    'VALUES (%s,%s,%s,%s,%s) ON CONFLICT(student_id, question_id) DO UPDATE '
                    'SET revision=EXCLUDED.revision, state=EXCLUDED.state, version=EXCLUDED.version, updated_at=clock_timestamp()',
                    (student_id, UUID(qid), row['revision'], state['version'], Jsonb(state)))
        cur.execute('INSERT INTO public.workbook_events(student_id, event_id, question_id, request, result) VALUES (%s,%s,%s,%s,%s)',
                    (student_id, event.event_id, UUID(qid), Jsonb(body), Jsonb(state)))
        return dict(progress=view(qid, state), replayed=False)
