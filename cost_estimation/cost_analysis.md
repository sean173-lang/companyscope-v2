# CompanyScope 2.0 — Cost analysis

**Planning basis:** 28 November 2026 · **Target:** medium-sized commercial law firm (50–250 employees)

**Currency:** implementation estimate in EUR; recurring vendor scenarios retain vendor currency. Excludes VAT, FX, tax and procurement discounts.
**Status:** planning estimates only, not quotations, invoices, measured costs or commitments.

## Recommended implementation budget

The recommended one-time implementation budget is **€32,500** across three conditional phases. The estimate uses an assumed €650/person-day and 50 delivery person-days. It covers POC closeout, supervised pilot, and a limited controlled production deployment for one medium-sized commercial law firm. The production phase proceeds only after pilot acceptance and the firm's security, privacy and compliance gates.

| Phase | Estimate | Effort assumption | Estimated duration | Scope and gate |
| --- | ---: | ---: | ---: | --- |
| POC closeout | €3,250 | 5 person-days | 1–2 weeks | Review the existing evidence-backed research flow; define acceptance and reviewer criteria; document risks and closeout decision. |
| Supervised pilot | €9,750 | 15 person-days | 3–4 weeks | Controlled evaluation with agreed users and public-company research cases; collect actual usage, cost and reviewer feedback. Requires POC acceptance. |
| Limited production deployment | €19,500 | 30 person-days | 6–8 weeks | Controlled deployment for one firm, with agreed operational, support and governance procedures. Conditional on successful pilot acceptance and security, privacy and compliance approval. |
| **Total** | **€32,500** | **50 person-days** | **10–14 weeks** | Sequential estimate; phase durations sum to the stated total range. |

This is an estimate, not a quotation, invoice or commitment. The assumed rate and effort can change after discovery. It excludes sunk implementation effort, the law firm's internal staff time, external enterprise-hardening or assurance work (for example separately procured legal advice, independent penetration testing, certification, or premium compliance services), taxes and contingency. If a phase gate fails, later phase cost and duration must be re-estimated rather than treated as approved spend.

## Actual costs versus estimates

Two genuine Tesco PLC research runs have provider usage records and verified LangSmith traces. Recorded provider token/call data do not constitute invoices; estimated-cost fields are null, and no reconciled cash spend is available. Accordingly this document reports **no actual cost total**. The values below are estimates only. Replace assumptions with invoices and captured usage during an approved pilot.

## Recurring platform and API scenarios

These scenarios preserve the existing architecture and use published list prices checked 28 November 2026. They are not forecasts: demand, firm user counts, provider account eligibility, procurement tier and actual invoices are unknown.

| Monthly scenario | Low | Medium | High |
| --- | ---: | ---: | ---: |
| Completed research runs (assumption) | 50 | 500 | 2,000 |
| Illustrative hosting and database (USD) | $59.50 | $120.50 | $213.00 |
| LangSmith seat allowance (USD) | $39 | $39 | $39 |
| OpenAI `gpt-4o-mini` variable estimate (USD) | $0.14 | $1.35 | $5.40 |
| Tavily basic search estimate after assumed free tier (USD) | $0 | $0 | $8 |
| Companies House public API (USD) | $0 | $0 | $0 |
| OpenRegister plan (EUR; assumed 50% DE) | €0 | €0 | €59 |
| **Estimated recurring platform/API total** | **$98.64 + €0** | **$160.85 + €0** | **$265.40 + €59** |
| Separate maintenance effort assumption | 2 days / €1,300 | 5 days / €3,250 | 10 days / €6,500 |

Hosting composition and usage calculations are reproduced in the pricing source links below and should be rechecked before procurement. Assumptions: 10,000 input and 2,000 output tokens per run; one Tavily basic search per run; Companies House requests at public API pricing; one LangSmith trace/run; no cache savings, retries, change polling, optional GNews, or paid evaluations. OpenRegister has an assumed 50% jurisdiction mix and endpoint credit rate; verify the exact plan and endpoint price. Low/medium hosting tiers may not meet a firm's security, support or availability requirements. Maintenance days are not service levels and do not imply 24/7 coverage.

Potential additional costs excluded from these totals include premium security/compliance tiers, n8n commercial licensing if required by the final product model, external penetration testing, legal/privacy review, insurance, data-provider contracts, firm internal opportunity cost, backups beyond listed allowances, support coverage, and FX/VAT. These are external/enterprise-hardening expenses and are not represented as included in the €32,500 proposal. Confirm provider DPAs, residency, retention and commercial terms before use with firm data.

## Pricing sources

- [OpenAI API pricing](https://developers.openai.com/api/docs/pricing) and [GPT-4o mini model](https://developers.openai.com/api/docs/models/gpt-4o-mini)
- [Tavily pricing](https://www.tavily.com/pricing) and [credit use](https://help.tavily.com/articles/8298987937-billing-credits-usage-limits)
- [Companies House API catalogue](https://www.api.gov.uk/ch/companies-house/) and [developer guidelines](https://developer.company-information.service.gov.uk/developer-guidelines)
- [OpenRegister endpoint](https://docs.openregister.de/endpoint/autocomplete-company) and [pricing](https://openregister.de/pricing)
- [Supabase pricing](https://supabase.com/pricing) and [compute usage](https://supabase.com/docs/guides/platform/manage-your-usage/compute)
- [Render pricing](https://render.com/pricing) and [compute plans](https://render.com/docs/compute-plans)
- [LangSmith pricing](https://www.langchain.com/pricing)
- [n8n license FAQ](https://support.n8n.io/article/can-i-use-your-license-for-my-use-case) and [plans](https://n8n.io/pricing/)

All provider and hosting prices are indicative public list prices, not confirmed account bills. Verify at procurement and reconcile with actual usage records.
