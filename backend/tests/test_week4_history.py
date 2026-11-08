"""History upgrade integration tests: real SQL in isolated PostgreSQL/PGlite."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import jwt
import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.pagination import encode_cursor
from app.core.security import AUDIENCE, ISSUER
from app.main import app
from app.services import session_service

ROOT = "/api/v1/learning-sessions"
MIGRATION = Path(__file__).resolve().parents[1] / "db/migrations/003_session_history.sql"


def create(client, account, **body):
    response = client.post(ROOT, headers=account["headers"], json=body)
    assert response.status_code == 201, response.text
    return response.json()


def get(client, account, sid):
    return client.get(f"{ROOT}/{sid}", headers=account["headers"]).json()


def test_titles_defaults_unicode_and_repeat_renames(client, account):
    default = create(client, account)
    assert default["title"] == "Cuộc trò chuyện mới"
    assert create(client, account, title=None)["title"] == default["title"]
    session = create(client, account, title="  Ôn tập Tin học 🧑‍💻  ")
    assert session["title"] == "Ôn tập Tin học 🧑‍💻"
    for title in ("Lần đổi tên 1", "Lần đổi tên 2", "x" * 120):
        result = client.patch(f"{ROOT}/{session['id']}/title", headers=account["headers"], json={"title": title})
        assert result.status_code == 200
        renamed = result.json()
        assert renamed["title"] == title and renamed["updated_at"] > session["updated_at"]
        assert renamed["started_at"] == session["started_at"]
        assert renamed["status"] == "active" and renamed["ended_at"] is None
        assert get(client, account, session["id"]) == renamed
        session = renamed
    assert client.patch(f"{ROOT}/{session['id']}/title", headers=account["headers"], json={"title": session["title"]}).json() == session
    listed = client.get(ROOT, headers=account["headers"]).json()["items"]
    assert listed[0] == session
    # Closing PATCH retains its original contract.
    assert client.patch(f"{ROOT}/{session['id']}", headers=account["headers"], json={"title": "wrong endpoint"}).status_code == 422


@pytest.mark.parametrize("title", ["", "   ", "x" * 121, "a\nname", "\tname", "a\x00b", "a\x7fb", "\ud800", 17, [], {}])
def test_invalid_titles_never_write(client, account, test_database, title):
    session = create(client, account)
    headers = {**account["headers"], "Content-Type": "application/json"}
    for method, path in (("POST", ROOT), ("PATCH", f"{ROOT}/{session['id']}/title")):
        response = client.request(method, path, headers=headers, content=json.dumps({"title": title}))
        assert response.status_code == 422, response.text
    assert get(client, account, session["id"]) == session
    with psycopg.connect(test_database) as conn:
        assert conn.execute("SELECT count(*) FROM learning_sessions").fetchone()[0] == 1


def test_rename_requires_only_nonnull_title(client, account):
    sid = create(client, account)["id"]
    for body in ({}, {"title": None}, {"title": "Valid", "student_id": str(uuid4())}, {"title": "Valid", "status": "active"}):
        assert client.patch(f"{ROOT}/{sid}/title", headers=account["headers"], json=body).status_code == 422


@pytest.mark.parametrize("status", ["completed", "abandoned"])
def test_resume_preserves_history_and_identity_after_relogin(client, account, test_database, status):
    session = create(client, account, title="Giữ lại lịch sử")
    sid, headers = session["id"], account["headers"]
    path = f"{ROOT}/{sid}"
    old_messages = client.post(path + "/messages", headers=headers, json={"content": "Nội dung cũ"}).json()["messages"]
    with psycopg.connect(test_database) as conn:
        before = conn.execute("SELECT * FROM chat_messages ORDER BY id").fetchall()
    sent = get(client, account, sid)
    assert sent["updated_at"] > session["updated_at"]
    closed = client.patch(path, headers=headers, json={"status": status}).json()
    assert closed["status"] == status and closed["ended_at"]
    assert closed["updated_at"] > sent["updated_at"]
    assert client.get(path + "/messages", headers=headers).json()["items"] == old_messages
    assert get(client, account, sid) == closed  # GET never resumes/touches activity.
    assert client.post(path + "/messages", headers=headers, json={"content": "blocked"}).status_code == 409
    renamed = client.patch(path + "/title", headers=headers, json={"title": "Đổi tên khi đóng"}).json()
    assert renamed["status"] == status and renamed["ended_at"] == closed["ended_at"]
    resumed = client.post(path + "/resume", headers=headers)
    assert resumed.status_code == 200
    resumed = resumed.json()
    assert resumed["id"] == sid and resumed["status"] == "active" and resumed["ended_at"] is None
    assert resumed["started_at"] == session["started_at"] and resumed["title"] == renamed["title"]
    assert resumed["updated_at"] > renamed["updated_at"]
    assert client.post(path + "/resume", headers=headers).json() == resumed
    new_messages = client.post(path + "/messages", headers=headers, json={"content": "Tiếp tục phiên cũ"}).json()["messages"]
    with TestClient(app) as reloaded:
        login = reloaded.post("/api/v1/auth/login", json={"email": account["student"]["email"], "password": "Abcde012345!"}).json()
        history = reloaded.get(path + "/messages", headers={"Authorization": "Bearer " + login["access_token"]}).json()
        assert history["items"] == old_messages + new_messages
    with psycopg.connect(test_database) as conn:
        assert conn.execute("SELECT * FROM chat_messages WHERE id = ANY(%s::uuid[]) ORDER BY id", ([m["id"] for m in old_messages],)).fetchall() == before
    assert client.patch(path, headers=headers, json={"status": status}).status_code == 200


def test_activity_order_ties_and_pagination(client, account, test_database):
    sessions = [create(client, account, title=f"Phiên {i}") for i in range(6)]
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE learning_sessions SET updated_at='2026-01-01T00:00:00Z'")
    def all_ids():
        seen, cursor = [], None
        while True:
            params = {"limit": 2, **({"cursor": cursor} if cursor else {})}
            result = client.get(ROOT, headers=account["headers"], params=params)
            assert result.status_code == 200, result.text
            page = result.json()
            seen.extend(row["id"] for row in page["items"])
            cursor = page["next_cursor"]
            if not cursor:
                return seen
    assert all_ids() == sorted([s["id"] for s in sessions], reverse=True)
    sid = all_ids()[-1]
    client.post(f"{ROOT}/{sid}/messages", headers=account["headers"], json={"content": "Hoạt động mới"})
    seen = all_ids()
    assert seen[0] == sid
    assert len(seen) == len(set(seen)) == 6


@pytest.mark.parametrize("change", ["message", "rename", "close", "resume", "create"])
def test_changed_list_requires_restart_without_silent_omissions(client, account, change):
    sessions = [create(client, account, title=f"Phiên {i}") for i in range(5)]
    sid, headers = sessions[0]["id"], account["headers"]  # Not on first page.
    if change == "resume":
        client.patch(f"{ROOT}/{sid}", headers=headers, json={"status": "abandoned"})
    first = client.get(ROOT, headers=headers, params={"limit": 2}).json()
    if change == "message":
        client.post(f"{ROOT}/{sid}/messages", headers=headers, json={"content": "new"})
    elif change == "rename":
        client.patch(f"{ROOT}/{sid}/title", headers=headers, json={"title": "renamed"})
    elif change == "close":
        client.patch(f"{ROOT}/{sid}", headers=headers, json={"status": "completed"})
    elif change == "resume":
        client.post(f"{ROOT}/{sid}/resume", headers=headers)
    else:
        sid = create(client, account)["id"]
    stale = client.get(ROOT, headers=headers, params={"cursor": first["next_cursor"]})
    assert stale.status_code == 409 and stale.json()["detail"]["code"] == "session_list_changed"
    fresh = client.get(ROOT, headers=headers).json()["items"]
    assert fresh[0]["id"] == sid
    assert len({s["id"] for s in fresh}) == len(fresh) == (6 if change == "create" else 5)


def test_cross_account_and_expired_token_cannot_rename_resume_or_page(client, account):
    sessions = [create(client, account) for _ in range(3)]
    sid = sessions[0]["id"]
    first = client.get(ROOT, headers=account["headers"], params={"limit": 1}).json()
    client.post("/api/v1/auth/register", json={"name": "B", "email": "b@example.com", "password": "Password123!"})
    token = client.post("/api/v1/auth/login", json={"email": "b@example.com", "password": "Password123!"}).json()["access_token"]
    foreign = {"Authorization": "Bearer " + token}
    for method, path, body in [("GET", f"/{sid}", None), ("GET", f"/{sid}/messages", None),
                               ("PATCH", f"/{sid}/title", {"title": "Attack"}),
                               ("POST", f"/{sid}/resume", None), ("PATCH", f"/{sid}", {"status": "completed"}),
                               ("POST", f"/{sid}/messages", {"content": "Attack"})]:
        response = client.request(method, ROOT + path, headers=foreign, json=body)
        assert response.status_code == 404 and "Attack" not in response.text
    assert client.get(ROOT, headers=foreign).json()["items"] == []
    assert client.get(ROOT, headers=foreign, params={"cursor": first["next_cursor"]}).status_code == 422
    for cursor in ("bad!", encode_cursor(datetime.now(timezone.utc), uuid4())):
        assert client.get(ROOT, headers=account["headers"], params={"cursor": cursor}).status_code == 422
    now = datetime.now(timezone.utc)
    expired = jwt.encode({"sub": account["student"]["id"], "iat": now - timedelta(hours=1),
                          "exp": now - timedelta(seconds=1), "iss": ISSUER, "aud": AUDIENCE, "type": "access"},
                         get_settings().jwt_secret, algorithm="HS256")
    for headers in ({}, {"Authorization": "Bearer " + expired}):
        for method, path, body in [("PATCH", "/title", {"title": "Attack"}), ("POST", "/resume", None)]:
            result = client.request(method, f"{ROOT}/{sid}{path}", headers=headers, json=body)
            assert result.status_code == 401 and result.headers["Cache-Control"] == "no-store"
    assert get(client, account, sid) == sessions[0]


def test_failed_message_rolls_back_activity_too(client, account, monkeypatch, test_database):
    session = create(client, account)
    insert = session_service._insert_message
    def fail_after_user(cursor, session_id, role, content, when, demo):
        if role == "assistant":
            raise psycopg.OperationalError("private DSN diagnostics")
        return insert(cursor, session_id, role, content, when, demo)
    monkeypatch.setattr(session_service, "_insert_message", fail_after_user)
    result = client.post(f"{ROOT}/{session['id']}/messages", headers=account["headers"], json={"content": "rollback"})
    assert result.status_code == 503 and "private" not in result.text
    assert get(client, account, session["id"]) == session
    with psycopg.connect(test_database) as conn:
        assert conn.execute("SELECT count(*) FROM chat_messages").fetchone()[0] == 0


def test_demo_off_updates_activity(client, account, monkeypatch):
    monkeypatch.setenv("DEMO_REPLIES", "false")
    get_settings.cache_clear()
    session = create(client, account)
    result = client.post(f"{ROOT}/{session['id']}/messages", headers=account["headers"], json={"content": "Just user"}).json()
    assert result["reply_mode"] == "none" and len(result["messages"]) == 1
    assert get(client, account, session["id"])["updated_at"] > session["updated_at"]


def test_migration_preserves_legacy_rows_backfills_and_is_repeatable(legacy_database):
    with psycopg.connect(legacy_database, autocommit=True) as conn:
        student = conn.execute("INSERT INTO students(login_code,nickname,pin_hash,recovery_code_hash) VALUES('legacy','An','old-hash','old-recovery') RETURNING id").fetchone()[0]
        ids = []
        for status, ended in (("active", None), ("completed", "2024-02-01Z"), ("abandoned", "2024-03-01Z")):
            ids.append(conn.execute("INSERT INTO learning_sessions(student_id,mode,status,started_at,ended_at,context_summary) VALUES(%s,'free_chat',%s,'2024-01-01Z',%s,'legacy context') RETURNING id", (student, status, ended)).fetchone()[0])
        for role in ("student", "assistant", "system"):
            conn.execute("INSERT INTO chat_messages(session_id,role,content,created_at,metadata) VALUES(%s,%s,%s,'2024-02-15Z','{\"keep\":true}')", (ids[1], role, "Old " + role))
        students = conn.execute("SELECT * FROM students ORDER BY id").fetchall()
        sessions = conn.execute("SELECT * FROM learning_sessions ORDER BY id").fetchall()
        messages = conn.execute("SELECT * FROM chat_messages ORDER BY id").fetchall()
        conn.execute(MIGRATION.read_text(encoding="utf-8"))
        upgraded = conn.execute("SELECT * FROM learning_sessions ORDER BY id").fetchall()
        assert [row[:-2] for row in upgraded] == sessions
        assert conn.execute("SELECT * FROM students ORDER BY id").fetchall() == students
        assert conn.execute("SELECT * FROM chat_messages ORDER BY id").fetchall() == messages
        for sid, expected in zip(ids, ("2024-01-01T00:00:00+00:00", "2024-02-15T00:00:00+00:00", "2024-03-01T00:00:00+00:00")):
            assert conn.execute("SELECT title,updated_at FROM learning_sessions WHERE id=%s", (sid,)).fetchone() == ("Cuộc trò chuyện mới", datetime.fromisoformat(expected))
        conn.execute(MIGRATION.read_text(encoding="utf-8"))
        assert conn.execute("SELECT * FROM learning_sessions ORDER BY id").fetchall() == upgraded
        # Old app inserts omit the new columns and still work after app rollback.
        sid = conn.execute("INSERT INTO learning_sessions(student_id,mode) VALUES(%s,'free_chat') RETURNING id", (student,)).fetchone()[0]
        before = conn.execute("SELECT updated_at FROM learning_sessions WHERE id=%s", (sid,)).fetchone()[0]
        conn.execute("INSERT INTO chat_messages(session_id,role,content) VALUES(%s,'student','legacy app message')", (sid,))
        assert conn.execute("SELECT updated_at FROM learning_sessions WHERE id=%s", (sid,)).fetchone()[0] > before


def test_migration_incompatible_column_rolls_back(legacy_database):
    with psycopg.connect(legacy_database, autocommit=True) as conn:
        conn.execute("ALTER TABLE learning_sessions ADD COLUMN title INTEGER")
        with pytest.raises(psycopg.errors.RaiseException, match="incompatible"):
            conn.execute(MIGRATION.read_text(encoding="utf-8"))
        conn.execute("ROLLBACK")
        assert conn.execute("SELECT count(*) FROM information_schema.columns WHERE table_schema='public' AND table_name='learning_sessions' AND column_name='updated_at'").fetchone()[0] == 0
