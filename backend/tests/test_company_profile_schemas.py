from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

from app.schemas.companies import (
    ChangeItem,
    CompanyProfileItem,
    ProviderFailureItem,
    ReportItem,
    ResearchRunItem,
    SnapshotItem,
    SourceItem,
)


def test_company_profile_items_validate_sqlalchemy_style_attributes() -> None:
    now = datetime.now(UTC)
    identity = uuid4()
    cases = (
        (SnapshotItem, {"id": identity, "version": 1, "captured_at": now, "data": {}}),
        (
            ResearchRunItem,
            {
                "id": identity,
                "status": "succeeded",
                "trigger": "manual",
                "started_at": now,
                "finished_at": now,
                "error_code": None,
            },
        ),
        (
            SourceItem,
            {
                "id": identity,
                "research_run_id": None,
                "canonical_url": "https://example.invalid/source",
                "title": "Synthetic source",
                "publisher": "Synthetic publisher",
                "source_type": "synthetic",
                "retrieved_at": now,
                "published_at": None,
            },
        ),
        (
            ReportItem,
            {
                "id": identity,
                "research_run_id": None,
                "report_type": "synthetic-test",
                "title": "Synthetic report",
                "version": 1,
                "body": "Synthetic test content.",
                "generated_at": now,
            },
        ),
        (
            ChangeItem,
            {
                "id": identity,
                "from_snapshot_id": identity,
                "to_snapshot_id": identity,
                "change_type": "updated",
                "summary": "Synthetic change",
                "details": {},
                "detected_at": now,
            },
        ),
    )

    for schema, fields in cases:
        parsed = schema.model_validate(SimpleNamespace(**fields))
        assert parsed.id == identity
        if schema is SourceItem:
            assert parsed.content_sha256 is None
            assert parsed.availability_status == "unchecked"

    failure = ProviderFailureItem.model_validate(
        SimpleNamespace(
            provider="companies_house",
            operation="company_insolvency",
            error_code="provider_request_rejected_404",
            created_at=now,
        )
    )
    assert failure.provider == "companies_house"
    assert failure.error_code == "provider_request_rejected_404"


def test_common_company_profile_item_base_reads_orm_attributes() -> None:
    assert CompanyProfileItem.model_config["from_attributes"] is True
