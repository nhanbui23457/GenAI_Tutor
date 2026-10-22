from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.errors import APIError
from app.core.security import decode_access_token
from app.services.auth_service import active_student

bearer = HTTPBearer(auto_error=False)


def current_student(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> dict:
    if credentials is None:
        raise APIError(401, "authentication_required", "Vui lòng đăng nhập.")
    return active_student(decode_access_token(credentials.credentials))


CurrentStudent = Annotated[dict, Depends(current_student)]
