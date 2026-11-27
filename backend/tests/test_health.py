from fastapi.testclient import TestClient

from app.db.health import DatabaseStatus
from app.main import app

client = TestClient(app)


def test_health_endpoint_reports_ok(monkeypatch) -> None:
    monkeypatch.setattr("app.api.routes.get_database_status", lambda: DatabaseStatus.NOT_CONFIGURED)
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database_status": "not_configured"}
    assert response.headers["x-request-id"]


def test_health_reports_sanitized_database_status(monkeypatch) -> None:
    monkeypatch.setattr("app.api.routes.get_database_status", lambda: DatabaseStatus.UNAVAILABLE)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["database_status"] == "unavailable"
    assert "password" not in response.text.lower()


def test_unknown_route_returns_safe_error_shape() -> None:
    response = client.get("/api/v1/not-a-route")

    assert response.status_code == 404
    assert response.json() == {"error": {"code": "http_error", "message": "Not Found"}}


def test_cors_rejects_unconfigured_origins() -> None:
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert "access-control-allow-origin" not in response.headers
