"""Opt-in tests against a pre-migrated dedicated local PostgreSQL database."""

import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    ApiUsage,
    Company,
    CorporateChange,
    Finding,
    FindingSource,
    Report,
    ReportFinding,
    ResearchRun,
    Source,
    Workspace,
)
from app.schemas.persistence import (
    ApiUsageCreate,
    FindingCreate,
    ReportCreate,
    ResearchRunCreate,
    SnapshotCreate,
    SourceCreate,
)
from app.services.reports import ReportService
from app.services.research import ResearchService
from app.services.snapshots import SnapshotService
from app.services.usage import UsageService

pytestmark = pytest.mark.integration


def test_company_persists_across_sessions(admin_engine, records) -> None:
    workspace_id, company_id = records
    with Session(admin_engine) as session:
        company = session.scalar(
            select(Company).where(Company.id == company_id, Company.workspace_id == workspace_id)
        )
    assert company is not None
    assert company.name == "SYNTHETIC TEST COMPANY — NO REAL ENTITY"


def test_snapshots_are_versioned_and_changes_are_recorded(admin_engine, records) -> None:
    workspace_id, company_id = records
    service = SnapshotService()
    with Session(admin_engine) as session:
        first = service.save(
            session,
            workspace_id,
            company_id,
            SnapshotCreate(data={"status": "active", "address": {"city": "Example"}}),
        )
        first_version = first.version
    with Session(admin_engine) as session:
        second = service.save(
            session,
            workspace_id,
            company_id,
            SnapshotCreate(data={"status": "dissolved", "address": {"city": "Example"}}),
        )
        second_version = second.version
        changes = list(
            session.scalars(
                select(CorporateChange).where(
                    CorporateChange.workspace_id == workspace_id,
                    CorporateChange.company_id == company_id,
                )
            )
        )
    assert first_version == 1
    assert second_version == 2
    assert len(changes) == 1
    assert changes[0].summary == "status updated"


def test_multiple_changes_for_one_snapshot_pair_preserve_details_in_one_event(
    admin_engine, records
) -> None:
    workspace_id, company_id = records
    service = SnapshotService()
    with Session(admin_engine) as session:
        first = service.save(
            session,
            workspace_id,
            company_id,
            SnapshotCreate(
                data={
                    "snapshot_schema_version": 2,
                    "status": "active",
                    "registry_profile": {
                        "data": {
                            "sic_codes": ["62020"],
                            "registered_office_address": {"locality": "Exampletown"},
                        }
                    },
                }
            ),
        )
        previous_id = first.id
    with Session(admin_engine) as session:
        second = service.save(
            session,
            workspace_id,
            company_id,
            SnapshotCreate(
                data={
                    "snapshot_schema_version": 2,
                    "status": "dissolved",
                    "registry_profile": {
                        "data": {
                            "sic_codes": ["63110"],
                            "registered_office_address": {"locality": "Sampletown"},
                        }
                    },
                }
            ),
        )
        changes = list(
            session.scalars(
                select(CorporateChange).where(
                    CorporateChange.workspace_id == workspace_id,
                    CorporateChange.company_id == company_id,
                    CorporateChange.from_snapshot_id == previous_id,
                    CorporateChange.to_snapshot_id == second.id,
                )
            )
        )

    assert len(changes) == 1
    assert changes[0].summary == "3 profile fields changed"
    assert changes[0].details["difference_count"] == 3


def test_repeated_identical_company_facts_do_not_insert_change_event(admin_engine, records) -> None:
    workspace_id, company_id = records
    service = SnapshotService()
    first_data = {
        "snapshot_schema_version": 2,
        "status": "active",
        "source_urls": ["https://source.example/first"],
        "registry_profile": {
            "data": {"sic_codes": ["62020"]},
            "source": {
                "provider": "Companies House",
                "retrieved_at": "2026-11-27T12:00:00+00:00",
            },
        },
    }
    second_data = {
        **first_data,
        "source_urls": ["https://source.example/second"],
        "registry_profile": {
            "data": {"sic_codes": ["62020"]},
            "source": {
                "provider": "Companies House",
                "retrieved_at": "2026-11-28T12:00:00+00:00",
            },
        },
    }
    with Session(admin_engine) as session:
        service.save(session, workspace_id, company_id, SnapshotCreate(data=first_data))
    with Session(admin_engine) as session:
        service.save(session, workspace_id, company_id, SnapshotCreate(data=second_data))
        changes = list(
            session.scalars(
                select(CorporateChange).where(
                    CorporateChange.workspace_id == workspace_id,
                    CorporateChange.company_id == company_id,
                )
            )
        )

    assert changes == []


def test_research_evidence_report_and_usage_persist(admin_engine, records) -> None:
    workspace_id, company_id = records
    research = ResearchService()
    with Session(admin_engine) as session:
        run = research.record_execution(
            session, workspace_id, ResearchRunCreate(company_id=company_id)
        )
        run_id = run.id
    with Session(admin_engine) as session:
        source = research.save_source(
            session,
            workspace_id,
            SourceCreate(
                canonical_url="https://example.invalid/synthetic-register-entry",
                source_type="synthetic-test",
                title="Synthetic evidence fixture",
            ),
            research_run_id=run_id,
        )
        source_id = source.id
    with Session(admin_engine) as session:
        finding = research.save_finding(
            session,
            workspace_id,
            run_id,
            FindingCreate(
                claim="Synthetic test claim",
                category="test",
                verification_state="supported",
                sources=[source_id],
                source_locators={source_id: "quote-sha256:" + "a" * 64},
            ),
        )
        finding_id = finding.id
    with Session(admin_engine) as session:
        report = ReportService().save_report(
            session,
            workspace_id,
            ReportCreate(
                company_id=company_id,
                research_run_id=run_id,
                report_type="synthetic-test",
                title="Synthetic report fixture",
                body="Synthetic test content; not company research.",
                finding_ids=[finding_id],
            ),
        )
        report_id = report.id
    with Session(admin_engine) as session:
        UsageService().record(
            session,
            workspace_id,
            ApiUsageCreate(
                research_run_id=run_id,
                provider="synthetic-test",
                operation="round-trip-test",
                latency_ms=4,
                succeeded=True,
                input_tokens=3,
                output_tokens=2,
                estimated_cost="0.000001",
            ),
        )

    with Session(admin_engine) as session:
        assert session.get(ResearchRun, run_id) is not None
        assert session.get(Source, source_id) is not None
        assert session.get(Finding, finding_id).verification_state == "supported"
        finding_source = session.scalar(
            select(FindingSource).where(FindingSource.finding_id == finding_id)
        )
        assert finding_source is not None
        assert finding_source.locator == "quote-sha256:" + "a" * 64
        assert session.get(Report, report_id).version == 1
        assert session.scalar(select(ReportFinding.id).where(ReportFinding.report_id == report_id))
        usage = session.scalar(select(ApiUsage).where(ApiUsage.research_run_id == run_id))
        assert usage is not None and usage.succeeded and usage.output_tokens == 2


def test_composite_foreign_key_rejects_cross_workspace_company_reference(
    admin_engine, records
) -> None:
    workspace_a_id, _company_a_id = records
    workspace_b_id = uuid.uuid4()
    company_b_id = uuid.uuid4()
    with Session(admin_engine) as session:
        session.add(
            Workspace(
                id=workspace_b_id,
                name="SYNTHETIC SECOND TEST WORKSPACE",
                slug=f"integration-{workspace_b_id}",
            )
        )
        session.add(
            Company(
                id=company_b_id,
                workspace_id=workspace_b_id,
                jurisdiction="SYNTHETIC",
                register_id=f"TEST-{company_b_id}",
                name="SYNTHETIC SECOND TEST COMPANY",
            )
        )
        session.commit()
    try:
        with Session(admin_engine) as session:
            session.add(ResearchRun(workspace_id=workspace_a_id, company_id=company_b_id))
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()
    finally:
        with Session(admin_engine) as session, session.begin():
            session.execute(delete_workspace(workspace_b_id))


def delete_workspace(workspace_id: uuid.UUID):
    from sqlalchemy import delete

    return delete(Workspace).where(Workspace.id == workspace_id)


def test_transaction_rollback_leaves_no_partial_company(admin_engine, records) -> None:
    workspace_id, _ = records
    attempted_id = uuid.uuid4()
    with Session(admin_engine) as session:
        with pytest.raises(RuntimeError, match="test rollback"):
            with session.begin():
                session.add(
                    Company(
                        id=attempted_id,
                        workspace_id=workspace_id,
                        jurisdiction="SYNTHETIC",
                        register_id=f"ROLLBACK-{attempted_id}",
                        name="SYNTHETIC ROLLBACK TEST COMPANY",
                    )
                )
                session.flush()
                raise RuntimeError("test rollback")
    with Session(admin_engine) as session:
        count = session.scalar(
            select(func.count()).select_from(Company).where(Company.id == attempted_id)
        )
        assert count == 0
