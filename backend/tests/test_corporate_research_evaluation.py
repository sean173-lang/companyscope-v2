import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evaluate_corporate_research_baseline import run_baseline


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
    assert all(result["semantic_entailment"] == "pending_human_label" for result in report["results"])
