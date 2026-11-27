import hashlib
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

from app.api import research as research_api
from app.api.dependencies import WorkspaceContext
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

    def scalar(self, statement):
        self.scalar_calls.append(statement)
        return None

    def add(self, value) -> None:
        self.pending.append(value)

    def flush(self) -> None:
        for value in self.pending:
            if hasattr(value, "id") and value.id is None:
                value.id = uuid.uuid4()
        self.pending.clear()


def test_persist_research_inserts_quote_locator_without_link_update(monkeypatch) -> None:
    workspace_id = uuid.uuid4()
    user_id = uuid.uuid4()
    source_indexes = [1]
    quote = "A synthetic quotation retained only as a hash in the test."
    quote_hash = hashlib.sha256(quote.encode()).hexdigest()
    captured_findings = []

    def create_finding(_session, _workspace_id, _run_id, payload):
        captured_findings.append(payload)
        return SimpleNamespace(id=uuid.uuid4())

    monkeypatch.setattr(research_api.research_repository, "create_finding", create_finding)
    monkeypatch.setattr(research_api.snapshot_repository, "lock_company", lambda *_args: None)
    monkeypatch.setattr(research_api.snapshot_repository, "latest", lambda *_args: None)
    monkeypatch.setattr(
        research_api.snapshot_repository,
        "create",
        lambda *_args, **_kwargs: SimpleNamespace(id=uuid.uuid4()),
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
    )
    session = FakeSession()

    research_api._persist_research(
        WorkspaceContext(user_id=user_id, workspace_id=workspace_id, session=session),
        material,
    )

    assert len(captured_findings) == 1
    payload = captured_findings[0]
    assert len(payload.source_locators) == 1
    assert set(payload.source_locators).issubset(payload.sources)
    assert next(iter(payload.source_locators.values())) == f"quote-sha256:{quote_hash}"
    # The only scalar query is the workspace-scoped company lookup; persisted links
    # receive their locator on INSERT, so no UPDATE permission is required.
    assert len(session.scalar_calls) == 1
