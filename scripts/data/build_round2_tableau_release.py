"""Rebuild the approved Round 2 Tableau package from retained local data.

This refreshes the packaged Hyper extract and worksheet adapter while preserving
the approved workbook's Tableau-authored XML, dashboard layout and filters.
It makes no provider, database or Tableau service requests.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import io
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
WORKBOOK = ROOT / "dashboard/companyscope_round2_performance.twbx"
FULL_DATA = ROOT / "dashboard/companyscope_performance_dashboard_data.csv"
BUILDER_PATH = ROOT / "scripts/data/build_round2_tableau_dashboard.py"
CHART_CSV = "Data/companyscope_round2_tableau_chart_data.csv"
VIEWS = [
    "Business value benchmark",
    "ROI scenarios",
    "Execution latency",
    "Saved finding dispositions",
    "Deterministic evaluation",
    "Model token consumption",
    "Calculated model cost",
]
METRICS = {
    "Business value benchmark": "companies_total_register_end",
    "ROI scenarios": "companies_effective_register_end",
    "Execution latency": "company_incorporations",
    "Saved finding dispositions": "company_dissolutions",
    "Deterministic evaluation": "companies_restored",
    "Model token consumption": "companies_in_liquidation",
    "Calculated model cost": "companies_in_course_of_dissolution",
}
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
DS_NAME = "federated.1diti611k79sw9143ldkd1pc3b4t"
USER_NS = "http://www.tableausoftware.com/xml/user"
ET.register_namespace("user", USER_NS)


def _read_research_rows() -> list[dict[str, str]]:
    spec = importlib.util.spec_from_file_location("round2_dashboard_source", BUILDER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load the existing Round 2 data builder")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module._make_chart_rows()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _pretty_label(view: str, label: str, series: str) -> str:
    if view == "ROI scenarios":
        short = {
            "Conservative": "Cons.",
            "Optimistic": "Optim.",
            "Benchmark-based illustration": "Benchmark",
        }.get(label, label)
        return f"{short} · {series.replace(' months', 'm')}"
    if view == "Model token consumption":
        day = "27 Nov" if "2026-11-27" in label else "28 Nov"
        state = "not persisted" if "persistence failed" in label else "persisted"
        return f"{day} · {state} · {series}"
    if view == "Calculated model cost":
        return "27 Nov · not persisted" if "2026-11-27" in label else "28 Nov · persisted"
    if view == "Execution latency" and label.startswith("Greggs"):
        return "Greggs · LangSmith backend"
    if view == "Deterministic evaluation":
        for prefix in ("Historical baseline · ", "Current engine · ", "Expanded checks · "):
            label = label.replace(prefix, prefix.split()[0] + " ")
    return label


def _make_adapter(
    source_rows: list[dict[str, str]],
) -> tuple[list[dict[str, str | float | None]], dict[str, list[str]]]:
    adapter: list[dict[str, str | float | None]] = []
    categories = {view: [] for view in VIEWS}
    for row in source_rows:
        view = row["dashboard_view"]
        label = _pretty_label(view, row["label"], row["series"])
        value = float(row["value"])
        if view == "Execution latency":
            value /= 1000
        elif view == "Calculated model cost":
            value /= 1_000_000
        if label not in categories[view]:
            categories[view].append(label)
        mapped: dict[str, str | float | None] = {field: None for field in FIELDS[1:]}
        mapped["financial_year"] = label
        mapped[METRICS[view]] = value
        adapter.append(mapped)
    if len(adapter) != 28:
        raise ValueError(f"Expected 28 observations in the approved dashboard source, got {len(adapter)}")
    return adapter, categories


def _write_adapter(path: Path, rows: list[dict[str, str | float | None]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _create_hyper(path: Path, rows: list[dict[str, str | float | None]]) -> None:
    columns = [
        TableDefinition.Column("financial_year", SqlType.text(), Nullability.NOT_NULLABLE),
        *[
            TableDefinition.Column(field, SqlType.double(), Nullability.NULLABLE)
            for field in FIELDS[1:]
        ],
    ]
    definition = TableDefinition(TableName("Extract", "Extract"), columns)
    values = [[row[field] for field in FIELDS] for row in rows]
    with (
        HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as process,
        Connection(process.endpoint, str(path), CreateMode.CREATE_AND_REPLACE) as connection,
    ):
        connection.catalog.create_schema("Extract")
        connection.catalog.create_table(definition)
        with Inserter(connection, definition) as inserter:
            inserter.add_rows(values)
            inserter.execute()


def _replace_filter(sheet: ET.Element, labels: list[str]) -> None:
    filter_node = sheet.find("./table/view/filter")
    if filter_node is None:
        raise ValueError(f"Worksheet {sheet.get('name')!r} has no observation filter")
    for child in list(filter_node):
        filter_node.remove(child)
    union = ET.SubElement(
        filter_node,
        "groupfilter",
        {
            "function": "union",
            f"{{{USER_NS}}}ui-domain": "relevant",
            f"{{{USER_NS}}}ui-enumeration": "inclusive",
            f"{{{USER_NS}}}ui-marker": "enumerate",
        },
    )
    for label in labels:
        ET.SubElement(
            union,
            "groupfilter",
            {
                "function": "member",
                "member": f'"{label}"',
                "level": "[none:financial_year:nk]",
            },
        )


def _update_workbook_xml(
    raw: bytes,
    categories: dict[str, list[str]],
) -> bytes:
    root = ET.fromstring(raw)
    sheets = root.findall("./worksheets/worksheet")
    if len(sheets) != 7:
        raise ValueError("The approved dashboard template must contain seven worksheets")
    for view, sheet in zip(VIEWS, sheets, strict=True):
        _replace_filter(sheet, categories[view])

    ds = root.find(f"./datasources/datasource[@name='{DS_NAME}']")
    if ds is None:
        raise ValueError("The approved dashboard datasource was not found")
    for textscan in ds.findall(".//connection[@class='textscan']"):
        textscan.set("filename", Path(CHART_CSV).name)
        textscan.set("directory", "Data")
    for relation in ds.findall(".//relation"):
        if relation.get("connection", "").startswith("textscan."):
            relation.set("name", Path(CHART_CSV).name)
            relation.set("table", "[companyscope_round2_tableau_chart_data#csv]")

    dashboard = root.find("./dashboards/dashboard")
    if dashboard is None:
        raise ValueError("The approved dashboard layout was not found")
    benchmark_rows = _read_csv(ROOT / "benchmark/round2_greggs_20261202_results.csv")
    benchmark_map = {(row["method"], row["measure"]): float(row["value"]) for row in benchmark_rows}
    roi_rows = _read_csv(ROOT / "dashboard/round2_roi_scenarios.csv")
    roi_map = {
        (row["scenario"], row["horizon_months"]): row
        for row in roi_rows
    }
    tesco_snapshot = __import__("json").loads(
        (ROOT / "docs/evidence/tesco_plc_20261128T075724Z.json").read_text(encoding="utf-8")
    )
    trace = next(
        row
        for row in _read_csv(ROOT / "langsmith/trace_evidence.csv")
        if row["trace_id"] == "329cf833-c718-4b95-8ada-f13379daab7a"
    )
    metrics = [
        (104, f"{benchmark_map[('Comparison', 'time_saved')]:g} min"),
        (106, f"{benchmark_map[('Comparison', 'time_reduction')]:.2f}%"),
        (108, f"€{float(roi_map[('Benchmark-based illustration', '12')]['labor_value_eur']):,.0f}"),
        (110, f"{float(roi_map[('Benchmark-based illustration', '12')]['net_roi_percent']):+.2f}%"),
        (112, f"{float(roi_map[('Benchmark-based illustration', '36')]['net_roi_percent']):+.2f}%"),
        (114, f"{float(trace['backend_duration_seconds']):.3f} s"),
        (
            116,
            f"{tesco_snapshot['verification_state_counts']['supported']} / "
            f"{tesco_snapshot['verification_state_counts']['unverified']}",
        ),
    ]
    for zone_id, value in metrics:
        zone = dashboard.find(f".//zone[@id='{zone_id}']/formatted-text/run")
        if zone is not None:
            zone.text = value

    descriptions = {
        140: "time saved · reported · n=1",
        141: "reduction · reported · n=1",
        142: "gross value · assumptions",
        143: "12-month net ROI · modeled",
        144: "36-month net ROI · modeled",
        145: "Greggs backend trace · separate",
        146: "Tesco saved report · S / U",
    }
    for zone_id, description in descriptions.items():
        run = dashboard.find(f".//zone[@id='{zone_id}']/formatted-text/run")
        if run is not None:
            run.text = description

    count_text = (
        f"Evidence labels · provenance matters | Tesco saved report: "
        f"{tesco_snapshot['verification_state_counts']['supported']} Supported / "
        f"{tesco_snapshot['verification_state_counts']['unverified']} Unverified. "
        f"Separate Greggs LangSmith trace: {trace['supported_findings']} Supported / "
        f"{trace['unverified_findings']} Unverified. These are stored classifications, "
        "not factual accuracy or semantic-verification scores."
    )
    summary = dashboard.find(".//zone[@id='118']/formatted-text/run[2]")
    if summary is not None:
        summary.text = count_text

    footer_benchmark = dashboard.find(".//zone[@id='147']/formatted-text/run")
    if footer_benchmark is not None:
        gross_value = float(
            roi_map[("Benchmark-based illustration", "12")]["labor_value_eur"]
        )
        footer_benchmark.text = (
            "Benchmark: Greggs founder-reported one task (n=1), not independently "
            "quality-validated. "
            f"€{gross_value:,.0f} is potential annual gross labor value under assumed "
            "€50/hour and 100 checks/month; it is not net ROI."
        )
    footer_evidence = dashboard.find(".//zone[@id='148']/formatted-text/run")
    if footer_evidence is not None:
        footer_evidence.text = (
            "Evidence labels: Tesco saved report, "
            f"{tesco_snapshot['verification_state_counts']['supported']} Supported / "
            f"{tesco_snapshot['verification_state_counts']['unverified']} Unverified; "
            "Greggs LangSmith trace, "
            f"{trace['supported_findings']} Supported / {trace['unverified_findings']} "
            "Unverified. Labels are not accuracy or semantic verification. The "
            f"{float(trace['backend_duration_seconds']):.3f}-second trace is not proven "
            "to be the timed 24-second run."
        )

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _build(output_path: Path) -> None:
    source_rows = _read_research_rows()
    adapter_rows, categories = _make_adapter(source_rows)
    if not FULL_DATA.exists():
        raise FileNotFoundError(FULL_DATA)
    with zipfile.ZipFile(WORKBOOK) as template:
        workbook_names = [name for name in template.namelist() if name.endswith(".twb")]
        hyper_names = [name for name in template.namelist() if name.endswith(".hyper")]
        if len(workbook_names) != 1 or len(hyper_names) != 1:
            raise ValueError("Approved workbook must contain one TWB and one Hyper extract")
        workbook_name, hyper_name = workbook_names[0], hyper_names[0]
        workbook_xml = _update_workbook_xml(
            template.read(workbook_name),
            categories,
        )
        members = {name: template.read(name) for name in template.namelist()}

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix="companyscope-round2-tableau-", dir=output_path.parent
    ) as temp_dir:
        temp = Path(temp_dir)
        adapter_path = temp / Path(CHART_CSV).name
        hyper_path = temp / Path(hyper_name).name
        package_path = temp / "candidate.twbx"
        _write_adapter(adapter_path, adapter_rows)
        _create_hyper(hyper_path, adapter_rows)
        members[workbook_name] = workbook_xml
        members[CHART_CSV] = adapter_path.read_bytes()
        members[hyper_name] = hyper_path.read_bytes()
        full_csv_member = "Data/companyscope_performance_dashboard_data.csv"
        members[full_csv_member] = FULL_DATA.read_bytes()
        with zipfile.ZipFile(package_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, payload in members.items():
                archive.writestr(name, payload)
        _verify(package_path, len(adapter_rows), workbook_name, hyper_name)
        os.replace(package_path, output_path)
    print(f"Built {output_path}")
    print(f"Packaged {len(adapter_rows)} chart observations; source CSV retains {len(source_rows)} records.")


def _verify(path: Path, expected_rows: int, workbook_name: str, hyper_name: str) -> None:
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Tableau archive integrity check failed")
        workbook = ET.fromstring(archive.read(workbook_name))
        if len(workbook.findall("./worksheets/worksheet")) != 7:
            raise ValueError("Expected seven worksheets in the packaged workbook")
        if len(workbook.findall("./dashboards/dashboard")) != 1:
            raise ValueError("Expected one dashboard in the packaged workbook")
        with tempfile.TemporaryDirectory(prefix="companyscope-round2-verify-") as temp_dir:
            hyper_path = Path(temp_dir) / "verify.hyper"
            hyper_path.write_bytes(archive.read(hyper_name))
            with (
                HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as process,
                Connection(process.endpoint, str(hyper_path)) as connection,
            ):
                count = connection.execute_scalar_query('SELECT COUNT(*) FROM "Extract"."Extract"')
        if count != expected_rows:
            raise ValueError(f"Expected {expected_rows} Hyper rows, found {count}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=WORKBOOK,
        help="Output path; use a temporary path to validate before replacing the main workbook.",
    )
    args = parser.parse_args()
    _build(args.output.resolve())


if __name__ == "__main__":
    main()
