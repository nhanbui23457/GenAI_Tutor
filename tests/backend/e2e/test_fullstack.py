"""E2E thật: trình duyệt → Vite (frontend) → FastAPI (uvicorn) → PostgreSQL (PGlite, đủ migration).

Không giả lập API. Mọi tiến trình chạy trên 127.0.0.1 với cổng tạm và tự tắt sau test.
Không đọc backend/.env cho DB, không kết nối Supabase, không gọi LLM (TUTOR_PROVIDER=fake).

Kịch bản trình duyệt: tests/backend/e2e/fullstack.mjs (in ra "PASS <id>"/"FAIL <id>").
Sau khi trình duyệt chạy xong, test này kiểm tra lại dữ liệu đã thật sự được lưu trong DB.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

import pytest

from support.fixtures import BACKEND, HERE, ROOT, PASSWORD, Sql, free_port, node_binary, start_pglite, stop_process

FRONTEND = ROOT / "frontend"
SCRIPT = HERE / "e2e" / "fullstack.mjs"
CHECKS = ["E2E-BE-01", "E2E-BE-02", "E2E-BE-03", "E2E-BE-04", "E2E-BE-05", "E2E-BE-06",
          "E2E-BE-07", "E2E-BE-11", "E2E-BE-08", "E2E-BE-09", "E2E-BE-10"]


def call(api, method, path, token=None, body=None):
    request = urllib.request.Request(f"{api}/api/v1{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read() or b"null")


def build_practice_lesson(api, token, db):
    """Admin (qua API thật) tạo bài mới có đủ 8 câu luyện tập đã duyệt: 3 nhận biết, 3 thông hiểu, 2 vận dụng."""
    from api.test_admin import exercise_body
    edition = next(t["textbook_edition_id"] for t in call(api, "GET", "/admin/topics", token)
                   if t["grade_level"] == 3 and t["series_code"] == "CD")
    topic = call(api, "POST", "/admin/topics", token, {"textbook_edition_id": edition, "code": "ZE2E", "title": "Luyện tập E2E"})
    lesson = call(api, "POST", "/admin/lessons", token,
                  {"curriculum_topic_id": topic["id"], "code": "ZE2E-B1", "title": "Bài luyện tập E2E"})
    unit = str(db.value("SELECT id FROM public.knowledge_units WHERE code='G3_A_04'"))
    for level, count in (("recognition", 3), ("understanding", 3), ("application", 2)):
        for index in range(count):
            body = {**exercise_body(lesson["id"], unit), "cognitive_level": level,
                    "prompt_text": f"Câu {level} {index + 1}: Bộ phận nào dùng để gõ chữ?"}
            exercise = call(api, "POST", "/admin/exercises", token, body)
            call(api, "PUT", f"/admin/exercises/{exercise['id']}/hints", token,
                 {"hints": ["Nhìn vào các phím.", "Thiết bị có chữ cái.", "Đó là bàn phím."]})
            call(api, "PATCH", f"/admin/exercises/{exercise['id']}", token, {"review_status": "approved"})
    return lesson["id"]


def wait_http(url, process, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            pytest.fail(f"Tiến trình dừng sớm khi chờ {url}")
        try:
            with urllib.request.urlopen(url, timeout=3) as response:
                if response.status < 500:
                    return
        except OSError:
            time.sleep(0.3)
    pytest.fail(f"Quá thời gian chờ {url}")


@pytest.fixture(scope="module")
def e2e_database():
    """DB riêng cho E2E: không lẫn dữ liệu do các test API tạo (chủ đề thử nghiệm, câu hỏi admin...)."""
    process, dsn = start_pglite()
    try:
        yield dsn
    finally:
        stop_process(process)


@pytest.fixture(scope="module")
def stack(e2e_database, tmp_path_factory):
    database = e2e_database
    if not (FRONTEND / "node_modules" / "vite").exists():
        pytest.fail("Thiếu dependency frontend. Chạy: npm ci --prefix frontend")
    api_port, web_port = free_port(), free_port()
    logs = tmp_path_factory.mktemp("e2e") / "servers.log"
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    env = os.environ.copy()
    env.update({
        "PYTHON_DOTENV_DISABLED": "1", "DATABASE_URL": database, "APP_ENV": "test",
        "JWT_SECRET": os.environ["JWT_SECRET"], "DEMO_REPLIES": "true", "WEEK6_API_ENABLED": "true",
        "TUTOR_PROVIDER": "fake", "EMBEDDING_PROVIDER": "none", "FREE_CHAT_GENERAL_AI_ENABLED": "false",
        "CORS_ORIGINS": f"http://127.0.0.1:{web_port}",
        "PYTHONPATH": os.pathsep.join([str(BACKEND), str(HERE / "support" / "e2e_site")]),
        # Vite: biến môi trường của tiến trình được ưu tiên hơn frontend/.env.
        "VITE_API_URL": "/api/v1", "API_PROXY_TARGET": f"http://127.0.0.1:{api_port}",
    })
    processes = []
    with logs.open("w", encoding="utf-8") as log:
        try:
            api = subprocess.Popen([sys.executable, "-B", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                                    "--port", str(api_port)], cwd=BACKEND, env=env, stdout=log, stderr=log,
                                   creationflags=flags)
            processes.append(api)
            wait_http(f"http://127.0.0.1:{api_port}/health/db", api)
            vite = subprocess.Popen([node_binary(), str(FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"),
                                     "--host", "127.0.0.1", "--port", str(web_port), "--strictPort"],
                                    cwd=FRONTEND, env=env, stdout=log, stderr=log, creationflags=flags)
            processes.append(vite)
            wait_http(f"http://127.0.0.1:{web_port}/", vite)
            yield {"web": f"http://127.0.0.1:{web_port}", "api": f"http://127.0.0.1:{api_port}",
                   "env": env, "log": logs}
        finally:
            for process in reversed(processes):
                stop_process(process)


@pytest.fixture(scope="module")
def run(stack, e2e_database):
    database = e2e_database
    db = Sql(database)
    lesson = db.value("SELECT id FROM public.lessons WHERE code='F1-B1'")
    # Admin không đăng ký được qua giao diện: tạo qua API thật rồi nâng quyền trong DB test.
    admin_email = f"admin-e2e-{os.urandom(4).hex()}@example.com"
    request = urllib.request.Request(f"{stack['api']}/api/v1/auth/register", method="POST",
        data=json.dumps({"name": "Cô Quản Trị", "email": admin_email, "password": PASSWORD}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        assert response.status == 201
    db.execute("UPDATE public.students SET account_role='admin' WHERE login_code=%s", (admin_email,))
    admin_token = call(stack["api"], "POST", "/auth/login", body={"email": admin_email, "password": PASSWORD})["access_token"]
    practice_lesson = build_practice_lesson(stack["api"], admin_token, db)
    env = {**stack["env"], "E2E_FRONTEND_URL": stack["web"], "E2E_API_URL": stack["api"],
           "E2E_PASSWORD": PASSWORD, "E2E_WORKBOOK_LESSON_ID": str(lesson),
           "E2E_ADMIN_EMAIL": admin_email, "E2E_ADMIN_PASSWORD": PASSWORD,
           "E2E_PRACTICE_LESSON_ID": str(practice_lesson)}
    result = subprocess.run([node_binary(), str(SCRIPT)], env=env, capture_output=True, text=True,
                            encoding="utf-8", timeout=600)
    print(result.stdout)
    print(result.stderr)
    lines = [line for line in result.stdout.splitlines() if line.startswith(("PASS ", "FAIL "))]
    summary = next((json.loads(line[8:]) for line in result.stdout.splitlines() if line.startswith("SUMMARY ")), {})
    return {"lines": lines, "summary": summary, "db": db, "stdout": result.stdout + result.stderr}


@pytest.mark.parametrize("check", CHECKS)
def test_browser_check(run, check):
    line = next((line for line in run["lines"] if line.split()[1] == check), None)
    assert line is not None, f"{check} không chạy.\n{run['stdout'][-3000:]}"
    assert line.startswith("PASS"), line


def test_e2e_data_was_saved_in_database(run):
    """Đối chiếu DB sau khi trình duyệt chạy: dữ liệu đi hết đường FE → BE → DB."""
    db, summary = run["db"], run["summary"]
    assert summary, "Kịch bản không in SUMMARY"
    student = summary["student_email"]
    row = db.one("SELECT s.id, s.nickname, p.grade_level, p.school FROM public.students s "
                 "LEFT JOIN public.student_profiles p ON p.student_id=s.id WHERE s.login_code=%s", (student,))
    assert row is not None, "Đăng ký qua giao diện nhưng DB không có học sinh"
    student_id, name, grade, _school = row
    assert name == summary["student_name"]
    assert grade == 3
    # Tí Bot: tin nhắn của em đã được lưu.
    saved = db.value("SELECT count(*) FROM public.chat_messages m JOIN public.learning_sessions s ON s.id=m.session_id "
                     "WHERE s.student_id=%s AND m.role='student' AND m.content=%s", (student_id, summary["chat_question"]))
    assert saved == 1, db.all("SELECT s.id, s.mode, m.role, left(m.content, 60) FROM public.learning_sessions s "
                              "LEFT JOIN public.chat_messages m ON m.session_id=s.id WHERE s.student_id=%s "
                              "ORDER BY s.started_at, m.created_at", (student_id,))
    # Vở bài tập: 3 câu tự luận F1-B1 đã lưu bài làm.
    answered = db.value("SELECT count(*) FROM public.workbook_progress WHERE student_id=%s "
                        "AND (state->>'attempts')::int > 0", (student_id,))
    assert answered == 3
    # Luyện tập với Tí Bot: 8 câu đã làm xong, 9 lần trả lời (câu 1 sai một lần).
    attempts = db.one("SELECT count(DISTINCT se.id), count(a.id) FROM public.session_exercises se "
                      "JOIN public.learning_sessions s ON s.id=se.session_id "
                      "LEFT JOIN public.attempts a ON a.session_exercise_id=se.id "
                      "WHERE s.student_id=%s AND s.mode='practice'", (student_id,))
    assert attempts == (8, 9), attempts
    # Admin khóa tài khoản qua giao diện.
    assert db.value("SELECT is_active FROM public.students WHERE login_code=%s", (summary["locked_email"],)) is False
