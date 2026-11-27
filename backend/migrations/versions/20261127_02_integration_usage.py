"""Add nullable cost and provider-specific usage metadata.

Revision ID: 20261127_02
Revises: 20261127_01
Create Date: 2026-11-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261127_02"
down_revision: str | None = "20261127_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(op.f("ck_api_usage_estimated_cost_nonnegative"), "api_usage", type_="check")
    op.alter_column(
        "api_usage",
        "estimated_cost",
        existing_type=sa.Numeric(12, 6),
        nullable=True,
        server_default=None,
    )
    op.create_check_constraint(
        op.f("ck_api_usage_estimated_cost_nonnegative"),
        "api_usage",
        "estimated_cost IS NULL OR estimated_cost >= 0",
    )
    op.add_column("api_usage", sa.Column("usage_unit", sa.String(length=32), nullable=True))
    op.add_column("api_usage", sa.Column("usage_quantity", sa.Numeric(12, 6), nullable=True))
    op.add_column("api_usage", sa.Column("error_code", sa.String(length=80), nullable=True))
    op.create_check_constraint(
        op.f("ck_api_usage_usage_quantity_nonnegative"),
        "api_usage",
        "usage_quantity IS NULL OR usage_quantity >= 0",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_api_usage_usage_quantity_nonnegative"), "api_usage", type_="check")
    op.drop_column("api_usage", "error_code")
    op.drop_column("api_usage", "usage_quantity")
    op.drop_column("api_usage", "usage_unit")
    op.drop_constraint(op.f("ck_api_usage_estimated_cost_nonnegative"), "api_usage", type_="check")
    op.execute(
        sa.text("UPDATE public.api_usage SET estimated_cost = 0 WHERE estimated_cost IS NULL")
    )
    op.alter_column(
        "api_usage",
        "estimated_cost",
        existing_type=sa.Numeric(12, 6),
        nullable=False,
        server_default=sa.text("0"),
    )
    op.create_check_constraint(
        op.f("ck_api_usage_estimated_cost_nonnegative"),
        "api_usage",
        "estimated_cost >= 0",
    )
