"""The database practice path accepts only complete reviewed content."""
from uuid import uuid4

import psycopg

from app.core.config import get_settings
from app.tutor_mock.approved_practice import LESSON_ID
from app.tutor_mock.database_practice import DatabasePracticeCatalog
from app.tutor_mock.persistent_api import PREFIX


def test_database_practice_requires_approval_and_restores(api, monkeypatch):
    catalog = DatabasePracticeCatalog()
    assert catalog.available_scopes(3, 'CD') == {}
    body = {'mode': 'practice', 'current_lesson_id': str(LESSON_ID),
            'tutor_config': {'contract_version': 'week6.v1', 'client_session_id': str(uuid4())}}
    # The separate Week 6 test fixture installs its eight explicitly approved rows.
    original = api['client'].post(PREFIX, headers=api['headers'], json=body)
    assert original.status_code == 201, original.text
    assert catalog.available_scopes(3, 'CD') == {(3, 'CD', 'A1-B1'): str(LESSON_ID)}
    monkeypatch.setenv('WEEK6_PRACTICE_APPROVED_ENABLED', 'false')
    monkeypatch.setenv('APP_ENV', 'production')
    get_settings.cache_clear()
    try:
        body['tutor_config']['client_session_id'] = str(uuid4())
        created = api['client'].post(PREFIX, headers=api['headers'], json=body)
        assert created.status_code == 201, created.text
        sid = created.json()['session_id']
        assert api['client'].get(f'{PREFIX}/{sid}', headers=api['headers']).status_code == 200
        with psycopg.connect(api['dsn']) as conn:
            assert conn.execute('SELECT count(*) FROM session_exercises WHERE session_id=%s',
                                (sid,)).fetchone()[0] == 8
    finally:
        get_settings.cache_clear()
