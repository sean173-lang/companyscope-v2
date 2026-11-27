# CompanyScope 2.0

CompanyScope is a corporate intelligence platform foundation for law firms. Phase 1 provides a React/TypeScript client, a FastAPI service, local configuration examples, and architecture guidance. The dashboard does not contain company or analytics sample data.

## Requirements

- Python 3.11 (the repository's existing `.venv` uses Python 3.11.17)
- Node.js 24 and npm
- No Docker requirement
- No external API credentials are needed to start the current application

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

All provider values in `backend/.env` are placeholders. Leave them unchanged for this foundation. Do not add provider credentials to `frontend/.env`; frontend variables are public to every browser user.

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

## Verification commands

```bash
cd backend
../.venv/bin/python -m pytest
cd ../frontend
npm run typecheck
npm run build
```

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
