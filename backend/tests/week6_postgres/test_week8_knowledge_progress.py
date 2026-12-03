"""Attempts update only their explicitly mapped knowledge unit."""
from decimal import Decimal
from uuid import uuid4

import psycopg


def test_knowledge_progress_counts_mapped_attempts_once(api):
    student = api['client'].get('/api/v1/auth/me', headers=api['headers']).json()['id']
    concept, ku, exercise, session, assignment = [uuid4() for _ in range(5)]
    with psycopg.connect(api['dsn']) as conn:
        conn.execute('INSERT INTO knowledge_concepts(id,code,name) VALUES (%s,%s,%s)',
                     (concept, 'week8-test-concept', 'Test concept'))
        conn.execute('INSERT INTO knowledge_units(id,code,grade_level,domain_code,concept_id,title,learning_objective) '
                     'VALUES (%s,%s,3,%s,%s,%s,%s)',
                     (ku, 'week8-test-unit', 'A', concept, 'Test unit', 'Test objective'))
        conn.execute("""INSERT INTO exercises
            (id,lesson_id,source_type,question_type,response_mode,cognitive_level,prompt_text)
            VALUES (%s,%s,'ai','true_false','boolean','recognition','Test question')""",
            (exercise, '91ebfa59-e661-5c7f-90db-696b8e6a781b'))
        conn.execute("INSERT INTO exercise_knowledge_map(exercise_id,knowledge_unit_id,role) VALUES (%s,%s,'primary')",
                     (exercise, ku))
        conn.execute("INSERT INTO learning_sessions(id,student_id,current_lesson_id,mode) VALUES (%s,%s,%s,'practice')",
                     (session, student, '91ebfa59-e661-5c7f-90db-696b8e6a781b'))
        conn.execute('INSERT INTO session_exercises(id,session_id,exercise_id,sequence_no) VALUES (%s,%s,%s,1)',
                     (assignment, session, exercise))
        for number, correct in enumerate((False, False, True), 1):
            conn.execute('INSERT INTO attempts(session_exercise_id,attempt_no,student_answer,is_correct) '
                         'VALUES (%s,%s,%s,%s)', (assignment, number, '{}', correct))
            row = conn.execute('SELECT attempts_count, correct_count, status, mastery_score '
                               'FROM student_knowledge_progress WHERE student_id=%s AND knowledge_unit_id=%s',
                               (student, ku)).fetchone()
            assert row == [(1, 0, 'learning', Decimal('0')), (2, 0, 'review', Decimal('0')),
                           (3, 1, 'review', Decimal('0.3333'))][number - 1]
    with psycopg.connect(api['dsn']) as conn:
        assert conn.execute('SELECT count(*) FROM student_knowledge_progress WHERE student_id=%s',
                            (student,)).fetchone()[0] == 1
    response = api['client'].get('/api/v1/me/weak-points', headers=api['headers'])
    assert response.status_code == 200 and response.headers['cache-control'] == 'no-store'
    assert len(response.json()) == 1 and response.json()[0]['code'] == 'week8-test-unit'
    assert api['client'].get('/api/v1/me/weak-points', headers=api['account']()).json() == []
