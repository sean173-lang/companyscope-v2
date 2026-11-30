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
