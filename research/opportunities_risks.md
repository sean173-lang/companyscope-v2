# Round 1 — Opportunities and risks

## Opportunities

| Opportunity | Evidence or basis | Product implication | Validation |
| --- | --- | --- | --- |
| Evidence-backed corporate research | The SRA expects competent, supervised work and has warned about inaccurate AI output. The target workflow is a project hypothesis. | Store claims with source, retrieval time, source date, and verification status; make source opening and human review easy. | Observe lawyers researching a real, public company; compare a manual dossier with the prototype for completeness and reviewability. |
| Change monitoring | Company facts and filing schedules can change; Companies House publishes monthly snapshots and APIs. | Compare versioned snapshots, label observed changes, and link each change to the source record. | Replay actual dated public snapshots; measure precision/recall against a human-labelled event set before alerts are relied on. |
| Conflict detection | Regulatory guidance highlights accuracy and supervision needs. Differing source values are a design assumption that must be tested on actual public records. | Show conflicting values side by side with source dates and provenance; do not silently pick one. | Build a human-labelled public-record test set and report conflict precision, recall, and unresolved cases. |
| Legal-sector benchmarking | The committed Ministry of Justice dataset includes firm-year workload and payment measures for criminal legal aid providers. | Use the clean Tableau/Power BI extract for sector context, not as a market-size estimate or CompanyScope customer list. | Confirm the analytical narrative with the source documentation and distinguish nominal fees from inflation-adjusted measures. |
| Cross-jurisdiction research | Product vision includes German and UK research. This is a roadmap opportunity, not a finding from the UK dataset. | Start with a coherent UK POC and track jurisdiction-specific coverage and limitations; add German registries only after source and legal review. | Interview target firms about cross-border matter frequency and validate source access/terms country by country. |

## Risks and controls

| Risk | Why it matters | Control for the POC |
| --- | --- | --- |
| Fabricated, stale, or misattributed claim | A polished answer can appear more authoritative than its evidence. | Require claim-level sources, retrieval timestamps, source freshness labels, uncertainty states, and reviewer sign-off. Test against labelled cases. |
| Incomplete register coverage | A public register is not a full business picture; the Companies House monthly snapshot is for live companies and has specific fields. | State source coverage explicitly; never treat absence from one source as proof that a fact or entity does not exist. |
| Confidentiality and privilege | Legal work may include protected client information. | Use only public, permitted corporate data in the POC. Do not accept client documents or matter details. Keep provider credentials server-side and minimize logs. |
| Personal data in public records | Public availability does not remove data-protection obligations. | Avoid officer/PSC/person data and registered addresses in the Round 1 dataset. Restrict future collection to necessary business-entity fields and assess lawful basis, retention, and rights before launch. |
| Overstating the legal-aid dataset | It is historic, domain-specific, and pseudonymized; it does not represent all firms or identify target companies. | Label it as legal-sector context, show date coverage, preserve category meanings, and state the limits next to charts. |
| False change alerts | Registry corrections, delayed filings, or source changes may produce noisy alerts. | Keep change records source-linked, classify materiality, allow review/suppression, and evaluate false positives before notifications. |
| Model bias and hidden inference | Missing data can be mistaken for negative evidence; generated prose can blur fact and inference. | Use explicit finding states (supported, conflicting, unverified, inference), trace model claims, and prevent unsupported risk ratings. |
| Third-party processing and service outages | Provider terms, rate limits, retention, and availability can change. | Review terms/DPA and source licensing; implement rate limits, timeouts, fallbacks, and provider-specific retention controls. |
| Scope drift into client onboarding or legal advice | That would change the product's purpose and increase regulatory and data exposure. | Keep the product scoped to corporate intelligence for legal professionals; do not add KYC intake, client onboarding, or automated legal conclusions. |

## POC guardrails

1. Use public, permitted business-entity sources only.
2. Keep evidence and source metadata with each claim.
3. Surface source and model uncertainty; require a lawyer to interpret results.
4. Avoid named-person data unless a later use case proves it necessary and a privacy review approves it.
5. Do not present the legal-aid dataset as evidence of CompanyScope product demand, market size, or customer outcomes.
