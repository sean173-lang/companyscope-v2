# LangSmith and evaluation evidence

This directory is a **repository evidence index**, not a copied LangSmith export or a newly created remote LangSmith folder. It uses retained trace records, the user-inspected Greggs trace screenshots, and the existing offline synthetic evaluation. No trace was created or fetched and no provider request was made for this update.

## Files

- [`trace_evidence.csv`](trace_evidence.csv): five trace records, including the user-verified Greggs trace. Empty fields mean the trace UI or retained evidence did not provide the value.
- [`screenshots/`](screenshots/): two original user Desktop screenshots of the Greggs LangSmith trace result and duration panels.
- [`evaluation_cases.csv`](evaluation_cases.csv): case-level synthetic deterministic checks. Rows include the frozen pre-upgrade result, current-engine rerun of the original set, and expanded reliability suite. It is not a live model evaluation.
- [`evaluation_summary.csv`](evaluation_summary.csv): compact Tableau/LangSmith-style scorecard view of those three evaluation sets.
- Original trace metadata: [`docs/evidence/tesco_profile_retrieval_20261127.json`](../docs/evidence/tesco_profile_retrieval_20261127.json), [`docs/evidence/tesco_e2e_openai_failure_20261127.json`](../docs/evidence/tesco_e2e_openai_failure_20261127.json), [`docs/evidence/tesco_e2e_persistence_failure_20261127.json`](../docs/evidence/tesco_e2e_persistence_failure_20261127.json), and [`docs/evidence/tesco_plc_20261128T075724Z.json`](../docs/evidence/tesco_plc_20261128T075724Z.json).

The two successful completed Tesco research traces are `19725e16-441d-42e4-9bfc-a681f672afd0` and `9c2fef9d-6bb0-4004-b11e-3eba1a21688d`. The later trace was independently verified after immediate read-back had returned no trace ID. The other retained Tesco traces document an OpenAI-stage failure and an analysis success followed by persistence failure. A failed registry-resolution trace exists in diagnostic evidence but is omitted from this research-run trace table because it stopped before AI analysis; see [`docs/evidence/uk_registry_analysis_diagnostics_20261128.json`](../docs/evidence/uk_registry_analysis_diagnostics_20261128.json).

### User-verified Greggs trace (2 December 2026)

The user inspected trace `329cf833-c718-4b95-8ada-f13379daab7a` in LangSmith. The screenshots show run name `companyscope.round1.corporate_research`, status `succeeded`, jurisdiction `GB`, backend duration **19.194724 seconds**, seven total findings, five labelled supported, and two labelled unverified. The trace displays company-name SHA-256 `a761972403b21397c969868ce2d6c094ae0ab5865b9c5b1876a5ca86cb094c5d`; it matches the SHA-256 of lowercase `greggs plc`. The trace view represents both the company name and summary by hashes, rather than displaying their plaintext.

The trace corroborates the company identity and supplies a measured backend duration. It does **not** establish that this trace is the exact execution timed in the separate 24-second user-reported end-to-end benchmark. Report the durations separately: **19.194724 seconds backend trace duration** versus **24 seconds user-reported automated end-to-end duration**. Their difference is not evidence of a discrepancy because the benchmark-run linkage and timing boundaries are not independently established. The five `supported` labels are trace output dispositions, not a factual-accuracy score or independent semantic validation. The screenshots do not expose token counts or cost; those fields remain blank and no execution cost is claimed.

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

Human-reviewed semantic labels should be stored separately from deterministic checks and include reviewer/date/adjudication information. Do not infer token use or cost from duration or finding counts.
