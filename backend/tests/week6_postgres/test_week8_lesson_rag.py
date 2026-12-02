"""The production resolver admits only reviewed, exact lesson evidence."""
import json

import psycopg

from app.tutor_mock.approved_practice import LESSON_ID
from app.tutor_mock.lesson_bindings import APPROVAL_PATH, DatabaseLessonResolver


def test_database_lesson_binding_fails_closed_and_accepts_pinned_review(api):
    resolver = DatabaseLessonResolver()
    assert resolver(LESSON_ID) == ()
    bindings = [row for row in json.loads(APPROVAL_PATH.read_text(encoding='utf8'))['bindings']
                if row['lesson_id'] == str(LESSON_ID)]
    with psycopg.connect(api['dsn']) as conn:
        for row in bindings:
            conn.execute("""INSERT INTO lesson_rag_bindings
                (lesson_id,chunk_id,content_sha256,knowledge_unit_key,role,usage,review_status)
                VALUES (%s,%s,%s,%s,%s,%s,'approved')""",
                tuple(row[key] for key in ('lesson_id','chunk_id','content_sha256',
                                           'knowledge_unit_key','role','usage')))
    resolved = resolver(LESSON_ID)
    assert len(resolved) == len(bindings) > 0
    assert sum(item.usage == 'core' for item in resolved) >= 1
    with psycopg.connect(api['dsn']) as conn:
        conn.execute("UPDATE lesson_rag_bindings SET content_sha256=%s WHERE chunk_id=%s",
                     ('0' * 64, bindings[0]['chunk_id']))
    assert resolver(LESSON_ID) == ()
