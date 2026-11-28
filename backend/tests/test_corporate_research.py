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
from app.services.charge_data import (
    is_explicit_legal_entity_name,
    redact_sensitive_financial_details,
)
from app.services.corporate_research import (
    EvidenceMaterial,
    ModelAnalysis,
    ModelFinding,
    ResearchExecutionError,
    UsageEvent,
    _analysis_schema,
    _charge_item,
    _companies_house_charges,
    _companies_house_filing_history,
    _companies_house_governance_collection,
    _companies_house_insolvency,
    _filing_history_item,
    _finish_trace,
    _governance_item,
    _insolvency_case,
    _is_error_page_excerpt,
    _json_request,
    _match_companies_house_candidate,
    _normal_name,
    _normalized_source_url,
    _openai_error_code,
    _registry_research,
    _safe_url,
    _source_matches_company_identity,
    _web_research,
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


def test_verbatim_quote_presence_does_not_establish_semantic_support_or_model_confidence() -> None:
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

    assert actual[0]["verification_state"] == "unverified"
    assert actual[0]["source_indexes"] == [0]
    assert actual[0]["quote_hashes"][0]
    assert actual[0]["confidence"] is None
    assert actual[0]["evidence_quality"]["quote_presence"] == "present"
    assert actual[0]["evidence_quality"]["semantic_support"] == "not_assessed"
    assert actual[1]["verification_state"] == "unverified"
    assert actual[1]["confidence"] is None


def test_conflict_requires_two_distinct_verbatim_sources() -> None:
    sources = [
        EvidenceMaterial(
            "https://one.example/a",
            "One",
            "one.example",
            "public_web",
            "Company status: active as of 2026.",
        ),
        EvidenceMaterial(
            "https://two.example/b",
            "Two",
            "two.example",
            "public_web",
            "Company status: dissolved in 2025.",
        ),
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
    assert actual[0]["confidence"] is None
    assert (
        actual[0]["evidence_quality"]["semantic_support"]
        == "model_asserted_conflict_pending_review"
    )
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
    assert actual[0]["evidence_quality"]["semantic_support"] == "not_assessed"


def test_source_urls_preserve_safe_query_and_reject_embedded_credentials() -> None:
    assert _safe_url("https://news.example/story?company=01234567#section") == (
        "https://news.example/story?company=01234567#section"
    )
    assert _safe_url("https://news.example/story?token=secret&company=01234567") == (
        "https://news.example/story?company=01234567"
    )
    assert (
        _safe_url("https://news.example/story#access_token=secret") == "https://news.example/story"
    )
    assert _safe_url("https://user:password@news.example/story") is None
    assert _safe_url("javascript:alert(1)") is None
    assert _safe_url("https://news.example:invalid/story") is None


def test_third_party_source_requires_exact_company_identity() -> None:
    company = {"name": "Tesco Atrato Depot Propco Limited", "register_id": "12345678"}

    assert _source_matches_company_identity(
        "Tesco Atrato Depot Propco Limited - acquisition",
        "Synthetic acquisition report.",
        company,
    )
    assert _source_matches_company_identity("Company details", "Company number: 12345678", company)
    assert not _source_matches_company_identity(
        "Tesco Atrato Depot Propco Limited", "Company number: 87654321", company
    )
    assert not _source_matches_company_identity(
        "Tesco Atrato Depot Limited", "Synthetic acquisition report.", company
    )


@pytest.mark.parametrize(
    ("title", "excerpt"),
    [
        ("Company not found", "We could not find this company."),
        ("Synthetic listing", "This page is currently unavailable."),
        ("Page not found - 404", "The requested page does not exist."),
    ],
)
def test_explicit_error_page_excerpts_are_rejected(title: str, excerpt: str) -> None:
    assert _is_error_page_excerpt(title, excerpt)


def test_error_page_and_wrong_entity_search_results_are_not_selected(monkeypatch) -> None:
    async def fake_json_request(_client, **_kwargs):
        return {
            "results": [
                {
                    "url": "https://bad.example/company",
                    "title": "Company not found",
                    "content": "Company not found.",
                },
                {
                    "url": "https://other.example/company",
                    "title": "Tesco Atrato Holdings Limited",
                    "content": "Company number: 87654321",
                },
                {
                    "url": "https://valid.example/report",
                    "title": "Tesco Atrato Depot Propco Limited",
                    "content": "Company number: 12345678. Synthetic report content.",
                },
                {
                    "url": "https://www.valid.example/report/?utm_source=copy#top",
                    "title": "Tesco Atrato Depot Propco Limited",
                    "content": "Company number: 12345678. Synthetic duplicate report content.",
                },
            ]
        }, UsageEvent("tavily", "public_web_search", True, 1)

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    settings = Settings(_env_file=None, tavily_api_key=SecretStr("synthetic-key"))
    sources, _event = asyncio.run(
        _web_research(
            {"name": "Tesco Atrato Depot Propco Limited", "register_id": "12345678"},
            settings,
        )
    )

    assert [source.canonical_url for source in sources] == ["https://valid.example/report"]


def test_url_normalization_deduplicates_tracking_and_host_aliases_without_mutating_original() -> (
    None
):
    original = "https://www.Example.test/report/?utm_source=mail&id=7#section"
    assert _normalized_source_url(original) == "https://example.test/report?id=7"
    assert original == "https://www.Example.test/report/?utm_source=mail&id=7#section"


def test_official_registry_status_disagreement_is_retained():
    company = {
        "name": "Synthetic Example Limited",
        "register_id": "01234567",
        "legal_form": "ltd",
        "status": "active",
        "incorporation_date": "2001-02-03",
    }
    official = _source(
        "https://find-and-update.company-information.service.gov.uk/company/01234567",
        json.dumps(company, ensure_ascii=False, sort_keys=True),
    )
    official = EvidenceMaterial(
        canonical_url=official.canonical_url,
        title=official.title,
        publisher="Companies House",
        source_type="official_registry",
        excerpt=official.excerpt,
    )
    third_party = EvidenceMaterial(
        "https://aggregator.example/synthetic",
        "Aggregator",
        "aggregator.example",
        "public_web",
        "Company number 01234567. Company status: dissolved.",
    )
    analysis_claim = ModelFinding(
        claim="The company is dissolved.",
        category="status",
        verification_state="conflicting",
        evidence=[
            {
                "source_index": 0,
                "quote": '"status": "active"',
            },
            {
                "source_index": 1,
                "quote": "Company number 01234567. Company status: dissolved.",
            },
        ],
    )

    findings = classify_model_findings(
        [analysis_claim],
        [official, third_party],
        company=company,
    )

    assert any(
        "dissolved" in item["claim"] and item["verification_state"] == "conflicting"
        for item in findings
    )
    assert any(
        item["evidence_quality"]["semantic_support"] == "model_asserted_conflict_pending_review"
        for item in findings
        if "dissolved" in item["claim"]
    )
    assert any("registration number is 01234567" in item["claim"] for item in findings)
    assert any("status as active" in item["claim"] for item in findings)


def test_registry_name_normalization_preserves_unicode_identity() -> None:
    assert _normal_name("Müller GmbH") != _normal_name("Muller GmbH")


def test_companies_house_matching_prefers_one_exact_registered_name() -> None:
    candidate, error = _match_companies_house_candidate(
        [
            {"title": "KINGFISHER PLC", "company_number": "01664812"},
            {"title": "KINGFISHER LIMITED PARTNERSHIP", "company_number": "LP014957"},
        ],
        "Kingfisher PLC",
    )

    assert error is None
    assert candidate is not None
    assert candidate["company_number"] == "01664812"


def test_companies_house_matching_reports_ambiguous_exact_legal_names() -> None:
    candidate, error = _match_companies_house_candidate(
        [
            {"title": "KINGFISHER PLC", "company_number": "01664812"},
            {"title": "KINGFISHER PLC", "company_number": "09999999"},
        ],
        "Kingfisher PLC",
    )

    assert candidate is None
    assert error == "registry_match_ambiguous"


def test_companies_house_matching_never_auto_selects_suffixless_company() -> None:
    candidate, error = _match_companies_house_candidate(
        [{"title": "TESCO PLC", "company_number": "00445790"}],
        "Tesco",
    )

    assert candidate is None
    assert error == "registry_match_not_found"


def test_companies_house_auth_header_is_sent_on_search_and_profile(monkeypatch) -> None:
    calls = []

    async def fake_json_request(_client, *, operation, headers, params=None, **_kwargs):
        calls.append((operation, headers, params))
        event = UsageEvent(
            provider="companies_house",
            operation=operation,
            succeeded=True,
            latency_ms=1,
        )
        if operation == "company_search":
            return {"items": [{"title": "Tesco PLC", "company_number": "00445790"}]}, event
        if operation in {"company_officers", "company_persons-with-significant-control"}:
            return {"items": [], "total_results": 0}, event
        if operation == "company_filing_history":
            return {
                "items": [],
                "total_count": 0,
                "filing_history_status": "filing-history-available",
            }, event
        if operation == "company_charges":
            return {"items": [], "total_count": 0}, event
        if operation == "company_insolvency":
            return {"cases": [], "status": "no-insolvency-information"}, event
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
    assert [operation for operation, _, _ in calls] == [
        "company_search",
        "company_profile",
        "company_officers",
        "company_persons-with-significant-control",
        "company_filing_history",
        "company_charges",
        "company_insolvency",
    ]
    assert all(headers.get("Authorization") == expected for _, headers, _ in calls)
    assert calls[0][2] == {"q": "Tesco PLC", "items_per_page": "20"}


def test_companies_house_research_uses_explicit_registration_number(monkeypatch) -> None:
    async def fake_json_request(_client, *, operation, url, **_kwargs):
        if operation != "company_profile":
            if operation == "company_filing_history":
                payload = {
                    "items": [],
                    "total_count": 0,
                    "filing_history_status": "filing-history-available",
                }
            elif operation == "company_charges":
                payload = {"items": [], "total_count": 0}
            elif operation == "company_insolvency":
                payload = {"cases": [], "status": "no-insolvency-information"}
            else:
                payload = {"items": [], "total_results": 0}
            return payload, UsageEvent("companies_house", operation, True, 1)
        assert url.endswith("/company/01471587")
        return {
            "company_name": "VODAFONE LIMITED",
            "company_number": "01471587",
            "company_status": "active",
            "type": "ltd",
            "date_of_creation": "1979-01-01",
        }, UsageEvent("companies_house", operation, True, 1)

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    settings = Settings(_env_file=None, companies_house_api_key=SecretStr("synthetic-key"))

    company, _source, events, registry_profile = asyncio.run(
        _registry_research("VODAFONE LIMITED", "GB", settings, company_number="01471587")
    )

    assert company["name"] == "VODAFONE LIMITED"
    assert company["register_id"] == "01471587"
    assert [event.operation for event in events] == [
        "company_profile",
        "company_officers",
        "company_persons-with-significant-control",
        "company_filing_history",
        "company_charges",
        "company_insolvency",
    ]
    assert registry_profile["source"]["provider"] == "Companies House"
    assert registry_profile["data"]["sic_codes"] == []


def test_companies_house_profile_mapping_captures_fields_and_governance_calls(
    monkeypatch,
) -> None:
    calls = []

    async def fake_json_request(_client, *, operation, url, **_kwargs):
        calls.append((operation, url))
        if operation != "company_profile":
            if operation == "company_filing_history":
                payload = {
                    "items": [],
                    "total_count": 0,
                    "filing_history_status": "filing-history-available",
                }
            elif operation == "company_charges":
                payload = {"items": [], "total_count": 0}
            elif operation == "company_insolvency":
                payload = {"cases": [], "status": "no-insolvency-information"}
            else:
                payload = {"items": [], "total_results": 0}
            return payload, UsageEvent("companies_house", operation, True, 1)
        return {
            "company_name": "SYNTHETIC EXAMPLE LIMITED",
            "company_number": "01234567",
            "company_status": "active",
            "type": "ltd",
            "date_of_creation": "2001-02-03",
            "registered_office_address": {
                "address_line_1": "10 Synthetic Road",
                "locality": "Bristol",
                "postal_code": "BS1 1AA",
                "country": "United Kingdom",
            },
            "sic_codes": ["62020", 42, None, "63110"],
            "previous_company_names": [
                {
                    "name": "OLD SYNTHETIC NAME LIMITED",
                    "effective_from": "1999-01-01",
                    "ceased_on": "2001-02-02",
                },
                {"unexpected": "ignored"},
            ],
            "accounts": {
                "accounting_reference_date": {"day": 31, "month": 12},
                "last_accounts": {"made_up_to": "2024-12-31", "type": "full"},
                "next_due": "2026-09-30",
                "next_made_up_to": "2025-12-31",
                "overdue": True,
            },
            "confirmation_statement": {
                "last_made_up_to": "2025-01-01",
                "next_due": "2026-01-15",
                "next_made_up_to": "2026-01-01",
                "overdue": False,
            },
            "links": {
                "self": "/company/01234567",
                "filing_history": "/company/01234567/filing-history",
                "officers": "https://api.company-information.service.gov.uk/company/01234567/officers",
                "unsafe": "https://attacker.example/collect",
                "bad_shape": {"url": "unexpected"},
            },
        }, UsageEvent("companies_house", operation, True, 1)

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    settings = Settings(_env_file=None, companies_house_api_key=SecretStr("synthetic-key"))
    company, registry_source, events, registry_profile = asyncio.run(
        _registry_research("SYNTHETIC EXAMPLE LIMITED", "GB", settings, company_number="01234567")
    )

    assert calls == [
        ("company_profile", "https://api.company-information.service.gov.uk/company/01234567"),
        (
            "company_officers",
            "https://api.company-information.service.gov.uk/company/01234567/officers",
        ),
        (
            "company_persons-with-significant-control",
            "https://api.company-information.service.gov.uk/company/01234567/persons-with-significant-control",
        ),
        (
            "company_filing_history",
            "https://api.company-information.service.gov.uk/company/01234567/filing-history",
        ),
        (
            "company_charges",
            "https://api.company-information.service.gov.uk/company/01234567/charges",
        ),
        (
            "company_insolvency",
            "https://api.company-information.service.gov.uk/company/01234567/insolvency",
        ),
    ]
    assert len(events) == 6
    assert company["name"] == "SYNTHETIC EXAMPLE LIMITED"
    assert registry_source.canonical_url.endswith("/company/01234567")
    assert {
        key: value
        for key, value in registry_profile["data"].items()
        if key not in {"governance", "filings", "risk"}
    } == {
        "company_status": "active",
        "legal_form": "ltd",
        "incorporation_date": "2001-02-03",
        "registered_office_address": {
            "address_line_1": "10 Synthetic Road",
            "locality": "Bristol",
            "postal_code": "BS1 1AA",
            "country": "United Kingdom",
        },
        "sic_codes": ["62020", "63110"],
        "previous_company_names": [
            {
                "name": "OLD SYNTHETIC NAME LIMITED",
                "effective_from": "1999-01-01",
                "ceased_on": "2001-02-02",
            }
        ],
        "accounts": {
            "accounting_reference_date": {"day": 31, "month": 12},
            "last_accounts": {
                "made_up_to": "2024-12-31",
                "period_start_on": None,
                "period_end_on": None,
                "type": "full",
            },
            "next_due": "2026-09-30",
            "next_made_up_to": "2025-12-31",
            "overdue": True,
        },
        "confirmation_statement": {
            "last_made_up_to": "2025-01-01",
            "next_due": "2026-01-15",
            "next_made_up_to": "2026-01-01",
            "overdue": False,
        },
        "links": {
            "self": "/company/01234567",
            "filing_history": "/company/01234567/filing-history",
            "officers": "https://api.company-information.service.gov.uk/company/01234567/officers",
        },
    }
    assert registry_profile["data"]["governance"]["officers"]["status"] == "confirmed_empty"
    assert (
        registry_profile["data"]["governance"]["significant_control"]["status"] == "confirmed_empty"
    )
    assert registry_profile["data"]["filings"]["status"] == "confirmed_empty"
    assert registry_profile["data"]["risk"]["charges"]["status"] == "confirmed_empty"
    assert registry_profile["data"]["risk"]["insolvency"]["status"] == "confirmed_empty"
    assert registry_profile["source"]["provider"] == "Companies House"
    assert registry_profile["source"]["canonical_url"] == registry_source.canonical_url
    assert datetime.fromisoformat(registry_profile["source"]["retrieved_at"]) is not None


def test_companies_house_profile_mapping_handles_missing_null_and_malformed_fields(
    monkeypatch,
) -> None:
    async def fake_json_request(_client, *, operation, **_kwargs):
        if operation != "company_profile":
            if operation == "company_filing_history":
                payload = {
                    "items": [],
                    "total_count": 0,
                    "filing_history_status": "filing-history-available",
                }
            elif operation == "company_charges":
                payload = {"items": [], "total_count": 0}
            elif operation == "company_insolvency":
                payload = {"cases": [], "status": "no-insolvency-information"}
            else:
                payload = {"items": [], "total_results": 0}
            return payload, UsageEvent("companies_house", operation, True, 1)
        return {
            "company_number": "01234567",
            "company_name": None,
            "company_status": ["unexpected"],
            "type": None,
            "date_of_creation": "not-a-date",
            "registered_office_address": ["malformed"],
            "sic_codes": "not-a-list",
            "previous_company_names": {"unexpected": True},
            "accounts": "malformed",
            "confirmation_statement": None,
            "links": ["malformed"],
        }, UsageEvent("companies_house", operation, True, 1)

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    settings = Settings(_env_file=None, companies_house_api_key=SecretStr("synthetic-key"))
    company, _source, events, registry_profile = asyncio.run(
        _registry_research("SYNTHETIC EXAMPLE LIMITED", "GB", settings, company_number="01234567")
    )

    assert company["name"] == "SYNTHETIC EXAMPLE LIMITED"
    assert len(events) == 6
    assert registry_profile["data"]["company_status"] is None
    assert registry_profile["data"]["legal_form"] is None
    assert registry_profile["data"]["incorporation_date"] is None
    assert registry_profile["data"]["registered_office_address"] is None
    assert registry_profile["data"]["sic_codes"] == []
    assert registry_profile["data"]["previous_company_names"] == []
    assert registry_profile["data"]["accounts"] is None
    assert registry_profile["data"]["confirmation_statement"] is None
    assert registry_profile["data"]["links"] == {}


def test_governance_retrieval_paginates_with_bounded_requests_and_minimizes_personal_data(
    monkeypatch,
) -> None:
    calls = []

    async def fake_json_request(_client, *, operation, params, **_kwargs):
        calls.append((operation, params.copy()))
        start = int(params["start_index"])
        if start == 0:
            items = [
                {
                    "name": "Synthetic Officer",
                    "officer_role": "director",
                    "appointed_on": "2021-03-04",
                    "resigned_on": None,
                    "date_of_birth": {"month": 1, "year": 1970},
                    "address": {"postal_code": "SENSITIVE"},
                    "links": {
                        "self": "/company/01234567/officers/abc",
                        "officer.appointments": "/officers/abc/appointments",
                    },
                }
            ]
        else:
            items = []
        return {"items": items, "total_results": len(items)}, UsageEvent(
            "companies_house", operation, True, 1
        )

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    result, events = asyncio.run(
        _companies_house_governance_collection(
            None, authorization="Basic synthetic", company_number="01234567", collection="officers"
        )
    )

    assert result["status"] == "complete"
    assert result["items"] == [
        {
            "name": "Synthetic Officer",
            "role": "director",
            "appointed_on": "2021-03-04",
            "resigned_on": None,
            "status": "current",
            "official_identifier": "abc",
            "links": {
                "self": "/company/01234567/officers/abc",
                "officer.appointments": "/officers/abc/appointments",
            },
        }
    ]
    assert "date_of_birth" not in result["items"][0] and "address" not in result["items"][0]
    assert len(calls) == len(events) == 1
    assert calls[0][1] == {"items_per_page": "100", "start_index": "0"}


def test_governance_collection_caps_pages_and_reports_incomplete_retrieval(monkeypatch) -> None:
    calls = []

    async def fake_json_request(_client, *, operation, params, **_kwargs):
        calls.append(int(params["start_index"]))
        start = int(params["start_index"])
        items = [
            {"name": f"Officer {start + index}", "officer_role": "director"} for index in range(100)
        ]
        return {"items": items, "total_results": 400}, UsageEvent(
            "companies_house", operation, True, 1
        )

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    result, events = asyncio.run(
        _companies_house_governance_collection(
            None, authorization="Basic synthetic", company_number="01234567", collection="officers"
        )
    )

    assert calls == [0, 100, 200]
    assert result["status"] == "incomplete"
    assert result["retrieval"]["pages"] == 3
    assert result["retrieval"]["item_count"] == 300
    assert len(events) == 3


def test_governance_collection_preserves_partial_data_when_later_page_is_rate_limited(
    monkeypatch,
) -> None:
    calls = 0

    async def fake_json_request(_client, *, operation, **_kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            return {
                "items": [{"name": "Synthetic Director", "officer_role": "director"}],
                "total_results": 101,
            }, UsageEvent("companies_house", operation, True, 1)
        raise ResearchExecutionError(
            429,
            "rate_limited",
            [UsageEvent("companies_house", operation, False, 1, error_code="rate_limited")],
        )

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    result, events = asyncio.run(
        _companies_house_governance_collection(
            None, authorization="Basic synthetic", company_number="01234567", collection="officers"
        )
    )

    assert result["status"] == "incomplete"
    assert len(result["items"]) == 1
    assert calls == 2
    assert [event.succeeded for event in events] == [True, False]


def test_psc_records_capture_control_statements_and_omit_address_and_birth_data() -> None:
    mapped = _governance_item(
        {
            "kind": "persons-with-significant-control-statement",
            "statement": "no-individual-or-entity-with-significant-control",
            "notified_on": "2024-04-05",
            "ceased_on": None,
            "date_of_birth": {"month": 4, "year": 1970},
            "address": {"postal_code": "SENSITIVE"},
            "links": {"self": "/company/01234567/persons-with-significant-control-statements/xyz"},
        },
        "persons-with-significant-control",
    )

    assert mapped == {
        "name": "No individual or entity with significant control has been identified",
        "entity_type": "persons-with-significant-control-statement",
        "natures_of_control": [],
        "notified_on": "2024-04-05",
        "ceased_on": None,
        "status": "current",
        "statement": True,
        "statement_type": "no-individual-or-entity-with-significant-control",
        "official_identifier": "xyz",
        "links": {"self": "/company/01234567/persons-with-significant-control-statements/xyz"},
    }


def test_governance_malformed_collection_is_unavailable_and_not_confirmed_empty(
    monkeypatch,
) -> None:
    async def fake_json_request(_client, *, operation, **_kwargs):
        return {"items": "unexpected"}, UsageEvent("companies_house", operation, True, 1)

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    result, events = asyncio.run(
        _companies_house_governance_collection(
            None, authorization="Basic synthetic", company_number="01234567", collection="officers"
        )
    )

    assert result["status"] == "unavailable"
    assert result["items"] == []
    assert len(events) == 1 and events[0].succeeded


def test_registry_governance_request_budget_is_six_across_both_endpoints(monkeypatch) -> None:
    calls = []

    async def fake_json_request(_client, *, operation, params=None, url, **_kwargs):
        if operation == "company_profile":
            return {
                "company_number": "01234567",
                "company_name": "Synthetic Example Limited",
                "company_status": "active",
                "type": "ltd",
                "date_of_creation": "2001-02-03",
            }, UsageEvent("companies_house", operation, True, 1)
        if operation == "company_filing_history":
            start = int(params["start_index"])
            items = [
                {
                    "date": "2025-01-01",
                    "category": "accounts",
                    "transaction_id": f"filing-{start + index}",
                }
                for index in range(100)
            ]
            return {
                "items": items,
                "total_count": 1000,
                "filing_history_status": "filing-history-available",
            }, UsageEvent("companies_house", operation, True, 1)
        if operation == "company_charges":
            return {"items": [], "total_count": 0}, UsageEvent(
                "companies_house", operation, True, 1
            )
        if operation == "company_insolvency":
            return {"cases": [], "status": "no-insolvency-information"}, UsageEvent(
                "companies_house", operation, True, 1
            )
        assert operation in {
            "company_officers",
            "company_persons-with-significant-control",
        }
        calls.append((operation, int(params["start_index"])))
        if operation == "company_officers":
            items = [
                {
                    "name": f"Synthetic Officer {int(params['start_index']) + index}",
                    "officer_role": "director",
                }
                for index in range(100)
            ]
        else:
            items = [
                {
                    "name": f"Synthetic Entity {int(params['start_index']) + index}",
                    "kind": "corporate-entity-person-with-significant-control",
                }
                for index in range(100)
            ]
        return {"items": items, "total_results": 400}, UsageEvent(
            "companies_house", operation, True, 1
        )

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    settings = Settings(_env_file=None, companies_house_api_key=SecretStr("synthetic-key"))
    _company, _source, events, _profile = asyncio.run(
        _registry_research("Synthetic Example Limited", "GB", settings, company_number="01234567")
    )

    governance_events = [
        event
        for event in events
        if event.operation in {"company_officers", "company_persons-with-significant-control"}
    ]
    corporate_events = [
        event
        for event in events
        if event.operation in {"company_filing_history", "company_charges", "company_insolvency"}
    ]
    assert len(governance_events) == len(calls) == 6
    assert len(corporate_events) == 6
    assert [event.operation for event in corporate_events].count("company_filing_history") == 4
    assert [event.operation for event in corporate_events].count("company_charges") == 1
    assert [event.operation for event in corporate_events].count("company_insolvency") == 1
    assert calls == [
        ("company_officers", 0),
        ("company_officers", 100),
        ("company_officers", 200),
        ("company_persons-with-significant-control", 0),
        ("company_persons-with-significant-control", 100),
        ("company_persons-with-significant-control", 200),
    ]


def test_filing_history_paginates_and_keeps_official_metadata(
    monkeypatch,
) -> None:
    calls = []

    async def fake_json_request(_client, *, operation, params, **_kwargs):
        assert operation == "company_filing_history"
        start = int(params["start_index"])
        calls.append(params.copy())
        items = [
            {
                "date": "2025-01-02",
                "category": "accounts",
                "description": f"Synthetic accounts filing {start + index}",
                "transaction_id": f"tx-{start + index}",
                "type": "AA",
                "subcategory": "full",
                "annotations": [
                    {
                        "annotation": "Legacy record details",
                        "description": "legacy",
                        "date": "2020-01-02",
                    }
                ],
                "description_values": {
                    "description": "Filing details",
                    "unsafe": {"nested": "ignored"},
                },
                "resolutions": [
                    {
                        "document_id": "registry-doc-1",
                        "description": "Resolution filed",
                        "type": "RES01",
                    }
                ],
                "links": {
                    "self": f"/company/01234567/filing-history/tx-{start + index}",
                    "document_metadata": (
                        "https://document-api.company-information.service.gov.uk/document/"
                        f"doc-{start + index}"
                    ),
                    "unsafe": "https://attacker.example/collect",
                },
            }
            for index in range(100 if start == 0 else 50)
        ]
        return {
            "items": items,
            "total_count": 150,
            "filing_history_status": "filing-history-available",
        }, UsageEvent("companies_house", operation, True, 1)

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    result, events = asyncio.run(
        _companies_house_filing_history(
            None, authorization="Basic synthetic", company_number="01234567", max_requests=4
        )
    )

    assert result["status"] == "complete"
    assert result["retrieval"]["total_count"] == 150
    assert result["retrieval"]["pages"] == 2
    assert len(result["items"]) == 150
    assert result["items"][0]["links"] == {
        "self": "/company/01234567/filing-history/tx-0",
        "document_metadata": "https://document-api.company-information.service.gov.uk/document/doc-0",
    }
    assert result["items"][0]["annotations"] == [
        {"annotation": "Legacy record details", "description": "legacy", "date": "2020-01-02"}
    ]
    assert result["items"][0]["description_values"] == {"description": "Filing details"}
    assert result["items"][0]["resolutions"][0]["document_id"] == "registry-doc-1"
    assert calls == [
        {"items_per_page": "100", "start_index": "0"},
        {"items_per_page": "100", "start_index": "100"},
    ]
    assert len(events) == 2


def test_filing_history_normalization_is_safe_for_missing_malformed_and_historical_fields() -> None:
    historical = _filing_history_item(
        {"transaction_id": "legacy-1", "description": "legacy", "type": "ANNOTATION"}
    )
    assert historical is not None
    assert historical["links"] == {}
    assert historical["description_values"] == {}
    assert historical["annotations"] == []
    assert historical["resolutions"] == []

    malformed = _filing_history_item(
        {
            "transaction_id": "bad-1",
            "annotations": "not-an-array",
            "description_values": ["not", "an", "object"],
            "resolutions": [{"document_id": "doc-2", "extra": "ignored"}, None],
            "links": {
                "document_metadata": "javascript:alert(1)",
                "self": "https://attacker.example/company/01234567/filing-history/x",
                "document": "https://find-and-update.company-information.service.gov.uk/company/01234567/filing-history/x/document?token=temporary",
            },
        }
    )
    assert malformed is not None
    assert malformed["annotations"] == []
    assert malformed["description_values"] == {}
    assert malformed["links"] == {
        "document": "https://find-and-update.company-information.service.gov.uk/company/01234567/filing-history/x/document"
    }
    assert "temporary" not in json.dumps(malformed["links"])
    assert malformed["resolutions"] == [{"document_id": "doc-2"}]


def test_filing_history_rate_limit_preserves_partial_records_and_accounts_failure(
    monkeypatch,
) -> None:
    calls = 0

    async def fake_json_request(_client, *, operation, **_kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            return {
                "items": [{"date": "2025-01-02", "transaction_id": "tx-1", "category": "accounts"}],
                "total_count": 101,
                "filing_history_status": "filing-history-available",
            }, UsageEvent("companies_house", operation, True, 1)
        raise ResearchExecutionError(
            429,
            "rate_limited",
            [UsageEvent("companies_house", operation, False, 1, error_code="rate_limited")],
        )

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    result, events = asyncio.run(
        _companies_house_filing_history(
            None, authorization="Basic synthetic", company_number="01234567", max_requests=4
        )
    )

    assert result["status"] == "incomplete"
    assert [item["transaction_id"] for item in result["items"]] == ["tx-1"]
    assert [event.succeeded for event in events] == [True, False]


def test_charges_and_insolvency_normalize_register_records_without_practitioner_addresses() -> None:
    charge = _charge_item(
        {
            "id": "charge-abc",
            "charge_number": 4,
            "status": "outstanding",
            "created_on": "2024-02-03",
            "delivered_on": "2024-02-05",
            "satisfied_on": None,
            "assests_ceased_released": None,
            "classification": [{"type": "nature-of-charge", "description": "Fixed charge"}],
            "particulars": [
                {
                    "type": "charged-property-description",
                    "description": "Synthetic business assets",
                    "contains_fixed_charge": True,
                }
            ],
            "secured_details": [
                {
                    "type": "obligations-secured",
                    "description": "Synthetic secured obligations",
                }
            ],
            "transactions": [
                {
                    "delivered_on": "2024-02-05",
                    "filing_type": "MR04",
                    "insolvency_case_number": "case-4",
                    "links": [
                        {
                            "filing": "/company/01234567/filing-history/tx-4",
                            "insolvency_case": "/company/01234567/insolvency/case-4",
                        }
                    ],
                }
            ],
            "persons_entitled": [{"name": "Unnecessary Person Detail"}],
            "links": [{"self": "/company/01234567/charges/charge-abc"}],
        }
    )
    case = _insolvency_case(
        {
            "number": "case-1",
            "type": "in-administration",
            "dates": [{"date": "2025-03-04", "type": "administration-started-on"}],
            "notes": ["Synthetic case note"],
            "practitioners": [
                {"name": "Unnecessary Practitioner", "address": [{"postal_code": "SENSITIVE"}]}
            ],
            "links": {"charge": "/company/01234567/charges/charge-abc"},
        }
    )

    assert charge is not None and charge["status"] == "outstanding"
    assert charge["created_on"] == "2024-02-03"
    assert charge["particulars"] == [
        {
            "type": "charged-property-description",
            "description": "Synthetic business assets",
            "contains_fixed_charge": True,
        }
    ]
    assert charge["secured_details"] == [
        {
            "type": "obligations-secured",
            "description": "Synthetic secured obligations",
        }
    ]
    assert charge["transactions"][0]["links"] == [
        {
            "filing": "/company/01234567/filing-history/tx-4",
            "insolvency_case": "/company/01234567/insolvency/case-4",
        }
    ]
    assert "persons_entitled" not in charge
    assert charge["corporate_entities_entitled"] == []
    assert case == {
        "case_number": "case-1",
        "type": "in-administration",
        "dates": [{"date": "2025-03-04", "type": "administration-started-on"}],
        "notes": ["Synthetic case note"],
        "links": {"charge": "/company/01234567/charges/charge-abc"},
    }


def test_charge_normalization_keeps_explicit_corporate_persons_entitled_and_redacts_financial_ids():
    charge = _charge_item(
        {
            "id": "charge-sensitive",
            "charge_number": 7,
            "persons_entitled": [
                {"name": "Example Trustee Limited"},
                {"name": "Individual Name"},
            ],
            "particulars": [
                {
                    "type": "brief-description",
                    "description": (
                        "Security over assets; sort code 12-34-56 and account number 123456789012"
                    ),
                }
            ],
            "secured_details": [
                {
                    "type": "obligations-secured",
                    "description": "IBAN GB29NWBK60161331926819 secures obligations",
                }
            ],
        }
    )

    assert charge is not None
    assert charge["corporate_entities_entitled"] == [
        {"name": "Example Trustee Limited", "registry_role": "person-entitled"}
    ]
    assert "12-34-56" not in charge["particulars"][0]["description"]
    assert "123456789012" not in charge["particulars"][0]["description"]
    assert "GB29NWBK60161331926819" not in charge["secured_details"][0]["description"]
    assert "[REDACTED]" in charge["particulars"][0]["description"]
    assert is_explicit_legal_entity_name("Example Trustee Limited")
    assert not is_explicit_legal_entity_name("Individual Name")


def test_financial_detail_redaction_is_recursive_and_labelled() -> None:
    value = {"description": ["Sort code: 12 34 56", {"text": "Bank account no. 123456789"}]}
    redacted = redact_sensitive_financial_details(value)
    assert "123456789" not in str(redacted)
    assert "12 34 56" not in str(redacted)


def test_unavailable_charge_and_insolvency_requests_are_distinguished_and_accounted(
    monkeypatch,
) -> None:
    async def fake_json_request(_client, *, operation, **_kwargs):
        raise ResearchExecutionError(
            502,
            "provider_unavailable",
            [UsageEvent("companies_house", operation, False, 1, error_code="provider_unavailable")],
        )

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    charges, charge_events = asyncio.run(
        _companies_house_charges(
            None, authorization="Basic synthetic", company_number="01234567", max_requests=1
        )
    )
    insolvency, insolvency_events = asyncio.run(
        _companies_house_insolvency(
            None, authorization="Basic synthetic", company_number="01234567", max_requests=1
        )
    )

    assert charges["status"] == insolvency["status"] == "unavailable"
    assert [event.operation for event in [*charge_events, *insolvency_events]] == [
        "company_charges",
        "company_insolvency",
    ]


def test_missing_registry_record_fields_are_unavailable_not_confirmed_empty(monkeypatch) -> None:
    async def missing_payload(client, *, provider, operation, method, url, headers, params=None):
        payload = {}  # A successful HTTP response without the collection is not proof of emptiness.
        return payload, UsageEvent("companies_house", operation, True, 1)

    monkeypatch.setattr("app.services.corporate_research._json_request", missing_payload)
    client = httpx.AsyncClient()
    try:
        filings, filing_events = asyncio.run(
            _companies_house_filing_history(
                client, authorization="Basic test", company_number="01234567", max_requests=6
            )
        )
        charges, charge_events = asyncio.run(
            _companies_house_charges(
                client, authorization="Basic test", company_number="01234567", max_requests=1
            )
        )
        insolvency, insolvency_events = asyncio.run(
            _companies_house_insolvency(
                client, authorization="Basic test", company_number="01234567", max_requests=1
            )
        )
    finally:
        asyncio.run(client.aclose())

    assert filings["status"] == "unavailable"
    assert charges["status"] == "unavailable"
    assert insolvency["status"] == "unavailable"
    assert [event.operation for event in [*filing_events, *charge_events, *insolvency_events]] == [
        "company_filing_history",
        "company_charges",
        "company_insolvency",
    ]


@pytest.mark.parametrize(
    ("items", "total_count", "expected_status"),
    [
        ([{"id": "charge-1", "charge_number": 1, "status": "outstanding"}], 2, "incomplete"),
        ([{"id": "charge-1", "charge_number": 1, "status": "outstanding"}], None, "incomplete"),
        ([{"id": "charge-1", "charge_number": 1, "status": "outstanding"}], 1, "complete"),
    ],
)
def test_single_page_charges_capture_requires_a_matching_provider_total(
    monkeypatch, items, total_count, expected_status
) -> None:
    async def fake_json_request(_client, *, operation, **_kwargs):
        assert operation == "company_charges"
        event = UsageEvent("companies_house", operation, True, 1)
        return {"items": items, "total_count": total_count}, event

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    result, events = asyncio.run(
        _companies_house_charges(
            None, authorization="Basic synthetic", company_number="01234567", max_requests=1
        )
    )

    assert result["status"] == expected_status
    assert result["retrieval"]["item_count"] == len(items)
    assert len(events) == 1


def test_companies_house_research_stops_on_ambiguous_name(monkeypatch) -> None:
    async def fake_json_request(_client, *, operation, **_kwargs):
        return {
            "items": [
                {"title": "KINGFISHER PLC", "company_number": "01664812"},
                {"title": "KINGFISHER PLC", "company_number": "09999999"},
            ]
        }, UsageEvent("companies_house", operation, True, 1)

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    settings = Settings(_env_file=None, companies_house_api_key=SecretStr("synthetic-key"))

    with pytest.raises(ResearchExecutionError) as captured:
        asyncio.run(_registry_research("Kingfisher PLC", "GB", settings))

    assert captured.value.status_code == 409
    assert captured.value.error_code == "registry_match_ambiguous"
    assert [event.operation for event in captured.value.usage_events] == ["company_search"]


def test_companies_house_research_reports_not_found_without_profile_lookup(monkeypatch) -> None:
    async def fake_json_request(_client, *, operation, **_kwargs):
        return {"items": [{"title": "TESCO PLC", "company_number": "00445790"}]}, UsageEvent(
            "companies_house", operation, True, 1
        )

    monkeypatch.setattr("app.services.corporate_research._json_request", fake_json_request)
    settings = Settings(_env_file=None, companies_house_api_key=SecretStr("synthetic-key"))

    with pytest.raises(ResearchExecutionError) as captured:
        asyncio.run(_registry_research("Tesko", "GB", settings))

    assert captured.value.status_code == 404
    assert captured.value.error_code == "registry_match_not_found"
    assert [event.operation for event in captured.value.usage_events] == ["company_search"]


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

    def check_object(node: dict) -> None:
        assert node["additionalProperties"] is False
        assert set(node["required"]) == set(node["properties"])
        for value in node["properties"].values():
            check_schema(value)

    def check_schema(node: dict) -> None:
        allowed = {"type", "enum", "properties", "required", "additionalProperties", "items"}
        assert set(node) <= allowed
        node_type = node["type"]
        if isinstance(node_type, list):
            assert len(node_type) == 2 and "null" in node_type
            supported = {"string", "number", "integer", "boolean", "object", "array"}
            assert all(item in supported for item in node_type if item != "null")
        elif node_type == "object":
            check_object(node)
        elif node_type == "array":
            check_schema(node["items"])

    check_object(schema)
    assert set(schema["required"]) == {"summary", "findings"}
    assert "confidence" not in schema["properties"]["findings"]["items"]["properties"]


def test_openai_research_model_is_configurable_and_defaults_to_available_model() -> None:
    assert Settings(_env_file=None).openai_research_model == "gpt-4o-mini"
    assert (
        Settings(_env_file=None, openai_research_model="model-from-env").openai_research_model
        == "model-from-env"
    )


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


def test_corporate_research_emits_stage_events_only_as_stages_run(monkeypatch) -> None:
    async def fake_start_trace(*_args, **_kwargs):
        return None, None, datetime.now(UTC)

    async def fake_finish_trace(*_args, **_kwargs):
        return False

    async def fake_registry(*_args, **_kwargs):
        return (
            {"name": "Synthetic Example Ltd", "jurisdiction": "GB", "register_id": "TEST-1"},
            _source("https://registry.example/record", "Synthetic registry record."),
            [UsageEvent("companies_house", "company_search", True, 1)],
            None,
        )

    async def fake_web(*_args, **_kwargs):
        source = _source("https://news.example/item", "Synthetic public source material.")
        usage = UsageEvent("tavily", "public_web_search", True, 1)
        return [source], usage

    async def fake_analysis(*_args, **_kwargs):
        return ModelAnalysis(summary="Synthetic analysis summary.", findings=[]), UsageEvent(
            "openai", "structured_analysis", True, 1
        )

    monkeypatch.setattr("app.services.corporate_research._start_trace", fake_start_trace)
    monkeypatch.setattr("app.services.corporate_research._registry_research", fake_registry)
    monkeypatch.setattr("app.services.corporate_research._web_research", fake_web)
    monkeypatch.setattr("app.services.corporate_research._openai_analysis", fake_analysis)
    monkeypatch.setattr("app.services.corporate_research._finish_trace", fake_finish_trace)
    settings = Settings(
        _env_file=None,
        companies_house_api_key=SecretStr("synthetic"),
        tavily_api_key=SecretStr("synthetic"),
        openai_api_key=SecretStr("synthetic"),
    )
    events = []

    result = asyncio.run(
        execute_corporate_research(
            "Synthetic Example Ltd",
            "GB",
            settings,
            progress_callback=lambda *args: events.append(args),
        )
    )

    assert result.company["register_id"] == "TEST-1"
    assert [payload for event, payload in events if event == "stage"] == [
        {"stage": "registry", "state": "running"},
        {"stage": "registry", "state": "completed", "result_count": 1},
        {"stage": "public_sources", "state": "running"},
        {"stage": "public_sources", "state": "completed", "result_count": 1},
        {"stage": "structured_analysis", "state": "running"},
        {"stage": "structured_analysis", "state": "completed", "finding_count": 0},
    ]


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
