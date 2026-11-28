"""Authenticated, rate-limited company registry search endpoints."""

import threading
import time
from collections import defaultdict, deque
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependencies import WorkspaceContext, get_workspace_context
from app.core.config import Settings, get_settings
from app.schemas.registry import RegistryCandidate, RegistrySearchResponse
from app.services.corporate_research import (
    ResearchExecutionError,
    search_companies_house_candidates,
)

registry_router = APIRouter(prefix="/registry", tags=["company registry"])


class UserWindowRateLimiter:
    """Small process-local search limiter keyed by authenticated user UUID."""

    def __init__(self, *, max_requests: int = 30, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[UUID, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def consume(self, user_id: UUID, *, now: float | None = None) -> int | None:
        instant = time.monotonic() if now is None else now
        cutoff = instant - self.window_seconds
        with self._lock:
            history = self._requests[user_id]
            while history and history[0] <= cutoff:
                history.popleft()
            if len(history) >= self.max_requests:
                return max(1, int(history[0] + self.window_seconds - instant + 0.999))
            history.append(instant)
            return None


search_limiter = UserWindowRateLimiter()


@registry_router.get("/companies", response_model=RegistrySearchResponse)
async def search_registry_companies(
    query: str = Query(min_length=2, max_length=200),
    context: WorkspaceContext = Depends(get_workspace_context),
    settings: Settings = Depends(get_settings),
) -> RegistrySearchResponse:
    """Return selectable Companies House candidates; no AI or persistence is triggered."""
    retry_after = search_limiter.consume(context.user_id)
    if retry_after is not None:
        raise HTTPException(
            status_code=429,
            detail="Registry search is temporarily rate limited. Wait before searching again.",
            headers={"Retry-After": str(retry_after)},
        )
    try:
        candidates = await search_companies_house_candidates(query, settings)
    except ResearchExecutionError as exc:
        status = exc.status_code if exc.status_code in {429, 503} else 502
        raise HTTPException(
            status_code=status,
            detail="Companies House search is temporarily unavailable. Try again shortly.",
        ) from exc
    return RegistrySearchResponse(
        query=query.strip(),
        candidates=[RegistryCandidate.model_validate(item) for item in candidates],
    )
