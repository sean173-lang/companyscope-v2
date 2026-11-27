from datetime import UTC, datetime
from decimal import Decimal

from app.services.snapshots import compare_snapshots, snapshot_fingerprint


def test_snapshot_fingerprint_is_independent_of_mapping_key_order() -> None:
    first = {"name": "Example Ltd", "registration": {"number": "123", "capital": Decimal("10.00")}}
    second = {"registration": {"capital": Decimal("10.00"), "number": "123"}, "name": "Example Ltd"}

    assert snapshot_fingerprint(first) == snapshot_fingerprint(second)


def test_snapshot_diff_is_stable_and_reports_added_removed_and_updated_fields() -> None:
    previous = {"status": "active", "address": {"town": "Leeds", "postcode": "LS1"}}
    current = {"status": "dissolved", "address": {"town": "Leeds"}, "company_number": "123"}

    changes = compare_snapshots(previous, current)

    assert [(item.field_path, item.change_type) for item in changes] == [
        ("address.postcode", "removed"),
        ("company_number", "added"),
        ("status", "updated"),
    ]
    assert compare_snapshots(previous, current) == changes


def test_snapshot_fingerprint_normalizes_utc_datetime() -> None:
    instant = datetime(2026, 1, 2, 3, 4, tzinfo=UTC)

    assert snapshot_fingerprint({"at": instant}) == snapshot_fingerprint(
        {"at": instant.isoformat()}
    )
