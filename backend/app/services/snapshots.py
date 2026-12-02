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
from app.services.charge_data import redact_charge_snapshot_text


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
    previous_version = previous.get("snapshot_schema_version", 1)
    current_version = current.get("snapshot_schema_version", 1)
    comparable_previous = dict(previous)
    comparable_current = dict(current)
    # Schema metadata controls comparison behavior; it is not company data.
    comparable_previous.pop("snapshot_schema_version", None)
    comparable_current.pop("snapshot_schema_version", None)
    # Source discovery and capture provenance can vary on every research run;
    # they are retained in the snapshot but are not company changes.
    comparable_previous.pop("source_urls", None)
    comparable_current.pop("source_urls", None)
    # Per-run AI evidence quality is evaluation metadata, not a corporate change.
    comparable_previous.pop("analysis_quality", None)
    comparable_current.pop("analysis_quality", None)
    # Model-generated executive analysis is recorded for briefing and audit, not
    # a deterministic change to the company's registry state.
    comparable_previous.pop("intelligence", None)
    comparable_current.pop("intelligence", None)
    for comparable in (comparable_previous, comparable_current):
        registry_profile = comparable.get("registry_profile")
        if isinstance(registry_profile, dict):
            profile_data = dict(registry_profile)
            profile_data.pop("source", None)
            data = profile_data.get("data")
            if isinstance(data, dict):
                data = dict(data)
                data.pop("registry_field_coverage", None)
                profile_data["data"] = data
            comparable["registry_profile"] = profile_data
    # Older snapshots predate the enriched registry section. Its first appearance
    # is additional coverage, not evidence that the company itself changed.
    if (
        not isinstance(previous_version, int)
        or not isinstance(current_version, int)
        or previous_version < 2
        or current_version < 2
    ):
        comparable_previous.pop("registry_profile", None)
        comparable_current.pop("registry_profile", None)
    # Governance retrieval is newly added in v3. Its first capture is coverage
    # enrichment, not evidence that the company changed since a v1/v2 snapshot.
    elif previous_version < 3 or current_version < 3:
        for comparable in (comparable_previous, comparable_current):
            registry_profile = comparable.get("registry_profile")
            if isinstance(registry_profile, dict):
                profile_data = dict(registry_profile)
                data = profile_data.get("data")
                if isinstance(data, dict):
                    data = dict(data)
                    data.pop("governance", None)
                    profile_data["data"] = data
                comparable["registry_profile"] = profile_data
    else:
        # Incomplete captures can omit records or fields and must not turn into
        # apparent officer resignations or PSC cessations. Compare a collection's
        # records only when both snapshots establish complete coverage.
        previous_profile = comparable_previous.get("registry_profile")
        current_profile = comparable_current.get("registry_profile")
        previous_profile = dict(previous_profile) if isinstance(previous_profile, dict) else {}
        current_profile = dict(current_profile) if isinstance(current_profile, dict) else {}
        previous_data = previous_profile.get("data")
        current_data = current_profile.get("data")
        previous_data = dict(previous_data) if isinstance(previous_data, dict) else {}
        current_data = dict(current_data) if isinstance(current_data, dict) else {}
        previous_governance = previous_data.get("governance")
        current_governance = current_data.get("governance")
        previous_governance = (
            dict(previous_governance) if isinstance(previous_governance, dict) else {}
        )
        current_governance = (
            dict(current_governance) if isinstance(current_governance, dict) else {}
        )
        reliable_statuses = {"complete", "confirmed_empty"}
        for collection_name in ("officers", "significant_control"):
            previous_collection = previous_governance.get(collection_name)
            current_collection = current_governance.get(collection_name)
            previous_collection = (
                dict(previous_collection) if isinstance(previous_collection, dict) else {}
            )
            current_collection = (
                dict(current_collection) if isinstance(current_collection, dict) else {}
            )
            coverage_is_reliable = (
                previous_collection.get("status") in reliable_statuses
                and current_collection.get("status") in reliable_statuses
            )
            if not coverage_is_reliable:
                previous_collection.pop("items", None)
                current_collection.pop("items", None)
            # Capture state is useful in the saved snapshot/UI, but not a company
            # change. Retrieval metadata is similarly volatile.
            previous_collection.pop("status", None)
            previous_collection.pop("retrieval", None)
            current_collection.pop("status", None)
            current_collection.pop("retrieval", None)
            previous_governance[collection_name] = previous_collection
            current_governance[collection_name] = current_collection
        previous_data["governance"] = previous_governance
        current_data["governance"] = current_governance
        previous_profile["data"] = previous_data
        current_profile["data"] = current_data
        comparable_previous["registry_profile"] = previous_profile
        comparable_current["registry_profile"] = current_profile
    versions_support_corporate_records = (
        isinstance(previous_version, int)
        and isinstance(current_version, int)
        and previous_version >= 4
        and current_version >= 4
    )
    if not versions_support_corporate_records:
        # Filing/risk sections first appear in v4; do not report added fields
        # when comparing any earlier snapshot schema.
        for comparable in (comparable_previous, comparable_current):
            registry_profile = comparable.get("registry_profile")
            if isinstance(registry_profile, dict):
                profile_data = registry_profile.get("data")
                if isinstance(profile_data, dict):
                    profile_data = dict(profile_data)
                    profile_data.pop("filings", None)
                    profile_data.pop("risk", None)
                    registry_profile = dict(registry_profile)
                    registry_profile["data"] = profile_data
                    comparable["registry_profile"] = registry_profile
    else:
        # An incomplete current capture cannot imply a filing, charge, or
        # proceeding was removed. Compare those records only across two reliable
        # collection captures; retain all original JSON on the saved snapshots.
        comparable_profiles = []
        for comparable in (comparable_previous, comparable_current):
            registry_profile = comparable.get("registry_profile")
            registry_profile = dict(registry_profile) if isinstance(registry_profile, dict) else {}
            data = registry_profile.get("data")
            data = dict(data) if isinstance(data, dict) else {}
            risk = data.get("risk")
            risk = dict(risk) if isinstance(risk, dict) else {}
            comparable_profiles.append((comparable, registry_profile, data, risk))
        collection_paths = (
            ("filings",),
            ("risk", "charges"),
            ("risk", "insolvency"),
        )
        for path in collection_paths:
            collections: list[dict[str, Any]] = []
            for _comparable, _registry_profile, data, risk in comparable_profiles:
                container = risk if path[0] == "risk" else data
                collection_value = container.get(path[-1])
                collections.append(
                    dict(collection_value) if isinstance(collection_value, dict) else {}
                )
            coverage_is_reliable = all(
                collection.get("status") in {"complete", "confirmed_empty"}
                for collection in collections
            )
            for collection in collections:
                if not coverage_is_reliable:
                    collection.pop("items", None)
                collection.pop("status", None)
                collection.pop("retrieval", None)
                if path == ("filings",):
                    collection.pop("filing_history_status", None)
            for (comparable, _registry_profile, data, risk), collection in zip(
                comparable_profiles, collections, strict=True
            ):
                container = risk if path[0] == "risk" else data
                container[path[-1]] = collection
                if path[0] == "risk":
                    data["risk"] = risk
                _registry_profile["data"] = data
                comparable["registry_profile"] = _registry_profile
    versions_support_charge_detail_fields = (
        isinstance(previous_version, int)
        and isinstance(current_version, int)
        and previous_version >= 5
        and current_version >= 5
    )
    if not versions_support_charge_detail_fields:
        # Charge particulars and linked transactions first appear in v5. Their
        # capture on an existing v4 charge is enrichment, not a new register event.
        enriched_charge_fields = {
            "charge_id",
            "acquired_on",
            "covering_instrument_date",
            "particulars",
            "secured_details",
            "transactions",
        }
        for comparable in (comparable_previous, comparable_current):
            registry_profile = comparable.get("registry_profile")
            if not isinstance(registry_profile, dict):
                continue
            profile_data = registry_profile.get("data")
            if not isinstance(profile_data, dict):
                continue
            profile_data = dict(profile_data)
            risk = profile_data.get("risk")
            if not isinstance(risk, dict):
                continue
            risk = dict(risk)
            charges = risk.get("charges")
            if not isinstance(charges, dict):
                continue
            charges = dict(charges)
            charge_items = charges.get("items")
            if isinstance(charge_items, list):
                charges["items"] = [
                    {key: value for key, value in item.items() if key not in enriched_charge_fields}
                    if isinstance(item, dict)
                    else item
                    for item in charge_items
                ]
            risk["charges"] = charges
            profile_data["risk"] = risk
            registry_profile = dict(registry_profile)
            registry_profile["data"] = profile_data
            comparable["registry_profile"] = registry_profile
    versions_support_corporate_charge_entities = (
        isinstance(previous_version, int)
        and isinstance(current_version, int)
        and previous_version >= 6
        and current_version >= 6
    )
    if not versions_support_corporate_charge_entities:
        # Explicitly typed legal entities on a charge first appear in v6.
        for comparable in (comparable_previous, comparable_current):
            registry_profile = comparable.get("registry_profile")
            if not isinstance(registry_profile, dict):
                continue
            registry_profile = dict(registry_profile)
            profile_data = registry_profile.get("data")
            if not isinstance(profile_data, dict):
                continue
            profile_data = dict(profile_data)
            risk = profile_data.get("risk")
            if not isinstance(risk, dict):
                continue
            risk = dict(risk)
            charges = risk.get("charges")
            if not isinstance(charges, dict):
                continue
            charges = dict(charges)
            charge_items = charges.get("items")
            if isinstance(charge_items, list):
                charges["items"] = [
                    {
                        key: value
                        for key, value in item.items()
                        if key != "corporate_entities_entitled"
                    }
                    if isinstance(item, dict)
                    else item
                    for item in charge_items
                ]
            risk["charges"] = charges
            profile_data["risk"] = risk
            registry_profile["data"] = profile_data
            comparable["registry_profile"] = registry_profile
    # Compare a redacted projection so adding the new privacy filter cannot emit
    # a false corporate change for an existing description containing bank details.
    comparable_previous = redact_charge_snapshot_text(comparable_previous)
    comparable_current = redact_charge_snapshot_text(comparable_current)
    before, after = _flatten(comparable_previous), _flatten(comparable_current)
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


def build_corporate_change_record(
    *,
    workspace_id: uuid.UUID,
    company_id: uuid.UUID,
    from_snapshot_id: uuid.UUID,
    to_snapshot_id: uuid.UUID,
    differences: list[SnapshotDifference],
) -> CorporateChange | None:
    """Persist one event per snapshot pair, retaining every field difference.

    The database's ``uq_corporate_change_pair`` intentionally permits one change
    event for each transition; multiple leaf differences belong in that event's
    JSON details rather than as duplicate rows for the same pair.
    """
    if not differences:
        return None

    change_types = {difference.change_type for difference in differences}
    change_type = next(iter(change_types)) if len(change_types) == 1 else "updated"
    serialized_differences = [difference.model_dump(mode="json") for difference in differences]
    if len(serialized_differences) == 1:
        summary = f"{differences[0].field_path} {differences[0].change_type}"
        details = serialized_differences[0]
    else:
        summary = f"{len(serialized_differences)} profile fields changed"
        details = {
            "difference_count": len(serialized_differences),
            "differences": serialized_differences,
        }

    return CorporateChange(
        workspace_id=workspace_id,
        company_id=company_id,
        from_snapshot_id=from_snapshot_id,
        to_snapshot_id=to_snapshot_id,
        change_type=change_type,
        summary=summary,
        details=details,
    )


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
                change_record = build_corporate_change_record(
                    workspace_id=workspace_id,
                    company_id=company_id,
                    from_snapshot_id=previous.id,
                    to_snapshot_id=current.id,
                    differences=compare_snapshots(previous.data, data),
                )
                if change_record is not None:
                    session.add(change_record)
                session.flush()
        return current

    def history(
        self, session: Session, workspace_id: uuid.UUID, company_id: uuid.UUID
    ) -> list[CompanySnapshot]:
        return self.repository.history(session, workspace_id, company_id)
