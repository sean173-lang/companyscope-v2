# Round 1 corporate-register dataset

## Included source and analytical table

| File | Content | Grain |
| --- | --- | --- |
| `raw/Companies_register_activities_April_2025_to_March_2026.xlsx` | Official Companies House annual statistical workbook | Multi-table publication |
| `processed/companies_house_register_metrics.csv` | Seven UK register indicators from Table A1 | One row per financial year, 2016–17 to 2025–26 |

Current committed sizes: source workbook 217,037 bytes; processed CSV 765 bytes (10 data rows plus header). SHA-256: source workbook `1122b57e284a72c603944c305d04800a5afd1896fff784d72bab9017e5b6e0f9`; processed CSV `05c10341d2ab0f45b8accbb3493e6d5f01d90ef4040941236ede361fea626691`.

The workbook is downloaded from the official [Companies register activities: April 2025 to March 2026](https://www.gov.uk/government/statistics/companies-register-activities-statistical-release-april-2025-to-march-2026/companies-register-activities-statistical-release-april-2025-to-march-2026) release. Direct file: [XLSX](https://assets.publishing.service.gov.uk/media/6a3d1a97eaee00074150f4df/Companies_register_activities_April_2025_to_March_2026.xlsx). Publisher: Companies House, UK Government. Release date: 25 June 2026. The workbook's Table A1 is an official aggregate statistical series; the data was not collected by CompanyScope.

The extraction is intentionally limited to seven UK aggregate fields in Table A1. It does not retain names, officer records, addresses, company-level records, or other tables. Reproduce locally with Python 3.11+ and no third-party packages:

```bash
.venv/bin/python scripts/data/download_round1_dataset.py  # optional; fetches the pinned public XLSX and verifies SHA-256
.venv/bin/python scripts/data/prepare_round1_dataset.py
.venv/bin/python scripts/data/validate_round1_dashboard.py
```

The preparation script reads the XLSX's ZIP/XML structures and extracts cells from the named Table A1 worksheet. It does not make a network request, infer missing values, synthesize observations, or alter the source workbook. The validator compares every selected field for all ten years to the workbook's Table A1 and checks the end-register reconciliation identity.

## Provenance, terms and attribution

Source: [Companies House official statistics release](https://www.gov.uk/government/statistics/companies-register-activities-statistical-release-april-2025-to-march-2026/companies-register-activities-statistical-release-april-2025-to-march-2026), Table A1. Companies House publishes its statistics under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) unless stated otherwise. Review the publication's current terms and any third-party exclusions before redistribution. Suggested attribution: “Source: Companies House, Companies register activities, April 2025 to March 2026, Table A1; licensed under the Open Government Licence v3.0.”

The statistical release defines its Table A1 coverage as companies registered under the Companies Act 2006, and notes that the Channel Islands and Isle of Man are excluded. It warns that small cross-year/table discrepancies can arise from extraction timing. The annual published workbook reports 815,277 UK incorporations for 2025–26; this Table A1 figure is used consistently here. Other Companies House publications or APIs may have different scope and totals.

## What this dataset can and cannot support

These are aggregate observations about the UK companies register. They provide real, verifiable context for corporate change and the need to check dated records. They do not measure legal-service demand, law-firm market size, client outcomes, CompanyScope accuracy, time savings, ROI, or use by firms with 50–250 employees. “Effective register” is a statistical register measure and must not be described as a verified population of actively trading businesses. The target customer and proposed product benefits are hypotheses to validate with law-firm stakeholders.

No synthetic records are included. Synthetic scenarios, if later added for demonstrations, must be stored separately and explicitly labelled.
