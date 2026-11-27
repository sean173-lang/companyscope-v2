"""Authenticated Integration Center routes."""

import time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, text

from app.api.dependencies import (
    WorkspaceContext,
    get_authenticated_session,
    get_workspace_context,
)
from app.auth import get_authenticated_user
from app.core.config import Settings, get_settings
from app.db.session import get_engine
from app.integrations.providers import (
    ADAPTERS,
    PROVIDER_DEFINITIONS,
    ConnectionState,
    ProviderDefinition,
    ProviderId,
    ProviderTestResult,
    provider_is_configured,
)
from app.models import ApiUsage, Workspace, WorkspaceMember
from app.repositories.usage import UsageRepository
from app.schemas.integrations import (
    ConnectionTestRequest,
    ConnectionTestResponse,
    IntegrationsResponse,
    ProviderStatus,
    ProviderUsageSummary,
    WorkspaceOption,
)

integrations_router = APIRouter(prefix="/integrations", tags=["integrations"])


def _provider_statuses(context: WorkspaceContext, settings: Settings) -> list[ProviderStatus]:
    summaries = {
        row["provider"]: row
        for row in UsageRepository().summarize(context.session, context.workspace_id)
    }
    definitions = list(PROVIDER_DEFINITIONS)
    definitions.append(
        # Supabase is the active server-side database connection, not a client credential.
        ProviderDefinition(
            id=ProviderId.SUPABASE,
            name="Supabase",
            description="Hosted PostgreSQL and authentication boundary.",
            category="Data & identity",
            icon="database",
            setup_instructions=(
                "Configure the runtime DSN and verified TLS CA in backend/.env.",
                "Apply reviewed Alembic migrations with the separate migration DSN.",
            ),
            connection_test="Runs a server-side SELECT 1 and checks the runtime role.",
            may_consume_quota=False,
            secret_env_name=None,
        )
    )
    result: list[ProviderStatus] = []
    for definition in definitions:
        provider = definition.id
        configured = (
            get_engine() is not None
            if provider == ProviderId.SUPABASE
            else provider_is_configured(provider, settings)
        )
        summary = summaries.get(provider.value)
        last_test_at = summary.get("last_test_at") if summary else None
        error_code = summary.get("last_test_error_code") if summary else None
        if provider == ProviderId.SUPABASE and configured:
            # This endpoint just completed authenticated SQL against the same session.
            state = ConnectionState.CONNECTED
        elif not configured:
            state = ConnectionState.NOT_CONFIGURED
        elif last_test_at is None:
            state = ConnectionState.UNTESTED
        elif summary.get("last_test_succeeded"):
            state = ConnectionState.CONNECTED
        elif error_code == "rate_limited":
            state = ConnectionState.RATE_LIMITED
        else:
            state = ConnectionState.FAILED

        usage = None
        if summary:
            estimated_cost = (
                None if summary["unpriced_count"] > 0 else summary["estimated_cost"] or 0
            )
            usage = ProviderUsageSummary(
                request_count=summary["request_count"],
                success_count=summary["success_count"] or 0,
                failed_count=summary["request_count"] - (summary["success_count"] or 0),
                input_tokens=summary["input_tokens"],
                output_tokens=summary["output_tokens"],
                estimated_cost_eur=estimated_cost,
                unpriced_requests=summary["unpriced_count"] or 0,
                units=summary["units"],
                last_request_at=summary["last_request_at"],
            )
        result.append(
            ProviderStatus(
                id=provider,
                name=definition.name,
                description=definition.description,
                category=definition.category,
                icon=definition.icon,
                configured=configured,
                state=state,
                setup_instructions=definition.setup_instructions,
                connection_test=definition.connection_test,
                may_consume_quota=definition.may_consume_quota,
                last_test_at=last_test_at,
                last_test_error_code=error_code,
                usage=usage,
            )
        )
    return result


@integrations_router.get("/workspaces", response_model=list[WorkspaceOption])
def list_workspaces(
    user_id=Depends(get_authenticated_user),
    session=Depends(get_authenticated_session),
) -> list[WorkspaceOption]:
    rows = session.execute(
        select(Workspace.id, Workspace.name)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(
            WorkspaceMember.auth_user_id == user_id,
            WorkspaceMember.is_active.is_(True),
            Workspace.is_active.is_(True),
        )
        .order_by(Workspace.created_at, Workspace.id)
    )
    return [WorkspaceOption(id=row.id, name=row.name) for row in rows]


@integrations_router.get("", response_model=IntegrationsResponse)
def list_integrations(
    context: WorkspaceContext = Depends(get_workspace_context),
    settings: Settings = Depends(get_settings),
) -> IntegrationsResponse:
    return IntegrationsResponse(
        workspace_id=context.workspace_id,
        providers=_provider_statuses(context, settings),
    )


def _persist_test_result(context: WorkspaceContext, result: ProviderTestResult) -> None:
    context.session.add(
        ApiUsage(
            workspace_id=context.workspace_id,
            provider=result.provider.value,
            operation="connection_test",
            latency_ms=result.latency_ms,
            succeeded=result.succeeded,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            estimated_cost=result.estimated_cost,
            usage_unit=result.usage_unit,
            usage_quantity=result.usage_quantity,
            error_code=result.error_code,
        )
    )
    context.session.commit()


@integrations_router.post("/{provider}/test", response_model=ConnectionTestResponse)
async def test_provider_connection(
    provider: ProviderId,
    request: ConnectionTestRequest,
    context: WorkspaceContext = Depends(get_workspace_context),
    settings: Settings = Depends(get_settings),
) -> ConnectionTestResponse:
    if provider == ProviderId.SUPABASE:
        configured = get_engine() is not None
        if not configured:
            raise HTTPException(status_code=409, detail="Database is not configured.")
        started = time.perf_counter()
        context.session.execute(text("SELECT 1")).scalar_one()
        result = ProviderTestResult(
            provider=provider,
            succeeded=True,
            latency_ms=max(0, round((time.perf_counter() - started) * 1000)),
            usage_unit="requests",
            usage_quantity=1,
            estimated_cost=None,
        )
    else:
        if not provider_is_configured(provider, settings):
            raise HTTPException(status_code=409, detail="Provider is not configured.")
        adapter = ADAPTERS.get(provider)
        if adapter is None:
            raise HTTPException(status_code=404, detail="Provider is not available.")
        result = await adapter.test_connection(settings)

    _persist_test_result(context, result)
    state = (
        ConnectionState.CONNECTED
        if result.succeeded
        else ConnectionState.RATE_LIMITED
        if result.error_code == "rate_limited"
        else ConnectionState.FAILED
    )
    message = (
        "Connection verified."
        if result.succeeded
        else "Provider rate limit reached."
        if result.error_code == "rate_limited"
        else "Connection test did not succeed."
    )
    return ConnectionTestResponse(
        provider=provider,
        succeeded=result.succeeded,
        state=state,
        latency_ms=result.latency_ms,
        error_code=result.error_code,
        retry_after_seconds=result.retry_after_seconds,
        usage_unit=result.usage_unit,
        usage_quantity=result.usage_quantity,
        estimated_cost_eur=result.estimated_cost,
        message=message,
    )
