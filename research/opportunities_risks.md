# CompanyScope opportunities and risks

## Opportunity

| Opportunity | Evidence | Product implication | Validation needed |
| --- | --- | --- | --- |
| Persistent corporate research | Companies House publishes annual register statistics and entity-level public data products; its 2025–26 Table A1 records 815,277 incorporations and 787,120 dissolutions. These are aggregate events, not client demand. | Capture source, retrieval time and entity identity alongside findings; preserve snapshots for later comparison. | Observe current research workflows and test whether a saved source trail fits matter practices. |
| Reviewable AI assistance | SRA guidance warns solicitors to check AI-generated work and remain accountable for professional obligations. | Show citations, verification states, conflicts and uncertainty; keep a lawyer in the review loop. | Have qualified reviewers assess a labelled reference set; make no performance claim before evaluation. |
| Change awareness | The official register series shows continuing additions and dissolutions across periods. It does not show CompanyScope alert coverage or useful firm-specific change frequency. | Treat change monitoring as a secondary capability based on dated snapshots and explicit comparison. | Agree which changes matter and measure false positives and missed events. |
| Legal-sector technology interest | SRA 2025 small-firm research found broad perceived potential for technology, while noting product-fit and pricing barriers. The sample does not equal the target employee band. | Test workflow fit, procurement concerns and price expectations directly with 50–250 employee firms. | Interview firms in the target segment; do not generalize small-firm survey results. |

## Risks and mitigations

| Risk | Why it matters | Mitigation / gate |
| --- | --- | --- |
| Wrong-entity match | Similar names, subsidiaries and parent entities can lead to misleading reports. | Require explicit registry candidate selection, show registration number and jurisdiction, allow direct ID search, and retain the selected identity. Test ambiguous names. |
| Unsupported or stale claims | Public sources can be incomplete, delayed or inconsistent; synthesis may overstate evidence. | Store source attribution and retrieval time, distinguish supported/conflicting/unverified/inference states, display retrieval failures, and require human review. |
| False change alerts | Routine filings or status movements may not be relevant to a matter. | Define change taxonomy with reviewers and evaluate dated snapshots before production monitoring. |
| Workspace data leakage | Corporate research may be commercially sensitive even when sources are public. | Validate JWTs server-side, set transaction-local authenticated context, preserve RLS and least-privilege DB access, and require isolated PostgreSQL cross-workspace tests before pilot data. |
| Provider, retention and licensing uncertainty | Search, AI, observability and automation terms or retention settings can constrain use. | Confirm DPAs, regions, retention, commercial licensing and budgets before production. Keep secrets server-side and minimize stored source content. |
| Overstated commercial case | The Companies House dataset is aggregate and no ROI/time-saving/customer-demand study exists. | Label estimates and assumptions. Establish a firm-specific baseline and measure real usage/costs during an approved pilot. |
| AI professional reliance | A fluent report may appear more certain than evidence warrants. | Make limitations visible, preserve source inspection, and require lawyer sign-off before legal reliance. |

## Source references

- Companies House, [Companies register activities: April 2025 to March 2026](https://www.gov.uk/government/statistics/companies-register-activities-statistical-release-april-2025-to-march-2026/companies-register-activities-statistical-release-april-2025-to-march-2026).
- SRA, [Small-firm technology adoption research (2025)](https://www.sra.org.uk/news/news/releases/2025/small-firms-tech-adoption-research/).
- SRA, [Warning notice: misuse of AI](https://www.sra.org.uk/solicitors/guidance/misuse-ai/).
- Dataset scope and caveats: [`data/README.md`](../data/README.md) and [`data/data_dictionary.md`](../data/data_dictionary.md).
