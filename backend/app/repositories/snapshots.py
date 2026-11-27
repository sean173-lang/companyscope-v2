"""Historical company snapshot repository."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Company, CompanySnapshot


class SnapshotRepository:
    def lock_company(
        self, session: Session, workspace_id: uuid.UUID, company_id: uuid.UUID
    ) -> None:
        company = session.scalar(
            select(Company)
            .where(Company.id == company_id, Company.workspace_id == workspace_id)
            .with_for_update()
        )
        if company is None:
            raise LookupError("Company was not found in this workspace")

    def latest(
        self, session: Session, workspace_id: uuid.UUID, company_id: uuid.UUID
    ) -> CompanySnapshot | None:
        return session.scalar(
            select(CompanySnapshot)
            .where(
                CompanySnapshot.workspace_id == workspace_id,
                CompanySnapshot.company_id == company_id,
            )
            .order_by(CompanySnapshot.version.desc())
            .limit(1)
        )

    def history(
        self, session: Session, workspace_id: uuid.UUID, company_id: uuid.UUID
    ) -> list[CompanySnapshot]:
        return list(
            session.scalars(
                select(CompanySnapshot)
                .where(
                    CompanySnapshot.workspace_id == workspace_id,
                    CompanySnapshot.company_id == company_id,
                )
                .order_by(CompanySnapshot.version.desc())
            )
        )

    def create(
        self,
        session: Session,
        *,
        workspace_id: uuid.UUID,
        company_id: uuid.UUID,
        data: dict[str, Any],
        content_sha256: str,
        captured_at: datetime | None,
        research_run_id: uuid.UUID | None,
    ) -> CompanySnapshot:
        self.lock_company(session, workspace_id, company_id)
        latest_version = (
            session.scalar(
                select(func.max(CompanySnapshot.version)).where(
                    CompanySnapshot.workspace_id == workspace_id,
                    CompanySnapshot.company_id == company_id,
                )
            )
            or 0
        )
        snapshot = CompanySnapshot(
            workspace_id=workspace_id,
            company_id=company_id,
            research_run_id=research_run_id,
            version=latest_version + 1,
            data=data,
            content_sha256=content_sha256,
            captured_at=captured_at,
        )
        session.add(snapshot)
        session.flush()
        return snapshot
