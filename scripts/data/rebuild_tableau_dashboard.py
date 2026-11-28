"""Refresh the existing native Tableau package with the validated Hyper extract.

Requires tableauhyperapi on PYTHONPATH. The workbook package is the input base,
so this only replaces its native Hyper file and preserves all workbook XML.
"""
from __future__ import annotations

import csv
import os
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from tableauhyperapi import (
    Connection,
    CreateMode,
    HyperProcess,
    Inserter,
    Nullability,
    SqlType,
    TableDefinition,
    TableName,
    Telemetry,
)

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data/processed/companies_house_register_metrics.csv"
WORKBOOK = ROOT / "dashboard/companyscope_corporate_register_intelligence.twbx"
HYPER_REL = "Data/Extracts/federated_1diti611k79sw9143ldkd1.hyper"
FIELDS = [
    "financial_year",
    "companies_total_register_end",
    "companies_effective_register_end",
    "company_incorporations",
    "company_dissolutions",
    "companies_restored",
    "companies_in_liquidation",
    "companies_in_course_of_dissolution",
]
MEASURES = FIELDS[1:]


def _read_rows() -> list[dict[str, str]]:
    with SOURCE.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 10 or list(rows[0]) != FIELDS:
        raise ValueError("The processed Companies House metrics CSV has an unexpected shape")
    return rows


def _expected(rows: list[dict[str, str]]) -> list[list[str | int]]:
    return [[row["financial_year"], *[int(row[field]) for field in MEASURES]] for row in rows]


def _create_extract(path: Path, rows: list[dict[str, str]]) -> None:
    definition = TableDefinition(
        TableName("Extract", "Extract"),
        [TableDefinition.Column("financial_year", SqlType.text(), Nullability.NOT_NULLABLE)]
        + [
            TableDefinition.Column(field, SqlType.big_int(), Nullability.NOT_NULLABLE)
            for field in MEASURES
        ],
    )
    with (
        HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as process,
        Connection(process.endpoint, str(path), CreateMode.CREATE_AND_REPLACE) as connection,
    ):
        connection.catalog.create_schema("Extract")
        connection.catalog.create_table(definition)
        with Inserter(connection, definition) as inserter:
            inserter.add_rows(_expected(rows))
            inserter.execute()


def _verify_extract(path: Path, rows: list[dict[str, str]]) -> None:
    with (
        HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as process,
        Connection(process.endpoint, str(path), CreateMode.NONE) as connection,
    ):
        tables = connection.catalog.get_table_names("Extract")
        if [table.name.unescaped for table in tables] != ["Extract"]:
            raise ValueError(f"Unexpected Hyper extract tables: {tables!r}")
        actual = connection.execute_list_query(
            'SELECT * FROM "Extract"."Extract" ORDER BY "financial_year"'
        )
    if actual != _expected(rows):
        raise ValueError("Packaged Hyper values differ from the processed CSV")


def _verify_package(path: Path, rows: list[dict[str, str]]) -> None:
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Tableau package archive integrity check failed")
        hyper_files = [name for name in archive.namelist() if name.endswith(".hyper")]
        twb_files = [name for name in archive.namelist() if name.endswith(".twb")]
        if hyper_files != [HYPER_REL] or len(twb_files) != 1:
            raise ValueError("Workbook must contain one native TWB and one packaged Hyper extract")
        xml = archive.read(twb_files[0]).decode("utf-8")
        root = ET.fromstring(xml)
        ns = {"t": "http://tableau.com/xml/workbook"}
        if len(root.findall("./worksheets/worksheet", ns)) != 7:
            raise ValueError("Workbook must retain seven metric worksheets")
        if len(root.findall("./dashboards/dashboard", ns)) != 1:
            raise ValueError("Workbook must retain its dashboard")
        required = (
            "companies_total_register_end",
            "companies_effective_register_end",
            "company_incorporations",
            "company_dissolutions",
            "companies_restored",
            "companies_in_liquidation",
            "companies_in_course_of_dissolution",
        )
        if any(field not in xml for field in required):
            raise ValueError("Workbook XML is missing a documented corporate-register metric")
        for row in rows[-1:]:
            for field in MEASURES:
                if f'{int(row[field]):,}' not in xml:
                    raise ValueError(f"Latest-year KPI is missing from workbook: {field}")
        if 'rows-inserted="10"' not in xml:
            raise ValueError("Workbook's extract metadata does not record ten annual rows")


def main() -> None:
    rows = _read_rows()
    WORKBOOK.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="companyscope-tableau-") as temp:
        hyper_path = Path(temp) / Path(HYPER_REL).name
        _create_extract(hyper_path, rows)
        _verify_extract(hyper_path, rows)
        with zipfile.ZipFile(WORKBOOK) as current:
            members = {name: current.read(name) for name in current.namelist()}
        members[HYPER_REL] = hyper_path.read_bytes()
        fd, temp_name = tempfile.mkstemp(prefix="tableau-refresh-", dir=WORKBOOK.parent)
        os.close(fd)
        try:
            with zipfile.ZipFile(temp_name, "w", compression=zipfile.ZIP_DEFLATED) as output:
                for name, payload in members.items():
                    output.writestr(name, payload)
            _verify_package(Path(temp_name), rows)
            os.replace(temp_name, WORKBOOK)
        except Exception:
            Path(temp_name).unlink(missing_ok=True)
            raise
    _verify_package(WORKBOOK, rows)
    print(f"Refreshed {WORKBOOK}")
    print(f"Verified {len(rows)} annual rows × {len(MEASURES)} metrics against the source CSV.")


if __name__ == "__main__":
    main()
