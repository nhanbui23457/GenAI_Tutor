from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
from pathlib import Path

import pytest

PREFIX = '/api/v1/workbook'


def test_profile_native_save_restore_validation_and_account_isolation(api):
    client, headers = api['client'], api['headers']
    assert client.get('/api/v1/profile').status_code == 401
    empty = client.get('/api/v1/profile', headers=headers)
    assert empty.status_code == 200 and empty.headers['cache-control'] == 'no-store'
    assert empty.json()['grade_level'] is None and empty.json()['school'] == ''
    body = dict(name='  Nguyễn Ánh  ', grade_level=5, school='  Trường Tiểu học Bình Minh  ')
    result = client.patch('/api/v1/profile', json=body, headers=headers)
    assert result.status_code == 200
    expected = dict(name='Nguyễn Ánh', grade_level=5, school='Trường Tiểu học Bình Minh')
    assert result.json() == client.get('/api/v1/profile', headers=headers).json() == expected
    assert client.get('/api/v1/auth/me', headers=headers).json()['name'] == expected['name']
    other = api['account']()
    assert client.get('/api/v1/profile', headers=other).json()['school'] == ''
    for invalid in ({'student_id': str(uuid4())}, {'role': 'admin'}, {'grade_level': 2},
                    {'name': '   '}, {'school': 'x' * 161}, {'school': 'a\x00b'}):
        assert client.patch('/api/v1/profile', json={**body, **invalid}, headers=headers).status_code == 422
    assert client.get('/api/v1/profile', headers=headers).json() == expected
    with psycopg.connect(api['dsn']) as conn:
        for role in ('anon', 'authenticated'):
            assert not conn.execute('SELECT has_table_privilege(%s,%s,%s)',
                                    (role, 'public.student_profiles', 'SELECT')).fetchone()[0]


def lesson_rows(api, grade, series, code, headers=None):
    response = api['client'].get(f'{PREFIX}/lessons/{grade}/{series}/{code}',
                                 headers=headers or api['headers'])
    assert response.status_code == 200, response.text
    return response.json()


def find(api, grade, series, code, prefix):
    return next(q for q in lesson_rows(api, grade, series, code) if q['id'].startswith(prefix))


def lesson_body(api, grade, series, code):
    from app.services.workbook_catalog import workbook_catalog
    catalog = workbook_catalog()
    answers = []
    for question in lesson_rows(api, grade, series, code):
        rule = catalog.get(question['id'])['rule']
        answers.append(dict(question_id=question['id'], revision=question['revision'],
                            selected=list(rule['answer']) if rule else [],
                            text='' if rule else 'A complete written response.'))
    return dict(event_id=str(uuid4()), answers=answers)


def test_grouped_subquestions_submit_whole_lesson_replay_and_isolate_accounts(api):
    grade, series, code = 3, 'CTST', 'B9'
    q = find(api, grade, series, code, '83f4ca67')
    path = f'{PREFIX}/lessons/{grade}/{series}/{code}/submit'
    body = lesson_body(api, grade, series, code)
    target = next(answer for answer in body['answers'] if answer['question_id'] == q['id'])
    target['selected'] = ['a-E']
    assert api['client'].post(path, json=body, headers=api['headers']).status_code == 422
    assert find(api, grade, series, code, '83f4ca67')['progress']['attempts'] == 0
    target['selected'] = ['b-D', 'a-E']
    body['event_id'] = str(uuid4())
    response = api['client'].post(path, json=body, headers=api['headers'])
    assert response.status_code == 200, response.text
    saved = response.json()['progress'][q['id']]
    assert saved['is_correct'] is True and saved['attempts'] == 1
    assert saved['reveal_eligible'] and saved['solution'] is None
    replay = api['client'].post(path, json=body, headers=api['headers']).json()
    assert replay['replayed'] and replay['progress'][q['id']] == saved
    other = api['account']()
    assert all(row['progress']['attempts'] == 0 for row in lesson_rows(api, grade, series, code, other))
    assert api['client'].post(f"{PREFIX}/questions/{q['id']}/events",
        json=dict(event_id=str(uuid4()), revision=q['revision'], expected_version=0,
                  action='submit', selected=['b-D', 'a-E']), headers=other).status_code == 409


_ROOT = Path(__file__).resolve().parents[4]
_SOURCES = [_ROOT / 'tài liệu gốc sgk, vbt', _ROOT.parent.parent / 'tài liệu gốc sgk, vbt']
NEEDS_SOURCES = pytest.mark.skipif(not any(path.is_dir() for path in _SOURCES),
    reason="Xem lời giải cần thư mục PDF/ảnh VBT gốc 'tài liệu gốc sgk, vbt' (không có trong repo)")


@NEEDS_SOURCES
@pytest.mark.parametrize('grade,series,code,unit,answer', [
    (3, 'CTST', 'B10', '2', list('BEDCA')),
    (3, 'CTST', 'B10', '3', list('DBCA')),
    (3, 'CTST', 'B11B', '1', list('BCA')),
    (3, 'CTST', 'B12', '4', list('CAB')),
    (3, 'CTST', 'B12', '5', list('BADC')),
    (4, 'CD', 'E2-B6', '40', list('13245')),
    (5, 'CD', 'B-B2', '7', list('136452')),
    (5, 'CD', 'E2-B1', '35', list('132')),
])
def test_reviewed_ordering_can_submit_once_and_reveal_after_whole_lesson(api, grade, series, code, unit, answer):
    from app.services.workbook_catalog import workbook_catalog
    key = f'vbt-{series.lower()}{grade}-{code}-{unit}'
    qid = next(qid for qid, row in workbook_catalog().questions.items()
               if row['question']['metadata']['unit_key'] == key)
    q = find(api, grade, series, code, qid)
    body = lesson_body(api, grade, series, code)
    target = next(item for item in body['answers'] if item['question_id'] == qid)
    target['selected'] = list(reversed(answer))
    path = f'{PREFIX}/lessons/{grade}/{series}/{code}/submit'
    response = api['client'].post(path, json=body, headers=api['headers'])
    assert response.status_code == 200, response.text
    saved = response.json()['progress'][qid]
    assert saved['is_correct'] is False and saved['attempts'] == 1 and saved['reveal_eligible']
    second = {**body, 'event_id': str(uuid4())}
    assert api['client'].post(path, json=second, headers=api['headers']).status_code == 409
    reveal = dict(event_id=str(uuid4()), revision=q['revision'], expected_version=1, action='reveal')
    response = api['client'].post(f'{PREFIX}/questions/{qid}/events', json=reveal, headers=api['headers'])
    assert response.status_code == 200 and response.json()['progress']['solution']


@pytest.mark.parametrize('series,code,unit', [
    ('CD', 'A1-B1', 'A4'), ('CD', 'D-B1', 'D2'), ('KNTT', 'B2', '4'), ('KNTT', 'B4', '5'),
])
def test_reviewed_matching_rejects_incomplete_lesson_submission(api, series, code, unit):
    from app.services.workbook_catalog import workbook_catalog
    key = f'vbt-{series.lower()}3-{code}-{unit}'
    qid = next(qid for qid, row in workbook_catalog().questions.items()
               if row['question']['metadata']['unit_key'] == key)
    body = lesson_body(api, 3, series, code)
    target = next(item for item in body['answers'] if item['question_id'] == qid)
    target['selected'] = target['selected'][:1]
    path = f'{PREFIX}/lessons/3/{series}/{code}/submit'
    assert api['client'].post(path, json=body, headers=api['headers']).status_code == 422
    assert find(api, 3, series, code, qid)['progress']['attempts'] == 0
    target['selected'] = list(workbook_catalog().get(qid)['rule']['answer'])
    body['event_id'] = str(uuid4())
    response = api['client'].post(path, json=body, headers=api['headers'])
    assert response.status_code == 200 and response.json()['progress'][qid]['is_correct'] is True


def test_workbook_lesson_submit_is_atomic_idempotent_and_unlocks_solution(api):
    assert api['client'].get(f'{PREFIX}/progress').status_code == 401
    empty = api['client'].get(f'{PREFIX}/progress', headers=api['headers'])
    assert empty.status_code == 200 and empty.headers['cache-control'] == 'no-store'
    assert empty.json()['totals'] == dict(total=662, answered=0, correct=0,
                                         incorrect=0, needs_review=0, outdated=0)
    grade, series, code = 3, 'CD', 'A3-B1'
    rows = lesson_rows(api, grade, series, code)
    q = next(item for item in rows if item['id'].startswith('1433dc26'))
    body = lesson_body(api, grade, series, code)
    path = f'{PREFIX}/lessons/{grade}/{series}/{code}/submit'
    incomplete = {**body, 'answers': body['answers'][:-1]}
    assert api['client'].post(path, json=incomplete, headers=api['headers']).status_code == 422
    assert all(item['progress']['attempts'] == 0 for item in lesson_rows(api, grade, series, code))
    def submit():
        return api['client'].post(path, json=body, headers=api['headers'])
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: submit(), range(2)))
    assert [response.status_code for response in responses] == [200, 200]
    assert sorted(response.json()['replayed'] for response in responses) == [False, True]
    assert all(len(response.json()['progress']) == len(rows) for response in responses)
    assert all(item['progress']['attempts'] == 1 for item in lesson_rows(api, grade, series, code))
    reveal = dict(event_id=str(uuid4()), revision=q['revision'], expected_version=1, action='reveal')
    response = api['client'].post(f"{PREFIX}/questions/{q['id']}/events", json=reveal, headers=api['headers'])
    assert response.status_code == 200 and response.json()['progress']['solution']
    progress = api['client'].get(f'{PREFIX}/progress', headers=api['headers']).json()
    assert progress['totals']['answered'] == len(rows)
    assert progress['totals']['correct'] == sum(item['progress']['is_correct'] is True
                                                for item in lesson_rows(api, grade, series, code))
    assert not any(word in str(progress) for word in ('last_answer', 'solution', 'revision'))
    with psycopg.connect(api['dsn']) as conn:
        assert conn.execute('SELECT count(*) FROM workbook_events').fetchone()[0] == 2
        assert conn.execute('SELECT count(*) FROM workbook_progress').fetchone()[0] == len(rows)
        lesson_progress = conn.execute('SELECT status, completed_exercises, stars '
            'FROM student_lesson_progress WHERE student_id=(SELECT student_id FROM workbook_progress LIMIT 1)').fetchone()
        assert lesson_progress == ('completed', len(rows), 0)
        for table in ('workbook_events', 'workbook_progress'):
            for role in ('anon', 'authenticated'):
                assert not conn.execute('SELECT has_table_privilege(%s,%s,%s)',
                    (role, 'public.' + table, 'SELECT')).fetchone()[0]


def test_written_answer_is_saved_once_and_hidden_from_other_accounts(api):
    grade, series, code = 5, 'CD', 'E-B1'
    q = find(api, grade, series, code, 'e6c708ef')
    body = lesson_body(api, grade, series, code)
    target = next(answer for answer in body['answers'] if answer['question_id'] == q['id'])
    target['text'] = 'I created the file and copied the text.'
    path = f'{PREFIX}/lessons/{grade}/{series}/{code}/submit'
    response = api['client'].post(path, json=body, headers=api['headers'])
    assert response.status_code == 200, response.text
    saved = response.json()['progress'][q['id']]
    assert saved['is_correct'] is None and saved['status'] == 'needs_review'
    assert saved['reveal_eligible'] and saved['solution'] is None
    assert find(api, grade, series, code, 'e6c708ef')['progress'] == saved
    other = api['account']()
    theirs = next(item for item in lesson_rows(api, grade, series, code, other) if item['id'] == q['id'])
    assert theirs['progress']['attempts'] == 0 and theirs['progress']['solution'] is None
    assert api['client'].post(path, json={**body, 'student_id': str(uuid4())}, headers=other).status_code == 422
    reveal = dict(event_id=str(uuid4()), revision=q['revision'], expected_version=1, action='reveal')
    assert api['client'].post(f"{PREFIX}/questions/{q['id']}/events",
                              json=reveal, headers=api['headers']).status_code == 200
    with psycopg.connect(api['dsn']) as conn:
        conn.execute('UPDATE workbook_progress SET revision=%s WHERE question_id=%s', ('0' * 64, q['id']))
    stale = find(api, grade, series, code, 'e6c708ef')['progress']
    assert stale['attempts'] == 0 and not stale['reveal_eligible'] and stale['solution'] is None


def test_revision_change_keeps_history_and_requires_fresh_whole_lesson_submit(api, monkeypatch):
    from app.services.workbook_catalog import workbook_catalog
    grade, series, code = 3, 'CD', 'A3-B1'
    q = find(api, grade, series, code, '1433dc26')
    body = lesson_body(api, grade, series, code)
    path = f'{PREFIX}/lessons/{grade}/{series}/{code}/submit'
    assert api['client'].post(path, json=body, headers=api['headers']).status_code == 200
    reveal = dict(event_id=str(uuid4()), revision=q['revision'], expected_version=1, action='reveal')
    assert api['client'].post(f"{PREFIX}/questions/{q['id']}/events",
        json=reveal, headers=api['headers']).json()['progress']['solution']
    monkeypatch.setitem(workbook_catalog().get(q['id']), 'revision', 'f' * 64)
    current = find(api, grade, series, code, '1433dc26')
    p = current['progress']
    assert p['attempts'] == p['version'] == 0 and p['solution'] is None and not p['reveal_eligible']
    assert p['previous_submissions'][0]['revealed'] is True
    assert p['previous_submissions'][0]['revision'] == q['revision']
    fresh = lesson_body(api, grade, series, code)
    response = api['client'].post(path, json=fresh, headers=api['headers'])
    assert response.status_code == 200, response.text
    restored = find(api, grade, series, code, '1433dc26')['progress']
    assert restored['attempts'] == 1 and len(restored['previous_submissions']) == 1
    assert restored['solution'] is None and restored['reveal_eligible']
    with psycopg.connect(api['dsn']) as conn:
        assert conn.execute('SELECT revision FROM workbook_progress WHERE question_id=%s',
                            (q['id'],)).fetchone()[0] == current['revision']
        assert conn.execute('SELECT count(*) FROM workbook_events').fetchone()[0] == 3
