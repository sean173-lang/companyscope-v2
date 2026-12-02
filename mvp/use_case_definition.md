# Round 2 use case — preliminary corporate due diligence

## Target and job

**Initial target:** medium-sized UK commercial law firms with 50–250 employees. This is the chosen bootcamp market hypothesis, not a validated customer segment. **Primary users:** corporate lawyers and research/knowledge teams preparing an initial view before an acquisition or significant commercial transaction.

**Job to be done:** identify the exact registered entity, gather a dated first-pass view of its public corporate record and relevant public web evidence, and give a lawyer a faster way to inspect findings, sources, conflicts and gaps before deciding what deeper diligence is required.

## Product promise

CompanyScope brings together UK registry information and limited web research in a workspace-scoped company profile. It presents governance, filings, registered charges, insolvency observations, historical snapshots and linked evidence. A user can ask follow-up questions against retained company knowledge. It is a research aid for preliminary triage and review preparation, not a legal opinion, credit rating, valuation, solvency assessment or substitute for document review.

## Workflow

1. An authenticated user selects the exact Companies House candidate by registration number and explicitly confirms the research request.
2. CompanyScope retrieves the profile and bounded governance/filing/risk observations, searches public web sources, and makes one structured AI analysis request.
3. The user reviews the Overview, Governance, Filings, Risk, Evidence and History tabs, opens source links, checks identity/date/relevance, and qualifies or escalates material issues.
4. The company profile, versioned snapshot, report, sources, findings and usage observations remain available to authorized workspace members.

## Scope and exclusions

**In scope for the bootcamp MVP:** UK public corporate records; bounded public web research; source and freshness visibility; selected structured registry observations; report history and comparison; evidence inspection; question answering grounded in retained records; explicit human review.

**Out of scope:** definitive legal/financial diligence, beneficial ownership conclusions from PSC alone, credit or risk scoring, automated decisions, private document-room review, document-content analysis, continuous monitoring service levels, German production coverage, customer demand claims, and production certification.

## Value hypothesis and how to test it

The hypothesis is that a linked, consolidated first-pass record may reduce navigation and preparation effort while making evidence limitations easier to spot. In one founder-reported Greggs PLC task (n=1, 2 December 2026), manual research took 30 minutes and the assisted workflow took 3.4 minutes including review, a reported 26.6-minute (88.67%) difference. This single observation is not independently validated; familiarity bias is possible, and it does not establish typical savings, factual accuracy or customer outcomes. The user's report of no issues found is not an accuracy score. See [`benchmark/round2_business_value_methodology.md`](../benchmark/round2_business_value_methodology.md). A broader supervised evaluation is needed before generalizing outcomes.

## Germany

Germany is a future expansion market, not part of the current supported production use case. The codebase includes an OpenRegister path, but the bootcamp's validated, saved research evidence is UK-focused. German sources, company forms, law, language, provider terms, data coverage and regulatory applicability require separate validation before a German pilot.

## Evidence basis

- Existing primary/secondary use-case analysis: [`research/use_cases.md`](../research/use_cases.md).
- Saved real-run evidence: [`docs/evidence/tesco_profile_retrieval_20261127.json`](../docs/evidence/tesco_profile_retrieval_20261127.json) and [`docs/evidence/tesco_plc_20261128T075724Z.json`](../docs/evidence/tesco_plc_20261128T075724Z.json).
- Evaluation and customer-evidence limitations: [`backend/evaluation/BASELINE.md`](../backend/evaluation/BASELINE.md) and [`benchmark/round2_business_value_methodology.md`](../benchmark/round2_business_value_methodology.md).
