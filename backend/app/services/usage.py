"""Provider usage accounting application service."""

import uuid

from sqlalchemy.orm import Session

from app.models import ApiUsage
from app.repositories.usage import UsageRepository
from app.schemas.persistence import ApiUsageCreate


class UsageService:
    def __init__(self, repository: UsageRepository | None = None) -> None:
        self.repository = repository or UsageRepository()

    def record(
        self, session: Session, workspace_id: uuid.UUID, payload: ApiUsageCreate
    ) -> ApiUsage:
        with session.begin():
            usage = self.repository.create(session, workspace_id, payload)
        return usage
