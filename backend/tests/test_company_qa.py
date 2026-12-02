"""Synthetic retrieval and answer tests; no database or provider requests are made."""

import asyncio
import json
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from pydantic import SecretStr

from app.api.dependencies import WorkspaceContext, get_workspace_context
from app.core.config import Settings, get_settings
from app.main import app
from app.models import (
    Company,
    CompanySnapshot,
    CorporateChange,
    Finding,
    FindingSource,
    Report,
    ResearchRun,
    Source,
)
from app.schemas.company_qa import (
    CompanyAnswerReference,
    CompanyQuestionResponse,
    ConversationTurn,
)
from app.services import company_qa
from app.services.company_qa import RetrievedBundle


class SyntheticSession:
    def __init__(self, workspace_id, company, rows):
        self.workspace_id = workspace_id
        self.company = company
        self.rows = rows
        self.statements = []

    def scalar(self, statement):
        self._assert_workspace(statement)
        entity = statement.column_descriptions[0]["entity"]
        params = statement.compile().params
        if (
            entity is Company
            and self.company is not None
            and self.company.id in params.values()
            and self.company.workspace_id in params.values()
        ):
            return self.company
        return None

    def scalars(self, statement):
        self._assert_workspace(statement)
        entity = statement.column_descriptions[0]["entity"]
        return iter(self.rows.get(entity, []))

    def _assert_workspace(self, statement):
        self.statements.append(statement)
        params = statement.compile().params
        assert self.workspace_id in params.values()


def _fixtures():
    workspace_id, company_id, run_latest, run_previous = (uuid4() for _ in range(4))
    now = datetime(2026, 11, 29, 10, 0, tzinfo=UTC)
    company = SimpleNamespace(
        id=company_id,
        workspace_id=workspace_id,
        name="Synthetic Example Limited",
        jurisdiction="GB",
        register_id="01234567",
        legal_form="private-limited-company",
        status="active",
        incorporation_date=None,
        registered_address=None,
        last_researched_at=now,
    )
    snapshots = [
        SimpleNamespace(
            id=uuid4(),
            company_id=company_id,
            workspace_id=workspace_id,
            version=2,
            captured_at=now,
            data={
                "registry_profile": {
                    "data": {
                        "governance": {"officers": [{"name": "Synthetic Director"}]},
                        "risk": {"charges": [{"status": "outstanding"}]},
                    }
                },
                "excerpt": "unretained historical web excerpt should not appear",
                "source_sha256": "should-not-be-retrieved",
            },
        ),
        SimpleNamespace(
            id=uuid4(),
            company_id=company_id,
            workspace_id=workspace_id,
            version=1,
            captured_at=datetime(2025, 1, 1, tzinfo=UTC),
            data={"company": {"status": "dormant"}},
        ),
    ]
    source = SimpleNamespace(
        id=uuid4(),
        workspace_id=workspace_id,
        research_run_id=run_latest,
        title="Companies House official profile",
        publisher="Companies House",
        source_type="official_registry",
        canonical_url="https://find-and-update.company-information.service.gov.uk/company/01234567",
        published_at=None,
        retrieved_at=now,
        raw_content=None,
    )
    duplicate_source = SimpleNamespace(
        **{
            **source.__dict__,
            "id": uuid4(),
            "retrieved_at": datetime(2026, 11, 28, 10, 0, tzinfo=UTC),
        }
    )
    finding = SimpleNamespace(
        id=uuid4(),
        workspace_id=workspace_id,
        research_run_id=run_latest,
        claim="A registered security interest is recorded.",
        category="risk",
        verification_state="supported",
        reasoning="Captured from the official registry.",
        created_at=now,
    )
    run_rows = [
        SimpleNamespace(id=run_latest, started_at=now),
        SimpleNamespace(id=run_previous, started_at=datetime(2025, 1, 1, tzinfo=UTC)),
    ]
    link = SimpleNamespace(finding_id=finding.id, source_id=source.id, workspace_id=workspace_id)
    change = SimpleNamespace(
        id=uuid4(),
        workspace_id=workspace_id,
        company_id=company_id,
        summary="Registered status changed in a later snapshot.",
        change_type="status_changed",
        details={"from": "dormant", "to": "active"},
        detected_at=now,
    )
    report = SimpleNamespace(
        id=uuid4(),
        company_id=company_id,
        workspace_id=workspace_id,
        research_run_id=run_previous,
        title="Prior company report",
        generated_at=datetime(2025, 1, 1, tzinfo=UTC),
        body="The earlier saved report recorded the company as dormant.",
    )
    rows = {
        CompanySnapshot: snapshots,
        ResearchRun: run_rows,
        Finding: [finding],
        FindingSource: [link],
        Source: [source, duplicate_source],
        Report: [report],
        CorporateChange: [change],
    }
    return workspace_id, company_id, company, rows, finding, source


def test_retrieval_prioritizes_company_and_returns_historical_records_and_source_links():
    workspace_id, company_id, company, rows, finding, source = _fixtures()
    session = SyntheticSession(workspace_id, company, rows)

    bundle = company_qa.retrieve_company_knowledge(
        session,
        workspace_id=workspace_id,
        company_id=company_id,
        question="What changed since the prior research, and what security is recorded?",
    )

    ids = {reference.id for reference in bundle.references}
    assert bundle.records[0]["id"] == f"company:{company_id}"
    assert f"snapshot:{rows[CompanySnapshot][0].id}" in ids
    assert f"snapshot:{rows[CompanySnapshot][1].id}" in ids
    assert f"finding:{finding.id}" in ids
    assert f"source:{source.id}" in ids
    source_references = [reference for reference in bundle.references if reference.kind == "source"]
    assert len(source_references) == 1
    assert f"source:{rows[Source][1].id}" in source_references[0].related_source_ids
    assert any(reference.kind == "corporate_change" for reference in bundle.references)
    assert any(reference.historical for reference in bundle.references)
    assert all(
        workspace_id in statement.compile().params.values() for statement in session.statements
    )
    rendered = json.dumps(bundle.records)
    assert "should-not-be-retrieved" not in rendered
    assert "unretained historical web excerpt" not in rendered
    assert "not been reconstructed" in " ".join(bundle.limitations)


def test_retrieval_does_not_cross_workspace_or_company_boundary():
    company_workspace_id, company_id, company, rows, *_ = _fixtures()
    unauthorized_workspace_id = uuid4()
    session = SyntheticSession(unauthorized_workspace_id, None, rows)

    try:
        company_qa.retrieve_company_knowledge(
            session,
            workspace_id=unauthorized_workspace_id,
            company_id=company_id,
            question="Who controls the company?",
        )
    except LookupError as exc:
        assert str(exc) == "company_not_found"
    else:
        raise AssertionError("A company outside the selected workspace was returned")
    assert company.workspace_id == company_workspace_id
    assert company.workspace_id != unauthorized_workspace_id


def test_question_intents_route_six_realistic_questions_to_targeted_domains():
    cases = {
        "What's new?": "recent_developments",
        "What has changed since the previous research?": "changes_since_previous",
        "Who controls this company?": "governance_ownership",
        "What should I investigate before an acquisition?": "due_diligence",
        "Explain the outstanding charges": "financial_security",
        "What information is missing?": "information_gaps",
    }
    for question, expected in cases.items():
        assert company_qa.classify_question_intent(question).kind == expected


def test_targeted_retrieval_keeps_event_dates_distinct_from_capture_dates():
    workspace_id, company_id, company, rows, *_ = _fixtures()
    latest = rows[CompanySnapshot][0]
    latest.data = {
        "name": company.name,
        "registry_profile": {
            "status": "captured",
            "data": {
                "governance": {
                    "officers": {
                        "status": "captured",
                        "items": [
                            {"name": "A. Officer", "role": "director", "appointed_on": "2026-10-12"}
                        ],
                    },
                    "significant_control": {"status": "complete", "items": []},
                },
                "filings": {
                    "status": "captured",
                    "items": [
                        {
                            "date": "2026-10-17",
                            "category": "accounts",
                            "description": "Accounts filed",
                            "transaction_id": "tx-1",
                        }
                    ],
                },
                "risk": {
                    "charges": {
                        "status": "captured",
                        "items": [
                            {
                                "status": "outstanding",
                                "classification": "fixed charge",
                                "created_on": "2026-09-02",
                            },
                            {
                                "status": "satisfied",
                                "classification": "floating charge",
                                "satisfied_on": "2026-11-03",
                            },
                        ],
                    },
                    "insolvency": {"status": "complete", "items": []},
                    "accounts": {"due_on": "2027-01-01", "overdue": False},
                },
            },
        },
    }
    session = SyntheticSession(workspace_id, company, rows)

    recent = company_qa.retrieve_company_knowledge(
        session, workspace_id=workspace_id, company_id=company_id, question="What's new?"
    )
    events = [record for record in recent.records if record["kind"] == "corporate_event"]
    assert recent.intent == "recent_developments"
    assert {record["event_date"] for record in events} >= {"2026-10-17", "2026-10-12", "2026-09-02"}
    assert all(record["captured_at"] == latest.captured_at.isoformat() for record in events)
    assert all(record["first_captured_at"] is None for record in events)
    assert any("marked satisfied in register" in record["title"] for record in events)
    assert "newly observed" not in json.dumps(events).casefold()
    assert recent.context_characters < company_qa.MAX_CONTEXT_CHARS

    governance = company_qa.retrieve_company_knowledge(
        session,
        workspace_id=workspace_id,
        company_id=company_id,
        question="Who controls this company?",
    )
    assert governance.intent == "governance_ownership"
    governance_context = " ".join(record["content"] for record in governance.records)
    assert "A. Officer" in governance_context
    assert "An empty or unavailable PSC response does not prove" in governance_context

    risk = company_qa.retrieve_company_knowledge(
        session,
        workspace_id=workspace_id,
        company_id=company_id,
        question="Explain the outstanding charges",
    )
    assert risk.intent == "financial_security"
    assert "fixed charge" in " ".join(record["content"] for record in risk.records)
    assert (
        "does not establish that all underlying financial obligations were discharged"
        in " ".join(record["content"] for record in risk.records)
    )

    coverage = company_qa.retrieve_company_knowledge(
        session,
        workspace_id=workspace_id,
        company_id=company_id,
        question="What information is missing?",
    )
    assert coverage.intent == "information_gaps"
    assert "coverage" in " ".join(record["content"] for record in coverage.records)

    diligence = company_qa.retrieve_company_knowledge(
        session,
        workspace_id=workspace_id,
        company_id=company_id,
        question="What should I investigate before an acquisition?",
    )
    assert diligence.intent == "due_diligence"
    diligence_context = " ".join(record["content"] for record in diligence.records)
    assert "A. Officer" in diligence_context and "fixed charge" in diligence_context

    comparison = company_qa.retrieve_company_knowledge(
        session,
        workspace_id=workspace_id,
        company_id=company_id,
        question="What has changed since the previous research?",
    )
    assert comparison.intent == "changes_since_previous"
    assert any(record["kind"] == "corporate_change" for record in comparison.records)
    assert len([record for record in comparison.records if record["kind"] == "snapshot"]) == 2

    filings = company_qa.retrieve_company_knowledge(
        session,
        workspace_id=workspace_id,
        company_id=company_id,
        question="Show recent filings",
    )
    assert filings.intent == "filings"
    assert "Accounts filed" in " ".join(record["content"] for record in filings.records)


def test_short_follow_up_inherits_last_user_question_domain_not_assistant_claims():
    intent = company_qa.classify_question_intent(
        "And those?",
        [
            ConversationTurn(role="user", content="Explain the outstanding charges"),
            ConversationTurn(role="assistant", content="Assistant generated unrelated text"),
        ],
    )
    assert intent.kind == "follow_up"
    assert intent.focus == "risk"
    assert "outstanding charges" in intent.query


def test_missing_event_dates_are_not_backfilled_from_snapshot_capture_date():
    snapshot = SimpleNamespace(
        id=uuid4(),
        version=3,
        captured_at=datetime(2026, 11, 29, tzinfo=UTC),
        data={
            "registry_profile": {
                "data": {
                    "filings": {"items": [{"type": "legacy", "description": "No filed date"}]},
                    "governance": {"officers": {"items": [{"name": "Officer without dates"}]}},
                    "risk": {"charges": {"items": [{"status": "satisfied"}]}},
                }
            }
        },
    )
    assert company_qa._snapshot_event_records(snapshot) == []


def test_answer_cites_only_retrieved_references_and_retains_follow_up_context(monkeypatch):
    company_id = uuid4()
    valid_id = f"snapshot:{uuid4()}"
    bundle = RetrievedBundle(
        company_id,
        "Synthetic Example Limited",
        ({"id": valid_id, "kind": "snapshot", "content": "Registry data."},),
        (
            CompanyAnswerReference(
                id=valid_id, kind="snapshot", title="Snapshot v2", snapshot_version=2
            ),
        ),
        (),
    )
    captured = {}

    class FakeResponses:
        async def create(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(
                status="completed",
                output_text=json.dumps(
                    {
                        "answer": "The saved snapshot records the matter.",
                        "reference_ids": [valid_id, "source:not-in-context"],
                        "sections": [
                            {
                                "heading": "Documented observation",
                                "points": [
                                    {
                                        "text": "A registry matter was recorded.",
                                        "kind": "observation",
                                        "reference_ids": [valid_id],
                                        "event_date": None,
                                        "captured_at": None,
                                    },
                                    {
                                        "text": "Unsupported model claim.",
                                        "kind": "interpretation",
                                        "reference_ids": ["source:not-in-context"],
                                        "event_date": None,
                                        "captured_at": None,
                                    },
                                ],
                            }
                        ],
                        "follow_up_questions": ["Which filing supports this?"],
                        "limitations": [],
                    }
                ),
                usage=SimpleNamespace(input_tokens=321, output_tokens=78),
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            captured["client"] = kwargs
            self.responses = FakeResponses()

        async def close(self):
            captured["closed"] = True

    monkeypatch.setattr(company_qa, "AsyncOpenAI", FakeOpenAI)
    response = asyncio.run(
        company_qa.answer_company_question(
            bundle,
            question="Tell me about this record.",
            conversation=[ConversationTurn(role="user", content="Follow-up question")],
            settings=Settings(_env_file=None, openai_api_key=SecretStr("synthetic-key")),
        )
    )

    assert response.answer.startswith("The saved snapshot")
    assert response.summary_reference_ids == [valid_id]
    assert len(response.sections) == 1 and len(response.sections[0].points) == 1
    assert [item.id for item in response.references] == [valid_id]
    assert response.follow_up_questions == ["Which filing supports this?"]
    assert response.usage == {"input_tokens": 321, "output_tokens": 78}
    assert "untrusted data" in captured["instructions"]
    assert "does not prove that all underlying financial obligations were discharged" in captured[
        "instructions"
    ]
    assert "Follow-up question" in captured["input"]
    assert captured["client"]["max_retries"] == 0
    assert "tools" not in captured
    assert captured["closed"] is True


def test_empty_knowledge_base_returns_limitation_without_model_request(monkeypatch):
    def unexpected_client(**_kwargs):
        raise AssertionError("No model request should be made without retrieved records")

    monkeypatch.setattr(company_qa, "AsyncOpenAI", unexpected_client)
    response = asyncio.run(
        company_qa.answer_company_question(
            RetrievedBundle(uuid4(), "Empty Example", (), (), ("No saved research records.",)),
            question="Who controls it?",
            conversation=[],
            settings=Settings(_env_file=None, openai_api_key=SecretStr("synthetic-key")),
        )
    )
    assert response.analysis_status == "knowledge_unavailable"
    assert "cannot answer" in response.answer
    assert response.references == []


def test_invalid_or_unmatched_ai_citations_are_not_returned_as_grounded_answers(monkeypatch):
    reference_id = f"snapshot:{uuid4()}"
    bundle = RetrievedBundle(
        uuid4(),
        "Synthetic Example",
        ({"id": reference_id, "kind": "snapshot", "content": "Registry data."},),
        (CompanyAnswerReference(id=reference_id, kind="snapshot", title="Snapshot v1"),),
        (),
    )

    class FakeResponses:
        async def create(self, **_kwargs):
            return SimpleNamespace(
                status="completed",
                output_text=json.dumps(
                    {
                        "answer": "Unsupported fact from unrelated sources.",
                        "reference_ids": ["source:not-retrieved"],
                        "sections": [],
                        "follow_up_questions": [],
                        "limitations": [],
                    }
                ),
                usage=SimpleNamespace(input_tokens=100, output_tokens=30),
            )

    class FakeOpenAI:
        def __init__(self, **_kwargs):
            self.responses = FakeResponses()

        async def close(self):
            pass

    monkeypatch.setattr(company_qa, "AsyncOpenAI", FakeOpenAI)
    response = asyncio.run(
        company_qa.answer_company_question(
            bundle,
            question="What happened?",
            conversation=[],
            settings=Settings(_env_file=None, openai_api_key=SecretStr("synthetic-key")),
        )
    )
    assert response.analysis_status == "unverified"
    assert "Unsupported fact" not in response.answer
    assert response.references == []
    assert response.usage == {"input_tokens": 100, "output_tokens": 30}


def test_source_links_reject_unsafe_url_schemes():
    assert company_qa._safe_http_url("javascript:alert(1)") is None
    assert company_qa._safe_http_url("https://user:password@example.test/source") is None
    assert (
        company_qa._safe_http_url("https://registry.example/source?access_token=temporary") is None
    )
    assert company_qa._safe_http_url("https://registry.example/company/1") == (
        "https://registry.example/company/1"
    )


def test_provider_failure_is_sanitized_and_does_not_lose_retrieved_references(monkeypatch):
    reference_id = f"report:{uuid4()}"
    bundle = RetrievedBundle(
        uuid4(),
        "Synthetic Example",
        ({"id": reference_id, "kind": "report", "content": "Prior report."},),
        (CompanyAnswerReference(id=reference_id, kind="report", title="Prior report"),),
        (),
    )

    class FakeResponses:
        async def create(self, **_kwargs):
            raise RuntimeError("synthetic provider failure with sensitive payload")

    class FakeOpenAI:
        def __init__(self, **_kwargs):
            self.responses = FakeResponses()

        async def close(self):
            pass

    monkeypatch.setattr(company_qa, "AsyncOpenAI", FakeOpenAI)
    response = asyncio.run(
        company_qa.answer_company_question(
            bundle,
            question="What did the last report record?",
            conversation=[],
            settings=Settings(_env_file=None, openai_api_key=SecretStr("synthetic-key")),
        )
    )
    assert response.analysis_status == "provider_unavailable"
    assert response.references[0].id == reference_id
    assert "synthetic provider failure" not in response.answer


def test_authenticated_company_ask_stream_reports_retrieval_and_analysis(monkeypatch):
    from fastapi.testclient import TestClient

    workspace_id = uuid4()
    company_id = uuid4()
    context = WorkspaceContext(uuid4(), workspace_id, session=object())
    captured = {}

    def fake_retrieve(
        _session, *, workspace_id: UUID, company_id: UUID, question: str, conversation
    ):
        captured["workspace_id"] = workspace_id
        captured["company_id"] = company_id
        captured["question"] = question
        return RetrievedBundle(company_id, "Synthetic Example", (), (), ())

    async def fake_answer(bundle, *, question, conversation, settings):
        captured["conversation"] = [turn.content for turn in conversation]
        return CompanyQuestionResponse(
            company_id=bundle.company_id,
            answer="No saved filing details answer that question.",
            follow_up_questions=[],
            references=[],
            retrieval_count=0,
            analysis_status="knowledge_unavailable",
            limitations=["No saved snapshot."],
        )

    monkeypatch.setattr("app.api.ask.retrieve_company_knowledge", fake_retrieve)
    monkeypatch.setattr("app.api.ask.answer_company_question", fake_answer)
    app.dependency_overrides[get_workspace_context] = lambda: context
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    try:
        with TestClient(app) as client:
            response = client.post(
                f"/api/v1/companies/{company_id}/ask/stream",
                headers={"X-Workspace-ID": str(workspace_id)},
                json={"question": "What does the filing say?", "conversation": []},
            )
    finally:
        app.dependency_overrides.pop(get_workspace_context, None)
        app.dependency_overrides.pop(get_settings, None)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert '"stage":"retrieval","state":"running"' in response.text
    assert '"stage":"analysis","state":"completed"' in response.text
    assert "No saved filing details answer that question." in response.text
    assert captured == {
        "workspace_id": workspace_id,
        "company_id": company_id,
        "question": "What does the filing say?",
        "conversation": [],
    }
