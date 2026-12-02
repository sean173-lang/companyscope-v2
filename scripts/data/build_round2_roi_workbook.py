"""Build the editable Round 2 ROI workbook with XlsxWriter.

XlsxWriter is intentionally kept outside the application dependencies. For this
repository task, run the script with the isolated interpreter at
/tmp/companyscope-roi-xlsxwriter/bin/python.
"""

from __future__ import annotations

import csv
import math
import os
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

try:
    import xlsxwriter
except ModuleNotFoundError as exc:  # pragma: no cover - command-line setup guidance
    raise SystemExit(
        "XlsxWriter is not in the application environment. Use the isolated "
        "interpreter /tmp/companyscope-roi-xlsxwriter/bin/python."
    ) from exc

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "dashboard/round2_roi_scenarios.csv"
OUTPUT = ROOT / "cost_estimation/companyscope_round2_roi_model.xlsx"
MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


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
    csv_rows: dict[int, dict[str, str]]


def _read_scenarios() -> list[Scenario]:
    with SOURCE.open(encoding="utf-8", newline="") as handle:
        records = list(csv.DictReader(handle))
    by_name: dict[str, dict[int, dict[str, str]]] = {}
    for record in records:
        horizon = int(record["horizon_months"])
        if horizon in by_name.setdefault(record["scenario"], {}):
            raise ValueError(f"Duplicate horizon {horizon} for {record['scenario']}")
        by_name[record["scenario"]][horizon] = record

    scenarios: list[Scenario] = []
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
    for name, horizons in by_name.items():
        if set(horizons) != {12, 36}:
            raise ValueError(f"Scenario {name} must have exactly 12- and 36-month rows")
        short, long = horizons[12], horizons[36]
        if any(short[field] != long[field] for field in input_fields):
            raise ValueError(f"Scenario {name} inputs differ between horizons")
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
                csv_rows=horizons,
            )
        )
    expected = ["Conservative", "Base", "Optimistic", "Benchmark-based illustration"]
    if [scenario.name for scenario in scenarios] != expected:
        raise ValueError(f"Unexpected scenarios: {[scenario.name for scenario in scenarios]}")
    return scenarios


def _cost(scenario: Scenario, months: int) -> float:
    return (
        scenario.implementation
        + scenario.annual_maintenance * months / 12
        + scenario.monthly_platform_usd * months * scenario.usd_eur
    )


def _benefit(scenario: Scenario, months: int) -> float:
    return scenario.annual_cases * scenario.hours_saved * scenario.hourly_rate * months / 12


def _roi(scenario: Scenario, months: int) -> float:
    cost = _cost(scenario, months)
    return (_benefit(scenario, months) - cost) / cost if cost else 0.0


def _break_even(scenario: Scenario, months: int) -> float:
    return _cost(scenario, months) / scenario.hourly_rate


def _formats(workbook: xlsxwriter.Workbook) -> dict[str, xlsxwriter.format.Format]:
    # Approved Obsidian / Amethyst / Violet / Lavender / Pearl palette.
    obsidian = "#0C0B12"
    amethyst = "#21182F"
    violet = "#A78BFA"
    lavender = "#D8B4FE"
    pearl = "#F5F0FF"
    muted = "#B9B0C9"
    line = "#514461"
    input_fill = "#EEE5FB"
    return {
        "title": workbook.add_format({"font_name": "Aptos Display", "font_size": 16, "bold": True, "font_color": pearl, "bg_color": obsidian, "valign": "vcenter"}),
        "subtitle": workbook.add_format({"font_name": "Aptos", "font_size": 10, "font_color": muted, "bg_color": amethyst, "text_wrap": True, "valign": "vcenter"}),
        "section": workbook.add_format({"font_name": "Aptos", "bold": True, "font_color": pearl, "bg_color": amethyst, "valign": "vcenter", "bottom": 1, "bottom_color": violet}),
        "header": workbook.add_format({"font_name": "Aptos", "bold": True, "font_color": pearl, "bg_color": violet, "border": 1, "border_color": line, "text_wrap": True, "valign": "vcenter", "align": "center"}),
        "cell": workbook.add_format({"font_name": "Aptos", "font_color": obsidian, "border": 1, "border_color": line, "valign": "vcenter"}),
        "text": workbook.add_format({"font_name": "Aptos", "font_color": obsidian, "border": 1, "border_color": line, "valign": "top", "text_wrap": True}),
        "scenario": workbook.add_format({"font_name": "Aptos", "font_color": obsidian, "border": 1, "border_color": line, "valign": "vcenter", "text_wrap": True}),
        "input_num": workbook.add_format({"font_name": "Aptos", "bold": True, "font_color": obsidian, "bg_color": input_fill, "border": 1, "border_color": line, "valign": "vcenter", "num_format": "#,##0.00;[Red]-#,##0.00"}),
        "input_hours": workbook.add_format({"font_name": "Aptos", "bold": True, "font_color": obsidian, "bg_color": input_fill, "border": 1, "border_color": line, "valign": "vcenter", "num_format": "0.0000"}),
        "input_int": workbook.add_format({"font_name": "Aptos", "bold": True, "font_color": obsidian, "bg_color": input_fill, "border": 1, "border_color": line, "valign": "vcenter", "num_format": "#,##0"}),
        "currency": workbook.add_format({"font_name": "Aptos", "font_color": obsidian, "border": 1, "border_color": line, "num_format": "€#,##0.00;[Red]-€#,##0.00", "valign": "vcenter"}),
        "currency_input": workbook.add_format({"font_name": "Aptos", "bold": True, "font_color": obsidian, "bg_color": input_fill, "border": 1, "border_color": line, "num_format": "€#,##0.00;[Red]-€#,##0.00", "valign": "vcenter"}),
        "usd_input": workbook.add_format({"font_name": "Aptos", "bold": True, "font_color": obsidian, "bg_color": input_fill, "border": 1, "border_color": line, "num_format": "$#,##0.00;[Red]-$#,##0.00", "valign": "vcenter"}),
        "decimal": workbook.add_format({"font_name": "Aptos", "font_color": obsidian, "border": 1, "border_color": line, "num_format": "#,##0.0000", "valign": "vcenter"}),
        "percent": workbook.add_format({"font_name": "Aptos", "font_color": obsidian, "border": 1, "border_color": line, "num_format": "0.00%;[Red]-0.00%", "valign": "vcenter"}),
        "percent_input": workbook.add_format({"font_name": "Aptos", "bold": True, "font_color": obsidian, "bg_color": input_fill, "border": 1, "border_color": line, "num_format": "0.00%", "valign": "vcenter"}),
        "fx_input": workbook.add_format({"font_name": "Aptos", "bold": True, "font_color": obsidian, "bg_color": input_fill, "border": 1, "border_color": line, "num_format": "0.000", "valign": "vcenter"}),
        "lavender_text": workbook.add_format({"font_name": "Aptos", "font_color": "#43345A", "bg_color": "#EEE5FB", "border": 1, "border_color": line, "text_wrap": True, "valign": "vcenter"}),
        "muted_text": workbook.add_format({"font_name": "Aptos", "italic": True, "font_color": "#665B73", "text_wrap": True, "valign": "top"}),
        "calculation": workbook.add_format({"font_name": "Aptos", "font_color": "#55436E", "border": 1, "border_color": line, "num_format": "#,##0.0000", "valign": "vcenter"}),
        "integer": workbook.add_format({"font_name": "Aptos", "font_color": obsidian, "border": 1, "border_color": line, "num_format": "#,##0", "valign": "vcenter"}),
    }


def _write_summary(workbook: xlsxwriter.Workbook, scenarios: list[Scenario], fmt: dict[str, xlsxwriter.format.Format]) -> None:
    sheet = workbook.add_worksheet("ROI Summary")
    sheet.hide_gridlines(2)
    sheet.freeze_panes(4, 0)
    sheet.set_column("A:A", 31)
    sheet.set_column("B:B", 13)
    sheet.set_column("C:F", 20)
    sheet.set_column("G:G", 27)
    sheet.set_row(0, 30)
    sheet.merge_range("A1:G1", "CompanyScope | ROI scenarios", fmt["title"])
    sheet.set_row(1, 28)
    sheet.merge_range("A2:G2", "One user-reported benchmark (n=1) · financial scenario inputs remain assumptions", fmt["subtitle"])
    headers = ["Scenario", "Horizon", "All-in cost", "Potential gross labor value", "Net ROI", "Break-even hours", "Evidence class"]
    sheet.set_row(3, 32)
    for col, value in enumerate(headers):
        sheet.write(3, col, value, fmt["header"])

    calc_row = 5
    for index, scenario in enumerate(scenarios):
        for months in (12, 36):
            row = 4 + index * 2 + (0 if months == 12 else 1)
            formula_row = calc_row
            sheet.write(row, 0, scenario.name, fmt["scenario"])
            sheet.write_number(row, 1, months, fmt["cell"])
            values = (_cost(scenario, months), _benefit(scenario, months), _roi(scenario, months), _break_even(scenario, months))
            formulas = (
                f"=Calculations!J{formula_row}",
                f"=Calculations!K{formula_row}",
                f"=Calculations!L{formula_row}",
                f"=Calculations!M{formula_row}",
            )
            formats = (fmt["currency"], fmt["currency"], fmt["percent"], fmt["decimal"])
            for col, (formula, cached, cell_format) in enumerate(zip(formulas, values, formats, strict=True), start=2):
                sheet.write_formula(row, col, formula, cell_format, cached)
            classification = "Measurement + assumptions" if scenario.data_classification == "user_reported_measurement_plus_assumptions" else "Scenario assumption"
            sheet.write(row, 6, classification, fmt["lavender_text"])
            calc_row += 1
    sheet.merge_range("A13:G13", "Interpretation", fmt["section"])
    notes = [
        "Founder-reported Greggs PLC benchmark (n=1): 30.0 manual min, 24 sec automated, 3.0 min review, 3.4 min combined; 26.6 min saved (88.67%).",
        "The annual €26,600 gross labor-value illustration assumes €50/hour and 100 checks/month. Neither volume nor labor rate is measured; costs are excluded from gross value.",
        "Net ROI deducts modeled implementation, maintenance and platform/API costs. One user review found no issues, but no independent quality validation or accuracy rate is available.",
    ]
    for row, note in enumerate(notes, start=13):
        sheet.set_row(row, 34)
        sheet.merge_range(row, 0, row, 6, note, fmt["muted_text"])
    sheet.print_area("A1:G16")


def _write_inputs(workbook: xlsxwriter.Workbook, scenarios: list[Scenario], fmt: dict[str, xlsxwriter.format.Format]) -> None:
    sheet = workbook.add_worksheet("Inputs")
    sheet.hide_gridlines(2)
    sheet.freeze_panes(5, 0)
    widths = [30, 15, 23, 18, 22, 21, 21, 14, 36]
    for col, width in enumerate(widths):
        sheet.set_column(col, col, width)
    sheet.set_row(0, 30)
    sheet.merge_range("A1:I1", "Editable assumptions and benchmark observations", fmt["title"])
    sheet.set_row(1, 28)
    sheet.merge_range("A2:I2", "Scenario assumptions are editable. User-reported measurements are labeled; unmeasured quality and invoice fields stay blank.", fmt["subtitle"])
    sheet.merge_range("A4:I4", "Scenario assumptions · EUR unless otherwise noted", fmt["section"])
    headers = ["Scenario", "Annual cases", "Net hours saved / case", "Labor value €/hour", "Implementation € one-off", "Maintenance €/year", "Platform/API $/month", "USD→EUR FX", "Classification"]
    sheet.set_row(4, 38)
    for col, value in enumerate(headers):
        sheet.write(4, col, value, fmt["header"])

    for index, scenario in enumerate(scenarios, start=5):
        sheet.write(index, 0, scenario.name, fmt["scenario"])
        sheet.write_number(index, 1, scenario.annual_cases, fmt["input_int"])
        sheet.write_number(index, 2, scenario.hours_saved, fmt["input_hours"])
        sheet.write_number(index, 3, scenario.hourly_rate, fmt["currency_input"])
        sheet.write_number(index, 4, scenario.implementation, fmt["currency_input"])
        sheet.write_number(index, 5, scenario.annual_maintenance, fmt["currency_input"])
        sheet.write_number(index, 6, scenario.monthly_platform_usd, fmt["usd_input"])
        sheet.write_number(index, 7, scenario.usd_eur, fmt["fx_input"])
        classification = "Measurement + assumptions" if scenario.data_classification == "user_reported_measurement_plus_assumptions" else "Assumption"
        sheet.write(index, 8, classification, fmt["lavender_text"])

    sheet.merge_range("A11:I11", "Reported benchmark observations · quality and invoice measures remain unfilled", fmt["section"])
    observed_headers = ["Measure", "Observed value", "Unit", "Status", "Evidence required"]
    for col, value in enumerate(observed_headers):
        sheet.write(11, col, value, fmt["header"])
    observed = [
        ("Manual research duration", 30.0, "minutes", "USER-REPORTED · n=1", "Founder report; 2026-12-02"),
        ("CompanyScope automated research", 0.4, "minutes (24 sec)", "USER-REPORTED · n=1", "Founder report; separate trace duration is not linked"),
        ("CompanyScope human review", 3.0, "minutes", "USER-REPORTED · n=1", "Founder report; review not independently validated"),
        ("Combined assisted workflow", 3.4, "minutes", "USER-REPORTED · n=1", "Automated research plus human review"),
        ("Time saved", 26.6, "minutes", "DERIVED · n=1", "30.0 manual minus 3.4 assisted"),
        ("Time reduction", 26.6 / 30, "percent", "DERIVED · n=1", "No population or accuracy inference"),
        ("Incorrect or missing items found in review", 0, "items reported", "USER-REPORTED · not verified", "No fact-opportunity denominator recorded"),
        ("Human-reviewed factual accuracy", None, "%", "NOT MEASURED", "No denominator or independent adjudication"),
        ("Relevant official evidence coverage", None, "%", "NOT MEASURED", "No independent link/content audit"),
        ("Provider invoiced model cost", None, "currency", "NOT MEASURED", "Actual provider billing record"),
    ]
    for row, item in enumerate(observed, start=12):
        measure, value, unit, status, evidence = item
        sheet.write(row, 0, measure, fmt["text"])
        if value is None:
            sheet.write_blank(row, 1, None, fmt["input_num"])
        else:
            sheet.write_number(row, 1, value, fmt["percent_input"] if measure == "Time reduction" else fmt["input_num"])
        sheet.write(row, 2, unit, fmt["text"])
        sheet.write(row, 3, status, fmt["lavender_text"])
        sheet.merge_range(row, 4, row, 8, evidence, fmt["text"])
        sheet.set_row(row, 30)

    sheet.merge_range("A25:I25", "Model logic", fmt["section"])
    logic = [
        "Potential gross labor value = annual check volume × user-reported minutes saved per check ÷ 60 × assumed hourly rate.",
        "Net ROI = (potential gross labor value − all-in modeled cost) ÷ all-in modeled cost.",
        "All-in cost = one-off implementation + horizon-scaled maintenance + monthly platform/API assumption converted to EUR.",
        "The €50/hour rate and 100 checks/month are illustrative assumptions. The measured time result is one founder-reported company/task and is not independently validated.",
        "Keep gross labor value separate from net ROI; do not treat either as guaranteed savings or actual customer ROI.",
    ]
    for row, note in enumerate(logic, start=25):
        sheet.set_row(row, 30)
        sheet.merge_range(row, 0, row, 8, note, fmt["muted_text"])


def _write_calculations(workbook: xlsxwriter.Workbook, scenarios: list[Scenario], fmt: dict[str, xlsxwriter.format.Format]) -> None:
    sheet = workbook.add_worksheet("Calculations")
    sheet.hide_gridlines(2)
    sheet.freeze_panes(4, 0)
    headers = ["Scenario", "Horizon months", "Annual cases", "Net saved hours / case", "Labor value €/hour", "Implementation €", "Maintenance €/year", "Platform/API $/month", "USD→EUR", "All-in cost €", "Potential gross labor value €", "Net ROI", "Break-even total hours", "Break-even hours / case", "Classification"]
    widths = [29, 15, 15, 23, 19, 20, 20, 21, 14, 20, 27, 16, 24, 24, 42]
    for col, width in enumerate(widths):
        sheet.set_column(col, col, width)
    sheet.set_row(0, 30)
    sheet.merge_range("A1:O1", "ROI calculations · formulas linked to editable Inputs", fmt["title"])
    sheet.merge_range("A2:O2", "Formula cells recalculate when Inputs are changed. Base figures are scenario assumptions only.", fmt["subtitle"])
    sheet.set_row(3, 42)
    for col, value in enumerate(headers):
        sheet.write(3, col, value, fmt["header"])

    calculation_row = 5
    for scenario_index, scenario in enumerate(scenarios):
        input_row = 6 + scenario_index
        for months in (12, 36):
            excel_row = calculation_row
            row = excel_row - 1
            sheet.write(row, 0, scenario.name, fmt["scenario"])
            sheet.write_number(row, 1, months, fmt["cell"])
            input_cells = {
                2: ("B", scenario.annual_cases, fmt["integer"]),
                3: ("C", scenario.hours_saved, fmt["calculation"]),
                4: ("D", scenario.hourly_rate, fmt["currency"]),
                5: ("E", scenario.implementation, fmt["currency"]),
                6: ("F", scenario.annual_maintenance, fmt["currency"]),
                7: ("G", scenario.monthly_platform_usd, fmt["usd_input"]),
                8: ("H", scenario.usd_eur, fmt["percent"]),
            }
            for col, (input_col, cached, cell_format) in input_cells.items():
                sheet.write_formula(row, col, f"=Inputs!{input_col}{input_row}", cell_format, cached)
            cost, benefit = _cost(scenario, months), _benefit(scenario, months)
            formulas = {
                9: (f"=F{excel_row}+G{excel_row}*B{excel_row}/12+H{excel_row}*B{excel_row}*I{excel_row}", cost, fmt["currency"]),
                10: (f"=C{excel_row}*D{excel_row}*E{excel_row}*B{excel_row}/12", benefit, fmt["currency"]),
                11: (f"=IF(J{excel_row}=0,0,(K{excel_row}-J{excel_row})/J{excel_row})", _roi(scenario, months), fmt["percent"]),
                12: (f"=J{excel_row}/E{excel_row}", _break_even(scenario, months), fmt["decimal"]),
                13: (f"=M{excel_row}/(C{excel_row}*B{excel_row}/12)", _break_even(scenario, months) / (scenario.annual_cases * months / 12), fmt["decimal"]),
            }
            for col, (formula, cached, cell_format) in formulas.items():
                sheet.write_formula(row, col, formula, cell_format, cached)
            classification = scenario.data_classification.replace("_", " ")
            sheet.write(row, 14, classification, fmt["lavender_text"])
            calculation_row += 1
    sheet.autofilter(3, 0, calculation_row - 2, len(headers) - 1)


def _validate_xlsx(path: Path, scenarios: list[Scenario]) -> None:
    with ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Candidate XLSX archive is corrupt")
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        namespace = {"m": MAIN_NS}
        sheets = workbook.findall("m:sheets/m:sheet", namespace)
        if [sheet.get("name") for sheet in sheets] != ["ROI Summary", "Inputs", "Calculations"]:
            raise ValueError("Candidate workbook lost expected worksheets")
        calc_pr = workbook.find("m:calcPr", namespace)
        # OOXML/XlsxWriter omit calcMode when using Excel's default automatic mode.
        if calc_pr is None or calc_pr.get("calcMode", "auto") != "auto" or calc_pr.get("fullCalcOnLoad") != "1":
            raise ValueError("Candidate workbook does not enable automatic recalculation on open")

        relations = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        rel_by_id = {rel.get("Id"): rel.get("Target") for rel in relations}
        inputs_name = rel_by_id[sheets[1].get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")]
        calc_name = rel_by_id[sheets[2].get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")]
        inputs_sheet = ET.fromstring(archive.read(f"xl/{inputs_name}"))
        calc_sheet = ET.fromstring(archive.read(f"xl/{calc_name}"))
        summary_name = rel_by_id[sheets[0].get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")]
        summary_sheet = ET.fromstring(archive.read(f"xl/{summary_name}"))

        def cells_by_ref(sheet: ET.Element) -> dict[str, ET.Element]:
            return {cell.get("r"): cell for cell in sheet.findall(".//m:c", namespace)}

        input_cells = cells_by_ref(inputs_sheet)
        calculation_cells = cells_by_ref(calc_sheet)
        summary_cells = cells_by_ref(summary_sheet)
        for row in range(6, 10):
            for col in "BCDEFGH":
                cell = input_cells.get(f"{col}{row}")
                if cell is None or cell.find("m:v", namespace) is None:
                    raise ValueError(f"Numeric input Inputs!{col}{row} missing from candidate")
                float(cell.find("m:v", namespace).text)

        formulas = {
            ref: cell.find("m:f", namespace).text
            for ref, cell in calculation_cells.items()
            if cell.find("m:f", namespace) is not None
        }
        values = {
            ref: float(cell.find("m:v", namespace).text)
            for ref, cell in calculation_cells.items()
            if cell.find("m:v", namespace) is not None
        }
        summary_formulas = {
            ref: cell.find("m:f", namespace).text
            for ref, cell in summary_cells.items()
            if cell.find("m:f", namespace) is not None
        }
        summary_values = {
            ref: float(cell.find("m:v", namespace).text)
            for ref, cell in summary_cells.items()
            if cell.find("m:v", namespace) is not None
        }
        if len(formulas) != len(scenarios) * 2 * 12:
            raise ValueError(f"Expected 96 calculation formulas, found {len(formulas)}")

        for index, scenario in enumerate(scenarios):
            for period_index, months in enumerate((12, 36)):
                row = 5 + index * 2 + period_index
                input_row = 6 + index
                expected_formulas = {
                    f"C{row}": f"Inputs!B{input_row}",
                    f"D{row}": f"Inputs!C{input_row}",
                    f"E{row}": f"Inputs!D{input_row}",
                    f"F{row}": f"Inputs!E{input_row}",
                    f"G{row}": f"Inputs!F{input_row}",
                    f"H{row}": f"Inputs!G{input_row}",
                    f"I{row}": f"Inputs!H{input_row}",
                    f"J{row}": f"F{row}+G{row}*B{row}/12+H{row}*B{row}*I{row}",
                    f"K{row}": f"C{row}*D{row}*E{row}*B{row}/12",
                    f"L{row}": f"IF(J{row}=0,0,(K{row}-J{row})/J{row})",
                    f"M{row}": f"J{row}/E{row}",
                    f"N{row}": f"M{row}/(C{row}*B{row}/12)",
                }
                for ref, formula in expected_formulas.items():
                    if formulas.get(ref) != formula:
                        raise ValueError(f"Formula reference mismatch at Calculations!{ref}: {formulas.get(ref)!r}")
                expected = {
                    "J": _cost(scenario, months),
                    "K": _benefit(scenario, months),
                    "L": _roi(scenario, months),
                    "M": _break_even(scenario, months),
                    "N": _break_even(scenario, months) / (scenario.annual_cases * months / 12),
                }
                for col, result in expected.items():
                    if not math.isclose(values[f"{col}{row}"], result, rel_tol=1e-10, abs_tol=0.01):
                        raise ValueError(f"Cached result mismatch at Calculations!{col}{row}")
                summary_row = 5 + index * 2 + period_index
                for summary_col, calc_col, expected_formula in (
                    ("C", "J", f"Calculations!J{row}"),
                    ("D", "K", f"Calculations!K{row}"),
                    ("E", "L", f"Calculations!L{row}"),
                    ("F", "M", f"Calculations!M{row}"),
                ):
                    ref = f"{summary_col}{summary_row}"
                    if summary_formulas.get(ref) != expected_formula:
                        raise ValueError(f"Summary formula {ref} points to the wrong calculation cell")
                    if not math.isclose(summary_values[ref], values[f"{calc_col}{row}"], rel_tol=1e-10, abs_tol=0.01):
                        raise ValueError(f"Summary cache {ref} differs from its referenced formula cache")

        benchmark = scenarios[-1]
        checks = ((12, 37_487.18, 26_600, -0.2904), (36, 47_461.54, 79_800, 0.6814))
        for months, expected_cost, expected_benefit, expected_roi in checks:
            if not math.isclose(_cost(benchmark, months), expected_cost, abs_tol=0.01):
                raise ValueError(f"Unexpected {months}-month benchmark cost")
            if not math.isclose(_benefit(benchmark, months), expected_benefit, abs_tol=0.01):
                raise ValueError(f"Unexpected {months}-month benchmark gross value")
            if not math.isclose(_roi(benchmark, months), expected_roi, abs_tol=0.0001):
                raise ValueError(f"Unexpected {months}-month benchmark ROI")


def build() -> None:
    scenarios = _read_scenarios()
    descriptor, candidate_name = tempfile.mkstemp(prefix=".companyscope_roi_candidate_", suffix=".xlsx", dir=OUTPUT.parent)
    os.close(descriptor)
    candidate = Path(candidate_name)
    try:
        workbook = xlsxwriter.Workbook(str(candidate))
        workbook.set_calc_mode("auto")
        formats = _formats(workbook)
        _write_summary(workbook, scenarios, formats)
        _write_inputs(workbook, scenarios, formats)
        _write_calculations(workbook, scenarios, formats)
        workbook.close()
        _validate_xlsx(candidate, scenarios)
        os.replace(candidate, OUTPUT)
    except Exception:
        candidate.unlink(missing_ok=True)
        raise

    print(f"Built and validated candidate, then atomically replaced {OUTPUT}")
    print("Verified cross-sheet numeric inputs, 96 dynamic formulas, and cached results for four scenarios × two horizons.")
    print("Benchmark cached outputs: €26,600 gross; −29.04% at 12 months; +68.14% at 36 months.")
    print("Excel UI rendering and recalculation remain for user verification; no Excel validation is claimed.")


if __name__ == "__main__":
    build()
