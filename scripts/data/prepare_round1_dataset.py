"""Extract the documented Companies House Table A1 annual indicators."""
from __future__ import annotations

import argparse
import csv
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data/raw/Companies_register_activities_April_2025_to_March_2026.xlsx"
OUTPUT = ROOT / "data/processed/companies_house_register_metrics.csv"
NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "p": "http://schemas.openxmlformats.org/package/2006/relationships",
}
FIELDS = {
    "financial_year": "string",
    "companies_total_register_end": "integer",
    "companies_effective_register_end": "integer",
    "company_incorporations": "integer",
    "company_dissolutions": "integer",
    "companies_restored": "integer",
    "companies_in_liquidation": "integer",
    "companies_in_course_of_dissolution": "integer",
}
LABELS = {
    12: "companies_total_register_end",
    18: "companies_effective_register_end",
    8: "company_incorporations",
    9: "company_dissolutions",
    10: "companies_restored",
    15: "companies_in_liquidation",
    16: "companies_in_course_of_dissolution",
}


def _shared_strings(archive: zipfile.ZipFile) -> list[str]:
    root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    return ["".join(t.text or "" for t in item.findall(".//m:t", NS)) for item in root]


def _cell_value(cell: ET.Element, strings: list[str]) -> str:
    value = cell.find("m:v", NS)
    if value is None or value.text is None:
        return ""
    if cell.attrib.get("t") == "s":
        return strings[int(value.text)]
    return value.text


def extract_table_a1(path: Path) -> list[dict[str, int | str]]:
    """Read only Table A1 from the official XLSX; no third-party parser needed."""
    with zipfile.ZipFile(path) as archive:
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels}
        sheet = next(s for s in workbook.findall("m:sheets/m:sheet", NS) if s.attrib["name"] == "Table A1")
        target = targets[sheet.attrib[f"{{{NS['r']}}}id"]]
        sheet_path = "xl/" + target.lstrip("/") if not target.startswith("xl/") else target
        strings = _shared_strings(archive)
        root = ET.fromstring(archive.read(sheet_path))

    cellmap: dict[str, str] = {}
    for cell in root.findall(".//m:sheetData/m:row/m:c", NS):
        cellmap[cell.attrib["r"]] = _cell_value(cell, strings)
    # Table A1 explicitly labels its period headings in columns B:K.
    years = [cellmap.get(f"{col}4", "") for col in "BCDEFGHIJK"]
    if years != [f"{year}-{str(year + 1)[-2:]}" for year in range(2016, 2026)]:
        raise ValueError(f"Unexpected Table A1 year headings: {years!r}")
    rows: list[dict[str, int | str]] = []
    for col, year in zip("BCDEFGHIJK", years, strict=True):
        row: dict[str, int | str] = {"financial_year": year}
        for source_row, field in LABELS.items():
            raw = cellmap.get(f"{col}{source_row}", "")
            if not re.fullmatch(r"\d+", raw):
                raise ValueError(f"Unexpected value at {col}{source_row}: {raw!r}")
            row[field] = int(raw)
        # The published total excludes companies in liquidation and course of dissolution
        # from its effective count; this identity is a source consistency check.
        inactive = row["companies_in_liquidation"] + row["companies_in_course_of_dissolution"]
        if row["companies_total_register_end"] - row["companies_effective_register_end"] != inactive:
            raise ValueError(f"Table A1 end-of-year identity does not reconcile for {year}")
        rows.append(row)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    rows = extract_table_a1(args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(FIELDS), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Prepared {len(rows)} annual observations and {len(FIELDS) - 1} indicators: {args.output}")


if __name__ == "__main__":
    main()
