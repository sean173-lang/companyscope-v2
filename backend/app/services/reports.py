"""Report persistence application service."""

import uuid

from sqlalchemy.orm import Session

from app.models import Report
from app.repositories.reports import ReportRepository
from app.schemas.persistence import ReportCreate


class ReportService:
    def __init__(self, repository: ReportRepository | None = None) -> None:
        self.repository = repository or ReportRepository()

    def save_report(
        self, session: Session, workspace_id: uuid.UUID, payload: ReportCreate
    ) -> Report:
        with session.begin():
            report = self.repository.create(session, workspace_id, payload)
        return report
