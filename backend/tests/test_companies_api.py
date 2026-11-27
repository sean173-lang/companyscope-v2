from fastapi.testclient import TestClient

from app.main import app


def test_company_routes_require_authenticated_workspace_context() -> None:
    with TestClient(app) as client:
        assert client.get("/api/v1/companies").status_code == 401
        detail = client.get("/api/v1/companies/00000000-0000-0000-0000-000000000001")
        assert detail.status_code == 401
