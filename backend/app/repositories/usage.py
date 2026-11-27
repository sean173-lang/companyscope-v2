"""API usage accounting repository. Credentials and authorization data are not accepted."""

import uuid

from sqlalchemy.orm import Session

from app.models import ApiUsage
from app.schemas.persistence import ApiUsageCreate


class UsageRepository:
    def create(
        self, session: Session, workspace_id: uuid.UUID, payload: ApiUsageCreate
    ) -> ApiUsage:
        usage = ApiUsage(workspace_id=workspace_id, **payload.model_dump())
        session.add(usage)
        session.flush()
        return usage
