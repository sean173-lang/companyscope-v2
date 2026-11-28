import uuid

from fastapi.testclient import TestClient

from app.api.dependencies import WorkspaceContext, get_workspace_context
from app.core.config import Settings, get_settings
from app.main import app
from app.schemas.research import CorporateResearchResponse


def test_research_stream_emits_real_progress_callback_and_final_result(monkeypatch) -> None:
    context = WorkspaceContext(uuid.uuid4(), uuid.uuid4(), session=object())

    async def fake_research(request, _context, _settings, progress_callback=None):
        assert request.company_name == "Synthetic Example Ltd"
        assert request.company_number == "00000001"
        progress_callback("stage", {"stage": "registry", "state": "completed", "result_count": 1})
        return CorporateResearchResponse(
            company_id=uuid.uuid4(),
            research_run_id=uuid.uuid4(),
            snapshot_id=uuid.uuid4(),
            report_id=uuid.uuid4(),
            report_version=1,
            summary="Synthetic response for a local unit test.",
            sources=[],
            findings=[],
            usage=[],
            langsmith_trace_submitted=False,
        )

    monkeypatch.setattr("app.api.research.run_corporate_research", fake_research)
    app.dependency_overrides[get_workspace_context] = lambda: context
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/research/stream",
                json={
                    "company_name": "Synthetic Example Ltd",
                    "company_number": "00000001",
                    "jurisdiction": "GB",
                    "confirm_external_request": True,
                },
            )
    finally:
        app.dependency_overrides.pop(get_workspace_context, None)
        app.dependency_overrides.pop(get_settings, None)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert 'event: stage\ndata: {"stage": "registry", "state": "completed"' in response.text
    assert "event: result" in response.text
    assert "Synthetic response for a local unit test." in response.text


def test_research_stream_requires_explicit_external_request_confirmation() -> None:
    context = WorkspaceContext(uuid.uuid4(), uuid.uuid4(), session=object())
    app.dependency_overrides[get_workspace_context] = lambda: context
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/research/stream",
                json={
                    "company_name": "Synthetic Example Ltd",
                    "jurisdiction": "GB",
                    "confirm_external_request": False,
                },
            )
    finally:
        app.dependency_overrides.pop(get_workspace_context, None)
        app.dependency_overrides.pop(get_settings, None)
    assert response.status_code == 400


def test_direct_uk_research_requires_selected_candidate_before_provider_calls(monkeypatch) -> None:
    context = WorkspaceContext(uuid.uuid4(), uuid.uuid4(), session=object())
    app.dependency_overrides[get_workspace_context] = lambda: context
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    monkeypatch.setattr(
        "app.api.research.run_corporate_research",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("must not start research")),
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/research",
                json={
                    "company_name": "Vodafone",
                    "jurisdiction": "GB",
                    "confirm_external_request": True,
                },
            )
    finally:
        app.dependency_overrides.pop(get_workspace_context, None)
        app.dependency_overrides.pop(get_settings, None)
    assert response.status_code == 422
    assert "Select a specific Companies House candidate" in response.json()["error"]["message"]


def test_research_stream_requires_selected_uk_candidate_before_research(monkeypatch) -> None:
    context = WorkspaceContext(uuid.uuid4(), uuid.uuid4(), session=object())
    app.dependency_overrides[get_workspace_context] = lambda: context
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    monkeypatch.setattr(
        "app.api.research.run_corporate_research",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("must not start research")),
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/research/stream",
                json={
                    "company_name": "Vodafone",
                    "jurisdiction": "GB",
                    "confirm_external_request": True,
                },
            )
    finally:
        app.dependency_overrides.pop(get_workspace_context, None)
        app.dependency_overrides.pop(get_settings, None)
    assert response.status_code == 422
    assert "Select a specific Companies House candidate" in response.json()["error"]["message"]
