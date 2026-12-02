from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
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


def find(api, grade, series, code, prefix):
    response = api['client'].get(f'{PREFIX}/lessons/{grade}/{series}/{code}', headers=api['headers'])
    assert response.status_code == 200, response.text
    return next(q for q in response.json() if q['id'].startswith(prefix))


def test_grouped_subquestions_persist_replay_and_enforce_ownership(api):
    q = find(api, 3, 'CTST', 'B9', '83f4ca67')
    path = f"{PREFIX}/questions/{q['id']}/events"
    headers = api['headers']
    body = dict(event_id=str(uuid4()), revision=q['revision'], expected_version=0,
                action='submit', selected=['a-E'])
    assert api['client'].post(path, json=body, headers=headers).status_code == 422
    assert find(api, 3, 'CTST', 'B9', '83f4ca67')['progress']['attempts'] == 0
    body.update(event_id=str(uuid4()), selected=['b-D', 'a-E'])
    result = api['client'].post(path, json=body, headers=headers)
    assert result.status_code == 200
    saved = result.json()['progress']
    assert saved['is_correct'] is True and saved['solution'] is None
    assert find(api, 3, 'CTST', 'B9', '83f4ca67')['progress'] == saved
    replay = api['client'].post(path, json=body, headers=headers).json()
    assert replay['replayed'] and replay['progress'] == saved
    other = api['account']()
    rows = api['client'].get(f'{PREFIX}/lessons/3/CTST/B9', headers=other).json()
    assert next(r for r in rows if r['id'] == q['id'])['progress']['attempts'] == 0
    stolen = {**body, 'selected': [], 'action': 'reveal'}
    assert api['client'].post(path, json=stolen, headers=other).status_code == 409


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
def test_reviewed_ordering_keys_save_retry_and_restore(api, grade, series, code, unit, answer):
    from app.services.workbook_catalog import workbook_catalog
    key = f'vbt-{series.lower()}{grade}-{code}-{unit}'
    qid = next(qid for qid,r in workbook_catalog().questions.items()
               if r['question']['metadata']['unit_key'] == key)
    q = find(api, grade, series, code, qid)
    assert q['response_mode'] == 'ordering'
    path = f'{PREFIX}/questions/{qid}/events'
    headers = api['headers']
    wrong = list(reversed(answer))
    body = dict(event_id=str(uuid4()), revision=q['revision'], expected_version=0,
                action='submit', selected=wrong)
    result = api['client'].post(path, json=body, headers=headers)
    assert result.status_code == 200
    assert result.json()['progress']['is_correct'] is False
    correct = {**body, 'event_id': str(uuid4()), 'expected_version': 1, 'selected': answer}
    result = api['client'].post(path, json=correct, headers=headers)
    assert result.status_code == 200
    saved = result.json()['progress']
    assert saved['is_correct'] is True and saved['attempts'] == 2 and saved['solution'] is None
    assert find(api, grade, series, code, qid)['progress'] == saved
    replay = api['client'].post(path, json=correct, headers=headers).json()
    assert replay['replayed'] and replay['progress'] == saved


@pytest.mark.parametrize('series,code,unit,answer', [
    ('CD','A1-B1','A4',['1-c','2-d','3-b','4-a']),
    ('CD','D-B1','D2',['1-d','2-c','3-b','4-a']),
    ('KNTT','B2','4',['1-c','2-a','3-b']),
    ('KNTT','B4','5',['1-b','2-a','3-e','4-d','5-c']),
])
def test_reviewed_matching_keys_persist_and_reject_incomplete_rows(api,series,code,unit,answer):
    from app.services.workbook_catalog import workbook_catalog
    key=f'vbt-{series.lower()}3-{code}-{unit}'
    qid=next(qid for qid,r in workbook_catalog().questions.items() if r['question']['metadata']['unit_key']==key)
    q=find(api,3,series,code,qid)
    assert q['response_mode']=='matching' and 'answer' not in q
    path=f'{PREFIX}/questions/{qid}/events';headers=api['headers']
    body=dict(event_id=str(uuid4()),revision=q['revision'],expected_version=0,action='submit',selected=answer[:1])
    assert api['client'].post(path,json=body,headers=headers).status_code==422
    assert find(api,3,series,code,qid)['progress']['attempts']==0
    body.update(event_id=str(uuid4()),selected=answer)
    saved=api['client'].post(path,json=body,headers=headers).json()['progress']
    assert saved['is_correct'] is True and saved['solution'] is None
    assert find(api,3,series,code,qid)['progress']==saved
    assert api['client'].post(path,json=body,headers=headers).json()['replayed']
    other=api['account']()
    rows=api['client'].get(f'{PREFIX}/lessons/3/{series}/{code}',headers=other).json()
    assert next(row for row in rows if row['id']==qid)['progress']['attempts']==0


def test_workbook_native_replay_concurrency_and_reveal(api):
    assert api['client'].get(f'{PREFIX}/progress').status_code == 401
    empty = api['client'].get(f'{PREFIX}/progress', headers=api['headers'])
    assert empty.status_code == 200 and empty.headers['cache-control'] == 'no-store'
    assert empty.json()['totals'] == dict(total=662, answered=0, correct=0, incorrect=0, needs_review=0, outdated=0)
    q = find(api, 3, 'CD', 'A3-B1', '1433dc26')
    url = f"{PREFIX}/questions/{q['id']}/events"
    body = dict(event_id=str(uuid4()), revision=q['revision'], expected_version=0,
                action='submit', selected=['1'])
    def submit():
        return api['client'].post(url, json=body, headers=api['headers'])
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: submit(), range(2)))
    assert [r.status_code for r in responses] == [200, 200]
    assert sorted(r.json()['replayed'] for r in responses) == [False, True]
    assert all(r.json()['progress']['attempts'] == 1 for r in responses)
    assert all(r.json()['progress']['solution'] is None for r in responses)
    assert api['client'].post(url, json={**body, 'selected': ['2']}, headers=api['headers']).status_code == 409
    reveal = dict(event_id=str(uuid4()), revision=q['revision'], expected_version=1, action='reveal')
    assert api['client'].post(url, json=reveal, headers=api['headers']).status_code == 409
    correct = {**body, 'event_id': str(uuid4()), 'expected_version': 1, 'selected': ['2']}
    saved = api['client'].post(url, json=correct, headers=api['headers'])
    assert saved.json()['progress']['is_correct'] is True
    assert saved.json()['progress']['solution'] is None
    reveal.update(event_id=str(uuid4()), expected_version=2)
    revealed = api['client'].post(url, json=reveal, headers=api['headers'])
    assert revealed.status_code == 200 and revealed.json()['progress']['solution']
    restored = find(api, 3, 'CD', 'A3-B1', '1433dc26')['progress']
    assert restored == revealed.json()['progress']
    progress = api['client'].get(f'{PREFIX}/progress', headers=api['headers']).json()
    assert progress['totals']['answered'] == progress['totals']['correct'] == 1
    assert progress['totals']['incorrect'] == 0  # Latest result, not the number of failed attempts.
    assert len(progress['lessons']) == 131
    assert not any(word in str(progress) for word in ('last_answer', 'solution', 'revision'))
    with psycopg.connect(api['dsn']) as conn:
        assert conn.execute('SELECT count(*) FROM workbook_events').fetchone()[0] == 3
        assert conn.execute('SELECT count(*) FROM workbook_progress').fetchone()[0] == 1
        lesson_progress = conn.execute('SELECT status, completed_exercises, correct_exercises, stars '
            'FROM student_lesson_progress WHERE student_id=(SELECT student_id FROM workbook_progress LIMIT 1)').fetchone()
        assert lesson_progress == ('in_progress', 1, 1, 0)
        for table in ('workbook_events', 'workbook_progress'):
            for role in ('anon', 'authenticated'):
                assert not conn.execute('SELECT has_table_privilege(%s,%s,%s)', (role, 'public.' + table, 'SELECT')).fetchone()[0]


def test_workbook_native_written_save_and_account_isolation(api):
    q = find(api, 5, 'CD', 'E-B1', 'e6c708ef')
    url = f"{PREFIX}/questions/{q['id']}/events"
    body = dict(event_id=str(uuid4()), revision=q['revision'], expected_version=0,
                action='submit', text='Em đã tạo tệp và thử sao chép đoạn văn.')
    response = api['client'].post(url, json=body, headers=api['headers'])
    assert response.status_code == 200
    p = response.json()['progress']
    assert p['is_correct'] is None and p['status'] == 'needs_review'
    assert find(api, 5, 'CD', 'E-B1', 'e6c708ef')['progress'] == p
    progress = api['client'].get(f'{PREFIX}/progress', headers=api['headers']).json()
    assert progress['totals']['needs_review'] == 1 and progress['totals']['correct'] == 0
    other = api['account']()
    rows = api['client'].get(f'{PREFIX}/lessons/5/CD/E-B1', headers=other).json()
    theirs = next(r for r in rows if r['id'] == q['id'])['progress']
    assert api['client'].get(f'{PREFIX}/progress', headers=other).json()['totals']['answered'] == 0
    assert theirs['attempts'] == 0 and theirs['last_answer'] is None and theirs['solution'] is None
    assert api['client'].post(url, json={**body, 'student_id': str(uuid4())}, headers=other).status_code == 422
    # A stolen event ID cannot replay another account's result or reveal its solution.
    denied = {**body, 'action': 'reveal', 'text': '', 'expected_version': 0}
    assert api['client'].post(url, json=denied, headers=other).status_code == 409
    assert find(api, 5, 'CD', 'E-B1', 'e6c708ef')['progress'] == p
    with psycopg.connect(api['dsn']) as conn:
        conn.execute('UPDATE workbook_progress SET revision=%s', ('0' * 64,))
    stale = api['client'].get(f'{PREFIX}/progress', headers=api['headers']).json()['totals']
    assert stale['outdated'] == 1 and stale['answered'] == stale['needs_review'] == 0


def test_workbook_revision_update_keeps_prior_work_and_requires_fresh_reveal(api, monkeypatch):
    from app.services.workbook_catalog import workbook_catalog
    q = find(api, 3, 'CD', 'A3-B1', '1433dc26')
    path = f"{PREFIX}/questions/{q['id']}/events"
    old = dict(event_id=str(uuid4()), revision=q['revision'], expected_version=0,
               action='submit', selected=['2'])
    assert api['client'].post(path, json=old, headers=api['headers']).status_code == 200
    reveal = dict(event_id=str(uuid4()), revision=q['revision'], expected_version=1, action='reveal')
    assert api['client'].post(path, json=reveal, headers=api['headers']).json()['progress']['solution']
    monkeypatch.setitem(workbook_catalog().get(q['id']), 'revision', 'f' * 64)
    current = find(api, 3, 'CD', 'A3-B1', '1433dc26')
    p = current['progress']
    assert p['attempts'] == p['version'] == 0 and p['solution'] is None and not p['reveal_eligible']
    assert p['previous_submissions'][0]['last_answer'] == dict(selected=['2'], text='')
    assert p['previous_submissions'][0]['revision'] == q['revision']
    assert p['previous_submissions'][0]['revealed'] is True
    # Reading the new question must not overwrite the old stored attempt.
    with psycopg.connect(api['dsn']) as conn:
        assert conn.execute('SELECT revision FROM workbook_progress').fetchone()[0] == q['revision']
    assert api['client'].post(path, json=old, headers=api['headers']).status_code == 409
    blocked = {**reveal, 'event_id': str(uuid4()), 'revision': current['revision'], 'expected_version': 0}
    assert api['client'].post(path, json=blocked, headers=api['headers']).status_code == 409
    other = api['account']()
    rows = api['client'].get(f'{PREFIX}/lessons/3/CD/A3-B1', headers=other).json()
    assert not next(r for r in rows if r['id'] == q['id'])['progress'].get('previous_submissions')
    fresh = {**old, 'event_id': str(uuid4()), 'revision': current['revision']}
    saved = api['client'].post(path, json=fresh, headers=api['headers'])
    assert saved.status_code == 200 and saved.json()['progress']['is_correct'] is True
    restored = find(api, 3, 'CD', 'A3-B1', '1433dc26')['progress']
    assert restored == saved.json()['progress'] and len(restored['previous_submissions']) == 1
    assert restored['solution'] is None
    with psycopg.connect(api['dsn']) as conn:
        assert conn.execute('SELECT revision FROM workbook_progress').fetchone()[0] == current['revision']
        assert conn.execute('SELECT count(*) FROM workbook_events').fetchone()[0] == 3
