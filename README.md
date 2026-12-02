# CompanyScope 2.0

CompanyScope is a corporate-intelligence research tool for commercial law firms. Its initial bootcamp use case is a **preliminary public-source company review before an acquisition or significant commercial transaction**. The target segment—UK commercial law firms with 50–250 employees—is a project hypothesis, not a validated customer market. Germany is a possible future expansion, not the validated MVP market.

## The problem and proposed value

A first-pass company review can require a lawyer or researcher to move among company-register pages, filing records, governance information and external sources while confirming that each item belongs to the right legal entity. CompanyScope's value hypothesis is to bring a dated company profile, relevant corporate records and linked evidence into one workspace, making it easier to inspect what was found, where it came from and what remains uncertain.

One founder-reported Greggs PLC comparison (n=1, 2 December 2026) recorded 30 minutes manual research, 24 seconds automated CompanyScope research, 3 minutes human review and a 3.4-minute assisted total: 26.6 minutes saved (88.67%) for that task. A separate user-inspected LangSmith trace corroborates Greggs identity and records 19.194724 seconds of backend duration; the exact relationship to the timed 24-second end-to-end execution is unverified. The user's review found no incorrect or missing information, but this was not independently adjudicated and has no fact-opportunity denominator; it is not an accuracy score. Familiarity bias is possible, and the result does not establish typical savings, guaranteed outcomes, customer adoption or commercial ROI. An illustrative 100 checks/month at €50/hour gives €26,600 potential annual gross labor value before costs; net ROI is modeled separately. See the [benchmark method and limitations](benchmark/round2_business_value_methodology.md).

## What the current application does

- Authenticated React/TypeScript client and FastAPI backend, with PostgreSQL/Supabase persistence and workspace authorization.
- Exact Companies House company selection and UK corporate research using Companies House data and public web search.
- Saved company profiles, reports, versioned snapshots and corporate change history.
- Progressive company-profile views for Overview, Governance, Filings, Risk, Relationships, Evidence and History.
- Evidence tab, citations and source inspection for claims, links, freshness, coverage and limitations.
- Ask CompanyScope question answering over selected company's retained records (present in the current working tree; Q&A history is session-only).
- Preserved Round 1 n8n POC that demonstrates a separate short-lived, one-use authorization path into FastAPI. The browser MVP calls FastAPI directly; n8n does not orchestrate normal app research. The instructor confirmed the React/FastAPI MVP architecture is acceptable when it demonstrates the required functionality and connects to the research engine.
- SNAKE, ESQ. — The Billable Hour, and the existing Obsidian-styled interface.

## Limitations and human review

The application supports preliminary research and review preparation. It does not provide legal advice, financial or solvency conclusions, definitive beneficial-ownership analysis, a credit score or an automated decision. Registry coverage can be incomplete; source URLs can be unavailable; web evidence can be stale or refer to another company. Exact quote matching establishes quote presence, not factual truth or semantic entailment. Users must confirm company identity, source relevance, dates, coverage, contradictions and all material conclusions before relying on a report.

The repository includes two successful saved Tesco PLC research records and verified LangSmith trace evidence, earlier failed execution records, offline synthetic evaluation, and one founder-reported matched Greggs PLC time comparison. It does not include an independently validated semantic accuracy study, customer interview findings, reconciled API invoices or a law-firm pilot. See [Round 2 package index](docs/round2_package_index.md).

## POC and MVP evidence

- POC workflow and security boundary: [`n8n/workflow.json`](n8n/workflow.json) and [`n8n/workflow_documentation.md`](n8n/workflow_documentation.md).
- Concise n8n POC description: [`mvp/poc_documentation.md`](mvp/poc_documentation.md).
- MVP installation, configuration and execution: [`mvp/mvp_documentation.md`](mvp/mvp_documentation.md).
- Use case and strategy: [`mvp/use_case_definition.md`](mvp/use_case_definition.md), [`mvp/strategic_plan.md`](mvp/strategic_plan.md).
- Saved, sanitized research evidence: [`docs/evidence/`](docs/evidence/).
- Offline deterministic evaluation: [`backend/evaluation/BASELINE.md`](backend/evaluation/BASELINE.md).

## Run locally

### Requirements

- Python 3.11 (the repository `.venv` uses Python 3.11.17)
- Node.js 24 and npm
- Docker is not required
- Provider credentials are not required to start the API, but configured credentials and authorized research are required for live external research

### Setup

From the repository root:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
cd backend
../.venv/bin/python -m pip install -e '.[dev]'
cd ../frontend
npm install
```

Keep provider secrets and database credentials in ignored `backend/.env`, never in frontend `VITE_` variables. Supabase publishable/anon keys are public client configuration and do not receive CompanyScope database access. Database URLs in the example are blank; hosted Supabase setup requires separate restricted runtime and migration credentials. See [`docs/supabase_setup.md`](docs/supabase_setup.md) and [`docs/integration_center.md`](docs/integration_center.md).

### Start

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

Open the Vite URL printed by npm, normally `http://127.0.0.1:5173`. FastAPI health and API documentation are available at `http://127.0.0.1:8011/api/v1/health` and `http://127.0.0.1:8011/docs`.

### Verification

```bash
cd backend
../.venv/bin/python -m pytest
../.venv/bin/python -m ruff check app migrations tests scripts
cd ../frontend
npm run typecheck
npm run build
```

Opt-in PostgreSQL tests require a dedicated isolated database ending in `_test`; they never apply migrations automatically. See [`docs/postgres_integration_testing.md`](docs/postgres_integration_testing.md). The offline corporate research evaluation is:

```bash
cd backend
PYTHONPATH=. ../.venv/bin/python scripts/evaluate_corporate_research_baseline.py
```

It uses synthetic fixtures and makes no provider calls.

## Repository map

| Path | Contents |
| --- | --- |
| `backend/` | FastAPI API, services, provider adapters, SQLAlchemy models, migrations, tests and synthetic evaluation. |
| `frontend/` | React, TypeScript, Vite client and frontend tests. |
| `n8n/` | Round 1 POC workflow and run documentation. |
| `docs/evidence/` | Sanitized, saved run, trace and diagnostic metadata; no credentials or raw web excerpts. |
| `langsmith/` | Trace index, synthetic evaluation cases and usage/cost notes. |
| `benchmark/` | Matched research checklists, method, user-reported Greggs results and reusable task-level template. |
| `dashboard/` | Preserved aggregate Round 1 workbook plus packaged Round 2 CompanyScope performance dashboard, datasets and metric documentation. |
| `mvp/` | Use case, POC/MVP, and staged pilot strategy. |
| `compliance/` | Preliminary risk, EU AI Act and GDPR/DPIA-screening documents. |
| `cost_estimation/` | Existing planning cost/schedule estimates and editable Round 2 ROI scenarios. |
| `research/`, `data/` | Round 1 market/use-case notes and official aggregate Companies House dataset. |
| `presentation/`, `feedback/` | Preserved Round 1 submission, final independently redesigned Round 2 presentation, approved MVP screen recording, demo sequence and decision file. |
| `scripts/` | Dataset preparation, local test utilities and other project scripts. |

The Round 1 Tableau workbook focuses on general UK register statistics. The separate Round 2 product-performance dashboard is [`dashboard/companyscope_round2_performance.twbx`](dashboard/companyscope_round2_performance.twbx); it was opened and visually approved in Tableau Desktop, with minor text wrapping possible at reduced display sizes. The final Round 2 executive presentation is [`presentation/CompanyScope_Round2_Executive_Presentation.pptx`](presentation/CompanyScope_Round2_Executive_Presentation.pptx). It was independently redesigned; [`scripts/presentation/build_round2_presentation.py`](scripts/presentation/build_round2_presentation.py) does **not** reproduce this final version. The approved [`2-minute 57-second MVP recording`](presentation/CompanyScope_MVP_Demo.mp4) is an authentic application screen recording with AI-generated British English narration. Both final artifacts were committed and pushed in `ab6e8e0`. Round 1 submitted files are preserved. The known mismatch between the designated Round 1 PowerPoint and PDF is recorded in [`docs/round1_delivery_audit.md`](docs/round1_delivery_audit.md).

## Round 2 package

Start at [`docs/round2_package_index.md`](docs/round2_package_index.md) for the clarified submission map. The combined [`ROI and risk assessment`](cost_estimation/roi_risk_assessment.md), [`EU AI Act assessment`](compliance/eu_ai_act_compliance.md), [`GDPR documentation`](compliance/gdpr_documentation.md) and [`strategic plan`](mvp/strategic_plan.md) use the existing analysis. The requirement-by-requirement status and remaining manual actions are in [`docs/round2_submission_readiness.md`](docs/round2_submission_readiness.md). Assessments are preliminary, not legal opinions or certification. The approved MVP recording and user-verified Tableau workbook are present; the live three-minute demonstration remains a presenter activity.
