"""Validated request and response models for authenticated corporate research."""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import Field, StrictBool, field_validator

from app.schemas.persistence import StrictModel


class CorporateResearchRequest(StrictModel):
    company_name: str = Field(min_length=2, max_length=200)
    jurisdiction: Literal["GB", "DE"]
    confirm_external_request: StrictBool
    company_number: str | None = Field(default=None, min_length=1, max_length=16)

    @field_validator("company_name")
    @classmethod
    def company_name_not_blank(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 2:
            raise ValueError("Company name must contain at least two non-space characters")
        return normalized

    @field_validator("jurisdiction", mode="before")
    @classmethod
    def normalize_jurisdiction(cls, value: object) -> object:
        if isinstance(value, str):
            aliases = {"UK": "GB", "GBR": "GB", "DEU": "DE"}
            value = aliases.get(value.upper().strip(), value.upper().strip())
        return value

    @field_validator("company_number")
    @classmethod
    def company_number_has_safe_characters(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{1,16}", normalized):
            raise ValueError("Company registration number has an invalid format")
        return normalized


class ResearchExecutionGrantRequest(CorporateResearchRequest):
    """Authenticated issuance request; explicit provider-cost confirmation is required."""


class ResearchExecutionGrantResponse(StrictModel):
    execution_token: str
    expires_at: datetime


class ResearchExecutionRequest(StrictModel):
    """One-time opaque capability passed by n8n; it is not a Supabase JWT."""

    execution_token: str = Field(min_length=40, max_length=128)


class ResearchEvidenceRef(StrictModel):
    source_id: UUID
    canonical_url: str
    title: str
    locator: str | None = None


class CorporateFindingResponse(StrictModel):
    id: UUID
    claim: str
    category: str
    verification_state: Literal["supported", "conflicting", "unverified", "inference"]
    confidence: Decimal | None
    reasoning: str | None
    evidence_quality: dict[str, str | int] | None = None
    evidence: list[ResearchEvidenceRef]


class CorporateSourceResponse(StrictModel):
    id: UUID
    canonical_url: str
    title: str
    publisher: str | None
    source_type: str
    retrieved_at: datetime


class CorporateUsageResponse(StrictModel):
    provider: str
    operation: str
    succeeded: bool
    latency_ms: int
    usage_unit: str | None
    usage_quantity: Decimal | None
    input_tokens: int | None
    output_tokens: int | None
    estimated_cost: Decimal | None
    error_code: str | None


class CorporateResearchResponse(StrictModel):
    company_id: UUID
    research_run_id: UUID
    snapshot_id: UUID
    report_id: UUID
    report_version: int
    summary: str
    summary_semantic_support: Literal["not_assessed"] = "not_assessed"
    intelligence: dict[str, Any] = Field(default_factory=dict)
    sources: list[CorporateSourceResponse]
    findings: list[CorporateFindingResponse]
    usage: list[CorporateUsageResponse]
    langsmith_trace_submitted: bool
    langsmith_trace_id: UUID | None = None
    human_review_required: Literal[True] = True
    legal_reliance_permitted: Literal[False] = False
    review_notice: str = (
        "AI-generated research requires qualified human verification before legal reliance."
    )
