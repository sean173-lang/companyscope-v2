"""Prepare the public criminal legal aid solicitor-firm dataset for analysis.

Uses only Python's standard library. The source file is downloaded separately;
this script never contacts external services and never invents or imputes rows.
"""

from __future__ import annotations

import argparse
import csv
import statistics
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = ROOT / "data/raw/criminal_legal_aid_solicitor_firms_2025.csv"
DEFAULT_OUTPUT = ROOT / "data/processed"

FIELDS = {
    "firm_id": "firm_id",
    "financial_year": "financial_year",
    "constitution_type": "constitution_type",
    "region": "region",
    "firm_size_category": "firm_size_category",
    "overall_turnover_band": "overall_turnover_band",
    "criminal_work_specialisation": "criminal_work_specialisation",
    "criminal_legal_aid_fee_income_band": "criminal_legal_aid_fee_income_band",
}
WORKLOAD_FIELDS = {
    "agfs_workload": "agfs_workload",
    "lgfs_workload": "lgfs_workload",
    "cl_workload": "cl_workload",
    "vhcc_workload": "vhcc_workload",
    "total_claim_workload": "total_claim_workload",
    "joiners": "joiners",
    "last_active_year": "last_active_year",
    "returner": "returner",
}
FEE_FIELDS = {
    "agfs_fees_gbp": "agfs_fees_gbp",
    "lgfs_fees_gbp": "lgfs_fees_gbp",
    "cl_fees_gbp": "cl_fees_gbp",
    "vhcc_fees_gbp": "vhcc_fees_gbp",
    "cps_fees_gbp": "cps_fees_gbp",
    "total_claim_fees_gbp": "total_claim_fees_gbp",
}
EXPECTED_SOURCE_FIELDS = set(FIELDS) | set(WORKLOAD_FIELDS) | set(FEE_FIELDS)


def parse_number(value: str, *, integer: bool = False) -> int | Decimal | None:
    cleaned = value.strip().replace("£", "").replace(",", "")
    if not cleaned or cleaned.upper() in {"NA", "N/A", "NULL"}:
        return None
    try:
        number = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Unexpected numeric value: {value!r}") from exc
    if integer:
        if number != number.to_integral_value():
            raise ValueError(f"Expected whole number: {value!r}")
        return int(number)
    return number.quantize(Decimal("0.01"))


def read_source(source: Path) -> list[dict[str, object]]:
    with source.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = EXPECTED_SOURCE_FIELDS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Source is missing expected columns: {', '.join(sorted(missing))}")
        rows: list[dict[str, object]] = []
        seen: set[tuple[str, str]] = set()
        for source_row in reader:
            firm_id = source_row["firm_id"].strip()
            financial_year = source_row["financial_year"].strip()
            if not firm_id or not financial_year:
                raise ValueError("Source contains an empty firm ID or financial year")
            key = (firm_id, financial_year)
            if key in seen:
                raise ValueError(f"Duplicate firm-year source record: {key}")
            seen.add(key)
            row: dict[str, object] = {
                output: source_row[original].strip() or None
                for original, output in FIELDS.items()
            }
            row["firm_id"] = firm_id
            row["financial_year"] = financial_year
            for original, output in WORKLOAD_FIELDS.items():
                row[output] = parse_number(source_row[original], integer=True)
            for original, output in FEE_FIELDS.items():
                row[output] = parse_number(source_row[original])
            rows.append(row)
    return rows


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="raise", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def build_metrics(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    by_year: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        by_year[str(row["financial_year"])].append(row)

    metrics: list[dict[str, object]] = []
    for year, year_rows in sorted(by_year.items()):
        firm_count = len({row["firm_id"] for row in year_rows})
        medium_count = len(
            {
                row["firm_id"]
                for row in year_rows
                if str(row["firm_size_category"] or "").lower().startswith("medium")
            }
        )
        fees = [
            row["total_claim_fees_gbp"]
            for row in year_rows
            if isinstance(row["total_claim_fees_gbp"], Decimal)
        ]
        metrics.append(
            {
                "financial_year": year,
                "firms_with_observation": firm_count,
                "medium_source_category_firms": medium_count,
                "medium_source_category_share_pct": (
                    (Decimal(medium_count) * 100 / Decimal(firm_count)).quantize(Decimal("0.01"))
                    if firm_count
                    else None
                ),
                "total_claim_workload": sum(
                    int(row["total_claim_workload"] or 0) for row in year_rows
                ),
                "total_claim_fees_gbp": sum(fees, Decimal(0)).quantize(Decimal("0.01")),
                "median_claim_fees_per_firm_gbp": (
                    Decimal(str(statistics.median(fees))).quantize(Decimal("0.01"))
                    if fees
                    else None
                ),
                "regions_with_known_value": len(
                    {
                        row["region"]
                        for row in year_rows
                        if row["region"] and row["region"] != "Unknown"
                    }
                ),
            }
        )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    rows = read_source(args.source)
    metrics = build_metrics(rows)
    firm_fields = [*FIELDS.values(), *WORKLOAD_FIELDS.values(), *FEE_FIELDS.values()]
    metric_fields = list(metrics[0]) if metrics else []
    write_csv(args.output_dir / "legal_aid_firms_clean.csv", rows, firm_fields)
    write_csv(args.output_dir / "legal_aid_stakeholder_metrics.csv", metrics, metric_fields)
    print(f"Prepared {len(rows):,} firm-year observations across {len(metrics)} financial years.")
    print(f"Clean firm-year data: {args.output_dir / 'legal_aid_firms_clean.csv'}")
    print(f"Stakeholder metrics: {args.output_dir / 'legal_aid_stakeholder_metrics.csv'}")


if __name__ == "__main__":
    main()
