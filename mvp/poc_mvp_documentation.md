# Existing POC and MVP

## Executive summary

CompanyScope has two related artifacts with separate execution paths. The **Round 1 n8n POC** demonstrates that an authenticated user can authorize a one-time research execution that n8n forwards to FastAPI. The **CompanyScope MVP** is the React/TypeScript and FastAPI application that performs research directly and persists workspace-scoped profiles. The browser MVP is not orchestrated by n8n; neither artifact uses LangGraph.

## Round 1 n8n POC

**Purpose:** show a low-code orchestration path while keeping authentication, provider credentials and database access in the backend.

**Workflow:** a signed-in user confirms the company and external research; FastAPI validates the user/workspace and issues a short-lived, one-use capability bound to that research. n8n receives only the capability and calls the authenticated FastAPI execution route. FastAPI then performs the permitted provider work and persistence. n8n does not receive the Supabase JWT, workspace/company authorization authority, provider keys or database credentials.

**Repository evidence:** [`n8n/workflow.json`](../n8n/workflow.json), [`n8n/workflow_documentation.md`](../n8n/workflow_documentation.md), and the saved attempt/retention records under [`docs/evidence/`](../docs/evidence/). The flow's success and failure cases are documented. Two Tesco research runs were persisted successfully; earlier attempts exposed and led to fixes for workflow routing, provider failure reporting, least-privilege persistence and profile serialization. Retention testing also found that n8n execution payloads could remain present until the hard-prune interval.

**Limitations:** the workflow is a technical POC, not a supported production deployment or service-level commitment. Its imported/local operational setup and execution-retention behavior need deliberate control. A successful provider/trace stage did not always mean the full report persisted. The saved evidence does not contain raw provider content or full LangSmith trace payloads.

## CompanyScope MVP

**User workflow:** sign in; select the exact UK Companies House candidate; confirm research; wait for the direct application research flow; inspect the saved company profile and report; review Overview, Governance, Filings, Risk, Evidence and History; open relevant official/external sources; then use Ask CompanyScope to query retrieved workspace/company knowledge.

**Implemented capabilities evidenced in the repository:**

- React and TypeScript client; FastAPI service; PostgreSQL/Supabase persistence and workspace isolation.
- Exact company candidate selection and registry-backed company identity.
- Companies House profile and bounded governance, filing, charges and insolvency retrieval; Tavily public search; one structured OpenAI analysis call in the existing research workflow.
- Versioned corporate snapshots, historical reports, change records, source metadata and evidence-linked findings.
- Progressive-disclosure company profile tabs, evidence citations and a claim/source inspector.
- Ask CompanyScope grounded in authorized saved records; session conversation state; no registry/Tavily requests from the question endpoint.
- Snake, Esq. and other product features are preserved in the application; they are not material to the due-diligence benchmark.

**Observed saved research evidence:**

| Run | Persisted result | Recorded AI usage | Trace evidence |
| --- | --- | --- | --- |
| Tesco PLC, 27 Nov 2026 | Snapshot v1, report v1, 4 findings, 6 sources | Detailed token/latency values were not retained in the sanitized saved profile record | Succeeded trace `19725e16-441d-42e4-9bfc-a681f672afd0` |
| Tesco PLC, 28 Nov 2026 | Snapshot v1, report v2, 5 findings, 6 sources, 3 finding-source links | OpenAI: 2,109 input tokens, 693 output tokens, 11,697 ms; CH 185 ms; Tavily 1,114 ms | Trace `9c2fef9d-6bb0-4004-b11e-3eba1a21688d` later independently verified as succeeded; initial immediate read-back failed to return a verified ID |

Earlier saved evidence records two incomplete Tesco attempts: one failed at structured analysis after registry and Tavily calls; another completed provider analysis but failed persistence due to a least-privilege `finding_sources` update. These are useful engineering evidence, not successful user outcomes. See [`langsmith/trace_evidence.csv`](../langsmith/trace_evidence.csv) and [`docs/evidence/`](../docs/evidence/).

## Human review and safe-use boundary

The output is preliminary. The user must confirm the legal entity, date, source identity, relevance, completeness and context; distinguish registry observation from model interpretation; investigate missing or conflicting evidence; and apply legal judgment. A matched quote is provenance evidence, not proof of entailment or truth. An empty PSC or insolvency response is not proof of complete beneficial ownership or financial health. Registered charges do not establish unpaid debt or distress. No result should be relied on as legal advice without independent professional review.

## Current acceptance gap

The app's engineering and synthetic reliability checks are stronger than the available live product-quality evidence. One founder-reported matched manual-versus-AI timing comparison for Greggs PLC (n=1) is documented in [`benchmark/round2_business_value_methodology.md`](../benchmark/round2_business_value_methodology.md); it is not independently validated and does not establish semantic accuracy or typical time savings. There is no completed human-labelled semantic accuracy study, law-firm pilot, customer interview result, independently verified security certification, or reconciled provider invoice in the repository. These gaps should remain explicit rather than implying production validation.
