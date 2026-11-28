"""Authenticated company profiles and historical research data."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select

from app.api.dependencies import WorkspaceContext, get_workspace_context
from app.models import (
    ApiUsage,
    Company,
    CompanySnapshot,
    CorporateChange,
    Finding,
    FindingSource,
    Report,
    ResearchRun,
    Source,
)
from app.schemas.companies import (
    ChangeItem,
    CompanyListItem,
    CompanyProfile,
    FindingEvidenceItem,
    FindingItem,
    ProviderFailureItem,
    ReportItem,
    ResearchRunItem,
    SnapshotItem,
    SourceItem,
)
from app.services.charge_data import redact_charge_snapshot_text

companies_router = APIRouter(prefix="/companies", tags=["companies"])


def _source_availability_status(source: Source) -> str:
    """Report retrieval provenance without probing the saved publisher URL."""
    if not source.canonical_url:
        return "unavailable"
    if source.source_type == "official_registry":
        return "accessible_at_retrieval"
    return "unchecked"


@companies_router.get("", response_model=list[CompanyListItem])
def list_companies(
    q: str | None = Query(default=None, min_length=1, max_length=200),
    context: WorkspaceContext = Depends(get_workspace_context),
) -> list[CompanyListItem]:
    query = select(Company).where(Company.workspace_id == context.workspace_id)
    if q:
        query = query.where(Company.name.ilike(f"%{q.strip()}%"))
    companies = list(
        context.session.scalars(
            query.order_by(Company.last_researched_at.desc().nullslast(), Company.name).limit(200)
        )
    )
    if not companies:
        return []
    company_ids = [company.id for company in companies]
    snapshots = context.session.scalars(
        select(CompanySnapshot)
        .where(
            CompanySnapshot.workspace_id == context.workspace_id,
            CompanySnapshot.company_id.in_(company_ids),
        )
        .order_by(CompanySnapshot.version.desc())
    )
    latest_by_company: dict[UUID, CompanySnapshot] = {}
    for snapshot in snapshots:
        latest_by_company.setdefault(snapshot.company_id, snapshot)
    return [
        CompanyListItem(
            id=company.id,
            name=company.name,
            jurisdiction=company.jurisdiction,
            register_id=company.register_id,
            legal_form=company.legal_form,
            status=company.status,
            incorporation_date=company.incorporation_date,
            last_researched_at=company.last_researched_at,
            latest_snapshot_version=(
                latest_by_company[company.id].version if company.id in latest_by_company else None
            ),
            latest_snapshot_at=(
                latest_by_company[company.id].captured_at
                if company.id in latest_by_company
                else None
            ),
        )
        for company in companies
    ]


@companies_router.get("/{company_id}", response_model=CompanyProfile)
def get_company(
    company_id: UUID,
    context: WorkspaceContext = Depends(get_workspace_context),
) -> CompanyProfile:
    session = context.session
    company = session.scalar(
        select(Company).where(
            Company.id == company_id,
            Company.workspace_id == context.workspace_id,
        )
    )
    if company is None:
        raise HTTPException(status_code=404, detail="Company was not found in this workspace.")

    snapshots = list(
        session.scalars(
            select(CompanySnapshot)
            .where(
                CompanySnapshot.company_id == company.id,
                CompanySnapshot.workspace_id == context.workspace_id,
            )
            .order_by(CompanySnapshot.version.desc())
        )
    )
    runs = list(
        session.scalars(
            select(ResearchRun)
            .where(
                ResearchRun.company_id == company.id,
                ResearchRun.workspace_id == context.workspace_id,
            )
            .order_by(ResearchRun.started_at.desc())
        )
    )
    run_ids = [run.id for run in runs]
    sources = (
        list(
            session.scalars(
                select(Source)
                .where(
                    Source.workspace_id == context.workspace_id,
                    Source.research_run_id.in_(run_ids),
                )
                .order_by(Source.retrieved_at.desc())
            )
        )
        if run_ids
        else []
    )
    findings = (
        list(
            session.scalars(
                select(Finding)
                .where(
                    Finding.workspace_id == context.workspace_id,
                    Finding.research_run_id.in_(run_ids),
                )
                .order_by(Finding.created_at.desc())
            )
        )
        if run_ids
        else []
    )
    finding_ids = [finding.id for finding in findings]
    evidence_rows = (
        session.execute(
            select(FindingSource).where(
                FindingSource.workspace_id == context.workspace_id,
                FindingSource.finding_id.in_(finding_ids),
            )
        ).scalars()
        if finding_ids
        else []
    )
    evidence_by_finding: dict[UUID, list[FindingEvidenceItem]] = {}
    for link in evidence_rows:
        evidence_by_finding.setdefault(link.finding_id, []).append(
            FindingEvidenceItem(source_id=link.source_id, locator=link.locator)
        )
    quality_by_finding: dict[str, dict[str, str | int]] = {}
    for snapshot in snapshots:
        quality = snapshot.data.get("analysis_quality") if isinstance(snapshot.data, dict) else None
        quality_findings = quality.get("findings") if isinstance(quality, dict) else None
        if isinstance(quality_findings, dict):
            for finding_id, indicators in quality_findings.items():
                if isinstance(finding_id, str) and isinstance(indicators, dict):
                    quality_by_finding.setdefault(finding_id, indicators)

    reports = list(
        session.scalars(
            select(Report)
            .where(
                Report.company_id == company.id,
                Report.workspace_id == context.workspace_id,
            )
            .order_by(Report.generated_at.desc())
        )
    )
    changes = list(
        session.scalars(
            select(CorporateChange)
            .where(
                CorporateChange.company_id == company.id,
                CorporateChange.workspace_id == context.workspace_id,
            )
            .order_by(CorporateChange.detected_at.desc())
        )
    )
    latest = snapshots[0] if snapshots else None
    insolvency_request_failure = None
    if latest is not None and latest.research_run_id is not None:
        failure = session.scalar(
            select(ApiUsage)
            .where(
                ApiUsage.workspace_id == context.workspace_id,
                ApiUsage.research_run_id == latest.research_run_id,
                ApiUsage.provider == "companies_house",
                ApiUsage.operation == "company_insolvency",
                ApiUsage.succeeded.is_(False),
            )
            .order_by(ApiUsage.created_at.desc())
            .limit(1)
        )
        if failure is not None:
            insolvency_request_failure = ProviderFailureItem.model_validate(failure)
    source_items = []
    for item in sources:
        source_item = SourceItem.model_validate(item)
        # Companies House/OpenRegister returned this official record successfully at
        # retrieval time. The human-facing link itself is not checked here.
        availability = _source_availability_status(item)
        source_items.append(source_item.model_copy(update={"availability_status": availability}))
    return CompanyProfile(
        id=company.id,
        name=company.name,
        jurisdiction=company.jurisdiction,
        register_id=company.register_id,
        legal_form=company.legal_form,
        status=company.status,
        incorporation_date=company.incorporation_date,
        last_researched_at=company.last_researched_at,
        latest_snapshot_version=latest.version if latest else None,
        latest_snapshot_at=latest.captured_at if latest else None,
        registered_address=company.registered_address,
        snapshots=[
            SnapshotItem.model_validate(item).model_copy(
                update={"data": redact_charge_snapshot_text(item.data)}
            )
            for item in snapshots
        ],
        research_runs=[ResearchRunItem.model_validate(item) for item in runs],
        sources=source_items,
        findings=[
            FindingItem(
                id=item.id,
                research_run_id=item.research_run_id,
                claim=item.claim,
                category=item.category,
                verification_state=item.verification_state,
                # Legacy stored scores were model self-reports, not calibrated probabilities.
                confidence=None,
                reasoning=item.reasoning,
                evidence_quality=quality_by_finding.get(str(item.id)),
                evidence=evidence_by_finding.get(item.id, []),
            )
            for item in findings
        ],
        reports=[ReportItem.model_validate(item) for item in reports],
        changes=[ChangeItem.model_validate(item) for item in changes],
        insolvency_request_failure=insolvency_request_failure,
    )
