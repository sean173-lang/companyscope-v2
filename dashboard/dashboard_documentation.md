# Round 1 BI Dashboard — Managing Partner

## Delivery status

This is the verified Tableau build specification for **Public Legal Aid Firm Intelligence**. No `.twb`/`.twbx` workbook or Tableau screenshot is included: neither Tableau nor Power BI is installed in the available environment, and instructor approval for Tableau as the Power BI alternative was not available. The data exports and the exact workbook build steps below are ready for Tableau Desktop after that approval.

The dashboard uses the seven documented stakeholder metrics and the two existing analytical CSVs. It does not change the application, database, or source data.

## Executive narrative

**Headline:** *A changing legal-services footprint makes trustworthy, current evidence useful.*

The dashboard gives a managing partner a clear view of criminal legal-aid firm observations, workload, nominal fees, source size bands, and geographic distribution over 2014–15 to 2024–25. The figures show the public dataset's legal-aid segment; they do not describe all law firms or corporate research activity.

CompanyScope's opportunity is a workflow for researching companies from permitted public records: collect dated evidence, surface conflicting claims, and make changes reviewable. This dataset is sector context, not evidence of customer demand, product ROI, time savings, or AI accuracy. The case for evidence discipline is separately supported by the SRA's [AI warning notice](https://www.sra.org.uk/solicitors/guidance/misuse-ai/) and [technology assurance research](https://www.sra.org.uk/sra/research-publications/technology-legal-services/).

## Source files

Use these committed files from the repository root:

- `data/processed/legal_aid_firms_clean.csv` — one pseudonymous firm-year row; use this as the primary Tableau source so filters recalculate metrics for selected subsets.
- `data/processed/legal_aid_stakeholder_metrics.csv` — verified annual reference table with the seven metrics; use this as the independent reconciliation source, or as the annual reference view.
- Field definitions, provenance, and licensing: [`data/data_dictionary.md`](../data/data_dictionary.md) and [`data/README.md`](../data/README.md).
- Official source: Ministry of Justice, [Legal aid statistics: October to December 2025 data files](https://www.gov.uk/government/statistics/legal-aid-statistics-october-to-december-2025-data-files), *Criminal legal aid data share data 2025*. The extract contains the `Solicitor firms` category only.

For the primary source, preserve the existing grain: a row is one anonymized solicitor firm in one financial year. `firm_id` is pseudonymized and cannot be joined to a company name or Companies House number.

## Seven stakeholder metrics

All seven are required on the dashboard. At the default `2024-25` view, expected values are:

| Metric | Tableau definition | 2024–25 | Managing partner relevance |
| --- | --- | ---: | --- |
| Firms with observation | `COUNTD([firm_id])` | 1,116 | Count of firms represented by a source row that year; not all operating firms. |
| Medium source-category firms | Distinct `firm_id` where `firm_size_category` starts with `Medium` | 132 | Legal-aid segment count in the source's medium band (5–25 partners). |
| Medium source-category share | Medium source-category firms / firms with observation | 11.83% | Share within this filtered legal-aid dataset and year. It is not the share of 50–250 employee firms. |
| Total claim workload | `SUM([total_claim_workload])` | 968,001 | Published workload units for observed legal-aid firms; retain the source's definition. |
| Total claim fees | `SUM([total_claim_fees_gbp])` | £803,248,206 | Aggregate nominal GBP legal-aid fees in the dataset; not firm revenue or total market turnover. |
| Median claim fees per firm | `MEDIAN([total_claim_fees_gbp])` | £433,903 | Median nominal GBP fee amount across observed firm-year rows; not total firm income. |
| Regions with known value | Distinct `region`, excluding blank and literal `Unknown` | 10 | Number of named regions represented in that filtered slice; not a coverage or access score. |

The table's displayed figures are verified against both the firm-year rows and the published metrics CSV by `scripts/data/validate_round1_dashboard.py`.

## Default comparison callouts

The landing view selects 2024–25 for the KPI cards and compares it with 2023–24. These are descriptive source-data comparisons:

| Metric | 2023–24 | 2024–25 | Change | Relative change |
| --- | ---: | ---: | ---: | ---: |
| Firms with observation | 1,150 | 1,116 | −34 | −2.96% |
| Medium source-category firms | 144 | 132 | −12 | −8.33% |
| Medium source-category share | 12.52% | 11.83% | −0.69 percentage points | — |
| Total claim workload | 913,560 | 968,001 | +54,441 | +5.96% |
| Total claim fees (nominal GBP) | £746,786,119 | £803,248,206 | +£56,462,087 | +7.56% |
| Median fees per observed firm-year (nominal GBP) | £398,946.50 | £433,903 | +£34,956.50 | +8.76% |
| Regions with known value | 10 | 10 | 0 | — |

The values above are recalculated from the committed CSVs. The percentage comparison is `(current / prior) - 1`; the source-medium share change is a percentage-point subtraction. Do not describe fee increases as real growth: values are nominal, not inflation-adjusted. Do not infer why counts or amounts changed.

## Tableau workbook construction

### 1. Start the workbook and connect the source

1. Open Tableau Desktop and create a blank workbook.
2. Select **Text File** and open `data/processed/legal_aid_firms_clean.csv`.
3. Confirm Tableau detects the comma delimiter and UTF-8 text. Set `firm_id`, `financial_year`, and all categorical columns to **String**. Set workload/joiner fields to **Number (whole)**; set `*_fees_gbp` and `total_claim_fees_gbp` to **Number (decimal)**. Keep `Unknown` as a category; do not convert it to null.
4. Create a second data source named **Annual reference** from `data/processed/legal_aid_stakeholder_metrics.csv`. Set `financial_year` to String, counts/workload/region count to whole number, share to decimal, and fees to decimal. Do not join it physically to the firm-level source; the different grains would duplicate annual totals.
5. Save only as a Tableau workbook after instructor approval. Do not package or publish the pseudonymous firm-year rows to a public Tableau Server/Cloud project without checking the course and data-sharing requirements.

### 2. Create calculated fields

Create these calculated fields on the **firm-level source**. The filter-aware calculations should be the dashboard's KPI values; the annual reference CSV is the reconciliation source.

**Financial Year Start**

```tableau
INT(LEFT([financial_year], 4))
```

Set the default sort for `financial_year` to ascending by `Financial Year Start`.

**Firms with Observation**

```tableau
COUNTD([firm_id])
```

**Medium Source-Category Firms**

```tableau
COUNTD(
    IF STARTSWITH(LOWER(TRIM([firm_size_category])), "medium")
    THEN [firm_id]
    END
)
```

**Medium Source-Category Share**

```tableau
COUNTD(
    IF STARTSWITH(LOWER(TRIM([firm_size_category])), "medium")
    THEN [firm_id]
    END
) / COUNTD([firm_id])
```

Format as Percentage with 2 decimal places. A dashboard filter changes the denominator to the currently selected subset; keep the filter state visible.

**Total Claim Workload**

```tableau
SUM([total_claim_workload])
```

**Total Claim Fees GBP**

```tableau
SUM([total_claim_fees_gbp])
```

**Median Claim Fees per Firm-Year GBP**

```tableau
MEDIAN([total_claim_fees_gbp])
```

The source data has one row per firm-year, so this is the median across observed firm-year rows for the selected filters.

**Regions with Known Value**

```tableau
COUNTD(
    IF NOT ISNULL([region])
       AND TRIM([region]) <> ""
       AND [region] <> "Unknown"
    THEN [region]
    END
)
```

### 3. Build worksheets

Use the Obsidian background/surface palette below. Create these worksheets and hide worksheet titles; add presentation titles as dashboard text objects.

1. **KPI — Firms with observation:** Text mark with `Firms with Observation` on Label. Format `#,##0`.
2. **KPI — Medium source band firms:** Text mark with `Medium Source-Category Firms`; label explicitly **5–25 partners**. Format `#,##0`.
3. **KPI — Medium source band share:** Text mark with `Medium Source-Category Share`; format `0.00%`.
4. **KPI — Workload:** Text mark with `Total Claim Workload`; format `#,##0`.
5. **KPI — Nominal fees:** Text mark with `Total Claim Fees GBP`; format GBP with 0 decimals on the card; tooltip retains cents/source precision.
6. **KPI — Median nominal fees:** Text mark with `Median Claim Fees per Firm-Year GBP`; format GBP with 0 decimals on the card; tooltip retains cents/source precision.
7. **KPI — Known regions:** Text mark with `Regions with Known Value`; format `#,##0`.
8. **Annual firms with observation:** Line chart with discrete `financial_year` columns, ascending; `Firms with Observation` rows. Tooltip: year, metric, and source note.
9. **Annual medium source band firms:** Separate line chart using the same year axis. Keep a separate scale rather than a dual axis with the total firm count.
10. **Annual medium source band share:** Line chart; format percentage, 2 decimals. Annotate the exact source category meaning (5–25 partners).
11. **Annual workload:** Column chart of `Total Claim Workload` by year, whole-number axis.
12. **Annual total claim fees:** Column chart of `Total Claim Fees GBP` by year, GBP axis. Subtitle/axis: **Nominal GBP**.
13. **Annual median firm-year fees:** Line chart of `Median Claim Fees per Firm-Year GBP` by year, GBP axis. Subtitle: **Nominal GBP**.
14. **Region profile:** Horizontal bar chart of `COUNTD([firm_id])` by `region`, sorted descending for the selected year. Keep `Unknown` visible as a separate bar.
15. **Source size profile:** Bar chart of `COUNTD([firm_id])` by `firm_size_category`, selected year. Preserve the full partner-band labels. Do not rename a source partner band as an employee band.
16. **Year comparison table:** Use the Annual reference source. Filter `financial_year` to `2023-24` and `2024-25`; show the seven fields in the comparison table above. Add difference and relative-change columns only for count, workload, and nominal-fee measures. For share, show percentage-point difference. Leave relative-change blank for region count and share.

For comparison-sheet calculations on the Annual reference source, use selected-year values (e.g. `SUM([total_claim_fees_gbp])`) after the year filter. Difference is current minus prior. Relative change is current divided by prior minus one. For medium share, calculate difference in percentage points; do not call it percent change.

### 4. Assemble the dashboard

1. Create a **Fixed Size** dashboard at `1440 × 1100` for an executive-room display; use tiled layout and 24 px outer padding.
2. Set the canvas to `#090B12`. Use `#171B29` for cards and chart panels, `#9B87F5` for the primary series, and `#638BFF` for the secondary series. Use `#F4F4F8` for key text. Apply `#E8BD67` to the nominal-value/caveat callout; reserve error/success tokens for actual quality states, not positive/negative data movement.
3. Add the header: **Public Legal Aid Firm Intelligence**; subtitle: **England & Wales · Criminal legal aid providers · 2014–15 to 2024–25**.
4. Add a short context label below the title: **Source-defined solicitor firm-year observations; not all UK law firms and not a company target list.**
5. Add the seven KPI cards in one evenly spaced band. For the initial view, set the year filter to `2024-25` and show the exact values in the Seven stakeholder metrics table above.
6. Place the annual firm count, medium-band count, and medium-band share in the first trend row. Use separate axes/panels. Place workload, nominal total fees, and median nominal fees in a second row; do not overlay measures with different units or use a dual axis.
7. Add a comparison panel for 2023–24 to 2024–25 and a compact context panel with the CompanyScope opportunity narrative. Put region and source-size profiles below the trends.
8. Add a persistent footer: **Source: Ministry of Justice Criminal Legal Aid data share 2025. Firm size is measured in source partner-count bands; “Medium” is 5–25 partners, not 50–250 employees. Fees are nominal GBP. Counts and trends describe observed records only. Contains public sector information licensed under the Open Government Licence v3.0.** Link the official [release page](https://www.gov.uk/government/statistics/legal-aid-statistics-october-to-december-2025-data-files).

### 5. Add interactive filters and actions

1. Add `financial_year` as a **Single Value (dropdown)** filter for all seven KPI sheets and the Region Profile and Source Size Profile sheets. Set its initial value to `2024-25`. Use **Apply to Worksheets → Selected Worksheets** and leave the annual trend sheets and 2-year comparison table unfiltered so history remains visible.
2. Add `region`, `constitution_type`, and `criminal_work_specialisation` filters. Apply these to the KPI, profile, and annual trend sheets. Keep `Unknown` available; label the filter as source quality/category, not a finding.
3. Add `firm_size_category` only to the Source Size Profile sheet by default. If a user applies it to KPI cards, the KPI values become a filtered segment and the medium-share denominator changes; display the active selection and keep the partner-band warning adjacent.
4. Add a **Filter Action** from the Region Profile to the KPI/profile sheets. Configure selecting a bar to filter, clearing selection to show all values. Keep the annual reference comparison table unchanged by this action.
5. Add tooltips with source name, financial year, exact field/metric, filter scope, and nominal-fee caveat. Do not put product claims or inferred explanations in tooltips.

## Visual identity and accessibility

- Obsidian: background `#090B12`; panel `#171B29`; accents `#9B87F5`, `#638BFF`; primary text `#F4F4F8`; caveat `#E8BD67`.
- Use restrained color: one primary trend color and one comparison color; do not imply that a rise is good or a fall is bad.
- Use readable labels, high contrast, direct end labels where they reduce lookup, and descriptive tooltips. Do not encode series by color alone; keep a visible legend and distinct marker/line patterns.
- Avoid 3D charts, maps from region names without geographic data, dual axes, and truncated bar axes.
- Keep critical caveats visible on the dashboard, not only in a tooltip or this document.

## Data limitations and interpretation guardrails

1. The dataset is limited to solicitor firms identified in this criminal legal-aid data share, not every UK legal-services firm or all practice areas.
2. It covers England and Wales and financial years 2014–15 through 2024–25; it says nothing about German firms.
3. Firm IDs are pseudonymized. Do not present rows as named companies, connect them to Companies House, or treat them as a prospect list.
4. `firm_size_category` is partner-based; `Medium (5 – 25 partners)` is not 50–250 employees. This source cannot establish the target firm's employee count.
5. Fees are nominal GBP and not inflation-adjusted. `total_claim_fees_gbp` is legal-aid fees in this dataset, not total firm revenue.
6. `firms_with_observation` means distinct IDs with a row in the selected financial year, not verified operating firms or the complete sector population.
7. The Ministry of Justice documents data-collection/system disruption in the broader series. Display time trends descriptively and do not infer causal drivers, firm closures, or underlying demand from changes alone.
8. No metric on this dashboard measures CompanyScope ROI, time savings, AI quality, market size, customer demand, or legal outcomes.

## Reproduction and validation

From the repository root:

```bash
.venv/bin/python scripts/data/prepare_round1_dataset.py
.venv/bin/python scripts/data/validate_round1_dashboard.py
.venv/bin/python -m ruff check scripts/data
```

The validation script independently recomputes all seven metrics for each of the 11 years from `legal_aid_firms_clean.csv`, compares all values to `legal_aid_stakeholder_metrics.csv`, and prints the latest-year KPIs and 2023–24 to 2024–25 comparisons. Any mismatch exits with an assertion failure. The source-download command is in [data/README.md](../data/README.md); it is not required to build the Tableau workbook if the committed files are present.
