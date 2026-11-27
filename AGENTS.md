# CompanyScope engineering guide

## Architecture

- Keep the React/TypeScript client in `frontend/` and the FastAPI service in `backend/`.
- The browser calls the versioned API through `VITE_API_BASE_URL`; provider APIs and credentials stay in backend adapters.
- Keep HTTP route handlers small. Put business rules in services and keep persistence behind repository or service boundaries.
- PostgreSQL is the system of record. Apply tenant/workspace authorization to every data access before returning company or research data.
- Preserve source provenance and freshness metadata for research claims. Never invent company records, signals, evidence, or analytics.
- Keep integrations optional until configured. Local development must not require Docker or provisioned external services.

## Coding conventions

- Python: Python 3.11+, type annotations, Pydantic at request/configuration boundaries, Ruff formatting/lint conventions, and small focused modules.
- Frontend: strict TypeScript, functional React components, semantic HTML, Lucide icons, and shared design tokens in `src/styles.css`.
- Use Motion for restrained transitions. Honor `prefers-reduced-motion` both in Motion props and CSS.
- Prefer explicit names and readable code. Avoid hard-coded runtime status, fabricated product data, and credentials in source.
- Keep `.env.example` values as safe placeholders and update documentation when configuration or startup commands change.

## Security requirements

- Never commit secrets, private keys, service-role keys, real client research, or production data.
- Provider credentials (OpenAI, OpenRegister, Companies House, Tavily, LangSmith, n8n) are backend-only. Do not prefix them with `VITE_` or return them through API responses.
- Use explicit CORS origins; do not use `*` with credentialed requests.
- Validate input and return safe errors without stack traces, provider payloads, credentials, or sensitive document contents.
- Scope all persisted data by authenticated workspace and enforce authorization server-side; frontend visibility is not authorization.
- Do not log tokens, credentials, full research documents, or unnecessary personal data. Use request IDs to correlate safe operational logs.

## Testing and verification

- Add or update pytest coverage for backend behavior and use the existing frontend typecheck/build scripts for frontend changes.
- Before a commit, run backend tests, frontend type checking, and a production build when dependencies are available.
- For API/client changes, verify the running frontend can reach the running backend and report the observed result.
- Do not skip failing checks silently. Report failures and external-service limitations clearly.
- Do not add tests unrelated to the change or introduce test dependencies globally; use the repository `.venv` and local npm dependencies.
