# Round 1 delivery audit

**Audit date:** 28 November 2026

**Scope:** Round 1 business, data, BI, POC, and pitch deliverables. This audit distinguishes committed artifacts, recorded historical executions, and outstanding approval or live verification gates.

## Deliverable status

| Requirement | Artifact / evidence | Status |
| --- | --- | --- |
| Legal-sector context and problem research | [`research/sector_problem_research.md`](../research/sector_problem_research.md) | Complete. Uses linked SRA, Companies House, Thomson Reuters, and Ironhack sources; business pain is explicitly framed as a hypothesis. |
| Relevant real public dataset and preparation | [`data/`](../data/), source and prepared CSVs, reproducible scripts under `scripts/` | Complete. Ministry of Justice legal-aid data; provenance, license, data dictionary, validation and preparation steps documented. The source is contextual sector evidence, not a corporate registry or a representative sample of all law firms. |
| Opportunities and risks | [`research/opportunities_risks.md`](../research/opportunities_risks.md) | Complete. |
| Three evaluated use cases and primary POC recommendation | [`research/use_cases.md`](../research/use_cases.md) | Complete. Corporate intelligence/evidence-backed research is recommended as the primary POC; change monitoring and conflict verification are also evaluated. |
| Executive BI dashboard and seven metrics | [`dashboard/dashboard_documentation.md`](../dashboard/dashboard_documentation.md), [`dashboard/companyscope_legal_aid_intelligence_final.twbx`](../dashboard/companyscope_legal_aid_intelligence_final.twbx) | Workbook manually opened in Tableau Public; all seven metrics rendered and the Financial Year filter was manually tested. KPI values and source calculations are documented and validated against CSVs. Tableau-as-Power-BI-alternative instructor approval is **pending**. |
| Cost and timeline estimates | [`cost_estimation/cost_analysis.md`](../cost_estimation/cost_analysis.md), [`cost_estimation/timeline_estimate.md`](../cost_estimation/timeline_estimate.md) | Complete as estimates with assumptions and pricing references; not measured CompanyScope spend or measured delivery time. |
| 5–7 minute executive pitch, notes, PDF | [`presentation/round1/`](../presentation/round1/) | Files present: 13-slide PPTX and 13-page PDF. The PPTX package passed ZIP integrity inspection and contains a notes slide for each slide. Contents are based on repository evidence and preserve limitations. |
| Working Round 1 research POC and sanitized evidence | [`n8n/workflow.json`](../n8n/workflow.json), [`n8n/workflow_documentation.md`](../n8n/workflow_documentation.md), [first run evidence](evidence/tesco_profile_retrieval_20261127.json), [second run evidence](evidence/tesco_plc_20261128T075724Z.json) | Two genuine Tesco PLC research runs are persisted. The first has snapshot v1, report v1, four findings, six sources and trace `19725e16-441d-42e4-9bfc-a681f672afd0`. The second has snapshot v1, report v2, five findings, six sources and later independently verified trace `9c2fef9d-6bb0-4004-b11e-3eba1a21688d`. Its immediate trace verification failed; the later successful check is explicitly distinguished in evidence. |

## Current selected-entity orchestration

The browser-tested candidate selector passes the exact selected `company_number` to the authenticated FastAPI grant endpoint. The API rejects a new UK grant if the number is absent, stores it alongside the hashed, short-lived capability, and passes it into the exact Companies House profile lookup after the capability is consumed. The n8n export receives only `execution_token`; neither the Supabase JWT nor the company identity is present in its saved payload. Tests cover grant storage, selected-number forwarding, name-only UK denial, and token-only n8n forwarding.

The hosted project was read-only checked at Alembic head `20261128_04`. The UK candidate-bound research path completed twice; both runs persisted, and the second was later correlated with the trace recorded in its sanitized evidence. No schema or workflow change is required for this submission polish.

## Reproducible E2E execution

The reusable runner accepts a company name or Companies House registration number, displays registry candidates and requires explicit entity selection. It requires `RUN RESEARCH <registration-number>` before issuing a grant. The runner signs in interactively, keeps the access token in memory and sends only the single-use capability to the production n8n webhook. With FastAPI on port 8011 and the existing workflow active, start it from the repository root using `.venv/bin/python backend/scripts/run_tesco_e2e.py`. A confirmed execution uses Companies House, Tavily (one basic search, possibly one credit) and OpenAI; do not confirm unless that usage is approved. The saved evidence excludes report prose, raw source content, credentials and tokens.

## Validation performed for this audit

- Reviewed sanitized persistence evidence for both genuine Tesco PLC runs and the independent LangSmith verification for the second trace.
- The hosted migration head was read-only checked at `20261128_04`; this documentation polish did not query or modify the live database.
- Verified PPTX archive integrity, 13 slides, and 13 notes slides; verified the paired PDF is 13 pages.
- Backend suite: 131 passed, 10 skipped (isolated PostgreSQL integration tests); Ruff clean. Frontend TypeScript typecheck and production build passed.
- No paid provider requests, remote migration, or live database writes were part of this polish.

## Remaining submission blockers and limitations

1. **Instructor approval:** Tableau is not yet approved as the Power BI alternative.
2. **Submission review:** the final presentation and supporting research should be checked against the instructor's current rubric; this internal audit does not claim instructor feedback.
3. **Tenant-isolation acceptance:** the 10 PostgreSQL persistence and security integration tests remain skipped unless an explicitly isolated test database is configured. Do not represent full isolation testing as passed.
4. **Tableau cosmetic limitations:** the last trend spans both columns, KPI/comparison callouts are fixed references that do not update with the year filter, and native filter/cards are less polished than the app. Full limitations are documented with the workbook.
5. **Evaluation boundary:** the legal-aid dataset does not validate the 50–250 employee target segment, CompanyScope demand, ROI, time savings, research accuracy, or all-law-firm market trends. Human review remains mandatory for legal reliance.
