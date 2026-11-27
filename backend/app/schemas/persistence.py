"""Pydantic payloads at repository/service boundaries."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.entities import ResearchRunStatus, VerificationState


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("*")
    @classmethod
    def normalize_utc_datetimes(cls, value: Any) -> Any:
        if isinstance(value, datetime):
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("Datetime values must include a timezone")
            return value.astimezone(UTC)
        return value


class CompanyCreate(StrictModel):
    jurisdiction: str = Field(min_length=2, max_length=16)
    register_id: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=300)
    legal_form: str | None = Field(default=None, max_length=120)
    status: str | None = Field(default=None, max_length=80)
    registered_address: dict[str, Any] | None = None
    incorporation_date: date | None = None

    @field_validator("jurisdiction")
    @classmethod
    def normalize_jurisdiction(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not normalized:
            raise ValueError("Jurisdiction cannot be blank")
        return normalized

    @field_validator("register_id")
    @classmethod
    def normalize_register_id(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not normalized:
            raise ValueError("Register ID cannot be blank")
        return normalized


class SnapshotCreate(StrictModel):
    data: dict[str, Any]
    captured_at: datetime | None = None
    research_run_id: uuid.UUID | None = None


class ResearchRunCreate(StrictModel):
    company_id: uuid.UUID
    trigger: str = Field(default="manual", min_length=1, max_length=32)


class SourceCreate(StrictModel):
    canonical_url: str = Field(min_length=1, max_length=4000)
    source_type: str = Field(min_length=1, max_length=48)
    title: str | None = Field(default=None, max_length=500)
    publisher: str | None = Field(default=None, max_length=200)
    retrieved_at: datetime | None = None
    published_at: datetime | None = None
    content_sha256: str | None = Field(default=None, pattern=r"^[a-fA-F0-9]{64}$")
    retention_permitted: bool = False
    raw_content: str | None = None

    @model_validator(mode="after")
    def require_retention_permission(self) -> "SourceCreate":
        if self.raw_content is not None and not self.retention_permitted:
            raise ValueError("Raw source content requires explicit retention permission")
        return self

    @field_validator("canonical_url")
    @classmethod
    def reject_credential_bearing_urls(cls, value: str) -> str:
        parsed = urlsplit(value)
        sensitive_keys = {
            "token",
            "access_token",
            "refresh_token",
            "api_key",
            "apikey",
            "password",
            "signature",
            "sig",
            "auth",
            "authorization",
            "credential",
            "client_secret",
        }
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("Source URL must be an absolute HTTP(S) URL")
        if parsed.username or parsed.password:
            raise ValueError("Source URLs must not contain embedded credentials")
        query_keys = {key.lower().replace("-", "_") for key, _ in parse_qsl(parsed.query)}
        if any(
            key in sensitive_keys
            or key.endswith(("_token", "_secret", "_signature", "_credential", "_api_key"))
            for key in query_keys
        ):
            raise ValueError("Source URLs must not contain credential query parameters")
        return value


class FindingCreate(StrictModel):
    claim: str = Field(min_length=1)
    category: str = Field(min_length=1, max_length=80)
    verification_state: VerificationState = VerificationState.UNVERIFIED
    confidence: Decimal | None = Field(default=None, ge=0, le=1)
    reasoning: str | None = None
    sources: list[uuid.UUID] = Field(default_factory=list)
    source_locators: dict[uuid.UUID, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def locators_must_reference_sources(self) -> "FindingCreate":
        if not set(self.source_locators).issubset(self.sources):
            raise ValueError("source_locators may only reference listed sources")
        return self


class ReportCreate(StrictModel):
    company_id: uuid.UUID
    research_run_id: uuid.UUID | None = None
    report_type: str = Field(min_length=1, max_length=48)
    title: str = Field(min_length=1, max_length=300)
    body: str = Field(min_length=1)
    finding_ids: list[uuid.UUID] = Field(default_factory=list)

    @field_validator("finding_ids")
    @classmethod
    def findings_must_be_unique(cls, value: list[uuid.UUID]) -> list[uuid.UUID]:
        if len(value) != len(set(value)):
            raise ValueError("finding_ids must not contain duplicates")
        return value


class ResearchRunUpdate(StrictModel):
    status: ResearchRunStatus
    finished_at: datetime | None = None
    error_code: str | None = Field(default=None, max_length=80)


class ApiUsageCreate(StrictModel):
    research_run_id: uuid.UUID | None = None
    provider: str = Field(min_length=1, max_length=80)
    operation: str = Field(min_length=1, max_length=120)
    latency_ms: int = Field(ge=0)
    succeeded: bool
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    estimated_cost: Decimal | None = Field(default=None, ge=0)
    usage_unit: str | None = Field(default=None, max_length=32)
    usage_quantity: Decimal | None = Field(default=None, ge=0)
    error_code: str | None = Field(default=None, max_length=80)


class SnapshotDifference(BaseModel):
    field_path: str
    change_type: str
    previous_value: Any = None
    current_value: Any = None
