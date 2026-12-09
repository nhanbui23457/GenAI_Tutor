from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg


# Cho phép chạy trực tiếp: python scripts/apply_sql.py ...
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings


def resolve_sql_path(value: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = BACKEND_DIR / path
    path = path.resolve()

    if path.suffix.lower() != ".sql":
        raise ValueError("Only .sql files are allowed.")
    if not path.exists():
        raise FileNotFoundError(path)

    return path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Execute one SQL migration file against DATABASE_URL."
    )
    parser.add_argument(
        "sql_file",
        help="SQL file path, relative to backend/ or absolute.",
    )
    args = parser.parse_args()

    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured.")

    sql_path = resolve_sql_path(args.sql_file)
    sql = sql_path.read_text(encoding="utf-8")

    print(f"Running SQL: {sql_path.name}")

    with psycopg.connect(settings.database_url, autocommit=True) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql, prepare=False)

    print("SQL completed successfully.")


if __name__ == "__main__":
    main()
