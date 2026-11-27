# Hosted Supabase setup (preparation only)

The Supabase project exists, but this repository phase has not connected to it, created roles, or applied migrations. Keep those actions under the project's approved administrator workflow. The project is in `eu-west-1`; confirm the exact Connect-panel host, port, username, and connection mode instead of inferring them from the region or project reference.

## Credential handling

1. In the Supabase Dashboard, open **Database → Connect** and select the connection mode appropriate for the persistent FastAPI service and its network path. Prefer a direct connection where supported; otherwise follow Supabase guidance for the chosen pooler and transaction/session mode.
2. Download the project CA certificate from **Database → Settings → SSL Configuration**. Store it outside this repository (for example, under `~/.postgres/`) and keep the downloaded hostname in the DSN unchanged so `verify-full` can verify both the certificate chain and hostname.
3. Use an interactive terminal in this repository to configure local credentials:

   ```bash
   cd backend
   ../.venv/bin/python scripts/configure_database_env.py
   ```

   The helper prompts for endpoint metadata and role passwords. Password input is hidden; it does not print or log DSNs. It uses SQLAlchemy `URL.create()` so reserved password characters are percent-encoded, updates only the four database settings in the ignored `backend/.env`, and sets that file to owner-only permissions (`0600`). Do not paste credentials into chat, command arguments, tickets, source files, or frontend variables. To remove local credentials, securely delete `backend/.env` and rotate any password that was exposed elsewhere.

4. Keep `COMPANYSCOPE_DATABASE_URL` (runtime) and `COMPANYSCOPE_MIGRATION_DATABASE_URL` (privileged migration) distinct. Both are read only by the backend. `COMPANYSCOPE_DATABASE_SSLMODE=verify-full` is the default; set `COMPANYSCOPE_DATABASE_SSLROOTCERT` to the absolute CA path. Do not weaken the hosted TLS mode to `require`, `prefer`, or `disable`.

## Role prerequisites

No roles have been provisioned by this phase. Before the initial migration, an approved administrator must provision separate login roles, following the Supabase platform's current role-management limitations:

- `companyscope_migrator`: DDL access to `public`, not used by API requests. It must own the application tables created by Alembic and be able to grant the migration's table privileges to the application role.
- `companyscope_app`: least-privilege runtime login, no schema CREATE, role/database creation, superuser, table ownership, or `BYPASSRLS`. It should have no memberships in privileged roles. The reviewed migration grants table-specific DML and policies to this role when Supabase Auth's `auth.uid()` is available.
- Neither role should be `service_role` or inherit from a role that bypasses RLS. Do not expose either DSN to Vite or the browser.

Conceptual role shape for an approved administrative session (not executed by this repository):

```sql
CREATE ROLE companyscope_migrator LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
GRANT USAGE, CREATE ON SCHEMA public TO companyscope_migrator;
CREATE ROLE companyscope_app LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
GRANT USAGE ON SCHEMA public TO companyscope_app;
```

Choose passwords in an approved secret manager or password-generation workflow. Do not put passwords into this SQL block or repository. Confirm with Supabase whether the intended role and grants are available on the project and whether a pooler supports the role's connection requirements. The Supabase-managed `postgres` login is privileged; it is not the runtime login.

**Provision both roles and confirm that `auth.uid()` exists before running the initial migration.** If the app role is absent, the migration deliberately skips app grants and policies. If Supabase Auth is absent, RLS is enabled but no tenant policy is installed. Provisioning the app role after that migration is not sufficient by itself; review and apply a new Alembic revision to establish grants and policies. Do not hand-create parallel schema migrations in the Supabase dashboard or CLI.

## Reviewed application migration

Alembic in `backend/migrations/` is the sole source of truth for CompanyScope application tables. Supabase's own managed migrations remain platform-owned. This project does not use `supabase/migrations` for duplicate application DDL.

After approved role setup and a deployment review, apply only from `backend/` with the migration DSN configured:

```bash
cd backend
../.venv/bin/python -m alembic upgrade head
../.venv/bin/python -m alembic current
../.venv/bin/python scripts/check_runtime_role.py
```

The API's runtime SQLAlchemy engine reads only `COMPANYSCOPE_DATABASE_URL`. Alembic reads only `COMPANYSCOPE_MIGRATION_DATABASE_URL`; it never falls back to the runtime URL. `check_runtime_role.py` uses the runtime connection and returns only a pass/fail statement, never the database role name or connection details.

The reviewed migration uses PostgreSQL built-ins (`gen_random_uuid`, JSON, UUID, `TIMESTAMPTZ`, composite foreign keys, and RLS) and creates no extensions. `gen_random_uuid()` is built in for PostgreSQL 13 and later, so PostgreSQL 17 does not require `pgcrypto`. The migration sets `search_path` to `public` for Alembic DDL and pins the security-definer membership helper's search path. Confirm the reviewed SQL against a disposable PostgreSQL 17 test database before applying it to the hosted project.

## RLS and authentication boundary

All workspace and tenant tables have RLS enabled. Composite workspace foreign keys prevent a child row from pointing at a company, run, snapshot, report, finding, source, or watchlist in another workspace. Policies for `companyscope_app` require a verified Supabase Auth user with an active workspace membership. The security-definer membership helper is schema-qualified, has a pinned search path, and has PUBLIC execution revoked. The `anon` and `authenticated` database roles are not granted application-table privileges by this migration.

These policies are a prepared boundary, **not operational tenant isolation**. API access-token verification, claim setting on each transaction, membership provisioning, and live RLS negative tests remain unimplemented. Company-data endpoints must remain unavailable until those controls and tests are complete. Never trust a client-supplied workspace ID by itself.

## PostgreSQL test database

Integration tests are opt-in and reject non-local hosts and database names without a `_test` suffix. Create a disposable, local PostgreSQL database, apply the existing Alembic migration to it with a migration login and Supabase-compatible `auth.uid()`/roles for security tests, then set test DSNs in the shell or a private secret store. See [PostgreSQL integration testing](postgres_integration_testing.md). These tests do not apply migrations and do not connect to the hosted project.

## Operations and privacy

Use managed secret storage in deployed environments and rotate credentials through the approved provider workflow. Review backups, retention, deletion, residency, and contracts before client data is stored. Default application behavior stores source metadata, URL and hashes; raw source content must remain absent unless retention permission is explicit. Never store API credentials, authorization headers, or Supabase service-role keys in database usage records, logs, or browser bundles.

Primary references: [Supabase SSL enforcement and CA verification](https://supabase.com/docs/guides/platform/ssl-enforcement), [Supabase PostgreSQL connections](https://supabase.com/docs/guides/database/connecting-to-postgres), and [Supabase PostgreSQL roles](https://supabase.com/docs/guides/database/postgres/roles).
