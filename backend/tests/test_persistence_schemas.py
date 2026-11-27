from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.models import VerificationState
from app.schemas.persistence import ApiUsageCreate, FindingCreate, SourceCreate


def test_raw_source_content_requires_permission() -> None:
    with pytest.raises(ValidationError, match="retention permission"):
        SourceCreate(
            canonical_url="https://example.test/registry",
            source_type="registry",
            raw_content="text",
        )


def test_source_urls_cannot_embed_credentials() -> None:
    with pytest.raises(ValidationError, match="credential"):
        SourceCreate(
            canonical_url="https://example.test/registry?access_token=secret",
            source_type="registry",
        )


def test_api_usage_rejects_authorization_header_fields() -> None:
    with pytest.raises(ValidationError, match="authorization"):
        ApiUsageCreate(
            provider="vendor",
            operation="lookup",
            latency_ms=25,
            succeeded=True,
            authorization="Bearer private-token",
        )


def test_usage_cost_and_units_remain_unknown_when_provider_does_not_report_them() -> None:
    usage = ApiUsageCreate(
        provider="openregister",
        operation="connection_test",
        latency_ms=80,
        succeeded=True,
        usage_unit="credits",
        usage_quantity="1",
    )

    assert usage.estimated_cost is None
    assert usage.usage_quantity == 1


def test_timestamp_inputs_require_timezone_and_normalize_to_utc() -> None:
    with pytest.raises(ValidationError, match="timezone"):
        SourceCreate(
            canonical_url="https://example.test/registry",
            source_type="registry",
            retrieved_at=datetime(2026, 1, 1),
        )
    source = SourceCreate(
        canonical_url="https://example.test/registry",
        source_type="registry",
        retrieved_at=datetime(2026, 1, 1, 1, tzinfo=timezone(timedelta(hours=1))),
    )

    assert source.retrieved_at == datetime(2026, 1, 1, tzinfo=UTC)


def test_verification_states_are_explicit() -> None:
    assert {state.value for state in VerificationState} == {
        "supported",
        "conflicting",
        "unverified",
        "inference",
    }
    finding = FindingCreate(claim="The company is active", category="status")
    assert finding.verification_state is VerificationState.UNVERIFIED


def test_finding_source_locators_are_insertable_and_must_match_source_references() -> None:
    source_id = uuid4()
    locator = "quote-sha256:" + "a" * 64
    finding = FindingCreate(
        claim="A supported claim",
        category="status",
        verification_state="supported",
        sources=[source_id],
        source_locators={source_id: locator},
    )
    assert finding.source_locators == {source_id: locator}

    with pytest.raises(ValidationError, match="only reference listed sources"):
        FindingCreate(
            claim="A supported claim",
            category="status",
            sources=[],
            source_locators={source_id: locator},
        )


def test_database_url_is_not_repr_or_serialized() -> None:
    dsn = "postgresql+psycopg://db_user:super-secret@localhost/companyscope"
    settings = Settings(database_url=dsn, _env_file=None)

    assert dsn not in repr(settings)
    assert "database_url" not in settings.model_dump()


def test_empty_database_url_is_treated_as_unconfigured(monkeypatch) -> None:
    monkeypatch.setenv("COMPANYSCOPE_DATABASE_URL", "")

    settings = Settings(_env_file=None)

    assert settings.database_url is None
