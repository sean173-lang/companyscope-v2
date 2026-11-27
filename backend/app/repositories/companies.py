"""Company profile repository."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Company
from app.schemas.persistence import CompanyCreate


class CompanyRepository:
    def create(self, session: Session, workspace_id: uuid.UUID, payload: CompanyCreate) -> Company:
        company = Company(workspace_id=workspace_id, **payload.model_dump())
        session.add(company)
        session.flush()
        return company

    def get(
        self, session: Session, workspace_id: uuid.UUID, company_id: uuid.UUID
    ) -> Company | None:
        return session.scalar(
            select(Company).where(Company.workspace_id == workspace_id, Company.id == company_id)
        )
