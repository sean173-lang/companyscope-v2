"""Deterministic snapshot hashing, comparison, storage, and change recording."""

import hashlib
import json
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.models import CompanySnapshot, CorporateChange
from app.repositories.snapshots import SnapshotRepository
from app.schemas.persistence import SnapshotCreate, SnapshotDifference


def _json_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _json_value(value[key]) for key in sorted(value, key=str)}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    if isinstance(value, set):
        return sorted(
            (_json_value(item) for item in value), key=lambda item: json.dumps(item, sort_keys=True)
        )
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (Decimal, uuid.UUID)):
        return str(value)
    return value


def snapshot_fingerprint(data: dict[str, Any]) -> str:
    serialized = json.dumps(
        _json_value(data), ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    if isinstance(value, dict):
        if not value:
            return {prefix: {}}
        flattened: dict[str, Any] = {}
        for key in sorted(value, key=str):
            path = f"{prefix}.{key}" if prefix else str(key)
            flattened.update(_flatten(value[key], path))
        return flattened
    return {prefix: _json_value(value)}


def compare_snapshots(
    previous: dict[str, Any], current: dict[str, Any]
) -> list[SnapshotDifference]:
    """Compare normalized leaf paths and return stable, path-sorted changes."""
    before, after = _flatten(previous), _flatten(current)
    changes: list[SnapshotDifference] = []
    for path in sorted(before.keys() | after.keys()):
        if path not in before:
            changes.append(
                SnapshotDifference(field_path=path, change_type="added", current_value=after[path])
            )
        elif path not in after:
            changes.append(
                SnapshotDifference(
                    field_path=path, change_type="removed", previous_value=before[path]
                )
            )
        elif before[path] != after[path]:
            changes.append(
                SnapshotDifference(
                    field_path=path,
                    change_type="updated",
                    previous_value=before[path],
                    current_value=after[path],
                )
            )
    return changes


class SnapshotService:
    def __init__(self, repository: SnapshotRepository | None = None) -> None:
        self.repository = repository or SnapshotRepository()

    def save(
        self,
        session: Session,
        workspace_id: uuid.UUID,
        company_id: uuid.UUID,
        payload: SnapshotCreate,
    ) -> CompanySnapshot:
        data = _json_value(payload.data)
        with session.begin():
            self.repository.lock_company(session, workspace_id, company_id)
            previous = self.repository.latest(session, workspace_id, company_id)
            current = self.repository.create(
                session,
                workspace_id=workspace_id,
                company_id=company_id,
                data=data,
                content_sha256=snapshot_fingerprint(data),
                captured_at=payload.captured_at,
                research_run_id=payload.research_run_id,
            )
            if previous is not None:
                for diff in compare_snapshots(previous.data, data):
                    session.add(
                        CorporateChange(
                            workspace_id=workspace_id,
                            company_id=company_id,
                            from_snapshot_id=previous.id,
                            to_snapshot_id=current.id,
                            change_type=diff.change_type,
                            summary=f"{diff.field_path} {diff.change_type}",
                            details=diff.model_dump(mode="json"),
                        )
                    )
                session.flush()
        return current

    def history(
        self, session: Session, workspace_id: uuid.UUID, company_id: uuid.UUID
    ) -> list[CompanySnapshot]:
        return self.repository.history(session, workspace_id, company_id)
