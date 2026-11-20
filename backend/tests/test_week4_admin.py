"""Admin authorization against the isolated test database; no Supabase access."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import psycopg
import pytest

from app.core.config import get_settings
from app.core.security import AUDIENCE, ISSUER

AUTH = '/api/v1/auth'
SESSIONS = '/api/v1/learning-sessions'
MIGRATION = Path(__file__).resolve().parents[1] / 'db/migrations/004_account_roles.sql'


@pytest.mark.parametrize('field,value', [('role','admin'),('account_role','admin'),('is_admin',True)])
def test_public_signup_cannot_request_admin(client, test_database, field, value):
    response=client.post(AUTH+'/register',json={'name':'Admin request','email':'attempt@example.com','password':'LocalTestPassword123!',field:value})
    assert response.status_code==422
    with psycopg.connect(test_database) as conn:
        assert conn.execute('SELECT count(*) FROM students').fetchone()[0]==0


def test_anonymous_and_student_cannot_enter_admin(client, account):
    assert client.get(AUTH+'/admin').status_code==401
    response=client.get(AUTH+'/admin',headers=account['headers'])
    assert response.status_code==403
    assert response.json()['detail']['code']=='admin_required'
    assert response.headers['Cache-Control']=='no-store'


def test_role_is_loaded_from_database_and_demotion_invalidates_access(client, account, test_database):
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE students SET account_role='admin' WHERE id=%s",(account['student']['id'],))
    assert client.get(AUTH+'/me',headers=account['headers']).json()['role']=='admin'
    assert client.get(AUTH+'/admin',headers=account['headers']).status_code==200
    logged=client.post(AUTH+'/login',json={'email':account['student']['email'],'password':'Abcde012345!'})
    assert logged.status_code==200 and logged.json()['student']['role']=='admin'
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE students SET account_role='student' WHERE id=%s",(account['student']['id'],))
    assert client.get(AUTH+'/admin',headers=account['headers']).status_code==403
    assert client.get(AUTH+'/me',headers=account['headers']).json()['role']=='student'


def test_even_signed_admin_claim_does_not_override_account_role(client, account):
    now=datetime.now(timezone.utc)
    token=jwt.encode({'sub':account['student']['id'],'iat':now,'exp':now+timedelta(minutes=5),
                      'iss':ISSUER,'aud':AUDIENCE,'type':'access','role':'admin'},get_settings().jwt_secret,algorithm='HS256')
    assert client.get(AUTH+'/admin',headers={'Authorization':'Bearer '+token}).status_code==403


def test_disabled_admin_cannot_use_existing_token(client, account, test_database):
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE students SET account_role='admin',is_active=false WHERE id=%s",(account['student']['id'],))
    assert client.get(AUTH+'/admin',headers=account['headers']).status_code==401


def test_admin_does_not_gain_access_to_another_students_chat(client, account, test_database):
    sid=client.post(SESSIONS,headers=account['headers'],json={'mode':'free_chat'}).json()['id']
    created=client.post(AUTH+'/register',json={'name':'Local admin','email':'admin-test@example.com','password':'LocalTestPassword123!'}).json()['student']
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE students SET account_role='admin' WHERE id=%s",(created['id'],))
    token=client.post(AUTH+'/login',json={'email':created['email'],'password':'LocalTestPassword123!'}).json()['access_token']
    headers={'Authorization':'Bearer '+token}
    assert client.get(AUTH+'/admin',headers=headers).status_code==200
    for path in (f'{SESSIONS}/{sid}',f'{SESSIONS}/{sid}/messages'):
        assert client.get(path,headers=headers).status_code==404
    assert client.post(f'{SESSIONS}/{sid}/resume',headers=headers).status_code==404


def test_invalid_database_role_is_rejected(client, account, test_database):
    with pytest.raises(psycopg.errors.CheckViolation):
        with psycopg.connect(test_database) as conn:
            conn.execute("UPDATE students SET account_role='owner' WHERE id=%s",(account['student']['id'],))


def test_role_migration_preserves_legacy_fields_and_is_repeatable(legacy_database):
    with psycopg.connect(legacy_database) as conn:
        conn.execute("INSERT INTO students(login_code,nickname,pin_hash,recovery_code_hash) VALUES ('legacy','Legacy','hash-fixture','recovery-fixture')")
        before=conn.execute('SELECT to_jsonb(s) FROM students s').fetchall()
        conn.execute(MIGRATION.read_text(encoding='utf-8'))
        conn.execute(MIGRATION.read_text(encoding='utf-8'))
        assert conn.execute("SELECT to_jsonb(s)-'account_role' FROM students s").fetchall()==before
        assert conn.execute('SELECT account_role FROM students').fetchone()[0]=='student'
