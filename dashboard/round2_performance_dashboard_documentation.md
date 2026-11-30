# Round 2 performance dashboard

## Purpose

This Tableau workbook gives a law-firm executive a compact view of CompanyScope's retained run evidence, deterministic reliability checks and illustrative business case. It separates observed product evidence from synthetic tests and financial assumptions. It does not establish commercial performance or legal research quality.

## Views and metric definitions

| View | Definition | Classification and limits |
| --- | --- | --- |
| Provider latency | Recorded provider-stage elapsed milliseconds for the 28 November 2026 Tesco PLC run. Companies House profile: 185 ms; Tavily search: 1,114 ms; OpenAI analysis: 11,697 ms. | Actual recorded values, one run only. Not a typical-latency estimate. |
| Saved finding dispositions | Count of findings with the latest persisted report's stored disposition: 3 Supported and 2 Unverified. | Actual stored labels. They are not human-reviewed accuracy scores; a matching quote alone does not prove semantic support. |
| Deterministic evaluation | Matched expected outcomes divided by scored checks: frozen historical fixture 4/9; current run of the same fixture 8/9; expanded synthetic fixture 36/36. | Synthetic deterministic checks, no model calls. Not semantic entailment or live AI accuracy. The current 8/9 includes one deliberately conservative unverified disposition. |
| Model token consumption | Recorded input and output tokens for two completed OpenAI analyses: 2,066 + 571 tokens on 27 November (report persistence failed after analysis) and 2,109 + 693 tokens on 28 November (report persisted). | Actual provider usage recorded for these calls. The 27 November row is an analysis attempt, not a saved report. |
| Calculated model cost | Input/output tokens multiplied by the documented uncached `gpt-4o-mini` rates: $0.15 per million input tokens and $0.60 per million output tokens. | Calculated estimate, not provider invoice or actual billed cost. Rates and source link are recorded in [`../langsmith/README.md`](../langsmith/README.md). Costs are displayed in micro-USD for chart readability. |
| ROI scenarios | Net ROI = (assumed labor value − assumed all-in costs) / assumed all-in costs. All-in cost includes implementation, annual maintenance, monthly platform/API estimate and USD/EUR conversion. Labor value uses annual research volume × net hours saved per case after review × assumed hourly labor value. | Conservative, base and optimistic assumptions at 12 and 36 months. No benchmark has measured time saved or review effort; these are scenarios, not forecasts or realized ROI. |

The ROI support file [`round2_roi_scenarios.csv`](round2_roi_scenarios.csv) contains the source assumptions and derived values so they can be changed when benchmark data is available. It also contains break-even hours. Current assumptions are summarized in [`../cost_estimation/round2_roi_scenarios.md`](../cost_estimation/round2_roi_scenarios.md).

## Supporting datasets

- [`companyscope_saved_research_runs.csv`](companyscope_saved_research_runs.csv): sanitized saved run and attempt records, including retained token use, execution/persistence state, source counts and trace references. Empty cells mean the evidence artifact did not retain the metric.
- [`companyscope_provider_latencies.csv`](companyscope_provider_latencies.csv): the three provider stage timings available for the latest saved run.
- [`companyscope_deterministic_evaluation_summary.csv`](companyscope_deterministic_evaluation_summary.csv) and [`companyscope_deterministic_evaluation_cases.csv`](companyscope_deterministic_evaluation_cases.csv): frozen/current synthetic reliability results and individual cases.
- [`companyscope_performance_dashboard_data.csv`](companyscope_performance_dashboard_data.csv): normalized chart observations embedded in the workbook, with `evidence_type` distinguishing actual, synthetic, calculated and assumed values.
- [`../benchmark/round2_results_template.csv`](../benchmark/round2_results_template.csv): manual-versus-assisted comparison template. Its unmeasured cells remain blank.

## Refresh and update procedure

1. Update the sanitized saved-run, latency, evaluation or ROI CSV only from retained evidence or explicitly revised assumptions. Keep manual time and review measurements blank until recorded.
2. Run `PYTHONPATH=/tmp/companyscope-tableau-deps python3 scripts/data/build_round2_tableau_dashboard.py` from the repository root.
3. Open `companyscope_round2_performance.twbx` in Tableau Desktop/Public and check the six views, labels, filters/marks, footnotes and presentation at dashboard size.
4. Record any visual changes and a dated manual rendering result in [`round2_dashboard_validation.md`](round2_dashboard_validation.md).

The generator uses the same local Hyper packaging approach as Round 1. It reads local repository evidence and writes a separate Round 2 workbook; it does not modify the Round 1 workbook or call providers, a database or Tableau services.

## Interpretation limits

The saved sample covers one UK company and two successful persisted reports, with a few additional attempts whose persistence or provider outcome differed. These records cannot establish representative latency, factual accuracy, demand, time savings, human-review burden, commercial costs or legal outcomes. No actual manual-vs-CompanyScope benchmark results are included. Deterministic checks evaluate defined code behaviors only; semantic support still requires appropriate human or separately validated evaluation.
