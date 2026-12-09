from datetime import datetime, timedelta, timezone
from functools import lru_cache
from uuid import UUID

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from app.core.config import get_settings
from app.core.errors import APIError

password_hash = PasswordHash.recommended()
ISSUER = "genai-tutor"
AUDIENCE = "genai-tutor-web"


def auth_secret() -> str:
    secret = get_settings().jwt_secret
    if len(secret.encode()) < 32:
        raise APIError(503, "auth_not_configured", "Chưa cấu hình dịch vụ đăng nhập.")
    return secret


def hash_secret(value: str) -> str:
    return password_hash.hash(value)


@lru_cache
def dummy_hash() -> str:
    return hash_secret("invalid-account-timing-placeholder")


def verify_secret(value: str, stored_hash: str) -> bool:
    try:
        return password_hash.verify(value, stored_hash)
    except (UnknownHashError, ValueError):
        return False


def create_access_token(student_id: UUID, token_version: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({
        "sub": str(student_id), "ver": token_version, "iat": now,
        "exp": now + timedelta(minutes=get_settings().access_token_minutes),
        "iss": ISSUER, "aud": AUDIENCE, "type": "access",
    }, auth_secret(), algorithm="HS256")


def decode_access_token(token: str) -> tuple[UUID, int]:
    secret = auth_secret()
    try:
        if len(token) > 4096:
            raise ValueError
        payload = jwt.decode(
            token, secret, algorithms=["HS256"], issuer=ISSUER, audience=AUDIENCE,
            options={"require": ["sub", "ver", "iat", "exp", "iss", "aud", "type"]},
        )
        if payload["type"] != "access":
            raise ValueError
        version = payload['ver']
        if type(version) is not int or version < 0:
            raise ValueError
        return UUID(payload["sub"]), version
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError) as exc:
        raise APIError(401, "invalid_token", "Phiên đăng nhập không hợp lệ hoặc đã hết hạn.") from exc
