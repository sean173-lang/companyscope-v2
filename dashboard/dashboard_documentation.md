# Round 1 BI Dashboard — Managing Partner

## Delivery status

The final Tableau workbook is [`companyscope_legal_aid_intelligence_final.twbx`](companyscope_legal_aid_intelligence_final.twbx). It retains the seven stakeholder metric trends, KPI cards, financial-year filter, and year-over-year comparison. It removes the firm-level data source, its two profile worksheets, and their three filters. Its stakeholder metrics extract structure and Hyper payload match the original Tableau-generated template exactly. **Manual Tableau Public verification is complete:** the workbook opens, all seven metrics render, and the Financial Year filter was tested and works. **Instructor approval of Tableau as the Power BI alternative is pending.**

The final dashboard has seven annual metric trend worksheets and one native financial-year filter. The KPI cards show source-derived 2024–25 values, and the comparison shows 2023–24 to 2024–25 movement; both are fixed reference values and do not recalculate when the year filter changes. The seven charts are arranged in two columns, with the final trend chart spanning the dashboard width.

Remaining cosmetic limitations: the final chart spans both columns, leaving an asymmetrical last row; Tableau's native filter control and static text-based KPI/callout cards are less polished than the React Obsidian interface. The KPI and comparison values are fixed to the documented years and are not responsive to the filter.

The final workbook contains only the stakeholder metrics Tableau Hyper extract, copied byte-for-byte from the genuine CompanyScope template. The firm-level CSV remains part of the research dataset but is not packaged or connected in this workbook. The workbook preserves the template's native metadata and extract connection structure. Structural and normalized [Tableau XSD](https://github.com/tableau/tableau-document-schemas) validation passed; manual Tableau Public testing also confirmed opening, rendering, and Financial Year filtering.

The dashboard uses the seven documented stakeholder metrics. It does not change the application, database, or source data.

## Executive narrative

**Headline:** *A changing legal-services footprint makes trustworthy, current evidence useful.*

The dashboard gives a managing partner a clear view of criminal legal-aid firm observations, workload, nominal fees, source size bands, and geographic distribution over 2014–15 to 2024–25. The figures show the public dataset's legal-aid segment; they do not describe all law firms or corporate research activity.

CompanyScope's opportunity is a workflow for researching companies from permitted public records: collect dated evidence, surface conflicting claims, and make changes reviewable. This dataset is sector context, not evidence of customer demand, product ROI, time savings, or AI accuracy. The case for evidence discipline is separately supported by the SRA's [AI warning notice](https://www.sra.org.uk/solicitors/guidance/misuse-ai/) and [technology assurance research](https://www.sra.org.uk/sra/research-publications/technology-legal-services/).

## Source files

Use these committed files from the repository root:

- `data/processed/legal_aid_stakeholder_metrics.csv` — verified annual reference table with the seven metrics; its values are embedded in the final workbook's native Hyper extract.
- `data/processed/legal_aid_firms_clean.csv` — one pseudonymous firm-year row. It remains a documented dataset, but was removed from the final Tableau package along with the unsupported profile views.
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

### Tableau verification and approval

The committed `companyscope_legal_aid_intelligence_final.twbx` is the verified submission workbook. The project owner manually opened it in Tableau Public, confirmed that all seven metrics render, and tested the Financial Year filter successfully. Automated structural checks confirmed that the workbook contains only the seven metric worksheets, one year filter, and the original template's metrics Hyper extract. The extract's 11 rows, eight column types, and all 77 metric values were checked against the source CSV. A template-normalized copy passed the official version-matched Tableau XSD; that check supplements, but does not replace, the successful manual Tableau test.

**Instructor approval of Tableau as the Power BI alternative is pending.**

To reproduce the visual verification, open `dashboard/companyscope_legal_aid_intelligence_final.twbx` in Tableau Public, confirm all seven trend views render, and change the Financial Year selection to verify that the trend views update. KPI cards and the 2023–24 → 2024–25 comparison remain fixed source references.

The dashboard's seven KPI cards and comparison are fixed source references; changing the financial-year filter does not recalculate them.

### Dashboard use in Tableau

- Use the financial-year dropdown to filter the seven annual trend views.
- Read the KPI cards as 2024–25 values and the comparison as the fixed 2023–24 → 2024–25 change.
- Keep the scope and limitations text visible when rearranging dashboard components.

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
