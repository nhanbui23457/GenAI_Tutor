"""Native PostgreSQL acceptance; run with --confcutdir=tests/backend/modules/tutor_postgres."""
import os
from pathlib import Path
import secrets
import socket
import sys
import time
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'backend'))
os.environ.update(PYTHON_DOTENV_DISABLED='1', DATABASE_URL='', APP_ENV='test',
    JWT_SECRET=secrets.token_urlsafe(48), TUTOR_PROVIDER='fake', GEMINI_API_KEY='',
    GEMINI_MODEL='', EMBEDDING_PROVIDER='none', WEEK6_API_ENABLED='true',
    WEEK6_PRACTICE_APPROVED_ENABLED='false', WEEK6_LESSON_RAG_ENABLED='false', DEMO_REPLIES='false')

import httpx
import psycopg
from psycopg.conninfo import conninfo_to_dict
import pytest
from fastapi.testclient import TestClient
from google import genai

from isolated_pg import docker, postgres
from app.core.config import get_settings
from app.tutor_mock.provider import FakeGeminiProvider


@pytest.fixture(scope='session')
def database(record_testsuite_property):
    with postgres() as (dsn, info):
        for key, value in info.items():
            record_testsuite_property(key, str(value))
        with psycopg.connect(dsn) as conn:
            version = conn.execute('SHOW server_version').fetchone()[0]
            assert version.startswith('17.')
            record_testsuite_property('postgres_version', version)
            sys.path.insert(0, str(ROOT / 'backend/scripts'))
            from sync_curriculum_catalog import sync_catalog
            assert sync_catalog(conn) == 131
        yield dsn
    for _ in range(20):
        if not docker('ps', '--all', '--quiet', '--filter', 'id=' + info['container_id']):
            break
        time.sleep(0.25)
    assert not docker('ps', '--all', '--quiet', '--filter', 'id=' + info['container_id'])
    record_testsuite_property('container_removed_after_tests', 'true')


@pytest.fixture
def api(database, monkeypatch):
    target = urlsplit(database)
    original_connect = psycopg.connect

    def connect(conninfo='', **kwargs):
        parsed = conninfo_to_dict(conninfo, **{k: v for k, v in kwargs.items()
                                             if k in {'host', 'hostaddr', 'port', 'dbname'}})
        assert parsed.get('host') == '127.0.0.1'
        assert str(parsed.get('port')) == str(target.port)
        assert parsed.get('dbname') == target.path[1:]
        assert parsed.get('hostaddr', '127.0.0.1') == '127.0.0.1'
        return original_connect(conninfo, **kwargs)

    def denied(*args, **kwargs):
        raise AssertionError('External network / real Gemini is forbidden in Week 6 acceptance')

    monkeypatch.setattr(psycopg, 'connect', connect)
    monkeypatch.setattr(httpx.HTTPTransport, 'handle_request', denied)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', denied)
    monkeypatch.setattr(genai, 'Client', denied)
    monkeypatch.setenv('DATABASE_URL', database)
    source_dir = ROOT / 'tài liệu gốc sgk, vbt'
    if not source_dir.is_dir():
        source_dir = ROOT.parent.parent / 'tài liệu gốc sgk, vbt'
    monkeypatch.setenv('CURRICULUM_SOURCE_DIR', str(source_dir))
    monkeypatch.setenv('WEEK6_PRACTICE_APPROVED_ENABLED', 'true')
    get_settings.cache_clear()
    with psycopg.connect(database) as conn:
        conn.execute('TRUNCATE students, exercises CASCADE')
    from app.main import app
    from app.core.operations import rate_limiter
    rate_limiter.clear()
    assert not app.dependency_overrides
    inputs = []
    generate = FakeGeminiProvider.generate

    def capture(self, context):
        inputs.append(context.model_copy(deep=True))
        return generate(self, context)

    monkeypatch.setattr(FakeGeminiProvider, 'generate', capture)
    with TestClient(app, raise_server_exceptions=False) as client:
        # Windows asyncio needs its local wakeup socketpair while starting the portal.
        monkeypatch.setattr(socket.socket, 'connect', denied)
        monkeypatch.setattr(socket.socket, 'connect_ex', denied)
        monkeypatch.setattr(socket, 'create_connection', denied)
        def account():
            email = uuid4().hex + '@example.com'
            password = 'Week6-local-fixture-password42!'
            registered = client.post('/api/v1/auth/register', json={
                'name': 'Học sinh kiểm thử', 'email': email, 'password': password})
            assert registered.status_code == 201, registered.text
            logged = client.post('/api/v1/auth/login', json={'email': email, 'password': password})
            assert logged.status_code == 200, logged.text
            return {'Authorization': 'Bearer ' + logged.json()['access_token']}
        yield dict(client=client, headers=account(), account=account, inputs=inputs, dsn=database)
    assert not app.dependency_overrides
    get_settings.cache_clear()
