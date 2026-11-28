"""SQLAlchemy models. Tenant-owned rows carry workspace_id for RLS enforcement."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class VerificationState(StrEnum):
    SUPPORTED = "supported"
    CONFLICTING = "conflicting"
    UNVERIFIED = "unverified"
    INFERENCE = "inference"


class ResearchRunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class Workspace(TimestampMixin, Base):
    __tablename__ = "workspaces"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    members: Mapped[list[WorkspaceMember]] = relationship(back_populates="workspace")
    companies: Mapped[list[Company]] = relationship(back_populates="workspace")


class WorkspaceMember(TimestampMixin, Base):
    """Maps a Supabase Auth user UUID to a workspace; no local credential material."""

    __tablename__ = "workspace_members"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id", "auth_user_id", name="uq_workspace_members_workspace_user"
        ),
        CheckConstraint("role IN ('owner', 'admin', 'member', 'viewer')", name="role_valid"),
        Index("ix_workspace_members_auth_user_id", "auth_user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    auth_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'member'"))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    workspace: Mapped[Workspace] = relationship(back_populates="members")


class ResearchExecutionGrant(Base):
    """Short-lived, single-use capability issued after authenticated workspace checks."""

    __tablename__ = "research_execution_grants"
    __table_args__ = (
        CheckConstraint("token_sha256 ~ '^[0-9a-f]{64}$'", name="token_sha256_valid"),
        CheckConstraint("jurisdiction IN ('GB', 'DE')", name="jurisdiction_valid"),
        CheckConstraint("length(trim(company_name)) BETWEEN 2 AND 200", name="company_name_valid"),
        Index("ix_research_execution_grants_expiry", "expires_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    auth_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    token_sha256: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    company_number: Mapped[str | None] = mapped_column(String(16))
    jurisdiction: Mapped[str] = mapped_column(String(2), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Company(TimestampMixin, Base):
    __tablename__ = "companies"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id", "jurisdiction", "register_id", name="uq_company_workspace_register"
        ),
        UniqueConstraint("id", "workspace_id", name="uq_companies_id_workspace"),
        CheckConstraint("length(trim(name)) > 0", name="name_nonempty"),
        CheckConstraint("length(trim(jurisdiction)) > 0", name="jurisdiction_nonempty"),
        CheckConstraint("length(trim(register_id)) > 0", name="register_id_nonempty"),
        Index("ix_companies_workspace_name", "workspace_id", "name"),
        Index("ix_companies_workspace_updated", "workspace_id", "updated_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    jurisdiction: Mapped[str] = mapped_column(String(16), nullable=False)
    register_id: Mapped[str] = mapped_column(String(128), nullable=False)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    legal_form: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str | None] = mapped_column(String(80))
    registered_address: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    incorporation_date: Mapped[date | None] = mapped_column(Date())
    last_researched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    workspace: Mapped[Workspace] = relationship(back_populates="companies")
    snapshots: Mapped[list[CompanySnapshot]] = relationship(back_populates="company")
    research_runs: Mapped[list[ResearchRun]] = relationship(back_populates="company")
    reports: Mapped[list[Report]] = relationship(back_populates="company")


class ResearchRun(TimestampMixin, Base):
    __tablename__ = "research_runs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "workspace_id"],
            ["companies.id", "companies.workspace_id"],
            ondelete="CASCADE",
            name="fk_research_runs_company_workspace",
        ),
        UniqueConstraint("id", "workspace_id", name="uq_research_runs_id_workspace"),
        UniqueConstraint(
            "id", "company_id", "workspace_id", name="uq_research_runs_id_company_workspace"
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')",
            name="status_valid",
        ),
        CheckConstraint(
            "finished_at IS NULL OR finished_at >= started_at", name="finished_after_started"
        ),
        Index("ix_research_runs_workspace_created", "workspace_id", "created_at"),
        Index("ix_research_runs_company_status", "company_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'queued'"))
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    trigger: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'manual'")
    )
    error_code: Mapped[str | None] = mapped_column(String(80))

    company: Mapped[Company] = relationship(back_populates="research_runs")
    findings: Mapped[list[Finding]] = relationship(back_populates="research_run")


class CompanySnapshot(TimestampMixin, Base):
    __tablename__ = "company_snapshots"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "workspace_id"],
            ["companies.id", "companies.workspace_id"],
            ondelete="CASCADE",
            name="fk_company_snapshots_company_workspace",
        ),
        ForeignKeyConstraint(
            ["research_run_id", "company_id", "workspace_id"],
            ["research_runs.id", "research_runs.company_id", "research_runs.workspace_id"],
            ondelete="RESTRICT",
            name="fk_company_snapshots_run_workspace",
        ),
        UniqueConstraint("company_id", "version", name="uq_company_snapshot_version"),
        UniqueConstraint(
            "id", "company_id", "workspace_id", name="uq_snapshot_id_company_workspace"
        ),
        CheckConstraint("version > 0", name="version_positive"),
        CheckConstraint("content_sha256 ~ '^[0-9a-f]{64}$'", name="content_sha256_valid"),
        Index("ix_company_snapshots_workspace_captured", "workspace_id", "captured_at"),
        Index("ix_company_snapshots_company_version", "company_id", "version"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    research_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)

    company: Mapped[Company] = relationship(back_populates="snapshots")


class Source(TimestampMixin, Base):
    __tablename__ = "sources"
    __table_args__ = (
        ForeignKeyConstraint(
            ["research_run_id", "workspace_id"],
            ["research_runs.id", "research_runs.workspace_id"],
            ondelete="RESTRICT",
            name="fk_sources_run_workspace",
        ),
        UniqueConstraint("id", "workspace_id", name="uq_sources_id_workspace"),
        CheckConstraint(
            "raw_content IS NULL OR retention_permitted", name="raw_content_retention_permitted"
        ),
        Index("ix_sources_workspace_retrieved", "workspace_id", "retrieved_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    research_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    canonical_url: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str | None] = mapped_column(String(500))
    publisher: Mapped[str | None] = mapped_column(String(200))
    source_type: Mapped[str] = mapped_column(String(48), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    content_sha256: Mapped[str | None] = mapped_column(String(64))
    retention_permitted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    raw_content: Mapped[str | None] = mapped_column(Text)


class Finding(TimestampMixin, Base):
    __tablename__ = "findings"
    __table_args__ = (
        ForeignKeyConstraint(
            ["research_run_id", "workspace_id"],
            ["research_runs.id", "research_runs.workspace_id"],
            ondelete="CASCADE",
            name="fk_findings_run_workspace",
        ),
        UniqueConstraint("id", "workspace_id", name="uq_findings_id_workspace"),
        CheckConstraint(
            "verification_state IN ('supported', 'conflicting', 'unverified', 'inference')",
            name="verification_state_valid",
        ),
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)", name="confidence_range"
        ),
        Index("ix_findings_workspace_state", "workspace_id", "verification_state"),
        Index("ix_findings_run_created", "research_run_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    research_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    claim: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    verification_state: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'unverified'")
    )
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    reasoning: Mapped[str | None] = mapped_column(Text)

    research_run: Mapped[ResearchRun] = relationship(back_populates="findings")
    sources: Mapped[list[FindingSource]] = relationship(back_populates="finding")


class FindingSource(Base):
    __tablename__ = "finding_sources"
    __table_args__ = (
        ForeignKeyConstraint(
            ["finding_id", "workspace_id"],
            ["findings.id", "findings.workspace_id"],
            ondelete="CASCADE",
            name="fk_finding_sources_finding_workspace",
        ),
        ForeignKeyConstraint(
            ["source_id", "workspace_id"],
            ["sources.id", "sources.workspace_id"],
            ondelete="CASCADE",
            name="fk_finding_sources_source_workspace",
        ),
        UniqueConstraint("finding_id", "source_id", "locator", name="uq_finding_source_locator"),
        CheckConstraint("relevance >= 0 AND relevance <= 1", name="relevance_range"),
        Index("ix_finding_sources_finding_workspace", "finding_id", "workspace_id"),
        Index("ix_finding_sources_source_workspace", "source_id", "workspace_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    finding_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    source_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    locator: Mapped[str | None] = mapped_column(String(300))
    relevance: Mapped[Decimal] = mapped_column(
        Numeric(4, 3), nullable=False, server_default=text("1")
    )

    finding: Mapped[Finding] = relationship(back_populates="sources")


class Report(TimestampMixin, Base):
    __tablename__ = "reports"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "workspace_id"],
            ["companies.id", "companies.workspace_id"],
            ondelete="CASCADE",
            name="fk_reports_company_workspace",
        ),
        ForeignKeyConstraint(
            ["research_run_id", "company_id", "workspace_id"],
            ["research_runs.id", "research_runs.company_id", "research_runs.workspace_id"],
            ondelete="RESTRICT",
            name="fk_reports_run_workspace",
        ),
        UniqueConstraint(
            "company_id", "report_type", "version", name="uq_report_company_type_version"
        ),
        UniqueConstraint("id", "workspace_id", name="uq_reports_id_workspace"),
        CheckConstraint("version > 0", name="version_positive"),
        CheckConstraint("content_sha256 ~ '^[0-9a-f]{64}$'", name="content_sha256_valid"),
        Index("ix_reports_workspace_created", "workspace_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    research_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    report_type: Mapped[str] = mapped_column(String(48), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)

    company: Mapped[Company] = relationship(back_populates="reports")
    findings: Mapped[list[ReportFinding]] = relationship(back_populates="report")


class ReportFinding(Base):
    __tablename__ = "report_findings"
    __table_args__ = (
        ForeignKeyConstraint(
            ["report_id", "workspace_id"],
            ["reports.id", "reports.workspace_id"],
            ondelete="CASCADE",
            name="fk_report_findings_report_workspace",
        ),
        ForeignKeyConstraint(
            ["finding_id", "workspace_id"],
            ["findings.id", "findings.workspace_id"],
            ondelete="CASCADE",
            name="fk_report_findings_finding_workspace",
        ),
        UniqueConstraint("report_id", "finding_id", name="uq_report_finding"),
        Index("ix_report_findings_finding_workspace", "finding_id", "workspace_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    report_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    finding_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))

    report: Mapped[Report] = relationship(back_populates="findings")


class CorporateChange(TimestampMixin, Base):
    __tablename__ = "corporate_changes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "workspace_id"],
            ["companies.id", "companies.workspace_id"],
            ondelete="CASCADE",
            name="fk_corporate_changes_company_workspace",
        ),
        ForeignKeyConstraint(
            ["from_snapshot_id", "company_id", "workspace_id"],
            [
                "company_snapshots.id",
                "company_snapshots.company_id",
                "company_snapshots.workspace_id",
            ],
            ondelete="CASCADE",
            name="fk_corporate_changes_from_snapshot",
        ),
        ForeignKeyConstraint(
            ["to_snapshot_id", "company_id", "workspace_id"],
            [
                "company_snapshots.id",
                "company_snapshots.company_id",
                "company_snapshots.workspace_id",
            ],
            ondelete="CASCADE",
            name="fk_corporate_changes_to_snapshot",
        ),
        UniqueConstraint(
            "company_id", "from_snapshot_id", "to_snapshot_id", name="uq_corporate_change_pair"
        ),
        Index("ix_corporate_changes_workspace_detected", "workspace_id", "detected_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    from_snapshot_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    to_snapshot_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    change_type: Mapped[str] = mapped_column(String(32), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, server_default=text("'{}'")
    )
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Watchlist(TimestampMixin, Base):
    __tablename__ = "watchlists"
    __table_args__ = (
        UniqueConstraint("workspace_id", "name", name="uq_watchlist_workspace_name"),
        UniqueConstraint("id", "workspace_id", name="uq_watchlists_id_workspace"),
        CheckConstraint("length(trim(name)) > 0", name="name_nonempty"),
        Index("ix_watchlists_workspace_updated", "workspace_id", "updated_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))


class WatchlistCompany(Base):
    __tablename__ = "watchlist_companies"
    __table_args__ = (
        ForeignKeyConstraint(
            ["watchlist_id", "workspace_id"],
            ["watchlists.id", "watchlists.workspace_id"],
            ondelete="CASCADE",
            name="fk_watchlist_companies_watchlist_workspace",
        ),
        ForeignKeyConstraint(
            ["company_id", "workspace_id"],
            ["companies.id", "companies.workspace_id"],
            ondelete="CASCADE",
            name="fk_watchlist_companies_company_workspace",
        ),
        UniqueConstraint("watchlist_id", "company_id", name="uq_watchlist_company"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    watchlist_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ApiUsage(Base):
    __tablename__ = "api_usage"
    __table_args__ = (
        ForeignKeyConstraint(
            ["research_run_id", "workspace_id"],
            ["research_runs.id", "research_runs.workspace_id"],
            ondelete="RESTRICT",
            name="fk_api_usage_run_workspace",
        ),
        CheckConstraint("latency_ms >= 0", name="latency_nonnegative"),
        CheckConstraint(
            "input_tokens IS NULL OR input_tokens >= 0", name="input_tokens_nonnegative"
        ),
        CheckConstraint(
            "output_tokens IS NULL OR output_tokens >= 0", name="output_tokens_nonnegative"
        ),
        CheckConstraint(
            "estimated_cost IS NULL OR estimated_cost >= 0", name="estimated_cost_nonnegative"
        ),
        CheckConstraint(
            "usage_quantity IS NULL OR usage_quantity >= 0", name="usage_quantity_nonnegative"
        ),
        Index("ix_api_usage_workspace_created", "workspace_id", "created_at"),
        Index("ix_api_usage_workspace_provider", "workspace_id", "provider", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    research_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    provider: Mapped[str] = mapped_column(String(80), nullable=False)
    operation: Mapped[str] = mapped_column(String(120), nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    succeeded: Mapped[bool] = mapped_column(Boolean, nullable=False)
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    estimated_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 6), nullable=True)
    usage_unit: Mapped[str | None] = mapped_column(String(32))
    usage_quantity: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    error_code: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_workspace_created", "workspace_id", "created_at"),
        Index("ix_audit_logs_entity", "workspace_id", "entity_type", "entity_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    actor_auth_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    request_id: Mapped[str | None] = mapped_column(String(100))
    details: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, server_default=text("'{}'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
