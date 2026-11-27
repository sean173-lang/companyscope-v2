# Round 1 — Sector and problem research

**Product context:** CompanyScope 2.0 is corporate intelligence software for law firms. It is not a client onboarding or identity-verification platform.

## Sector

The target sector is UK and German legal services, with the initial product hypothesis aimed at medium-sized firms (50–250 employees). The employee band is a project targeting assumption supplied for this work; the public dataset below does not measure employee counts and does not validate the band.

Law firm users may need to research a company in the course of transactions, disputes, conflicts checks, client advice, or internal risk reviews. The working problem hypothesis is that relevant company facts are spread across registers and filings, may differ between sources, and change over time. That creates a need to collect sources, check dates and identities, compare conflicting facts, and present a reviewable evidence trail. This is a hypothesis for user validation, not a measured claim about hours saved, error rates, or current firm processes.

## Evidence from sector research

1. **Legal professionals see practical uses for generative AI, while adoption is not uniform.** Thomson Reuters' 2025 survey covered more than 1,700 respondents in the United States, United Kingdom, and Canada. Its legal-professional summary reports adoption among 28% of law-firm respondents and says only 20% of surveyed legal professionals were measuring ROI. These are survey estimates for that respondent group, not market-wide or mid-market-specific rates. [Thomson Reuters Institute, 2025 legal-professional summary](https://legal.thomsonreuters.com/blog/genai-report-executive-summary-for-legal-professionals-tri/)

2. **Accuracy and confidentiality are material professional risks.** The Solicitors Regulation Authority's AI warning notice says regulated solicitors and firms remain responsible for competent, supervised work, and identifies harms tied to inaccurate information and client confidentiality. This supports source traceability, date/freshness display, human review, and strict limits on sensitive input in the product. [SRA, Misuse of AI warning notice](https://www.sra.org.uk/solicitors/guidance/misuse-ai/)

3. **AI outputs need assurance before operational use.** The SRA's technology research advises firms to use structured quality assurance and test systems before wider deployment, noting that poor or incomplete data and unsuitable systems can cause inaccurate output. This supports a narrow POC with measurable evaluation, explicit uncertainty, and a claim-to-source audit trail. [SRA, Technology and legal services](https://www.sra.org.uk/sra/research-publications/technology-legal-services/)

4. **Corporate records are a plausible research input, but source limits matter.** Companies House publishes a free monthly snapshot for live UK companies, including company type, SIC business classification, status, and selected filing dates. The snapshot is not a complete account of a company's operations, ownership, or current reality; the authority warns users to meet applicable legal requirements before publishing data. [Companies House data products](https://www.gov.uk/guidance/companies-house-data-products)

5. **The capstone should show an end-to-end data story.** The public Ironhack Labs end-to-end data-science brief asks students to explain the dataset and goals, document implementation decisions, present EDA insights with clear visualizations, and maintain documented Python code and a README. This package follows those elements alongside the specific Round 1 deliverables in this project brief. [Ironhack Labs, End to End Data Science Project](https://github.com/ironhack-labs/project-ds-end-to-end-v2)

## Problem statement

> A lawyer or knowledge professional at a medium-sized firm needs to assemble a current, evidence-backed picture of a target company from permitted public records, understand which claims are supported or conflict, and know when an observed fact was last checked. Today that workflow is a product hypothesis to test; CompanyScope's POC should prove a source-linked research record, not claim legal judgment or automated due diligence.

The product should distinguish verified source facts, conflicting evidence, missing evidence, and model-generated inference. A reviewer must be able to open the cited source and decide whether it supports the claim. A result should not be presented as legal advice or a complete risk assessment.

## Dataset evidence and exploratory observations

The committed dataset is the Ministry of Justice's 2025 *Criminal Legal aid data share* release. It is firm-year information on solicitor firms participating in criminal legal aid, including anonymized firm IDs, financial years, region, source firm-size category, turnover bands, workload, and legal-aid fees. The official series covers 2014–15 through 2024–25. It is contextual evidence about a segment of legal-service providers, not a dataset of CompanyScope target companies and not a representative sample of all UK law firms. [Official statistics release](https://www.gov.uk/government/statistics/legal-aid-statistics-october-to-december-2025-data-files) [Current series overview](https://www.gov.uk/government/statistics/legal-aid-statistics-quarterly-april-to-june-2026/legal-aid-statistics-england-and-wales-bulletin-apr-to-jun-2026)

The prepared file contains 13,881 firm-year records for 11 financial years, 2014–15 through 2024–25. In these observations, distinct firm IDs with a row decrease from 1,457 to 1,116 (23.4%); total recorded workload decreases from 1,119,711 to 968,001 (13.5%); total recorded fees increase from £712,217,082 to £803,248,206 (12.8%, nominal); and the source's medium (5–25 partners) category decreases from 216 observations (14.82%) to 132 (11.83%). These are calculations from this filtered file only. They do not establish why the counts changed, imply closure, measure the overall legal market, or show the 50–250 employee target segment. Fee values are not adjusted for inflation. The source statistics also note data collection/system disruption, so changes require source-context review before causal interpretation.

The source's `Medium (5 – 25 partners)` label is retained as a category; it is not recoded as a 50–250 employee band. Firm identifiers are pseudonymized, so the rows cannot be joined to legal names or Companies House records. The dataset is useful for the capstone's legal-sector EDA and metric design, but CompanyScope's corporate research POC must separately use permitted company-register sources and preserve their provenance.

## Assumptions to validate with users

- Researching an unfamiliar company is frequent and costly enough to justify dedicated software in the selected firm segment.
- Lawyers prefer an evidence dossier with claim-level citations over a free-form AI summary.
- A buyer accepts an initial POC limited to UK corporate sources before adding German sources.
- A named knowledge, risk, or practice-group champion can recruit reviewers and define acceptable evidence quality.
- CompanyScope supports legal research work; a qualified lawyer remains responsible for interpretation and advice.

These are research assumptions, not observed survey findings. Interview lawyers and legal operations staff before treating them as validated needs.

## Evidence labels

- **Observed:** external survey findings are attributed to their source and population; dataset counts and metrics are computed from the committed Ministry of Justice records.
- **Assumed:** the 50–250 employee target, pain points, preferred workflow, adoption feasibility, and evaluation plan are product hypotheses pending user research.
- **Synthetic:** no synthetic company records, usage figures, scenario outcomes, or product-performance results are included in this Round 1 package.
