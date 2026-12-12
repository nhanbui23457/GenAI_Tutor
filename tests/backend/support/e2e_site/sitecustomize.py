"""Nạp tự động khi uvicorn của E2E khởi động (thư mục này được thêm vào PYTHONPATH).

Chỉ dùng cho backend chạy trên PGlite trong test: tắt prepared statement của psycopg và
cho phép kết nối lồng nhau (xem tests/backend/support/pglite_compat.py). Không ảnh hưởng backend chạy bình thường.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pglite_compat import allow_nested_connections, disable_prepared_statements  # noqa: E402

disable_prepared_statements()
allow_nested_connections()
