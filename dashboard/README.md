# CompanyScope performance dashboard data

## Round 2 Tableau deliverable

[`companyscope_round2_performance.twbx`](companyscope_round2_performance.twbx) is a new packaged executive dashboard built from retained CompanyScope research and offline evaluation evidence. It is separate from the original Round 1 register-statistics workbook, which remains unchanged.

The dashboard contains seven views: the founder-reported Greggs benchmark, recorded execution latency, persisted finding dispositions, deterministic evaluation results, recorded model token usage, calculated token-rate cost estimates, and ROI scenarios. Execution latency keeps the Tesco provider stages separate from the verified Greggs LangSmith backend duration. The benchmark reports one matched task (n=1); the Greggs trace's connection to that exact timed execution is unverified. It is not independent quality validation. The €26,600 annual gross labor-value illustration assumes €50/hour and 100 checks/month; net ROI separately deducts modeled costs. It is not a forecast or guaranteed saving.

See [`round2_performance_dashboard_documentation.md`](round2_performance_dashboard_documentation.md) for metric definitions and refresh instructions, and [`round2_dashboard_validation.md`](round2_dashboard_validation.md) for automated checks and the outstanding manual Tableau rendering check.

The packaged workbook embeds its Hyper extract and a copy of the normalized chart CSV. The editable support datasets remain alongside it: `companyscope_performance_dashboard_data.csv`, `companyscope_provider_latencies.csv`, `round2_roi_scenarios.csv`, and [`../benchmark/round2_greggs_20261202_results.csv`](../benchmark/round2_greggs_20261202_results.csv). The trace record and original screenshots are documented in [`../langsmith/README.md`](../langsmith/README.md).

Rebuild from the repository root with the existing Tableau Hyper API environment:

```bash
PYTHONPATH=/tmp/companyscope-tableau-deps python3 scripts/data/build_round2_tableau_dashboard.py
```

The build uses local retained files only. It does not contact Companies House, Tavily, OpenAI, LangSmith, a database or Tableau Cloud.

## Round 2 interpretation

These clean CSVs prepare a product-performance view for Tableau or similar BI. They are separate from the existing aggregate Companies House register dashboard and its general UK register statistics.

## Datasets

- [`companyscope_saved_research_runs.csv`](companyscope_saved_research_runs.csv): four genuine saved Tesco research attempts/records with dates, workflow stage, persisted-output counts, available provider usage and trace IDs. Token/latency/cost columns are blank if the saved record did not include the value. `openai_estimated_cost_usd` is a standard uncached token-rate calculation, not an invoice.
- [`companyscope_deterministic_evaluation_summary.csv`](companyscope_deterministic_evaluation_summary.csv): frozen historical baseline, current rerun of the original fixture, and the expanded synthetic reliability suite.
- [`companyscope_deterministic_evaluation_cases.csv`](companyscope_deterministic_evaluation_cases.csv): individual historical/current disposition expectations and expanded deterministic checks. Each row in the expanded set is one check; use the summary CSV for aggregate check totals.
- [`../benchmark/round2_greggs_20261202_results.csv`](../benchmark/round2_greggs_20261202_results.csv): user-reported timings and derived time saving for Greggs PLC, 2026-12-02.
- [`../benchmark/round2_results_template.csv`](../benchmark/round2_results_template.csv): task-level template; fields not captured in the reported exercise remain blank.

## Interpretation

The latest offline evaluation has 8/9 original fixture dispositions matched (one correct-identity case is conservatively unverified) and 36/36 deterministic checks matched across 13 expanded synthetic cases. The frozen pre-upgrade original fixture result remains 4/9. These are synthetic deterministic classifier checks only: zero AI/provider calls, no semantic entailment scoring, and no live model-quality evaluation. Do not combine their denominator with human-reviewed factual accuracy.

The saved-run data is a small operational sample of Tesco PLC and must be labelled `n=2 completed research runs` when plotting completed-run results; failed attempts may be shown separately. The Greggs result is a separate founder-reported measurement (`n=1 company/task`), with potential familiarity bias and no independent quality validation. Do not combine its review observation with deterministic checks or claim universal accuracy, typical savings, or guaranteed ROI.

## Recommended Tableau sheets

1. Completed runs: date, run ID alias, finding/source counts, persistence state.
2. Provider usage: provider, latency and token counts where actually recorded; visibly label null coverage.
3. Synthetic evaluation: frozen baseline versus current result, with synthetic/deterministic labels and check count.
4. Business value benchmark: plot only the recorded time measures in minutes; label user-reported points and `n=1`. Keep quality score charts blank because no denominator or independent adjudication is available.

Costs should be sourced from invoices for actual spend. Keep calculated token estimates in a separate view and label them as list-rate estimates. Preserve source filenames and evaluation-set names when importing.
