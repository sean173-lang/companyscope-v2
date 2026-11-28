"""Bind UK execution grants to the explicitly selected registry entity.

Revision ID: 20261128_04
Revises: 20261127_03
Create Date: 2026-11-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261128_04"
down_revision: str | None = "20261127_03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.text("""
        DO $preflight$
        BEGIN
            IF current_user <> 'companyscope_migrator' THEN
                RAISE EXCEPTION 'Revision 20261128_04 must run as companyscope_migrator';
            END IF;
            IF EXISTS (
                SELECT 1 FROM pg_roles
                WHERE rolname = current_user AND (rolsuper OR rolbypassrls)
            ) THEN
                RAISE EXCEPTION 'Migration role must not be superuser or bypass RLS';
            END IF;
        END
        $preflight$
    """))
    op.add_column(
        "research_execution_grants",
        sa.Column("company_number", sa.String(length=16), nullable=True),
    )
    op.create_check_constraint(
        "ck_research_execution_grants_company_number_valid",
        "research_execution_grants",
        "company_number IS NULL OR company_number ~ '^[A-Z0-9]{1,16}$'",
    )
    op.execute(sa.text("DROP FUNCTION public.companyscope_consume_research_grant(text)"))
    op.execute(sa.text("""
        CREATE FUNCTION public.companyscope_consume_research_grant(candidate_hash text)
        RETURNS TABLE (
            workspace_id uuid,
            auth_user_id uuid,
            company_name text,
            company_number text,
            jurisdiction text
        )
        LANGUAGE sql
        VOLATILE
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
            UPDATE public.research_execution_grants AS grant_row
               SET consumed_at = clock_timestamp()
             WHERE grant_row.token_sha256 = candidate_hash
               AND grant_row.consumed_at IS NULL
               AND grant_row.expires_at > clock_timestamp()
            RETURNING grant_row.workspace_id, grant_row.auth_user_id,
                      grant_row.company_name, grant_row.company_number,
                      grant_row.jurisdiction
        $function$
    """))
    op.execute(sa.text(
        "REVOKE ALL ON FUNCTION public.companyscope_consume_research_grant(text) FROM PUBLIC"
    ))
    op.execute(sa.text(
        "GRANT EXECUTE ON FUNCTION public.companyscope_consume_research_grant(text) TO companyscope_app"
    ))


def downgrade() -> None:
    op.execute(sa.text("REVOKE ALL ON FUNCTION public.companyscope_consume_research_grant(text) FROM companyscope_app"))
    op.execute(sa.text("DROP FUNCTION public.companyscope_consume_research_grant(text)"))
    op.execute(sa.text("""
        CREATE FUNCTION public.companyscope_consume_research_grant(candidate_hash text)
        RETURNS TABLE (workspace_id uuid, auth_user_id uuid, company_name text, jurisdiction text)
        LANGUAGE sql
        VOLATILE
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
            UPDATE public.research_execution_grants AS grant_row
               SET consumed_at = clock_timestamp()
             WHERE grant_row.token_sha256 = candidate_hash
               AND grant_row.consumed_at IS NULL
               AND grant_row.expires_at > clock_timestamp()
            RETURNING grant_row.workspace_id, grant_row.auth_user_id,
                      grant_row.company_name, grant_row.jurisdiction
        $function$
    """))
    op.execute(sa.text(
        "REVOKE ALL ON FUNCTION public.companyscope_consume_research_grant(text) FROM PUBLIC"
    ))
    op.execute(sa.text(
        "GRANT EXECUTE ON FUNCTION public.companyscope_consume_research_grant(text) TO companyscope_app"
    ))
    op.drop_constraint(
        "ck_research_execution_grants_company_number_valid",
        "research_execution_grants",
        type_="check",
    )
    op.drop_column("research_execution_grants", "company_number")
