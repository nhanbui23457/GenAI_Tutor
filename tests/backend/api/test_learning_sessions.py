"""Lịch sử trò chuyện (learning-sessions): tạo, gửi tin, phân trang, đổi tên, quyền riêng tư (BE-SS-*)."""
import uuid

from support.fixtures import API

URL = f"{API}/learning-sessions"


def new_session(client, account, **body):
    response = client.post(URL, headers=account.headers, json={"mode": "free_chat", **body})
    assert response.status_code == 201, response.text
    return response.json()


def test_be_ss_01_create_free_chat_session(client, student):
    session = new_session(client, student)
    assert session["mode"] == "free_chat" and session["status"] == "active"
    assert session["title"]


def test_be_ss_02_lesson_mode_requires_lesson(client, student):
    response = client.post(URL, headers=student.headers, json={"mode": "lesson"})
    assert response.status_code == 422


def test_be_ss_03_send_message_saves_question_and_demo_reply(client, db, student):
    session = new_session(client, student)
    response = client.post(f"{URL}/{session['id']}/messages", headers=student.headers,
                           json={"content": "  Chuột dùng để làm gì?  "})
    assert response.status_code == 201, response.text
    messages = response.json()["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[0]["content"] == "Chuột dùng để làm gì?"
    saved = db.value("SELECT count(*) FROM public.chat_messages WHERE session_id=%s", (session["id"],))
    assert saved == 2


def test_be_ss_04_message_validation(client, student):
    session = new_session(client, student)
    for content in ("", "   ", "x" * 4001):
        response = client.post(f"{URL}/{session['id']}/messages", headers=student.headers, json={"content": content})
        assert response.status_code == 422, len(content)


def test_be_ss_05_history_lists_messages_in_order(client, student):
    session = new_session(client, student)
    for text in ("Câu 1", "Câu 2"):
        client.post(f"{URL}/{session['id']}/messages", headers=student.headers, json={"content": text})
    page = client.get(f"{URL}/{session['id']}/messages", headers=student.headers).json()
    users = [m["content"] for m in page["items"] if m["role"] == "user"]
    assert users == ["Câu 1", "Câu 2"]


def test_be_ss_06_session_list_is_paginated(client, student):
    for _ in range(3):
        new_session(client, student)
    first = client.get(f"{URL}?limit=2", headers=student.headers).json()
    assert len(first["items"]) == 2 and first["next_cursor"]
    second = client.get(f"{URL}?limit=2&cursor={first['next_cursor']}", headers=student.headers).json()
    ids = {s["id"] for s in first["items"]} | {s["id"] for s in second["items"]}
    assert len(ids) == len(first["items"]) + len(second["items"])  # không trùng giữa hai trang


def test_be_ss_07_rename_session(client, student):
    session = new_session(client, student)
    response = client.patch(f"{URL}/{session['id']}/title", headers=student.headers, json={"title": "Ôn bài chuột"})
    assert response.status_code == 200, response.text
    assert client.get(f"{URL}/{session['id']}", headers=student.headers).json()["title"] == "Ôn bài chuột"


def test_be_ss_08_end_and_resume_session(client, student):
    session = new_session(client, student)
    ended = client.patch(f"{URL}/{session['id']}", headers=student.headers, json={"status": "completed"})
    assert ended.status_code == 200, ended.text
    assert ended.json()["status"] == "completed"
    resumed = client.post(f"{URL}/{session['id']}/resume", headers=student.headers)
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["status"] == "active"


def test_be_ss_09_other_student_cannot_read_or_write(client, student, other_student):
    session = new_session(client, student)
    client.post(f"{URL}/{session['id']}/messages", headers=student.headers, json={"content": "Bí mật"})
    for method, path, body in (("get", "", None), ("get", "/messages", None),
                               ("post", "/messages", {"content": "chen vao"}),
                               ("patch", "/title", {"title": "Đổi tên"})):
        response = client.request(method.upper(), f"{URL}/{session['id']}{path}",
                                  headers=other_student.headers, json=body)
        assert response.status_code == 404, (method, path)  # không lộ phiên có tồn tại
    assert all(s["id"] != session["id"] for s in
               client.get(URL, headers=other_student.headers).json()["items"])


def test_be_ss_10_unknown_session_is_404(client, student):
    assert client.get(f"{URL}/{uuid.uuid4()}", headers=student.headers).status_code == 404


def test_be_ss_11_legacy_stream_sends_sse_and_saves(client, db, student, other_student):
    """Endpoint cũ (deprecated) vẫn chạy: trả SSE từng đoạn, lưu câu hỏi và câu trả lời."""
    session = new_session(client, student)
    url = f"{URL}/{session['id']}/messages/stream"
    response = client.post(url, headers=student.headers, json={"content": "Xin chào"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = [line[6:] for line in response.text.splitlines() if line.startswith("data: ")]
    assert len(events) > 1 and '"delta"' in events[0]
    assert db.value("SELECT count(*) FROM public.chat_messages WHERE session_id=%s", (session["id"],)) == 2
    assert client.post(url, headers=other_student.headers, json={"content": "chen"}).status_code == 404
