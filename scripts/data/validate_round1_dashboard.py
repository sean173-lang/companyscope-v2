"""Independently reconcile the Tableau dashboard figures to both CSV files."""

from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIRM_FILE = ROOT / "data/processed/legal_aid_firms_clean.csv"
METRICS_FILE = ROOT / "data/processed/legal_aid_stakeholder_metrics.csv"
MONEY_QUANTUM = Decimal("0.01")
PERCENT_QUANTUM = Decimal("0.01")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def derive_metrics(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    by_year: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_year[row["financial_year"]].append(row)

    calculated: list[dict[str, str]] = []
    for year, year_rows in sorted(by_year.items()):
        firms = {row["firm_id"] for row in year_rows}
        medium_firms = {
            row["firm_id"]
            for row in year_rows
            if row["firm_size_category"].strip().lower().startswith("medium")
        }
        fee_values = [
            Decimal(row["total_claim_fees_gbp"])
            for row in year_rows
            if row["total_claim_fees_gbp"].strip()
        ]
        total_fees = sum(fee_values, Decimal(0)).quantize(MONEY_QUANTUM)
        median_fees = Decimal(str(statistics.median(fee_values))).quantize(MONEY_QUANTUM)
        known_regions = {
            row["region"]
            for row in year_rows
            if row["region"].strip() and row["region"] != "Unknown"
        }
        calculated.append(
            {
                "financial_year": year,
                "firms_with_observation": str(len(firms)),
                "medium_source_category_firms": str(len(medium_firms)),
                "medium_source_category_share_pct": str(
                    (Decimal(len(medium_firms)) * 100 / Decimal(len(firms))).quantize(
                        PERCENT_QUANTUM
                    )
                ),
                "total_claim_workload": str(
                    sum(int(row["total_claim_workload"]) for row in year_rows)
                ),
                "total_claim_fees_gbp": str(total_fees),
                "median_claim_fees_per_firm_gbp": str(median_fees),
                "regions_with_known_value": str(len(known_regions)),
            }
        )
    return calculated


def main() -> None:
    firm_rows = read_csv(FIRM_FILE)
    published_metrics = read_csv(METRICS_FILE)
    calculated_metrics = derive_metrics(firm_rows)
    assert len(firm_rows) == 13_881, f"Unexpected firm-year row count: {len(firm_rows)}"
    assert len(published_metrics) == len(calculated_metrics) == 11

    checked_values = 0
    for expected, calculated in zip(published_metrics, calculated_metrics, strict=True):
        assert expected["financial_year"] == calculated["financial_year"]
        for metric, actual in calculated.items():
            assert expected[metric] == actual, (
                f"{expected['financial_year']} {metric}: "
                f"stored {expected[metric]} != recomputed {actual}"
            )
            if metric != "financial_year":
                checked_values += 1

    prior, latest = published_metrics[-2], published_metrics[-1]
    percent_change = (
        lambda field: (Decimal(latest[field]) - Decimal(prior[field]))
        / Decimal(prior[field])
        * 100
    )
    print(f"Verified {checked_values} annual metric values across {len(published_metrics)} years.")
    print(f"2024-25 firms with observation: {latest['firms_with_observation']}")
    print(f"2024-25 source-medium firms/share: {latest['medium_source_category_firms']} / {latest['medium_source_category_share_pct']}%")
    print(f"2024-25 workload: {latest['total_claim_workload']}")
    print(f"2024-25 total nominal fees GBP: {latest['total_claim_fees_gbp']}")
    print(f"2024-25 median nominal fees GBP: {latest['median_claim_fees_per_firm_gbp']}")
    print(f"2024-25 known regions: {latest['regions_with_known_value']}")
    print("2023-24 to 2024-25 descriptive comparisons:")
    for metric in (
        "firms_with_observation",
        "medium_source_category_firms",
        "total_claim_workload",
        "total_claim_fees_gbp",
        "median_claim_fees_per_firm_gbp",
    ):
        difference = Decimal(latest[metric]) - Decimal(prior[metric])
        print(f"  {metric}: {difference:+,.2f} ({percent_change(metric):+.2f}%)")
    share_change = Decimal(latest["medium_source_category_share_pct"]) - Decimal(
        prior["medium_source_category_share_pct"]
    )
    print(f"  medium_source_category_share_pct: {share_change:+.2f} percentage points")
    print(
        "  regions_with_known_value: "
        f"{int(latest['regions_with_known_value']) - int(prior['regions_with_known_value']):+d}"
    )


if __name__ == "__main__":
    main()
