# Dataset data dictionary

## `legal_aid_firms_clean.csv`

Grain: one pseudonymous solicitor firm per financial year. Source row order is preserved. Category values are trimmed but otherwise not collapsed; monetary strings have `£` and grouping commas removed and are stored as decimal GBP. Missing numeric tokens (`NA`, blank) become empty cells. No currency conversion or imputation is performed.

| Field | Type | Source / definition |
| --- | --- | --- |
| `firm_id` | string | Source `pseudonymised_id`, anonymized firm identifier; only useful for repeat observations within this extract. |
| `financial_year` | string | Source `year`, UK financial-year label. |
| `constitution_type` | category | Source `firm_constitution_type`, legal constitution category. |
| `region` | category | Source region; `Unknown` is retained. |
| `firm_size_category` | category | Source partner-count band (for example, `Medium (5 – 25 partners)`); not employees. |
| `overall_turnover_band` | category | Source `firm_overall_turnover_band`, not exact turnover. |
| `criminal_work_specialisation` | category | Source `firm_specialisation`, criminal-work specialization category. |
| `criminal_legal_aid_fee_income_band` | category | Source `fee_income_band`, legal-aid fee-income band. |
| `agfs_workload` | integer | Source AGFS workload count. AGFS is the Advocates' Graduated Fee Scheme. |
| `agfs_fees_gbp` | decimal GBP | Source AGFS fee amount, nominal. |
| `lgfs_workload` | integer | Source LGFS workload count. LGFS is the Litigators' Graduated Fee Scheme. |
| `lgfs_fees_gbp` | decimal GBP | Source LGFS fee amount, nominal. |
| `cl_workload` | integer | Source CL workload count. |
| `cl_fees_gbp` | decimal GBP | Source CL fee amount, nominal. |
| `vhcc_workload` | integer | Source VHCC workload count; Very High Cost Cases. |
| `vhcc_fees_gbp` | decimal GBP | Source VHCC fee amount, nominal. |
| `cps_fees_gbp` | decimal GBP | Source Crown Prosecution Service (CPS) fees, nominal. |
| `total_claim_workload` | integer | Source `total_workload`, total criminal legal aid workload. |
| `total_claim_fees_gbp` | decimal GBP | Source `total_fees`, total fees, nominal. |
| `joiners` | integer/nullable | Source `joiners`; retained as published. Interpret only alongside Ministry of Justice metadata. |
| `last_active_year` | integer/nullable | Source `last_active_year`; retained as published. `0` is not converted to a calendar year. |
| `returner` | integer/nullable | Source `returner`; retained as published. |

## `legal_aid_stakeholder_metrics.csv`

Grain: one observed financial year. This is a derived descriptive table from `legal_aid_firms_clean.csv`.

| Field | Type | Calculation |
| --- | --- | --- |
| `financial_year` | string | Source period. |
| `firms_with_observation` | integer | Count of distinct pseudonymous `firm_id` values with a source row for the year. Not a count of all operating firms. |
| `medium_source_category_firms` | integer | Distinct firm IDs whose source category begins `Medium` that year (the published band is 5–25 partners). Not a 50–250 employee count. |
| `medium_source_category_share_pct` | decimal percent | Medium source-category firms divided by firms with observation, times 100. |
| `total_claim_workload` | integer | Sum of source total workload for observed firm-year rows. |
| `total_claim_fees_gbp` | decimal GBP | Sum of source total fees in nominal GBP. Not inflation-adjusted. |
| `median_claim_fees_per_firm_gbp` | decimal GBP | Median source total fees across observed firm-year rows. |
| `regions_with_known_value` | integer | Distinct non-empty source regions excluding literal `Unknown`; not a measure of geographic coverage of all firms. |

The three `*_workload` fields are counts/units as defined by the source table; this preparation does not reinterpret what constitutes a case or matter. Confirm each measure against the MOJ's data dictionary before using it in a formal publication.
