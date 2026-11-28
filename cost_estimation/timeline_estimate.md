# CompanyScope 2.0 — Implementation timeline

**Target:** one medium-sized commercial law firm (50–250 employees).

**Estimate:** 10–14 weeks across three sequential, gated phases.
**Budget alignment:** €32,500 total: €3,250 POC closeout, €9,750 supervised pilot, and €19,500 limited production deployment. See [`cost_analysis.md`](cost_analysis.md).

These are planning estimates, not a commitment. The schedule assumes reuse of the existing React/TypeScript, FastAPI, Supabase, provider and research foundations; timely decisions; one firm sponsor; and no material remediation or procurement delay. Calendar duration ranges include phase handoffs, not a promise that later phases will proceed automatically.

## Phases, gates and acceptance

| Phase | Duration / window | Cost | Accountable roles | Dependencies | Acceptance criteria |
| --- | --- | ---: | --- | --- | --- |
| **1. POC closeout** | 1–2 weeks; weeks 1–2 | **€3,250** | CompanyScope product owner; firm sponsor/research lead; security/privacy reviewer | Named sponsor and reviewer; access to existing Tesco report/evidence; agreement on the intended research task and permitted data. | Review the existing saved research outputs; agree scope, evidence-review rubric and human-reliance boundary; record limitations, security issues and a written decision to enter the pilot, change scope or stop. No new paid provider request is implied. |
| **2. Supervised pilot** | 3–4 weeks; following closeout | **€9,750** | Firm sponsor/research lead; CompanyScope product, backend and frontend owners; firm IT/security | Signed POC acceptance; approved user group and research cases; provider and retention terms reviewed; dedicated isolated PostgreSQL test environment for destructive tests. | Selected users can select the exact registry entity, run agreed research, retrieve saved profiles/reports, inspect cited evidence and record human review. Measure actual runs, failures, provider usage/cost when available, reviewer feedback and agreed quality criteria. Isolated workspace-negative tests must pass before any customer-data pilot. |
| **3. Limited production deployment** | 6–8 weeks; after pilot acceptance | **€19,500** | CompanyScope release/platform lead; firm IT/security/privacy; sponsor; operational support owner | Successful pilot acceptance; approved security, privacy and compliance gates; licensing/procurement and support decisions; production runbook and recovery approach. | Controlled deployment for this one firm only; access and workspace controls, monitoring, support, backup/recovery, retention and escalation are reviewed and accepted. Launch remains conditional on closure or formal risk acceptance of critical findings. |
| **Total** | **10–14 weeks** | **€32,500** | Sponsor and CompanyScope product owner approve each gate | Later phases proceed only after prior acceptance. | Final scope is the agreed limited deployment for one firm. Any material scope increase is re-estimated. |

The stated 10–14 weeks is the sum of the phase ranges (1–2 + 3–4 + 6–8 weeks). Procurement, user access, security review, remediation or stakeholder availability can move the calendar beyond that range. The €32,500 proposal covers all three listed phases; it is not only a pilot budget.

## Responsibilities

- **Managing partner / firm sponsor:** approve scope, phase gates, spend and go/no-go decisions.
- **Research or knowledge lead:** define the workflow, label evidence examples, review reports and assess fit.
- **CompanyScope product owner:** control scope, budget, assumptions, schedule and decision records.
- **Backend/platform and frontend leads:** deliver the protected workflow, persistence, usable evidence review and operating controls.
- **Firm IT/security/privacy:** review identity, tenant boundaries, vendor terms, retention, residency and production readiness.
- **QA/evaluator:** run reproducible checks and provide evidence for each gate.

## Risks and dependencies

1. **Workspace isolation:** design alone is not acceptance. The opt-in PostgreSQL persistence and cross-workspace suite must run against an explicitly isolated test database before customer-data pilot use.
2. **Evidence quality:** public records can be stale or conflict. Keep citations and retrieval dates visible, preserve uncertainty states, and require qualified human review before legal reliance.
3. **Entity resolution:** similar names and group structures can mislead research. Require explicit registry selection and retain the registration identity.
4. **Vendor and data terms:** confirm provider retention, data processing, regional processing, source licensing and n8n commercial licensing before firm-sensitive use.
5. **External hardening:** external legal work, independent penetration tests, formal certification, premium compliance services and taxes are not included in the €32,500 estimate; obtain quotes and separately approve them if required.
6. **Commercial assumptions:** the Companies House aggregate dataset does not establish law-firm demand, ROI or time savings. Measure actual workflow fit during the supervised pilot.

## Replanning

At each phase gate, compare actual effort, dates, usage, costs and findings with the assumptions. If a gate fails, stop before the next phase and obtain sponsor approval for remediation or re-estimation. Do not count a mocked result as live acceptance evidence.
