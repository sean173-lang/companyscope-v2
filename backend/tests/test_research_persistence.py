import hashlib
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.api import research as research_api
from app.api.dependencies import WorkspaceContext
from app.models import Company, CorporateChange, ResearchRun
from app.services.corporate_research import (
    CorporateResearchMaterial,
    EvidenceMaterial,
    UsageEvent,
)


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
def test_persist_research_inserts_quote_locator_and_preserves_registry_profile(
    monkeypatch, execution_path
) -> None:
    workspace_id = uuid.uuid4()
    user_id = uuid.uuid4()
    source_indexes = [1]
    quote = "A synthetic quotation retained only as a hash in the test."
    quote_hash = hashlib.sha256(quote.encode()).hexdigest()
    captured_findings = []
    captured_snapshot_data = []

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
        lambda *_args, **_kwargs: SimpleNamespace(id=uuid.uuid4()),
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
            }
        ],
        summary="Synthetic persistence test only.",
        usage_events=[UsageEvent("openai", "structured_analysis", True, 1)],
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
    )
    session = FakeSession()

    research_api._persist_research(
        WorkspaceContext(user_id=user_id, workspace_id=workspace_id, session=session),
        material,
        execution_path=execution_path,
    )

    assert len(captured_findings) == 1
    payload = captured_findings[0]
    assert len(payload.source_locators) == 1
    assert set(payload.source_locators).issubset(payload.sources)
    assert next(iter(payload.source_locators.values())) == f"quote-sha256:{quote_hash}"
    persisted_company = next(record for record in session.added if isinstance(record, Company))
    persisted_run = next(record for record in session.added if isinstance(record, ResearchRun))
    assert persisted_company.registered_address == {"locality": "Synthetic City"}
    assert persisted_run.trigger == execution_path
    assert captured_snapshot_data[0]["snapshot_schema_version"] == 7
    assert (
        captured_snapshot_data[0]["analysis_quality"]["summary_semantic_support"] == "not_assessed"
    )
    assert captured_snapshot_data[0]["registry_profile"]["source"]["provider"] == "Companies House"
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
