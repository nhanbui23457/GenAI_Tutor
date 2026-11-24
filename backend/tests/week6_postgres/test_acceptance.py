"""A1-B1 through real Auth, FastAPI, SQL transactions and fresh service instances."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from threading import Barrier
from uuid import UUID, uuid4

import psycopg
import pytest

from app.tutor_mock.approved_practice import ApprovedPracticeCatalog, ARTIFACT, LESSON_ID
from app.tutor_mock.orchestration import MockOrchestrator
from app.tutor_mock.persistent_api import PREFIX, FreeChatService
from app.tutor_mock.schemas import TutorRequest

DOCUMENT = json.loads(ARTIFACT.read_text(encoding='utf-8'))
PRIVATE = ('answer_key', 'grading_rubric', 'accepted_texts', 'alternative_orders',
           'policy_snapshot', 'catalog_revisions', 'execution_snapshot', 'lease_token')


def clean(data):
    text = json.dumps(data, ensure_ascii=False)
    assert all('"' + key + '"' not in text for key in PRIVATE)
    assert '\ufffd' not in text and 'Ki?n th?c' not in text


def create(api, **changes):
    body = dict(mode='practice', current_lesson_id=str(LESSON_ID),
                tutor_config=dict(contract_version='week6.v1', client_session_id=str(uuid4())))
    body.update(changes)
    response = api['client'].post(PREFIX, headers=api['headers'], json=body)
    assert response.status_code == 201, response.text
    assert response.headers['cache-control'] == 'no-store'
    view = response.json()
    repeated = api['client'].post(PREFIX, headers=api['headers'], json=body)
    assert repeated.status_code == 200 and repeated.json() == view
    clean(view)
    return view


def event(view, action, **fields):
    body = dict(contract_version='week6.v1', client_event_id=str(uuid4()),
                expected_state_version=view['state_version'], action=action, **fields)
    if view['mode'] == 'practice' and action != 'practice_start':
        body.setdefault('session_exercise_id', view['learning']['current_session_exercise_id'])
    return body


def post(api, view, body, headers=None):
    return api['client'].post(f"{PREFIX}/{view['session_id']}/events", json=body,
                              headers=api['headers'] if headers is None else headers)


def send(api, view, action, **fields):
    body = event(view, action, **fields)
    response = post(api, view, body)
    assert response.status_code == 200, response.text
    result = response.json()
    assert response.headers['cache-control'] == 'no-store'
    clean(result)
    calls = len(api['inputs'])
    replay = post(api, view, body)
    assert replay.status_code == 200 and replay.json()['event']['replayed']
    assert replay.json()['state_after'] == result['state_after']
    assert replay.json()['messages'] == result['messages']
    assert len(api['inputs']) == calls
    restored = api['client'].get(f"{PREFIX}/{view['session_id']}", headers=api['headers'])
    assert restored.status_code == 200 and restored.json() == result['state_after']
    return result['state_after'], body, result


def start(api):
    return send(api, create(api), 'practice_start')[0]


def wrong(row):
    answer = deepcopy(row['answer_key'])
    if answer['kind'] == 'single_choice':
        answer['option_id'] = next(x['id'] for x in row['question_payload']['options']
                                   if x['id'] != answer['option_id'])
    elif answer['kind'] == 'boolean':
        answer['value'] = not answer['value']
    elif answer['kind'] == 'matching':
        pairs = answer['pairs']
        pairs[0]['right_id'], pairs[1]['right_id'] = pairs[1]['right_id'], pairs[0]['right_id']
    else:
        answer['text'] = 'máy in'
    return answer


def hidden(view):
    learning = view['learning']
    assert not learning['show_answer'] and not learning['can_explain_solution']
    assert learning['solution_display'] is None and learning['permissions_reason'] == 'none'


def counts(api, sid):
    with psycopg.connect(api['dsn']) as conn:
        return tuple(conn.execute(sql, (sid,)).fetchone()[0] for sql in [
            'SELECT count(*) FROM tutor_events WHERE session_id=%s',
            'SELECT count(*) FROM chat_messages WHERE session_id=%s',
            'SELECT count(*) FROM attempts a JOIN session_exercises se ON se.id=a.session_exercise_id WHERE se.session_id=%s'])


def test_exact_catalog_8_exercises_24_hints_and_private_database_roles(api):
    view = create(api)
    with psycopg.connect(api['dsn']) as conn:
        rows = conn.execute('SELECT e.id,e.review_status,e.is_reusable,e.cognitive_level FROM exercises e '
            'JOIN session_exercises se ON se.exercise_id=e.id WHERE se.session_id=%s ORDER BY se.sequence_no',
            (view['session_id'],)).fetchall()
        assert [str(row[0]) for row in rows] == [row['exercise_id'] for row in DOCUMENT['exercises']]
        assert all(row[1:3] == ('approved', True) for row in rows)
        assert [row[3] for row in rows] == ['recognition']*3 + ['understanding']*3 + ['application']*2
        hints = conn.execute('SELECT id,hint_text,review_status FROM exercise_hints').fetchall()
        expected = {h['id']: h['text'] for e in DOCUMENT['exercises'] for h in e['hints']}
        assert len(hints) == 24 and {str(r[0]): r[1] for r in hints} == expected
        assert all(r[2] == 'approved' for r in hints)
        for role in ('anon', 'authenticated'):
            for table in ('exercises', 'exercise_hints', 'attempts', 'session_tutor_state', 'tutor_events'):
                assert conn.execute('SELECT has_table_privilege(%s,%s,\'SELECT\')', (role, table)).fetchone() == (False,)
    # Installing another session reuses exactly the same eight approved rows.
    create(api)
    with psycopg.connect(api['dsn']) as conn:
        assert conn.execute('SELECT count(*) FROM exercises').fetchone() == (8,)
        assert conn.execute('SELECT count(*) FROM exercise_hints').fetchone() == (24,)


def test_all_eight_wrong_retry_correct_d01_completion_and_historical_replay(api):
    view = start(api)
    first_event = None
    for index, row in enumerate(DOCUMENT['exercises']):
        assert view['learning']['current_question']['prompt_text'] == row['prompt_text']
        hidden(view)
        before = len(api['inputs'])
        view, body, result = send(api, view, 'submit_answer', student_answer=wrong(row))
        assert view['learning']['last_attempt']['is_correct'] is False
        assert view['learning']['hint_level'] == 1
        assert result['messages'][-1]['content'] == row['hints'][0]['text']
        hidden(view)
        assert len(api['inputs']) == before
        if index == 0:
            first_event = (body, result)
        view = send(api, view, 'retry_answer')[0]
        assert view['learning']['attempt_no'] == 1
        view = send(api, view, 'submit_answer', student_answer=row['answer_key'])[0]
        assert view['learning']['last_attempt']['is_correct'] is True
        assert view['learning']['attempt_no'] == 2
        assert view['learning']['show_answer'] and view['learning']['can_explain_solution']
        assert view['learning']['permissions_reason'] == 'answered_correctly'
        assert view['learning']['solution_display']['answer_text'] == row['answer_text']
        assert len(api['inputs']) == before + 1
        supplied = api['inputs'][-1]
        assert supplied.practice_disclosure == 'solution_authorized'
        clean(supplied.model_dump(mode='json'))
        if index < 7:
            view = send(api, view, 'next')[0]
            assert view['learning']['attempt_no'] == 0 and view['learning']['hint_level'] == 0
    assert view['session_status'] == 'completed' and not view['allowed_actions']
    assert view['learning']['summary'] == dict(correct_eventually_count=8,
        correct_first_attempt_count=0, revealed_count=0, total_attempts=16)
    assert view['learning']['practice_completion'] and view['learning']['completed_count'] == 8
    progress = api['client'].get('/api/v1/workbook/progress', headers=api['headers']).json()
    practice = next(p for p in progress['practice_sessions'] if p['session_id'] == view['session_id'])
    assert (practice['total'], practice['completed'], practice['correct'], practice['revealed']) == (8, 8, 8, 0)
    assert api['client'].get('/api/v1/workbook/progress', headers=api['account']()).json()['practice_sessions'] == []
    before = counts(api, view['session_id'])
    replay = post(api, view, first_event[0])
    assert replay.status_code == 200 and replay.json()['state_after'] == first_event[1]['state_after']
    hidden(replay.json()['state_after'])
    assert before == counts(api, view['session_id']) and before[2] == 16
    with psycopg.connect(api['dsn']) as conn:
        stored = conn.execute('SELECT learning_state,policy_snapshot,catalog_revisions FROM session_tutor_state WHERE session_id=%s',
                              (view['session_id'],)).fetchone()
        assert stored[1]['version'] == 'approved_a1b1_D01_D02_v1'
        assert stored[2]['approval_sha256'] == ApprovedPracticeCatalog.revision_fields()['approval_sha256']
        assert all(key not in json.dumps(stored, default=str) for key in ('answer_key', 'accepted_texts', 'grading_rubric'))


@pytest.mark.parametrize('hint_first', [False, True])
def test_d02_requires_three_attempts_hint3_later_failure_and_explicit_reveal(api, hint_first):
    view = start(api)
    if hint_first:
        for _ in range(3):
            view = send(api, view, 'request_hint')[0]
    for number in range(1, 4):
        if number > 1:
            view = send(api, view, 'retry_answer')[0]
        view = send(api, view, 'submit_answer', student_answer=wrong(DOCUMENT['exercises'][0]))[0]
        hidden(view)
        assert view['learning']['reveal_eligible'] is (hint_first and number == 3)
        if not view['learning']['reveal_eligible']:
            assert post(api, view, event(view, 'reveal_answer')).status_code == 409
    if not hint_first:
        assert view['learning']['hint_level'] == 2
        view = send(api, view, 'request_hint')[0]
        assert not view['learning']['reveal_eligible']
        assert post(api, view, event(view, 'reveal_answer')).status_code == 409
        view = send(api, view, 'retry_answer')[0]
        view = send(api, view, 'submit_answer', student_answer=wrong(DOCUMENT['exercises'][0]))[0]
    hidden(view)
    assert view['learning']['reveal_eligible'] and not api['inputs']
    view = send(api, view, 'reveal_answer')[0]
    assert view['learning']['permissions_reason'] == 'approved_reveal_policy'
    assert view['learning']['question_phase'] == 'resolved_revealed'
    assert view['learning']['summary']['revealed_count'] == 1 and len(api['inputs']) == 1
    assert view['learning']['solution_display']['answer_text'] == DOCUMENT['exercises'][0]['answer_text']
    assert post(api, view, event(view, 'reveal_answer')).status_code == 409


def test_all_24_hints_and_rephrase_remain_backend_only(api):
    view = start(api)
    for index, row in enumerate(DOCUMENT['exercises']):
        before = len(api['inputs'])
        for level, hint in enumerate(row['hints'], 1):
            view, _, result = send(api, view, 'request_hint')
            assert view['learning']['hint_level'] == level
            assert result['messages'][-1]['content'] == hint['text']
            view, _, result = send(api, view, 'rephrase', source_message_id=view['learning']['last_hint_message_id'])
            assert view['learning']['hint_level'] == level and view['learning']['attempt_no'] == 0
            assert hint['text'] in result['messages'][-1]['content']
            hidden(view)
        assert len(api['inputs']) == before
        assert post(api, view, event(view, 'request_hint')).status_code == 409
        view = send(api, view, 'submit_answer', student_answer=row['answer_key'])[0]
        if index < 7:
            view = send(api, view, 'next')[0]
    assert view['learning']['summary']['correct_first_attempt_count'] == 8


def test_auth_ownership_history_and_invalid_requests_have_no_effect(api):
    view = start(api)
    body = event(view, 'submit_answer', student_answer=wrong(DOCUMENT['exercises'][0]))
    before = counts(api, view['session_id'])
    foreign = api['account']()
    for headers, status in [({}, 401), ({'Authorization': 'Bearer invalid'}, 401), (foreign, 404)]:
        assert post(api, view, body, headers).status_code == status
        assert api['client'].get(f"{PREFIX}/{view['session_id']}", headers=headers).status_code == status
        assert api['client'].get(f"/api/v1/learning-sessions/{view['session_id']}/messages", headers=headers).status_code == status
    for changes, status in [({'expected_state_version': 999}, 409),
                            ({'session_exercise_id': str(uuid4())}, 409),
                            ({'show_answer': True}, 422), ({'answer_key': {'option_id': 'B'}}, 422),
                            ({'student_answer': {'kind': 'single_choice', 'option_id': 'Z'}}, 422)]:
        assert post(api, view, dict(body, **changes)).status_code == status
    assert before == counts(api, view['session_id']) and not api['inputs']
    assert post(api, view, body).status_code == 200
    assert post(api, view, dict(body, student_answer=DOCUMENT['exercises'][0]['answer_key'])).status_code == 409
    assert post(api, view, body, foreign).status_code == 404
    history = api['client'].get(f"/api/v1/learning-sessions/{view['session_id']}/messages", headers=api['headers'])
    assert history.status_code == 200
    clean(history.json())
    assert DOCUMENT['exercises'][0]['answer_text'] not in history.text


@pytest.mark.parametrize('target', ['hint', 'answer', 'policy'])
def test_revoked_or_changed_catalog_denies_get_send_and_replay(api, target):
    view = start(api)
    view, body, _ = send(api, view, 'submit_answer', student_answer=DOCUMENT['exercises'][0]['answer_key'])
    with psycopg.connect(api['dsn']) as conn:
        if target == 'hint':
            conn.execute("UPDATE exercise_hints SET review_status='draft' WHERE id=%s",
                         (DOCUMENT['exercises'][0]['hints'][0]['id'],))
        elif target == 'answer':
            conn.execute("UPDATE exercises SET answer_key='{}'::jsonb WHERE id=%s",
                         (DOCUMENT['exercises'][0]['exercise_id'],))
        else:
            conn.execute("UPDATE session_tutor_state SET catalog_revisions=jsonb_set(catalog_revisions,'{policy_version}','\"changed\"') WHERE session_id=%s",
                         (view['session_id'],))
    for response in [api['client'].get(f"{PREFIX}/{view['session_id']}", headers=api['headers']),
                     post(api, view, body), post(api, view, event(view, 'next'))]:
        assert response.status_code == 409, response.text
        assert response.json()['detail']['code'] == 'data_revision_conflict'
        clean(response.json())


def test_two_workers_commit_one_attempt_and_replay(api, monkeypatch):
    view = start(api)
    body = event(view, 'submit_answer', student_answer=wrong(DOCUMENT['exercises'][0]))
    barrier = Barrier(2)
    original = MockOrchestrator.claim

    def claim(self, sid, eid):
        barrier.wait(timeout=30)
        return original(self, sid, eid)

    with monkeypatch.context() as patch:
        patch.setattr(MockOrchestrator, 'claim', claim)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(post, api, view, body) for _ in range(2)]
            results = [future.result(timeout=60) for future in futures]
    assert all(result.status_code in (200, 202) for result in results), [r.text for r in results]
    final = post(api, view, body)
    assert final.status_code == 200 and final.json()['event']['replayed']
    assert counts(api, view['session_id']) == (2, 4, 1)
    assert final.json()['state_after']['learning']['attempt_no'] == 1 and not api['inputs']


def test_dispatched_event_recovers_once_with_saved_grade(api):
    view = start(api)
    body = event(view, 'submit_answer', student_answer=DOCUMENT['exercises'][0]['answer_key'])
    service = FreeChatService()
    sid = UUID(view['session_id'])
    owner = service.store.read(sid).state.owner_id
    request = TutorRequest.model_validate(body)
    service.orchestrator.accept(sid, owner, request)
    claim = service.orchestrator.claim(sid, request.client_event_id)
    service.orchestrator.mark_provider_started(claim)
    with psycopg.connect(api['dsn']) as conn:
        conn.execute("UPDATE tutor_events SET lease_until=now()-interval '1 second' WHERE session_id=%s AND client_event_id=%s",
                     (sid, request.client_event_id))
    result = post(api, view, body)
    assert result.status_code == 200, result.text
    assert result.json()['reply_mode'] == 'fallback'
    assert result.json()['messages'][-1]['tutor']['reason_code'] == 'recovery_after_interruption'
    assert result.json()['state_after']['learning']['last_attempt']['is_correct']
    assert post(api, view, body).json() == result.json()
    assert counts(api, view['session_id']) == (2, 4, 1) and not api['inputs']


def test_disabled_practice_and_unknown_lesson_create_no_parent(api, monkeypatch):
    monkeypatch.setenv('WEEK6_PRACTICE_APPROVED_ENABLED', 'false')
    from app.core.config import get_settings
    get_settings.cache_clear()
    for lesson, status in [(str(LESSON_ID), 503), (str(uuid4()), 404)]:
        response = api['client'].post(PREFIX, headers=api['headers'], json=dict(mode='practice',
            current_lesson_id=lesson, tutor_config=dict(contract_version='week6.v1', client_session_id=str(uuid4()))))
        assert response.status_code == status
    with psycopg.connect(api['dsn']) as conn:
        assert conn.execute('SELECT count(*) FROM learning_sessions').fetchone() == (0,)


def test_existing_lesson_and_free_chat_modes_still_persist(api):
    lesson = create(api, mode='lesson')
    lesson, _, result = send(api, lesson, 'observe')
    assert result['reply_mode'] == 'fallback' and lesson['learning']['hint_level'] == 0
    assert result['messages'][-1]['tutor']['reason_code'] == 'insufficient_context'
    chat = create(api, mode='free_chat', current_lesson_id=None)
    chat = send(api, chat, 'set_context', context=dict(grade_level=3, series_code='CD'))[0]
    assert chat['context']['grade_level'] == 3 and chat['learning']['context_revision'] == 1
