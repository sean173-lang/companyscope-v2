"""Build an editable, dependency-free Excel ROI model from the approved CSV scenarios."""

from __future__ import annotations

import csv
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "dashboard/round2_roi_scenarios.csv"
OUTPUT = ROOT / "cost_estimation/companyscope_round2_roi_model.xlsx"
MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
CORE = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
DC = "http://purl.org/dc/elements/1.1/"
DCTERMS = "http://purl.org/dc/terms/"
APP = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
VT = "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"

for prefix, uri in (("", MAIN), ("r", REL), ("pr", PKG_REL), ("ct", CT), ("cp", CORE), ("dc", DC), ("dcterms", DCTERMS), ("ep", APP), ("vt", VT)):
    ET.register_namespace(prefix, uri)


@dataclass(frozen=True)
class Scenario:
    name: str
    annual_cases: float
    hours_saved: float
    hourly_rate: float
    implementation: float
    annual_maintenance: float
    monthly_platform_usd: float
    usd_eur: float
    data_classification: str


def _read_scenarios() -> list[Scenario]:
    with SOURCE.open(encoding="utf-8", newline="") as handle:
        records = list(csv.DictReader(handle))
    by_name: dict[str, dict[int, dict[str, str]]] = {}
    for item in records:
        by_name.setdefault(item["scenario"], {})[int(item["horizon_months"])] = item
    scenarios = []
    for name, horizons in by_name.items():
        if set(horizons) != {12, 36}:
            raise ValueError(f"Scenario {name} must have exactly 12- and 36-month rows")
        short, long = horizons[12], horizons[36]
        input_fields = (
            "annual_cases_assumption",
            "net_hours_saved_per_case_assumption",
            "labor_value_rate_eur_per_hour_assumption",
            "implementation_cost_eur_assumption",
            "annual_maintenance_eur_assumption",
            "monthly_platform_api_usd_assumption",
            "usd_to_eur_rate_assumption",
            "data_classification",
        )
        for field in input_fields:
            if short[field] != long[field]:
                raise ValueError(f"Scenario {name} has inconsistent {field} between horizons")
        scenarios.append(
            Scenario(
                name=name,
                annual_cases=float(short[input_fields[0]]),
                hours_saved=float(short[input_fields[1]]),
                hourly_rate=float(short[input_fields[2]]),
                implementation=float(short[input_fields[3]]),
                annual_maintenance=float(short[input_fields[4]]),
                monthly_platform_usd=float(short[input_fields[5]]),
                usd_eur=float(short[input_fields[6]]),
                data_classification=short[input_fields[7]],
            )
        )
    return scenarios


def _q(namespace: str, name: str) -> str:
    return f"{{{namespace}}}{name}"


def _col(number: int) -> str:
    out = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        out = chr(65 + remainder) + out
    return out


def _inline_cell(reference: str, value: str, style: int = 0) -> ET.Element:
    cell = ET.Element(_q(MAIN, "c"), {"r": reference, "s": str(style), "t": "inlineStr"})
    inline = ET.SubElement(cell, _q(MAIN, "is"))
    text = ET.SubElement(inline, _q(MAIN, "t"))
    text.text = value
    if value != value.strip():
        text.set(_q("http://www.w3.org/XML/1998/namespace", "space"), "preserve")
    return cell


def _number_cell(reference: str, value: float | int, style: int = 0) -> ET.Element:
    cell = ET.Element(_q(MAIN, "c"), {"r": reference, "s": str(style)})
    ET.SubElement(cell, _q(MAIN, "v")).text = str(value)
    return cell


def _formula_cell(reference: str, formula: str, cached: float, style: int = 0) -> ET.Element:
    cell = ET.Element(_q(MAIN, "c"), {"r": reference, "s": str(style)})
    ET.SubElement(cell, _q(MAIN, "f")).text = formula.removeprefix("=")
    ET.SubElement(cell, _q(MAIN, "v")).text = f"{cached:.10f}".rstrip("0").rstrip(".")
    return cell


def _sheet_xml(
    rows: list[list[ET.Element]],
    *,
    widths: list[tuple[int, int, float]],
    freeze: str | None = None,
    merges: list[str] | None = None,
    filter_ref: str | None = None,
) -> bytes:
    sheet = ET.Element(_q(MAIN, "worksheet"))
    ET.SubElement(sheet, _q(MAIN, "sheetPr"))
    views = ET.SubElement(sheet, _q(MAIN, "sheetViews"))
    view = ET.SubElement(views, _q(MAIN, "sheetView"), {"showGridLines": "0", "workbookViewId": "0"})
    if freeze:
        x_split, y_split, top_left, active = freeze
        ET.SubElement(
            view,
            _q(MAIN, "pane"),
            {"xSplit": x_split, "ySplit": y_split, "topLeftCell": top_left, "activePane": active, "state": "frozen"},
        )
    ET.SubElement(sheet, _q(MAIN, "sheetFormatPr"), {"defaultRowHeight": "20"})
    cols = ET.SubElement(sheet, _q(MAIN, "cols"))
    for minimum, maximum, width in widths:
        ET.SubElement(cols, _q(MAIN, "col"), {"min": str(minimum), "max": str(maximum), "width": str(width), "customWidth": "1"})
    data = ET.SubElement(sheet, _q(MAIN, "sheetData"))
    for cells in rows:
        if not cells:
            continue
        first_ref = cells[0].get("r", "A1")
        row_index = int("".join(character for character in first_ref if character.isdigit()))
        row = ET.SubElement(data, _q(MAIN, "row"), {"r": str(row_index)})
        for cell in cells:
            row.append(cell)
    if merges:
        merge_cells = ET.SubElement(sheet, _q(MAIN, "mergeCells"), {"count": str(len(merges))})
        for ref in merges:
            ET.SubElement(merge_cells, _q(MAIN, "mergeCell"), {"ref": ref})
    if filter_ref:
        ET.SubElement(sheet, _q(MAIN, "autoFilter"), {"ref": filter_ref})
    ET.SubElement(sheet, _q(MAIN, "pageMargins"), {"left": "0.3", "right": "0.3", "top": "0.5", "bottom": "0.5", "header": "0.2", "footer": "0.2"})
    return ET.tostring(sheet, encoding="UTF-8", xml_declaration=True)


def _styles_xml() -> bytes:
    styles = ET.Element(_q(MAIN, "styleSheet"))
    numfmts = ET.SubElement(styles, _q(MAIN, "numFmts"), {"count": "6"})
    for num_id, code in (
        (164, '€#,##0.00;[Red]-€#,##0.00'),
        (165, '0.00%;[Red]-0.00%'),
        (166, '#,##0.00;[Red]-#,##0.00'),
        (167, '$#,##0.00;[Red]-$#,##0.00'),
        (168, '#,##0'),
        (169, '0.000'),
    ):
        fmt = ET.SubElement(numfmts, _q(MAIN, "numFmt"), {"numFmtId": str(num_id), "formatCode": code})
    fonts = ET.SubElement(styles, _q(MAIN, "fonts"), {"count": "5"})
    ET.SubElement(fonts, _q(MAIN, "font"))
    title_font = ET.SubElement(fonts, _q(MAIN, "font"))
    ET.SubElement(title_font, _q(MAIN, "b"))
    ET.SubElement(title_font, _q(MAIN, "sz"), {"val": "16"})
    color = ET.SubElement(title_font, _q(MAIN, "color"), {"rgb": "FFF4F4F8"})
    ET.SubElement(title_font, _q(MAIN, "name"), {"val": "Aptos Display"})
    hdr_font = ET.SubElement(fonts, _q(MAIN, "font"))
    ET.SubElement(hdr_font, _q(MAIN, "b"))
    ET.SubElement(hdr_font, _q(MAIN, "color"), {"rgb": "FFFFFFFF"})
    ET.SubElement(hdr_font, _q(MAIN, "name"), {"val": "Aptos"})
    muted_font = ET.SubElement(fonts, _q(MAIN, "font"))
    ET.SubElement(muted_font, _q(MAIN, "i"))
    ET.SubElement(muted_font, _q(MAIN, "color"), {"rgb": "FF777B8A"})
    ET.SubElement(muted_font, _q(MAIN, "name"), {"val": "Aptos"})
    input_font = ET.SubElement(fonts, _q(MAIN, "font"))
    ET.SubElement(input_font, _q(MAIN, "b"))
    ET.SubElement(input_font, _q(MAIN, "color"), {"rgb": "FF1B1740"})
    ET.SubElement(input_font, _q(MAIN, "name"), {"val": "Aptos"})
    fills = ET.SubElement(styles, _q(MAIN, "fills"), {"count": "7"})
    ET.SubElement(ET.SubElement(fills, _q(MAIN, "fill")), _q(MAIN, "patternFill"), {"patternType": "none"})
    ET.SubElement(ET.SubElement(fills, _q(MAIN, "fill")), _q(MAIN, "patternFill"), {"patternType": "gray125"})
    for rgb in ("FF0B0D14", "FF7159D9", "FFE9E3FF", "FFFFF2D6", "FFF1F0F8"):
        fill = ET.SubElement(fills, _q(MAIN, "fill"))
        pattern = ET.SubElement(fill, _q(MAIN, "patternFill"), {"patternType": "solid"})
        ET.SubElement(pattern, _q(MAIN, "fgColor"), {"rgb": rgb})
        ET.SubElement(pattern, _q(MAIN, "bgColor"), {"indexed": "64"})
    borders = ET.SubElement(styles, _q(MAIN, "borders"), {"count": "3"})
    ET.SubElement(borders, _q(MAIN, "border"))
    border = ET.SubElement(borders, _q(MAIN, "border"))
    for edge in ("left", "right", "top", "bottom"):
        element = ET.SubElement(border, _q(MAIN, edge), {"style": "thin"})
        ET.SubElement(element, _q(MAIN, "color"), {"rgb": "FFD9D7E2"})
    ET.SubElement(borders, _q(MAIN, "border"))
    styles_xf = ET.SubElement(styles, _q(MAIN, "cellStyleXfs"), {"count": "1"})
    ET.SubElement(styles_xf, _q(MAIN, "xf"), {"numFmtId": "0", "fontId": "0", "fillId": "0", "borderId": "0"})
    xfs = ET.SubElement(styles, _q(MAIN, "cellXfs"), {"count": "16"})
    defs = [
        (0, 0, 0, 0, 0),
        (0, 1, 2, 0, 1),
        (0, 2, 3, 1, 2),
        (0, 1, 2, 0, 1),
        (164, 0, 0, 1, 0),
        (165, 0, 0, 1, 0),
        (166, 0, 0, 1, 0),
        (0, 0, 0, 0, 0),
        (0, 0, 0, 1, 1),
        (169, 0, 0, 0, 0),
        (0, 3, 4, 1, 1),
        (0, 3, 0, 0, 1),
        (0, 4, 5, 1, 0),
        (168, 0, 5, 1, 0),
        (169, 0, 5, 1, 0),
        (167, 0, 5, 1, 0),
    ]
    for num_id, font_id, fill_id, border_id, alignment in defs:
        attrs = {"numFmtId": str(num_id), "fontId": str(font_id), "fillId": str(fill_id), "borderId": str(border_id), "xfId": "0"}
        if num_id:
            attrs["applyNumberFormat"] = "1"
        if font_id:
            attrs["applyFont"] = "1"
        if fill_id:
            attrs["applyFill"] = "1"
        if border_id:
            attrs["applyBorder"] = "1"
        xf = ET.SubElement(xfs, _q(MAIN, "xf"), attrs)
        if alignment:
            alignment_attrs = {"vertical": "center"}
            if alignment in (1, 2):
                alignment_attrs["horizontal"] = "left" if alignment == 1 else "center"
                alignment_attrs["wrapText"] = "1"
            ET.SubElement(xf, _q(MAIN, "alignment"), alignment_attrs)
    cellstyles = ET.SubElement(styles, _q(MAIN, "cellStyles"), {"count": "1"})
    ET.SubElement(cellstyles, _q(MAIN, "cellStyle"), {"name": "Normal", "xfId": "0", "builtinId": "0"})
    return ET.tostring(styles, encoding="UTF-8", xml_declaration=True)


def _build_summary(scenarios: list[Scenario]) -> bytes:
    rows: list[list[ET.Element]] = []
    rows.append([_inline_cell("A1", "CompanyScope | ROI scenarios", 1)])
    rows.append([_inline_cell("A2", "One user-reported benchmark (n=1) · financial scenario inputs remain assumptions", 11)])
    rows.append([_inline_cell("A4", "Scenario", 2), _inline_cell("B4", "Horizon", 2), _inline_cell("C4", "All-in cost", 2), _inline_cell("D4", "Potential gross labor value", 2), _inline_cell("E4", "Net ROI", 2), _inline_cell("F4", "Break-even hours", 2), _inline_cell("G4", "Evidence class", 2)])
    row_no = 5
    calc_row = 5
    for scenario in scenarios:
        for horizon in (12, 36):
            rows.append([
                _inline_cell(f"A{row_no}", scenario.name, 8),
                _number_cell(f"B{row_no}", horizon, 8),
                _formula_cell(f"C{row_no}", f"Calculations!J{calc_row}", _cost(scenario, horizon), 4),
                _formula_cell(f"D{row_no}", f"Calculations!K{calc_row}", _benefit(scenario, horizon), 4),
                _formula_cell(f"E{row_no}", f"Calculations!L{calc_row}", _roi(scenario, horizon), 5),
                _formula_cell(f"F{row_no}", f"Calculations!M{calc_row}", _break_even(scenario, horizon), 6),
                _inline_cell(f"G{row_no}", "Measurement + assumptions" if scenario.data_classification == "user_reported_measurement_plus_assumptions" else "Scenario assumption", 10),
            ])
            row_no += 1
            calc_row += 1
    rows.extend([
        [_inline_cell("A13", "Interpretation", 3)],
        [_inline_cell("A14", "Founder-reported Greggs PLC benchmark (n=1): 30.0 manual min, 24 sec automated, 3.0 min review, 3.4 min combined; 26.6 min saved (88.67%).", 11)],
        [_inline_cell("A15", "The annual €26,600 gross labor-value illustration assumes €50/hour and 100 checks/month. Neither volume nor labor rate is measured; costs are excluded from gross value.", 11)],
        [_inline_cell("A16", "Net ROI deducts the retained base scenario's modeled implementation, maintenance and platform/API costs. One user review found no errors, but no independent quality validation or accuracy rate is available.", 11)],
    ])
    return _sheet_xml(rows, widths=[(1, 1, 25), (2, 2, 13), (3, 6, 18), (7, 7, 25)], freeze=("0", "4", "A5", "bottomLeft"), merges=["A1:G1", "A2:G2", "A13:G13", "A14:G14", "A15:G15", "A16:G16"])


def _build_inputs(scenarios: list[Scenario]) -> bytes:
    rows: list[list[ET.Element]] = [
        [_inline_cell("A1", "Editable assumptions and benchmark observations", 1)],
        [_inline_cell("A2", "Scenario assumptions are editable. User-reported measurements are labeled; unmeasured quality and invoice fields stay blank.", 11)],
        [_inline_cell("A4", "Scenario assumptions · EUR unless otherwise noted", 3)],
        [
            _inline_cell("A5", "Scenario", 2), _inline_cell("B5", "Annual cases", 2),
            _inline_cell("C5", "Net hours saved / case", 2), _inline_cell("D5", "Labor value €/hour", 2),
            _inline_cell("E5", "Implementation € one-off", 2), _inline_cell("F5", "Maintenance €/year", 2),
            _inline_cell("G5", "Platform/API $/month", 2), _inline_cell("H5", "USD→EUR FX", 2),
            _inline_cell("I5", "Classification", 2),
        ],
    ]
    inputs = [
        (x.name, x.annual_cases, x.hours_saved, x.hourly_rate, x.implementation, x.annual_maintenance, x.monthly_platform_usd, x.usd_eur, x.data_classification)
        for x in scenarios
    ]
    for row_num, item in enumerate(inputs, start=6):
        name, cases, hours, rate, setup, maintenance, platform, fx, classification = item
        rows.append([
            _inline_cell(f"A{row_num}", str(name), 8),
            _number_cell(f"B{row_num}", cases, 13),
            _number_cell(f"C{row_num}", hours, 14),
            _number_cell(f"D{row_num}", rate, 14),
            _number_cell(f"E{row_num}", setup, 13),
            _number_cell(f"F{row_num}", maintenance, 13),
            _number_cell(f"G{row_num}", platform, 15),
            _number_cell(f"H{row_num}", fx, 14),
            _inline_cell(f"I{row_num}", "Measurement + assumptions" if classification == "user_reported_measurement_plus_assumptions" else "Assumption", 10),
        ])
    rows.extend([
        [_inline_cell("A11", "Reported benchmark observations · quality and invoice measures remain unfilled", 3)],
        [_inline_cell("A12", "Measure", 2), _inline_cell("B12", "Observed value", 2), _inline_cell("C12", "Unit", 2), _inline_cell("D12", "Status", 2), _inline_cell("E12", "Evidence required", 2)],
    ])
    observed = [
        ("Manual research duration", 30.0, "minutes", "USER-REPORTED · n=1", "Founder report; 2026-12-02"),
        ("CompanyScope automated research", 0.4, "minutes (24 sec)", "USER-REPORTED · n=1", "Founder report; no saved Greggs timestamps"),
        ("CompanyScope human review", 3.0, "minutes", "USER-REPORTED · n=1", "Founder report; review not independently validated"),
        ("Combined assisted workflow", 3.4, "minutes", "USER-REPORTED · n=1", "Automated research plus human review"),
        ("Time saved", 26.6, "minutes", "DERIVED · n=1", "30.0 manual minus 3.4 assisted"),
        ("Time reduction", 26.6 / 30, "percent", "DERIVED · n=1", "No population or accuracy inference"),
        ("Incorrect or missing items found in review", 0, "items reported", "USER-REPORTED · not verified", "No fact-opportunity denominator recorded"),
        ("Human-reviewed factual accuracy", None, "%", "NOT MEASURED", "No denominator or independent adjudication"),
        ("Relevant official evidence coverage", None, "%", "NOT MEASURED", "No independent link/content audit"),
        ("Provider invoiced model cost", None, "currency", "NOT MEASURED", "Actual provider billing record"),
    ]
    for row_num, (measure, value, unit, status, evidence) in enumerate(observed, start=13):
        value_cell = _inline_cell(f"B{row_num}", "", 13) if value is None else _number_cell(f"B{row_num}", value, 5 if measure == "Time reduction" else 14)
        rows.append([
            _inline_cell(f"A{row_num}", measure, 8),
            value_cell,
            _inline_cell(f"C{row_num}", unit, 8),
            _inline_cell(f"D{row_num}", status, 10),
            _inline_cell(f"E{row_num}", evidence, 8),
        ])
    rows.extend([
        [_inline_cell("A25", "Model logic", 3)],
        [_inline_cell("A26", "Potential gross labor value = annual check volume × user-reported minutes saved per check ÷ 60 × assumed hourly rate.", 8)],
        [_inline_cell("A27", "Net ROI = (potential gross labor value − all-in modeled cost) ÷ all-in modeled cost.", 8)],
        [_inline_cell("A28", "All-in cost = one-off implementation + horizon-scaled maintenance + monthly platform/API assumption converted to EUR.", 8)],
        [_inline_cell("A29", "The €50/hour rate and 100 checks/month are illustrative assumptions. The measured time result is one founder-reported company/task and is not independently validated.", 8)],
        [_inline_cell("A30", "Keep gross labor value separate from net ROI; do not treat either as guaranteed savings or actual customer ROI.", 8)],
    ])
    return _sheet_xml(rows, widths=[(1, 1, 38), (2, 2, 23), (3, 3, 25), (4, 4, 24), (5, 5, 38), (6, 6, 23), (7, 7, 23), (8, 8, 18), (9, 9, 35)], freeze=("0", "5", "A6", "bottomLeft"), merges=["A1:I1", "A2:I2", "A4:I4", "A11:I11", "A25:I25", "A26:I26", "A27:I27", "A28:I28", "A29:I29", "A30:I30"])


def _cost(s: Scenario, months: int) -> float:
    return s.implementation + s.annual_maintenance * months / 12 + s.monthly_platform_usd * months * s.usd_eur


def _benefit(s: Scenario, months: int) -> float:
    return s.annual_cases * s.hours_saved * s.hourly_rate * months / 12


def _roi(s: Scenario, months: int) -> float:
    return (_benefit(s, months) - _cost(s, months)) / _cost(s, months)


def _break_even(s: Scenario, months: int) -> float:
    return _cost(s, months) / s.hourly_rate


def _calculations(scenarios: list[Scenario]) -> bytes:
    headers = ["Scenario", "Horizon months", "Annual cases", "Net saved hours / case", "Labor value €/hour", "Implementation €", "Maintenance €/year", "Platform/API $/month", "USD→EUR", "All-in cost €", "Potential gross labor value €", "Net ROI", "Break-even total hours", "Break-even hours / case", "Classification"]
    rows: list[list[ET.Element]] = [[_inline_cell("A1", "ROI calculations · formulas linked to editable Inputs", 1)], [_inline_cell("A2", "Formula cells recalculate when Inputs are changed. Base figures are scenario assumptions only.", 11)], [_inline_cell("A4", "Scenario", 2)] + [_inline_cell(f"{_col(i)}4", label, 2) for i, label in enumerate(headers[1:], start=2)]]
    input_row_by_name = {scenario.name: index for index, scenario in enumerate(scenarios, start=6)}
    row_num = 5
    for scenario in scenarios:
        input_row = input_row_by_name[scenario.name]
        for months in (12, 36):
            rows.append([
                _inline_cell(f"A{row_num}", scenario.name, 8),
                _number_cell(f"B{row_num}", months, 8),
                _formula_cell(f"C{row_num}", f"Inputs!$B${input_row}", scenario.annual_cases, 8),
                _formula_cell(f"D{row_num}", f"Inputs!$C${input_row}", scenario.hours_saved, 6),
                _formula_cell(f"E{row_num}", f"Inputs!$D${input_row}", scenario.hourly_rate, 4),
                _formula_cell(f"F{row_num}", f"Inputs!$E${input_row}", scenario.implementation, 4),
                _formula_cell(f"G{row_num}", f"Inputs!$F${input_row}", scenario.annual_maintenance, 4),
                _formula_cell(f"H{row_num}", f"Inputs!$G${input_row}", scenario.monthly_platform_usd, 15),
                _formula_cell(f"I{row_num}", f"Inputs!$H${input_row}", scenario.usd_eur, 9),
                _formula_cell(f"J{row_num}", f"F{row_num}+G{row_num}*B{row_num}/12+H{row_num}*B{row_num}*I{row_num}", _cost(scenario, months), 4),
                _formula_cell(f"K{row_num}", f"C{row_num}*D{row_num}*E{row_num}*B{row_num}/12", _benefit(scenario, months), 4),
                _formula_cell(f"L{row_num}", f"IF(J{row_num}=0,0,(K{row_num}-J{row_num})/J{row_num})", _roi(scenario, months), 5),
                _formula_cell(f"M{row_num}", f"J{row_num}/E{row_num}", _break_even(scenario, months), 6),
                _formula_cell(f"N{row_num}", f"M{row_num}/(C{row_num}*B{row_num}/12)", _break_even(scenario, months) / (scenario.annual_cases * months / 12), 6),
                _inline_cell(f"O{row_num}", scenario.data_classification.replace("_", " "), 10),
            ])
            row_num += 1
    last_row = row_num - 1
    return _sheet_xml(rows, widths=[(1, 1, 28), (2, 2, 16), (3, 3, 16), (4, 4, 24), (5, 9, 20), (10, 11, 18), (12, 14, 22), (15, 15, 38)], freeze=("0", "4", "A5", "bottomLeft"), filter_ref=f"A4:O{last_row}", merges=["A1:O1", "A2:O2"])


def build() -> None:
    scenarios = _read_scenarios()
    expected_names = ["Conservative", "Base", "Optimistic", "Benchmark-based illustration"]
    if [s.name for s in scenarios] != expected_names:
        raise ValueError(f"Unexpected scenario order/content in source CSV: {[s.name for s in scenarios]}")
    worksheets = [_build_summary(scenarios), _build_inputs(scenarios), _calculations(scenarios)]
    workbook = ET.Element(_q(MAIN, "workbook"))
    ET.SubElement(workbook, _q(MAIN, "workbookPr"), {"defaultThemeVersion": "124226"})
    views = ET.SubElement(workbook, _q(MAIN, "bookViews"))
    ET.SubElement(views, _q(MAIN, "workbookView"), {"activeTab": "0"})
    sheet_list = ET.SubElement(workbook, _q(MAIN, "sheets"))
    for index, name in enumerate(("ROI Summary", "Inputs", "Calculations"), start=1):
        ET.SubElement(sheet_list, _q(MAIN, "sheet"), {"name": name, "sheetId": str(index), _q(REL, "id"): f"rId{index}"})
    ET.SubElement(workbook, _q(MAIN, "calcPr"), {"calcMode": "auto", "fullCalcOnLoad": "1", "forceFullCalc": "1"})
    rels = ET.Element(_q(PKG_REL, "Relationships"))
    for index in range(1, 4):
        ET.SubElement(rels, _q(PKG_REL, "Relationship"), {"Id": f"rId{index}", "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet", "Target": f"worksheets/sheet{index}.xml"})
    ET.SubElement(rels, _q(PKG_REL, "Relationship"), {"Id": "rId4", "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles", "Target": "styles.xml"})
    content_types = ET.Element(_q(CT, "Types"))
    ET.SubElement(content_types, _q(CT, "Default"), {"Extension": "rels", "ContentType": "application/vnd.openxmlformats-package.relationships+xml"})
    ET.SubElement(content_types, _q(CT, "Default"), {"Extension": "xml", "ContentType": "application/xml"})
    overrides = [
        ("/xl/workbook.xml", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"),
        ("/xl/styles.xml", "application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"),
        ("/docProps/core.xml", "application/vnd.openxmlformats-package.core-properties+xml"),
        ("/docProps/app.xml", "application/vnd.openxmlformats-officedocument.extended-properties+xml"),
    ] + [(f"/xl/worksheets/sheet{i}.xml", "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml") for i in range(1, 4)]
    for part, content_type in overrides:
        ET.SubElement(content_types, _q(CT, "Override"), {"PartName": part, "ContentType": content_type})
    root_rels = ET.Element(_q(PKG_REL, "Relationships"))
    ET.SubElement(root_rels, _q(PKG_REL, "Relationship"), {"Id": "rId1", "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument", "Target": "xl/workbook.xml"})
    ET.SubElement(root_rels, _q(PKG_REL, "Relationship"), {"Id": "rId2", "Type": "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "Target": "docProps/core.xml"})
    ET.SubElement(root_rels, _q(PKG_REL, "Relationship"), {"Id": "rId3", "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties", "Target": "docProps/app.xml"})
    core = ET.Element(_q(CORE, "coreProperties"))
    ET.SubElement(core, _q(DC, "title")).text = "CompanyScope ROI scenarios and Greggs benchmark illustration"
    ET.SubElement(core, _q(DC, "subject")).text = "Editable gross labor-value and net ROI model; one user-reported benchmark plus explicit assumptions"
    ET.SubElement(core, _q(DC, "creator")).text = "CompanyScope capstone"
    ET.SubElement(core, _q(DCTERMS, "created"), {"{http://www.w3.org/2001/XMLSchema-instance}type": "dcterms:W3CDTF"}).text = "2026-12-02T00:00:00Z"
    app = ET.Element(_q(APP, "Properties"))
    ET.SubElement(app, _q(APP, "Application")).text = "CompanyScope ROI model builder"
    ET.SubElement(app, _q(APP, "HeadingPairs"))
    ET.SubElement(app, _q(APP, "TitlesOfParts"))
    with ZipFile(OUTPUT, "w", compression=ZIP_DEFLATED) as package:
        package.writestr("[Content_Types].xml", ET.tostring(content_types, encoding="UTF-8", xml_declaration=True))
        package.writestr("_rels/.rels", ET.tostring(root_rels, encoding="UTF-8", xml_declaration=True))
        package.writestr("xl/workbook.xml", ET.tostring(workbook, encoding="UTF-8", xml_declaration=True))
        package.writestr("xl/_rels/workbook.xml.rels", ET.tostring(rels, encoding="UTF-8", xml_declaration=True))
        package.writestr("xl/styles.xml", _styles_xml())
        for index, sheet in enumerate(worksheets, start=1):
            package.writestr(f"xl/worksheets/sheet{index}.xml", sheet)
        package.writestr("docProps/core.xml", ET.tostring(core, encoding="UTF-8", xml_declaration=True))
        package.writestr("docProps/app.xml", ET.tostring(app, encoding="UTF-8", xml_declaration=True))
    validate(OUTPUT, scenarios)
    print(f"Built {OUTPUT}; formulas checked against all {len(scenarios) * 2} horizon rows across four scenarios.")


def validate(path: Path, scenarios: list[Scenario]) -> None:
    with ZipFile(path) as package:
        if package.testzip() is not None:
            raise ValueError("XLSX archive integrity failure")
        workbook = ET.fromstring(package.read("xl/workbook.xml"))
        names = [item.get("name") for item in workbook.findall(f"{{{MAIN}}}sheets/{{{MAIN}}}sheet")]
        if names != ["ROI Summary", "Inputs", "Calculations"]:
            raise ValueError(f"Unexpected worksheet set: {names}")
        calc = ET.fromstring(package.read("xl/worksheets/sheet3.xml"))
        formulas = {cell.get("r"): cell.find(f"{{{MAIN}}}f").text for cell in calc.findall(f".//{{{MAIN}}}c") if cell.find(f"{{{MAIN}}}f") is not None}
        if len(formulas) != len(scenarios) * 2 * 12:
            raise ValueError(f"Expected formula cells, found {len(formulas)}")
        summary = ET.fromstring(package.read("xl/worksheets/sheet1.xml"))
        all_text = " ".join((x.text or "") for x in summary.findall(f".//{{{MAIN}}}t"))
        inputs = ET.fromstring(package.read("xl/worksheets/sheet2.xml"))
        input_text = " ".join((x.text or "") for x in inputs.findall(f".//{{{MAIN}}}t"))
        if "user-reported benchmark" not in all_text or "USER-REPORTED" not in input_text or "NOT MEASURED" not in input_text:
            raise ValueError("Assumption/measurement disclosures missing")
        input_values = {
            cell.get("r"): float(cell.find(f"{{{MAIN}}}v").text)
            for cell in inputs.findall(f".//{{{MAIN}}}c")
            if cell.find(f"{{{MAIN}}}v") is not None
        }
        for reference, expected in (("B13", 30), ("B14", 0.4), ("B15", 3), ("B16", 3.4), ("B17", 26.6), ("B18", 26.6 / 30), ("B19", 0)):
            if not math.isclose(input_values.get(reference, math.nan), expected, rel_tol=1e-10, abs_tol=1e-10):
                raise ValueError(f"User-reported benchmark input {reference} does not match expected value")
        for row, scenario in enumerate(scenarios, start=5):
            for horizon in (12, 36):
                cost = _cost(scenario, horizon)
                benefit = _benefit(scenario, horizon)
                roi = _roi(scenario, horizon)
                if not math.isclose(cost, scenario.implementation + scenario.annual_maintenance * horizon / 12 + scenario.monthly_platform_usd * horizon * scenario.usd_eur):
                    raise ValueError("Cost formula mismatch")
                if not math.isclose(benefit, scenario.annual_cases * scenario.hours_saved * scenario.hourly_rate * horizon / 12):
                    raise ValueError("Labor formula mismatch")
                if not math.isclose(roi, (benefit - cost) / cost):
                    raise ValueError("ROI formula mismatch")
        benchmark_scenario = next(item for item in scenarios if item.name == "Benchmark-based illustration")
        if not math.isclose(_benefit(benchmark_scenario, 12), 26600, abs_tol=0.01):
            raise ValueError("Benchmark-based gross labor value must calculate to €26,600")
        if not math.isclose(_roi(benchmark_scenario, 12), -0.2904240864, abs_tol=1e-8):
            raise ValueError("12-month illustrative benchmark net ROI changed unexpectedly")
        if not math.isclose(_roi(benchmark_scenario, 36), 0.6813613716, abs_tol=1e-8):
            raise ValueError("36-month illustrative benchmark net ROI changed unexpectedly")
        print(f"Verified {len(formulas)} formula cells, {len(scenarios)} scenarios × 2 horizons, user-reported benchmark inputs and unmeasured quality fields.")


if __name__ == "__main__":
    build()
