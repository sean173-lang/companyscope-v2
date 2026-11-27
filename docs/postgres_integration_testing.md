# PostgreSQL integration testing

The Python unit suite runs without a database. The tests under `backend/tests/integration/` are opt-in and use a disposable local PostgreSQL database that has already been migrated with Alembic. They never migrate a database automatically, refuse non-local hosts, and require a database name ending in `_test`.

## Prepare the local database

Install or use PostgreSQL 17 locally (Docker is not required). Create a dedicated database such as `companyscope_test`, create the reviewed migration/runtime roles in that local instance, then apply the Alembic revision from `backend/`. Security-policy tests require the migrated `companyscope_app` grants/policies plus optional local app/anon DSNs; they do not require Supabase Auth objects or access to the `auth` schema.

Set a local, dedicated test database URL only in the current terminal or a private local secret manager; do not add test credentials to tracked files:

```bash
cd backend
export COMPANYSCOPE_TEST_DATABASE_URL='postgresql+psycopg://...@localhost:5432/companyscope_test'
../.venv/bin/python -m alembic upgrade head
../.venv/bin/python -m pytest -m integration
```

The example intentionally omits credentials. Prefer a local trust/socket connection or a protected local environment file. If using a password URL, percent-encode reserved characters; the interactive `.env` helper can generate the normal runtime and migration URLs. Optional settings are `COMPANYSCOPE_TEST_RUNTIME_DATABASE_URL` (direct least-privilege app login), `COMPANYSCOPE_TEST_ANON_DATABASE_URL` (direct anonymous login), `COMPANYSCOPE_TEST_DATABASE_SSLMODE`, and `COMPANYSCOPE_TEST_DATABASE_SSLROOTCERT`. Each configured test DSN must target the same local `_test` database.

Test cases cover:

- Company persistence across separate sessions.
- Snapshot versions and deterministic corporate change records.
- Composite foreign-key rejection for a research run referencing a company in another workspace.
- Transaction rollback leaving no partial profile.
- Runtime role not being table owner, superuser, or `BYPASSRLS`.
- Runtime role seeing only the workspace for a transaction-local verified-user context.
- Missing and malformed user context denying workspace access.
- Workspace policy helper running as `SECURITY INVOKER`.
- Anonymous role being unable to read or write company data.

Each fixture creates uniquely named, clearly labelled synthetic records and deletes its workspace in teardown, cascading only through its own rows. If a process is forcibly terminated before teardown, remove only the `SYNTHETIC ... TEST` rows from the disposable `_test` database. Never point these tests at production or the hosted project.

## Repeatable persistence smoke test

The standalone smoke script is separately opt-in, local-only, and requires a database ending in `_test`. It creates one unique synthetic workspace and company, writes two snapshot versions, verifies the change record, and deletes that workspace (and its children) in a `finally` cleanup block.

```bash
cd backend
COMPANYSCOPE_ENV=development \
COMPANYSCOPE_ALLOW_SYNTHETIC_SMOKE=true \
../.venv/bin/python scripts/postgres_smoke_test.py
```

It uses only `COMPANYSCOPE_MIGRATION_DATABASE_URL` and requires the Alembic schema to be present. It does not call external providers or use real company data. No PostgreSQL integration or smoke run is claimed for this phase unless the command is actually run against local PostgreSQL.
