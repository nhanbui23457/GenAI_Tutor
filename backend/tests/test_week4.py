import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.security import AUDIENCE, ISSUER, verify_secret
from app.db.client import get_connection
from app.main import app
from app.services import session_service

AUTH = "/api/v1/auth"
SESSIONS = "/api/v1/learning-sessions"


def new_session(client, account):
    response = client.post(SESSIONS, headers=account["headers"], json={"mode": "free_chat"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_registration_login_and_private_fields(client, account, test_database):
    me = client.get(AUTH + "/me", headers=account["headers"])
    assert me.status_code == 200
    assert me.json()["name"] == "An"
    assert set(me.json()) == {"id", "name", "email", "avatar_url", "created_at", "role"}
    assert me.json()["role"] == "student"
    assert me.headers["Cache-Control"] == "no-store"
    with psycopg.connect(test_database) as conn:
        stored = conn.execute("SELECT pin_hash, recovery_code_hash, auth_user_id FROM students WHERE id=%s",
                              (account["student"]["id"],)).fetchone()
    assert stored[0] != "Abcde012345!" and verify_secret("Abcde012345!", stored[0])
    assert stored[1].startswith("$argon2id$")
    assert stored[2] is None
    assert client.post(AUTH + "/login", json={
        "email": " " + account["student"]["email"].lower() + " ", "password": "Abcde012345!"
    }).status_code == 200


@pytest.mark.parametrize("body", [
    {"name": "", "password": "Abcde012345!"}, {"name": "   ", "password": "Abcde012345!"},
    {"name": "An", "password": "1234567"}, {"name": "An", "password": "x" * 129},
    {"name": "An", "password": "Abcde012345!", "email": "invalid"},
    {"name": "An", "password": "Abcde012345!", "is_admin": True},
])
def test_invalid_registration_never_echoes_password(client, body):
    response = client.post(AUTH + "/register", json={"email": "new@example.com", **body})
    assert response.status_code == 422
    assert body["password"] not in response.text
    assert all("input" not in error for error in response.json()["detail"])

def test_duplicate_email_normalization(client, account):
    response = client.post(AUTH + "/register", json={
        "name": "Other", "email": "AN@EXAMPLE.COM", "password": "Different123!"
    })
    assert response.status_code == 409


def test_failed_login_counters_commit_lock_and_reset(client, account, test_database):
    data = {"email": account["student"]["email"], "password": "Wrong999999!"}
    unknown = client.post(AUTH + "/login", json={**data, "email": "unknown@example.com"})
    for attempt in range(5):
        wrong = client.post(AUTH + "/login", json=data)
        assert wrong.status_code == 401
        assert wrong.json() == unknown.json()
    assert client.post(AUTH + "/login", json={**data, "password": "Abcde012345!"}).status_code == 401
    with psycopg.connect(test_database) as conn:
        row = conn.execute("SELECT failed_login_count, locked_until FROM students WHERE id=%s",
                           (account["student"]["id"],)).fetchone()
        assert row[0] == 5 and row[1] is not None
        conn.execute("UPDATE students SET locked_until=NOW()-INTERVAL '1 second' WHERE id=%s",
                     (account["student"]["id"],))
    assert client.post(AUTH + "/login", json=data).status_code == 401
    with psycopg.connect(test_database) as conn:
        assert conn.execute("SELECT failed_login_count FROM students WHERE id=%s",
                            (account["student"]["id"],)).fetchone()[0] == 1
    assert client.post(AUTH + "/login", json={**data, "password": "Abcde012345!"}).status_code == 200
    with psycopg.connect(test_database) as conn:
        assert conn.execute("SELECT failed_login_count, locked_until FROM students WHERE id=%s",
                            (account["student"]["id"],)).fetchone() == (0, None)


@pytest.mark.parametrize("kind", ["expired", "wrong_signature", "wrong_issuer", "wrong_audience", "wrong_type", "missing_exp"])
def test_invalid_tokens(client, account, kind):
    now = datetime.now(timezone.utc)
    payload = {"sub": account["student"]["id"], "iat": now, "exp": now + timedelta(minutes=5),
               "iss": ISSUER, "aud": AUDIENCE, "type": "access"}
    secret = get_settings().jwt_secret
    if kind == "expired": payload["exp"] = now - timedelta(seconds=1)
    if kind == "wrong_signature": secret = "different-secret-" * 4
    if kind == "wrong_issuer": payload["iss"] = "other"
    if kind == "wrong_audience": payload["aud"] = "other"
    if kind == "wrong_type": payload["type"] = "refresh"
    if kind == "missing_exp": del payload["exp"]
    token = jwt.encode(payload, secret, algorithm="HS256")
    response = client.get(SESSIONS, headers={"Authorization": "Bearer " + token})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_disabled_account_and_missing_auth(client, account, test_database):
    assert client.get(SESSIONS).status_code == 401
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE students SET is_active=FALSE WHERE id=%s", (account["student"]["id"],))
    assert client.get(AUTH + "/me", headers=account["headers"]).status_code == 401
    assert client.post(AUTH + "/login", json={
        "email": account["student"]["email"], "password": "Abcde012345!"
    }).status_code == 401


def test_cross_student_read_write_and_close_are_rejected(client, account):
    sid = new_session(client, account)
    second = client.post(AUTH + "/register", json={"name": "Binh", "email": "binh@example.com", "password": "Zyx654321!"}).json()
    token = client.post(AUTH + "/login", json={
        "email": second["student"]["email"], "password": "Zyx654321!"
    }).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    assert client.get(SESSIONS, headers=headers).json()["items"] == []
    for method, path, body in [
        ("get", f"/{sid}", None), ("get", f"/{sid}/messages", None),
        ("post", f"/{sid}/messages", {"content": "x"}),
        ("patch", f"/{sid}", {"status": "completed"}),
    ]:
        response = client.request(method, SESSIONS + path, headers=headers, json=body)
        assert response.status_code == 404, response.text
    assert client.post(SESSIONS, headers=headers, json={"student_id": account["student"]["id"]}).status_code == 422


def test_chat_persists_across_clients_and_only_server_can_write_assistant(client, account, test_database):
    sid = new_session(client, account)
    path = SESSIONS + f"/{sid}/messages"
    result = client.post(path, headers=account["headers"], json={"content": "  Máy tính là gì?  "})
    assert result.status_code == 201
    messages = result.json()["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[0]["content"] == "Máy tính là gì?"
    assert [m["is_demo"] for m in messages] == [False, True]
    assert messages[0]["created_at"] < messages[1]["created_at"]
    with TestClient(app) as another_client:
        assert another_client.get(path, headers=account["headers"]).json()["items"] == messages
    with psycopg.connect(test_database) as conn:
        assert conn.execute("SELECT role FROM chat_messages WHERE id=%s",
                            (messages[0]["id"],)).fetchone()[0] == "student"
        conn.execute("INSERT INTO chat_messages(session_id,role,content) VALUES(%s,'system','private prompt')", (sid,))
    assert len(client.get(path, headers=account["headers"]).json()["items"]) == 2
    for body in ({"content": "x", "role": "assistant"}, {"content": "x", "metadata": {"is_demo": True}},
                 {"content": "  "}, {"content": "x" * 4001}):
        assert client.post(path, headers=account["headers"], json=body).status_code == 422


def test_message_pair_is_atomic(client, account, monkeypatch, test_database):
    sid = new_session(client, account)
    insert = session_service._insert_message
    def fail_assistant(cursor, session_id, role, content, when, demo):
        if role == "assistant":
            raise psycopg.OperationalError("pretend private driver diagnostic")
        return insert(cursor, session_id, role, content, when, demo)
    monkeypatch.setattr(session_service, "_insert_message", fail_assistant)
    response = client.post(SESSIONS + f"/{sid}/messages", headers=account["headers"], json={"content": "Hello"})
    assert response.status_code == 503
    assert "private driver" not in response.text
    with psycopg.connect(test_database) as conn:
        assert conn.execute("SELECT count(*) FROM chat_messages WHERE session_id=%s", (sid,)).fetchone()[0] == 0


def test_close_is_idempotent_and_blocks_new_messages(client, account):
    sid = new_session(client, account)
    path = SESSIONS + "/" + sid
    closed = client.patch(path, headers=account["headers"], json={"status": "completed"})
    assert closed.status_code == 200 and closed.json()["ended_at"]
    assert client.patch(path, headers=account["headers"], json={"status": "completed"}).json() == closed.json()
    assert client.patch(path, headers=account["headers"], json={"status": "abandoned"}).status_code == 409
    assert client.patch(path, headers=account["headers"], json={"status": "active"}).status_code == 422
    assert client.post(path + "/messages", headers=account["headers"], json={"content": "x"}).status_code == 409
    assert client.get(path + "/messages", headers=account["headers"]).status_code == 200


def test_pagination_has_no_duplicates_and_survives_equal_timestamps(client, account, test_database):
    ids = [new_session(client, account) for _ in range(5)]
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE learning_sessions SET started_at='2026-01-01T00:00:00Z'")
    seen, cursor = [], None
    while True:
        response = client.get(SESSIONS, headers=account["headers"], params={"limit": 2, **({"cursor": cursor} if cursor else {})}).json()
        seen.extend(row["id"] for row in response["items"])
        cursor = response["next_cursor"]
        if not cursor: break
    assert len(seen) == len(set(seen)) == 5 and set(seen) == set(ids)
    path = SESSIONS + f"/{ids[0]}/messages"
    for i in range(3):
        assert client.post(path, headers=account["headers"], json={"content": str(i)}).status_code == 201
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE chat_messages SET created_at='2026-01-01T00:00:00Z'")
    seen, cursor = [], None
    while True:
        page = client.get(path, headers=account["headers"], params={"limit": 2, **({"cursor": cursor} if cursor else {})}).json()
        assert page["items"] == sorted(page["items"], key=lambda x: (x["created_at"], x["id"]))
        seen.extend(row["id"] for row in page["items"])
        cursor = page["next_cursor"]
        if not cursor: break
    assert len(seen) == len(set(seen)) == 6
    assert client.get(path, headers=account["headers"], params={"cursor": "not valid!"}).status_code == 422
    assert client.get(SESSIONS, headers=account["headers"], params={"limit": 101}).status_code == 422


def test_demo_can_be_disabled(client, account, monkeypatch):
    monkeypatch.setenv("DEMO_REPLIES", "false")
    get_settings.cache_clear()
    sid = new_session(client, account)
    body = client.post(SESSIONS + f"/{sid}/messages", headers=account["headers"], json={"content": "Hi"}).json()
    assert body["reply_mode"] == "none" and len(body["messages"]) == 1


def test_invalid_lesson_and_missing_config(client, account, monkeypatch):
    assert client.post(SESSIONS, headers=account["headers"], json={"mode": "lesson"}).status_code == 422
    assert client.post(SESSIONS, headers=account["headers"], json={
        "mode": "lesson", "current_lesson_id": str(uuid4())
    }).status_code == 404
    monkeypatch.setenv("JWT_SECRET", "")
    get_settings.cache_clear()
    assert client.post(AUTH + "/register", json={"name": "New", "email": "new@example.com", "password": "Abcdef123!"}).status_code == 503
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    assert client.get("/health/db").status_code == 503
    assert client.get("/health").status_code == 200


def test_connection_rolls_back_on_failure(client, test_database):
    with pytest.raises(RuntimeError):
        with get_connection() as conn:
            conn.execute("INSERT INTO students(login_code,nickname,pin_hash,recovery_code_hash) VALUES('ROLLBACK','x','x','x')")
            raise RuntimeError("rollback")
    with psycopg.connect(test_database) as conn:
        assert conn.execute("SELECT count(*) FROM students WHERE login_code='ROLLBACK'").fetchone()[0] == 0


def test_health_lessons_and_cors_regression(client, account, test_database):
    with psycopg.connect(test_database) as conn:
        series = conn.execute("INSERT INTO book_series(code,name) VALUES('TEST','Test') RETURNING id").fetchone()[0]
        edition = conn.execute("INSERT INTO textbook_editions(book_series_id,grade_level,title) VALUES(%s,3,'Test') RETURNING id", (series,)).fetchone()[0]
        topic = conn.execute("INSERT INTO curriculum_topics(textbook_edition_id,code,title) VALUES(%s,'A','Test') RETURNING id", (edition,)).fetchone()[0]
        lesson = str(conn.execute("INSERT INTO lessons(curriculum_topic_id,code,title) VALUES(%s,'A1','Test lesson') RETURNING id", (topic,)).fetchone()[0])
    assert client.get("/health/db").status_code == 200
    assert client.get("/api/v1/lessons").json()[0]["id"] == lesson
    assert client.get("/api/v1/lessons/" + lesson).json()["title"] == "Test lesson"
    assert client.get("/api/v1/lessons/" + lesson + "/knowledge-units").json() == []
    assert client.post(SESSIONS, headers=account["headers"], json={"mode": "lesson", "current_lesson_id": lesson}).status_code == 201
    response = client.options(SESSIONS, headers={"Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    blocked = client.options(SESSIONS, headers={"Origin": "https://untrusted.invalid",
        "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in blocked.headers


def test_production_cannot_enable_fake_ai():
    with pytest.raises(ValueError):
        Settings(app_env="production", demo_replies=True)


@pytest.mark.parametrize("text", ["a\x00b", "\ud800"])
def test_invalid_database_text_is_rejected_as_client_error(client, account, text):
    # Escaped JSON also represents malformed Unicode; httpx's json= encoder
    # otherwise rejects the surrogate before the request can reach the API.
    response = client.post(AUTH + "/register", content=json.dumps({
        "name": text, "email": "text-check@example.com", "password": "ValidPass123!"
    }), headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    sid = new_session(client, account)
    response = client.post(SESSIONS + f"/{sid}/messages",
                           headers={**account["headers"], "Content-Type": "application/json"},
                           content=json.dumps({"content": text}))
    assert response.status_code == 422


def test_private_responses_disable_caching(client, account):
    sid = new_session(client, account)
    for path in (AUTH + "/me", SESSIONS, SESSIONS + f"/{sid}", SESSIONS + f"/{sid}/messages"):
        response = client.get(path, headers=account["headers"])
        assert response.status_code == 200
        assert response.headers["Cache-Control"] == "no-store"
    response = client.get(SESSIONS + "/" + str(uuid4()), headers=account["headers"])
    assert response.status_code == 404
    assert response.headers["Cache-Control"] == "no-store"


def test_message_pagination_keeps_newest_page_and_loads_older(client, account):
    sid = new_session(client, account)
    path = SESSIONS + f"/{sid}/messages"
    all_messages = []
    for content in ("first", "second", "third"):
        response = client.post(path, headers=account["headers"], json={"content": content})
        assert response.status_code == 201
        all_messages.extend(response.json()["messages"])
    newest = client.get(path, headers=account["headers"], params={"limit": 2}).json()
    assert newest["items"] == all_messages[-2:]
    client.post(path, headers=account["headers"], json={"content": "new since first page"})
    older = client.get(path, headers=account["headers"], params={
        "limit": 2, "cursor": newest["next_cursor"]
    }).json()
    assert older["items"] == all_messages[2:4]


def test_grade_is_not_silently_accepted_without_storage(client):
    response = client.post(AUTH + "/register", json={
        "name": "An", "email": "grade@example.com", "password": "ValidPass123!", "grade": 3
    })
    assert response.status_code == 422


@pytest.mark.parametrize('demo', [True, False])
def test_stream_saves_once_and_preserves_cache_and_history(client, account, test_database, monkeypatch, demo):
    monkeypatch.setenv('DEMO_REPLIES', 'true' if demo else 'false')
    get_settings.cache_clear()
    sid = new_session(client, account)
    response = client.post(f'{SESSIONS}/{sid}/messages/stream', headers=account['headers'], json={'content': 'Stream local once'})
    assert response.status_code == 200
    assert response.headers['Cache-Control'] == 'no-store'
    assert response.headers['Content-Type'].startswith('text/event-stream')
    events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith('data: ')]
    history = client.get(f'{SESSIONS}/{sid}/messages', headers=account['headers']).json()['items']
    assert sum(m['role'] == 'user' for m in history) == 1
    assert history[0]['content'] == 'Stream local once'
    if demo:
        assert events[-1]['type'] == 'done'
        assert events[-1]['message']['id'] == history[-1]['id']
        assert ''.join(event['content'] for event in events if event['type'] == 'delta') == history[-1]['content']
        assert len(history) == 2
    else:
        assert [event['type'] for event in events] == ['error']
        assert len(history) == 1  # error means no assistant, not an unsaved user message
    with psycopg.connect(test_database) as conn:
        assert conn.execute('SELECT count(*) FROM chat_messages WHERE session_id=%s', (sid,)).fetchone()[0] == len(history)


def test_stream_rejects_closed_session_until_explicit_resume(client, account):
    sid = new_session(client, account)
    assert client.patch(f'{SESSIONS}/{sid}', headers=account['headers'], json={'status': 'completed'}).status_code == 200
    assert client.post(f'{SESSIONS}/{sid}/messages/stream', headers=account['headers'], json={'content': 'Blocked'}).status_code == 409
    assert client.get(f'{SESSIONS}/{sid}/messages', headers=account['headers']).json()['items'] == []
    assert client.post(f'{SESSIONS}/{sid}/resume', headers=account['headers']).status_code == 200
    assert client.post(f'{SESSIONS}/{sid}/messages/stream', headers=account['headers'], json={'content': 'Allowed once'}).status_code == 200
    assert len(client.get(f'{SESSIONS}/{sid}/messages', headers=account['headers']).json()['items']) == 2


@pytest.mark.parametrize('role', ['student', 'admin'])
@pytest.mark.parametrize('route', ['messages', 'messages/stream'])
def test_json_and_stream_cannot_write_another_accounts_session(client, account, test_database, role, route):
    sid = new_session(client, account)
    other = client.post(AUTH+'/register', json={'name': 'Other fixture', 'email': 'other-stream@example.com', 'password': 'LocalOnlyPassword123!'}).json()['student']
    with psycopg.connect(test_database) as conn:
        conn.execute('UPDATE students SET account_role=%s WHERE id=%s', (role, other['id']))
    token = client.post(AUTH+'/login', json={'email': other['email'], 'password': 'LocalOnlyPassword123!'}).json()['access_token']
    response = client.post(f'{SESSIONS}/{sid}/{route}', headers={'Authorization': 'Bearer '+token}, json={'content': 'Must not persist'})
    assert response.status_code == 404
    assert response.headers['Cache-Control'] == 'no-store'
    assert client.get(f'{SESSIONS}/{sid}/messages', headers=account['headers']).json()['items'] == []


def test_stream_requires_active_account_and_valid_body_before_writing(client, account, test_database):
    sid = new_session(client, account)
    url = f'{SESSIONS}/{sid}/messages/stream'
    assert client.post(url, json={'content': 'No token'}).status_code == 401
    assert client.post(url, headers=account['headers'], json={'content': ' ', 'role': 'assistant'}).status_code == 422
    with psycopg.connect(test_database) as conn:
        conn.execute('UPDATE students SET is_active=false WHERE id=%s', (account['student']['id'],))
    assert client.post(url, headers=account['headers'], json={'content': 'Disabled'}).status_code == 401
    with psycopg.connect(test_database) as conn:
        assert conn.execute('SELECT count(*) FROM chat_messages WHERE session_id=%s', (sid,)).fetchone()[0] == 0
