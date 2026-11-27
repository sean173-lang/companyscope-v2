"""Research execution and claim/evidence application service."""

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models import Finding, ResearchRun, Source
from app.repositories.research import ResearchRepository
from app.schemas.persistence import (
    FindingCreate,
    ResearchRunCreate,
    ResearchRunUpdate,
    SourceCreate,
)


class ResearchService:
    def __init__(self, repository: ResearchRepository | None = None) -> None:
        self.repository = repository or ResearchRepository()

    def record_execution(
        self, session: Session, workspace_id: uuid.UUID, payload: ResearchRunCreate
    ) -> ResearchRun:
        with session.begin():
            run = self.repository.create_run(session, workspace_id, payload)
        return run

    def finish_execution(
        self,
        session: Session,
        workspace_id: uuid.UUID,
        run_id: uuid.UUID,
        payload: ResearchRunUpdate,
    ) -> ResearchRun:
        finished_at = payload.finished_at
        if payload.status.value in {"succeeded", "failed", "cancelled"} and finished_at is None:
            finished_at = datetime.now(UTC)
        with session.begin():
            run = self.repository.finish_run(
                session,
                workspace_id,
                run_id,
                status=payload.status.value,
                finished_at=finished_at,
                error_code=payload.error_code,
            )
        return run

    def save_source(
        self,
        session: Session,
        workspace_id: uuid.UUID,
        payload: SourceCreate,
        research_run_id: uuid.UUID | None = None,
    ) -> Source:
        with session.begin():
            source = self.repository.create_source(
                session, workspace_id, payload, research_run_id=research_run_id
            )
        return source

    def save_finding(
        self,
        session: Session,
        workspace_id: uuid.UUID,
        research_run_id: uuid.UUID,
        payload: FindingCreate,
    ) -> Finding:
        with session.begin():
            finding = self.repository.create_finding(
                session, workspace_id, research_run_id, payload
            )
        return finding
