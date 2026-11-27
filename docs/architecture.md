# Initial architecture

## Application boundaries

- `frontend/` is a Vite single-page application. It owns presentation and calls the backend through a typed HTTP boundary.
- `backend/` is a FastAPI service. It owns authorization checks, orchestration, persistence, provider calls, and audit-friendly domain operations.
- PostgreSQL is the system of record. Supabase may provide managed PostgreSQL and authentication, but database access and row-level authorization must be designed explicitly before introducing tenant data.
- n8n workflows are automation clients of the API; they do not bypass application authorization or write directly to core tables.
- OpenAI and external research providers are accessed server-side. Credentials are never sent to the browser.

## Initial request path

```text
Browser (React) -> FastAPI -> domain/services -> PostgreSQL / external providers
                                      -> LangSmith instrumentation
n8n -------------------------------> FastAPI
```

## Security and data handling principles

1. Treat workspace and company research as confidential. Enforce workspace scoping in every data access path.
2. Keep secrets in environment or managed secret storage; commit only `.env.example` placeholders.
3. Validate inputs and outputs at service boundaries with Pydantic models and TypeScript types.
4. Record provenance for sourced facts and generated claims. Do not present generated content without its supporting evidence and freshness metadata.
5. Separate provider adapters from domain logic so provider changes, retries, rate limits, and cost accounting remain manageable.
6. Avoid logging credentials, full sensitive documents, or unnecessary personal data.

## Initial service layout

`backend/app/` separates API routes, settings, and application composition. Domain modules and persistence adapters should be introduced as the corresponding product capabilities are implemented. Keep route handlers thin and put business rules in services.

## Planned foundations

The next architecture decisions include the identity/session model, tenant and role model, schema/migration strategy, evidence and snapshot versioning, event delivery for research progress, retention policy, and provider-specific cost attribution. These need validation before production data is introduced.
