from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402


MIGRATION_FILE = BACKEND_DIR / "db" / "migrations" / "001_initial_schema.sql"
SEED_FILE = BACKEND_DIR / "db" / "seeds" / "001_vertical_slice.sql"


def execute_sql_file(connection: psycopg.Connection, path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(f"SQL file not found: {path}")

    sql = path.read_text(encoding="utf-8")
    if not sql.strip():
        raise ValueError(f"SQL file is empty: {path}")

    # The migration/seed files manage their own BEGIN/COMMIT blocks.
    connection.execute(sql, prepare=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize GenAI Tutor PostgreSQL database")
    parser.add_argument(
        "--skip-seed",
        action="store_true",
        help="Run only the schema migration and do not load the vertical-slice seed.",
    )
    args = parser.parse_args()

    settings = get_settings()
    if not settings.database_configured:
        raise SystemExit("DATABASE_URL is not configured. Copy .env.example to .env first.")

    # autocommit=True is intentional because each SQL file contains explicit
    # transaction control (BEGIN/COMMIT).
    with psycopg.connect(settings.database_url, autocommit=True, connect_timeout=10) as connection:
        print(f"Running migration: {MIGRATION_FILE.name}")
        execute_sql_file(connection, MIGRATION_FILE)
        print("Migration completed.")

        if not args.skip_seed:
            print(f"Running seed: {SEED_FILE.name}")
            execute_sql_file(connection, SEED_FILE)
            print("Seed completed.")

    print("Database initialization completed successfully.")


if __name__ == "__main__":
    main()
