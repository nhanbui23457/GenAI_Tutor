"""Fixture và hàm dùng chung cho bộ test backend mới (tests/backend/api, tests/backend/e2e).

Được nạp qua api/conftest.py và e2e/conftest.py (không đặt conftest ở tests/backend để
không lẫn vào bộ legacy).

- DB: PostgreSQL trong RAM (PGlite) nạp đủ backend/db/migrations + seed, giống schema thật.
- Không đọc backend/.env, không dùng DATABASE_URL sẵn có, không kết nối Supabase/LLM.
- Bộ cũ nằm ở tests/backend/modules và có conftest riêng.
"""
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"
HERE = Path(__file__).resolve().parents[1]  # tests/backend

# Đặt TRƯỚC khi import app: router được bật/tắt lúc import theo biến môi trường.
os.environ.update({
    "PYTHON_DOTENV_DISABLED": "1",
    "DATABASE_URL": "",
    "APP_ENV": "test",
    "JWT_SECRET": secrets.token_urlsafe(48),
    "DEMO_REPLIES": "true",
    "WEEK6_API_ENABLED": "true",
    "TUTOR_PROVIDER": "fake",
    "EMBEDDING_PROVIDER": "none",
    "FREE_CHAT_GENERAL_AI_ENABLED": "false",
    # Ảnh admin tải lên ghi vào thư mục tạm, không ghi vào repo.
    "CURRICULUM_MEDIA_DIR": tempfile.mkdtemp(prefix="genai-test-media-"),
})
sys.path.insert(0, str(BACKEND))

import psycopg  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from support.pglite_compat import allow_nested_connections, disable_prepared_statements  # noqa: E402

disable_prepared_statements()
allow_nested_connections()

PASSWORD = "Abcde012345!"
API = "/api/v1"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def node_binary() -> str:
    node = os.environ.get("TEST_NODE") or shutil.which("node")
    if not node:
        pytest.fail("Cần Node.js (hoặc đặt TEST_NODE) để chạy PGlite; test không được tự bỏ qua.")
    return node


def start_pglite():
    """Bật PGlite trên một cổng loopback tạm. Trả về (process, dsn)."""
    if not (HERE / "node_modules" / "@electric-sql" / "pglite").exists():
        pytest.fail("Thiếu PGlite. Chạy: pnpm --dir tests/backend install --frozen-lockfile")
    port = free_port()
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    process = subprocess.Popen([node_binary(), str(HERE / "support" / "pglite_server.mjs"), str(port)],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=flags)
    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/postgres?sslmode=disable"
    deadline = time.monotonic() + 180
    last = ""
    while time.monotonic() < deadline:
        if process.poll() is not None:
            stop_process(process)
            pytest.fail("PGlite không khởi động được: " + process.stderr.read().decode(errors="replace"))
        try:
            with psycopg.connect(dsn, connect_timeout=3) as conn:
                conn.execute("SELECT 1 FROM public.schema_migrations LIMIT 1")
            return process, dsn
        except psycopg.Error as exc:
            last = str(exc)
            time.sleep(0.2)
    stop_process(process)
    pytest.fail("PGlite khởi động quá lâu: " + last)


def stop_process(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
    for stream in (process.stdout, process.stderr):
        if stream:
            stream.close()


@pytest.fixture(scope="session")
def database():
    """Một DB cho cả phiên test. Mỗi test tự tạo dữ liệu với email/mã ngẫu nhiên nên không đụng nhau."""
    process, dsn = start_pglite()
    os.environ["DATABASE_URL"] = dsn
    get_settings.cache_clear()
    try:
        yield dsn
    finally:
        stop_process(process)


@pytest.fixture(scope="session")
def app(database):
    from app.main import app as fastapi_app
    return fastapi_app


@pytest.fixture
def client(app):
    # Mọi request trong TestClient cùng một "IP"; xóa bộ đếm giới hạn tốc độ giữa các test.
    from app.core.operations import rate_limiter
    rate_limiter.clear()
    with TestClient(app) as test_client:
        yield test_client


class Sql:
    """Chạy SQL thẳng vào DB test để chuẩn bị dữ liệu hoặc kiểm tra kết quả đã lưu.

    PGlite chỉ phục vụ MỘT kết nối mỗi lúc, nên mỗi lệnh mở rồi đóng kết nối ngay;
    giữ kết nối lâu sẽ làm API chờ tới timeout và trả 503.
    """

    def __init__(self, dsn: str):
        self.dsn = dsn

    def execute(self, query: str, params=()) -> None:
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute(query, params)

    def all(self, query: str, params=()) -> list[tuple]:
        with psycopg.connect(self.dsn) as conn:
            return conn.execute(query, params).fetchall()

    def one(self, query: str, params=()):
        rows = self.all(query, params)
        return rows[0] if rows else None

    def value(self, query: str, params=()):
        row = self.one(query, params)
        return row[0] if row else None


@pytest.fixture
def db(database) -> Sql:
    return Sql(database)


def unique_email(prefix: str = "hs") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}@example.com"


class Account(dict):
    @property
    def headers(self) -> dict:
        return {"Authorization": "Bearer " + self["access_token"]}

    @property
    def id(self) -> str:
        return self["student"]["id"]


def register(client, name="Nguyễn Văn An", email=None, password=PASSWORD):
    return client.post(f"{API}/auth/register", json={"name": name, "email": email or unique_email(),
                                                     "password": password})


def login(client, email, password=PASSWORD):
    return client.post(f"{API}/auth/login", json={"email": email, "password": password})


def make_account(client, db=None, role="student", name="Nguyễn Văn An") -> Account:
    email = unique_email(role)
    response = register(client, name=name, email=email)
    assert response.status_code == 201, response.text
    if role != "student":
        db.execute("UPDATE public.students SET account_role=%s WHERE login_code=%s", (role, email))
    response = login(client, email)
    assert response.status_code == 200, response.text
    return Account({**response.json(), "email": email})


@pytest.fixture
def student(client):
    return make_account(client)


@pytest.fixture
def other_student(client):
    return make_account(client, name="Trần Thị Bình")


@pytest.fixture
def admin(client, db):
    return make_account(client, db, role="admin", name="Quản trị viên")


# Số bài của từng bộ sách trong danh mục SGK đã duyệt.
BOOKS = [(3, "CD", 33), (3, "CTST", 16), (3, "KNTT", 16), (4, "CD", 33), (5, "CD", 33)]


@pytest.fixture(scope="session")
def all_books(database):
    """Seed chỉ có lớp 3 Cánh Diều. Giáo trình chỉ hiện bài có trong DB, nên tạo đủ bài của 5 bộ sách
    theo danh mục SGK đã duyệt (như dữ liệu thật trên Supabase)."""
    from app.services.textbook_catalog import textbook
    db = Sql(database)
    for grade, series, _ in BOOKS:
        series_id = db.value("INSERT INTO public.book_series(code, name) VALUES (%s, %s) "
                             "ON CONFLICT (code) DO UPDATE SET code=EXCLUDED.code RETURNING id", (series, series))
        edition = db.value("SELECT id FROM public.textbook_editions WHERE book_series_id=%s AND grade_level=%s",
                           (series_id, grade)) or db.value(
            "INSERT INTO public.textbook_editions(book_series_id, grade_level, title) VALUES (%s, %s, %s) RETURNING id",
            (series_id, grade, f"Tin học {grade} {series}"))
        for order, lesson in enumerate(textbook(grade, series)["lessons"]):
            topic = db.value("INSERT INTO public.curriculum_topics(textbook_edition_id, code, title) VALUES (%s, %s, %s) "
                             "ON CONFLICT (textbook_edition_id, code) DO UPDATE SET code=EXCLUDED.code RETURNING id",
                             (edition, lesson["topic_code"] or "CHUNG",
                              lesson.get("topic_title") or lesson["topic_code"] or "Chung"))
            exists = db.value("SELECT 1 FROM public.lessons l JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id "
                              "WHERE t.textbook_edition_id=%s AND l.code=%s", (edition, lesson["lesson_code"]))
            if not exists:
                db.execute("INSERT INTO public.lessons(curriculum_topic_id, code, title, sort_order) VALUES (%s, %s, %s, %s)",
                           (topic, lesson["lesson_code"], lesson["title"], order))
