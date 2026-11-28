# Round 1 Corporate Intelligence n8n Workflow

## Purpose and execution boundary

`workflow.json` is an inactive workflow that accepts only a high-entropy, short-lived execution capability. It does not accept or forward a Supabase JWT, workspace ID, company name, or provider confirmation. The authenticated client obtains that capability from FastAPI after FastAPI validates the Supabase access token, checks active workspace membership, binds the request to the authorized company and jurisdiction, and records the explicit confirmation for external provider calls.

The capability expires after two minutes, is stored in PostgreSQL only as a SHA-256 hash, is bound to one workspace, user, company name, jurisdiction and (for UK research) the explicitly selected Companies House company number, and is atomically consumed once. A UK grant without a selected company number is rejected. A replay or expired token is rejected. FastAPI commits the consumption before rechecking membership, so a revoked member cannot retry the same authorization. After consumption it sets the transaction-local `companyscope.user_id`, confirms current active workspace membership, and only then invokes providers. Application data reads and writes remain protected by the existing RLS policies and the restricted `companyscope_app` role.

The selected registry number is supplied to the authenticated FastAPI grant endpoint and stored with the short-lived capability. It is not included in the n8n webhook body. On consumption, FastAPI forwards the stored number to the Companies House exact-profile lookup, preventing a company-name search from selecting a similarly named entity. n8n accepts only the opaque capability and has no company selection, database, provider or user-authentication authority of its own.

The n8n endpoint is capability-authenticated, not an anonymous company-data API. Possession of a valid grant authorizes one specific, user-confirmed execution for up to two minutes. Treat the grant as sensitive while it is in memory. The workflow has no Supabase token, provider credential, database URL, or credential header. Runtime database credentials and all provider keys remain server-side.

The backend uses Companies House for `GB` and OpenRegister for `DE`, Tavily for public web evidence, and the OpenAI Responses API with strict structured output. The model receives a bounded set of registry facts and search excerpts as untrusted evidence. Claims are retained as `supported`, `conflicting`, `unverified`, or `inference`; “supported” requires an exact quote match in supplied evidence, and “conflicting” requires exact quotes from two distinct sources. This checks quote/source linkage, not the model's semantic interpretation. Qualified human review remains mandatory.

## Data handling and security

- Configure provider keys only in ignored `backend/.env`; never place them in n8n, browser variables, workflow JSON, or `VITE_` variables.
- Keep this workflow inactive until the latest Alembic migration is applied, the FastAPI route is available, JWT verification and membership have been tested, and the protected n8n settings below have been verified.
- The workflow requests that success, error, manual, and progress data not be saved. The local n8n instance previously retained a manual execution containing a dummy Authorization header, demonstrating that workflow-level settings alone were insufficient. `scripts/start_n8n.sh` applies the four global execution-save restrictions. The workflow no longer sends the user's JWT at all. It still passes a one-use grant, so keep n8n execution retention disabled and do not add nodes that log request bodies. See the official [n8n execution environment variables](https://docs.n8n.io/hosting/configuration/environment-variables/executions/).
- FastAPI requests a small number of sources, disables redirects, uses bounded timeouts and no automatic retries, requests no Tavily answer/raw content, and sends excerpts to OpenAI with `store=false`.
- Source excerpts exist in memory for quote checking, then are discarded. The application persists source URL/title/publisher/type/timestamps and a content hash, not raw source text or quotations. Findings store evidence relationships and quote hashes.
- Authorization headers, provider response bodies, credentials, the raw execution capability, and full prompt content are excluded from API responses and normal request logs. Usage rows record provider, operation, latency, result, tokens, and provider-reported usage where available. Cost is `null` unless a real cost value is available.
- LangSmith tracing is optional. With a configured key, traces contain a SHA-256 company-name hash, jurisdiction, duration, status and verification-state counts. Source text and provider credentials are not sent. A response includes a trace ID only after LangSmith accepts and the backend reads back the completed run; confirm the run in the configured LangSmith project for external evidence.
- Reports are preliminary. A qualified human must check source context, company identity, dates, conflicts and conclusions before legal reliance.

## Configure and run locally

1. Copy `backend/.env.example` to `backend/.env` if needed. Configure the runtime database URL, Supabase project URL/JWT verification, and provider secrets needed for the selected jurisdiction. Keep the OpenAI model on one that supports Responses API strict JSON Schema. LangSmith is optional.
2. Apply Alembic migrations using the separate migration role. Revision `20261127_03` adds the RLS-protected one-use grant table and consume function; revision `20261128_04` adds its nullable registry-number binding and extends the consume function. Revision 04 preserves existing rows; new GB grants are rejected by FastAPI unless a candidate number is present. These migrations do not create roles or weaken existing policies:

   ```bash
   cd backend
   ../.venv/bin/python -m alembic upgrade head
   ```

3. Start FastAPI from `backend/` so `.env` is loaded:

   ```bash
   ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8011
   ```

4. Start the pinned local n8n process using `scripts/start_n8n.sh`; it reuses the existing `$HOME/.n8n` profile, checks port 5678, and applies all four execution retention restrictions. Import `n8n/workflow.json` through **Workflows → Import from File**, then activate it. CompanyScope's runner uses the production webhook path, never the manual `/webhook-test/` path. For remote n8n, use a private HTTPS-reachable FastAPI URL. Do not make FastAPI public without normal network and TLS controls.
5. Sign in through the authenticated CompanyScope client or `backend/scripts/run_tesco_e2e.py`. The runner verifies the fixed workspace through FastAPI, requests the user's explicit confirmation, then calls the authenticated grant endpoint with the user JWT and selected Companies House number `00445790`. FastAPI binds that identity into the opaque grant. It sends only `{"execution_token":"…"}` to n8n. The two-minute TTL begins at grant issue; run n8n promptly. Never copy the grant or a JWT into shell history, documentation, workflow settings or chat.
6. Review returned source URLs, findings, verification states, usage, snapshot/report identifiers, `human_review_required`, and `legal_reliance_permitted`. Use only an authenticated workspace session or approved database operator workflow to inspect persisted rows.

The `GB` adapter makes one Companies House search and one profile request only for a single exact-name match. `DE` makes one OpenRegister autocomplete request and accepts only one exact-name match. Ambiguous/no-match results fail closed. Tavily is called once with basic search and up to five results. OpenAI is called once. Retries are disabled to avoid duplicate quota use. Provider failures are returned as sanitized classifications. The n8n HTTP Request node treats non-success HTTP codes as failed executions.

An auth-only provider check (without company research) is available with `cd backend && ../.venv/bin/python scripts/diagnose_provider_auth.py`. It makes one Companies House profile request and one Tavily basic search capped at one result; Tavily may consume a credit. Run only after explicit approval. The previous research authentication defect was the Companies House search request omitting its Authorization header; both search and profile now use the server-side Basic credential and are covered by a regression test.

## Tesco execution investigations (27 Nov 2026)

The first attempt stopped before FastAPI research: its grant expired unconsumed, and the imported workflow's validator had no outgoing edge to the FastAPI HTTP node. With `responseMode: lastNode`, n8n returned the validator output, not a research result. The payload was not retained; the response shape was inferred from the saved graph. The corrected checked-in workflow and tests now require the HTTP edge.

The subsequent attempt reached FastAPI and consumed its grant. Supabase records show successful Companies House search/profile calls and Tavily search, followed by a failed OpenAI `structured_analysis` request (`provider_request_failed`). No company, research run, snapshot, source, finding, or report was persisted. The failed usage event was recorded with null token/cost fields. LangSmith contains a corresponding failed trace (`23e2b56e-c662-4848-8e97-cad5492dafd7`) with zero findings. The n8n runner reported HTTP 500; the prior backend usage event did not retain OpenAI's upstream HTTP status, so the underlying rejection reason cannot be established without another request. The runner's new classification records sanitized OpenAI status codes on future failures, and it can extract a safe code through common n8n error envelopes. The latest failed manual execution had an `execution_data` row despite the intended retention restrictions. The runner now rejects `/webhook-test/` and defaults to the production webhook. After the four retention flags were set on both the draft and published CompanyScope workflow records and the launcher verified its environment, a harmless production-webhook invalid-grant test returned HTTP 500 from n8n after FastAPI rejected the grant with HTTP 401. n8n soft-deleted the run, then its hard-prune removed the dummy marker from every `execution_data` row after the pruning interval. This behavior is verified after pruning; the execution payload can remain physically present in the local database until the prune job runs. Workflow and credential counts remained 245 and 9. No provider requests were made by the smoke test. Sanitized retention evidence is in `docs/evidence/n8n_retention_smoke_20261127.json`; prior provider-failure evidence remains in `docs/evidence/tesco_e2e_blocker_20261127.json` and `docs/evidence/tesco_e2e_openai_failure_20261127.json`.

The latest Tesco run completed all provider stages and produced a successful LangSmith trace with five findings, but n8n returned HTTP 500 and no research entities were committed. The runtime role's `UPDATE` privilege on `finding_sources` is intentionally absent; the persistence code had inserted each evidence relation and then updated its quote-hash locator, causing PostgreSQL SQLSTATE `42501` and a FastAPI persistence error (HTTP 503). The code now writes the locator on the initial INSERT, preserving least privilege. A synthetic rollback-only runtime-role replay confirms the complete persistence flush succeeds. See `docs/evidence/tesco_e2e_persistence_failure_20261127.json`. A full provider rerun has not yet been made after the fix.

The following Tesco run completed successfully without repeating it during profile recovery. Supabase shows one succeeded run, snapshot v1, report v1, four findings, six sources, and four provider-usage rows. LangSmith trace `19725e16-441d-42e4-9bfc-a681f672afd0` is succeeded with four findings. The saved company appeared in the frontend list, but opening its profile returned HTTP 500: profile Pydantic schemas lacked ORM attribute validation. Applying `from_attributes` to the shared profile-item base fixed retrieval; the authenticated workspace profile API now returns 200 and includes the report body. No provider call was made to diagnose or fix profile retrieval. See `docs/evidence/tesco_profile_retrieval_20261127.json`.

The registry candidate selector was tested in the browser, and hosted Alembic head `20261128_04` was subsequently read-only verified. The grant path preserves the selected UK registration number server-side without placing a JWT or company identity in n8n. Two Tesco PLC runs then completed and persisted. The first has trace `19725e16-441d-42e4-9bfc-a681f672afd0`; the second has trace `9c2fef9d-6bb0-4004-b11e-3eba1a21688d`, independently verified after the runner immediately reported trace verification false. The second record and distinction are in `docs/evidence/tesco_plc_20261128T075724Z.json`. This documentation records the existing runs; no additional research request was made.

## Reproducible validation

No provider calls are required for unit tests. From the repository root:

```bash
.venv/bin/python -m pytest backend/tests -q
.venv/bin/python -m ruff check backend/app backend/tests backend/migrations
```

Database integration tests require the explicitly isolated PostgreSQL test database and must never target the hosted production database. Local unit tests do not prove the new migration works on the hosted project. Do not claim a live execution, persisted result, provider cost, or LangSmith trace unless the corresponding real request and subsequent checks succeeded.

## Provider references

- [Companies House API authentication](https://developer.company-information.service.gov.uk/authentication/)
- [OpenRegister autocomplete company](https://docs.openregister.de/endpoint/autocomplete-company)
- [Tavily search API](https://docs.tavily.com/documentation/api-reference/endpoint/search)
- [OpenAI Responses API](https://platform.openai.com/docs/api-reference/responses/create)
- [OpenAI Structured Outputs](https://platform.openai.com/docs/guides/structured-outputs)
- [LangSmith](https://docs.langchain.com/langsmith)
