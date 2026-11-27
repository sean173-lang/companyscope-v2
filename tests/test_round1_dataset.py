from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

import pytest

from scripts.data.prepare_round1_dataset import build_metrics, parse_number, read_source

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/criminal_legal_aid_solicitor_firms_2025.csv"


def test_numeric_parser_handles_currency_and_missing_values() -> None:
    assert parse_number("£1,234.50") == Decimal("1234.50")
    assert parse_number("1,234", integer=True) == 1234
    assert parse_number("NA") is None


def test_source_extract_is_firm_only_and_unique_by_firm_year() -> None:
    with SOURCE.open(encoding="utf-8-sig", newline="") as file:
        source_fields = set(next(csv.reader(file)))
    assert not source_fields.intersection(
        {"name", "email", "telephone", "address", "age", "gender", "ethnicity", "disability"}
    )
    rows = read_source(SOURCE)
    assert len(rows) == 13_881
    assert len({(row["firm_id"], row["financial_year"]) for row in rows}) == len(rows)
    assert {row["financial_year"] for row in rows} == {
        "2014-15", "2015-16", "2016-17", "2017-18", "2018-19", "2019-20",
        "2020-21", "2021-22", "2022-23", "2023-24", "2024-25",
    }
    assert all("@" not in str(row["firm_id"]) for row in rows)


def test_stakeholder_metrics_are_deterministic_and_seven_measures_wide() -> None:
    metrics = build_metrics(read_source(SOURCE))
    assert len(metrics) == 11
    assert list(metrics[0]) == [
        "financial_year",
        "firms_with_observation",
        "medium_source_category_firms",
        "medium_source_category_share_pct",
        "total_claim_workload",
        "total_claim_fees_gbp",
        "median_claim_fees_per_firm_gbp",
        "regions_with_known_value",
    ]
    assert metrics[0]["firms_with_observation"] == 1457
    assert metrics[0]["total_claim_fees_gbp"] == Decimal("712217082.00")
    assert metrics[-1]["financial_year"] == "2024-25"


def test_duplicate_firm_year_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "duplicate.csv"
    fields = [
        "firm_id", "financial_year", "constitution_type", "region", "firm_size_category",
        "overall_turnover_band", "criminal_work_specialisation", "criminal_legal_aid_fee_income_band",
        "agfs_workload", "lgfs_workload", "cl_workload", "vhcc_workload", "total_claim_workload",
        "joiners", "last_active_year", "returner", "agfs_fees_gbp", "lgfs_fees_gbp", "cl_fees_gbp",
        "vhcc_fees_gbp", "cps_fees_gbp", "total_claim_fees_gbp",
    ]
    values = {field: "0" for field in fields}
    values.update({"firm_id": "FRM1", "financial_year": "2024-25"})
    with source.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerow(values)
        writer.writerow(values)
    with pytest.raises(ValueError, match="Duplicate firm-year"):
        read_source(source)
