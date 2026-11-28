# Companies House corporate-register metrics — data dictionary

File: `data/processed/companies_house_register_metrics.csv`

Source: official Companies House annual statistical workbook, Table A1.

Grain: one United Kingdom aggregate observation per financial year, 2016–17 through 2025–26.
All count fields are integer counts as published. No normalization, imputation, or rounding is applied.

| Field | Type | Definition and guardrail |
| --- | --- | --- |
| `financial_year` | string | Companies House financial year. Table A1 series is 2016–17 to 2025–26. |
| `companies_total_register_end` | integer | Companies on the register at year end. This includes companies in liquidation and in course of dissolution. It is not an active-trading count. |
| `companies_effective_register_end` | integer | Official Table A1 “Effective number on register at end of period.” Use the source's term; do not infer economic activity. |
| `company_incorporations` | integer | Companies incorporated during the period. Events, not unique active companies at period end. |
| `company_dissolutions` | integer | Companies dissolved during the period. Events during the period. |
| `companies_restored` | integer | Companies restored to the register during the period. Events during the period. |
| `companies_in_liquidation` | integer | Companies recorded as in liquidation at register year end. |
| `companies_in_course_of_dissolution` | integer | Companies recorded as in course of dissolution at register year end. |

## Validation relationship

For each year, the source table reconciles:

`companies_total_register_end − companies_effective_register_end = companies_in_liquidation + companies_in_course_of_dissolution`.

This is a source consistency check, not a legal conclusion about a company's status or whether it is trading. All 70 annual metric cells are checked by `scripts/data/validate_round1_dashboard.py` against Table A1.

## Interpretation limits

The series is aggregate UK register context for companies under the Companies Act 2006. Channel Islands and Isle of Man companies are excluded. Values can differ slightly from other Companies House products due to scope and extraction timing. It contains no entity-level or law-firm-specific observations and cannot substantiate the customer segment, client demand, CompanyScope performance, ROI, or operational efficiency.
