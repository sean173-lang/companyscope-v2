# CompanyScope corporate-register dashboard

## Delivery and validation status

The active Tableau deliverable is [`companyscope_corporate_register_intelligence.twbx`](companyscope_corporate_register_intelligence.twbx). It retains the native workbook metadata, seven trend worksheets, annual financial-year filter, KPI references, comparison narrative, layout and packaged Hyper extract connection from the existing CompanyScope workbook. The views now use the official Companies House Table A1 series. The package contains one embedded Hyper extract and does not package a CSV.

Automated checks: the XLSX Table A1 parser validated 10 annual rows and 70 numeric values; the packaged Hyper extract has 10 rows, eight typed columns (year plus seven integer measures), and matches the processed CSV. The workbook package has one Hyper file reference and seven metric worksheets. Separately, the project owner reports personally opening and testing the replacement workbook in Tableau Public: all seven charts render, all ten financial years are displayed, the financial-year filter works, and latest-year KPI figures are visible. Instructor Tejal explicitly approved Tableau as the Power BI alternative. This manual verification is owner-reported and separate from automated XML/ZIP/Hyper checks.

## Narrative and source

The dashboard presents UK register scale, annual incorporation and dissolution activity, restorations, and end-of-period status categories. In 2025–26, Table A1 reports 5,479,045 companies on the register at year end; the effective register count is 4,930,634. Incorporations were 815,277 and dissolutions were 787,120. Relative to 2024–25, these represent +0.94% total register, +1.20% effective register, +1.67% incorporations and +8.31% dissolutions. These are calculated from the source totals.

The dashboard is context for an evidence-backed corporate research product. It does **not** show law-firm workload, customer demand, company-level change, current active trading status, ROI, time savings or AI quality.

Primary source: Companies House, [Companies register activities: statistical release April 2025 to March 2026](https://www.gov.uk/government/statistics/companies-register-activities-statistical-release-april-2025-to-march-2026/companies-register-activities-statistical-release-april-2025-to-march-2026), Table A1, released 25 June 2026. Source workbook: [`data/raw/Companies_register_activities_April_2025_to_March_2026.xlsx`](../data/raw/Companies_register_activities_April_2025_to_March_2026.xlsx). Prepared data: [`data/processed/companies_house_register_metrics.csv`](../data/processed/companies_house_register_metrics.csv). Provenance and terms: [`data/README.md`](../data/README.md).

## Seven metrics

| Metric | Field / calculation | 2025–26 | Stakeholder relevance |
| --- | --- | ---: | --- |
| Total register at year end | `companies_total_register_end` | 5,479,045 | Overall register scale; includes companies in liquidation and course of dissolution. |
| Effective register at year end | `companies_effective_register_end` | 4,930,634 | The source's effective-register measure; do not equate it with actively trading businesses. |
| Incorporations | `company_incorporations` | 815,277 | New company-registration events during the year. |
| Dissolutions | `company_dissolutions` | 787,120 | Dissolution events during the year. |
| Restored companies | `companies_restored` | 6,951 | Companies restored to the register during the year. |
| Companies in liquidation | `companies_in_liquidation` | 109,421 | End-of-period status count. |
| In course of dissolution | `companies_in_course_of_dissolution` | 438,990 | End-of-period status count. |

The year filter controls all seven annual trends. Dashboard KPI figures and the 2024–25 to 2025–26 comparison are source-derived reference callouts, fixed to the documented latest periods; they do not recalculate with filter changes. The comparison is +51,258 (+0.94%) total register, +58,341 (+1.20%) effective register, +13,413 (+1.67%) incorporations, +60,385 (+8.31%) dissolutions, +503 (+7.80%) restorations, −2,997 (−2.67%) in liquidation, and −4,086 (−0.92%) in course of dissolution.

## Limitations

1. Table A1 covers UK companies registered under the Companies Act 2006. The Channel Islands and Isle of Man are excluded.
2. The workbook says figures can vary slightly across years and tables because of extraction timing. Other Companies House sources may use broader entity coverage.
3. Total register is not an active-company count. The source explicitly includes liquidation/course-of-dissolution categories; the effective measure should retain its published name and definition.
4. The dataset is aggregate by year and has no company identifiers, law-firm observations or user activity.
5. The numbers cannot establish the 50–250 employee customer segment, willingness to pay, market demand, CompanyScope accuracy, time saved, ROI or legal outcomes.
6. The Tableau dashboard uses aggregate annual register statistics. It has no company-level observations, firm-specific change records or law-firm usage data.

## Reproduction and checks

From the repository root:

```bash
.venv/bin/python scripts/data/prepare_round1_dataset.py
.venv/bin/python scripts/data/validate_round1_dashboard.py
python3 -m pip install --target /tmp/companyscope-tableau-deps tableauhyperapi
PYTHONPATH=/tmp/companyscope-tableau-deps python3 scripts/data/rebuild_tableau_dashboard.py
```

The first two commands use the Python standard library. The third requires `tableauhyperapi`; the current workflow installs it only into `/tmp/companyscope-tableau-deps` to avoid changing project dependencies. The refresh script preserves the workbook XML and refreshes its packaged Hyper extract from the validated CSV.

The project owner reports confirming all seven trends render, all ten years display, the Financial Year filter updates the views, and latest-year KPI values are visible. Instructor approval as a Power BI alternative is confirmed by the project owner. Automated structural checks do not replace or overstate that manual user test.
