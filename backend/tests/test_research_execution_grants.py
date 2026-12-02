import asyncio
import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi import HTTPException

from app.api import research
from app.api.dependencies import WorkspaceContext
from app.schemas.research import ResearchExecutionGrantRequest, ResearchExecutionRequest


class FakeSession:
    def __init__(self, grant=None, membership=True):
        self.grant = grant
        self.membership = membership
        self.commits = 0
        self.rollbacks = 0
        self.statements = []

    def execute(self, statement, params=None):
        self.statements.append((str(statement), params or {}))
        if "companyscope_consume_research_grant" in str(statement):
            return FakeResult(self.grant)
        return FakeResult(None)

    def scalar(self, _statement):
        return uuid.uuid4() if self.membership else None

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


class FakeResult:
    def __init__(self, value):
        self.value = value

    def mappings(self):
        return self

    def first(self):
        return self.value


def test_issue_grant_stores_only_hash_and_binds_authenticated_workspace():
    workspace_id, user_id = uuid.uuid4(), uuid.uuid4()
    session = FakeSession()
    response = research.issue_research_execution_grant(
        ResearchExecutionGrantRequest(
            company_name="Tesco PLC", company_number="00445790", jurisdiction="GB",
            confirm_external_request=True
        ),
        WorkspaceContext(user_id, workspace_id, session),
    )

    assert len(response.execution_token) >= 40
    assert session.commits == 1
    statement, saved = session.statements[0]
    assert "INSERT INTO public.research_execution_grants" in statement
    assert saved["workspace_id"] == workspace_id
    assert saved["auth_user_id"] == user_id
    assert saved["company_name"] == "Tesco PLC"
    assert saved["company_number"] == "00445790"
    assert saved["jurisdiction"] == "GB"
    assert saved["token_sha256"] == hashlib.sha256(response.execution_token.encode()).hexdigest()
    assert response.execution_token not in saved["token_sha256"]
    assert datetime.now(UTC) < response.expires_at <= datetime.now(UTC) + timedelta(minutes=3)


def test_issue_grant_requires_explicit_paid_request_confirmation():
    session = FakeSession()
    with pytest.raises(HTTPException) as caught:
        research.issue_research_execution_grant(
            ResearchExecutionGrantRequest(
                company_name="Tesco PLC", jurisdiction="GB", confirm_external_request=False
            ),
            WorkspaceContext(uuid.uuid4(), uuid.uuid4(), session),
        )
    assert caught.value.status_code == 400
    assert session.statements == []


def test_uk_grant_requires_explicit_registry_candidate_selection():
    session = FakeSession()
    with pytest.raises(HTTPException) as caught:
        research.issue_research_execution_grant(
            ResearchExecutionGrantRequest(
                company_name="Tesco PLC", jurisdiction="GB", confirm_external_request=True
            ),
            WorkspaceContext(uuid.uuid4(), uuid.uuid4(), session),
        )
    assert caught.value.status_code == 400
    assert "Select a Companies House candidate" in caught.value.detail
    assert session.statements == []


def test_consume_uses_hash_commits_once_and_rechecks_bound_membership(monkeypatch):
    user_id, workspace_id = uuid.uuid4(), uuid.uuid4()
    token = "opaque-capability-value-that-is-long-enough-to-be-accepted"
    row = {
        "auth_user_id": user_id,
        "workspace_id": workspace_id,
        "company_name": "Tesco PLC",
        "company_number": "00445790",
        "jurisdiction": "GB",
    }
    session = FakeSession(grant=row)
    called = {}

    async def fake_research(request, context, settings, **kwargs):
        called.update(request=request, context=context, settings=settings, **kwargs)
        return "genuine response placeholder for unit test"

    monkeypatch.setattr(research, "run_corporate_research", fake_research)
    result = asyncio.run(
        research.execute_authorized_research(
            ResearchExecutionRequest(execution_token=token), session, object()
        )
    )

    assert result == "genuine response placeholder for unit test"
    consume_sql, params = session.statements[0]
    assert "companyscope_consume_research_grant" in consume_sql
    assert params == {"token_hash": hashlib.sha256(token.encode("ascii")).hexdigest()}
    assert token not in repr(session.statements)
    assert session.commits == 1  # atomic one-use consumption occurs before membership lookup
    assert called["request"].company_name == "Tesco PLC"
    assert called["request"].company_number == "00445790"
    assert called["request"].confirm_external_request is True
    assert called["context"].workspace_id == workspace_id
    assert called["context"].user_id == user_id
    assert called["execution_path"] == "n8n"


def test_expired_or_replayed_capability_fails_closed(monkeypatch):
    async def forbidden_research(*_args):
        pytest.fail("Providers must not run for an invalid or replayed grant")

    monkeypatch.setattr(research, "run_corporate_research", forbidden_research)
    session = FakeSession(grant=None)
    with pytest.raises(HTTPException) as caught:
        asyncio.run(
            research.execute_authorized_research(
                ResearchExecutionRequest(execution_token="g" * 48),
                session,
                object(),
            )
        )
    assert caught.value.status_code == 401
    assert session.commits == 1


def test_deactivated_membership_consumes_grant_without_provider_call(monkeypatch):
    row = {
        "auth_user_id": uuid.uuid4(),
        "workspace_id": uuid.uuid4(),
        "company_name": "Tesco PLC",
        "company_number": "00445790",
        "jurisdiction": "GB",
    }

    async def forbidden_research(*_args):
        pytest.fail("Providers must not run after workspace authorization is revoked")

    monkeypatch.setattr(research, "run_corporate_research", forbidden_research)
    session = FakeSession(grant=row, membership=False)
    with pytest.raises(HTTPException) as caught:
        asyncio.run(
            research.execute_authorized_research(
                ResearchExecutionRequest(execution_token="g" * 48),
                session,
                object(),
            )
        )
    assert caught.value.status_code == 403
    assert session.commits == 1


def test_migration_keeps_grants_rls_protected_and_consume_function_narrow():
    migration = (
        Path(__file__).resolve().parents[1]
        / "migrations"
        / "versions"
        / "20261127_03_research_execution_grants.py"
    ).read_text()
    assert "ENABLE ROW LEVEL SECURITY" in migration
    assert "FOR INSERT TO companyscope_app" in migration
    assert "GRANT INSERT ON TABLE public.research_execution_grants TO companyscope_app" in migration
    assert (
        "REVOKE ALL ON FUNCTION public.companyscope_consume_research_grant(text) FROM PUBLIC"
        in migration
    )
    assert "SECURITY DEFINER" in migration
    assert "SET search_path = pg_catalog, public" in migration
    assert "UPDATE public.research_execution_grants" in migration
    assert "consumed_at IS NULL" in migration
    assert "expires_at > clock_timestamp()" in migration
    assert "must run as companyscope_migrator" in migration


def test_registry_binding_migration_extends_grant_function_without_weakening_access():
    migration = (
        Path(__file__).resolve().parents[1]
        / "migrations"
        / "versions"
        / "20261128_04_grant_company_number.py"
    ).read_text()
    assert "Revision 20261128_04 must run as companyscope_migrator" in migration
    assert 'sa.Column("company_number", sa.String(length=16), nullable=True)' in migration
    assert "company_number text" in migration
    assert "grant_row.company_number" in migration
    assert "SECURITY DEFINER" in migration
    assert "SET search_path = pg_catalog, public" in migration
    consume_grant_exec = (
        "GRANT EXECUTE ON FUNCTION public.companyscope_consume_research_grant(text) "
        "TO companyscope_app"
    )
    assert consume_grant_exec in migration
    assert "DROP TABLE" not in migration
