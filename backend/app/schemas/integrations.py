"""Sanitized Integration Center API contracts."""

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.integrations.providers import ConnectionState, ProviderId


class WorkspaceOption(BaseModel):
    id: UUID
    name: str


class ProviderUsageSummary(BaseModel):
    request_count: int
    success_count: int
    failed_count: int
    input_tokens: int | None
    output_tokens: int | None
    estimated_cost_eur: Decimal | None
    unpriced_requests: int
    units: dict[str, Decimal]
    last_request_at: datetime


class ProviderStatus(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: ProviderId
    name: str
    description: str
    category: str
    icon: str
    configured: bool
    state: ConnectionState
    setup_instructions: tuple[str, ...]
    connection_test: str
    may_consume_quota: bool
    last_test_at: datetime | None = None
    last_test_error_code: str | None = None
    usage: ProviderUsageSummary | None = None


class IntegrationsResponse(BaseModel):
    workspace_id: UUID
    providers: list[ProviderStatus]


class ConnectionTestRequest(BaseModel):
    confirm_external_request: Literal[True]


class ConnectionTestResponse(BaseModel):
    provider: ProviderId
    succeeded: bool
    state: ConnectionState
    latency_ms: int
    error_code: str | None
    retry_after_seconds: int | None
    usage_unit: str
    usage_quantity: Decimal
    estimated_cost_eur: Decimal | None
    message: str


class UsageResponse(BaseModel):
    workspace_id: UUID
    providers: list[ProviderStatus]
