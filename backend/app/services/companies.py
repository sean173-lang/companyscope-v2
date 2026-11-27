"""Company profile application service."""

import uuid

from sqlalchemy.orm import Session

from app.models import Company
from app.repositories.companies import CompanyRepository
from app.schemas.persistence import CompanyCreate


class CompanyService:
    def __init__(self, repository: CompanyRepository | None = None) -> None:
        self.repository = repository or CompanyRepository()

    def create_profile(
        self, session: Session, workspace_id: uuid.UUID, payload: CompanyCreate
    ) -> Company:
        with session.begin():
            company = self.repository.create(session, workspace_id, payload)
        return company

    def get_profile(
        self, session: Session, workspace_id: uuid.UUID, company_id: uuid.UUID
    ) -> Company | None:
        return self.repository.get(session, workspace_id, company_id)
