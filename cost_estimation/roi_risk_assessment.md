# ROI and risk assessment

This combined deliverable consolidates the existing ROI scenarios and risk register. Figures are scenario assumptions; risk ratings are qualitative bootcamp judgments. It is not a forecast, formal audit or legal opinion.

**Status:** existing scenarios are preserved. One user-reported, single-company, single-task timing benchmark is now available; it is not independent quality validation or a representative productivity estimate. Adoption, customer demand, revenue and actual provider cost remain unmeasured. Values below are explicit planning assumptions intended to make the workbook editable, not forecasts, customer quotes, or business results.

## Method

`Potential annual gross labor value = annual research cases × net hours saved per case × €81.25/hour`. The time saved per case is modeled after human review/rework; this gross labor-value figure is still before implementation and operating costs.

The €81.25/hour is derived from the existing planning assumption of €650 per person-day divided by eight hours. It is an assumed delivery/labor proxy, not a verified lawyer salary or a billable-rate claim. “Net hours saved” means after CompanyScope human-review time and rework; measure it in the matched benchmark before using it as evidence.

`Net ROI = (labor value − implementation − recurring maintenance − platform/API estimate) / (implementation + recurring maintenance + platform/API estimate)`.

The one-off €32,500 implementation estimate comes from the existing 50-day cost proposal (POC closeout €3,250 + supervised pilot €9,750 + limited deployment €19,500). Recurring maintenance and platform figures use the existing low/medium/high annual planning estimates in [`cost_analysis.md`](cost_analysis.md). USD vendor amounts are converted using an **assumed editable rate of €0.90 per USD**, solely to combine scenario totals. The earlier cost file includes OpenRegister in its high scenario; this UK-only model excludes German OpenRegister usage. Actual quotes, invoices, procurement tiers, taxes, FX and contingency are not known.

## Scenario inputs and results

| Scenario | Cases/year (assumption) | Net hours saved/case (assumption) | Maintenance/year (assumption) | Platform/API/month (assumption, USD) | 12-month cost | 12-month potential gross labor value | 12-month net ROI | 36-month cost | 36-month potential gross labor value | 36-month net ROI |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Conservative | 120 | 0.25 | €1,300 | $98.64 | €34,865 | €2,438 | −93.0% | €39,596 | €7,313 | −81.5% |
| Base | 300 | 0.75 | €3,250 | $160.85 | €37,487 | €18,281 | −51.2% | €47,462 | €54,844 | 15.6% |
| Optimistic | 600 | 1.25 | €6,500 | $265.40 | €41,866 | €60,938 | 45.6% | €60,599 | €182,813 | 201.7% |

All rows include €32,500 one-time implementation. Platform/API is multiplied by 12 or 36 months and by the assumed EUR/USD rate; maintenance is multiplied by 1 or 3 years. Labor value assumes the same annual workload in each of the three years and constant savings/rates. There is no discounting, tax, working-capital timing, customer fee, pricing/revenue, price escalation, cost of capital, onboarding ramp, outage allowance or market-risk adjustment. Those omissions make this a simple sensitivity illustration only.

## Break-even interpretation

Under the base assumptions, break-even requires approximately **462 net saved hours in year one** (about **1.54 hours per each of 300 cases**) to cover the modeled year-one cost. Across three years and 900 assumed cases, it requires approximately **584 cumulative saved hours**, or **0.65 hours/case**, at the assumed €81.25/hour. This is arithmetic from assumptions, not a measured product threshold. If measured net savings are lower, the model should show the negative outcome rather than adjust the assumptions to force break-even.

## Measured benchmark-based illustration

The founder reports this single Greggs PLC task (n=1): 30.0 minutes manual research; 24 seconds of automated CompanyScope research; 3.0 minutes human review; and 3.4 minutes total assisted time. The derived saving is 26.6 minutes per task, a reduction of 88.67%. These are **user-reported timings**, not independently instrumented timestamps.

For illustration only, apply that one reported time difference to **100 checks/month** and an assumed **€50/hour** labor value:

- User-reported task time saved: 26.6 minutes = 0.4433 hours/check.
- Assumed annual volume: 1,200 checks.
- Potential annual gross labor value: 1,200 × 0.4433 × €50 = **€26,600**. This is gross labor value before implementation, maintenance or platform/API costs.
- 36-month potential gross labor value, assuming constant volume and saving: **€79,800**.

For an illustrative net ROI only, this benchmark-derived gross value is compared with the existing **Base** scenario cost assumptions (€37,487.18 at 12 months; €47,461.54 at 36 months). That yields approximately **−29.0% at 12 months** and **+68.1% at 36 months** using `net ROI = (gross labor value − all-in modeled cost) ÷ all-in modeled cost`. The 12/36-month net figures remain scenarios: check volume, hourly value, recurring and implementation costs, FX, and repeated performance are not validated. Gross labor value is not revenue, cash savings, guaranteed savings or net ROI.

The user reported that no incorrect or missing information was identified during their review. No fact-opportunity denominator, independent adjudication or evidence-coverage score was recorded, so this is not a factual-accuracy rate. The founder may be more familiar with the workflow than a typical user (familiarity/order bias); this one task does not establish typical performance or universal accuracy. A user-inspected LangSmith trace corroborates Greggs identity and records a separate 19.194724-second backend duration. It is not established as the exact 24-second end-to-end benchmark run, so the benchmark timing remains user-reported. Saved research run metadata available locally is for Tesco. See [`../benchmark/round2_greggs_20261202_results.csv`](../benchmark/round2_greggs_20261202_results.csv) and [`../langsmith/README.md`](../langsmith/README.md).

## Replace assumptions after further benchmarking

Update annual cases only from an explicitly stated workload scenario; replace the 0.25/0.75/1.25 hours with observed `manual duration − CompanyScope duration − incremental review/rework`; replace €81.25 with an agreed finance-approved labor-cost basis; replace deployment/platform/maintenance estimates with actual quotes or invoices; and reconcile research API charges with provider statements. Keep both the original scenario and revised inputs in the workbook/report for auditability.

## Interpretation boundary

Only two saved Tesco runs provide retained token usage. The separate Greggs LangSmith trace has no token or cost metadata and is not proven to be the timed benchmark execution. Token-rate figures are calculated estimates, not provider-billed amounts. The one manual-versus-assisted comparison is a user-reported n=1 observation and does not establish typical savings, factual accuracy, customer ROI, revenue, demand or willingness to pay.


---

# Round 2 risk register

Scores are a qualitative bootcamp screening, not quantified incident probabilities. Likelihood (L), impact (I), and residual risk (R) use 1 (low)–5 (high); initial score is L×I. Residual score is a judgment after listed controls. Confirm owners and ratings before a real pilot.

| Risk | L | I | Initial | Mitigation / owner action | Residual L×I | Residual risk |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| Wrong legal entity or group-company attribution | 3 | 5 | 15 | Require explicit registration-number selection; carry identifiers to evidence; check source identity and named entities; reviewer verifies material statements. Product / research lead. | 2×4 = 8 | Ambiguous reporting and group structures can still be misread. |
| Unsupported, stale or misleading AI conclusion | 4 | 5 | 20 | Separate source/provenance checks from semantic support; show uncertainty and freshness; compare registry and external sources; require qualified human review; maintain synthetic and later human-labelled evaluation. Product / reviewer. | 3×4 = 12 | Human review can miss errors; deterministic tests do not establish live factual performance. |
| Incomplete registry retrieval mistaken for a clean/empty register | 3 | 5 | 15 | Show captured counts, totals, coverage and unavailable states; don't infer no records from missing/partial data; preserve snapshot version and timestamp. Engineering / reviewer. | 2×4 = 8 | Provider response changes or truncation can remain subtle. |
| Confidential matter information or personal data exposed to a provider | 3 | 5 | 15 | Use public-company preliminary workflow; minimize officer/PSC personal data; configure provider data terms; avoid uploading privileged matter files; confirm retention/training settings and DPA before pilot. Firm controller / vendor owner. | 2×5 = 10 | Prompts/excerpts may still include public personal data or confidential user questions. |
| Cross-workspace data disclosure | 2 | 5 | 10 | Keep server-side workspace authorization and RLS; ensure every retrieval is authorized; test negative cross-tenant reads on isolated test DB; review logs/exports. Platform owner. | 1×5 = 5 | Configuration and future feature regressions can reintroduce access defects. |
| External prompt injection or malicious source content | 3 | 4 | 12 | Treat web and stored content as untrusted data; no model tools/arbitrary SQL; validate structured output and evidence references; use bounded retrieval and reviewer inspection. Engineering. | 2×4 = 8 | Model behavior is not fully deterministic and semantic attack detection is limited. |
| Provider outage, rate limit, source-link failure or service dependency | 3 | 3 | 9 | Preserve failure states, avoid claiming unavailable sources were checked, show fallback/partial coverage, record sanitized usage and latency; maintain manual official-source procedure. Operations. | 2×3 = 6 | External services and public registry pages can change without notice. |
| Inappropriate legal reliance or professional-liability exposure | 3 | 5 | 15 | State intended preliminary use; require qualified reviewer; make source links and limitations prominent; don't generate legal conclusions or scores; firm defines reliance and sign-off. Product / firm sponsor. | 2×5 = 10 | Warnings do not prevent over-reliance; professional duties remain with users. |
| Provider cost and volume assumptions inaccurate | 3 | 3 | 9 | Capture provider usage/latency; reconcile invoices; label cost estimates and run assumptions; revalidate pricing and vendor plans before procurement. Product owner. | 2×3 = 6 | Account tiers, exchange rates, caching and usage patterns vary. |
| n8n execution data retains a one-use capability or request payload | 2 | 5 | 10 | Preserve global/workflow retention controls; do not send JWTs; hard-prune; use production webhook only; verify execution retention behavior before any POC run. Operations. | 1×5 = 5 | Sanitized smoke showed payload bytes can persist until hard-pruning; operational configuration can drift. |
| German expansion misclassifies AI Act/GDPR role or misses local register coverage | 3 | 4 | 12 | Do not present Germany as supported; assess AI Act territorial reach, classification, provider/deployer roles, German company-register evidence, language and data flows before pilot. Compliance/product. | 2×4 = 8 | Interpretation and future regulatory changes require specialist review. |

## Highest-priority controls before a pilot

1. Confirm tenant isolation and user/workspace authorization with isolated regression tests.
2. Define and exercise a human review protocol using a labelled reference pack.
3. Complete controller/processor terms, subprocessor review, retention rules, data-transfer analysis and a DPIA screening record.
4. Verify n8n retention and provider configurations; run only with approved scope and explicit authorization.
5. Agree incident escalation, source limitations, legal-reliance boundary and report sign-off with the sponsor.

These ratings are planning judgments, not the outcome of a formal ISO, penetration, legal or regulatory assessment.
