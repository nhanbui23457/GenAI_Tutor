import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from app.core.config import get_settings
from app.core.errors import APIError
from app.core.security import auth_secret, create_access_token, dummy_hash, hash_secret, verify_secret
from app.db.client import get_connection

# Keep the agreed DB schema: email is the login code; the legacy pin_hash column
# stores an Argon2 password hash. Public APIs use the frontend's email/name names.
PUBLIC_STUDENT_COLUMNS = "id, login_code AS email, nickname AS name, avatar_url, created_at, account_role AS role"
MAX_LOGIN_FAILURES = 5
LOCK_MINUTES = 15


def register(name: str, email: str, password: str) -> dict:
    auth_secret()
    password_digest = hash_secret(password)
    # Required legacy column; no recovery API is exposed in Week 4.
    recovery_digest = hash_secret(secrets.token_urlsafe(32))
    try:
        with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                "INSERT INTO public.students (login_code, nickname, pin_hash, recovery_code_hash) "
                f"VALUES (%s, %s, %s, %s) RETURNING {PUBLIC_STUDENT_COLUMNS}",
                (email, name, password_digest, recovery_digest),
            )
            student = cursor.fetchone()
    except UniqueViolation as exc:
        raise APIError(409, "account_exists", "Không thể đăng ký bằng email này.") from exc
    return {"student": student}


def login(email: str, password: str) -> dict:
    auth_secret()
    student = None
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            f"SELECT {PUBLIC_STUDENT_COLUMNS}, pin_hash, is_active, failed_login_count, locked_until "
            "FROM public.students WHERE login_code = %s FOR UPDATE",
            (email,),
        )
        row = cursor.fetchone()
        now = datetime.now(timezone.utc)
        if row is None or not row["is_active"] or (row["locked_until"] and row["locked_until"] > now):
            verify_secret(password, dummy_hash())
        elif verify_secret(password, row["pin_hash"]):
            cursor.execute(
                "UPDATE public.students SET failed_login_count = 0, locked_until = NULL, updated_at = %s WHERE id = %s",
                (now, row["id"]),
            )
            student = {key: row[key] for key in ("id", "email", "name", "avatar_url", "created_at", "role")}
        else:
            failures = (0 if row["locked_until"] else row["failed_login_count"]) + 1
            locked_until = now + timedelta(minutes=LOCK_MINUTES) if failures >= MAX_LOGIN_FAILURES else None
            cursor.execute(
                "UPDATE public.students SET failed_login_count = %s, locked_until = %s, updated_at = %s WHERE id = %s",
                (failures, locked_until, now, row["id"]),
            )
    # Raise only AFTER committing failed-attempt counters.
    if student is None:
        raise APIError(401, "invalid_credentials", "Thông tin đăng nhập không hợp lệ hoặc tài khoản tạm khóa.")
    return {
        "student": student, "access_token": create_access_token(student["id"]),
        "token_type": "bearer", "expires_in": get_settings().access_token_minutes * 60,
    }


def active_student(student_id: UUID) -> dict:
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            f"SELECT {PUBLIC_STUDENT_COLUMNS} FROM public.students WHERE id = %s AND is_active = TRUE",
            (student_id,),
        )
        row = cursor.fetchone()
    if row is None:
        raise APIError(401, "invalid_token", "Phiên đăng nhập không còn hợp lệ.")
    return row
