"""Tương thích PGlite cho psycopg (CHỈ dùng trong test).

PGlite là một phiên PostgreSQL duy nhất; mọi kết nối qua socket dùng chung phiên đó.
psycopg tự PREPARE câu lệnh sau vài lần chạy (prepare_threshold=5) với tên cố định
(_pg3_0, _pg3_1...). Kết nối sau lại PREPARE cùng tên → "prepared statement already exists"
→ backend trả 503. Trên PostgreSQL/Supabase thật không có vấn đề này.

Tắt auto-prepare cho mọi kết nối mở trong tiến trình test. Không sửa code backend.
"""
import psycopg

_patched = False


def disable_prepared_statements() -> None:
    global _patched
    if _patched:
        return
    original = psycopg.Connection.connect.__func__

    def connect(cls, *args, **kwargs):
        kwargs.setdefault("prepare_threshold", None)
        return original(cls, *args, **kwargs)

    psycopg.Connection.connect = classmethod(connect)
    # psycopg.connect là alias gán lúc import, phải thay riêng.
    psycopg.connect = psycopg.Connection.connect
    _patched = True


_nested_patched = False


def allow_nested_connections() -> None:
    """Cho phép backend mở kết nối lồng nhau trong cùng một request (CHỈ trong test).

    Ví dụ tạo phiên luyện tập: postgres_store.initialize giữ một transaction rồi
    database_practice.load mở thêm kết nối thứ hai. Trên PostgreSQL thật, kết nối thứ hai
    không thấy dữ liệu chưa commit nên backend dùng kế hoạch đang chờ (_pending).
    PGlite chỉ có một phiên: kết nối thứ hai phải chờ tới timeout rồi trả 503. Shim này cho
    lời gọi lồng nhau dùng lại kết nối đang mở (không commit hay đóng nó), kết quả tương đương.

    Phải gọi TRƯỚC khi import app.main (các module bind get_connection lúc import).
    """
    global _nested_patched
    if _nested_patched:
        return
    import threading
    from contextlib import contextmanager

    from app.db import client

    original = client.get_connection
    local = threading.local()

    @contextmanager
    def get_connection():
        outer = getattr(local, "connection", None)
        if outer is not None:
            yield outer
            return
        with original() as connection:
            local.connection = connection
            try:
                yield connection
            finally:
                local.connection = None

    client.get_connection = get_connection
    _nested_patched = True
