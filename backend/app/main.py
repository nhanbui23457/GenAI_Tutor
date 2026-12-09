from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.health import router as health_router
from app.api.routes.lessons import router as lessons_router
from app.api.routes.sessions import router as sessions_router
from app.api.routes.retrieval import router as retrieval_router
from app.api.routes.curriculum import router as curriculum_router
from app.api.routes.workbook import router as workbook_router
from app.api.routes.profile import router as profile_router
from app.api.routes.admin import router as admin_router
from app.core.config import get_settings
from app.core.errors import install_error_handlers
from app.core.operations import configure_logging, observe_request


settings = get_settings()

@asynccontextmanager
async def lifespan(application: FastAPI):
    configure_logging()
    # Load the configured local model before accepting requests, outside the
    # tutor's unchanged 5-second retrieval budget. No remote model is loaded.
    current = get_settings()
    if current.embedding_provider == 'onnx_e5':
        from app.services.local_embedding import get_query_embedder
        get_query_embedder(current).embed_query('Khởi động truy xuất kiến thức Tin học.')
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.4.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
install_error_handlers(app)
app.middleware('http')(observe_request)
app.include_router(health_router)
app.include_router(lessons_router)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(sessions_router)
app.include_router(retrieval_router)
app.include_router(curriculum_router)
if settings.week6_api_enabled:
    app.include_router(workbook_router)
    app.include_router(profile_router)
    from app.api.routes.weak_points import router as weak_points_router
    app.include_router(weak_points_router)
    from app.tutor_mock.persistent_api import install as install_week6
    install_week6(app)


@app.middleware("http")
async def private_api_responses(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith(("/api/v1/auth", "/api/v1/admin", "/api/v1/learning-sessions", "/api/v1/retrieval", "/api/v1/week6", "/api/v1/workbook", "/api/v1/profile", "/api/v1/me")):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": settings.app_name,
        "status": "running",
        "docs": "/docs",
    }
