# Round 2 dashboard validation

## Automated checks completed (2 December 2026)

- Rebuilt `companyscope_round2_performance.twbx` from retained local data and the founder-reported benchmark CSV; no provider, database or Tableau service requests were made.
- Verified the `.twbx` archive contains one workbook, one embedded Hyper extract and one normalized chart CSV.
- Parsed the Tableau workbook and verified seven worksheet definitions and seven corresponding dashboard chart zones.
- Verified all 27 normalized observations against the Hyper extract across seven views, including five Greggs timing observations and eight 12/36-month ROI records.
- Verified benchmark points carry user-reported or derived-from-user-reported classifications; the benchmark data contains no factual accuracy percentage.
- Verified workbook caveats disclose `n=1`, no independent quality validation, synthetic deterministic checks, gross labor value versus net ROI, and cost estimates versus invoices.
- Verified the preserved ROI scenarios plus the benchmark-based illustration: annual potential gross labor value €26,600; 12-month modeled cost €37,487.18 and net ROI −29.04%; 36-month modeled cost €47,461.54 and net ROI +68.14%.
- The saved-research source contains Tesco records only; no Greggs run metadata was available to corroborate the reported 24-second duration.

Current packaged workbook SHA-256: `c68504e6d60cd427af86fbe03db651cd134a7cd5bccdedb50afe7a107ebc0597`.

## Manual Tableau rendering check

Tableau Desktop/Public was not opened. XML and Hyper checks do not prove the workbook renders correctly. Open the updated workbook and verify:

1. The dashboard opens without workbook or extract warnings.
2. The benchmark chart shows manual research, automated research, review, combined workflow and time saved in minutes.
3. KPI text and chart tooltips clearly identify founder-reported measurements, `n=1`, and the assumptions behind €26,600 gross value.
4. The ROI chart distinguishes the benchmark-based illustration from the retained Conservative/Base/Optimistic scenarios.
5. Captions do not imply that a user-reported zero-issue review is an accuracy score or that gross value is net ROI.
6. Synthetic deterministic evaluation, saved Tesco provider observations and benchmark results remain clearly separate.

Rendering status remains **not manually verified**.
