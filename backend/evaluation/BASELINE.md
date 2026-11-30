# Corporate research synthetic evaluation baseline

Run from `backend/` with the repository Python 3.11 environment:

```sh
PYTHONPATH=. ../.venv/bin/python scripts/evaluate_corporate_research_baseline.py
```

The deterministic fixture set contains ten synthetic scenarios and performs zero provider calls. It exercises the current evidence classifier and reports deterministic quote presence, expected verification disposition, source publisher diversity, entity-binding gaps, source age, and summary-evaluation coverage. It does not modify production prompts or evidence classification.

## Baseline (2026-11-28)

- 10 scenarios; 0 provider calls.
- 4 of 9 finding-level disposition expectations matched; 5 missed.
- 1 known unimplemented check: report summaries are not evaluated against findings.
- Semantic entailment labels are pending independent human review and are not scored.

The five misses expose current engine behavior:

1. A verbatim quote from a different registered entity remains `supported`.
2. A verbatim but irrelevant quote remains `supported`; exact text matching does not establish that a quote entails a claim.
3. Two URLs from one publisher can be classified as conflicting evidence, without deduplication of syndicated material.
4. A stale source can remain `supported`; freshness is not used to downgrade it.
5. High model confidence can remain attached to irrelevant quoted evidence and is not calibrated by this deterministic harness.

The four matching cases are the correct-identity quote, an unsupported conclusion without a quote, conflicting statements from distinct publishers, and a missing registry field left unverified. These outcomes describe this synthetic baseline only and do not establish factual accuracy for real research.

## Offline rerun (2026-11-30)

The same original 10-case fixture was rerun with the current engine and no provider calls. It matched **8 of 9 scored finding-disposition expectations**; the unsupported-summary case remains unscored. The one mismatch is `correct_identity`: the current engine conservatively returned `unverified` where the fixture expected `supported`. This is not evidence of worsened factual accuracy; the expectation concerns deterministic disposition only.

The separate expanded reliability suite had **13 synthetic cases and 36/36 deterministic checks matched**. It covered the configured quote-presence, entity-attribution, URL/publisher independence, freshness, contradiction, summary limitation, confidence, prompt-injection and registry-coverage checks. It does not score semantic entailment. Both current evaluation sets made zero AI/provider calls and did not evaluate live model quality. Machine-readable outputs are in [`dashboard/companyscope_deterministic_evaluation_summary.csv`](../../dashboard/companyscope_deterministic_evaluation_summary.csv) and [`langsmith/evaluation_summary.csv`](../../langsmith/evaluation_summary.csv).

## Interpretation limits

Exact quotation matching verifies only that quoted text occurs in captured evidence. It does not prove source authenticity, corporate identity, factual accuracy, recency, independence, or semantic entailment. The synthetic incorrect-entity case demonstrates that limitation. Human reviewers must label entailment before that capability can be measured. Confidence values are recorded as model outputs, not as calibrated probabilities.
