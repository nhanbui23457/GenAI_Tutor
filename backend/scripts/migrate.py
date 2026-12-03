"""Plan or apply ordered SQL migrations with checksums and an explicit legacy baseline.

Default is read-only. Mutations require --apply, and non-loopback databases also
require --allow-remote. Existing databases without history require a reviewed
--baseline-through value; this script never guesses which files already ran.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

import psycopg

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
MIGRATIONS = BACKEND / 'db' / 'migrations'
SEED = BACKEND / 'db' / 'seeds' / '001_vertical_slice.sql'
HISTORY = 'public.schema_migrations'
LOCK_ID = 8202608


def files() -> list[Path]:
    result = sorted(MIGRATIONS.glob('[0-9][0-9][0-9]_*.sql'))
    numbers = [int(path.name[:3]) for path in result]
    if numbers != list(range(1, len(result) + 1)):
        raise RuntimeError('Migration numbers must be continuous, starting at 001')
    return result


def digest(path: Path) -> str:
    # Git can check out the same SQL with CRLF on Windows and LF on Linux.
    # Hash canonical LF bytes so migration history survives that checkout change.
    return sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def sql_body(path: Path) -> str:
    text = path.read_text(encoding='utf-8').strip()
    # All checked-in migrations have one outer transaction. Remove only its
    # boundary so the migration and its history entry commit atomically.
    text, opening = re.subn(r'(?m)^BEGIN;\s*\n', '', text, count=1)
    text, closing = re.subn(r'(?m)^COMMIT;\s*$', '', text, count=1)
    if opening != 1 or closing != 1 or re.search(r'(?m)^\s*(BEGIN|COMMIT|ROLLBACK);', text):
        raise RuntimeError(f'Unexpected transaction statements in {path.name}')
    return text


def existing(conn) -> dict[str, str] | None:
    if conn.execute("SELECT to_regclass(%s)", (HISTORY,)).fetchone()[0] is None:
        return None
    return dict(conn.execute(f'SELECT filename,sha256 FROM {HISTORY}').fetchall())


def has_project_schema(conn) -> bool:
    return conn.execute("SELECT to_regclass('public.lessons') IS NOT NULL").fetchone()[0]


def check_baseline(conn, through: int) -> None:
    if through != 4:
        raise RuntimeError('Only the reviewed legacy baseline through 004 is supported')
    # This is a guard, not proof. The operator must review the read-only diff.
    required = ['lessons', 'students', 'learning_sessions', 'chat_messages', 'exercises']
    if any(conn.execute('SELECT to_regclass(%s)', (f'public.{name}',)).fetchone()[0] is None
           for name in required):
        raise RuntimeError('Existing schema is missing a core table; baseline refused')
    if through >= 4 and not conn.execute("SELECT EXISTS(SELECT 1 FROM information_schema.columns "
        "WHERE table_schema='public' AND table_name='students' AND column_name='account_role')").fetchone()[0]:
        raise RuntimeError('004 account role column is missing; baseline refused')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='Apply pending changes; default is a read-only plan')
    parser.add_argument('--allow-remote', action='store_true', help='Also allow a non-loopback PostgreSQL host')
    parser.add_argument('--baseline-through', type=int, metavar='N', help='Record 001..N as already applied on a reviewed legacy DB')
    args = parser.parse_args()
    from app.core.config import get_settings
    dsn = get_settings().database_url
    if not dsn:
        parser.error('DATABASE_URL is required')
    host = urlsplit(dsn).hostname
    if args.apply and host not in {'localhost', '127.0.0.1', '::1'} and not args.allow_remote:
        parser.error('Remote mutation requires --allow-remote and prior owner approval')
    if args.baseline_through and not args.apply:
        parser.error('--baseline-through requires --apply')
    migration_files = files()
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        if args.apply:
            conn.execute('SELECT pg_advisory_lock(%s)', (LOCK_ID,))
            conn.commit()
        try:
            history = existing(conn)
            project_exists = has_project_schema(conn)
            if history is None and project_exists and args.apply and args.baseline_through is None:
                raise RuntimeError('Existing schema has no migration history. Review it and set --baseline-through explicitly.')
            if args.baseline_through is not None:
                if history is not None and history:
                    raise RuntimeError('Cannot baseline a database that already has migration history')
                check_baseline(conn, args.baseline_through)
            if args.apply:
                conn.execute(f'''CREATE TABLE IF NOT EXISTS {HISTORY} (
                    filename text PRIMARY KEY, sha256 text NOT NULL,
                    applied_at timestamptz NOT NULL DEFAULT clock_timestamp())''')
                conn.commit()
                if args.baseline_through is not None:
                    with conn.transaction():
                        for path in migration_files[:args.baseline_through]:
                            conn.execute(f'INSERT INTO {HISTORY}(filename,sha256) VALUES (%s,%s)',
                                         (path.name, digest(path)))
                    print(f'Recorded reviewed baseline through {args.baseline_through:03d}')
                history = existing(conn)
            if history is None:
                print('No migration history. Existing schema:', 'yes' if project_exists else 'no')
                history = {}
            for path in migration_files:
                checksum = digest(path)
                if path.name in history:
                    if history[path.name] != checksum:
                        raise RuntimeError(f'Applied migration changed on disk: {path.name}')
                    print('APPLIED', path.name)
                    continue
                print('PENDING', path.name)
                if not args.apply:
                    continue
                with conn.transaction():
                    conn.execute(sql_body(path), prepare=False)
                    if path.name.startswith('001_') and not project_exists:
                        conn.execute(sql_body(SEED), prepare=False)
                    conn.execute(f'INSERT INTO {HISTORY}(filename,sha256) VALUES (%s,%s)',
                                 (path.name, checksum))
                print('DONE', path.name)
        finally:
            if args.apply:
                conn.execute('SELECT pg_advisory_unlock(%s)', (LOCK_ID,))
                conn.commit()


if __name__ == '__main__':
    main()
