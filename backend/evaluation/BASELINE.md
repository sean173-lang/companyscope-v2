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

## Interpretation limits

Exact quotation matching verifies only that quoted text occurs in captured evidence. It does not prove source authenticity, corporate identity, factual accuracy, recency, independence, or semantic entailment. The synthetic incorrect-entity case demonstrates that limitation. Human reviewers must label entailment before that capability can be measured. Confidence values are recorded as model outputs, not as calibrated probabilities.
