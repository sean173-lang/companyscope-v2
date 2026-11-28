# Round 1 delivery audit

**Audit date:** 28 November 2026
**Business alignment:** Legal Industry — LegalTech and Corporate Intelligence; target is a medium-sized commercial law firm (50–250 employees); primary use case is evidence-backed corporate research; secondary use cases are corporate change monitoring and evidence-conflict detection.

## Submission deliverables

| Requirement | Artifact | Result |
| --- | --- | --- |
| Sector/problem research and opportunities/risks | [`research/sector_problem_research.md`](../research/sector_problem_research.md), [`research/opportunities_risks.md`](../research/opportunities_risks.md) | Active materials use official legal-sector and Companies House sources. Customer demand, savings and product outcomes are identified as assumptions, not observations. |
| Three evaluated use cases and POC recommendation | [`research/use_cases.md`](../research/use_cases.md) | Corporate research is the primary POC; change monitoring and evidence-conflict detection are secondary. |
| Real public dataset and clean analytical dataset | [`data/README.md`](../data/README.md), [`data/data_dictionary.md`](../data/data_dictionary.md), [official XLSX](../data/raw/Companies_register_activities_April_2025_to_March_2026.xlsx), [processed CSV](../data/processed/companies_house_register_metrics.csv) | Official Companies House Table A1; ten annual periods, seven metrics and 70 validated statistical values. Aggregate register data is not company-level or law-firm-demand evidence. |
| Tableau BI dashboard | [`companyscope_corporate_register_intelligence.twbx`](../dashboard/companyscope_corporate_register_intelligence.twbx), [`dashboard_documentation.md`](../dashboard/dashboard_documentation.md) | Owner reports all seven charts rendered, ten years displayed, filter worked and latest-year KPI figures visible. Instructor Tejal approved Tableau as the Power BI alternative. The workbook was not modified in this finalization task. |
| Executive presentation | [Designated PPTX](../presentation/CompanyScope_Round1_Executive_Pitch.pptx), [verified PDF](../presentation/CompanyScope_Round1_Executive_Pitch.pdf) | Both checksums match the supplied final values. The PPTX contains seven corporate-register slides and seven notes; the PDF contains seven pages in matching order. Required figures, budget and timeline are present; no obsolete legal-aid content was found. |
| Cost and timeline proposal | [`cost_analysis.md`](../cost_estimation/cost_analysis.md), [`timeline_estimate.md`](../cost_estimation/timeline_estimate.md) | POC closeout €3,250 / 1–2 weeks; supervised pilot €9,750 / 3–4 weeks; limited production deployment €19,500 / 6–8 weeks; total €32,500 / 10–14 weeks. Production phase is conditional on pilot acceptance and security, privacy and compliance gates. Estimates are not quotes or actual costs. |
| Working Round 1 POC and genuine execution evidence | [`n8n/workflow.json`](../n8n/workflow.json), [`n8n/workflow_documentation.md`](../n8n/workflow_documentation.md), sanitized [run 1](evidence/tesco_profile_retrieval_20261127.json), [run 2](evidence/tesco_plc_20261128T075724Z.json) | Existing evidence records two genuine Tesco PLC runs and two verified LangSmith traces. This audit did not trigger research or change the workflow/evidence. |

## Dataset reconciliation

The processed table has 10 financial years (2016–17 to 2025–26) and seven metrics. The standard-library validator compared all 70 values with official Table A1. For 2025–26, it confirms: 5,479,045 total register end; 4,930,634 effective register end; 815,277 incorporations; 787,120 dissolutions; 6,951 restorations; 109,421 companies in liquidation; and 438,990 in course of dissolution.

These are aggregate company-register statistics. They do not establish the number of actively trading companies, law-firm demand, the 50–250 employee customer segment, ROI, time savings or AI accuracy.

## Presentation integrity and final verification

The final unified presentation files were verified in place. Their SHA-256 checksums match the supplied expected values:

| File | SHA-256 | Verification |
| --- | --- | --- |
| `presentation/CompanyScope_Round1_Executive_Pitch.pptx` | `8f203fcb9e008185d126fa9bf0571b31097621f30586b123dd99057616306002` | Seven slides and seven matching speaker-note sections; OOXML archive is valid |
| `presentation/CompanyScope_Round1_Executive_Pitch.pdf` | `25b20e2178a460be30a97f11e6bfdfb68822290c5fbbeacb49dad2697a5607af` | PDFKit reports seven pages; extracted page text matches the PowerPoint slide order |

Text comparison confirmed that the PDF pages correspond in order to the seven PowerPoint slides. No obsolete legal-aid content was found. Presentation figures checked against Companies House Table A1 include approximately 5.48 million companies on the register at 31 March 2026, 787,120 dissolutions (+8.31% year on year), and incorporations up 1.67%. The slides state the €32,500 implementation estimate and 10–14 week timeline. The source dataset and dashboard contain the complete seven metrics, and the 70 annual metric values were separately reconciled to Table A1. Neither presentation file was modified during verification.

## Validation performed

- Companies House preparation and reconciliation: 10 periods / 70 metric cells matched the official workbook.
- Existing dataset tests: 4 passed.
- Ruff and whitespace checks: passed.
- Tableau workbook SHA-256 was captured before and after; it is unchanged. Manual rendering/filter/KPI tests and instructor approval are recorded as owner-reported, not independently reproduced here.
- Presentation checksums match the expected final values; PPTX has seven slides and seven note sections, PDFKit reports seven pages, slide order and content align, required budget/timeline and Companies House figures are present, and no obsolete legal-aid content was found.
- No application, database, authentication, provider, dependency, n8n workflow or Tableau workbook changes were made. No paid provider requests or live database writes were made.
- The original official project brief was not present in the repository files inspected for this audit. Requirements were checked against the deliverables enumerated in the project instructions available in this workspace; a rubric-specific audit remains unavailable without that brief.

## Remaining blockers and external steps

1. Submit the verified final files through the required external portal and retain its receipt. No portal submission was performed or claimed here.
2. Any production deployment remains conditional on successful pilot acceptance and firm security, privacy and compliance approvals. Current budget values are estimates, not approval to spend.

## Exact files for submission

- [Seven-slide executive PPTX](../presentation/CompanyScope_Round1_Executive_Pitch.pptx)
- [Verified seven-page executive PDF](../presentation/CompanyScope_Round1_Executive_Pitch.pdf)
- [Tableau workbook](../dashboard/companyscope_corporate_register_intelligence.twbx)
- Round 1 research: [`research/`](../research/)
- Dataset package and docs: [`data/README.md`](../data/README.md), [`data/data_dictionary.md`](../data/data_dictionary.md), `data/raw/Companies_register_activities_April_2025_to_March_2026.xlsx`, `data/processed/companies_house_register_metrics.csv`
- Cost and timeline: [`cost_analysis.md`](../cost_estimation/cost_analysis.md), [`timeline_estimate.md`](../cost_estimation/timeline_estimate.md)
- POC workflow and sanitized evidence: `n8n/workflow.json`, `n8n/workflow_documentation.md`, `docs/evidence/tesco_profile_retrieval_20261127.json`, `docs/evidence/tesco_plc_20261128T075724Z.json`
