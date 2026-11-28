import hashlib
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.api import research as research_api
from app.api.dependencies import WorkspaceContext
from app.models import ApiUsage, Company, CorporateChange, ResearchRun, Source
from app.services.corporate_research import (
    CorporateResearchMaterial,
    EvidenceMaterial,
    UsageEvent,
)


def test_intelligence_persistence_resolves_only_current_run_source_identifiers() -> None:
    source_id = uuid.uuid4()
    source = SimpleNamespace(
        id=source_id,
        canonical_url="https://registry.example/company/01234567",
        title="Synthetic official registry record",
        publisher="Registry",
        source_type="official_registry",
        retrieved_at=datetime.now(UTC),
    )
    payload = {
        "intelligence_schema_version": 1,
        "executive_summary": {
            "text": "Synthetic summary",
            "source_indexes": [0],
            "quote_hashes": {"0": "abc"},
            "evidence_anchor_ids": {"0": ["registry.identity.registration_identifier"]},
            "evidence_field_paths": {"0": ["identity.registration_identifier"]},
        },
        "due_diligence_observations": [
            {
                "title": "Synthetic observation",
                "source_indexes": [0, 99],
                "quote_hashes": {"0": "def"},
            },
        ],
    }

    persisted = research_api._persisted_intelligence(payload, [source])
    references = persisted["executive_summary"]["evidence"]

    assert [item["source_id"] for item in references] == [str(source_id)]
    assert references[0]["canonical_url"] == source.canonical_url
    assert references[0]["quote_sha256"] == "abc"
    assert references[0]["evidence_anchor_ids"] == ["registry.identity.registration_identifier"]
    assert references[0]["field_paths"] == ["identity.registration_identifier"]
    assert persisted["due_diligence_observations"][0]["evidence"][0]["source_id"] == str(source_id)
    assert "source_indexes" not in persisted["executive_summary"]
    assert payload["executive_summary"]["source_indexes"] == [0], "Input material remains immutable"


def test_historical_intelligence_evidence_is_preserved_without_inventing_anchors() -> None:
    historical_evidence = [{
        "source_id": "legacy-source-id",
        "canonical_url": "https://legacy.example/report",
        "title": "Historical source",
        "publisher": "Legacy publisher",
        "source_type": "public_web",
        "retrieved_at": None,
        "quote_sha256": "legacy-hash",
    }]
    payload = {
        "intelligence_schema_version": 1,
        "executive_summary": {"text": "Historical summary", "evidence": historical_evidence},
        "corporate_developments": [
            {"title": "Old report", "evidence": historical_evidence}
        ],
    }

    persisted = research_api._persisted_intelligence(payload, [])

    assert persisted["executive_summary"]["evidence"] == historical_evidence
    assert persisted["corporate_developments"][0]["evidence"] == historical_evidence
    assert "evidence_anchor_ids" not in persisted["executive_summary"]["evidence"][0]


def test_registry_only_fallback_report_is_not_labelled_as_ai_analysis() -> None:
    material = SimpleNamespace(
        analysis_mode="registry_only_fallback",
        summary_origin="official_registry",
        summary="Companies House records Synthetic Example Limited.",
    )

    body = research_api._research_report_body(material)

    assert body.startswith("Registry-only fallback — AI analysis unavailable")
    assert "deterministic facts mapped from captured official registry fields" in body
    assert "AI-generated summary" not in body


def test_persistence_log_fields_keep_only_safe_database_diagnostics() -> None:
    class OriginalError(Exception):
        sqlstate = "42501"
        diag = SimpleNamespace(table_name="finding_sources")

    class DatabaseError(Exception):
        orig = OriginalError("details may include SQL values")

    fields = research_api._safe_persistence_log_fields(DatabaseError("sensitive message"))

    assert fields == {
        "error_code": "persistence_failed",
        "exception_type": "DatabaseError",
        "sqlstate": "42501",
        "database_relation": "finding_sources",
    }
    assert "sensitive message" not in repr(fields)


class FakeSession:
    def __init__(self) -> None:
        self.pending = []
        self.scalar_calls = []
        self.added = []

    def scalar(self, statement):
        self.scalar_calls.append(statement)
        return None

    def add(self, value) -> None:
        self.pending.append(value)
        self.added.append(value)

    def flush(self) -> None:
        for value in self.pending:
            if hasattr(value, "id") and value.id is None:
                value.id = uuid.uuid4()
        self.pending.clear()


@pytest.mark.parametrize("execution_path", ["application", "n8n"])
def test_persist_research_records_fallback_usage_and_preserves_registry_profile(
    monkeypatch, execution_path
) -> None:
    workspace_id = uuid.uuid4()
    user_id = uuid.uuid4()
    source_indexes = [1]
    quote = "A synthetic quotation retained only as a hash in the test."
    quote_hash = hashlib.sha256(quote.encode()).hexdigest()
    captured_findings = []
    captured_snapshot_data = []
    captured_report_bodies = []

    def create_finding(_session, _workspace_id, _run_id, payload):
        captured_findings.append(payload)
        return SimpleNamespace(id=uuid.uuid4())

    monkeypatch.setattr(research_api.research_repository, "create_finding", create_finding)
    monkeypatch.setattr(research_api.snapshot_repository, "lock_company", lambda *_args: None)
    monkeypatch.setattr(research_api.snapshot_repository, "latest", lambda *_args: None)
    monkeypatch.setattr(
        research_api.snapshot_repository,
        "create",
        lambda *_args, **kwargs: (
            captured_snapshot_data.append(kwargs["data"]) or SimpleNamespace(id=uuid.uuid4())
        ),
    )
    monkeypatch.setattr(
        research_api.report_repository,
        "create",
        lambda *_args, **_kwargs: (
            captured_report_bodies.append(_args[-1].body)
            or SimpleNamespace(id=uuid.uuid4())
        ),
    )

    now = datetime.now(UTC)
    material = CorporateResearchMaterial(
        company={
            "name": "Synthetic Persistence Fixture Ltd",
            "jurisdiction": "GB",
            "register_id": "SYNTHETIC-ONLY",
            "legal_form": None,
            "status": "synthetic-test-only",
            "incorporation_date": None,
        },
        sources=[
            EvidenceMaterial(
                "https://example.invalid/registry",
                "Synthetic registry source",
                "Synthetic publisher",
                "official_registry",
                "Synthetic content is not persisted.",
            ),
            EvidenceMaterial(
                "https://example.invalid/public",
                "Synthetic public source",
                "Synthetic publisher",
                "public_web",
                quote,
            ),
        ],
        findings=[
            {
                "claim": "Synthetic test claim",
                "category": "other",
                "verification_state": "supported",
                "confidence": 0.9,
                "reasoning": "Synthetic test only.",
                "source_indexes": source_indexes,
                "quote_hashes": {1: quote_hash},
            },
            {
                "claim": "Synthetic registry fact",
                "category": "identity",
                "verification_state": "supported",
                "confidence": None,
                "reasoning": "Mapped from an official registry field.",
                "source_indexes": [0],
                "quote_hashes": {},
                "evidence_anchor_ids": {
                    "0": ["registry.identity.registration_identifier"]
                },
            },
        ],
        summary="Synthetic persistence test only.",
        usage_events=[
            UsageEvent(
                "openai",
                "structured_analysis",
                False,
                15,
                usage_unit="tokens",
                usage_quantity=6455,
                input_tokens=5597,
                output_tokens=858,
                error_code="invalid_structured_response:pydantic:findings.item.evidence.source_index",
            )
        ],
        trace_submitted=False,
        trace_id=None,
        started_at=now,
        finished_at=now,
        registry_profile={
            "data": {"registered_office_address": {"locality": "Synthetic City"}},
            "source": {
                "provider": "Companies House",
                "canonical_url": "https://api.company-information.service.gov.uk/company/SYNTHETIC-ONLY",
                "retrieved_at": now.isoformat(),
            },
        },
        intelligence={
            "intelligence_schema_version": 2,
            "analysis_mode": "registry_only_fallback",
            "executive_summary": {
                "text": "Synthetic executive summary.",
                "source_indexes": [1],
                "quote_hashes": {"1": quote_hash},
            },
            "due_diligence_observations": [
                {
                    "title": "Synthetic observation",
                    "detail": "Synthetic only.",
                    "source_indexes": [1],
                    "quote_hashes": {"1": quote_hash},
                }
            ],
        },
        summary_origin="official_registry",
        analysis_mode="registry_only_fallback",
    )
    session = FakeSession()

    research_api._persist_research(
        WorkspaceContext(user_id=user_id, workspace_id=workspace_id, session=session),
        material,
        execution_path=execution_path,
    )

    assert len(captured_findings) == 2
    quote_payload = next(
        item for item in captured_findings if "quote-sha256" in str(item.source_locators)
    )
    anchor_payload = next(
        item for item in captured_findings if "registry-anchors" in str(item.source_locators)
    )
    assert len(quote_payload.source_locators) == 1
    assert set(quote_payload.source_locators).issubset(quote_payload.sources)
    assert next(iter(quote_payload.source_locators.values())) == f"quote-sha256:{quote_hash}"
    assert next(iter(anchor_payload.source_locators.values())) == (
        "registry-anchors:registry.identity.registration_identifier"
    )
    persisted_company = next(record for record in session.added if isinstance(record, Company))
    persisted_run = next(record for record in session.added if isinstance(record, ResearchRun))
    assert persisted_company.registered_address == {"locality": "Synthetic City"}
    assert persisted_run.trigger == execution_path
    assert captured_snapshot_data[0]["snapshot_schema_version"] == 7
    assert (
        captured_snapshot_data[0]["analysis_quality"]["summary_semantic_support"] == "not_assessed"
    )
    assert captured_snapshot_data[0]["registry_profile"]["source"]["provider"] == "Companies House"
    persisted_intelligence = captured_snapshot_data[0]["intelligence"]
    persisted_source = next(
        record
        for record in session.added
        if isinstance(record, Source) and record.canonical_url.endswith("/public")
    )
    assert persisted_intelligence["intelligence_schema_version"] == 2
    assert persisted_intelligence["executive_summary"]["evidence"][0]["source_id"] == str(
        persisted_source.id
    )
    assert persisted_intelligence["executive_summary"]["evidence"][0]["quote_sha256"] == quote_hash
    assert "source_indexes" not in persisted_intelligence["executive_summary"]
    assert persisted_intelligence["analysis_mode"] == "registry_only_fallback"
    assert captured_report_bodies[0].startswith("Registry-only fallback — AI analysis unavailable")
    failed_usage = next(record for record in session.added if isinstance(record, ApiUsage))
    assert failed_usage.succeeded is False
    assert (failed_usage.input_tokens, failed_usage.output_tokens) == (5597, 858)
    assert failed_usage.error_code.startswith("invalid_structured_response:pydantic:")
    # The only scalar query is the workspace-scoped company lookup; persisted links
    # receive their locator on INSERT, so no UPDATE permission is required.
    assert len(session.scalar_calls) == 1


def test_repeated_research_aggregates_multiple_diffs_for_existing_company(monkeypatch) -> None:
    workspace_id = uuid.uuid4()
    user_id = uuid.uuid4()
    company_id = uuid.uuid4()
    previous_snapshot_id = uuid.uuid4()
    company = Company(
        id=company_id,
        workspace_id=workspace_id,
        jurisdiction="GB",
        register_id="06969533",
        name="Synthetic Existing Company Limited",
        legal_form="ltd",
        status="active",
    )

    class ExistingCompanySession(FakeSession):
        def scalar(self, statement):
            self.scalar_calls.append(statement)
            return company

    previous_snapshot = SimpleNamespace(
        id=previous_snapshot_id,
        data={
            "snapshot_schema_version": 2,
            "jurisdiction": "GB",
            "register_id": "06969533",
            "name": "Synthetic Existing Company Limited",
            "legal_form": "ltd",
            "status": "active",
            "incorporation_date": "2000-01-01",
            "source_urls": ["https://source.example/old"],
            "registry_profile": {
                "data": {
                    "company_status": "active",
                    "legal_form": "ltd",
                    "incorporation_date": "2000-01-01",
                    "sic_codes": ["62020"],
                    "registered_office_address": {"locality": "Oldtown"},
                },
                "source": {
                    "provider": "Companies House",
                    "canonical_url": "https://registry.example/06969533",
                    "retrieved_at": "2026-11-27T12:00:00+00:00",
                },
            },
        },
    )
    captured_snapshot = {}
    monkeypatch.setattr(research_api.snapshot_repository, "lock_company", lambda *_args: None)
    monkeypatch.setattr(
        research_api.snapshot_repository,
        "latest",
        lambda *_args: previous_snapshot,
    )

    def create_snapshot(_session, **kwargs):
        captured_snapshot.update(kwargs["data"])
        return SimpleNamespace(id=uuid.uuid4())

    monkeypatch.setattr(research_api.snapshot_repository, "create", create_snapshot)
    monkeypatch.setattr(
        research_api.report_repository,
        "create",
        lambda *_args, **_kwargs: SimpleNamespace(id=uuid.uuid4()),
    )

    now = datetime.now(UTC)
    material = CorporateResearchMaterial(
        company={
            "name": "Synthetic Existing Company Limited",
            "jurisdiction": "GB",
            "register_id": "06969533",
            "legal_form": "ltd",
            "status": "dissolved",
            "incorporation_date": "2000-01-01",
        },
        sources=[
            EvidenceMaterial(
                "https://source.example/new",
                "Synthetic registry source",
                "Companies House",
                "official_registry",
                "Synthetic fixture only.",
            )
        ],
        findings=[],
        summary="Synthetic repeated research fixture.",
        usage_events=[],
        trace_submitted=False,
        trace_id=None,
        started_at=now,
        finished_at=now,
        registry_profile={
            "data": {
                "company_status": "dissolved",
                "legal_form": "ltd",
                "incorporation_date": "2000-01-01",
                "sic_codes": ["63110"],
                "registered_office_address": {"locality": "Newtown"},
            },
            "source": {
                "provider": "Companies House",
                "canonical_url": "https://registry.example/06969533",
                "retrieved_at": now.isoformat(),
            },
        },
    )
    session = ExistingCompanySession()

    research_api._persist_research(
        WorkspaceContext(user_id=user_id, workspace_id=workspace_id, session=session),
        material,
    )

    changes = [record for record in session.added if isinstance(record, CorporateChange)]
    assert captured_snapshot["source_urls"] == ["https://source.example/new"]
    assert len(changes) == 1
    assert changes[0].company_id == company_id
    assert changes[0].from_snapshot_id == previous_snapshot_id
    assert changes[0].summary == "4 profile fields changed"
    assert changes[0].details["difference_count"] == 4
    assert len(changes[0].details["differences"]) == 4
