"""Authenticated Ask CompanyScope endpoint over saved company knowledge."""

import json
import logging
from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.dependencies import WorkspaceContext, get_workspace_context
from app.core.config import Settings, get_settings
from app.schemas.company_qa import CompanyQuestionRequest
from app.services.company_qa import answer_company_question, retrieve_company_knowledge

ask_router = APIRouter(prefix="/companies", tags=["ask-companyscope"])
logger = logging.getLogger("companyscope.ask")


def _event(name: str, payload: dict) -> str:
    return (
        f"event: {name}\ndata: {json.dumps(payload, ensure_ascii=False, separators=(',', ':'))}\n\n"
    )


@ask_router.post("/{company_id}/ask/stream")
async def ask_companyscope(
    company_id: UUID,
    request: CompanyQuestionRequest,
    context: WorkspaceContext = Depends(get_workspace_context),
    settings: Settings = Depends(get_settings),
) -> StreamingResponse:
    async def events() -> AsyncIterator[str]:
        yield _event("progress", {"stage": "retrieval", "state": "running"})
        try:
            bundle = retrieve_company_knowledge(
                context.session,
                workspace_id=context.workspace_id,
                company_id=company_id,
                question=request.question,
                conversation=request.conversation,
            )
        except LookupError:
            yield _event(
                "error",
                {
                    "code": "company_not_found",
                    "message": "Company was not found in this workspace.",
                },
            )
            return
        yield _event(
            "progress",
            {"stage": "retrieval", "state": "completed", "record_count": len(bundle.records)},
        )
        yield _event("progress", {"stage": "analysis", "state": "running"})
        try:
            response = await answer_company_question(
                bundle,
                question=request.question,
                conversation=request.conversation,
                settings=settings,
            )
        except Exception:
            logger.exception(
                "Ask CompanyScope answer generation failed",
                extra={"error_code": "ask_generation_failed"},
            )
            yield _event(
                "error",
                {
                    "code": "ask_generation_failed",
                    "message": "CompanyScope could not prepare an answer. Try again later.",
                },
            )
            return
        yield _event(
            "progress",
            {
                "stage": "analysis",
                "state": "completed",
                "analysis_status": response.analysis_status,
            },
        )
        yield _event("result", response.model_dump(mode="json"))

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
