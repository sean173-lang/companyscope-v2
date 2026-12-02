# Round 2 performance dashboard

## Purpose

This Tableau workbook gives a law-firm executive a compact view of CompanyScope's retained run evidence, deterministic reliability checks and illustrative business case. It separates observed product evidence from synthetic tests and financial assumptions. It does not establish commercial performance or legal research quality.

## Views and metric definitions

| View | Definition | Classification and limits |
| --- | --- | --- |
| Execution latency | Three recorded provider-stage timings for one 28 November 2026 Tesco research run (185 ms Companies House, 1,114 ms Tavily, 11,697 ms OpenAI), plus a 19,194.724 ms backend duration from the user-inspected 2 December Greggs LangSmith trace. | Actual recorded values from separate executions; neither is a typical-latency estimate. The polished workbook displays these in seconds. The Greggs backend trace is not proven to be the 24-second end-to-end benchmark run. |
| Evidence classifications | Latest persisted Tesco report: 3 Supported and 2 Unverified. Separate user-inspected Greggs LangSmith trace: 5 Supported and 2 Unverified. | Stored classification labels from distinct evidence records. They are not human-reviewed accuracy scores; a matching quote alone does not prove semantic support. |
| Deterministic evaluation | Matched expected outcomes divided by scored checks: frozen historical fixture 4/9; current run of the same fixture 8/9; expanded synthetic fixture 36/36. | Synthetic deterministic checks, no model calls. Not semantic entailment or live AI accuracy. The current 8/9 includes one deliberately conservative unverified disposition. |
| Model token consumption | Recorded input and output tokens for two completed OpenAI analyses: 2,066 + 571 tokens on 27 November (report persistence failed after analysis) and 2,109 + 693 tokens on 28 November (report persisted). | Actual provider usage recorded for these calls. The 27 November row is an analysis attempt, not a saved report. |
| Calculated model cost | Input/output tokens multiplied by the documented uncached `gpt-4o-mini` rates: $0.15 per million input tokens and $0.60 per million output tokens. | Calculated estimate, not provider invoice or actual billed cost. Rates and source link are recorded in [`../langsmith/README.md`](../langsmith/README.md). The source CSV stores micro-USD; the polished workbook displays the equivalent USD amounts. |
| Business value benchmark | Greggs PLC, 2 Dec 2026: 30 minutes manual, 24 seconds automated CompanyScope, 3 minutes review, 3.4 minutes combined assisted, 26.6 minutes saved and 88.67% reduction. | Founder-reported single company/task (n=1); not independently timestamped or quality validated. The LangSmith trace corroborates Greggs identity and separately records 19.194724 seconds backend duration; the exact relationship to the timed run remains unverified. “Zero errors found” is a user review observation, not an accuracy rate. |
| ROI scenarios | Gross labor value = annual checks × net hours saved/check after review × hourly value. Net ROI = (gross labor value − modeled all-in cost) / modeled all-in cost. | Existing conservative/base/optimistic assumptions remain. A separate illustration applies the user-reported 26.6 minutes to assumed €50/hour and 100 checks/month: €26,600 potential annual gross labor value. Compared with existing Base cost assumptions, illustrative net ROI is −29.04% at 12 months and +68.14% at 36 months. Inputs are not validated forecasts or realized ROI. |

The benchmark observations are in [`../benchmark/round2_greggs_20261202_results.csv`](../benchmark/round2_greggs_20261202_results.csv). The LangSmith run and trace-level duration are in [`../langsmith/trace_evidence.csv`](../langsmith/trace_evidence.csv); original screenshots are in [`../langsmith/screenshots/`](../langsmith/screenshots/). The ROI support file [`round2_roi_scenarios.csv`](round2_roi_scenarios.csv) retains the original scenarios and adds a benchmark-based illustration with assumptions and derived values. It includes break-even hours. See [`../cost_estimation/round2_roi_scenarios.md`](../cost_estimation/round2_roi_scenarios.md).

## Supporting datasets

- [`companyscope_saved_research_runs.csv`](companyscope_saved_research_runs.csv): sanitized saved run and attempt records, including retained token use, execution/persistence state, source counts and trace references. Empty cells mean the evidence artifact did not retain the metric.
- [`companyscope_provider_latencies.csv`](companyscope_provider_latencies.csv): the three provider stage timings available for the latest saved run.
- [`companyscope_deterministic_evaluation_summary.csv`](companyscope_deterministic_evaluation_summary.csv) and [`companyscope_deterministic_evaluation_cases.csv`](companyscope_deterministic_evaluation_cases.csv): frozen/current synthetic reliability results and individual cases.
- [`companyscope_performance_dashboard_data.csv`](companyscope_performance_dashboard_data.csv): normalized chart observations embedded in the workbook, with `evidence_type` distinguishing actual, synthetic, calculated and assumed values.
- [`../benchmark/round2_greggs_20261202_results.csv`](../benchmark/round2_greggs_20261202_results.csv): user-reported timings and derived measures for one task; no accuracy percentage is recorded.
- [`../benchmark/round2_results_template.csv`](../benchmark/round2_results_template.csv): reusable task-level template; fields not reported/measured remain blank.

## Refresh and update procedure

1. Update saved-run, latency and evaluation CSVs only from retained evidence. Update the benchmark dataset only from attributable measurements. Keep quality percentages blank until independently scored.
2. Build to a temporary path first with `PYTHONPATH=/tmp/companyscope-tableau-deps python3 scripts/data/build_round2_tableau_release.py --output /tmp/companyscope_round2_performance_check.twbx`.
3. Open and inspect the temporary output in Tableau Desktop. If accepted, run `PYTHONPATH=/tmp/companyscope-tableau-deps python3 scripts/data/build_round2_tableau_release.py` to refresh the main workbook from its approved layout template.
4. Record the dated manual rendering result in [`round2_dashboard_validation.md`](round2_dashboard_validation.md).

The release generator reuses the approved workbook's Tableau-authored XML, layout, and styling; the existing [`scripts/data/build_round2_tableau_dashboard.py`](../scripts/data/build_round2_tableau_dashboard.py) supplies the retained metric rows. The generator uses the existing local Tableau Hyper API and makes no provider, database or Tableau service requests.

## Interpretation limits

The user-reported benchmark covers one company/task and cannot establish representative latency, factual accuracy, demand, guaranteed time savings, customer ROI, or law-firm outcomes. The LangSmith trace corroborates the company identity, but the 19.194724-second backend duration is not established as the exact 24-second benchmark execution. The user's report of no issues found is not independent quality validation. The trace's five supported finding labels are not an accuracy score. Deterministic checks evaluate code behaviors only; semantic support still requires appropriate human or separately validated evaluation. No token usage or execution cost is claimed for the Greggs trace.
