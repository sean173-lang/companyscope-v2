"""Build the Round 2 Tableau package from retained research and evaluation data.

This reuses the Round 1 workbook's Tableau XML layout and packaged-Hyper pattern.
Only the existing Tableau Hyper API in /tmp/companyscope-tableau-deps is required.
"""
from __future__ import annotations

import csv
import hashlib
import math
import os
import tempfile
import uuid
import zipfile
from decimal import Decimal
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
ROUND1 = ROOT / "dashboard/companyscope_corporate_register_intelligence.twbx"
OUTPUT = ROOT / "dashboard/companyscope_round2_performance.twbx"
SAVED_RUNS = ROOT / "dashboard/companyscope_saved_research_runs.csv"
LATENCIES = ROOT / "dashboard/companyscope_provider_latencies.csv"
LANGSMITH_TRACES = ROOT / "langsmith/trace_evidence.csv"
EVALUATION = ROOT / "dashboard/companyscope_deterministic_evaluation_summary.csv"
ROI = ROOT / "dashboard/round2_roi_scenarios.csv"
BENCHMARK = ROOT / "benchmark/round2_greggs_20261202_results.csv"
LATEST_EVIDENCE = ROOT / "docs/evidence/tesco_plc_20261128T075724Z.json"
HYPER_REL = "Data/Extracts/companyscope_round2_performance.hyper"
CSV_REL = "Data/companyscope_performance_dashboard_data.csv"
WORKBOOK_REL = "CompanyScope_Round2_Performance.twb"
DS_NAME = "federated.1diti611k79sw9143ldkd1pc3b4t"
DS_CAPTION = "companyscope_round2_performance"
CONNECTION_NAME = "textscan.14jhkac0c1grti1gs4scd146354y"
CHARTS = {
    "Execution latency": ("Provider and backend durations (milliseconds)", "Bar"),
    "Saved finding dispositions": ("Latest saved report · recorded disposition labels", "Bar"),
    "Deterministic evaluation": ("Synthetic evaluation · deterministic checks only", "Bar"),
    "Model token consumption": ("Recorded model tokens by analysis call", "Bar"),
    "Calculated model cost": ("Calculated token-rate estimate (micro-USD)", "Bar"),
    "ROI scenarios": ("ROI scenarios · assumptions plus one reported timing result", "Bar"),
    "Business value benchmark": ("Greggs PLC · founder-reported timings · n=1", "Bar"),
}
DATA_COLUMNS = [
    ("dashboard_view", "Dashboard View", "string", "dimension", "nominal"),
    ("label", "Observation", "string", "dimension", "nominal"),
    ("series", "Series", "string", "dimension", "nominal"),
    ("value", "Value", "real", "measure", "quantitative"),
    ("unit", "Unit", "string", "dimension", "nominal"),
    ("evidence_type", "Evidence Type", "string", "dimension", "nominal"),
    ("notes", "Interpretation", "string", "dimension", "nominal"),
]
FIELD_NAMES = [item[0] for item in DATA_COLUMNS]


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _chart_row(
    chart: str,
    label: str,
    series: str,
    value: float,
    unit: str,
    evidence_type: str,
    notes: str,
) -> dict[str, str]:
    return {
        "dashboard_view": chart,
        "label": label,
        "series": series,
        "value": str(value),
        "unit": unit,
        "evidence_type": evidence_type,
        "notes": notes,
    }


def _make_chart_rows() -> list[dict[str, str]]:
    runs = _read_csv(SAVED_RUNS)
    completed = [row for row in runs if row["execution_status"] == "succeeded"]
    if len(completed) != 2:
        raise ValueError(f"Expected two persisted saved runs, found {len(completed)}")
    token_runs = [row for row in runs if row["openai_input_tokens"] and row["openai_output_tokens"]]
    if len(token_runs) != 2:
        raise ValueError("Expected exactly two saved OpenAI calls with retained token counts")

    latencies = _read_csv(LATENCIES)
    if len(latencies) != 3 or any(row["data_classification"] != "actual_recorded" for row in latencies):
        raise ValueError("Provider latency dataset must contain the three recorded latest-run stages")

    rows: list[dict[str, str]] = []
    benchmark = _read_csv(BENCHMARK)
    benchmark_values = {(row["method"], row["measure"]): row for row in benchmark}
    required_measurements = [
        ("Manual", "research_duration", "Manual research"),
        ("CompanyScope", "automated_research_duration", "CompanyScope automated"),
        ("CompanyScope", "human_review_effort", "Human review"),
        ("CompanyScope", "combined_assisted_workflow", "Combined assisted workflow"),
        ("Comparison", "time_saved", "Time saved"),
    ]
    for method, measure, label in required_measurements:
        item = benchmark_values[(method, measure)]
        value = float(item["value"])
        if item["unit"] == "seconds":
            value /= 60
        rows.append(
            _chart_row(
                "Business value benchmark",
                label,
                "User-reported · minutes",
                value,
                "minutes",
                item["evidence_type"],
                f"{item['notes']} Greggs PLC (00502851), 2026-12-02; one company/task (n=1).",
            )
        )
    for item in latencies:
        rows.append(
            _chart_row(
                "Execution latency",
                item["provider"],
                item["operation"],
                float(item["latency_ms"]),
                "milliseconds",
                "actual_recorded",
                "Recorded provider latency for one saved Tesco PLC research run on 2026-11-28; not a trend.",
            )
        )

    greggs_trace = next(
        (row for row in _read_csv(LANGSMITH_TRACES) if row["trace_id"] == "329cf833-c718-4b95-8ada-f13379daab7a"),
        None,
    )
    if greggs_trace is None or greggs_trace["backend_duration_seconds"] != "19.194724":
        raise ValueError("Verified Greggs LangSmith trace duration is missing or changed")
    rows.append(
        _chart_row(
            "Execution latency",
            "Greggs · LangSmith backend duration",
            "LangSmith corporate_research trace",
            round(float(greggs_trace["backend_duration_seconds"]) * 1000, 3),
            "milliseconds",
            "actual_recorded",
            "User-inspected LangSmith trace 329cf833-c718-4b95-8ada-f13379daab7a; backend duration 19.194724 seconds. Company identity hash matches lowercase greggs plc. Exact linkage to the separate 24-second end-to-end benchmark run is not independently established.",
        )
    )

    evidence = __import__("json").loads(LATEST_EVIDENCE.read_text(encoding="utf-8"))
    disposition_counts = evidence["verification_state_counts"]
    for state in ("supported", "unverified"):
        if state not in disposition_counts:
            raise ValueError(f"Latest saved report is missing disposition count {state!r}")
        rows.append(
            _chart_row(
                "Saved finding dispositions",
                state.title(),
                "Persisted finding state",
                float(disposition_counts[state]),
                "findings",
                "actual_recorded",
                "Latest saved report's stored disposition label. Quote/source matching alone is not semantic verification.",
            )
        )

    evaluations = _read_csv(EVALUATION)
    eval_by_name = {item["evaluation_set"]: item for item in evaluations}
    historical = eval_by_name["frozen_pre_upgrade_2026-11-28"]
    current = eval_by_name["current_engine_original_10_case"]
    expanded = eval_by_name["current_engine_expanded_13_case"]
    evaluation_rows = [
        (
            "Historical baseline · 4/9",
            float(historical["matched"]) / float(historical["scored_finding_expectations"]) * 100,
            "frozen synthetic original fixture",
            "4/9 disposition expectations matched; no provider/AI calls.",
        ),
        (
            "Current engine · 8/9",
            float(current["matched"]) / float(current["scored_finding_expectations"]) * 100,
            "current synthetic original fixture",
            "8/9 disposition expectations matched; one conservative correct-identity mismatch; no provider/AI calls.",
        ),
        (
            "Expanded checks · 36/36",
            float(expanded["deterministic_checks_matched"])
            / float(expanded["deterministic_checks_total"])
            * 100,
            "current expanded synthetic checks",
            "36/36 deterministic checks across 13 synthetic cases; not semantic or live model accuracy.",
        ),
    ]
    for label, value, series, note in evaluation_rows:
        rows.append(
            _chart_row(
                "Deterministic evaluation",
                label,
                series,
                value,
                "percent of deterministic checks matched",
                "synthetic_deterministic",
                note,
            )
        )

    for run in token_runs:
        label = "2026-11-27 · analysis succeeded; persistence failed" if run["stage"] == "persistence" else "2026-11-28 · research persisted"
        for field, caption in (("openai_input_tokens", "Input"), ("openai_output_tokens", "Output")):
            rows.append(
                _chart_row(
                    "Model token consumption",
                    label,
                    caption,
                    float(run[field]),
                    "tokens",
                    "actual_recorded",
                    "Recorded token count for one OpenAI analysis call. One 2026-11-27 analysis did not persist its report.",
                )
            )
        cost = Decimal(run["openai_estimated_cost_usd"])
        label_cost = cost * Decimal("1000000")
        rows.append(
            _chart_row(
                "Calculated model cost",
                label,
                "Token-rate calculation",
                float(label_cost),
                "micro-USD",
                "calculated_not_billed",
                f"Calculated from saved input/output tokens at standard uncached gpt-4o-mini list prices; USD {cost} estimate, not invoice spend.",
            )
        )

    for item in _read_csv(ROI):
        rows.append(
            _chart_row(
                "ROI scenarios",
                item["scenario"],
                f"{item['horizon_months']} months",
                float(item["net_roi_percent"]),
                "net ROI percent",
                item["data_classification"],
                (
                    f"Potential gross labor value €{float(item['labor_value_eur']):,.0f}; {item['annual_cases_assumption']} checks/year; "
                    f"€{item['labor_value_rate_eur_per_hour_assumption']}/hour. "
                    f"{'Time saving draws on one founder-reported Greggs task; volume, rate and costs are assumptions.' if item['data_classification'] == 'user_reported_measurement_plus_assumptions' else 'All inputs are scenario assumptions.'}"
                ),
            )
        )

    expected = {name for name in CHARTS}
    found = {row["dashboard_view"] for row in rows}
    if found != expected:
        raise ValueError(f"Dashboard data coverage mismatch: {found!r} != {expected!r}")
    return rows


def _write_chart_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELD_NAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _create_hyper(path: Path, rows: list[dict[str, str]]) -> None:
    types = {
        "string": SqlType.text(),
        "real": SqlType.double(),
    }
    definition = TableDefinition(
        TableName("Extract", "Extract"),
        [
            TableDefinition.Column(
                name,
                types[datatype],
                Nullability.NOT_NULLABLE,
            )
            for name, _, datatype, _, _ in DATA_COLUMNS
        ],
    )
    values = [
        [float(row[column]) if column == "value" else row[column] for column in FIELD_NAMES]
        for row in rows
    ]
    with (
        HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as process,
        Connection(process.endpoint, str(path), CreateMode.CREATE_AND_REPLACE) as connection,
    ):
        connection.catalog.create_schema("Extract")
        connection.catalog.create_table(definition)
        with Inserter(connection, definition) as inserter:
            inserter.add_rows(values)
            inserter.execute()


def _verify_hyper(path: Path, rows: list[dict[str, str]]) -> None:
    with (
        HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as process,
        Connection(process.endpoint, str(path), CreateMode.NONE) as connection,
    ):
        actual = connection.execute_list_query(
            'SELECT * FROM "Extract"."Extract" ORDER BY "dashboard_view", "label", "series"'
        )
    expected = [
        tuple(float(row[field]) if field == "value" else row[field] for field in FIELD_NAMES)
        for row in sorted(rows, key=lambda item: (item["dashboard_view"], item["label"], item["series"]))
    ]
    rows_match = len(actual) == len(expected) and all(
        all(
            math.isclose(float(observed), float(wanted), rel_tol=1e-12, abs_tol=1e-12)
            if index == 3
            else observed == wanted
            for index, (observed, wanted) in enumerate(zip(actual_row, expected_row, strict=True))
        )
        for actual_row, expected_row in zip(actual, expected, strict=True)
    )
    if not rows_match:
        raise ValueError("Packaged Hyper rows do not match the performance chart CSV")


def _text(parent: ET.Element, tag: str, value: str | int | float) -> ET.Element:
    child = ET.SubElement(parent, tag)
    child.text = str(value)
    return child


def _caption_column(parent: ET.Element, field: str) -> None:
    caption = next(item[1] for item in DATA_COLUMNS if item[0] == field)
    datatype = next(item[2] for item in DATA_COLUMNS if item[0] == field)
    role = next(item[3] for item in DATA_COLUMNS if item[0] == field)
    kind = next(item[4] for item in DATA_COLUMNS if item[0] == field)
    ET.SubElement(
        parent,
        "column",
        {
            "caption": caption,
            "datatype": datatype,
            "name": f"[{field}]",
            "role": role,
            "type": kind,
        },
    )


def _column_instance(parent: ET.Element, field: str, aggregation: str | None = None) -> None:
    kind = next(item[4] for item in DATA_COLUMNS if item[0] == field)
    if aggregation:
        ET.SubElement(
            parent,
            "column-instance",
            {
                "column": f"[{field}]",
                "derivation": aggregation,
                "name": f"[{aggregation.casefold()}:{field}:qk]",
                "pivot": "key",
                "type": kind,
            },
        )
    else:
        ET.SubElement(
            parent,
            "column-instance",
            {
                "column": f"[{field}]",
                "derivation": "None",
                "name": f"[none:{field}:nk]",
                "pivot": "key",
                "type": kind,
            },
        )


def _make_worksheet(name: str, chart: str) -> ET.Element:
    sheet = ET.Element("worksheet", {"name": name})
    ET.SubElement(
        sheet,
        "repository-location",
        {"derived-from": "", "id": name.replace(" ", ""), "path": "/workbooks/CompanyScope_Round2_Performance", "revision": "1.0"},
    )
    table = ET.SubElement(sheet, "table")
    view = ET.SubElement(table, "view")
    datasources = ET.SubElement(view, "datasources")
    ET.SubElement(datasources, "datasource", {"caption": DS_CAPTION, "name": DS_NAME})
    deps = ET.SubElement(view, "datasource-dependencies", {"datasource": DS_NAME})
    for field in ("dashboard_view", "label", "series", "value"):
        _caption_column(deps, field)
        _column_instance(deps, field, "Sum" if field == "value" else None)
    filter_node = ET.SubElement(
        view,
        "filter",
        {"class": "categorical", "column": f"[{DS_NAME}].[none:dashboard_view:nk]"},
    )
    ET.SubElement(
        filter_node,
        "groupfilter",
        {"function": "member", "member": chart},
    )
    ET.SubElement(view, "aggregation", {"value": "true"})
    ET.SubElement(sheet, "style")
    panes = ET.SubElement(sheet, "panes")
    pane = ET.SubElement(panes, "pane", {"selection-relaxation-option": "selection-relaxation-allow"})
    pane_view = ET.SubElement(pane, "view")
    ET.SubElement(pane_view, "breakdown", {"value": "auto"})
    ET.SubElement(pane, "mark", {"class": "Bar"})
    rows = ET.SubElement(table, "rows")
    rows.text = f"[{DS_NAME}].[sum:value:qk]"
    cols = ET.SubElement(table, "cols")
    cols.text = f"[{DS_NAME}].[none:label:nk]"
    ET.SubElement(sheet, "simple-id", {"uuid": "{" + str(uuid.uuid4()).upper() + "}"})
    return sheet


def _run(formatted: ET.Element, text: str, *, color: str, size: int, bold: bool = False) -> None:
    attrs = {"fontcolor": color, "fontsize": str(size)}
    if bold:
        attrs["bold"] = "true"
    child = ET.SubElement(formatted, "run", attrs)
    child.text = text


def _text_zone(parent: ET.Element, *, x: int, y: int, w: int, h: int, id_: int, lines: list[tuple[str, str, int, bool]], background: str = "#171B29") -> None:
    zone = ET.SubElement(
        parent,
        "zone",
        {"fixed-size": "264", "h": str(h), "id": str(id_), "is-fixed": "true", "type": "text", "w": str(w), "x": str(x), "y": str(y)},
    )
    formatted = ET.SubElement(zone, "formatted-text")
    for text, color, size, bold in lines:
        _run(formatted, text, color=color, size=size, bold=bold)
    style = ET.SubElement(zone, "zone-style")
    for attr, value in (("border-color", "#000000"), ("border-style", "none"), ("border-width", "0"), ("margin", "3"), ("background-color", background)):
        ET.SubElement(style, "format", {"attr": attr, "value": value})


def _make_dashboard() -> ET.Element:
    dashboard = ET.Element("dashboard", {"name": "CompanyScope Performance & Reliability"})
    options = ET.SubElement(dashboard, "layout-options")
    title = ET.SubElement(options, "title")
    title_fmt = ET.SubElement(title, "formatted-text")
    _run(title_fmt, "CompanyScope · Performance & Reliability", color="#F4F4F8", size=18, bold=True)
    _run(title_fmt, "  /  Round 2 executive view", color="#D8B4FE", size=10)
    style = ET.SubElement(dashboard, "style")
    rule = ET.SubElement(style, "style-rule", {"element": "dash-container"})
    ET.SubElement(rule, "format", {"attr": "background-color", "id": "dash-zone_3", "value": "#090B12"})
    ET.SubElement(dashboard, "size", {"maxheight": "1440", "maxwidth": "1440", "minheight": "1440", "minwidth": "1440"})
    sources = ET.SubElement(dashboard, "datasources")
    ET.SubElement(sources, "datasource", {"caption": DS_CAPTION, "name": DS_NAME})
    dependencies = ET.SubElement(dashboard, "datasource-dependencies", {"datasource": DS_NAME})
    for field in ("dashboard_view", "label", "series", "value"):
        _caption_column(dependencies, field)
        _column_instance(dependencies, field, "Sum" if field == "value" else None)
    zones = ET.SubElement(dashboard, "zones")
    root_zone = ET.SubElement(zones, "zone", {"h": "100000", "id": "3", "type": "layout-basic", "w": "100000", "x": "0", "y": "0"})
    _text_zone(
        root_zone,
        x=0,
        y=0,
        w=100000,
        h=4500,
        id_=100,
        lines=[("USER-REPORTED BENCHMARK  ·  SYNTHETIC CHECKS  ·  ILLUSTRATIVE ROI", "#D8B4FE", 10, True)],
        background="#090B12",
    )
    benchmark_rows = _read_csv(BENCHMARK)
    metrics = {(item["method"], item["measure"]): item for item in benchmark_rows}
    annual_gross = next(
        item for item in _read_csv(ROI)
        if item["scenario"] == "Benchmark-based illustration" and item["horizon_months"] == "12"
    )
    reported_errors = metrics[("Review", "errors_or_missing_items_reported")]["value"]
    time_saved = float(metrics[("Comparison", "time_saved")]["value"])
    time_reduction = float(metrics[("Comparison", "time_reduction")]["value"])
    kpis = [
        (f"{time_saved:g} min", "user-reported time saved · Greggs · n=1"),
        (f"{time_reduction:.2f}%", "user-reported time reduction · n=1"),
        (f"€{float(annual_gross['labor_value_eur']):,.0f}", "potential annual gross value · assumed volume/rate"),
        (f"{reported_errors} reported", "items found in review · not accuracy validation"),
    ]
    for i, (number, label) in enumerate(kpis):
        _text_zone(
            root_zone,
            x=i * 25000,
            y=4500,
            w=25000,
            h=9000,
            id_=102 + i * 2,
            lines=[(number, "#D8B4FE" if i < 3 else "#A78BFA", 15, True), (label, "#F4F4F8", 8, False)],
        )
    chart_specs = [
        ("Execution latency", 0, 13500, 50000, 19000, 112),
        ("Saved finding dispositions", 50000, 13500, 50000, 19000, 114),
        ("Deterministic evaluation", 0, 32500, 50000, 19000, 116),
        ("Model token consumption", 50000, 32500, 50000, 19000, 118),
        ("Calculated model cost", 0, 51500, 50000, 19000, 120),
        ("ROI scenarios", 50000, 51500, 50000, 19000, 122),
        ("Business value benchmark", 0, 70500, 50000, 17000, 126),
    ]
    for chart, x, y, w, h, id_ in chart_specs:
        ET.SubElement(root_zone, "zone", {"h": str(h), "id": str(id_), "name": chart, "show-title": "true", "w": str(w), "x": str(x), "y": str(y)})
    _text_zone(
        root_zone,
        x=0,
        y=88500,
        w=100000,
        h=11500,
        id_=124,
        lines=[
            ("READ THIS BEFORE INTERPRETING THE CHARTS", "#D8B4FE", 10, True),
            ("Benchmark: founder-reported Greggs PLC timings, one company/task (n=1); possible familiarity bias; not independently validated. LangSmith independently shows a 19.195-second backend trace, but its linkage to the 24-second timed run is unverified.", "#F4F4F8", 8, False),
            ("Evidence: 3 Supported / 2 Unverified are persisted disposition labels. Exact quote presence or registry attribution does not prove semantic entailment or factual accuracy.", "#A5A8B5", 8, False),
            ("Evaluation: 4/9 historical, 8/9 current and 36/36 expanded are synthetic deterministic checks; zero model calls and no live AI-accuracy score.", "#A5A8B5", 8, False),
            ("€26,600 is potential annual gross labor value at assumed €50/hour and 100 checks/month. Gross value excludes costs; benchmark-based net ROI is shown separately from legacy scenarios.", "#A5A8B5", 8, False),
            ("Zero items reported in one review is not an accuracy rate; independent quality and evidence coverage are NOT MEASURED. Token-rate costs are estimates, not invoices.", "#A5A8B5", 8, False),
        ],
        background="#111522",
    )
    return dashboard


def _make_datasource(root: ET.Element, row_count: int) -> None:
    ds = root.find(f"./datasources/datasource[@name='{DS_NAME}']")
    if ds is None:
        raise ValueError("Round 1 workbook datasource template not found")
    ds.set("caption", DS_CAPTION)
    connection = ds.find("./connection")
    if connection is None:
        raise ValueError("Datasource federated connection template not found")
    named_connections = connection.find("./named-connections")
    if named_connections is None:
        raise ValueError("Named connection template not found")
    named_connection = named_connections.find("./named-connection")
    if named_connection is None:
        raise ValueError("Textscan connection template not found")
    named_connection.set("caption", DS_CAPTION)
    textscan = named_connection.find("./connection")
    if textscan is None:
        raise ValueError("Textscan nested connection not found")
    textscan.set("directory", "Data")
    textscan.set("filename", Path(CSV_REL).name)
    relation = connection.find("./relation")
    if relation is None:
        raise ValueError("Relation template not found")
    relation.set("name", Path(CSV_REL).name)
    relation.set("table", "[companyscope_performance_dashboard_data#csv]")
    relation.set("connection", named_connection.get("name", CONNECTION_NAME))
    columns = relation.find("./columns")
    if columns is None:
        columns = ET.SubElement(relation, "columns")
    columns.attrib.update({"character-set": "UTF-8", "header": "yes", "locale": "en_US", "separator": ","})
    for child in list(columns):
        columns.remove(child)
    csv_types = {"string": "string", "real": "real"}
    for ordinal, (field, _, datatype, _, _) in enumerate(DATA_COLUMNS):
        ET.SubElement(columns, "column", {"datatype": csv_types[datatype], "name": field, "ordinal": str(ordinal)})

    aliases = ds.find("./aliases")
    extract = ds.find("./extract")
    for child in list(ds):
        if child is not aliases and child is not extract and child.tag == "column":
            ds.remove(child)
    table_id = hashlib.sha256(Path(CSV_REL).name.encode()).hexdigest()[:32].upper()
    internal = f"{Path(CSV_REL).name}_{table_id}"
    ET.SubElement(
        ds,
        "column",
        {"caption": Path(CSV_REL).name, "datatype": "table", "name": f"[__tableau_internal_object_id__].[{internal}]", "role": "measure", "type": "quantitative"},
    )
    for field, caption, datatype, role, kind in DATA_COLUMNS:
        ET.SubElement(ds, "column", {"caption": caption, "datatype": datatype, "name": f"[{field}]", "role": role, "type": kind})

    if extract is None:
        raise ValueError("Hyper extract template not found")
    extract.set("count", str(row_count))
    extract.set("object-id", internal)
    hyper_connection = extract.find("./connection")
    if hyper_connection is None:
        raise ValueError("Hyper connection template not found")
    hyper_connection.set("dbname", HYPER_REL)
    hyper_connection.set("tablename", "Extract")
    hyper_connection.set("schema", "Extract")
    hyper_connection.set("update-time", "12/02/2026 12:00:00 PM")
    refresh = hyper_connection.find("./refresh/refresh-event")
    if refresh is not None:
        refresh.set("add-from-file-path", "companyscope_performance_dashboard_data")
        refresh.set("rows-inserted", str(row_count))
        refresh.set("timestamp-start", "2026-12-02 12:00:00.000")
    metadata = hyper_connection.find("./metadata-records")
    if metadata is None:
        metadata = ET.SubElement(hyper_connection, "metadata-records")
    else:
        for child in list(metadata):
            metadata.remove(child)
    remote_types = {"string": "129", "real": "5"}
    for ordinal, (field, _, datatype, _, _) in enumerate(DATA_COLUMNS):
        record = ET.SubElement(metadata, "metadata-record", {"class": "column"})
        for tag, value in (
            ("remote-name", field),
            ("remote-type", remote_types[datatype]),
            ("local-name", f"[{field}]"),
            ("parent-name", "[Extract]"),
            ("remote-alias", field),
            ("ordinal", ordinal),
            ("family", Path(CSV_REL).name),
            ("local-type", datatype),
            ("aggregation", "Sum" if datatype == "real" else "Count"),
            ("approx-count", row_count),
        ):
            _text(record, tag, value)
        ET.SubElement(record, "contains-null").text = "false"
        if datatype == "string":
            ET.SubElement(record, "collation", {"flag": "0", "name": "LEN_RUS"})
        _text(record, "object-id", f"[{internal}]")


def _make_workbook(rows: list[dict[str, str]]) -> bytes:
    with zipfile.ZipFile(ROUND1) as archive:
        root = ET.fromstring(archive.read("CompanyScope_Template.twb"))
        original_members = {name: archive.read(name) for name in archive.namelist() if name != "Data/Extracts/federated_1diti611k79sw9143ldkd1.hyper"}
    repo = root.find("./repository-location")
    if repo is not None:
        repo.set("id", "CompanyScope_Round2_Performance")
        repo.set("derived-from", "")
    _make_datasource(root, len(rows))

    worksheets = root.find("./worksheets")
    if worksheets is None:
        raise ValueError("Workbook has no worksheets node")
    for child in list(worksheets):
        worksheets.remove(child)
    for name, (chart, _) in zip(CHARTS, CHARTS.values(), strict=True):
        worksheets.append(_make_worksheet(name, name))

    dashboards = root.find("./dashboards")
    if dashboards is None:
        dashboards = ET.SubElement(root, "dashboards")
    else:
        for child in list(dashboards):
            dashboards.remove(child)
    dashboards.append(_make_dashboard())

    windows = root.find("./windows")
    if windows is None:
        windows = ET.SubElement(root, "windows")
    else:
        for child in list(windows):
            windows.remove(child)
    window = ET.SubElement(windows, "window", {"class": "dashboard", "maximized": "true", "name": "CompanyScope Performance & Reliability"})
    viewpoints = ET.SubElement(window, "viewpoints")
    for name in CHARTS:
        ET.SubElement(viewpoints, "viewpoint", {"name": name})
    ET.SubElement(window, "active", {"id": "-1"})
    ET.SubElement(window, "simple-id", {"uuid": "{" + str(uuid.uuid4()).upper() + "}"})

    twb = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    with tempfile.TemporaryDirectory(prefix="companyscope-round2-tableau-") as temp:
        temp_path = Path(temp) / Path(HYPER_REL).name
        _create_hyper(temp_path, rows)
        _verify_hyper(temp_path, rows)
        package_path = Path(temp) / OUTPUT.name
        with zipfile.ZipFile(package_path, "w", compression=zipfile.ZIP_DEFLATED) as package:
            for name, payload in original_members.items():
                if name.endswith(".twb"):
                    package.writestr(WORKBOOK_REL, twb)
                else:
                    package.writestr(name, payload)
            package.writestr(CSV_REL, Path("dashboard/companyscope_performance_dashboard_data.csv").read_bytes())
            package.write(temp_path, HYPER_REL)
        _verify_package(package_path, rows)
        return package_path.read_bytes()


def _verify_package(path: Path, rows: list[dict[str, str]]) -> None:
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Tableau package has a corrupt archive member")
        names = archive.namelist()
        if names.count(WORKBOOK_REL) != 1 or names.count(HYPER_REL) != 1 or names.count(CSV_REL) != 1:
            raise ValueError("Round 2 package must have one workbook, Hyper extract, and source CSV")
        root = ET.fromstring(archive.read(WORKBOOK_REL))
        names_in_workbook = [item.get("name") for item in root.findall("./worksheets/worksheet")]
        if names_in_workbook != list(CHARTS):
            raise ValueError(f"Unexpected worksheets: {names_in_workbook!r}")
        dashboards = root.findall("./dashboards/dashboard")
        if len(dashboards) != 1 or dashboards[0].get("name") != "CompanyScope Performance & Reliability":
            raise ValueError("Expected one Round 2 executive dashboard")
        zones = dashboards[0].findall(".//zone[@name]")
        included = {zone.get("name") for zone in zones}
        if included != set(CHARTS):
            raise ValueError(f"Dashboard worksheet zones do not match views: {included!r}")
        xml = archive.read(WORKBOOK_REL).decode("utf-8")
        for field in FIELD_NAMES:
            if f"[{field}]" not in xml:
                raise ValueError(f"Workbook XML is missing data field {field}")
        for text in ("NOT MEASURED", "semantic entailment", "not invoice", "synthetic", "n=1", "€26,600"):
            if text.casefold() not in xml.casefold():
                raise ValueError(f"Dashboard caveat is missing: {text}")
        if b"actual_recorded" not in archive.read(CSV_REL):
            raise ValueError("Packaged source CSV is missing its actual-record label")
    if len(rows) != 28:
        raise ValueError(f"Expected 28 chart observations, got {len(rows)}")


def main() -> None:
    rows = _make_chart_rows()
    chart_csv = ROOT / "dashboard/companyscope_performance_dashboard_data.csv"
    _write_chart_csv(chart_csv, rows)
    payload = _make_workbook(rows)
    fd, temporary_name = tempfile.mkstemp(prefix="companyscope-round2-", suffix=".twbx", dir=OUTPUT.parent)
    os.close(fd)
    try:
        Path(temporary_name).write_bytes(payload)
        _verify_package(Path(temporary_name), rows)
        os.replace(temporary_name, OUTPUT)
    except Exception:
        Path(temporary_name).unlink(missing_ok=True)
        raise
    print(f"Built {OUTPUT} from retained local evidence and scenario CSVs")
    print(f"Verified {len(rows)} Hyper observations across {len(CHARTS)} dashboard views")
    print("No provider, database, or Tableau rendering requests were made.")


if __name__ == "__main__":
    main()
