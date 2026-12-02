# Round 2 dashboard and workbook validation

## Automated checks (2 December 2026)

- Promoted the user-approved release workbook to [`companyscope_round2_performance.twbx`](companyscope_round2_performance.twbx). Removed the intermediate candidate workbooks from the submission package.
- ZIP integrity and XML parsing pass. The workbook contains one TWB, one packaged Hyper extract, the unchanged 28-row performance CSV, and its chart adapter.
- Verified seven worksheet definitions and seven dashboard charts. Relevant category filters include 5 benchmark, 8 ROI, 4 latency, 2 saved-evidence, 3 deterministic-evaluation, 4 token, and 2 estimated-cost categories.
- The Hyper extract contains 28 rows; unrelated measures remain NULL and are excluded by worksheet filters rather than converted to zero.
- Verified chart units: workflow benchmark in minutes, ROI in percent, latency in seconds, and estimated costs in USD. The complete original performance CSV is byte-for-byte unchanged in the package.
- Verified provenance distinguishes the Tesco saved-report classifications (3 Supported / 2 Unverified) from the separate Greggs LangSmith trace classifications (5 Supported / 2 Unverified). Neither is called an accuracy score.
- Verified benchmark-based illustrative values: €26,600 potential annual gross labor value under assumptions; €37,487.18 modeled 12-month cost and −29.04% net ROI; €47,461.54 modeled 36-month cost and +68.14% net ROI.
- The reproducible generator [`../scripts/data/build_round2_tableau_release.py`](../scripts/data/build_round2_tableau_release.py) was run against a temporary output path. It retained seven sheets, the seven category-filter counts above, and all 28 underlying rows. The promoted workbook was not overwritten during that generator check.

Promoted workbook SHA-256: `cb2ce08c0b5971e8ee52dce68f0fb7fa1ca483014ccef104032287bd44cefd4e`.

## Tableau Desktop visual verification

The user confirms the release candidate opened successfully in Tableau Desktop and is approved for submission. The approved workbook has now been promoted to the main deliverable.

Minor layout limitations remain: long caveat and category text may wrap when the dashboard is shown in a reduced window or scaled below its desktop canvas size. The user accepted the displayed filters, units, data and layout for submission.

## Excel visual verification

The user reports visually opening [`../cost_estimation/companyscope_round2_roi_model.xlsx`](../cost_estimation/companyscope_round2_roi_model.xlsx) in Microsoft Excel and confirming the displayed calculations:

| Horizon | Modeled cost | Potential gross labor value | Net ROI |
| --- | ---: | ---: | ---: |
| 12 months | €37,487.18 | €26,600 | −29.04% |
| 36 months | €47,461.54 | €79,800 | +68.14% |

The workbook retains editable inputs and formulas. Manually changing an assumption and confirming Excel recalculates the outputs has **not** been verified.

## Evidence and interpretation limits

- Greggs benchmark timings are founder-reported for one company/task (n=1), with possible familiarity bias and no independent quality validation.
- The 19.194724-second Greggs LangSmith backend trace is not independently linked to the separate 24-second end-to-end benchmark timing.
- Tesco and Greggs finding counts are saved system classifications, not semantic entailment or factual accuracy measurements.
- Deterministic evaluations are synthetic checks, not live model-quality results. Model token-rate costs are calculated estimates, not actual invoices.
- ROI volume and hourly rate are assumptions; gross labor value is distinct from cost-adjusted net ROI.
