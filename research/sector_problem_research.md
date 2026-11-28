# Sector and problem research: corporate intelligence for commercial law firms

**Sector:** Legal Industry — LegalTech and Corporate Intelligence.

## Scope and customer

CompanyScope targets medium-sized commercial law firms with approximately 50–250 employees. This is the project brief's target definition, not a category measured by the dataset. The primary proposed use is evidence-backed corporate research: identify the exact legal entity, gather dated public evidence, distinguish supported statements from conflict and uncertainty, and produce a reviewable report. Corporate change monitoring and evidence-conflict detection are secondary use cases.

The business problem is a hypothesis for discovery: corporate research can require checking several public sources, confirming entity identity and reconciling records captured at different times. The cost and frequency of this work at medium-sized firms have not yet been measured. No time saving, ROI or willingness-to-pay claim is made.

## Evidence and what it supports

### Official Companies House register statistics

The analytical dataset is from Companies House, *Companies register activities: statistical release April 2025 to March 2026*, released 25 June 2026. Table A1 provides UK annual register totals for 2016–17 to 2025–26. In 2025–26 it records 5,479,045 companies on the register at year end, an effective register count of 4,930,634, 815,277 incorporations, and 787,120 dissolutions. Compared with 2024–25, Table A1 reports +0.94% in total register end, +1.20% in effective register end, +1.67% in incorporations, and +8.31% in dissolutions. These are derived from published annual totals and rounded to two decimals.

The series demonstrates that register counts and change events have distinct time dimensions and can move differently. It supports using dated, source-attributed corporate records as context. It does not measure legal-firm workload, company-level change alerts, data quality of a proposed product, demand, or business value.

Sources: [Companies House release and tables](https://www.gov.uk/government/statistics/companies-register-activities-statistical-release-april-2025-to-march-2026/companies-register-activities-statistical-release-april-2025-to-march-2026); [data dictionary and scope notes](../data/data_dictionary.md); [dataset provenance](../data/README.md).

### Legal-sector technology context

The Solicitors Regulation Authority's 2025 research on small-firm technology adoption reports that 82% of approximately 150 solicitors surveyed/interviewed believed technology and innovation could improve client value. The research also describes barriers to adoption, including finding suitable products and pricing transparency. Its sample and firm-size definitions do not establish attitudes among the 50–250 employee target segment. It is context for discovery, not proof of demand for CompanyScope.

The SRA warns that solicitors remain responsible for work produced with generative AI and must check accuracy, confidentiality and professional obligations. That supports a design requirement for source visibility and human review; it does not validate any particular AI model or CompanyScope output.

Sources: [SRA small-firm technology adoption research (2025)](https://www.sra.org.uk/news/news/releases/2025/small-firms-tech-adoption-research/); [SRA warning notice on misuse of AI](https://www.sra.org.uk/solicitors/guidance/misuse-ai/); [SRA research on technology in legal services](https://www.sra.org.uk/sra/research-publications/technology-legal-services/).

## Assumptions to test

1. Researchers at target firms repeat company checks across matters or over time.
2. Reviewers value claim-level citations and explicit supported, conflicting, unverified and inference states.
3. A persistent profile and dated snapshots reduce repeated manual assembly without obscuring original sources.
4. Firms will accept a workflow that makes uncertainty visible and requires lawyer review before legal reliance.
5. The €32,500 / 10–14 week proposal is a planning estimate across gated POC closeout (€3,250 / 1–2 weeks), supervised pilot (€9,750 / 3–4 weeks), and limited production deployment (€19,500 / 6–8 weeks). The production phase is conditional on pilot acceptance and security, privacy and compliance gates; procurement and firm stakeholders must validate the plan.

These are product and commercial assumptions, not observations from the Companies House aggregate series.

## Research and validation plan

Interview managing partners, knowledge/research lawyers, associates, risk/privacy and IT stakeholders at multiple target firms. Ask them to walk through a recent corporate research task, sources used, entity-resolution failures, update frequency, evidence requirements, current effort and approval path. Record observed workflow separately from estimates and opinions. Test a narrow UK corporate research report against a lawyer-labelled reference set before expanding jurisdiction or monitoring scope.
