"""Add short-lived one-time capabilities for n8n-triggered research.

Revision ID: 20261127_03
Revises: 20261127_02
Create Date: 2026-11-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261127_03"
down_revision: str | None = "20261127_02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.text("""
        DO $preflight$
        BEGIN
            IF current_user <> 'companyscope_migrator' THEN
                RAISE EXCEPTION 'Revision 20261127_03 must run as companyscope_migrator';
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
    op.create_table(
        "research_execution_grants",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("auth_user_id", sa.Uuid(), nullable=False),
        sa.Column("token_sha256", sa.String(length=64), nullable=False),
        sa.Column("company_name", sa.String(length=200), nullable=False),
        sa.Column("jurisdiction", sa.String(length=2), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("length(trim(company_name)) BETWEEN 2 AND 200", name=op.f("ck_research_execution_grants_company_name_valid")),
        sa.CheckConstraint("jurisdiction IN ('GB', 'DE')", name=op.f("ck_research_execution_grants_jurisdiction_valid")),
        sa.CheckConstraint("token_sha256 ~ '^[0-9a-f]{64}$'", name=op.f("ck_research_execution_grants_token_sha256_valid")),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE", name=op.f("fk_research_execution_grants_workspace_id_workspaces")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_research_execution_grants")),
        sa.UniqueConstraint("token_sha256", name=op.f("uq_research_execution_grants_token_sha256")),
    )
    op.create_index("ix_research_execution_grants_expiry", "research_execution_grants", ["expires_at"], unique=False)
    op.execute(sa.text("ALTER TABLE public.research_execution_grants ENABLE ROW LEVEL SECURITY"))
    op.execute(sa.text("""
        CREATE POLICY companyscope_grant_issue ON public.research_execution_grants
        FOR INSERT TO companyscope_app
        WITH CHECK (
            auth_user_id::text = NULLIF(current_setting('companyscope.user_id', true), '')
            AND public.companyscope_has_workspace_access(workspace_id)
        )
    """))
    # Runtime can issue a grant through the authenticated, RLS-protected path but
    # cannot inspect or mutate grants. This owner-only function atomically claims
    # a matching unexpired token hash and returns only its bound execution scope.
    op.execute(sa.text("GRANT INSERT ON TABLE public.research_execution_grants TO companyscope_app"))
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
    op.execute(sa.text("REVOKE ALL ON FUNCTION public.companyscope_consume_research_grant(text) FROM PUBLIC"))
    op.execute(sa.text("GRANT EXECUTE ON FUNCTION public.companyscope_consume_research_grant(text) TO companyscope_app"))


def downgrade() -> None:
    op.execute(sa.text("REVOKE ALL ON FUNCTION public.companyscope_consume_research_grant(text) FROM companyscope_app"))
    op.execute(sa.text("DROP FUNCTION public.companyscope_consume_research_grant(text)"))
    op.drop_index("ix_research_execution_grants_expiry", table_name="research_execution_grants")
    op.drop_table("research_execution_grants")
