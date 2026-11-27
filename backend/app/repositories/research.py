"""Research execution, source, and finding repositories."""

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Company, Finding, FindingSource, ResearchRun, Source
from app.schemas.persistence import FindingCreate, ResearchRunCreate, SourceCreate


class ResearchRepository:
    def create_run(
        self, session: Session, workspace_id: uuid.UUID, payload: ResearchRunCreate
    ) -> ResearchRun:
        company = session.scalar(
            select(Company).where(
                Company.id == payload.company_id, Company.workspace_id == workspace_id
            )
        )
        if company is None:
            raise LookupError("Company was not found in this workspace")
        run = ResearchRun(workspace_id=workspace_id, **payload.model_dump())
        session.add(run)
        session.flush()
        return run

    def finish_run(
        self,
        session: Session,
        workspace_id: uuid.UUID,
        run_id: uuid.UUID,
        *,
        status: str,
        finished_at: datetime | None,
        error_code: str | None,
    ) -> ResearchRun:
        run = session.scalar(
            select(ResearchRun).where(
                ResearchRun.id == run_id, ResearchRun.workspace_id == workspace_id
            )
        )
        if run is None:
            raise LookupError("Research run was not found in this workspace")
        run.status = status
        run.finished_at = finished_at
        run.error_code = error_code
        session.flush()
        return run

    def create_source(
        self,
        session: Session,
        workspace_id: uuid.UUID,
        payload: SourceCreate,
        *,
        research_run_id: uuid.UUID | None = None,
    ) -> Source:
        source = Source(
            workspace_id=workspace_id,
            research_run_id=research_run_id,
            **payload.model_dump(),
        )
        session.add(source)
        session.flush()
        return source

    def create_finding(
        self,
        session: Session,
        workspace_id: uuid.UUID,
        research_run_id: uuid.UUID,
        payload: FindingCreate,
    ) -> Finding:
        run = session.scalar(
            select(ResearchRun).where(
                ResearchRun.id == research_run_id,
                ResearchRun.workspace_id == workspace_id,
            )
        )
        if run is None:
            raise LookupError("Research run was not found in this workspace")
        source_ids = set(payload.sources)
        if source_ids:
            found_ids = set(
                session.scalars(
                    select(Source.id).where(
                        Source.workspace_id == workspace_id, Source.id.in_(source_ids)
                    )
                )
            )
            if source_ids != found_ids:
                raise LookupError("One or more evidence sources were not found in this workspace")
        finding = Finding(
            workspace_id=workspace_id,
            research_run_id=research_run_id,
            claim=payload.claim,
            category=payload.category,
            verification_state=payload.verification_state.value,
            confidence=payload.confidence,
            reasoning=payload.reasoning,
        )
        session.add(finding)
        session.flush()
        session.add_all(
            FindingSource(
                workspace_id=workspace_id,
                finding_id=finding.id,
                source_id=source_id,
                locator=payload.source_locators.get(source_id),
            )
            for source_id in sorted(source_ids, key=str)
        )
        session.flush()
        return finding
