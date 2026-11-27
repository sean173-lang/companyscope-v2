# Round 1 Corporate Intelligence n8n Workflow

## What it does

`workflow.json` is an inactive n8n workflow that accepts a company name, a supported jurisdiction (`GB` or `DE`), an explicit confirmation to make external requests, a signed-in Supabase user access token, and an `X-Workspace-ID`. It validates the request shape and forwards it to the protected FastAPI route `POST /api/v1/research`.

n8n is the automation entry point only. It does not call registry, search, model, database, or LangSmith APIs directly. FastAPI verifies the JWT, checks active workspace membership, sets the transaction-local `companyscope.user_id` for RLS, invokes the configured server-side providers, and persists workspace-scoped records. The JWT subject and workspace selector are not treated as authorization until FastAPI validates them. No anonymous company-data endpoint is added.

The backend uses Companies House for `GB` and OpenRegister for `DE`, Tavily for public web evidence, and the OpenAI Responses API with strict structured output. The model receives a bounded set of registry facts and search excerpts as untrusted evidence. Claims are retained as `supported`, `conflicting`, `unverified`, or `inference`; a “supported” result requires an exact quote match in supplied evidence, and a “conflicting” result requires exact quotes from two distinct sources. This check validates quotation/source linkage; it does not independently prove the model's semantic interpretation of a contradiction. Human review remains mandatory.

## Data handling and security

- Configure provider keys only in the ignored `backend/.env`; never place them in n8n, the browser, workflow JSON, or a `VITE_` variable.
- Pass a user access token from an authenticated client. Do not use Supabase service-role tokens or database credentials as bearer tokens.
- Keep the workflow inactive until the FastAPI endpoint, Supabase JWT verification, workspace membership, RLS, and providers have been configured and tested.
- The workflow disables n8n success, error, manual, and progress execution-data saving. Treat the incoming JWT as a secret regardless of these settings; do not enable execution payload retention for this workflow.
- FastAPI requests only a small number of sources, disables redirects, uses bounded timeouts and no automatic retries, requests no Tavily answer/raw content, and sends excerpts to OpenAI with `store=false`.
- Source excerpts are used in memory for exact quote checking and then discarded. The application persists source URL/title/publisher/type/timestamps and a content hash, never the raw source text or quotation. The finding stores evidence relationships and quote hashes.
- Authorization headers, provider response bodies, provider secrets, and full prompt content are excluded from API results and normal request logs. API usage rows record provider, operation, latency, result, tokens and provider-reported usage where available. Cost is `null` unless a real cost value is available; this workflow does not guess a cost.
- LangSmith tracing is optional. When enabled, submitted traces contain a SHA-256 hash of the company name, jurisdiction, duration, status, and counts by verification state. Source text and provider credentials are not sent to LangSmith.
- Reports are explicitly preliminary. A qualified human must check source context, company identity, dates, conflicts, and conclusions before any legal reliance.

## Configure and run locally

1. Copy `backend/.env.example` to `backend/.env` if needed. Set the runtime database URL, Supabase project URL and JWT validation configuration, and only the provider secrets required for the jurisdiction you intend to test. Keep `COMPANYSCOPE_OPENAI_RESEARCH_MODEL` on a model that supports the Responses API strict JSON Schema format. Set `COMPANYSCOPE_LANGSMITH_API_KEY` only if tracing is intended.
2. Confirm migrations are current using the separate migration role:

   ```bash
   cd backend
   ../.venv/bin/python -m alembic upgrade head
   ```

3. Start FastAPI from `backend/` so its `.env` is loaded:

   ```bash
   ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

4. Start n8n in a separately managed local environment. Import `n8n/workflow.json` through **Workflows → Import from File**. This definition is inactive by default and expects FastAPI at `http://127.0.0.1:8000`. If n8n runs in a different container/host/network, edit only the HTTP Request node URL to the privately reachable FastAPI URL; use HTTPS for remote traffic. Do not make FastAPI public without its normal TLS, authentication, and network controls.
5. Create a valid signed-in Supabase user and ensure that user is an active member of the requested workspace. Call the n8n test webhook with that user's access token and workspace UUID. Example payload (replace values locally; never paste a real token into docs, shell history, or chat):

   ```json
   {
     "company_name": "REPLACE_WITH_PUBLIC_REGISTERED_COMPANY",
     "jurisdiction": "GB",
     "confirm_external_request": true
   }
   ```

   Send `Authorization: Bearer <user access token>` and `X-Workspace-ID: <workspace UUID>` headers. The explicit boolean is required because registry, Tavily, and OpenAI calls may consume quotas or incur charges.
6. Activate only after reviewing the imported nodes and verifying the endpoint. The production webhook URL is shown by n8n after activation. Review the returned `human_review_required` and `legal_reliance_permitted` fields and the source URLs; do not treat an AI finding as legal advice.

The `GB` registry adapter makes a Companies House company search and then one profile request only for an exact single-name match. The `DE` adapter makes one OpenRegister autocomplete request and accepts only a single exact-name match. Ambiguous/no-match results fail closed. Tavily is called once with basic search and a maximum of five results. The OpenAI Responses API is called once. Automatic retries are disabled to avoid duplicate quota use. FastAPI returns provider HTTP errors as sanitized classifications, never with the raw provider response body. The n8n HTTP Request node treats non-success HTTP status codes as failed executions rather than success-shaped results.

## Reproducible local validation

No provider requests are required for local tests. From the repository root:

```bash
.venv/bin/python -m pytest backend/tests/test_corporate_research.py backend/tests/test_integrations.py -q
.venv/bin/python -m ruff check backend/app backend/tests
```

For the full backend suite and database integration tests, follow `backend/README.md`; destructive/integration tests must use the explicitly isolated test database, never the hosted production project. To test a complete execution, make one deliberate authenticated request via n8n with `confirm_external_request: true`. Verify the resulting company, research run, snapshot, report, finding/source links, and usage records in the authenticated workspace. A trace is genuine only if `langsmith_trace_submitted` is true and the run is visible in the configured LangSmith project. No provider call, database execution, or LangSmith trace is claimed by this repository's local unit tests.

## Provider references

- [Companies House API authentication](https://developer.company-information.service.gov.uk/authentication/)
- [OpenRegister autocomplete company](https://docs.openregister.de/endpoint/autocomplete-company)
- [Tavily search API](https://docs.tavily.com/documentation/api-reference/endpoint/search)
- [OpenAI Responses API](https://platform.openai.com/docs/api-reference/responses/create)
- [OpenAI Structured Outputs](https://platform.openai.com/docs/guides/structured-outputs)
- [LangSmith](https://docs.langchain.com/langsmith)
