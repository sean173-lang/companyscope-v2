# Round 2 strategy — from POC to supervised pilot

## Position

Keep the legal/corporate-intelligence use case and narrow the initial hypothesis to medium-sized UK commercial law firms (50–250 employees) doing preliminary corporate due diligence. Germany is a later expansion hypothesis. The consulting package demonstrates a bounded workflow and a credible test plan; it does not claim a validated commercial deployment.

## Staged plan and gates

| Stage | Purpose | Practical outputs and go/no-go gate |
| --- | --- | --- |
| **POC closeout** (existing evidence, then short review) | Reproduce the n8n-to-FastAPI flow and review the existing Tesco evidence without another provider run. | Exact-entity path, report persistence, source inspection, failure handling and reviewer boundary are demonstrated. Document known retention/trace limitations. Decide whether to stop, revise or test a supervised pilot. |
| **Bootcamp MVP demonstration** | Demonstrate one complete company-intelligence workflow in the direct application, including profile, tabs, evidence and Ask CompanyScope. | Show saved research evidence and the founder-reported n=1 Greggs timing comparison. State that quality was not independently validated and the system leaves conclusions to the human reviewer. |
| **Small supervised pilot (proposed, not underway)** | If a firm sponsor later agrees, evaluate a small set of public-company tasks using an agreed reference pack and reviewers. | Measure elapsed time, factual correctness, evidence attribution, unsupported statements, human review time, completion/failure rates and provider usage. Set thresholds with the sponsor before testing; do not invent thresholds here. Proceed only if security/privacy review and evidence quality are acceptable. |
| **Limited deployment (conditional future option)** | Consider operational use by one firm after pilot acceptance. | Confirm security, access boundaries, retention, vendor contracts, support/incident handling, legal/privacy responsibilities and production hosting. Obtain explicit sponsor approval and re-estimate costs. |
| **Germany discovery (later)** | Assess potential market/provider and legal fit separately. | Confirm target workflow, German register coverage, entity and ownership semantics, language quality, AI Act/GDPR roles, data location and economics before making a delivery commitment. |

The existing estimate of €3,250 POC closeout, €9,750 supervised pilot, and €19,500 limited deployment (50 person-days at an assumed €650/day) is a planning estimate, not an approved spend or quote. See [`cost_estimation/cost_analysis.md`](../cost_estimation/cost_analysis.md). The sequence is gated; passing one phase does not authorize the next.

## Target customer and commercialization hypothesis

Start with a UK commercial firm large enough to have recurring transaction work and a research/knowledge function, but small enough to evaluate a workflow with a limited user group. The 50–250 employee range is a project assumption. The likely buying group to validate later is a corporate-practice sponsor, research/knowledge lead, and IT/security/privacy reviewer. Candidate adoption routes are a fixed-scope supervised pilot followed by a firm-level subscription or service contract, subject to procurement and support requirements. No pricing, demand, customer feedback or willingness-to-pay evidence is currently measured.

## Pilot KPIs

Record actual values; do not substitute targets before the baseline is agreed.

- Time per matched task, including provider wait and separate human review time.
- Facts reviewed, correct, wrong-entity, unsupported, and cited to a relevant source.
- Citation destination correctness and evidence coverage; semantic entailment separately human-labelled.
- Research completion, failure, and persistence success rates.
- Coverage state for registry sections; missing/unavailable versus confirmed empty.
- OpenAI token use, observed provider latency and invoice-reconciled cost; Tavily usage and any paid credits.
- Reviewer corrections, escalations, and reasons for not relying on a result.
- Workspace-isolation and access-control test outcomes.

The one-company manual/AI stopwatch exercise in [`benchmark/`](../benchmark/) is an initial internal procedure. A single result is a demonstration, not evidence of typical savings or customer acceptance.

## Immediate bootcamp completion sequence

1. Retain the founder-reported Greggs PLC (00502851) manual-versus-CompanyScope result as a single observed case; keep its limits and source attribution alongside the dashboard and ROI example.
2. Keep the factual-quality denominator, evidence coverage and independent adjudication unscored because these were not recorded. Do not treat the reported absence of issues during one review as validated accuracy.
3. Keep genuine trace IDs/metadata and synthetic case outcomes separate from the human workflow timing result.
4. Present the existing POC/MVP, measured evidence and assumptions, risks, compliance screening and gated strategy in plain language.
5. Preserve conservative/base/optimistic ROI assumptions alongside the separate benchmark-based illustration; revise either only when better attributed measurements or costs are available.

## Decision boundary

Proceed to an actual pilot only if a sponsor, acceptable data terms, reviewer capacity and security/privacy gate are available. If not, submit the bootcamp package as a technical consulting demonstration and state that commercial validation remains future work.
