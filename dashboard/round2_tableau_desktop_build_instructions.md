# Round 2 Tableau Desktop build instructions

Use this path if Tableau Desktop rejects or does not render the packaged candidate:

`dashboard/companyscope_performance_dashboard_data.csv`

This is the full 28-row, Tableau-ready dataset. Connect Tableau directly to this CSV; do not use the chart-adapter CSV unless testing the packaged candidate. The `evidence_type` field distinguishes user-reported measurements, actual recorded data, deterministic synthetic checks, assumptions, and calculated estimates.

## Build the executive dashboard

1. In Tableau Desktop, select **Connect → Text file** and open `companyscope_performance_dashboard_data.csv`.
2. Confirm `value` is numeric. Keep `dashboard_view`, `label`, `series`, `unit`, `evidence_type`, and `notes` as dimensions.
3. Create the four worksheets below. Use a horizontal bar chart where appropriate, show mark labels, and include `evidence_type` and `notes` in tooltips.
4. Add all four sheets to one dashboard. Keep a visible note distinguishing the one-company benchmark, recorded execution data, saved verification labels, and ROI assumptions.

### 1. Measured workflow time savings

- Filter `dashboard_view` to **Business value benchmark**.
- Put `label` on Rows and `value` on Columns; use `series` and `unit` in the tooltip.
- Keep minutes as the displayed unit.
- The 30-minute manual and 3.4-minute assisted workflow values are user-reported for Greggs PLC, one company/task (n=1). The 26.6-minute saving is derived from those reported values. Do not present this as a general performance guarantee.

### 2. Illustrative ROI scenarios

- Filter `dashboard_view` to **ROI scenarios**.
- Put `label` on Rows and `value` on Columns; place `series` on Color or Columns to compare the 12- and 36-month horizons.
- Display `unit` and `evidence_type` in tooltips. Keep the benchmark-based scenario visibly identified as one user-reported timing combined with assumptions.
- The €50/hour rate and 100 checks/month volume are assumptions. Net ROI is not gross labour value.

### 3. Execution latency

- Filter `dashboard_view` to **Execution latency**.
- Put `label` on Rows and `value` on Columns. Create a calculated field `Latency seconds = [value] / 1000` and chart it in seconds; use `series` and `notes` in tooltips.
- Provider values are recorded stages from a saved Tesco run. The 19.194724-second LangSmith backend trace is a separately inspected Greggs trace whose connection to the separately timed 24-second benchmark run is not independently established.
- Do not label provider-stage latency as end-to-end research time.

### 4. Evidence verification classifications

- Filter `dashboard_view` to **Saved finding dispositions**.
- Put `label` on Rows and `value` on Columns.
- Label this as persisted finding classifications (3 Supported, 2 Unverified), not accuracy, semantic entailment, or a quality score.

## Preserve other Round 2 data

The same full CSV also contains deterministic evaluation results, token consumption, and calculated token-rate cost estimates. They are intentionally retained in the packaged dataset even if the compact executive dashboard omits additional charts. Synthetic deterministic checks are not live model-quality results; estimated costs are not actual invoices.

## Approved workbook

The user confirmed that the final dashboard opens in Tableau Desktop and approved it for submission. The approved workbook is [`companyscope_round2_performance.twbx`](companyscope_round2_performance.twbx); intermediate candidate packages have been removed.

## Reproduce the approved package

The workbook is based on the approved Tableau structure already in `companyscope_round2_performance.twbx`. The data generator reads retained local research/evaluation records and the full performance CSV, builds the compact chart adapter and Hyper extract, refreshes the worksheet category filters, and preserves the workbook layout and styling.

With the existing local Tableau Hyper API available, build a temporary package first:

```bash
PYTHONPATH=/tmp/companyscope-tableau-deps python3 scripts/data/build_round2_tableau_release.py \
  --output /tmp/companyscope_round2_performance_check.twbx
```

Open the temporary package in Tableau Desktop and verify it before refreshing the main deliverable. To rebuild the main workbook after verification, run the same command without `--output`:

```bash
PYTHONPATH=/tmp/companyscope-tableau-deps python3 scripts/data/build_round2_tableau_release.py
```

The generator makes no provider, database or Tableau service requests. The existing [`scripts/data/build_round2_tableau_dashboard.py`](../scripts/data/build_round2_tableau_dashboard.py) remains the upstream metric-row builder used by the package generator. No Python dependency is added to the application.
