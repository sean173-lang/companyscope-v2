# Supabase database activation

This guide prepares role and connection setup for `companyscope-v2` (`yyltvqmkupinvvbhgtsy`) in `eu-west-1`, PostgreSQL 17. The repository changes do not contact Supabase. Run the interactive script locally only after reviewing this document.

## Connection information and CA certificate

In the Supabase Dashboard for this project:

1. Open **Database → Connect**. Choose **Direct connection** if the machine running this script has IPv6 (or the project has IPv4 connectivity enabled). Otherwise choose **Session pooler**. Do not choose transaction pooling for this setup.
2. Copy the host and port shown by the Connect panel; do not derive a pooler hostname from `eu-west-1`. The database name is `postgres`. Direct connections use administrative login `postgres`; the shared session pooler uses `postgres.yyltvqmkupinvvbhgtsy`. The provisioner derives these names and derives runtime/migration pooler logins as `<role>.yyltvqmkupinvvbhgtsy`.
3. Open **Database → Settings → SSL Configuration**, download the project CA certificate, and store it outside the repository. For example, create `~/.postgres/` with mode `0700`, place the downloaded certificate there, and set the file mode to `0600`. The script requires an absolute, readable certificate path outside this Git repository.
4. `psql` must be available on `PATH`. The provisioner uses PostgreSQL's `psql \password` command to set generated role passwords so cleartext passwords do not appear in SQL statements or the server log. [PostgreSQL `psql` password handling](https://www.postgresql.org/docs/17/app-psql.html)

Supabase documents direct connections for persistent backends, session pooling as an alternative for IPv4-only networks, and the custom-role username format for shared poolers. Its Connect panel is authoritative for the particular host, port and username. [Connection modes and endpoint details](https://supabase.com/docs/guides/database/connecting-to-postgres)

## Interactive role provisioning

From the repository root, first run the read-only dry run:

```bash
cd /Users/seanl/Projects/companyscope-capstone/backend
../.venv/bin/python scripts/provision_supabase_roles.py --dry-run
```

The script asks for the project reference, endpoint mode, host, port, database and CA path. It prompts for the existing administrative database password with hidden terminal input. It connects using `sslmode=verify-full`, checks PostgreSQL 17, the expected project endpoint/login, role-creation capability, the public schema ACL and absence of CompanyScope tables. It prints a sanitized role plan and makes no changes. No privileges on the Supabase `auth` schema are required.

When the dry-run target and plan are correct, run:

```bash
../.venv/bin/python scripts/provision_supabase_roles.py --apply
```

The script reconnects read-only for preflight, prints the plan, then requires the exact terminal confirmation `APPLY yyltvqmkupinvvbhgtsy`. It refuses non-interactive input, a mismatched project reference/endpoint, non-PostgreSQL-17 servers, a pre-existing CompanyScope schema, or an unsafe existing role. It will not run if `psql` is missing.

The script creates or normalizes only these roles:

- `companyscope_migrator`: `LOGIN`, `NOINHERIT`, `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `NOBYPASSRLS`, `NOREPLICATION`; `CONNECT` on `postgres`; `USAGE, CREATE` on `public`. Alembic-created application tables will be owned by this role.
- `companyscope_app`: same restricted role attributes; `CONNECT` on `postgres`; `USAGE` on `public`, with `CREATE` revoked. The script removes role memberships from both target roles so they cannot inherit administrative privileges.

Alembic later installs table-specific grants and RLS policies for `companyscope_app`. The role script does not create tables, functions, policies, application grants, or migrations. It stops if `PUBLIC` itself can create objects in `public`; it does not modify global schema grants. `companyscope_app` must not own any public table.

Runtime and migration passwords are separately generated in memory. `psql \password` sets them without placing cleartext in a SQL statement. The script writes the two URL-encoded login URLs and CA path to the ignored `backend/.env`, preserves unrelated settings, enforces `verify-full`, and sets mode `0600`. It never displays passwords, DSNs, SQL output or database exception details. The administrative password is used only for the current invocation. If password setup fails after the role transaction commits, no `.env` credentials are written; rerun the script after checking local `psql` access.

## Verify connections, then run Alembic

After role provisioning, the script itself verifies that the runtime and migration logins can connect using TLS certificate and hostname verification. It checks runtime role safety and the migration role's `public` schema `USAGE`/`CREATE` access. It writes local settings only after both checks pass.

From `backend/`, run the post-provision check and then apply the reviewed application schema through Alembic only:

```bash
../.venv/bin/python scripts/check_runtime_role.py
../.venv/bin/python -m alembic upgrade head
../.venv/bin/python -m alembic current
../.venv/bin/python scripts/check_runtime_role.py
```

`alembic upgrade head` is the only command in this procedure that creates CompanyScope application tables. Do not paste application table DDL into the Supabase SQL editor or create a parallel `supabase/migrations` workflow. `alembic current` confirms the migration revision; the sanitized role check confirms the runtime connection is reachable and not privileged, a table owner, or permitted to create in `public`.

## Scope and security boundary

The migration requires the `companyscope_app` role and fails explicitly if it is missing. It does not access the Supabase `auth` schema or require `auth.uid()`. Alembic remains the sole application schema migration mechanism. `anon` and Supabase's `authenticated` role do not receive CompanyScope table grants from it. The RLS policies and composite workspace foreign keys are not operational tenant isolation until access-token validation, transaction-local user-context setting, membership provisioning, and live negative tests are implemented. No company-data endpoints should be exposed before those controls are complete.

Never run destructive/integration tests against this Supabase project. The PostgreSQL test fixtures reject non-local database hosts and require a database name ending in `_test`; do not weaken those checks. See [PostgreSQL integration testing](postgres_integration_testing.md).

Keep the Supabase service-role key, administrative password and database URLs out of frontend variables, source control, chat, logs, shell arguments and history. Supabase recommends downloaded CA verification with `sslmode=verify-full`; TLS `require` encrypts traffic but does not verify the server identity. [Supabase SSL guidance](https://supabase.com/docs/guides/platform/ssl-enforcement). Supabase's `postgres` role is an administrative role but is not a true PostgreSQL superuser; the script checks its role-creation permission instead of requiring superuser access. [Supabase role guidance](https://supabase.com/docs/guides/database/postgres/roles-superuser)
