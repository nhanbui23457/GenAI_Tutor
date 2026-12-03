"""Workbook scores affect knowledge progress only after exact admin review."""
from uuid import uuid4

import psycopg


def test_reviewed_workbook_mapping_updates_knowledge_once(api):
    client, headers = api['client'], api['headers']
    q = next(row for row in client.get('/api/v1/workbook/lessons/3/CTST/B9',
        headers=headers).json() if row['id'].startswith('83f4ca67'))
    with psycopg.connect(api['dsn']) as conn:
        owner_id = client.get('/api/v1/auth/me', headers=headers).json()['id']
        conn.execute("UPDATE students SET account_role='admin' WHERE id=%s", (owner_id,))
    concept = client.post('/api/v1/admin/knowledge-concepts', headers=headers,
        json={'code': 'workbook-test-concept', 'name': 'Workbook test'})
    assert concept.status_code == 201, concept.text
    unit = client.post('/api/v1/admin/knowledge-units', headers=headers,
        json={'code': 'workbook-test-unit', 'grade_level': 3, 'domain_code': 'A',
              'concept_id': concept.json()['id'], 'title': 'Workbook test unit',
              'learning_objective': 'Test review mapping'})
    assert unit.status_code == 201, unit.text
    knowledge_id = unit.json()['id']
    row = client.put(f"/api/v1/admin/workbook/questions/{q['id']}/knowledge", headers=headers,
        json={'knowledge_unit_id': knowledge_id, 'confirmed': True})
    assert row.status_code == 200, row.text
    assert row.json()['question_revision'] == q['revision']
    path = f"/api/v1/workbook/questions/{q['id']}/events"
    for version in (0, 1):
        wrong = client.post(path, headers=headers, json={
            'event_id': str(uuid4()), 'revision': q['revision'], 'expected_version': version,
            'action': 'submit', 'selected': ['b-A', 'a-A']})
        assert wrong.status_code == 200 and wrong.json()['progress']['is_correct'] is False, wrong.text
    weak = client.get('/api/v1/me/weak-points', headers=headers)
    assert weak.status_code == 200, weak.text
    assert weak.json()[0]['review_question'] == {
        'question_id': q['id'], 'grade_level': 3, 'series_code': 'CTST', 'lesson_code': 'B9'}
    event = {'event_id': str(uuid4()), 'revision': q['revision'], 'expected_version': 2,
             'action': 'submit', 'selected': ['b-D', 'a-E']}
    result = client.post(path, headers=headers, json=event)
    assert result.status_code == 200, result.text
    assert result.json()['progress']['is_correct'] is True
    assert client.post(path, headers=headers, json=event).json()['replayed'] is True
    with psycopg.connect(api['dsn']) as conn:
        assert conn.execute('SELECT attempts_count,correct_count FROM student_knowledge_progress '
                            'WHERE student_id=%s AND knowledge_unit_id=%s',
                            (owner_id, knowledge_id)).fetchone() == (3, 1)
    assert client.delete(f"/api/v1/admin/workbook/questions/{q['id']}/knowledge",
        headers=headers).status_code == 204
