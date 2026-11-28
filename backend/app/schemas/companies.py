"""Workspace-scoped company and research history response schemas."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CompanyListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    jurisdiction: str
    register_id: str
    legal_form: str | None
    status: str | None
    incorporation_date: date | None
    last_researched_at: datetime | None
    latest_snapshot_version: int | None
    latest_snapshot_at: datetime | None


class CompanyProfileItem(BaseModel):
    """Read-only profile objects are built directly from SQLAlchemy rows."""

    model_config = ConfigDict(from_attributes=True)


class SnapshotItem(CompanyProfileItem):
    id: UUID
    version: int
    captured_at: datetime
    data: dict[str, Any]


class ProviderFailureItem(CompanyProfileItem):
    provider: str
    operation: str
    error_code: str | None
    created_at: datetime


class ResearchRunItem(CompanyProfileItem):
    id: UUID
    status: str
    trigger: str
    started_at: datetime
    finished_at: datetime | None
    error_code: str | None


class SourceItem(CompanyProfileItem):
    id: UUID
    research_run_id: UUID | None
    canonical_url: str
    title: str | None
    publisher: str | None
    source_type: str
    retrieved_at: datetime
    published_at: datetime | None
    content_sha256: str | None = None
    availability_status: Literal["accessible_at_retrieval", "unavailable", "unchecked"] = (
        "unchecked"
    )


class FindingEvidenceItem(BaseModel):
    source_id: UUID
    locator: str | None


class FindingItem(BaseModel):
    id: UUID
    research_run_id: UUID
    claim: str
    category: str
    verification_state: Literal["supported", "conflicting", "unverified", "inference"]
    confidence: Decimal | None
    reasoning: str | None
    evidence_quality: dict[str, str | int] | None = None
    evidence: list[FindingEvidenceItem]


class ReportItem(CompanyProfileItem):
    id: UUID
    research_run_id: UUID | None
    report_type: str
    title: str
    version: int
    body: str
    generated_at: datetime


class ChangeItem(CompanyProfileItem):
    id: UUID
    from_snapshot_id: UUID
    to_snapshot_id: UUID
    change_type: str
    summary: str
    details: dict[str, Any]
    detected_at: datetime


class CompanyProfile(CompanyListItem):
    registered_address: dict[str, Any] | None
    snapshots: list[SnapshotItem]
    research_runs: list[ResearchRunItem]
    sources: list[SourceItem]
    findings: list[FindingItem]
    reports: list[ReportItem]
    changes: list[ChangeItem]
    insolvency_request_failure: ProviderFailureItem | None = None
