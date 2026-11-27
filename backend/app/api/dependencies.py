"""Authenticated database scopes used by protected integrations endpoints."""

from collections.abc import Iterator
from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.auth import get_authenticated_user
from app.db.session import get_session
from app.models import Workspace, WorkspaceMember


@dataclass(frozen=True)
class WorkspaceContext:
    user_id: UUID
    workspace_id: UUID
    session: Session


def get_authenticated_session(
    user_id: UUID = Depends(get_authenticated_user),
    session: Session = Depends(get_session),
) -> Iterator[Session]:
    """Set only the already-verified user subject, transaction-locally."""
    session.execute(
        text("SELECT set_config('companyscope.user_id', :user_id, true)"),
        {"user_id": str(user_id)},
    )
    yield session


def get_workspace_context(
    workspace_id: UUID | None = Header(default=None, alias="X-Workspace-ID"),
    user_id: UUID = Depends(get_authenticated_user),
    session: Session = Depends(get_authenticated_session),
) -> WorkspaceContext:
    query = (
        select(WorkspaceMember.workspace_id)
        .join(Workspace, Workspace.id == WorkspaceMember.workspace_id)
        .where(
            WorkspaceMember.auth_user_id == user_id,
            WorkspaceMember.is_active.is_(True),
            Workspace.is_active.is_(True),
        )
    )
    if workspace_id is not None:
        query = query.where(WorkspaceMember.workspace_id == workspace_id)
    else:
        query = query.order_by(Workspace.created_at, Workspace.id).limit(2)

    memberships = list(session.scalars(query))
    if not memberships:
        raise HTTPException(status_code=403, detail="No active workspace membership is available.")
    if workspace_id is None and len(memberships) > 1:
        raise HTTPException(status_code=400, detail="Choose a workspace for this request.")
    return WorkspaceContext(user_id=user_id, workspace_id=memberships[0], session=session)
