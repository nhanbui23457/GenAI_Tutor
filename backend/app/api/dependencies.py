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
    return active_student(*decode_access_token(credentials.credentials))


CurrentStudent = Annotated[dict, Depends(current_student)]


def current_admin(student: CurrentStudent) -> dict:
    # Read from the active account on every request, never from client input or
    # a role claim cached in the JWT. Demotion takes effect with the same token.
    if student["role"] != "admin":
        raise APIError(403, "admin_required", "Bạn không có quyền truy cập khu vực quản trị.")
    return student


CurrentAdmin = Annotated[dict, Depends(current_admin)]
