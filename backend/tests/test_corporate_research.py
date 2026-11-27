import asyncio
import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from app.core.config import Settings
from app.main import app
from app.schemas.research import CorporateResearchRequest
from app.services.corporate_research import (
    EvidenceMaterial,
    ModelFinding,
    ResearchExecutionError,
    UsageEvent,
    _analysis_schema,
    _finish_trace,
    _json_request,
    _normal_name,
    _openai_error_code,
    _registry_research,
    _safe_url,
    classify_model_findings,
    execute_corporate_research,
)


def _source(url: str, excerpt: str) -> EvidenceMaterial:
    return EvidenceMaterial(
        canonical_url=url,
        title="Synthetic test source",
        publisher="test.example",
        source_type="public_web",
        excerpt=excerpt,
    )


def test_supported_claim_requires_verbatim_evidence() -> None:
    sources = [_source("https://one.example/a", "The company was incorporated in 2001.")]
    valid = ModelFinding(
        claim="The company was incorporated in 2001.",
        category="identity",
        verification_state="supported",
        confidence=0.9,
        evidence=[{"source_index": 0, "quote": "The company was incorporated in 2001."}],
    )
    invalid = ModelFinding.model_validate(
        {
            **valid.model_dump(),
            "evidence": [{"source_index": 0, "quote": "The company was established in 2020."}],
        }
    )

    actual = classify_model_findings([valid, invalid], sources)

    assert actual[0]["verification_state"] == "supported"
    assert actual[0]["source_indexes"] == [0]
    assert actual[0]["quote_hashes"][0]
    assert actual[1]["verification_state"] == "unverified"
    assert actual[1]["confidence"] is None


def test_conflict_requires_two_distinct_verbatim_sources() -> None:
    sources = [
        _source("https://one.example/a", "Company status: active as of 2026."),
        _source("https://two.example/b", "Company status: dissolved in 2025."),
    ]
    finding = ModelFinding(
        claim="Sources disagree on the company's status.",
        category="status",
        verification_state="conflicting",
        evidence=[
            {"source_index": 0, "quote": "Company status: active as of 2026."},
            {"source_index": 1, "quote": "Company status: dissolved in 2025."},
        ],
    )
    insufficient = ModelFinding.model_validate(
        {
            **finding.model_dump(),
            "evidence": [{"source_index": 0, "quote": "Company status: active as of 2026."}],
        }
    )

    actual = classify_model_findings([finding, insufficient], sources)

    assert actual[0]["verification_state"] == "conflicting"
    assert actual[1]["verification_state"] == "unverified"


def test_inference_is_explicit_and_does_not_claim_source_support() -> None:
    finding = ModelFinding(
        claim="A possible pattern for further human investigation.",
        category="other",
        verification_state="inference",
        evidence=[],
    )
    actual = classify_model_findings([finding], [])
    assert actual[0]["verification_state"] == "inference"
    assert actual[0]["source_indexes"] == []


def test_source_urls_drop_query_and_reject_embedded_credentials() -> None:
    assert _safe_url("https://news.example/story?token=secret#section") == (
        "https://news.example/story"
    )
    assert _safe_url("https://user:password@news.example/story") is None
    assert _safe_url("javascript:alert(1)") is None


def test_registry_name_normalization_preserves_unicode_identity() -> None:
    assert _normal_name("Müller GmbH") != _normal_name("Muller GmbH")


def test_companies_house_auth_header_is_sent_on_search_and_profile(monkeypatch) -> None:
    calls = []

    async def fake_json_request(_client, *, operation, headers, **_kwargs):
        calls.append((operation, headers))
        event = UsageEvent(
            provider="companies_house",
            operation=operation,
            succeeded=True,
            latency_ms=1,
        )
        if operation == "company_search":
            return {"items": [{"title": "Tesco PLC", "company_number": "00445790"}]}, event
        return {
            "company_name": "Tesco PLC",
            "company_status": "active",
            "type": "ltd",
            "date_of_creation": "1919-11-27",
        }, event

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    settings = Settings(_env_file=None, companies_house_api_key=SecretStr("synthetic-key"))
    asyncio.run(_registry_research("Tesco PLC", "GB", settings))

    expected = "Basic c3ludGhldGljLWtleTo="
    assert [operation for operation, _ in calls] == ["company_search", "company_profile"]
    assert all(headers.get("Authorization") == expected for _, headers in calls)


def test_request_requires_strict_explicit_external_request_flag() -> None:
    request = CorporateResearchRequest(
        company_name="Example Ltd", jurisdiction="UK", confirm_external_request=True
    )
    assert request.jurisdiction == "GB"
    with pytest.raises(ValidationError):
        CorporateResearchRequest(
            company_name="Example Ltd", jurisdiction="GB", confirm_external_request="true"
        )


def test_openai_schema_uses_supported_strict_json_schema_subset() -> None:
    schema = _analysis_schema()
    serialized = json.dumps(schema)
    for unsupported in ('"minimum"', '"maximum"', '"minLength"', '"maxLength"', '"maxItems"'):
        assert unsupported not in serialized
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == {"summary", "findings"}


def test_rate_limit_classification_records_usage_without_returning_provider_body() -> None:
    class FakeClient:
        async def request(self, *_args, **_kwargs):
            return httpx.Response(
                429,
                json={"error": "provider secret diagnostic must not escape"},
            )

    with pytest.raises(ResearchExecutionError) as captured:
        asyncio.run(
            _json_request(
                FakeClient(),
                provider="tavily",
                operation="public_web_search",
                method="POST",
                url="https://provider.example/search",
                headers={},
            )
        )

    assert captured.value.status_code == 429
    assert captured.value.error_code == "rate_limited"
    assert len(captured.value.usage_events) == 1
    assert captured.value.usage_events[0].succeeded is False
    assert captured.value.usage_events[0].error_code == "rate_limited"
    assert "secret diagnostic" not in repr(captured.value)


def test_langsmith_trace_is_reported_only_after_stored_run_readback() -> None:
    trace_id = uuid.uuid4()

    class FakeTraceClient:
        async def update_run(self, *_args, **_kwargs):
            return None

        async def read_run(self, requested_id):
            assert requested_id == trace_id
            return SimpleNamespace(id=trace_id, end_time=datetime.now(UTC))

        async def aclose(self):
            return None

    result = asyncio.run(
        _finish_trace(
            FakeTraceClient(),
            trace_id,
            datetime.now(UTC),
            summary="synthetic summary",
            findings=[],
        )
    )
    assert result is True


def test_langsmith_trace_readback_failure_is_not_reported_as_verified() -> None:
    trace_id = uuid.uuid4()

    class FakeTraceClient:
        async def update_run(self, *_args, **_kwargs):
            return None

        async def read_run(self, requested_id):
            assert requested_id == trace_id
            return SimpleNamespace(id=trace_id, end_time=None)

        async def aclose(self):
            return None

    result = asyncio.run(
        _finish_trace(
            FakeTraceClient(),
            trace_id,
            datetime.now(UTC),
            summary="synthetic summary",
            findings=[],
        )
    )
    assert result is False


def test_provider_authentication_failure_is_classified_and_records_provider() -> None:
    class FakeClient:
        async def request(self, *_args, **_kwargs):
            return httpx.Response(
                403,
                json={"error": "provider returned a sensitive authentication diagnostic"},
            )

    with pytest.raises(ResearchExecutionError) as captured:
        asyncio.run(
            _json_request(
                FakeClient(),
                provider="companies_house",
                operation="company_search",
                method="GET",
                url="https://provider.example/search",
                headers={},
            )
        )

    error = captured.value
    assert error.status_code == 502
    assert error.error_code == "companies_house_authentication_failed_403"
    assert len(error.usage_events) == 1
    assert error.usage_events[0].provider == "companies_house"
    assert error.usage_events[0].operation == "company_search"
    assert error.usage_events[0].error_code == "authentication_failed_403"
    assert "sensitive authentication diagnostic" not in repr(error)


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (400, "openai_request_failed_400"),
        (401, "openai_authentication_failed_401"),
        (403, "openai_authentication_failed_403"),
        (429, "openai_rate_limited_429"),
        (503, "openai_provider_unavailable_503"),
        (None, "openai_provider_client_error"),
    ],
)
def test_openai_failure_classification_retains_status_without_provider_body(
    status: int | None, expected: str
) -> None:
    assert _openai_error_code(status) == expected


def test_missing_providers_fail_before_external_execution_or_trace(monkeypatch) -> None:
    async def unexpected_trace(*_args, **_kwargs):
        raise AssertionError("trace creation must wait until provider preflight succeeds")

    monkeypatch.setattr("app.services.corporate_research._start_trace", unexpected_trace)
    with pytest.raises(ResearchExecutionError) as captured:
        asyncio.run(execute_corporate_research("Example Limited", "GB", Settings(_env_file=None)))
    assert captured.value.error_code == "required_provider_not_configured"
    assert captured.value.usage_events == []


def test_research_endpoint_rejects_anonymous_access() -> None:
    response = TestClient(app).post(
        "/api/v1/research",
        json={
            "company_name": "Example Ltd",
            "jurisdiction": "GB",
            "confirm_external_request": True,
        },
    )
    assert response.status_code == 401


def test_n8n_workflow_forwards_one_time_capability_without_user_jwt_or_provider_credentials() -> (
    None
):
    root = Path(__file__).resolve().parents[2]
    workflow = json.loads((root / "n8n" / "workflow.json").read_text())
    nodes = {node["name"]: node for node in workflow["nodes"]}
    request_node = nodes["Run One-Time Authorized FastAPI Research"]
    serialized = json.dumps(workflow)

    assert workflow["active"] is False
    assert 'saveDataSuccessExecution": "none' in serialized
    assert request_node["parameters"]["url"] == "http://127.0.0.1:8011/api/v1/research/execute"
    assert "authorization" not in str(request_node["parameters"]["headerParameters"]).lower()
    assert request_node["parameters"]["options"]["response"]["response"]["neverError"] is False
    assert "execution_token" in serialized
    assert "company_name" not in serialized and "confirm_external_request" not in serialized
    assert all(
        secret_name not in serialized
        for secret_name in (
            "OPENAI_API_KEY",
            "TAVILY_API_KEY",
            "COMPANIES_HOUSE_API_KEY",
            "OPENREGISTER_API_KEY",
        )
    )
