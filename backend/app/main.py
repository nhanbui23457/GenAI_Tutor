from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.health import router as health_router
from app.api.routes.lessons import router as lessons_router
from app.api.routes.sessions import router as sessions_router
from app.api.routes.retrieval import router as retrieval_router
from app.core.config import get_settings
from app.core.errors import install_error_handlers


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)
install_error_handlers(app)
app.include_router(health_router)
app.include_router(lessons_router)
app.include_router(auth_router)
app.include_router(sessions_router)
app.include_router(retrieval_router)
if settings.week6_api_enabled:
    from app.tutor_mock.persistent_api import install as install_week6
    install_week6(app)


@app.middleware("http")
async def private_api_responses(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith(("/api/v1/auth", "/api/v1/learning-sessions", "/api/v1/retrieval", "/api/v1/week6")):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": settings.app_name,
        "status": "running",
        "docs": "/docs",
    }
