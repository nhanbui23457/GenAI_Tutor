import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

# These are set BEFORE importing app/config. No user .env or Supabase URL is read.
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
os.environ["DATABASE_URL"] = ""
os.environ["APP_ENV"] = "test"
os.environ["JWT_SECRET"] = secrets.token_urlsafe(48)
os.environ["DEMO_REPLIES"] = "true"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


@contextmanager
def local_database(*arguments):
    node = os.environ.get("WEEK4_NODE") or shutil.which("node")
    if not node:
        pytest.fail("Install Node.js or set WEEK4_NODE; integration tests must not silently skip.")
    script = Path(__file__).with_name("start_test_db.mjs")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    process = subprocess.Popen([node, str(script), str(port), *arguments], stdout=subprocess.DEVNULL,
                               stderr=subprocess.PIPE, creationflags=flags)
    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/postgres?sslmode=disable"
    try:
        deadline = time.monotonic() + 30
        last_error = ""
        while time.monotonic() < deadline:
            if process.poll() is not None:
                pytest.fail(process.stderr.read().decode(errors="replace"))
            try:
                with psycopg.connect(dsn, connect_timeout=3) as conn:
                    conn.execute("SELECT id FROM public.students LIMIT 0")
                break
            except psycopg.OperationalError as exc:
                last_error = str(exc)
                time.sleep(0.1)
        else:
            pytest.fail("Local test DB startup timed out: " + last_error)
        yield dsn
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        if process.stderr:
            process.stderr.close()


@pytest.fixture(scope="session")
def test_database():
    with local_database() as dsn:
        yield dsn


@pytest.fixture
def legacy_database():
    with local_database('--legacy-schema') as dsn:
        yield dsn


@pytest.fixture
def client(test_database, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", test_database)
    monkeypatch.setenv("DEMO_REPLIES", "true")
    monkeypatch.setenv("APP_ENV", "test")
    get_settings.cache_clear()
    with psycopg.connect(test_database) as conn:
        conn.execute("TRUNCATE public.students, public.book_series, public.knowledge_concepts CASCADE")
    with TestClient(app) as test_client:
        yield test_client
    get_settings.cache_clear()


@pytest.fixture
def account(client):
    response = client.post("/api/v1/auth/register", json={"name": "An", "email": "an@example.com", "password": "Abcde012345!"})
    assert response.status_code == 201, response.text
    registered = response.json()
    response = client.post("/api/v1/auth/login", json={
        "email": registered["student"]["email"], "password": "Abcde012345!"
    })
    assert response.status_code == 200, response.text
    logged = response.json()
    return {
        **registered, **logged,
        "headers": {"Authorization": "Bearer " + logged["access_token"]},
    }
