import json
from pathlib import Path
from runpy import run_path

import httpx
import pytest

_runner = run_path(Path(__file__).resolve().parents[1] / "scripts" / "run_tesco_e2e.py")
DEFAULT_WEBHOOK = _runner["DEFAULT_WEBHOOK"]
validate_webhook_url = _runner["validate_webhook_url"]
load_supabase_config = _runner["load_supabase_config"]
sign_in_for_access_token = _runner["sign_in_for_access_token"]
verify_workspace = _runner["verify_workspace"]
sanitize_response = _runner["sanitize_response"]
extract_research_response = _runner["extract_research_response"]
response_shape = _runner["response_shape"]
issue_execution_grant = _runner["issue_execution_grant"]
search_registry_candidates = _runner["search_registry_candidates"]
select_registry_candidate = _runner["select_registry_candidate"]
research_request_for_candidate = _runner["research_request_for_candidate"]
research_confirmation_phrase = _runner["research_confirmation_phrase"]
sanitized_evidence = _runner["sanitized_evidence"]
safe_error_code = _runner["safe_error_code"]
WORKSPACE_ID = _runner["WORKSPACE_ID"]


def test_runner_uses_local_production_webhook_to_avoid_manual_execution_retention() -> None:
    assert validate_webhook_url(DEFAULT_WEBHOOK) == DEFAULT_WEBHOOK
    assert "/webhook-test/" not in DEFAULT_WEBHOOK


def test_runner_accepts_remote_only_over_https() -> None:
    url = "https://n8n.example.test/webhook/companyscope/round1/research"
    assert validate_webhook_url(url) == url
    with pytest.raises(ValueError):
        validate_webhook_url("http://n8n.example.test/webhook/companyscope/round1/research")


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:5678/webhook-test/companyscope/round1/research",
        "http://127.0.0.1:5678/webhook-test/other/path",
        "http://user:password@127.0.0.1:5678/webhook/companyscope/round1/research",
        "http://127.0.0.1:5678/webhook/companyscope/round1/research?token=secret",
    ],
)
def test_runner_rejects_unexpected_paths_and_credential_bearing_urls(url: str) -> None:
    with pytest.raises(ValueError):
        validate_webhook_url(url)


def test_loads_supabase_url_and_publishable_key_from_frontend_env(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        'VITE_SUPABASE_URL="https://project.supabase.co"\n'
        'VITE_SUPABASE_PUBLISHABLE_KEY="sb_publishable_public-value"\n'
    )
    assert load_supabase_config(env_file) == (
        "https://project.supabase.co",
        "sb_publishable_public-value",
    )


def test_rejects_service_role_key_from_frontend_env(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        'VITE_SUPABASE_URL="https://project.supabase.co"\n'
        'VITE_SUPABASE_PUBLISHABLE_KEY="service_role_secret"\n'
    )
    with pytest.raises(ValueError):
        load_supabase_config(env_file)


def test_password_grant_sends_credentials_only_in_auth_request_body() -> None:
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["request"] = request
        return httpx.Response(200, json={"access_token": "user-jwt-value"})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        token = sign_in_for_access_token(
            client,
            "https://project.supabase.co",
            "sb_publishable_public-value",
            "person@example.test",
            "private-password",
        )
    request = captured["request"]
    assert token == "user-jwt-value"
    assert request.url.path == "/auth/v1/token"
    assert request.url.params["grant_type"] == "password"
    assert request.headers["apikey"] == "sb_publishable_public-value"
    assert json.loads(request.content) == {
        "email": "person@example.test",
        "password": "private-password",
    }
    assert "private-password" not in str(request.url)
    assert "user-jwt-value" not in str(request.url)


def test_auth_failure_diagnostic_does_not_echo_response_or_credentials(capsys) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "error_description": "invalid login",
                "password": "private-password",
                "access_token": "secret-token",
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(RuntimeError, match="HTTP 400"):
            sign_in_for_access_token(
                client,
                "https://project.supabase.co",
                "sb_publishable_public-value",
                "person@example.test",
                "private-password",
            )
    assert "private-password" not in capsys.readouterr().out
    assert "secret-token" not in capsys.readouterr().err


def test_workspace_preflight_checks_only_fixed_workspace() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer jwt-in-memory"
        return httpx.Response(200, json=[{"id": WORKSPACE_ID, "name": "Research"}])

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert verify_workspace(client, "jwt-in-memory") is True
    assert WORKSPACE_ID == "de730c5b-453d-4eae-8727-2ab0a8bf0c35"


def test_n8n_receives_only_short_lived_execution_capability_not_user_jwt() -> None:
    captured = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        if request.url.path.endswith("execution-grants"):
            return httpx.Response(200, json={"execution_token": "g" * 48})
        return httpx.Response(200, json={"accepted": True})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        capability = issue_execution_grant(client, "dummy-jwt")
        webhook = "http://127.0.0.1:5678/webhook/companyscope/round1/research"
        response = client.post(
            webhook,
            headers={"Content-Type": "application/json"},
            json={"execution_token": capability},
        )
    assert response.status_code == 200
    grant_request, webhook_request = captured
    assert grant_request.url == "http://127.0.0.1:8011/api/v1/research/execution-grants"
    assert grant_request.headers["authorization"] == "Bearer dummy-jwt"
    assert "authorization" not in webhook_request.headers
    assert json.loads(webhook_request.content) == {"execution_token": capability}
    assert json.loads(grant_request.content)["company_number"] == "00445790"
    assert "company_number" not in json.loads(webhook_request.content)
    assert "dummy-jwt" not in capability


def test_registry_search_supports_company_name_and_direct_registration_number():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            200,
            json={
                "query": request.url.params["query"],
                "candidates": [
                    {
                        "official_name": "Tesco PLC",
                        "registration_number": "00445790",
                        "jurisdiction": "GB",
                        "registered_address": "Welwyn Garden City",
                        "company_status": "active",
                        "incorporation_date": "1947-11-27",
                    }
                ],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        by_name = search_registry_candidates(client, "test-jwt", "Tesco")
        by_number = search_registry_candidates(client, "test-jwt", "00445790")

    assert [call.url.params["query"] for call in calls] == ["Tesco", "00445790"]
    assert all(call.url.path == "/api/v1/registry/companies" for call in calls)
    assert all(call.headers["authorization"] == "Bearer test-jwt" for call in calls)
    assert all(call.headers["x-workspace-id"] == WORKSPACE_ID for call in calls)
    assert by_name == by_number
    assert by_number[0]["registration_number"] == "00445790"


def test_registry_search_fails_safely_on_http_error():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"detail": "private backend diagnostics"})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(RuntimeError, match="HTTP 429") as caught:
            search_registry_candidates(client, "test-jwt", "Tesco")
    assert "private backend diagnostics" not in str(caught.value)


def test_candidate_selection_requires_a_candidate_from_the_displayed_results():
    candidates = [
        {
            "official_name": "Tesco PLC",
            "registration_number": "00445790",
            "jurisdiction": "GB",
        },
        {
            "official_name": "Tesco Stores Limited",
            "registration_number": "00519500",
            "jurisdiction": "GB",
        },
    ]
    assert select_registry_candidate(candidates, "1") == candidates[0]
    assert select_registry_candidate(candidates, "00519500") == candidates[1]
    assert select_registry_candidate(candidates, "99999999") is None
    assert select_registry_candidate(candidates, "3") is None


def test_selected_candidate_builds_exact_grant_and_confirmation():
    candidate = {
        "official_name": "ACME HOLDINGS PLC",
        "registration_number": "01234567",
        "jurisdiction": "GB",
    }
    assert research_request_for_candidate(candidate) == {
        "company_name": "ACME HOLDINGS PLC",
        "company_number": "01234567",
        "jurisdiction": "GB",
        "confirm_external_request": True,
    }
    assert research_confirmation_phrase(candidate) == "RUN RESEARCH 01234567"


def test_tesco_registration_selection_remains_a_regression_case():
    candidate = {
        "official_name": "Tesco PLC",
        "registration_number": "00445790",
        "jurisdiction": "GB",
    }
    assert research_request_for_candidate(candidate) == _runner["TESCO_RESEARCH_BODY"]
    assert research_confirmation_phrase(candidate) == "RUN RESEARCH 00445790"


def test_workflow_forwards_capability_without_authorization_header() -> None:
    workflow = json.loads(
        (Path(__file__).resolve().parents[2] / "n8n" / "workflow.json").read_text()
    )
    request_node = next(
        node for node in workflow["nodes"] if node["type"] == "n8n-nodes-base.httpRequest"
    )
    assert request_node["parameters"]["url"].endswith("/research/execute")
    assert "selected Companies House" in workflow["description"]
    headers = request_node["parameters"]["headerParameters"]["parameters"]
    assert all(header["name"].lower() != "authorization" for header in headers)
    assert "execution_token" in request_node["parameters"]["jsonBody"]
    assert "company_number" not in request_node["parameters"]["jsonBody"]
    code_node = next(node for node in workflow["nodes"] if node["type"] == "n8n-nodes-base.code")
    assert "Authorization" not in code_node["parameters"]["jsCode"]
    node_names = {node["name"] for node in workflow["nodes"]}
    edges = [
        edge["node"]
        for groups in workflow["connections"].values()
        for branches in groups.values()
        for branch in branches
        for edge in branch
    ]
    assert set(edges) <= node_names
    assert "Run One-Time Authorized FastAPI Research" in edges
    validator_edges = workflow["connections"]["Validate One-Time Research Authorization"]["main"]
    assert validator_edges[0][0]["node"] == "Run One-Time Authorized FastAPI Research"


@pytest.mark.parametrize(
    "value",
    [
        {"company_id": "c", "research_run_id": "r", "snapshot_id": "s", "report_id": "p"},
        [{"company_id": "c", "research_run_id": "r", "snapshot_id": "s", "report_id": "p"}],
        {
            "body": {
                "data": {
                    "company_id": "c",
                    "research_run_id": "r",
                    "snapshot_id": "s",
                    "report_id": "p",
                }
            }
        },
    ],
)
def test_runner_unwraps_direct_and_single_result_n8n_envelopes(value) -> None:
    result = extract_research_response(value)
    assert result is not None
    assert set(("company_id", "research_run_id", "snapshot_id", "report_id")) <= set(result)


def test_runner_rejects_validator_only_output_without_printing_capability() -> None:
    capability = "one-time-capability-value-that-must-not-be-printed"
    output = {"execution_token": capability}
    assert extract_research_response(output) is None
    description = response_shape(output)
    assert "execution_token" in description
    assert capability not in description


def test_response_sanitizer_redacts_tokens_and_sensitive_fields() -> None:
    result = sanitize_response(
        {"access_token": "jwt-in-memory", "refresh_token": "refresh", "note": "echo jwt-in-memory"},
        "jwt-in-memory",
    )
    assert result == {
        "access_token": "[REDACTED]",
        "refresh_token": "[REDACTED]",
        "note": "echo [REDACTED]",
    }


def test_execution_evidence_contains_only_sanitized_factual_fields() -> None:
    evidence = sanitized_evidence(
        {
            "company_id": "company-id",
            "research_run_id": "run-id",
            "snapshot_id": "snapshot-id",
            "report_id": "report-id",
            "report_version": 1,
            "sources": [
                {"canonical_url": "https://example.test/record", "publisher": "example.test"}
            ],
            "findings": [{"verification_state": "supported"}, {"verification_state": "unverified"}],
            "usage": [{"provider": "openai", "estimated_cost": None}],
            "summary": "Do not copy report body into evidence.",
            "langsmith_trace_submitted": True,
            "langsmith_trace_id": "trace-id",
            "human_review_required": True,
            "legal_reliance_permitted": False,
        },
        {
            "verified": True,
            "workspace_id": WORKSPACE_ID,
            "research_run_id": "run-id",
            "counts": {"company": 1, "finding": 2, "source": 1, "report": 1},
            "usage": [
                {"provider": "openai", "operation": "structured_analysis", "succeeded": True}
            ],
        },
    )
    serialized = json.dumps(evidence)
    assert evidence["execution_status"] == "verified"
    assert evidence["verification_state_counts"] == {"supported": 1, "unverified": 1}
    assert evidence["langsmith_trace_verified"] is True
    assert "Do not copy report body" not in serialized
    assert "access_token" not in serialized


def test_safe_error_code_only_returns_bounded_code_and_not_response_message() -> None:
    response = httpx.Response(
        502,
        json={
            "error": {
                "code": "authentication_failed",
                "message": "Provider response included sensitive diagnostic data",
            }
        },
    )
    assert safe_error_code(response) == "authentication_failed"
    assert "sensitive diagnostic" not in repr(safe_error_code(response))


def test_safe_error_code_extracts_nested_fastapi_code_from_n8n_error() -> None:
    response = httpx.Response(
        500,
        json={
            "error": {
                "code": "http_error",
                "message": json.dumps(
                    {
                        "error": {
                            "code": "provider_request_failed",
                            "message": "provider response body must remain suppressed",
                        }
                    }
                ),
            }
        },
    )
    assert safe_error_code(response) == "provider_request_failed"
    assert "provider response body" not in repr(safe_error_code(response))


def test_n8n_disables_all_execution_data_saving() -> None:
    workflow = json.loads(
        (Path(__file__).resolve().parents[2] / "n8n" / "workflow.json").read_text()
    )
    settings = workflow["settings"]
    assert settings["saveDataErrorExecution"] == "none"
    assert settings["saveDataSuccessExecution"] == "none"
    assert settings["saveManualExecutions"] is False
    assert settings["saveExecutionProgress"] is False
