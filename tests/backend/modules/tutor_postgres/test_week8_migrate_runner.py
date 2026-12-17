"""A blank disposable database can be bootstrapped and rerun without drift."""
import os
import importlib.util
from pathlib import Path
import subprocess
import sys

import psycopg

from isolated_pg import postgres


def test_migration_checksums_ignore_checkout_line_endings(tmp_path):
    runner = Path(__file__).resolve().parents[4] / 'backend/scripts/migrate.py'
    spec = importlib.util.spec_from_file_location('migration_runner', runner)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    path = tmp_path / 'example.sql'
    path.write_bytes(b'BEGIN;\nCOMMIT;\n')
    lf_hash = module.digest(path)
    path.write_bytes(b'BEGIN;\r\nCOMMIT;\r\n')
    assert module.digest(path) == lf_hash


def migration_count(root: Path) -> int:
    """Số migration trong repo (thêm migration mới không phải sửa các con số trong test)."""
    return len(list((root / 'backend/db/migrations').glob('[0-9][0-9][0-9]_*.sql')))


def test_migration_runner_bootstraps_and_tracks_hashes():
    root = Path(__file__).resolve().parents[4]
    runner = root / 'backend/scripts/migrate.py'
    total = migration_count(root)
    with postgres(bootstrap=False) as (dsn, _info):
        env = dict(os.environ, PYTHON_DOTENV_DISABLED='1', DATABASE_URL=dsn)
        def run(*args):
            return subprocess.run([sys.executable, str(runner), *args], env=env,
                                  capture_output=True, text=True, timeout=180)
        planned = run()
        assert planned.returncode == 0 and planned.stdout.count('PENDING') == total
        applied = run('--apply')
        assert applied.returncode == 0, applied.stderr
        assert applied.stdout.count('DONE') == total
        again = run('--apply')
        assert again.returncode == 0 and again.stdout.count('APPLIED') == total, again.stderr
        with psycopg.connect(dsn) as conn:
            assert conn.execute('SELECT count(*) FROM schema_migrations').fetchone()[0] == total
            assert conn.execute('SELECT count(*) FROM students').fetchone()[0] == 0
            assert conn.execute('SELECT count(*) FROM lessons').fetchone()[0] == 3
            assert conn.execute("SELECT relrowsecurity FROM pg_class WHERE oid='public.exercises'::regclass").fetchone()[0]
            assert not conn.execute("SELECT has_table_privilege('anon','public.exercises','SELECT')").fetchone()[0]
            assert not conn.execute("SELECT has_table_privilege('authenticated','public.students','SELECT')").fetchone()[0]


def test_legacy_supabase_privileges_require_lockdown_before_005():
    root = Path(__file__).resolve().parents[4]
    migrations = root / 'backend/db/migrations'
    runner = root / 'backend/scripts/migrate.py'
    preflight = root / 'backend/db/preflight/legacy_data_api_lockdown.sql'
    with postgres(bootstrap=False) as (dsn, _info):
        with psycopg.connect(dsn, autocommit=True) as conn:
            for filename in ('001_initial_schema.sql',):
                conn.execute((migrations / filename).read_text(encoding='utf-8'), prepare=False)
            conn.execute((root / 'backend/db/seeds/001_vertical_slice.sql').read_text(encoding='utf-8'), prepare=False)
            for filename in ('002_fix_f1_topic_mapping.sql', '003_session_history.sql',
                             '004_account_roles.sql'):
                conn.execute((migrations / filename).read_text(encoding='utf-8'), prepare=False)
            conn.execute('GRANT SELECT ON ALL TABLES IN SCHEMA public TO anon, authenticated')
            assert conn.execute("SELECT has_table_privilege('anon','public.exercises','SELECT')").fetchone()[0]
            try:
                conn.execute((migrations / '005_week6_tutor_state_events.sql').read_text(encoding='utf-8'),
                             prepare=False)
            except psycopg.errors.RaiseException as exc:
                assert 'requires separate backend-only access review' in str(exc)
                conn.execute('ROLLBACK')
            else:
                raise AssertionError('005 must reject exposed legacy answers')
            conn.execute(preflight.read_text(encoding='utf-8'), prepare=False)
            assert not conn.execute("SELECT has_table_privilege('anon','public.exercises','SELECT')").fetchone()[0]
            assert conn.execute("SELECT relrowsecurity FROM pg_class WHERE oid='public.exercises'::regclass").fetchone()[0]

        env = dict(os.environ, PYTHON_DOTENV_DISABLED='1', DATABASE_URL=dsn)
        result = subprocess.run([sys.executable, str(runner), '--apply', '--baseline-through', '4'],
                                env=env, capture_output=True, text=True, timeout=180)
        assert result.returncode == 0, result.stderr
        assert result.stdout.count('DONE') == migration_count(root) - 4  # 005 trở đi
        with psycopg.connect(dsn) as conn:
            assert conn.execute('SELECT count(*) FROM schema_migrations').fetchone()[0] == migration_count(root)
            assert not conn.execute("SELECT has_table_privilege('authenticated','public.students','SELECT')").fetchone()[0]
