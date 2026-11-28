# CompanyScope 2.0 — Delivery Timeline Estimate

**Planning basis:** 28 November 2026
**Status:** forward-looking schedule estimate, not a project commitment. The n8n retention smoke test and two authenticated Tesco research runs are already complete; remaining POC closeout is review, security-test and acceptance.

## Current starting point

The repository contains the Obsidian React/TypeScript client, FastAPI service, Supabase PostgreSQL schema and RLS foundation, verified-JWT/workspace access code, provider adapters, usage accounting, an n8n workflow, and LangSmith tracing hooks. Two genuine Tesco PLC runs have completed; both produced persisted research records and were matched to successful LangSmith traces. The second run’s immediate trace verification failed, then an independent read-only check verified the completed trace. POC closeout remains subject to review, isolation-test and submission acceptance gates.

The schedule assumes that existing implementation is retained and corrected where tests or the first real execution expose defects. It does not budget a rewrite. It assumes one delivery team, one medium-sized law-firm sponsor, timely access to security/IT decision-makers, and provider accounts approved for the planned use.

## Summary schedule

| Stage | Estimated elapsed time | Main outcome | Gate to next stage |
| --- | --- | --- | --- |
| POC closeout | 3–4 weeks | Close review, security-test and acceptance gates for the existing authenticated corporate research flow. | Qualified review of both reports, isolated PostgreSQL security tests, operational review and sponsor acceptance. |
| Single-firm pilot | 6–10 additional weeks | Limited use with an agreed practice group, feedback, operational procedures and measured cost/quality baseline. | Sponsor accepts pilot findings; security/privacy risks have owners and no unresolved critical issue remains. |
| Production deployment | 12–20 additional weeks | Hardened customer-facing release with operational controls, support, backup/recovery and approved governance. | Formal production-readiness sign-off from CompanyScope and the firm's legal, security and IT owners. |

Indicative total from the current state is **21–34 weeks**. Procurement, vendor licensing, security review, data protection review, firm IT change windows and user availability can extend calendar time. The schedule is a planning range, not measured delivery velocity.

## POC closeout — 3–4 weeks

| Milestone | Target window | Owner(s) | Dependencies | Acceptance criteria |
| --- | --- | --- | --- | --- |
| P0 — scope and operating boundaries | Week 1 | CompanyScope product owner; firm sponsor/research lead | Named intended users; approved POC purpose; agree UK-only first run and data handling. | A written POC scope names the supported jurisdiction, intended research output, permitted data, reviewer and excluded legal decisions. |
| P1 — safe environment and access | Week 1 | Platform/backend owner; security/privacy owner; firm IT | Provider budgets/accounts; test user/workspace; TLS and secret configuration; approved n8n access. | JWT validation and workspace membership are verified; provider credentials remain server-side; no browser or n8n credential copy is needed; test data retention is documented. |
| P2 — n8n payload-retention check **(complete)** | Completed | Platform/backend owner; security/privacy owner | Authenticated n8n access; isolated no-op test workflow; execution-save settings. | A harmless dummy-header execution returned the expected response. The dummy marker was absent after the hard-prune interval; existing workflow and credential counts were preserved. Payload bytes may persist until pruning. |
| P3 — authenticated Tesco research execution **(complete)** | Two runs completed | Platform/backend owner; firm research reviewer | Authenticated workspace, Companies House, Tavily and OpenAI configuration; explicit authorization for the recorded requests. | Two runs persisted reports and evidence relationships. Two successful LangSmith traces were verified; for the second run, immediate verification failed and a later independent read-only query found the completed trace. Human review is still outstanding. No new provider request is implied by this milestone. |
| P4 — POC review and decision | Week 3–4 | Firm sponsor; product owner; reviewer; security owner | Both existing POC artifacts and a qualified review session; no provider invoice is currently available. | Sponsor records a decision to stop, iterate or enter pilot based on both observed runs, qualified review, documented risks and the absence of reconciled provider invoices. |

If P2 cannot be safely completed, do not send a user token or company research payload through n8n. If P3 is blocked by provider configuration, database permissions or source matching, record the failure stage and cost; do not substitute mock data for a claimed real result.

## Single-firm pilot — 6–10 additional weeks

| Milestone | Target window | Owner(s) | Dependencies | Acceptance criteria |
| --- | --- | --- | --- | --- |
| P5 — pilot design and baseline | Weeks 1–2 | Firm sponsor/research lead; product owner; data analyst | POC sign-off; agreed practice group, run volume and permitted data. | Written baseline defines how the firm currently conducts the chosen research task and what will be measured; no time-saving or ROI target is asserted before measurement. Pilot sample and review rubric are approved. |
| P6 — operational hardening | Weeks 2–5 | Backend/platform; frontend; security/privacy | Pilot requirements; staging environment; test PostgreSQL available. | Automated backend/frontend checks pass; PostgreSQL persistence and isolation tests pass against an isolated database; access denials, transaction cleanup, audit and cost accounting are exercised; no fabricated live status or report data is present. |
| P7 — supervised user cohort | Weeks 5–8 | Firm research lead; champion users; product owner | Training, account provisioning and controlled support channel. | Agreed users can initiate research, inspect sources and verification states, and record human review; workspace isolation tests and audit review pass; observed feedback and failure categories are captured. |
| P8 — pilot assessment | Weeks 8–10 | Firm sponsor; product owner; security/privacy; finance/procurement | Sufficient actual pilot runs, provider invoices/usage and user feedback. | Actual run volume, latency, costs, errors and reviewer feedback are summarized from logs/provider usage; comparison to baseline is transparent; sponsor approves further production work or stops. |

Pilot cohort size, required run count, quality thresholds, retention periods and success criteria must be set jointly before P7. They are intentionally not invented in this estimate.

## Production deployment — 12–20 additional weeks

| Milestone | Target window | Owner(s) | Dependencies | Acceptance criteria |
| --- | --- | --- | --- | --- |
| P9 — production architecture and procurement | Weeks 1–3 | Product/platform lead; firm IT/security; procurement | Pilot decision; hosting/data-residency requirements; n8n license assessment; vendor terms. | Approved deployment diagram, environment separation, hosting choices, provider budgets, licensing position, data-processing agreements and support model. Quote-dependent items are recorded. |
| P10 — security, privacy and tenancy gate | Weeks 3–8 | Security/privacy lead; backend lead; firm DPO/security | Production architecture; complete identity and workspace test evidence; legal review. | Threat model and data-flow review approved; RLS and cross-workspace negative tests pass against PostgreSQL; access revocation, audit, retention/deletion and secret rotation are exercised; critical findings closed or explicitly rejected by accountable risk owner. |
| P11 — reliability and release candidate | Weeks 6–12 | Platform/SRE; backend/frontend; QA | Production-like staging; monitoring and backup design; incident playbooks. | Deployment and rollback are rehearsed; backup restore and recovery objectives approved and demonstrated; operational alarms, capacity limits and provider spend controls are checked; release tests pass. |
| P12 — controlled production launch | Weeks 12–16 | Release owner; firm IT; support owner; sponsor | P9–P11 signed; trained users; release window and support coverage. | Production identity, workspace, environment, provider budgets and support contacts are verified; users access only their workspace; human review requirement is visible; the firm accepts the production runbook. |
| P13 — post-launch review and handover | Weeks 16–20 | Product owner; support/operations; firm sponsor | Production telemetry, support records and first production review cycle. | Actual costs, failures, latency and user feedback are reviewed; owners and maintenance schedule are accepted; remaining work is prioritized without overstating benefits. |

Production acceptance thresholds for availability, response time, support response, backup recovery time, evidence quality and cost ceilings must be agreed by the firm and CompanyScope before P11. This document does not assign unsupported service levels.

## Responsibility summary

| Responsibility | Accountable role | Typical contribution |
| --- | --- | --- |
| Product scope, sequencing and spend approval | CompanyScope product owner | Maintains the decision log, scope and budget; approves any paid provider execution. |
| API, data model, provider adapters and persistence | Backend/platform lead | Implements fixes, migration controls, authentication, usage recording and safe operational behavior. |
| User journey and accessibility | Frontend lead | Maintains the Obsidian design system, truthful service state, responsive behavior and accessible review flow. |
| Hosting, secrets, backups, monitoring and releases | Platform/SRE owner | Owns environment setup, TLS, retention, recovery, release/rollback and spend alerts. |
| Threat model, privacy and risk acceptance | Security/privacy lead | Reviews data flow, workspace separation, retention, vendor terms and remediation evidence. |
| Research method and legal review | Law-firm sponsor or knowledge/research lead | Defines decision context, source expectations, review rubric and human-reliance boundary. |
| Identity, user access and firm infrastructure | Law-firm IT/security contact | Approves identity configuration, user provisioning, network access and change windows. |
| Pilot sign-off and production approval | Managing partner or delegated sponsor | Accepts business scope, pilot findings, remaining risks and production readiness. |

Roles may be combined in the POC, but security approval and legal/research acceptance should remain independently reviewable.

## Schedule dependencies and risks

- **n8n retention boundary:** the no-op test demonstrated the dummy marker was absent after the configured hard-prune interval. Payload bytes may remain in the local database before pruning; the product path uses a single-use grant rather than forwarding a user credential.
- **Provider approval and account terms:** public list prices do not establish that the configured accounts permit the intended commercial use, retention, geographic processing or firm data categories.
- **POC evidence is limited:** two Tesco PLC executions are persisted and have successful traces, but two runs do not establish general reliability, semantic accuracy, customer demand, ROI or production readiness. No provider invoice or reconciled cash cost is available.
- **Tenant isolation:** tenant security is not accepted solely from schema design. The isolated PostgreSQL integration suite must demonstrate authorization and cross-workspace denial before pilot company data is used.
- **Legal review:** public sources can be incomplete, stale or conflicting. A lawyer must review evidence and findings before legal reliance.
- **n8n deployment and licensing:** current local n8n is not a production hosting commitment. Choose durable database, backups, secret management and license posture before production.
- **Regional processing and data protection:** verify Supabase, model, search, observability and hosting regions/DPAs against the firm's policy. Do not infer suitability from the project being hosted in an EU region.
- **Scope growth:** corporate change monitoring, graph visualization, analytics, role administration, multi-jurisdiction research and integrations beyond the current flow are separate estimates and can extend pilot/production.

## Replanning procedure

At each gate, update elapsed weeks and remaining effort using actual completion dates, committed vendor procurement dates, provider invoices, test evidence and stakeholder availability. Keep an assumptions log. If a gate fails, add remediation work explicitly and re-estimate instead of silently moving acceptance criteria or counting a mock result as a live milestone.
