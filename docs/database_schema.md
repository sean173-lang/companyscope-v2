# Database schema foundation

CompanyScope uses SQLAlchemy 2.x models with PostgreSQL UUID identifiers, UTC `TIMESTAMPTZ` timestamps, workspace-scoped foreign keys, versioned snapshots/reports, checks, and query indexes. JSON columns hold structured profile/snapshot/report metadata, not credentials. `sources.raw_content` is optional and constrained to require explicit `retention_permitted = true`; default collection stores source metadata, URL, and a content hash only.

Company register identity is unique within a workspace by `(workspace_id, jurisdiction, register_id)`. Separate workspaces may keep independent profile records while duplicates within one workspace are prevented. Snapshot version is unique per company; report version is unique per company and report type. Snapshot and report fingerprints are SHA-256 hashes constrained to 64 lowercase hexadecimal characters.

Findings use explicit states `supported`, `conflicting`, `unverified`, and `inference`. Evidence, report, run, and watchlist relationships use composite workspace foreign keys to prevent cross-workspace references by identifier alone. API usage records provider, operation, latency, outcome, token counts, optional estimated cost, provider usage units, a safe error code, and optional research run. It has no credential or authorization-header columns. Revision `20261127_02` adds the optional cost/unit/error fields; revision `20261127_03` adds the RLS-protected one-use research grant; revision `20261128_04` binds UK grants to the selected registry number. Unknown costs remain NULL.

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

`workspace_members.auth_user_id` stores a Supabase Auth user UUID without copying authentication credentials or requiring `auth.users` in local PostgreSQL. All tenant-owned rows carry `workspace_id`; child references to tenant entities include the workspace in their foreign key.

## Migration workflow

Alembic in `backend/migrations/` is the sole source of truth for CompanyScope application schema. Do not duplicate application DDL in dashboard SQL or a `supabase/migrations` directory. Run commands from `backend/` with the repository Python environment. Alembic reads privileged `COMPANYSCOPE_MIGRATION_DATABASE_URL`; FastAPI reads only `COMPANYSCOPE_DATABASE_URL`.

```bash
../.venv/bin/python -m alembic upgrade head
../.venv/bin/python -m alembic current
../.venv/bin/python -m alembic revision --autogenerate -m "describe schema change"
```

Review generated migrations manually before applying them. A read-only `alembic current` check on 28 November 2026 reported hosted Supabase revision `20261128_04` as head. To apply future reviewed revisions, run `alembic upgrade head` using the separate migration role; never use the runtime role.

For offline SQL rendering, use an inert placeholder only; this does not connect:

```bash
COMPANYSCOPE_MIGRATION_DATABASE_URL='postgresql+psycopg://user:password@localhost/database' ../.venv/bin/python -m alembic upgrade head --sql
```

Never put real credentials in command arguments, shell history, or tracked files. `backend/scripts/configure_database_env.py` builds correctly encoded URLs with hidden password prompts and owner-only permissions for the ignored local `.env`.

## Role separation

Use separate DSNs:

- **Migration role:** owns application tables and may create/alter schema. Use only in Alembic or controlled maintenance.
- **Application role:** `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`; grant only schema usage and required DML. Do not grant ownership, migration privileges, or membership in privileged roles.

Keep both DSNs out of frontend settings. Use ignored `backend/.env` locally or managed server-side secrets in hosted deployments. The runtime login must not be a table owner, superuser, or `BYPASSRLS` role.

Conceptual role shape for an approved administrator workflow (not executed by this phase):

```sql
CREATE ROLE companyscope_migrator LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOREPLICATION;
GRANT USAGE, CREATE ON SCHEMA public TO companyscope_migrator;
CREATE ROLE companyscope_app LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOREPLICATION;
GRANT USAGE ON SCHEMA public TO companyscope_app;
REVOKE CREATE ON SCHEMA public FROM companyscope_app;
GRANT CONNECT ON DATABASE postgres TO companyscope_migrator, companyscope_app;
```

Choose passwords through an approved secret manager. Create/own application tables with `companyscope_migrator`. The migration requires `companyscope_app` and raises an error if it is absent; it does not conditionally skip policies. Workspace memberships are read-only to the app role; snapshots, sources, reports, changes, usage, and audit records are append-only. Do not run migrations as the application role.

## Supabase Auth and RLS boundary

**Provision `companyscope_app` before applying the initial migration.** The migration enables RLS on all workspace and tenant tables and fails if it cannot install the `companyscope_app` policies. It has no dependency on the Supabase `auth` schema and grants no access to that schema. The workspace membership predicate is `SECURITY INVOKER`, has a fixed search path, and has PUBLIC execution revoked. It can see only membership rows allowed by the separate self-read policy. A request user's active `workspace_members` row is required for workspace data. `anon` and Supabase's `authenticated` role receive no application-table grants from this migration.

Workspace membership writes and initial workspace provisioning require a trusted workflow not implemented here. Before every tenant transaction, the FastAPI backend must validate the Supabase JWT signature, issuer, audience, expiry and subject, derive the user UUID only from those verified claims, then set the context transaction-locally on the same database connection:

```sql
SELECT set_config('companyscope.user_id', :verified_user_id, true);
```

The final `true` makes the setting local to the current transaction so it cannot leak through pooled connections. Never derive this value from an unverified request header or client-supplied user/workspace ID. A missing, empty or malformed setting matches no membership and denies access. Runtime database URLs and credentials must remain exclusively server-side; never expose them, or a Supabase `service_role` key, to clients. Do not trust a client-supplied workspace ID by itself.

RLS and composite foreign keys have not been validated as a complete tenant boundary against the isolated PostgreSQL integration suite; those tests remain skipped without a separately configured test database. Authenticated company-data routes are available through FastAPI after JWT and active-workspace membership checks, and persistence uses the restricted runtime role with RLS. Treat tenant isolation as designed and guarded, but not fully integration-tested or production-accepted until the negative cross-workspace suite passes. Unauthenticated health/status remains non-data only.

Run the sanitized role preflight after configuring and migrating the database:

```bash
../.venv/bin/python scripts/check_runtime_role.py
```

It exits with a generic pass/fail result and never prints a role name, DSN, password, or database exception detail.

The interactive role bootstrap is [`backend/scripts/provision_supabase_roles.py`](../backend/scripts/provision_supabase_roles.py). It is project-ref restricted, TLS-verifies with the Supabase CA, defaults to read-only `--dry-run`, and requires `--apply` plus typing the project-ref confirmation before provisioning. It creates no application tables or table grants. See [Supabase setup](supabase_setup.md), [PostgreSQL integration testing](postgres_integration_testing.md), and [Secure Integration Center](integration_center.md) for secure connection and testing instructions.
