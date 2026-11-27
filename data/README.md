# Round 1 public dataset

## Included files

| File | Bytes | Rows | Use |
| --- | ---: | ---: | --- |
| `raw/criminal_legal_aid_solicitor_firms_2025.csv` | 2,403,537 | 13,881 + header | Firm-only rows and necessary firm-level columns extracted from the official ZIP. |
| `processed/legal_aid_firms_clean.csv` | 2,486,861 | 13,881 + header | Typed firm-year data for Tableau, Power BI, or Python EDA. |
| `processed/legal_aid_stakeholder_metrics.csv` | 812 | 11 + header | One row per financial year with seven descriptive stakeholder metrics. |

The committed extract contains no names or direct contact details. The official ZIP includes additional individual solicitor/trainee categories; the downloader filters to `category == "Solicitor firms"` in memory and writes only the listed firm-level fields below. The other categories and their personal data are never saved to this repository. `firm_id` is the source's pseudonymized firm ID used to connect a firm's rows over time; it is not a Companies House number and is not mapped to a real firm. No client, address, or case-level data are included.

## Source, provenance, and license

- Dataset: **Criminal legal aid data share data 2025** (solicitor firm rows only).
- Publisher: Ministry of Justice (with the data-sharing partners described in the official statistics documentation).
- Source page: <https://www.gov.uk/government/statistics/legal-aid-statistics-october-to-december-2025-data-files>
- Direct source ZIP: <https://assets.publishing.service.gov.uk/media/69c2b01e380a2a73a7cf9dde/criminal_legal_aid_data_share_2025.zip>
- Current series overview: <https://www.gov.uk/government/statistics/legal-aid-statistics-quarterly-april-to-june-2026/legal-aid-statistics-england-and-wales-bulletin-apr-to-jun-2026>
- Documentation: <https://www.gov.uk/government/statistics/a-guide-to-legal-aid-statistics-in-england-and-wales/user-guide-to-legal-aid-statistics-in-england-and-wales>
- Dataset catalogue and licence: <https://www.data.gov.uk/dataset/77f5eb2d-8162-4655-b107-974240064031/legal-aid-statistics> lists the UK Open Government Licence.
- Licence: Open Government Licence v3.0, subject to the licence terms and any third-party material exclusions. <https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/>
- Required attribution: “Contains public sector information licensed under the Open Government Licence v3.0.” Identify the Ministry of Justice dataset and link this source page when redistributing charts or extracts.
- Retrieval date: 2026-11-27.
- Filtered extract bytes: 2,403,537. SHA-256: `7e214cdbdd4c5c39684a391f6cd04b977aa85979474fcfe7028da8c4344f3951`.

The official ZIP was downloaded from the GOV.UK attachment. Its one CSV member was streamed through Python's `zipfile` and `csv` modules; only firm-category records and selected company-level fields were written to the filtered CSV. No individual rows were stored. The official publication page identifies the data files as official statistics and links the Open Government Licence.

## Coverage and limitations

This file has 13,881 firm-year records for 2014–15 through 2024–25. It describes solicitor firms identified as receiving criminal legal aid payments, not all UK law firms, all legal work, CompanyScope customers, or companies under legal research. The firm IDs are pseudonymized. The source's `Medium (5 – 25 partners)` category must not be translated into the CompanyScope target of 50–250 employees: partner count is a different measure and the source does not provide employee counts. Fees are nominal GBP and not inflation-adjusted. Missing numeric values are left empty/null; source category `Unknown` is retained verbatim. The Ministry of Justice notes system/data collection effects in its legal-aid series documentation; take care with time-series interpretation.

The source `firm_size_category` label is preserved, including its partner bands. This is contextual sector data, not a company intelligence target list.

The data files contain real source observations and deterministic aggregates only. No synthetic rows, company examples, usage metrics, or scenario outcomes have been added. Product and target-customer statements in the research documents are marked as assumptions.

## Reproduce

From the repository root, with Python 3.11+:

```bash
.venv/bin/python scripts/data/download_round1_dataset.py
.venv/bin/python scripts/data/prepare_round1_dataset.py
```

The preparation step is standard-library-only, makes no network request, imputes no values, and fails on missing required columns, invalid numeric values, or duplicate firm-year IDs. The downloader fetches the pinned official archive, filters individual categories and fields before writing, validates the expected schema, and atomically replaces the filtered firm-only extract.

## Tableau / Power BI

Import `processed/legal_aid_firms_clean.csv` for row-level (pseudonymous) firm/year analysis. Import `processed/legal_aid_stakeholder_metrics.csv` for the headline time-series sheet. `financial_year` is categorical; GBP amounts are numeric nominal amounts. All seven metric definitions and their caveats are in [data_dictionary.md](data_dictionary.md).
