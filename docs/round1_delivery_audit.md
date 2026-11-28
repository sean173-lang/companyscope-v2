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
| Working Round 1 research POC and sanitized evidence | [`n8n/workflow.json`](../n8n/workflow.json), [`n8n/workflow_documentation.md`](../n8n/workflow_documentation.md), [`docs/evidence/tesco_profile_retrieval_20261127.json`](evidence/tesco_profile_retrieval_20261127.json) | A genuine earlier Tesco PLC run is recorded: company `00445790`, 1 succeeded run, snapshot v1, report v1, 4 findings, 6 sources, 4 provider-usage rows, and successful LangSmith trace `19725e16-441d-42e4-9bfc-a681f672afd0`. Evidence contains no report body or credentials. This historical trace predates registration-number grant binding. |

## Current selected-entity orchestration

The browser-tested candidate selector passes the exact selected `company_number` to the authenticated FastAPI grant endpoint. The API rejects a new UK grant if the number is absent, stores it alongside the hashed, short-lived capability, and passes it into the exact Companies House profile lookup after the capability is consumed. The n8n export receives only `execution_token`; neither the Supabase JWT nor the company identity is present in its saved payload. Tests cover grant storage, selected-number forwarding, name-only UK denial, and token-only n8n forwarding.

Alembic revision `20261128_04` adds the nullable grant field and updates the atomic consume function without deleting or rewriting existing records. It has **not** been applied to Supabase in this work. The live n8n workflow has not been re-imported or tested with this updated grant schema. No new LangSmith trace or live candidate-bound research result is claimed.

## E2E verification sequence

Apply the reviewed migration using the configured migration role after a backup/checkpoint according to the existing Supabase procedure:

```bash
cd /Users/seanl/Projects/companyscope-capstone/backend
../.venv/bin/python -m alembic upgrade head
../.venv/bin/python -m alembic current
```

Then import/activate the updated `n8n/workflow.json` in the existing local profile, confirm FastAPI is on port 8011 and the production webhook is active, and run from the repository root:

```bash
.venv/bin/python backend/scripts/run_tesco_e2e.py
```

The runner obtains Supabase sign-in interactively, hides the application password, asks for the exact phrase `RUN TESCO PLC RESEARCH` before issuing the grant, and sends only the capability to the production webhook. A successful run writes sanitized evidence under `docs/evidence/` and verifies persisted entities and usage; a trace is reported only after LangSmith read-back. **The run makes one Tavily search and can consume one credit. Obtain explicit approval before answering the confirmation prompt.** Do not use the manual/test webhook.

## Validation performed for this audit

- Inspected the latest registry-selector implementation, grant issue/consume path, Alembic chain, n8n export and E2E runner.
- Confirmed historical persisted Tesco evidence and trace identifiers from the sanitized evidence file; this is not a fresh database or LangSmith query in this audit.
- Verified PPTX archive integrity, 13 slides, and 13 notes slides; verified the paired PDF is 13 pages.
- Local automated test and lint/build outcomes are reported with the implementation commit; no paid provider requests, remote migration, or live database writes were part of this audit.

## Remaining submission blockers and limitations

1. **Instructor approval:** Tableau is not yet approved as the Power BI alternative.
2. **Candidate-bound live E2E:** apply revision `20261128_04`, re-import the export, then perform the explicitly approved Tesco run. It requires one Tavily search and will produce the first trace that exercises the new selected-number grant binding.
3. **Submission review:** the final presentation and all supporting research should be reviewed by the student against the instructor's current rubric; this audit is an internal checklist and does not claim instructor feedback.
4. **Tableau cosmetic limitations:** the last trend spans both columns, KPI/comparison callouts are fixed references that do not update with the year filter, and the native filter/cards are less polished than the app. Full limitations are documented with the workbook.
5. **Evaluation boundary:** the legal-aid dataset does not validate the 50–250 employee target segment, CompanyScope demand, ROI, time savings, research accuracy, or all-law-firm market trends. Human review remains mandatory for legal reliance.
