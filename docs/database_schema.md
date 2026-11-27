# Database schema foundation

CompanyScope uses SQLAlchemy 2.x models with PostgreSQL UUID identifiers, `TIMESTAMPTZ` timestamps, workspace-scoped foreign keys, versioned snapshots/reports, checks, and query indexes. JSON columns hold structured profile/snapshot/report metadata, not credentials. `sources.raw_content` is optional and constrained to require explicit `retention_permitted = true`; default collection stores only source metadata, URL, and a content hash.

Company register identity is canonicalized and unique within a workspace by `(workspace_id, jurisdiction, register_id)`. This lets separate workspaces hold independent profile records while preventing duplicates inside a workspace. Snapshot version is unique per company; report version is unique per company/report type. Snapshot and report fingerprints are SHA-256 hashes constrained to 64 lowercase hexadecimal characters.

Findings use the explicit states `supported`, `conflicting`, `unverified`, and `inference`. `finding_sources` and `report_findings` use composite workspace foreign keys so evidence/report links cannot cross workspace boundaries by identifier alone. API usage records provider, operation, latency, outcome, token counts, estimated cost, and optional research run. It has no credential or authorization-header columns.

## Entity relationship diagram

```mermaid
erDiagram
    WORKSPACES ||--o{ WORKSPACE_MEMBERS : contains
    WORKSPACES ||--o{ COMPANIES : owns
    COMPANIES ||--o{ RESEARCH_RUNS : researched_by
    COMPANIES ||--o{ COMPANY_SNAPSHOTS : versioned_as
    RESEARCH_RUNS ||--o{ FINDINGS : produces
    RESEARCH_RUNS ||--o{ SOURCES : retrieves
    SOURCES ||--o{ FINDING_SOURCES : supports
    FINDINGS ||--o{ FINDING_SOURCES : cites
    COMPANIES ||--o{ REPORTS : has_versions
    REPORTS ||--o{ REPORT_FINDINGS : includes
    FINDINGS ||--o{ REPORT_FINDINGS : supports
    COMPANIES ||--o{ CORPORATE_CHANGES : changes
    COMPANY_SNAPSHOTS ||--o{ CORPORATE_CHANGES : compares
    WORKSPACES ||--o{ WATCHLISTS : owns
    WATCHLISTS ||--o{ WATCHLIST_COMPANIES : contains
    COMPANIES ||--o{ WATCHLIST_COMPANIES : monitored_in
    RESEARCH_RUNS ||--o{ API_USAGE : incurs
    WORKSPACES ||--o{ API_USAGE : accounts
    WORKSPACES ||--o{ AUDIT_LOGS : records
```

`workspace_members.auth_user_id` stores the UUID from Supabase Auth without copying authentication credentials or requiring the `auth.users` schema in local PostgreSQL. All tenant-owned rows carry `workspace_id`; relevant child references include composite workspace foreign keys.

## Migration workflow

Run commands from `backend/` with the repository Python environment. Set `COMPANYSCOPE_DATABASE_URL` to a migration-role DSN in the shell or ignored `backend/.env`.

```bash
../.venv/bin/python -m alembic upgrade head
../.venv/bin/python -m alembic current
../.venv/bin/python -m alembic revision --autogenerate -m "describe schema change"
```

Review generated migrations manually before applying them. This repository includes an initial migration. It has not been applied against PostgreSQL in Phase 2A because no database was provisioned.

To review the migration without a running PostgreSQL server, render it offline with a throwaway URL (this generates SQL only and does not connect):

```bash
COMPANYSCOPE_DATABASE_URL='postgresql+psycopg://user:password@localhost/database' ../.venv/bin/python -m alembic upgrade head --sql
```

## Role separation

Use separate DSNs:

- **Migration role:** owns application tables and may create/alter schema. Use only in Alembic or controlled maintenance.
- **Application role:** `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`; grant only schema usage and required DML. Never grant ownership or migration privileges.

Do not store either DSN in frontend settings. Keep credentials in an ignored backend `.env` for local development or managed server-side secrets in hosted deployments. Do not give the runtime role `BYPASSRLS`.

The following is a role shape to adapt in a privileged administrative session; choose passwords through the hosting secret manager and do not place them in this file:

```sql
CREATE ROLE companyscope_migrator LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
GRANT USAGE, CREATE ON SCHEMA public TO companyscope_migrator;
CREATE ROLE companyscope_app LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
GRANT USAGE ON SCHEMA public TO companyscope_app;
```

Create/own the application tables with `companyscope_migrator`. The migration grants table-specific DML to `companyscope_app` only when that role and Supabase Auth's `auth.uid()` function are present. Workspace memberships are read-only to the app role; snapshots, sources, reports, changes, usage, and audit records are append-only. Do not run the migration as the application role.

## Supabase Auth and RLS boundary

The initial migration enables row-level security on workspace tables. On a Supabase database, it creates policies for the `companyscope_app` role around `auth.uid()` and a restricted `SECURITY DEFINER` membership predicate. Tenant tables are accessible only when the request user has an active `workspace_members` row for that workspace. The membership policy permits reading the caller's own membership; membership writes and initial workspace provisioning require a trusted administrative workflow, which is not implemented here. Supabase `anon` and `authenticated` roles receive no CompanyScope RLS policy.

For server requests, validate the Supabase access token, derive the user ID from its verified claims, and set request claims transaction-locally before any tenant query. Never trust a client-supplied workspace ID alone. When `auth.uid()` is absent (ordinary PostgreSQL), RLS remains enabled and no permissive tenant policy is installed, so the application role is denied. The schema and policies are a security foundation, not a declaration that tenant isolation is operational: authentication, policy tests, and negative cross-workspace tests are still required before company-data routes are enabled.

Do not use the Supabase `service_role` key in the browser. It bypasses RLS. Company data endpoints remain absent and unauthenticated access to the API is limited to non-data health/status responses.

`backend/scripts/seed_synthetic.py` is an optional, idempotent local-only seed. It requires both `COMPANYSCOPE_ALLOW_SYNTHETIC_SEED=true` and `COMPANYSCOPE_ENV=development`, and refuses non-local database hosts. It creates only a clearly labelled synthetic workspace/company, never a research result.
