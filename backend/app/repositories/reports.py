"""Versioned report and evidence relationship repository."""

import hashlib
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Company, Finding, Report, ReportFinding, ResearchRun
from app.schemas.persistence import ReportCreate


class ReportRepository:
    def create(self, session: Session, workspace_id: uuid.UUID, payload: ReportCreate) -> Report:
        company = session.scalar(
            select(Company)
            .where(Company.id == payload.company_id, Company.workspace_id == workspace_id)
            .with_for_update()
        )
        if company is None:
            raise LookupError("Company was not found in this workspace")
        if payload.research_run_id is not None:
            run = session.scalar(
                select(ResearchRun).where(
                    ResearchRun.id == payload.research_run_id,
                    ResearchRun.company_id == payload.company_id,
                    ResearchRun.workspace_id == workspace_id,
                )
            )
            if run is None:
                raise LookupError("Research run was not found for this company and workspace")
        finding_ids = set(payload.finding_ids)
        findings = set()
        if finding_ids:
            findings = set(
                session.scalars(
                    select(Finding.id)
                    .join(ResearchRun, Finding.research_run_id == ResearchRun.id)
                    .where(
                        Finding.workspace_id == workspace_id,
                        ResearchRun.workspace_id == workspace_id,
                        ResearchRun.company_id == payload.company_id,
                        Finding.id.in_(finding_ids),
                        *(
                            [Finding.research_run_id == payload.research_run_id]
                            if payload.research_run_id is not None
                            else []
                        ),
                    )
                )
            )
        if findings != finding_ids:
            raise LookupError("One or more findings were not found in this workspace")
        latest_version = (
            session.scalar(
                select(func.max(Report.version)).where(
                    Report.workspace_id == workspace_id,
                    Report.company_id == payload.company_id,
                    Report.report_type == payload.report_type,
                )
            )
            or 0
        )
        report = Report(
            workspace_id=workspace_id,
            company_id=payload.company_id,
            research_run_id=payload.research_run_id,
            report_type=payload.report_type,
            version=latest_version + 1,
            title=payload.title,
            body=payload.body,
            content_sha256=hashlib.sha256(payload.body.encode("utf-8")).hexdigest(),
        )
        session.add(report)
        session.flush()
        session.add_all(
            ReportFinding(
                workspace_id=workspace_id,
                report_id=report.id,
                finding_id=finding_id,
                position=position,
            )
            for position, finding_id in enumerate(payload.finding_ids)
        )
        session.flush()
        return report
