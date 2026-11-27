# Secure Integration Center

The Integration Center reads provider configuration only from the backend environment. It returns booleans, connection state, safe error classes, last-test times, and workspace-scoped usage summaries. API keys, authorization headers, connection strings, raw provider bodies, and credentials are never included in a response or intentionally logged.

## Configure local secrets

Copy `backend/.env.example` to the ignored `backend/.env` and set only the providers you intend to use. Do not add provider credentials to `frontend/.env`. The Supabase URL and legacy JWT signing secret are backend-only. If Supabase uses asymmetric JWT signing keys, the API retrieves the project's public JWKS from `/.well-known/jwks.json`; for legacy HS256, configure `COMPANYSCOPE_SUPABASE_JWT_SECRET`. HTTPS is required for Supabase and remote provider endpoints. Local n8n may use HTTP only on loopback.

The browser uses `VITE_SUPABASE_URL` and the project's public anon/publishable key solely to sign users in through Supabase Auth. The anon key is not an application credential; the migration gives `anon` no CompanyScope table grants. Never put a provider key, database URL, runtime password, migration password, service-role key, or JWT signing secret in a `VITE_` variable.

After copying the environment templates, apply the new usage-accounting revision with Alembic:

```bash
cd backend
../.venv/bin/python -m alembic upgrade head
```

Revision `20261127_02` adds nullable estimated cost, usage unit/quantity, and sanitized error-code fields to `api_usage`. It does not change existing RLS policies. The existing `companyscope_migrator` DSN is used for this command; the FastAPI process uses only the restricted runtime DSN.

## Authentication and workspace scope

All `/api/v1/integrations/*` endpoints require a signed Supabase user access token with the expected project issuer, `authenticated` audience and role, unexpired timestamp, and UUID subject. Only allowlisted `ES256`, `RS256`, and configured legacy `HS256` tokens are accepted. The server derives the subject from verified claims.

Before any protected workspace query, FastAPI executes `set_config('companyscope.user_id', <verified subject>, true)` on that request's database transaction. It validates that the user is an active member of the requested workspace; the workspace header is a selector, never proof of authorization. Transaction-local state is cleared when the transaction ends. Phase 3A adds only a protected `POST /api/v1/research` endpoint that performs an explicitly confirmed research execution; it adds no anonymous company-data route. Do not treat RLS as an operational tenant boundary until the JWT, workspace, negative-isolation tests have run against an isolated PostgreSQL database.

The Phase 3A research flow, n8n import/configuration, provider scope and human-review requirements are documented in [n8n/workflow_documentation.md](../n8n/workflow_documentation.md). n8n forwards a signed-in user JWT to FastAPI; it never holds provider keys or accesses application tables directly.

## Connection checks and cost controls

The status `GET` is read-only and never calls a provider. Connection tests are explicit `POST` requests from a signed-in workspace member and require `{"confirm_external_request": true}`. The UI presents the exact test and asks for confirmation before sending the request. No tests execute automatically, and this implementation did not make provider requests.

Adapters use a five-second timeout, no redirects, safe status/error classification, and at most one retry for selected idempotent health/list checks after a transient network failure or HTTP 502/503. Credit- or quota-consuming checks do not retry. HTTP 429 is recorded as `rate_limited`, with only a bounded `Retry-After` value returned. Provider response bodies are discarded and never shown.

| Provider | Connection check | Recorded usage |
| --- | --- | --- |
| OpenAI | Authenticated model list; no model inference or token generation | One request; tokens and cost remain unknown |
| OpenRegister | One autocomplete request | Credit count, no invented currency estimate |
| Companies House | Read-only fixed public company record request | One request; no provider record returned |
| Tavily | One basic search with one result and usage reporting enabled | Provider-reported credits when available |
| LangSmith | Authenticated health endpoint | One request; no trace created |
| n8n | Read-only workflow list limited to one item; result discarded | One request |
| GNews (optional) | One minimal news search; result discarded | One request; costs remain unknown |
| Supabase | Runtime-role `SELECT 1` and the existing least-privilege connection checks | One request; no external provider call |

The OpenRegister endpoint documentation prices autocomplete at one credit per request ([official endpoint reference](https://docs.openregister.de/endpoint/autocomplete-company)). Tavily's basic search supports returned credit usage ([official API reference](https://docs.tavily.com/documentation/api-reference/endpoint/search)). Other provider rates depend on service plan or quota; the UI shows unpriced usage instead of guessing. OpenAI checks do not invoke a model. Companies House uses its documented API-key authentication ([official authentication reference](https://developer.company-information.service.gov.uk/authentication/)); n8n uses `X-N8N-API-KEY` ([official API authentication](https://docs.n8n.io/connect/n8n-api/authentication/)); GNews uses its documented search endpoint and server-side API key ([official search reference](https://docs.gnews.io/endpoints/search-endpoint)).

Last-check state and summaries come from rows in `api_usage` for the authenticated workspace. A configured provider with no recorded check is `untested`; missing configuration is `not_configured`. Estimated cost remains unknown when the provider does not report a usable amount. No demo status, made-up usage, or provider payload is returned.

## Local verification

```bash
cd backend
../.venv/bin/python -m pytest -q
../.venv/bin/python -m ruff check app migrations tests scripts
cd ../frontend
npm run typecheck
npm run build
```

PostgreSQL RLS integration tests require an isolated local database ending in `_test`; do not point them at the hosted Supabase project. Configure a browser Supabase session and a local active workspace membership before testing the authenticated screens. Provider checks can consume credits or quotas and must be confirmed in the UI; tests should mock adapter HTTP responses.
