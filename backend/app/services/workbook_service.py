"""Account-scoped, transactional practice.

Câu có đáp án cố định chấm theo luật. Câu tự luận được Tí Bot (AI) chấm sau khi em nộp cả bài
(apply_ai_grade): gọi AI ngoài giao dịch, rồi ghi kết quả trong một giao dịch ngắn.
"""
from copy import deepcopy
from hashlib import sha256
from uuid import UUID

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Literal

from app.core.errors import APIError
from app.db.client import get_connection
from app.services.workbook_catalog import workbook_catalog, workbook_catalog_with_manual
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


class WorkbookLessonAnswer(BaseModel):
    model_config = ConfigDict(extra='forbid')
    question_id: UUID
    revision: str = Field(pattern=r'^[0-9a-f]{64}$')
    selected: list[str] = Field(default_factory=list, max_length=30)
    text: str = Field(default='', max_length=6000)


class WorkbookLessonSubmit(BaseModel):
    model_config = ConfigDict(extra='forbid')
    event_id: UUID
    answers: list[WorkbookLessonAnswer] = Field(min_length=1, max_length=100)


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


def eligible(row, state, lesson_submitted: bool = False):
    return bool(row['solution'] and lesson_submitted and state['attempts'] > 0)


def transition(row, state, event: WorkbookEvent, lesson_submitted: bool = False):
    if row['revision'] != event.revision or state['version'] != event.expected_version:
        raise APIError(409, 'workbook_state_changed', 'Bài làm đã thay đổi. Em hãy tải lại bài.')
    result = deepcopy(state)
    if event.action == 'reveal':
        if not eligible(row, state, lesson_submitted):
            raise APIError(409, 'workbook_reveal_locked', 'Em cần nộp toàn bộ bài trước khi xem lời giải.')
        result['revealed'] = True
    else:
        if state['attempts'] > 0:
            raise APIError(409, 'workbook_already_answered', 'Câu này đã được nộp và không thể làm lại.')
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


def view(qid, state, catalog=None, lesson_submitted: bool = False):
    catalog = catalog or workbook_catalog()
    if qid not in catalog.questions:
        catalog = workbook_catalog_with_manual()
    return {**state, 'reveal_eligible': eligible(catalog.get(qid), state, lesson_submitted),
            'solution': catalog.answer_display(qid) if state['revealed'] and lesson_submitted else None}


def lesson_workbook(student_id: UUID, grade: int, series: str, code: str):
    catalog = workbook_catalog_with_manual()
    ids = catalog.lesson(grade, series, code)
    states = {}
    if ids:
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute('SELECT question_id, revision, state FROM public.workbook_progress '
                        'WHERE student_id=%s AND question_id=ANY(%s)', (student_id, [UUID(q) for q in ids]))
            for row in cur.fetchall():
                qid = str(row['question_id'])
                states[qid] = revision_state(row, catalog.get(qid)['revision'])
    submitted = bool(ids) and all(states.get(qid, initial())['attempts'] > 0 for qid in ids)
    return [dict(**catalog.public(qid), progress=view(qid, states.get(qid, initial()), catalog, submitted))
            for qid in ids]


def learning_progress(student_id: UUID):
    """Summarize current workbook revisions without exporting answers or solutions."""
    from app.services.textbook_catalog import INDEX
    import json

    catalog = workbook_catalog_with_manual()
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


def update_lesson_progress(cur, student_id: UUID, catalog, qid: str) -> None:
    """Mirror current workbook answers into the relational lesson summary.

    Only the reviewed workbook revision counts. Written answers count as correct
    only after Tí Bot graded them correct (apply_ai_grade).
    """
    metadata = catalog.get(qid)['question']['metadata']
    grade, series, code = (metadata['grade_level'], metadata['series_code'],
                           metadata['lesson_code'])
    cur.execute("""SELECT l.id FROM public.lessons l
        JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id
        JOIN public.textbook_editions e ON e.id=t.textbook_edition_id
        JOIN public.book_series s ON s.id=e.book_series_id
        WHERE e.grade_level=%s AND e.subject_code='TIN_HOC' AND s.code=%s AND l.code=%s""",
        (grade, series, code))
    lesson_ids = [row['id'] for row in cur.fetchall()]
    if len(lesson_ids) != 1:
        raise APIError(503, 'curriculum_not_synced', 'Danh mục bài học trong cơ sở dữ liệu chưa đồng bộ.')
    ids = catalog.lesson(grade, series, code)
    cur.execute('SELECT question_id, revision, state FROM public.workbook_progress '
                'WHERE student_id=%s AND question_id=ANY(%s)',
                (student_id, [UUID(item) for item in ids]))
    current = {str(row['question_id']): row['state'] for row in cur.fetchall()
               if row['revision'] == catalog.get(str(row['question_id']))['revision']}
    answered = sum(current.get(item, {}).get('attempts', 0) > 0 for item in ids)
    correct = sum(current.get(item, {}).get('attempts', 0) > 0
                  and current[item].get('is_correct') is True for item in ids)
    status = 'completed' if ids and answered == len(ids) else 'in_progress'
    # No star policy has been approved, so stars remain zero.
    cur.execute("""INSERT INTO public.student_lesson_progress
        (student_id, lesson_id, status, completed_exercises, correct_exercises,
         stars, started_at, completed_at)
        VALUES (%s,%s,%s,%s,%s,0,clock_timestamp(),
                CASE WHEN %s='completed' THEN clock_timestamp() ELSE NULL END)
        ON CONFLICT (student_id, lesson_id) DO UPDATE SET
            status=EXCLUDED.status,
            completed_exercises=EXCLUDED.completed_exercises,
            correct_exercises=EXCLUDED.correct_exercises,
            completed_at=CASE WHEN EXCLUDED.status='completed'
                THEN COALESCE(student_lesson_progress.completed_at, clock_timestamp())
                ELSE NULL END,
            updated_at=clock_timestamp()""",
        (student_id, lesson_ids[0], status, answered, correct, status))


def update_knowledge_progress(cur, student_id: UUID, qid: str, revision: str, is_correct: bool | None):
    """Count a graded submission only when an editor approved its exact KU map."""
    if is_correct is None:
        return
    cur.execute("""SELECT knowledge_unit_id FROM public.workbook_knowledge_map
        WHERE question_id=%s AND question_revision=%s AND review_status='approved'
        FOR SHARE""", (UUID(qid), revision))
    mapping = cur.fetchone()
    if not mapping:
        return
    cur.execute("""INSERT INTO public.student_knowledge_progress
        (student_id,knowledge_unit_id,status,mastery_score,attempts_count,
         correct_count,max_hint_level,first_practiced_at,last_practiced_at)
        VALUES (%s,%s,'learning',%s,1,%s,0,clock_timestamp(),clock_timestamp())
        ON CONFLICT (student_id,knowledge_unit_id) DO UPDATE SET
            attempts_count=student_knowledge_progress.attempts_count+1,
            correct_count=student_knowledge_progress.correct_count+EXCLUDED.correct_count,
            mastery_score=round((student_knowledge_progress.correct_count+EXCLUDED.correct_count)::numeric /
                                (student_knowledge_progress.attempts_count+1),4),
            status=CASE
                WHEN student_knowledge_progress.attempts_count+1>=3 AND
                     (student_knowledge_progress.correct_count+EXCLUDED.correct_count)::numeric /
                     (student_knowledge_progress.attempts_count+1)>=0.8 THEN 'mastered'
                WHEN student_knowledge_progress.attempts_count+1>=2 AND
                     (student_knowledge_progress.correct_count+EXCLUDED.correct_count)::numeric /
                     (student_knowledge_progress.attempts_count+1)<0.5 THEN 'review'
                ELSE 'learning' END,
            last_practiced_at=clock_timestamp(),updated_at=clock_timestamp()""",
        (student_id, mapping['knowledge_unit_id'], int(is_correct), int(is_correct)))


def _student_lock(student_id: UUID) -> int:
    return int.from_bytes(sha256(f'workbook:{student_id}'.encode()).digest()[:8], 'big', signed=True)


def apply_lesson_submit(student_id: UUID, grade: int, series: str, code: str,
                        body: WorkbookLessonSubmit):
    catalog = workbook_catalog_with_manual()
    ids = catalog.lesson(grade, series, code)
    if not ids:
        raise APIError(404, 'workbook_lesson_empty', 'Bài này chưa có câu hỏi Vở bài tập.')
    answers = {str(answer.question_id): answer for answer in body.answers}
    if len(answers) != len(body.answers) or set(answers) != set(ids):
        raise APIError(422, 'workbook_lesson_incomplete', 'Em cần trả lời đủ các câu trước khi nộp bài.')
    if any(answers[qid].revision != catalog.get(qid)['revision'] for qid in ids):
        raise APIError(409, 'workbook_state_changed', 'Bài đã được cập nhật. Em hãy tải lại trang.')
    request = body.model_dump(mode='json')
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SET LOCAL lock_timeout = '5s'")
        cur.execute('SELECT pg_advisory_xact_lock(%s)', (_student_lock(student_id),))
        cur.execute('SELECT question_id, request, result FROM public.workbook_events '
                    'WHERE student_id=%s AND event_id=%s', (student_id, body.event_id))
        old_event = cur.fetchone()
        if old_event:
            if str(old_event['question_id']) != ids[0] or old_event['request'] != request:
                raise APIError(409, 'workbook_event_conflict', 'Yêu cầu này đã được dùng cho bài làm khác.')
            return {**old_event['result'], 'replayed': True}
        cur.execute('SELECT question_id, revision, state FROM public.workbook_progress '
                    'WHERE student_id=%s AND question_id=ANY(%s) FOR UPDATE',
                    (student_id, [UUID(qid) for qid in ids]))
        saved = {str(row['question_id']): row for row in cur.fetchall()}
        states = {qid: revision_state(saved.get(qid), catalog.get(qid)['revision']) for qid in ids}
        if all(state['attempts'] > 0 for state in states.values()):
            raise APIError(409, 'workbook_lesson_submitted', 'Bài này đã được nộp.')
        new_states = {}
        for qid in ids:
            state = states[qid]
            answer = answers[qid]
            if state['attempts'] > 0:
                if state['last_answer'] != dict(selected=answer.selected, text=answer.text.strip()):
                    raise APIError(409, 'workbook_already_answered',
                                   'Câu đã nộp trước đây không thể thay đổi đáp án.')
                continue
            event = WorkbookEvent(event_id=body.event_id, revision=answer.revision,
                                  expected_version=state['version'], action='submit',
                                  selected=answer.selected, text=answer.text)
            new_states[qid] = transition(catalog.get(qid), state, event)
        for qid, state in new_states.items():
            cur.execute('INSERT INTO public.workbook_progress(student_id, question_id, revision, version, state) '
                        'VALUES (%s,%s,%s,%s,%s) ON CONFLICT(student_id, question_id) DO UPDATE '
                        'SET revision=EXCLUDED.revision, state=EXCLUDED.state, version=EXCLUDED.version, '
                        'updated_at=clock_timestamp()',
                        (student_id, UUID(qid), catalog.get(qid)['revision'], state['version'], Jsonb(state)))
            update_knowledge_progress(cur, student_id, qid, catalog.get(qid)['revision'], state['is_correct'])
            states[qid] = state
        update_lesson_progress(cur, student_id, catalog, ids[0])
        result = dict(progress={qid: view(qid, states[qid], catalog, True) for qid in ids})
        cur.execute('INSERT INTO public.workbook_events(student_id, event_id, question_id, request, result) '
                    'VALUES (%s,%s,%s,%s,%s)',
                    (student_id, body.event_id, UUID(ids[0]), Jsonb(request), Jsonb(result)))
        return {**result, 'replayed': False}


def apply_event(student_id: UUID, qid: str, event: WorkbookEvent):
    if event.action == 'submit':
        raise APIError(409, 'workbook_submit_whole_lesson', 'Em hãy nộp toàn bộ bài ở cuối trang.')
    catalog = workbook_catalog_with_manual()
    row = catalog.get(qid)
    meta = row['question']['metadata']
    ids = catalog.lesson(meta['grade_level'], meta['series_code'], meta['lesson_code'])
    body = event.model_dump(mode='json')
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SET LOCAL lock_timeout = '5s'")
        cur.execute('SELECT pg_advisory_xact_lock(%s)', (_student_lock(student_id),))
        cur.execute('SELECT question_id, request, result FROM public.workbook_events WHERE student_id=%s AND event_id=%s',
                    (student_id, event.event_id))
        existing = cur.fetchone()
        if existing:
            if str(existing['question_id']) != qid or existing['request'] != body or row['revision'] != event.revision:
                raise APIError(409, 'workbook_event_conflict', 'Yêu cầu này đã được dùng cho một bài làm khác.')
        cur.execute('SELECT question_id, revision, state FROM public.workbook_progress '
                    'WHERE student_id=%s AND question_id=ANY(%s) FOR UPDATE',
                    (student_id, [UUID(item) for item in ids]))
        saved = {str(item['question_id']): item for item in cur.fetchall()}
        states = {item: revision_state(saved.get(item), catalog.get(item)['revision']) for item in ids}
        submitted = bool(ids) and all(item['attempts'] > 0 for item in states.values())
        if existing:
            return dict(progress=view(qid, existing['result'], catalog, submitted), replayed=True)
        state = transition(row, states[qid], event, submitted)
        cur.execute('INSERT INTO public.workbook_progress(student_id, question_id, revision, version, state) '
                    'VALUES (%s,%s,%s,%s,%s) ON CONFLICT(student_id, question_id) DO UPDATE '
                    'SET revision=EXCLUDED.revision, state=EXCLUDED.state, version=EXCLUDED.version, updated_at=clock_timestamp()',
                    (student_id, UUID(qid), row['revision'], state['version'], Jsonb(state)))
        cur.execute('INSERT INTO public.workbook_events(student_id, event_id, question_id, request, result) VALUES (%s,%s,%s,%s,%s)',
                    (student_id, event.event_id, UUID(qid), Jsonb(body), Jsonb(state)))
        return dict(progress=view(qid, state, catalog, submitted), replayed=False)


def apply_ai_grade(student_id: UUID, qid: str):
    """Tí Bot chấm một câu tự luận đã nộp. Mỗi câu (theo phiên bản câu hỏi) chỉ chấm một lần."""
    from app.services.workbook_ai import AiUnavailable, grade_written

    catalog = workbook_catalog_with_manual()
    row = catalog.get(qid)
    if row['rule'] is not None:
        raise APIError(409, 'workbook_auto_graded', 'Câu này đã được chấm tự động.')
    meta = row['question']['metadata']
    ids = catalog.lesson(meta['grade_level'], meta['series_code'], meta['lesson_code'])

    def load(cur, lock: bool):
        cur.execute('SELECT question_id, revision, state FROM public.workbook_progress '
                    'WHERE student_id=%s AND question_id=ANY(%s)' + (' FOR UPDATE' if lock else ''),
                    (student_id, [UUID(item) for item in ids]))
        saved = {str(item['question_id']): item for item in cur.fetchall()}
        states = {item: revision_state(saved.get(item), catalog.get(item)['revision']) for item in ids}
        return states, bool(ids) and all(item['attempts'] > 0 for item in states.values())

    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        states, submitted = load(cur, False)
    state = states[qid]
    if not submitted or state['attempts'] < 1 or not state.get('last_answer'):
        raise APIError(409, 'workbook_not_submitted', 'Em hãy nộp cả bài rồi Tí Bot mới chấm câu này.')
    if state.get('ai_review'):
        return dict(progress=view(qid, state, catalog, submitted), replayed=True)
    try:
        review = grade_written(catalog, row, state['last_answer']['text'])
    except AiUnavailable as exc:
        raise APIError(503, 'ai_grading_unavailable',
                       'Tí Bot chưa chấm được câu này. Em thử lại sau ít phút nhé.') from exc

    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SET LOCAL lock_timeout = '5s'")
        cur.execute('SELECT pg_advisory_xact_lock(%s)', (_student_lock(student_id),))
        states, submitted = load(cur, True)
        current = states[qid]
        if current['attempts'] < 1 or current.get('last_answer') != state['last_answer']:
            raise APIError(409, 'workbook_state_changed', 'Bài làm đã thay đổi. Em hãy tải lại bài.')
        if current.get('ai_review'):
            return dict(progress=view(qid, current, catalog, submitted), replayed=True)
        result = deepcopy(current)
        correct = review['verdict'] == 'correct'
        result.update(ai_review=review, is_correct=correct, status='correct' if correct else 'incorrect',
                      version=current['version'] + 1)
        cur.execute('INSERT INTO public.workbook_progress(student_id, question_id, revision, version, state) '
                    'VALUES (%s,%s,%s,%s,%s) ON CONFLICT(student_id, question_id) DO UPDATE '
                    'SET revision=EXCLUDED.revision, state=EXCLUDED.state, version=EXCLUDED.version, '
                    'updated_at=clock_timestamp()',
                    (student_id, UUID(qid), row['revision'], result['version'], Jsonb(result)))
        update_lesson_progress(cur, student_id, catalog, qid)
        return dict(progress=view(qid, result, catalog, submitted), replayed=False)
