from fastapi import APIRouter, Response

from app.api.dependencies import CurrentAdmin, CurrentStudent
from app.schemas.auth import (ChangePasswordRequest, LoginRequest, LoginResponse,
                              RegisterRequest, RegisterResponse, StudentView)
from app.services import auth_service

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=RegisterResponse, status_code=201)
def register(body: RegisterRequest, response: Response) -> dict:
    response.headers["Cache-Control"] = "no-store"
    return auth_service.register(body.name, body.email, body.password.get_secret_value())


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, response: Response) -> dict:
    response.headers["Cache-Control"] = "no-store"
    return auth_service.login(body.email, body.password.get_secret_value())


@router.get("/me", response_model=StudentView)
def me(student: CurrentStudent, response: Response) -> dict:
    response.headers["Cache-Control"] = "no-store"
    return student


@router.get("/admin", response_model=StudentView)
def admin_me(admin: CurrentAdmin, response: Response) -> dict:
    response.headers["Cache-Control"] = "no-store"
    return admin


@router.post('/change-password', status_code=204)
def change_password(body: ChangePasswordRequest, student: CurrentStudent, response: Response):
    response.headers['Cache-Control'] = 'no-store'
    auth_service.change_password(student['id'], body.current_password.get_secret_value(),
                                 body.new_password.get_secret_value())
