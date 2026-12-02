"""Versioned API routes."""

from fastapi import APIRouter

from app.api.ask import ask_router
from app.api.companies import companies_router
from app.api.integrations import integrations_router
from app.api.registry import registry_router
from app.api.research import research_router
from app.db.health import get_database_status

api_router = APIRouter()
api_router.include_router(integrations_router)
api_router.include_router(research_router)
api_router.include_router(registry_router)
api_router.include_router(companies_router)
api_router.include_router(ask_router)


@api_router.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Report that the API process is responsive."""
    return {"status": "ok", "database_status": get_database_status().value}
