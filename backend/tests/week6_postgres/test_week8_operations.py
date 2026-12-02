from app.core.operations import RateLimiter, limit_for
import psycopg


def test_rate_limit_window_and_routes():
    limiter = RateLimiter()
    assert limit_for('/api/v1/auth/login') == ('auth', 120)
    assert limit_for('/api/v1/workbook/questions/abc/events') == ('workbook-events', 120)
    assert limit_for('/health') is None
    assert limiter.accept('auth', '127.0.0.1', 2, now=100)
    assert limiter.accept('auth', '127.0.0.1', 2, now=101)
    assert not limiter.accept('auth', '127.0.0.1', 2, now=102)
    assert limiter.accept('auth', 'other-ip', 2, now=102)
    assert limiter.accept('auth', '127.0.0.1', 2, now=161)


def test_all_public_tables_are_private_to_data_api_roles(api):
    with psycopg.connect(api['dsn']) as conn:
        rows = conn.execute("""SELECT c.relname,c.relrowsecurity,
            has_table_privilege('anon',c.oid,'SELECT') AS anon_select,
            has_table_privilege('authenticated',c.oid,'SELECT') AS authenticated_select
            FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='public' AND c.relkind='r' ORDER BY c.relname""").fetchall()
    assert rows
    assert all(rls and not anon and not authenticated for _, rls, anon, authenticated in rows)
