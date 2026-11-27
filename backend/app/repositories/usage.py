"""API usage accounting repository. Credentials and authorization data are not accepted."""

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import ApiUsage
from app.schemas.persistence import ApiUsageCreate


class UsageRepository:
    def create(
        self, session: Session, workspace_id: uuid.UUID, payload: ApiUsageCreate
    ) -> ApiUsage:
        usage = ApiUsage(workspace_id=workspace_id, **payload.model_dump())
        session.add(usage)
        session.flush()
        return usage

    def summarize(self, session: Session, workspace_id: uuid.UUID) -> list[dict[str, Any]]:
        rows = session.execute(
            select(
                ApiUsage.provider,
                func.count(ApiUsage.id).label("request_count"),
                func.sum(case((ApiUsage.succeeded.is_(True), 1), else_=0)).label("success_count"),
                func.sum(ApiUsage.input_tokens).label("input_tokens"),
                func.sum(ApiUsage.output_tokens).label("output_tokens"),
                func.sum(ApiUsage.estimated_cost).label("estimated_cost"),
                func.sum(case((ApiUsage.estimated_cost.is_(None), 1), else_=0)).label(
                    "unpriced_count"
                ),
                func.max(ApiUsage.created_at).label("last_request_at"),
            )
            .where(ApiUsage.workspace_id == workspace_id)
            .group_by(ApiUsage.provider)
        )
        summary_by_provider = {
            row.provider: {
                "request_count": row.request_count,
                "success_count": row.success_count,
                "input_tokens": row.input_tokens,
                "output_tokens": row.output_tokens,
                "estimated_cost": row.estimated_cost,
                "unpriced_count": row.unpriced_count,
                "last_request_at": row.last_request_at,
                "units": {},
            }
            for row in rows
        }
        unit_rows = session.execute(
            select(
                ApiUsage.provider,
                ApiUsage.usage_unit,
                func.sum(ApiUsage.usage_quantity).label("quantity"),
            )
            .where(
                ApiUsage.workspace_id == workspace_id,
                ApiUsage.usage_unit.is_not(None),
            )
            .group_by(ApiUsage.provider, ApiUsage.usage_unit)
        )
        for row in unit_rows:
            summary_by_provider[row.provider]["units"][row.usage_unit] = row.quantity or Decimal(0)

        latest_tests = session.execute(
            select(ApiUsage.provider, ApiUsage.succeeded, ApiUsage.error_code, ApiUsage.created_at)
            .where(
                ApiUsage.workspace_id == workspace_id,
                ApiUsage.operation == "connection_test",
            )
            .order_by(ApiUsage.created_at.desc())
        )
        seen: set[str] = set()
        for row in latest_tests:
            if row.provider not in seen:
                summary_by_provider.setdefault(row.provider, {"units": {}}).update(
                    {
                        "last_test_succeeded": row.succeeded,
                        "last_test_error_code": row.error_code,
                        "last_test_at": row.created_at,
                    }
                )
                seen.add(row.provider)
        return [
            {"provider": provider, **summary} for provider, summary in summary_by_provider.items()
        ]
