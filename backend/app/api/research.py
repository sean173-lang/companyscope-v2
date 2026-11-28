"""Authenticated Round 1 research endpoint for n8n and trusted clients."""

import asyncio
import hashlib
import json
import logging
import re
import secrets
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.api.dependencies import WorkspaceContext, get_workspace_context
from app.core.config import Settings, get_settings
from app.db.session import get_session
from app.models import (
    ApiUsage,
    Company,
    CompanySnapshot,
    Finding,
    Report,
    ResearchRun,
    Source,
    Workspace,
    WorkspaceMember,
)
from app.repositories.reports import ReportRepository
from app.repositories.research import ResearchRepository
from app.repositories.snapshots import SnapshotRepository
from app.schemas.persistence import FindingCreate, ReportCreate
from app.schemas.research import (
    CorporateFindingResponse,
    CorporateResearchRequest,
    CorporateResearchResponse,
    CorporateSourceResponse,
    CorporateUsageResponse,
    ResearchEvidenceRef,
    ResearchExecutionGrantRequest,
    ResearchExecutionGrantResponse,
    ResearchExecutionRequest,
)
from app.services.corporate_research import (
    CorporateResearchMaterial,
    ProgressCallback,
    ResearchExecutionError,
    UsageEvent,
    execute_corporate_research,
)
from app.services.snapshots import (
    build_corporate_change_record,
    compare_snapshots,
    snapshot_fingerprint,
)

research_router = APIRouter(prefix="/research", tags=["corporate research"])
research_repository = ResearchRepository()
snapshot_repository = SnapshotRepository()
report_repository = ReportRepository()
logger = logging.getLogger("companyscope.api")


def _safe_persistence_log_fields(exc: Exception) -> dict[str, str]:
    """Return SQL diagnostics without SQL text, parameters, or provider payloads."""
    fields = {"error_code": "persistence_failed", "exception_type": type(exc).__name__}
    original = getattr(exc, "orig", None)
    diagnostic = getattr(original, "diag", None)
    sqlstate = getattr(original, "sqlstate", None) or getattr(original, "pgcode", None)
    relation = getattr(diagnostic, "table_name", None) if diagnostic else None
    if isinstance(sqlstate, str) and re.fullmatch(r"[0-9A-Z]{5}", sqlstate):
        fields["sqlstate"] = sqlstate
    if isinstance(relation, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,79}", relation):
        fields["database_relation"] = relation
    return fields


@research_router.post("/execution-grants", response_model=ResearchExecutionGrantResponse)
def issue_research_execution_grant(
    request: ResearchExecutionGrantRequest,
    context: WorkspaceContext = Depends(get_workspace_context),
) -> ResearchExecutionGrantResponse:
    """Authorize one provider run and give n8n a short-lived, one-use capability."""
    if request.confirm_external_request is not True:
        raise HTTPException(status_code=400, detail="Explicit confirmation is required.")
    if request.jurisdiction == "GB" and request.company_number is None:
        raise HTTPException(
            status_code=400,
            detail="Select a Companies House candidate before authorizing UK research.",
        )
    raw_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(UTC) + timedelta(minutes=2)
    token_hash = hashlib.sha256(raw_token.encode("ascii")).hexdigest()
    try:
        # Use INSERT without RETURNING: the runtime role intentionally has no
        # SELECT privilege on capability rows.
        context.session.execute(
            text("""
                INSERT INTO public.research_execution_grants
                    (workspace_id, auth_user_id, token_sha256, company_name,
                     company_number, jurisdiction, expires_at)
                VALUES
                    (:workspace_id, :auth_user_id, :token_sha256, :company_name,
                     :company_number, :jurisdiction, :expires_at)
            """),
            {
                "workspace_id": context.workspace_id,
                "auth_user_id": context.user_id,
                "token_sha256": token_hash,
                "company_name": request.company_name,
                "company_number": request.company_number,
                "jurisdiction": request.jurisdiction,
                "expires_at": expires_at,
            },
        )
        context.session.commit()
    except Exception as exc:
        context.session.rollback()
        raise HTTPException(
            status_code=503, detail="Execution authorization could not be issued."
        ) from exc
    return ResearchExecutionGrantResponse(execution_token=raw_token, expires_at=expires_at)


@research_router.post("/execute", response_model=CorporateResearchResponse)
async def execute_authorized_research(
    request: ResearchExecutionRequest,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> CorporateResearchResponse:
    """Consume a one-use capability; the Supabase JWT never enters the n8n request."""
    token_hash = hashlib.sha256(request.execution_token.encode("ascii")).hexdigest()
    try:
        grant = (
            session.execute(
                text("SELECT * FROM public.companyscope_consume_research_grant(:token_hash)"),
                {"token_hash": token_hash},
            )
            .mappings()
            .first()
        )
        # Commit consumption before checking anything else so every presented
        # token is single-use even if its member or workspace was deactivated.
        session.commit()
    except Exception as exc:
        session.rollback()
        raise HTTPException(
            status_code=503, detail="Execution authorization is unavailable."
        ) from exc
    if grant is None:
        raise HTTPException(
            status_code=401, detail="Execution authorization is invalid or expired."
        )

    user_id = uuid.UUID(str(grant["auth_user_id"]))
    workspace_id = uuid.UUID(str(grant["workspace_id"]))
    try:
        session.execute(
            text("SELECT set_config('companyscope.user_id', :user_id, true)"),
            {"user_id": str(user_id)},
        )
        active = session.scalar(
            select(WorkspaceMember.id)
            .join(Workspace, Workspace.id == WorkspaceMember.workspace_id)
            .where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.auth_user_id == user_id,
                WorkspaceMember.is_active.is_(True),
                Workspace.is_active.is_(True),
            )
        )
    except Exception as exc:
        session.rollback()
        raise HTTPException(
            status_code=503, detail="Workspace authorization could not be checked."
        ) from exc
    if active is None:
        session.rollback()
        raise HTTPException(status_code=403, detail="Workspace access is no longer available.")
    context = WorkspaceContext(user_id=user_id, workspace_id=workspace_id, session=session)
    return await run_corporate_research(
        CorporateResearchRequest(
            company_name=grant["company_name"],
            jurisdiction=grant["jurisdiction"],
            confirm_external_request=True,
            company_number=grant["company_number"],
        ),
        context,
        settings,
        execution_path="n8n",
    )


def _usage_row(workspace_id: uuid.UUID, run_id: uuid.UUID | None, event: UsageEvent) -> ApiUsage:
    return ApiUsage(
        workspace_id=workspace_id,
        research_run_id=run_id,
        provider=event.provider,
        operation=event.operation,
        latency_ms=event.latency_ms,
        succeeded=event.succeeded,
        input_tokens=event.input_tokens,
        output_tokens=event.output_tokens,
        estimated_cost=event.estimated_cost,
        usage_unit=event.usage_unit,
        usage_quantity=event.usage_quantity,
        error_code=event.error_code,
    )


def _persist_failed_usage(context: WorkspaceContext, events: list[UsageEvent]) -> None:
    if not events:
        return
    for event in events:
        context.session.add(_usage_row(context.workspace_id, None, event))
    context.session.commit()


def _restore_workspace_context(context: WorkspaceContext) -> bool:
    """Re-establish transaction-local identity and recheck current membership."""
    session = context.session
    session.execute(
        text("SELECT set_config('companyscope.user_id', :user_id, true)"),
        {"user_id": str(context.user_id)},
    )
    member_id = session.scalar(
        select(WorkspaceMember.id)
        .join(Workspace, Workspace.id == WorkspaceMember.workspace_id)
        .where(
            WorkspaceMember.workspace_id == context.workspace_id,
            WorkspaceMember.auth_user_id == context.user_id,
            WorkspaceMember.is_active.is_(True),
            Workspace.is_active.is_(True),
        )
    )
    return member_id is not None


def _company_payload(company: dict, registry_profile: dict[str, Any] | None = None) -> dict:
    raw_date = company.get("incorporation_date")
    try:
        incorporation_date = date.fromisoformat(raw_date) if isinstance(raw_date, str) else raw_date
    except ValueError:
        incorporation_date = None
    return {
        "jurisdiction": company["jurisdiction"],
        "register_id": company["register_id"],
        "name": company["name"],
        "legal_form": company.get("legal_form"),
        "status": company.get("status"),
        "incorporation_date": incorporation_date,
        "registered_address": (
            registry_profile.get("data", {}).get("registered_office_address")
            if isinstance(registry_profile, dict) and isinstance(registry_profile.get("data"), dict)
            else None
        ),
    }


def _persisted_intelligence(
    intelligence: dict[str, Any], source_rows: list[Source]
) -> dict[str, Any]:
    """Replace prompt indexes with workspace-scoped persisted source identifiers."""
    persisted = json.loads(json.dumps(intelligence, ensure_ascii=False))
    sections = (
        "executive_summary",
        "due_diligence_observations",
        "governance_insights",
        "corporate_developments",
        "evidence_conflicts",
        "unresolved_questions",
        "recommended_review_steps",
    )
    for section in sections:
        raw_items = persisted.get(section)
        items = (
            raw_items
            if isinstance(raw_items, list)
            else [raw_items]
            if isinstance(raw_items, dict)
            else []
        )
        for item in items:
            if not isinstance(item, dict):
                continue
            indexes = item.pop("source_indexes", [])
            quote_hashes = item.pop("quote_hashes", {})
            anchor_ids = item.pop("evidence_anchor_ids", {})
            field_paths = item.pop("evidence_field_paths", {})
            evidence = []
            if isinstance(indexes, list):
                for index in indexes:
                    if not isinstance(index, int) or index < 0 or index >= len(source_rows):
                        continue
                    source = source_rows[index]
                    source_key = str(index)
                    source_anchor_ids = (
                        anchor_ids.get(source_key, []) if isinstance(anchor_ids, dict) else []
                    )
                    source_field_paths = (
                        field_paths.get(source_key, []) if isinstance(field_paths, dict) else []
                    )
                    evidence.append(
                        {
                            "source_id": str(source.id),
                            "canonical_url": source.canonical_url,
                            "title": source.title or source.canonical_url,
                            "publisher": source.publisher,
                            "source_type": source.source_type,
                            "retrieved_at": source.retrieved_at.isoformat()
                            if source.retrieved_at
                            else None,
                            "quote_sha256": quote_hashes.get(str(index))
                            if isinstance(quote_hashes, dict)
                            else None,
                            "evidence_anchor_ids": source_anchor_ids,
                            "field_paths": source_field_paths,
                        }
                    )
            if indexes or "evidence" not in item:
                item["evidence"] = evidence
    return persisted


def _evidence_locator(finding_data: dict[str, Any], index: int) -> str:
    parts = []
    quote_hash = finding_data.get("quote_hashes", {}).get(index)
    if quote_hash:
        parts.append(f"quote-sha256:{quote_hash}")
    anchors = finding_data.get("evidence_anchor_ids", {}).get(str(index), [])
    if anchors:
        parts.append("registry-anchors:" + ",".join(sorted(set(anchors))))
    return ";".join(parts)


def _research_report_body(material: CorporateResearchMaterial) -> str:
    if material.analysis_mode == "registry_only_fallback":
        return (
            f"Registry-only fallback — AI analysis unavailable\n\n{material.summary}\n\n"
            "Only deterministic facts mapped from captured official registry fields are included. "
            "Registry coverage may be incomplete; qualified human review is required."
        )
    if material.summary_origin == "official_registry":
        return (
            f"Preliminary official registry summary\n\n{material.summary}\n\n"
            "Core fields were mapped from the captured registry record. Registry coverage may be "
            "incomplete, and completeness and legal significance require human review."
        )
    if material.summary_origin == "unavailable":
        return material.summary
    return (
        f"Preliminary AI-generated summary\n\n{material.summary}\n\n"
        "The summary has not been semantically verified. Findings require qualified human "
        "verification before legal reliance."
    )


def _persist_research(
    context: WorkspaceContext,
    material: CorporateResearchMaterial,
    *,
    execution_path: Literal["application", "n8n"] = "application",
) -> tuple[Company, ResearchRun, CompanySnapshot, Report, list[Source], list[Finding]]:
    session = context.session
    data = _company_payload(material.company, material.registry_profile)
    company = session.scalar(
        select(Company).where(
            Company.workspace_id == context.workspace_id,
            Company.jurisdiction == data["jurisdiction"],
            Company.register_id == data["register_id"],
        )
    )
    if company is None:
        company = Company(workspace_id=context.workspace_id, **data)
        session.add(company)
        session.flush()
    else:
        for field, value in data.items():
            if field not in {"jurisdiction", "register_id"}:
                setattr(company, field, value)
        company.last_researched_at = datetime.now(UTC)
        session.flush()

    run = ResearchRun(
        workspace_id=context.workspace_id,
        company_id=company.id,
        status="succeeded",
        trigger=execution_path,
        started_at=material.started_at,
        finished_at=material.finished_at,
    )
    session.add(run)
    session.flush()

    source_rows: list[Source] = []
    source_ids: list[uuid.UUID] = []
    for source in material.sources:
        row = Source(
            workspace_id=context.workspace_id,
            research_run_id=run.id,
            canonical_url=source.canonical_url,
            title=source.title[:500],
            publisher=source.publisher[:200],
            source_type=source.source_type[:48],
            retrieved_at=datetime.now(UTC),
            published_at=source.published_at,
            content_sha256=hashlib.sha256(source.excerpt.encode("utf-8")).hexdigest(),
            retention_permitted=False,
            raw_content=None,
        )
        session.add(row)
        session.flush()
        source_rows.append(row)
        source_ids.append(row.id)

    findings = []
    for finding_data in material.findings:
        referenced = finding_data["source_indexes"]
        finding = research_repository.create_finding(
            session,
            context.workspace_id,
            run.id,
            FindingCreate(
                claim=finding_data["claim"],
                category=finding_data["category"],
                verification_state=finding_data["verification_state"],
                confidence=(
                    Decimal(str(finding_data["confidence"]))
                    if finding_data["confidence"] is not None
                    else None
                ),
                reasoning=finding_data["reasoning"],
                sources=[source_ids[index] for index in referenced],
                source_locators={
                    source_ids[index]: _evidence_locator(finding_data, index)
                    for index in referenced
                },
            ),
        )
        findings.append(finding)

    snapshot_data = {
        "snapshot_schema_version": 7,
        "jurisdiction": data["jurisdiction"],
        "register_id": data["register_id"],
        "name": data["name"],
        "legal_form": data["legal_form"],
        "status": data["status"],
        "incorporation_date": (
            data["incorporation_date"].isoformat() if data["incorporation_date"] else None
        ),
        "source_urls": [source.canonical_url for source in material.sources],
        "registry_profile": material.registry_profile,
        "intelligence": _persisted_intelligence(material.intelligence, source_rows),
        "analysis_quality": {
            "summary_semantic_support": "not_assessed",
            "human_verification": "pending",
            "findings": {
                str(finding.id): finding_data.get("evidence_quality")
                for finding, finding_data in zip(findings, material.findings, strict=True)
            },
        },
    }
    snapshot_repository.lock_company(session, context.workspace_id, company.id)
    previous = snapshot_repository.latest(context.session, context.workspace_id, company.id)
    snapshot = snapshot_repository.create(
        context.session,
        workspace_id=context.workspace_id,
        company_id=company.id,
        data=snapshot_data,
        content_sha256=snapshot_fingerprint(snapshot_data),
        captured_at=datetime.now(UTC),
        research_run_id=run.id,
    )
    if previous is not None:
        change_record = build_corporate_change_record(
            workspace_id=context.workspace_id,
            company_id=company.id,
            from_snapshot_id=previous.id,
            to_snapshot_id=snapshot.id,
            differences=compare_snapshots(previous.data, snapshot_data),
        )
        if change_record is not None:
            context.session.add(change_record)

    report_body = _research_report_body(material)
    report = report_repository.create(
        session,
        context.workspace_id,
        ReportCreate(
            company_id=company.id,
            research_run_id=run.id,
            report_type="round1_corporate_intelligence",
            title=f"Corporate intelligence: {company.name}",
            body=report_body,
            finding_ids=[finding.id for finding in findings],
        ),
    )
    for event in material.usage_events:
        session.add(_usage_row(context.workspace_id, run.id, event))
    company.last_researched_at = datetime.now(UTC)
    session.flush()
    return company, run, snapshot, report, source_rows, findings


async def run_corporate_research(
    request: CorporateResearchRequest,
    context: WorkspaceContext,
    settings: Settings,
    progress_callback: ProgressCallback | None = None,
    *,
    execution_path: Literal["application", "n8n"] = "application",
) -> CorporateResearchResponse:
    if request.confirm_external_request is not True:
        raise HTTPException(
            status_code=400,
            detail="Explicit confirmation is required before external provider requests.",
        )
    try:
        # Release the authenticated membership-check transaction while providers run.
        # Identity is restored and membership is checked again before any persistence.
        context.session.commit()
    except Exception as exc:
        context.session.rollback()
        raise HTTPException(
            status_code=503, detail="The research request could not be initialized."
        ) from exc
    try:
        material = await execute_corporate_research(
            request.company_name,
            request.jurisdiction,
            settings,
            progress_callback=progress_callback,
            company_number=request.company_number,
        )
    except ResearchExecutionError as exc:
        try:
            if _restore_workspace_context(context):
                _persist_failed_usage(context, exc.usage_events)
            else:
                context.session.rollback()
        except Exception:
            context.session.rollback()
        raise HTTPException(
            status_code=exc.status_code,
            detail=f"Corporate research was not completed ({exc.error_code}).",
        ) from exc

    try:
        if not _restore_workspace_context(context):
            context.session.rollback()
            raise HTTPException(
                status_code=403,
                detail="Workspace access changed while the research request was running.",
            )
    except HTTPException:
        raise
    except Exception as exc:
        context.session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Workspace access could not be revalidated for this result.",
        ) from exc

    try:
        if progress_callback:
            progress_callback("stage", {"stage": "persistence", "state": "running"})
        company, run, snapshot, report, source_rows, findings = _persist_research(
            context, material, execution_path=execution_path
        )
        context.session.commit()
    except Exception as exc:
        context.session.rollback()
        logger.error("Research persistence failed", extra=_safe_persistence_log_fields(exc))
        # The current transaction's authenticated user context is cleared by rollback.
        # Re-establish it and re-check active membership before recording provider usage.
        try:
            active = _restore_workspace_context(context)
            if active:
                _persist_failed_usage(context, material.usage_events)
        except Exception:
            context.session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Research completed but its results could not be saved.",
        ) from exc
    if progress_callback:
        progress_callback("stage", {"stage": "persistence", "state": "completed"})

    finding_responses = [
        CorporateFindingResponse(
            id=finding.id,
            claim=finding.claim,
            category=finding.category,
            verification_state=finding.verification_state,
            confidence=finding.confidence,
            reasoning=finding.reasoning,
            evidence_quality=finding_data.get("evidence_quality"),
            evidence=[
                ResearchEvidenceRef(
                    source_id=source_rows[index].id,
                    canonical_url=source_rows[index].canonical_url,
                    title=source_rows[index].title or source_rows[index].canonical_url,
                    locator=_evidence_locator(finding_data, index),
                )
                for index in finding_data["source_indexes"]
            ],
        )
        for finding, finding_data in zip(findings, material.findings, strict=True)
    ]
    return CorporateResearchResponse(
        company_id=company.id,
        research_run_id=run.id,
        snapshot_id=snapshot.id,
        report_id=report.id,
        report_version=report.version,
        summary=material.summary,
        summary_semantic_support="not_assessed",
        intelligence=snapshot.data.get("intelligence", {}),
        sources=[
            CorporateSourceResponse(
                id=source.id,
                canonical_url=source.canonical_url,
                title=source.title or source.canonical_url,
                publisher=source.publisher,
                source_type=source.source_type,
                retrieved_at=source.retrieved_at,
            )
            for source in source_rows
        ],
        findings=finding_responses,
        usage=[
            CorporateUsageResponse(
                provider=event.provider,
                operation=event.operation,
                succeeded=event.succeeded,
                latency_ms=event.latency_ms,
                usage_unit=event.usage_unit,
                usage_quantity=event.usage_quantity,
                input_tokens=event.input_tokens,
                output_tokens=event.output_tokens,
                estimated_cost=event.estimated_cost,
                error_code=event.error_code,
            )
            for event in material.usage_events
        ],
        langsmith_trace_submitted=material.trace_submitted,
        langsmith_trace_id=material.trace_id,
        review_notice=(
            "Registry-only fallback; AI analysis could not be validated. Captured registry data "
            "may be incomplete; qualified human review is required."
            if material.analysis_mode == "registry_only_fallback"
            else (
                "AI-generated research requires qualified human verification before legal reliance."
            )
        ),
    )


@research_router.post("", response_model=CorporateResearchResponse)
async def run_corporate_research_endpoint(
    request: CorporateResearchRequest,
    context: WorkspaceContext = Depends(get_workspace_context),
    settings: Settings = Depends(get_settings),
) -> CorporateResearchResponse:
    if request.jurisdiction == "GB" and request.company_number is None:
        raise HTTPException(
            status_code=422,
            detail="Select a specific Companies House candidate before starting UK research.",
        )
    return await run_corporate_research(request, context, settings)


@research_router.post("/stream")
async def stream_corporate_research(
    request: CorporateResearchRequest,
    context: WorkspaceContext = Depends(get_workspace_context),
    settings: Settings = Depends(get_settings),
) -> StreamingResponse:
    """Stream stage events emitted by the real research and persistence stages."""
    if request.confirm_external_request is not True:
        raise HTTPException(
            status_code=400,
            detail="Explicit confirmation is required before external provider requests.",
        )
    if request.jurisdiction == "GB" and request.company_number is None:
        raise HTTPException(
            status_code=422,
            detail="Select a specific Companies House candidate before starting UK research.",
        )

    async def event_stream():
        queue: asyncio.Queue[tuple[str, dict[str, Any]] | None] = asyncio.Queue()

        def publish(event_name: str, payload: dict[str, Any]) -> None:
            queue.put_nowait((event_name, payload))

        async def execute() -> None:
            try:
                result = await run_corporate_research(
                    request, context, settings, progress_callback=publish
                )
                publish("result", result.model_dump(mode="json"))
            except HTTPException as exc:
                publish(
                    "error",
                    {"status": exc.status_code, "message": str(exc.detail)},
                )
            except Exception:
                publish("error", {"status": 500, "message": "Research could not be completed."})
            finally:
                queue.put_nowait(None)

        task = asyncio.create_task(execute())
        try:
            while True:
                item = await queue.get()
                if item is None:
                    break
                event_name, payload = item
                yield f"event: {event_name}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
        finally:
            # A disconnected browser does not cancel an already authorized provider run.
            if not task.done():
                task.add_done_callback(lambda finished: finished.exception())

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )
