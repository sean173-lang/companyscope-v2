# First Genuine Research Execution: Tesco PLC

This runbook prepares one authenticated UK corporate research execution through n8n and FastAPI. It does not contain credentials and no provider request has been made as part of preparing it.

## Configuration inspection

The ignored `backend/.env` was inspected by loading typed settings and printing only whether fields were set. No values, URLs, passwords, tokens, certificate paths, or provider keys were printed.

| Setting | Current state | Needed for the Tesco run |
| --- | --- | --- |
| `COMPANYSCOPE_DATABASE_URL` | Configured | Yes; runtime database access is required for persistence. |
| `COMPANYSCOPE_MIGRATION_DATABASE_URL` | Configured | Apply current Alembic head `20261128_04` before the run; it binds the selected UK registration number to the one-use grant. |
| `COMPANYSCOPE_DATABASE_SSLMODE` | `verify-full` | Keep as configured. |
| `COMPANYSCOPE_DATABASE_SSLROOTCERT` | Points to an existing file | Keep as configured; do not weaken TLS. |
| `COMPANYSCOPE_SUPABASE_URL` | Configured; public JWKS metadata returned ES256 signing keys | **Required and compatible.** The backend accepts ES256 and resolves verification keys through JWKS. |
| `COMPANYSCOPE_SUPABASE_JWT_SECRET` | Missing | Not required for the observed ES256 signing configuration. Do not add an HS256 secret unless the project signing algorithm changes to HS256. |
| `COMPANYSCOPE_COMPANIES_HOUSE_API_KEY` | Configured | Required for the UK registry lookup. |
| `COMPANYSCOPE_TAVILY_API_KEY` | Configured | Required for public evidence search. |
| `COMPANYSCOPE_OPENAI_API_KEY` | Configured | Required for structured analysis. |
| `COMPANYSCOPE_OPENAI_RESEARCH_MODEL` | Configured as `gpt-4o-mini` | Supports the structured-output schema used by the POC. |
| `COMPANYSCOPE_LANGSMITH_API_KEY` | Configured | Enables trace submission; a trace is genuine only after a real run and successful trace write. |
| `COMPANYSCOPE_OPENREGISTER_API_KEY` | Missing | Not needed for a UK (`GB`) run. |
| `COMPANYSCOPE_N8N_API_KEY` | Missing | Not needed by this workflow; it forwards to FastAPI and does not call the n8n management API. |
| Frontend `VITE_SUPABASE_URL` | Configured in ignored `frontend/.env` | Required for browser sign-in. |
| Frontend `VITE_SUPABASE_ANON_KEY` | Configured as a public publishable key in ignored `frontend/.env` | Required for browser sign-in. Never use the service-role key. |

All requested provider credentials and the Supabase URL are now configured in the ignored backend environment. The project's public JWKS metadata reports ES256, which the backend supports; no server-side HS256 secret is needed. Do not put provider keys in `frontend/.env`, n8n, command arguments, or chat. Never configure a Supabase service-role key in the frontend or as the user's bearer token.

Both environment files are present and ignored by Git. Preserve the configured database URLs and CA certificate. Keep `COMPANYSCOPE_DATABASE_SSLMODE=verify-full`. The backend environment file is owner-readable only. `frontend/.env` contains the Supabase URL and public publishable key; all provider credentials remain server-side. Start the frontend from `frontend/` with `npm run dev -- --host 127.0.0.1`, then sign in through the app.

## Provision the first user and workspace

No application endpoint currently creates users, workspaces, or memberships. Do not loosen the runtime role or add a public bootstrap endpoint for this test.

1. In Supabase Auth, invite or create the intended test user. Have that person complete sign-in through the CompanyScope frontend. Do not create an anonymous user or share an access token.
2. Obtain the user's UUID from the Supabase Auth user record. This UUID is an identifier, not a credential. Do not copy a token into SQL or the n8n workflow.
3. Have the authorized database operator perform this one-time, data-only bootstrap using the approved table-owner/migration administrative connection. The `companyscope_app` runtime role cannot write memberships and must not be granted that access. Choose a new unique slug and replace both marked placeholders with the verified user UUID and a unique slug suffix:

   ```sql
   DO $bootstrap$
   DECLARE
       bootstrap_user_id uuid := 'REPLACE_WITH_VERIFIED_SUPABASE_USER_UUID';
       created_workspace_id uuid;
   BEGIN
       INSERT INTO public.workspaces (name, slug)
       VALUES (
           'CompanyScope Research Pilot',
           'companyscope-research-pilot-REPLACE_WITH_UNIQUE_SUFFIX'
       )
       RETURNING id INTO created_workspace_id;

       INSERT INTO public.workspace_members
           (workspace_id, auth_user_id, role, is_active)
       VALUES (created_workspace_id, bootstrap_user_id, 'owner', true);
   END
   $bootstrap$;
   ```

   This inserts only the initial workspace and membership rows; it does not create/alter schema, grants, roles, or RLS policies. It is a privileged one-time issuance step because no authenticated workspace-provisioning service exists yet; the table-owner role can bypass RLS as owner. It does not disable policies or change runtime grants. Use the trusted operator's approved, audited procedure and a UUID verified against the signed-in Supabase Auth user. Do not execute as `companyscope_app`. Keep the migration credential out of SQL text, shell arguments, history, logs, and chat. If this trusted bootstrap is not authorized, stop and add an approved provisioning service before proceeding; do not work around policies or grant write access to the runtime role.
   Retrieve the new workspace UUID for the runner with a read-only query using the exact unique slug you chose:

   ```sql
   SELECT id
   FROM public.workspaces
   WHERE slug = 'companyscope-research-pilot-REPLACE_WITH_UNIQUE_SUFFIX';
   ```

   The workspace UUID is not an access token; the signed-in user JWT and active membership still determine authorization.
4. The runner now reads the Supabase URL and public publishable key from ignored `frontend/.env`, prompts for the Supabase email and application password (password input is hidden), and exchanges them directly with Supabase Auth using the password grant. The returned user access token stays in process memory and is never printed or written to disk. The runner then calls the authenticated FastAPI workspace list and stops unless the signed-in user can access the configured workspace. FastAPI validates the token and active membership; the workspace header is only a selector, not authorization.

## Rotate the database role passwords independently

The current database roles are already provisioned and the application schema exists. Do **not** rerun `provision_supabase_roles.py --apply`: it is an initial role bootstrap for an empty schema and resets both passwords together. For a later one-role-at-a-time rotation:

1. Obtain the project host, port, connection mode, administrative login, and CA path from the trusted Supabase Connect/setup records. Keep the CA certificate and use `verify-full`. Connect interactively; omit `PGPASSWORD`, password URL parameters, and password command arguments:

   ```bash
   PGSSLMODE=verify-full PGSSLROOTCERT='<absolute CA certificate path>' \
     psql --host='<host from Supabase Connect>' --port='<port>' \
       --username='<administrative login from Supabase Connect>' --dbname=postgres
   ```

   Enter the administrative password only at psql's hidden prompt.
2. At the `psql` prompt, rotate exactly one role using psql's hidden password prompt. For the runtime login:

   ```text
   \password companyscope_app
   ```

   For the migration login, perform a separate rotation:

   ```text
   \password companyscope_migrator
   ```

   Choose each new password independently in your approved password manager. Do not use `ALTER ROLE ... PASSWORD`, because a password literal can enter SQL history/logging. Exit with `\q`. Do not change role flags, memberships, grants, schema ownership, or RLS.
3. Update the local DSNs with the existing interactive writer:

   ```bash
   cd /Users/seanl/Projects/companyscope-capstone/backend
   ../.venv/bin/python scripts/configure_database_env.py
   ```

   It prompts without echo for both role passwords, so for a single-role rotation enter the newly rotated password for that role and the unchanged password for the other role. It URL-encodes passwords, atomically rewrites only the database settings in `backend/.env`, retains `verify-full` and the CA path, and reapplies owner-only file permissions.
4. Verify both DSNs without showing them:

   ```bash
   ../.venv/bin/python scripts/check_runtime_role.py
   ../.venv/bin/python -m alembic current
   ```

   `check_runtime_role.py` checks the restricted runtime login; `alembic current` makes a read-only migration-role connection. Restart FastAPI after rotating the runtime password so its pool uses the new URL. Re-run this four-step procedure separately for the other role when ready. No migration is run by these checks.

## Current local connectivity check

`frontend/.env` is ignored and contains the Supabase URL and public publishable key. The effective frontend API target is port 8011. The runtime-role check passed. A read-only `alembic current` check on 28 November 2026 reported hosted revision `20261128_04` as head, including the exact UK candidate binding. Supabase JWT signing uses ES256, which the backend supports; no HS256 secret is needed.

When the API is not already running, start it from `backend/`:

```bash
../.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8011
```

Verify `http://127.0.0.1:8011/api/v1/health`, `/docs`, and that `/api/v1/research/execution-grants` and `/api/v1/research/execute` appear in the API schema before importing/running the n8n workflow.

## n8n availability and port

The prior local check confirmed n8n 2.49.8 running on port 5678 with the existing profile and retention settings. This runbook does not restart it. Import the workflow into that existing profile and activate it for the production webhook; the CompanyScope runner no longer uses **Listen for test event** because a prior manual execution retained a consumed capability.

The backend's established local port is **8011**. The workflow HTTP Request node now calls `http://127.0.0.1:8011/api/v1/research/execute`.

1. From `backend/`, start the API:

   ```bash
   ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8011
   ```

2. Verify `http://127.0.0.1:8011/api/v1/health` and `http://127.0.0.1:8011/docs` locally.
3. Import `n8n/workflow.json` into the existing local n8n profile and activate that workflow. The runner uses the production webhook at `http://127.0.0.1:5678/webhook/companyscope/round1/research`; it deliberately rejects `/webhook-test/` because a prior manual execution retained a consumed capability. For a remote n8n endpoint, use the same production webhook path over HTTPS.

## Reproducible Tesco PLC regression execution

The reusable runner accepts a company name or Companies House registration number, displays returned registry candidates, requires explicit entity selection, and then requires the exact registration-specific phrase `RUN RESEARCH <registration-number>` before requesting the grant. For detailed use, including arbitrary-company examples and the current GB-only registry candidate endpoint scope, see [`docs/e2e_research_runner.md`](e2e_research_runner.md). Two genuine Tesco PLC executions have now been persisted; the history and sanitized evidence are documented below.

With FastAPI running on port 8011 and the n8n production workflow activated, run from the repository root:

```bash
.venv/bin/python backend/scripts/run_tesco_e2e.py
```

The authenticated grant request body is:

```json
{
  "company_name": "Tesco PLC",
  "company_number": "00445790",
  "jurisdiction": "GB",
  "confirm_external_request": true
}
```

The n8n webhook body contains only `{"execution_token":"…"}`. It is short-lived, one-time and must not be saved or logged. After a successful response, the runner verifies the run, company, snapshot, sources, findings/evidence links, report/report links, and API usage under the RLS-protected runtime role. It writes sanitized IDs, record counts, verification-state counts, public source URLs, actual usage values, and LangSmith trace ID (if verified) to a timestamped JSON file under `docs/evidence/`. The evidence omits report prose, raw source content, credentials, and tokens. The runner prints the actual result returned from FastAPI with sensitive fields redacted. `langsmith_trace_submitted` and `langsmith_trace_id` are returned only after the backend reads the completed trace back from LangSmith. An immediate `langsmith_trace_verified: false` remains an initial verification failure; any later independently correlated trace must be documented separately, not retroactively described as immediate success.

The first attempt did not reach research because the imported n8n workflow lacked the validator-to-FastAPI edge; its capability expired unconsumed. That workflow has since been corrected in the live profile. The later attempt consumed its grant and successfully called Companies House search/profile and Tavily, then failed at OpenAI structured analysis. Supabase contains provider-usage records only; no company, research run, snapshot, source, finding or report was persisted. LangSmith has one corresponding failed trace with zero findings. The old usage record stored only `provider_request_failed`, not the upstream OpenAI HTTP status; its exact rejection reason cannot be recovered without retrying. The outer runner saw HTTP 500 from n8n. Future runner diagnostics extract a bounded code from supported n8n error envelopes, and the backend stores a sanitized provider status class. The failed manual n8n execution retained an execution-data payload containing the consumed one-time capability field; no Supabase Authorization field was present. The runner now rejects test-webhook URLs and uses only the production webhook path. The four retention flags were confirmed in both the current and published CompanyScope workflow records, and the launcher verified its environment. A harmless production-webhook invalid-grant smoke returned HTTP 500 from n8n after FastAPI rejected it with HTTP 401; no provider calls occurred. n8n initially soft-deleted the execution while leaving the payload bytes until its hard-prune interval. After that interval, the known dummy marker was absent from every `execution_data` row. This check passes only after the pruning window; consumed execution payloads can remain physically present in the local n8n database until the prune job runs. Workflow and credential counts remained 245 and 9. Sanitized retention evidence is in `docs/evidence/n8n_retention_smoke_20261127.json`; earlier provider-failure evidence remains in `docs/evidence/tesco_e2e_blocker_20261127.json` and `docs/evidence/tesco_e2e_openai_failure_20261127.json`. The Supabase JWT remains outside n8n.

The next Tesco execution (`2026-11-27T21:49:49Z`) completed Companies House search/profile, Tavily basic search and OpenAI structured analysis with `gpt-4o-mini` (2,066 input and 571 output tokens); LangSmith read-back showed a successful Tesco-matching trace with five findings. Supabase had no company, run, snapshot, source, finding or report rows for that run. A rollback-only replay through the runtime role isolated SQLSTATE `42501` at `public.finding_sources`: the persistence path inserted evidence links and then updated their quote-hash locators, while the least-privilege role has only SELECT/INSERT on that table. FastAPI's persistence error handler returns 503, which n8n surfaced to the runner as HTTP 500. The fix now inserts each quote-hash locator with its evidence link, without broadening grants or adding a migration. The corrected persistence path flushed successfully against the runtime role in a synthetic transaction that was rolled back. Regression tests and sanitized evidence are in `docs/evidence/tesco_e2e_persistence_failure_20261127.json`. No provider request was made during this diagnosis or fix.

The subsequent Tesco execution completed and persisted successfully at `2026-11-27T22:14:58Z`: one company, one succeeded research run, snapshot v1, one report v1, four findings, six sources and four provider-usage rows. LangSmith trace `19725e16-441d-42e4-9bfc-a681f672afd0` was read back as succeeded with four findings. During investigation, a profile API reproduction returned HTTP 500 while the company list returned 200. The root cause was Pydantic profile-item schemas trying to validate SQLAlchemy rows without `from_attributes`; the shared profile schema now enables ORM attribute validation. A read-only authenticated-path check returned HTTP 200 with the report body and all linked profile data. No provider requests were made during recovery. Sanitized persistence and profile-retrieval evidence is in `docs/evidence/tesco_profile_retrieval_20261127.json`.

The latest UK frontend search failed before registry-profile retrieval. Its usage record shows a successful Companies House `company_search` only; its LangSmith trace (`c96d35d2-6363-4e1c-a8a9-4f263422c0ba`) ended with `registry_match_not_found`. No Tavily or OpenAI request, persistence attempt, or additional company record was created. The literal query is intentionally not retained: LangSmith stores the company-name hash only. Initial matching changes were superseded by the explicit candidate selector documented in `docs/registry_candidate_selector.md`: frontend UK research now requires a user-selected registration number and the backend fetches that exact entity. It no longer auto-selects suffixless or fuzzy matches. Regression tests cover exact, ambiguous, and no-selection cases. Minimal live diagnostics for Rolls-Royce Holdings plc and Vodafone used Companies House plus `gpt-4o-mini` structured analysis only, with no Tavily requests or database writes. Sanitized historical diagnostic evidence is in `docs/evidence/uk_registry_analysis_diagnostics_20261128.json`.


The second successful Tesco run completed on 28 November 2026. Runtime-role verification found one company, one successful run, snapshot v1, report v2, six sources, five findings, three evidence links, five report-finding links, and three provider-usage rows. OpenAI usage recorded 2,109 input and 693 output tokens; no estimated cost was recorded. The runner's immediate LangSmith read-back returned `verified: false` and no trace ID. A subsequent read-only LangSmith query, correlated on project, run name, company hash, jurisdiction and execution time, found exactly one completed successful trace: `9c2fef9d-6bb0-4004-b11e-3eba1a21688d`, with five findings and no error. The research is persisted and a genuine trace was later verified, while the initial verification failure remains explicit. The transient initial read response or exception was not retained, so delayed visibility cannot be distinguished from a temporary lookup failure. See [`docs/evidence/tesco_plc_20261128T075724Z.json`](evidence/tesco_plc_20261128T075724Z.json). The earlier successful run and trace are recorded in [`docs/evidence/tesco_profile_retrieval_20261127.json`](evidence/tesco_profile_retrieval_20261127.json). No LangSmith retry mechanism is implemented.
