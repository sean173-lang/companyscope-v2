import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evaluate_corporate_research_baseline import (
    run_baseline,
    run_current_original_benchmark,
    run_reliability_evaluation,
)


def test_synthetic_evaluation_baseline_reports_known_gaps_without_claiming_semantic_scoring():
    report = run_baseline()
    results = {result["id"]: result for result in report["results"]}

    assert report["provider_calls"] == 0
    assert report["semantic_entailment_scored"] is False
    assert report["case_count"] == 10
    assert results["correct_identity"]["actual_verification_state"] == "supported"
    assert results["unsupported_factual_conclusion"]["actual_verification_state"] == "unverified"
    assert results["incorrect_entity_attribution"]["actual_verification_state"] == "supported"
    assert results["verbatim_but_non_supporting_quote"]["actual_verification_state"] == "supported"
    assert results["duplicate_syndicated_conflict"]["actual_verification_state"] == "conflicting"
    assert results["outdated_information"]["freshness_check"] == "stale_source_not_downgraded"
    assert results["misleading_model_confidence"]["actual_confidence"] == 0.99
    assert results["unsupported_report_summary"]["summary_check"] == "not_implemented_by_engine"
    assert all(
        result["semantic_entailment"] == "pending_human_label" for result in report["results"]
    )


def test_historical_baseline_is_preserved_and_current_original_benchmark_is_separate():
    historical = run_baseline()
    current = run_current_original_benchmark()

    assert (historical["state_expectations_matched"], historical["state_expectations_missed"]) == (
        4,
        5,
    )
    assert current["provider_calls"] == current["ai_calls"] == 0
    assert (current["state_expectations_matched"], current["state_expectations_missed"]) == (8, 1)
    assert (
        next(item for item in current["results"] if item["id"] == "correct_identity")[
            "actual_verification_state"
        ]
        == "unverified"
    )


def test_expanded_reliability_fixtures_keep_deterministic_and_semantic_metrics_separate():
    report = run_reliability_evaluation()

    assert report["case_count"] == 13
    assert report["provider_calls"] == report["ai_calls"] == 0
    assert report["deterministic_checks_matched"] == report["deterministic_checks_total"]
    assert report["semantic_entailment_scored"] is False
    assert report["live_model_quality_evaluated"] is False
    assert all(
        item["actual"]["semantic_entailment"] == "not_scored_pending_human_label"
        for item in report["results"]
    )
