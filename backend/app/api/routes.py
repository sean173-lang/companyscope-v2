"""Versioned API routes."""

from fastapi import APIRouter

from app.db.health import get_database_status

api_router = APIRouter()


@api_router.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Report that the API process is responsive."""
    return {"status": "ok", "database_status": get_database_status().value}
