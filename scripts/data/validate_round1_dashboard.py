"""Check the seven dashboard indicators against official Companies House Table A1."""
from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

from prepare_round1_dataset import FIELDS, SOURCE, extract_table_a1

ROOT = Path(__file__).resolve().parents[2]
METRICS = ROOT / "data/processed/companies_house_register_metrics.csv"


def main() -> None:
    with METRICS.open(encoding="utf-8", newline="") as handle:
        stored = list(csv.DictReader(handle))
    official = extract_table_a1(SOURCE)
    assert len(stored) == len(official) == 10
    value_count = 0
    for saved, source_row in zip(stored, official, strict=True):
        for field in FIELDS:
            assert str(source_row[field]) == saved[field], (
                f"{saved['financial_year']} {field}: {saved[field]} != {source_row[field]}"
            )
            if field != "financial_year":
                value_count += 1

    previous, latest = stored[-2], stored[-1]
    print(f"Verified {value_count} metric values against source Table A1 across 10 years.")
    print(f"2025-26 register end: {int(latest['companies_total_register_end']):,}")
    print(f"2025-26 effective register: {int(latest['companies_effective_register_end']):,}")
    print(f"2025-26 incorporations: {int(latest['company_incorporations']):,}")
    print(f"2025-26 dissolutions: {int(latest['company_dissolutions']):,}")
    for metric in (
        "companies_total_register_end", "companies_effective_register_end",
        "company_incorporations", "company_dissolutions", "companies_restored",
        "companies_in_liquidation", "companies_in_course_of_dissolution",
    ):
        old, new = int(previous[metric]), int(latest[metric])
        pct = (Decimal(new - old) / Decimal(old) * 100)
        print(f"  {metric}: {new-old:+,} ({pct:+.2f}%)")


if __name__ == "__main__":
    main()
