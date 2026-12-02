from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.companies import _source_availability_status
from app.main import app


def test_company_routes_require_authenticated_workspace_context() -> None:
    with TestClient(app) as client:
        assert client.get("/api/v1/companies").status_code == 401
        detail = client.get("/api/v1/companies/00000000-0000-0000-0000-000000000001")
        assert detail.status_code == 401


def test_source_availability_is_provenance_based_without_publisher_fetches() -> None:
    assert _source_availability_status(
        SimpleNamespace(source_type="official_registry", canonical_url="https://registry.example/id")
    ) == "accessible_at_retrieval"
    assert _source_availability_status(
        SimpleNamespace(source_type="public_web", canonical_url="https://publisher.example/page")
    ) == "unchecked"
    assert _source_availability_status(
        SimpleNamespace(source_type="public_web", canonical_url="")
    ) == "unavailable"
