# CompanyScope 2.0

CompanyScope is a corporate intelligence platform for law firms. The React/TypeScript client calls the FastAPI service directly for authenticated company research; the separate Round 1 n8n POC uses a FastAPI-issued, single-use grant. PostgreSQL persistence, workspace RLS policies, repositories, and the authenticated Secure Integration Center are implemented. A read-only Alembic check on 28 November 2026 reported hosted Supabase revision `20261128_04` as head. The interface does not use fabricated company records or analytics metrics; research data is workspace-specific.

## Requirements

- Python 3.11 (the repository's existing `.venv` uses Python 3.11.17)
- Node.js 24 and npm
- No Docker requirement
- No provider API credentials are needed to start the application

## First-time setup

From the repository root, prepare environment files and install dependencies:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
cd backend
../.venv/bin/python -m pip install -e '.[dev]'
cd ../frontend
npm install
```

Leave provider credentials blank until you choose to configure a service. Never add provider credentials to `frontend/.env`; `VITE_` variables are public to every browser user. The Supabase anon/publishable key used for browser sign-in is public by design and does not receive CompanyScope table access.

The database URLs are intentionally blank in the example, so a fresh local API starts without PostgreSQL and reports `Not configured`. For the hosted database, configure separate runtime and migration DSNs in ignored `backend/.env` as described in [docs/supabase_setup.md](docs/supabase_setup.md). The default TLS mode is `verify-full`; for hosted Supabase, set the downloaded CA path. Never put database credentials in frontend configuration.

## Start the applications

Open two terminals at the repository root.

Terminal 1, backend:

```bash
cd backend
../.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8011
```

Terminal 2, frontend:

```bash
cd frontend
npm run dev -- --host 127.0.0.1
```

Open the Vite URL printed by npm (normally `http://127.0.0.1:5173`). The client polls `http://127.0.0.1:8011/api/v1/health` every 30 seconds and shows live connecting, connected, unavailable, and retry states. API docs are at `http://127.0.0.1:8011/docs`.

For authenticated integrations, configure the public Supabase URL and publishable/anon key in the ignored `frontend/.env` using `frontend/.env.example` as the template. Keep provider credentials and JWT verification settings only in ignored `backend/.env`. Apply reviewed schema updates from `backend/` with `../.venv/bin/python -m alembic upgrade head`. See [Secure Integration Center setup](docs/integration_center.md). Connection checks require an authenticated workspace and explicit confirmation; this implementation does not run any provider checks automatically.

The system status card also displays the health response's database state (`Not configured`, `Connected`, or `Unavailable`). `Connected` requires both database reachability and a runtime role without superuser, RLS bypass, privileged membership, or table ownership. A configured but unreachable or unsafe-role database does not prevent the API server from starting.

## Verification commands

```bash
cd backend
../.venv/bin/python -m pytest
../.venv/bin/python -m ruff check app migrations tests scripts
cd ../frontend
npm run typecheck
npm run build
```

The opt-in PostgreSQL tests and cleanup-safe synthetic smoke procedure are documented in [docs/postgres_integration_testing.md](docs/postgres_integration_testing.md). They require a dedicated local PostgreSQL database ending in `_test`; the suite never applies migrations automatically and no live PostgreSQL integration is claimed.

## Repository layout

```text
AGENTS.md       Architecture, coding, security, and testing rules
backend/        FastAPI service and Python project configuration
compliance/     Security, privacy, and compliance decisions
cost_estimation/ Cost and usage planning
dashboard/      Product dashboard artifacts
data/           Data contracts and fixtures (no secrets or production data)
database/       Database migrations and schema notes
docs/           Architecture and product roadmap
feedback/       Product feedback artifacts
frontend/       React, TypeScript, and Vite application
langsmith/      Observability and evaluation artifacts
mvp/            MVP planning artifacts
n8n/            Automation workflow artifacts
poc/            Proof of concept artifacts
presentation/   Presentation materials
research/       Research notes and source inventories
scripts/        Local developer scripts
```

See [docs/architecture.md](docs/architecture.md), [docs/product_roadmap.md](docs/product_roadmap.md), and [AGENTS.md](AGENTS.md) for project guidance.

Database schema, migration, role, and hosted Supabase guidance is in [docs/database_schema.md](docs/database_schema.md) and [docs/supabase_setup.md](docs/supabase_setup.md). The one-off local seed script is restricted to a local host; the repeatable smoke script additionally requires an explicit opt-in and a `_test` database. Neither script creates real company data.

## Round 1 research and dataset

The Round 1 research, opportunities/risks, and evaluated use cases are in [`research/`](research/). The public Companies House corporate-register statistics, their provenance/licensing, seven-metric data dictionary, and reproducible extraction/validation scripts are documented in [`data/`](data/README.md). They are aggregate register observations and do not establish law-firm demand or CompanyScope performance.

The seven-metric Companies House Tableau dashboard, calculations and owner-reported manual rendering/filter tests are in [`dashboard/dashboard_documentation.md`](dashboard/dashboard_documentation.md). Tableau was explicitly approved by instructor Tejal as the Power BI alternative.

## Round 1 submission files

- Designated executive pitch: [`presentation/CompanyScope_Round1_Executive_Pitch.pptx`](presentation/CompanyScope_Round1_Executive_Pitch.pptx) and [`presentation/CompanyScope_Round1_Executive_Pitch.pdf`](presentation/CompanyScope_Round1_Executive_Pitch.pdf). The PPTX contains seven corporate-register slides. The supplied PDF opens as six pages and contains the obsolete legal-aid analysis; it is not a consistent submission copy. It has been preserved byte-for-byte and needs a corrected seven-page PDF from the approved PPTX.
- Tableau dashboard: [`dashboard/companyscope_corporate_register_intelligence.twbx`](dashboard/companyscope_corporate_register_intelligence.twbx). The owner reports that all seven charts render, all ten financial years are displayed, the year filter works, and latest-year KPI figures are visible. Instructor Tejal approved Tableau as the Power BI alternative.
- Cost and schedule proposal: [`cost_estimation/cost_analysis.md`](cost_estimation/cost_analysis.md) and [`cost_estimation/timeline_estimate.md`](cost_estimation/timeline_estimate.md): POC closeout €3,250 / 1–2 weeks; supervised pilot €9,750 / 3–4 weeks; limited production deployment €19,500 / 6–8 weeks. Total: €32,500 / 10–14 weeks, conditional on phase gates.
- Final requirements and limitations: [`docs/round1_delivery_audit.md`](docs/round1_delivery_audit.md).
