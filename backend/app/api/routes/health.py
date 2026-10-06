from fastapi import APIRouter, HTTPException

from app.core.config import get_settings
from app.db.client import check_database


router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    """Lightweight application health check; does not require PostgreSQL."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
    }


@router.get("/health/db")
def database_health() -> dict[str, str]:
    """Verify that the backend can connect to Supabase/PostgreSQL."""
    settings = get_settings()
    if not settings.database_configured:
        raise HTTPException(status_code=503, detail="DATABASE_URL is not configured")

    try:
        if not check_database():
            raise RuntimeError("Database health query returned an unexpected result")
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {exc}") from exc

    return {"status": "ok", "database": "connected"}
