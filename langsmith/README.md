# LangSmith and evaluation evidence

This directory is a **repository evidence index**, not a copied LangSmith export or a newly created remote LangSmith folder. It uses only genuine retained trace identifiers/metadata and the existing offline synthetic evaluation. No trace was created or fetched to prepare this package.

## Files

- [`trace_evidence.csv`](trace_evidence.csv): four saved trace records, with known status, date, model, findings and token/latency fields. Empty fields mean the sanitized repository record did not retain the value.
- [`evaluation_cases.csv`](evaluation_cases.csv): case-level synthetic deterministic checks. Rows include the frozen pre-upgrade result, current-engine rerun of the original set, and expanded reliability suite. It is not a live model evaluation.
- [`evaluation_summary.csv`](evaluation_summary.csv): compact Tableau/LangSmith-style scorecard view of those three evaluation sets.
- Original trace metadata: [`docs/evidence/tesco_profile_retrieval_20261127.json`](../docs/evidence/tesco_profile_retrieval_20261127.json), [`docs/evidence/tesco_e2e_openai_failure_20261127.json`](../docs/evidence/tesco_e2e_openai_failure_20261127.json), [`docs/evidence/tesco_e2e_persistence_failure_20261127.json`](../docs/evidence/tesco_e2e_persistence_failure_20261127.json), and [`docs/evidence/tesco_plc_20261128T075724Z.json`](../docs/evidence/tesco_plc_20261128T075724Z.json).

The two successful completed research traces are `19725e16-441d-42e4-9bfc-a681f672afd0` and `9c2fef9d-6bb0-4004-b11e-3eba1a21688d`. The later trace was independently verified after immediate read-back had returned no trace ID. The other retained traces document an OpenAI-stage failure and an analysis success followed by persistence failure. A failed registry-resolution trace exists in diagnostic evidence but it is omitted from this research-run trace table because it stopped before AI analysis; see [`docs/evidence/uk_registry_analysis_diagnostics_20261128.json`](../docs/evidence/uk_registry_analysis_diagnostics_20261128.json).

## Actual usage and cost status

The 28 November completed run recorded 2,109 input tokens, 693 output tokens, and 11,697 ms OpenAI latency. The earlier successful analysis/persistence-failure trace recorded 2,066 input and 571 output tokens; latency was not retained. At the documented standard uncached `gpt-4o-mini` rates checked 30 November 2026 ($0.15 per million input tokens and $0.60 per million output tokens), the token-only estimates are **$0.00073215** and **$0.00065250** respectively. These are calculated list-price estimates, not invoice data or billed totals. No actual provider bill was retained. The other trace rows have insufficient token data for calculation.

Source: [OpenAI GPT-4o mini model/pricing page](https://developers.openai.com/api/docs/models/compare?model=gpt-4o-mini). Do not use these prices without checking the provider's current rate card and actual account terms.

## Evaluation interpretation

- Frozen original synthetic baseline: 4 of 9 finding-disposition expectations matched; 5 missed.
- Current-engine rerun of the same 10-case set: 8 of 9 scored expectations matched; 1 missed because the correct-identity case is left `unverified` rather than the fixture's expected `supported` disposition.
- Expanded reliability suite: 36 of 36 deterministic checks matched across 13 synthetic cases.
- All sets: zero AI/provider calls; semantic entailment unscored; live model quality not evaluated.

Exact quote presence and reference integrity are deterministic checks only. They do not establish semantic support, factual truth, model accuracy, user benefit or safe legal reliance. See [`backend/evaluation/BASELINE.md`](../backend/evaluation/BASELINE.md) and [`dashboard/`](../dashboard/).

## Future LangSmith review

Use the trace IDs in `trace_evidence.csv` to find existing retained runs in the configured LangSmith project. Do not add screenshots, cost totals, evaluator labels or latency results unless captured from the actual account and clearly tied to a run. Human-reviewed semantic labels should be stored separately from deterministic checks and include reviewer/date/adjudication information.
