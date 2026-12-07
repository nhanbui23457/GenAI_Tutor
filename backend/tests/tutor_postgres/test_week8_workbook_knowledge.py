"""Workbook scores affect knowledge progress only after exact admin review."""
from uuid import uuid4

import psycopg

from app.services.workbook_catalog import workbook_catalog


def test_reviewed_workbook_mapping_updates_knowledge_once(api):
    client, headers = api['client'], api['headers']
    lesson = client.get('/api/v1/workbook/lessons/3/CTST/B9', headers=headers).json()
    q = next(row for row in lesson if row['id'].startswith('83f4ca67'))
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
    catalog = workbook_catalog()
    answers = [dict(question_id=row['id'], revision=row['revision'],
                    selected=list(catalog.get(row['id'])['rule']['answer'])
                    if catalog.get(row['id'])['rule'] else [],
                    text='' if catalog.get(row['id'])['rule'] else 'A complete written response.')
               for row in lesson]
    target = next(answer for answer in answers if answer['question_id'] == q['id'])
    target['selected'] = ['b-A', 'a-A']
    path = '/api/v1/workbook/lessons/3/CTST/B9/submit'
    body = {'event_id': str(uuid4()), 'answers': answers}
    wrong = client.post(path, headers=headers, json=body)
    assert wrong.status_code == 200 and wrong.json()['progress'][q['id']]['is_correct'] is False, wrong.text
    assert client.post(path, headers=headers, json=body).json()['replayed'] is True
    assert client.post(path, headers=headers, json={**body, 'event_id': str(uuid4())}).status_code == 409
    weak = client.get('/api/v1/me/weak-points', headers=headers)
    assert weak.status_code == 200, weak.text
    assert weak.json() == []  # Weak points require at least two graded questions.
    other_headers = api['account']()
    target['selected'] = ['b-D', 'a-E']
    correct = client.post(path, headers=other_headers,
                          json={**body, 'event_id': str(uuid4())})
    assert correct.status_code == 200, correct.text
    assert correct.json()['progress'][q['id']]['is_correct'] is True
    other_id = client.get('/api/v1/auth/me', headers=other_headers).json()['id']
    with psycopg.connect(api['dsn']) as conn:
        assert conn.execute('SELECT attempts_count,correct_count FROM student_knowledge_progress '
                            'WHERE student_id=%s AND knowledge_unit_id=%s',
                            (owner_id, knowledge_id)).fetchone() == (1, 0)
        assert conn.execute('SELECT attempts_count,correct_count FROM student_knowledge_progress '
                            'WHERE student_id=%s AND knowledge_unit_id=%s',
                            (other_id, knowledge_id)).fetchone() == (1, 1)
    assert client.delete(f"/api/v1/admin/workbook/questions/{q['id']}/knowledge",
        headers=headers).status_code == 204
