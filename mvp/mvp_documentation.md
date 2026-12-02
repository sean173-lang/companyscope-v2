# CompanyScope working MVP

## What it demonstrates

CompanyScope is a React/TypeScript application backed by FastAPI and workspace-scoped PostgreSQL/Supabase persistence. An authenticated user selects the exact Companies House entity, explicitly confirms research, reviews a saved report and its registry/web evidence, and can inspect governance, filings, risk, history and Ask CompanyScope. This is a working bootcamp MVP; it is not a validated commercial deployment or legal advice. Evidence must be checked by a human.

## Relationship to the Round 1 n8n POC

The original n8n POC is preserved unchanged. It demonstrates a separate, one-use authorization path that forwards an opaque capability to a FastAPI execution endpoint. The actual React app instead calls `POST /api/v1/research/stream` directly with the authenticated user/workspace context and explicit confirmation. Both paths reach the backend research service, but n8n does not orchestrate the app's normal research workflow, and no LangGraph orchestration is implemented.

Instructor approval: Tejal confirmed that this React/FastAPI architecture is acceptable for the MVP as long as it demonstrates the required functionality and connects to the research engine. The architecture therefore has no outstanding compliance blocker; the direct application workflow remains distinct from the original n8n POC.

Implementation references: [`company.ts`](../frontend/src/lib/company.ts), [`research.py`](../backend/app/api/research.py), and the unchanged [`n8n workflow`](../n8n/workflow.json).

## Local installation and configuration

### Requirements

- Python 3.11 (the repository virtual environment is `.venv`)
- Node.js 24 and npm
- A configured Supabase project for authenticated application use and persistence
- No Docker or n8n instance is required to run the direct React/FastAPI MVP

### Configure

From the repository root:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Set backend runtime database and Supabase JWT verification values in `backend/.env`; set the Supabase project URL and publishable/anon key plus API base URL in `frontend/.env`. Configure Companies House, Tavily and OpenAI credentials in the backend file to run live UK research. LangSmith is optional. Do not put provider keys, database URLs or service-role credentials in frontend variables. Follow [`Supabase setup`](../docs/supabase_setup.md) for a provisioned project and schema. The examples contain placeholders and do not provide a hosted database.

### Install local packages

```bash
cd backend
../.venv/bin/python -m pip install -e '.[dev]'
cd ../frontend
npm install
```

These commands use the repository's existing environment and lockfile; dependency installation is setup only and is not required for an already provisioned checkout.

### Run

Terminal 1:

```bash
cd backend
../.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8011
```

Terminal 2:

```bash
cd frontend
npm run dev -- --host 127.0.0.1
```

Open the Vite URL printed in the terminal (normally `http://127.0.0.1:5173`). API health and interactive API documentation are at `http://127.0.0.1:8011/api/v1/health` and `http://127.0.0.1:8011/docs`. Sign-in requires the configured Supabase project. Live research additionally requires provider credentials and an explicit authorized confirmation in the UI. The n8n service is not part of this app startup sequence.

## Evidence and limits

Two saved Tesco PLC research runs and their available sanitized metadata are documented in [`evidence`](../docs/evidence/) and [`LangSmith evidence`](../langsmith/README.md). These examples do not establish general model accuracy, semantic entailment, time savings or customer value. Coverage may be incomplete or unavailable. A missing PSC or insolvency result is not proof of absence/financial health, a registered charge is not proof of unpaid debt, and quote matching alone is not proof that a claim is supported. Confirm identity, dates, source relevance and material conclusions independently.
