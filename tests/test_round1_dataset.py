
from scripts.data.prepare_round1_dataset import FIELDS, SOURCE, extract_table_a1


def test_table_a1_has_ten_annual_rows_and_seven_indicators() -> None:
    rows = extract_table_a1(SOURCE)
    assert len(rows) == 10
    assert list(rows[0]) == list(FIELDS)
    assert rows[0]["financial_year"] == "2016-17"
    assert rows[-1]["financial_year"] == "2025-26"


def test_latest_year_values_match_published_table_a1() -> None:
    latest = extract_table_a1(SOURCE)[-1]
    assert latest == {
        "financial_year": "2025-26",
        "companies_total_register_end": 5_479_045,
        "companies_effective_register_end": 4_930_634,
        "company_incorporations": 815_277,
        "company_dissolutions": 787_120,
        "companies_restored": 6_951,
        "companies_in_liquidation": 109_421,
        "companies_in_course_of_dissolution": 438_990,
    }


def test_register_total_reconciles_with_effective_and_excluded_statuses() -> None:
    for row in extract_table_a1(SOURCE):
        assert row["companies_total_register_end"] - row["companies_effective_register_end"] == (
            row["companies_in_liquidation"] + row["companies_in_course_of_dissolution"]
        )


def test_source_is_committed_official_workbook() -> None:
    assert SOURCE.is_file()
    assert SOURCE.stat().st_size > 100_000
