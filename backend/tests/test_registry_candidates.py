import asyncio

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.dependencies import WorkspaceContext, get_workspace_context
from app.api.registry import UserWindowRateLimiter
from app.auth import get_authenticated_user
from app.core.config import Settings, get_settings
from app.main import app
from app.services import corporate_research
from app.services.corporate_research import UsageEvent


def test_registry_search_returns_ranked_companies_house_fields(monkeypatch) -> None:
    async def fake_request(_client, **kwargs):
        assert kwargs["operation"] == "company_search"
        assert kwargs["params"] == {"q": "Tesco", "items_per_page": "20"}
        return {
            "items": [
                {
                    "title": "TESCO PLC",
                    "company_number": "00445790",
                    "address_snippet": "Tesco House, Shire Park, Kestrel Way, Welwyn Garden City",
                    "company_status": "active",
                    "date_of_creation": "1947-11-27",
                },
                {
                    "title": "TESCO PLC",
                    "company_number": "00445790",
                    "address_snippet": "duplicate result",
                },
                {"title": "Invalid result", "company_number": "bad number!"},
            ]
        }, UsageEvent("companies_house", "company_search", True, 1)

    monkeypatch.setattr(corporate_research, "_json_request", fake_request)
    settings = Settings(_env_file=None, companies_house_api_key=SecretStr("synthetic-key"))

    candidates = asyncio.run(
        corporate_research.search_companies_house_candidates(" Tesco ", settings)
    )

    assert candidates == [
        {
            "official_name": "TESCO PLC",
            "registration_number": "00445790",
            "jurisdiction": "GB",
            "registered_address": "Tesco House, Shire Park, Kestrel Way, Welwyn Garden City",
            "company_status": "active",
            "incorporation_date": "1947-11-27",
        }
    ]


def test_registry_direct_registration_lookup_uses_company_profile(monkeypatch) -> None:
    async def fake_request(_client, **kwargs):
        assert kwargs["operation"] == "company_profile_lookup"
        assert kwargs["url"].endswith("/company/00445790")
        return {
            "company_name": "TESCO PLC",
            "company_number": "00445790",
            "company_status": "active",
            "date_of_creation": "1947-11-27",
            "registered_office_address": {
                "address_line_1": "Tesco House",
                "locality": "Welwyn Garden City",
                "postal_code": "AL7 1GA",
            },
        }, UsageEvent("companies_house", "company_profile_lookup", True, 1)

    monkeypatch.setattr(corporate_research, "_json_request", fake_request)
    settings = Settings(_env_file=None, companies_house_api_key=SecretStr("synthetic-key"))

    candidates = asyncio.run(
        corporate_research.search_companies_house_candidates("00445790", settings)
    )

    assert len(candidates) == 1
    assert candidates[0]["official_name"] == "TESCO PLC"
    assert candidates[0]["registered_address"] == "Tesco House, Welwyn Garden City, AL7 1GA"


def test_registry_search_rate_limiter_returns_retry_delay() -> None:
    from uuid import uuid4

    limiter = UserWindowRateLimiter(max_requests=2, window_seconds=60)
    user_id = uuid4()

    assert limiter.consume(user_id, now=100) is None
    assert limiter.consume(user_id, now=101) is None
    assert limiter.consume(user_id, now=102) == 58
    assert limiter.consume(user_id, now=160) is None


def test_registry_endpoint_requires_authentication() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/registry/companies?query=Tesco")
    assert response.status_code == 401


def test_registry_endpoint_returns_candidates_under_workspace_auth(monkeypatch) -> None:
    from uuid import UUID

    user_id = UUID("66c3211e-ec44-4ddb-b0d6-4f6474be6047")
    workspace_id = UUID("de730c5b-453d-4eae-8727-2ab0a8bf0c35")
    app.dependency_overrides[get_authenticated_user] = lambda: user_id
    app.dependency_overrides[get_workspace_context] = lambda: WorkspaceContext(
        user_id,
        workspace_id,
        session=None,  # type: ignore[arg-type]
    )
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None, companies_house_api_key=SecretStr("synthetic-key")
    )

    async def fake_search(_query, _settings):
        return [
            {
                "official_name": "TESCO PLC",
                "registration_number": "00445790",
                "jurisdiction": "GB",
                "registered_address": None,
                "company_status": "active",
                "incorporation_date": "1947-11-27",
            }
        ]

    monkeypatch.setattr("app.api.registry.search_companies_house_candidates", fake_search)
    try:
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/registry/companies?query=Tesco",
                headers={
                    "Authorization": "Bearer synthetic-token",
                    "X-Workspace-ID": str(workspace_id),
                },
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["candidates"][0]["registration_number"] == "00445790"
