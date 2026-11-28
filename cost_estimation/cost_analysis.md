# CompanyScope 2.0 — Cost Analysis

**Planning basis:** 28 November 2026
**Currency:** USD for USD-priced services and EUR for OpenRegister; VAT, FX conversion, tax and procurement discounts are excluded.
**Status:** estimates only. These are not vendor quotes, invoices, observed usage, or actual project costs.

## Executive estimate

CompanyScope already has a React/TypeScript frontend, FastAPI backend, Supabase PostgreSQL schema and Auth setup, workspace-scoped persistence, server-side provider adapters, n8n workflow, and LangSmith tracing hooks. Two genuine Tesco PLC runs have completed and persisted reports, snapshots, findings, sources and provider-usage records; both have verified LangSmith traces. The estimates below price remaining POC closeout and subsequent hardening for a single-firm pilot and production. They exclude historical/sunk implementation effort.

At the planning rate of **€650 per delivery person-day**, the base remaining implementation estimate is **185 person-days / €120,250**: POC closeout €13,000, pilot €35,750, and production €71,500. A broad effort range is **145–245 person-days / €94,250–€159,250** at the same assumed rate. The rate is an editable budget assumption, not a published market quote.

For the illustrative managed deployment below, estimated recurring platform and API charges are about **$99/month plus €0** at low volume, **$163/month plus €0** at medium volume, and **$274/month plus €59** at high volume. These totals include one LangSmith Plus seat and the estimated maintenance labor is shown separately. A production security/compliance tier, n8n commercial license if required, and any additional contractual or data-residency services can materially increase the total.

## Actual measured costs versus estimates

Two completed runs have actual provider-usage records. The second records 2,109 OpenAI input tokens, 693 output tokens, and three successful provider operations (Companies House, Tavily and OpenAI); its estimated-cost fields are null. The first run also has persisted usage records. No provider invoice or reconciled cash spend is available, so no actual dollar cost is claimed. Scenario volumes, per-run token inputs, hosting size and labor remain planning assumptions to replace with invoices and `api_usage` records during a pilot.

## Planning assumptions

- Target customer is one medium-sized law firm with **50–250 employees**. Firm size is not a user count; the number of licensed users and active researchers must be established during discovery.
- Scenario volume means completed, fresh research runs across the firm: **50/month low**, **500/month medium**, **2,000/month high**. These are scenarios, not observed demand or a forecast from the legal-aid dataset.
- Each run uses one jurisdiction. For budgeting only, assume a 50/50 GB/DE mix. GB research makes two read-only Companies House requests (search and exact-match profile); DE research makes one OpenRegister autocomplete request. Each run then makes one Tavily basic search and one OpenAI Responses API structured-analysis call. LangSmith is budgeted at one base trace per run when tracing is enabled.
- No cache hit, retries, change-monitoring checks, GNews calls, embeddings, second model call, document retrieval, or paid evaluation is included. Caching could reduce provider calls later, but no savings are claimed.
- OpenAI calculation uses **10,000 input tokens and 2,000 output tokens per run** on configured `gpt-4o-mini`, at the standard published rates of $0.15 / million input tokens and $0.60 / million output tokens. The token volume is an assumption, not the two-run average or a forecast. The second run used 2,109 input and 693 output tokens; this is an observed usage record, not a measured invoice cost.
- Tavily uses one basic search credit per run. The usage table shows both gross pay-as-you-go value and estimated cash cost after the published 1,000-credit free allowance, assuming that allowance is available to this use. Do not rely on the free allowance in a customer contract until account eligibility and terms are confirmed.
- OpenRegister's current endpoint documentation prices the implemented `/v1/autocomplete/company` operation at one credit per request. The pricing scenario uses 500 included credits on Free and the €59/month Pro plan with 5,000 included credits. Confirm the selected account's plan, terms and endpoint treatment before enabling overage.
- Companies House public-data API calls are priced at $0 in this model because the government API catalogue describes public API data as free. Authentication and rate limits still apply.
- Illustrative hosting uses Render's public list prices as a comparable deployment estimate, not as a selected or provisioned vendor: static frontend, separate FastAPI and n8n services, plus a separate small PostgreSQL service for n8n's own state. The CompanyScope database remains Supabase. Prices assume continuous service for a month, listed compute sizes, 5–10 GB n8n database storage, ordinary traffic within the listed workspace allowances, and no egress/storage overage.
- Supabase assumes one Pro organization and one Micro project for low/medium, and separate production and staging Micro projects for high. A Pro subscription includes $10/month compute credit that covers one Micro project; an additional Micro project costs about $10/month. The hosted project already exists, but its actual plan and bill were not inspected for this estimate.
- LangSmith uses one Plus seat at $39/month for a shared operational account and assumes monthly traces remain within the included 10,000 base traces. Extra seats and usage-based charges are excluded. A free Developer tier may be suitable for personal development, but is not assumed for a firm's shared operational setup.
- n8n Community Edition license cost is modeled as $0 only if the use fits n8n's Sustainable Use License. The current intended pattern—CompanyScope staff operate workflows and firm users receive research output—appears consistent with n8n's published example, but legal/commercial licensing must confirm the deployed product model. If CompanyScope offers n8n itself, exposes workflow editing/configuration, white-labels it, or requires a commercial license, obtain a quote; that cost is not included.
- Blended labor rate is an editable assumption of €650/person-day, with no external quote implied. A ±20% sensitivity (€520–€780/day) changes the base €120,250 estimate to €96,200–€144,300 before effort variance.
- Excluded until quoted or scoped: law-firm internal opportunity cost, external security/penetration-test fees, legal/privacy advice, insurance, customer support coverage, email/SMS, custom domain, backup/PITR beyond plan allowances, data-provider contracts, and service-level commitments.

## One-time implementation estimate

Person-days below are delivery-team effort. The expected work reflects the current repository and security architecture; it does not assume the end-to-end path already works.

| Stage and work package | Base person-days | Planning cost at €650/day | Included work |
| --- | ---: | ---: | --- |
| **POC closeout** — product and legal workflow definition | 3 | €1,950 | Confirm a limited research brief, permitted data, human review and user acceptance with the firm's sponsor. |
| Backend and provider integration | 6 | €3,900 | Validate protected request path, provider handling, persistence, usage accounting and sanitized failures. |
| Frontend and workflow handoff | 2 | €1,300 | Connect the researched flow to the existing Obsidian application without fabricated results. |
| Security, environment and operations | 3 | €1,950 | Confirm secrets handling, n8n retention, TLS, deployment configuration and runbook. |
| Regression, integration and acceptance checks | 4 | €2,600 | Mocked tests plus approved real-provider and isolated-PostgreSQL checks where required. |
| Initial user training and handover | 2 | €1,300 | Train the named sponsor/champion and provide review and escalation instructions. |
| **POC closeout subtotal** | **20** | **€13,000** | |
| **Pilot** — workflow and report iteration | 8 | €5,200 | Refine scope and report presentation with a selected practice group. |
| Backend, tenant administration and reliability | 12 | €7,800 | Close pilot gaps in access administration, failure handling, auditability and support. |
| Frontend usability and accessibility | 8 | €5,200 | Improve authenticated research/review journey based on observed pilot feedback. |
| Integrations and evaluation | 10 | €6,500 | Validate provider budgets, evidence quality checks and trace hygiene. |
| Security, privacy and QA | 10 | €6,500 | Threat review, retention review, RLS/isolation tests and regression coverage. |
| Pilot training and enablement | 7 | €4,550 | Prepare training materials, conduct sessions and capture user feedback. |
| **Pilot subtotal** | **55** | **€35,750** | |
| **Production** — platform, deployment and reliability | 20 | €13,000 | Separate environments, monitoring, backups, recovery procedure, scaling and release process. |
| Security, privacy and compliance work | 24 | €15,600 | Security assessment remediation, retention controls, incident response and customer diligence. |
| Product and tenant operations | 30 | €19,500 | Production administration, workspace controls, support tools and stable customer workflows. |
| Test, performance and resilience | 15 | €9,750 | Concurrency, failure, restore, upgrade and operational acceptance testing. |
| Data governance and observability | 11 | €7,150 | Provider spend alerts, tracing minimization, audit review and lifecycle controls. |
| Production training and change management | 10 | €6,500 | Admin, reviewer and end-user enablement for the agreed rollout. |
| **Production subtotal** | **110** | **€71,500** | |
| **Base total** | **185** | **€120,250** | |

The broad range assumes 15–25 days for POC closeout, 40–70 days for pilot and 90–150 days for production. These are effort ranges, not statistical confidence intervals. Re-estimate after discovery and each stage gate.

For client-side participation, reserve a planning allowance of **4–8 firm person-days for POC, 10–20 for pilot and 20–40 for production** across sponsor, knowledge/research lead, IT/security and selected reviewers. This is a workload assumption only; it is not monetized because the firm's loaded labor cost is unknown. Add `client person-days × firm-approved loaded daily rate` to the business case.

## Monthly research-volume scenarios

| Cost line (monthly) | Low | Medium | High |
| --- | ---: | ---: | ---: |
| Planned research runs | 50 | 500 | 2,000 |
| Render workspace | Hobby $0 | Pro $25 | Pro $25 |
| Render frontend static site | $0 | $0 | $0 |
| Render FastAPI service | 0.5 CPU / 512 MB: $7 | 1 CPU / 2 GB: $25 | 2 CPU / 4 GB: $85 |
| Render n8n service | 0.5 CPU / 512 MB: $7 | 1 CPU / 2 GB: $25 | 1 CPU / 2 GB: $25 |
| Render PostgreSQL for n8n | 0.5 CPU / 1 GB $19 + 5 GB storage $1.50 | $19 + $1.50 | 1 CPU / 2 GB $40 + 10 GB storage $3 |
| **Render subtotal** | **$34.50** | **$95.50** | **$178.00** |
| Supabase Pro and compute | One Micro project: $25 | One Micro project: $25 | Two Micro projects: $35 |
| LangSmith Plus, one seat | $39 | $39 | $39 |
| OpenAI estimate (`gpt-4o-mini`) | $0.14 | $1.35 | $5.40 |
| Tavily gross PAYG value | $0.40 | $4.00 | $16.00 |
| Tavily estimated cash after assumed 1,000 free credits | $0 | $0 | $8.00 |
| Companies House public-data API | $0 | $0 | $0 |
| OpenRegister credit demand, assuming 50% DE at 1 credit/DE run | 25 credits | 250 credits | 1,000 credits |
| OpenRegister plan assumption | Free: €0 | Free: €0 | Pro: €59 |
| **Estimated monthly platform/API subtotal** | **$98.64 + €0** | **$160.85 + €0** | **$265.40 + €59** |
| Maintenance labor, separately | 2 days: €1,300 | 5 days: €3,250 | 10 days: €6,500 |

Totals add the estimated OpenAI, net Tavily and fixed items to the Render and Supabase rows. Maintenance labor is deliberately kept in EUR and outside the USD subtotal. No foreign-exchange rate is assumed. The low and medium hosting profiles are for a trial/pilot envelope, not a statement that a free/hobby workspace meets production security, availability or support requirements.

### Usage-cost calculations

- **OpenAI:** `runs × ((10,000 × $0.15 + 2,000 × $0.60) / 1,000,000)` = $0.0027/run at the assumed token counts. If average token consumption doubles, this variable line approximately doubles; actual counts must come from provider-reported usage.
- **Tavily:** `runs × 1 basic-search credit × $0.008/credit` gross. Subtract at most the assumed 1,000 included monthly credits for the net line. If free allowance is unavailable to the selected commercial account, budget the gross values instead.
- **Companies House:** two read-only API requests per UK run at no public API charge. The rate limit and acceptable use still apply; the model does not count paid data products or documents.
- **OpenRegister:** `runs × 50% DE × 1 credit` under the official endpoint's one-credit price. At 2,000 total runs, the one-credit assumption uses 1,000 credits and is covered by Pro's 5,000-credit inclusion. If the selected endpoint/account is billed at 10 credits per request, 2,000 runs require 10,000 credits; a Pro plan plus 5,000 credits of overage would be **€109/month** at the listed €0.01/credit. Confirm this classification before contracting.
- **LangSmith:** one trace/run gives 2,000 monthly traces in the high case, below the 10,000 base traces included with one Plus seat. Extended trace retention, seats beyond one and other LangSmith services are not included.

### Recurring maintenance and operating roles

Maintenance-day allowances in the scenario table are budget placeholders, not measured effort or service commitments. Low assumes two delivery days/month for patching and basic incident triage; medium assumes five days/month for releases, usage review and user support; high assumes ten days/month for higher change volume, provider/pricing review, release coordination and operational follow-up. The high allowance does **not** provide 24/7 on-call coverage. Define response hours and service levels separately.

Responsibilities should be assigned to: a CompanyScope product owner (scope, budgets and prioritization); a backend/platform owner (API, database and providers); a security/privacy owner (isolation, retention and vendor review); a law-firm sponsor/research lead (research workflow and legal review); and a firm IT contact (identity, network and user provisioning). One person may hold multiple roles in an early POC.

## Material exclusions and cost controls

- No ROI, billable-hour savings, research-time reduction or AI accuracy benefit is priced. These require a measured baseline and a controlled pilot.
- No charge is assumed for UK public-data API use, but private data products, bulk licenses or special terms would need separate approval.
- GNews is optional and not used by the Phase 3A workflow; its cost is excluded.
- Corporate change monitoring, scheduled polling, relationship graphs, long-term source-content retention and high-availability architectures are not included in per-run estimates. They may change provider credits, storage and operations materially.
- n8n's local SQLite history is not treated as production-grade persistence. The hosting estimate budgets a dedicated PostgreSQL service for n8n and no retained execution payloads. Verify n8n's actual retention configuration and operational evidence before customer data is sent through it.
- High-volume production deployment may require a Supabase Team plan ($599/month in current public pricing) for features such as organization SSO or compliance controls; this estimate uses Pro and does not claim the Pro tier satisfies the firm's procurement requirements. A Render Scale workspace ($499/month) or equivalent may also be required for its listed SSO/SCIM/governance features. Neither premium tier is included in the base scenario.
- Vendor prices, included usage and product/model availability change. Revalidate each source at procurement and reconcile invoices monthly to actual provider usage records.

## Pricing sources

All listed vendor rates were checked on **28 November 2026**. Provider list prices are not quotes or statements of account eligibility.

| Cost input | Primary pricing/reference source |
| --- | --- |
| OpenAI `gpt-4o-mini` standard token prices and structured-output support | [OpenAI API pricing](https://developers.openai.com/api/docs/pricing) and [GPT-4o mini model page](https://developers.openai.com/api/docs/models/gpt-4o-mini) |
| Tavily credits and PAYG rate | [Tavily pricing](https://www.tavily.com/pricing), [credit usage and limits](https://help.tavily.com/articles/8298987937-billing-credits-usage-limits) |
| Companies House public-data API cost and rate limits | [UK API Catalogue — Companies House](https://www.api.gov.uk/ch/companies-house/), [official developer guidelines](https://developer.company-information.service.gov.uk/developer-guidelines) |
| OpenRegister endpoint credits and plans | [Autocomplete endpoint](https://docs.openregister.de/endpoint/autocomplete-company), [OpenRegister pricing](https://openregister.de/pricing) |
| Supabase plan, compute credit and project compute | [Supabase pricing](https://supabase.com/pricing), [compute usage documentation](https://supabase.com/docs/guides/platform/manage-your-usage/compute) |
| Render workspace, service, database and storage prices | [Render pricing](https://render.com/pricing), [compute plans](https://render.com/docs/compute-plans) |
| LangSmith seat and included trace levels | [LangChain pricing](https://www.langchain.com/pricing) |
| n8n Community Edition license eligibility | [n8n license FAQ](https://support.n8n.io/article/can-i-use-your-license-for-my-use-case), [n8n plans and pricing](https://n8n.io/pricing/) |
