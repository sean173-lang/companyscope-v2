"""Run synthetic-only historical and current evidence reliability evaluations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.services.corporate_research import (
    EvidenceMaterial,
    ModelFinding,
    _safe_datetime,
    classify_model_findings,
)

ROOT = Path(__file__).resolve().parents[1] / "evaluation"
FIXTURE_PATH = ROOT / "corporate_research_synthetic.json"
RELIABILITY_FIXTURE_PATH = ROOT / "corporate_research_reliability.json"


def _sources(case: dict[str, Any]) -> list[EvidenceMaterial]:
    return [
        EvidenceMaterial(
            canonical_url=source["url"],
            title=source.get("title", "Synthetic fixture source"),
            publisher=source.get("publisher", ""),
            source_type=source.get("source_type", "synthetic_fixture"),
            excerpt=source["excerpt"],
            published_at=_safe_datetime(source.get("published_at")),
        )
        for source in case["sources"]
    ]


def _finding(case: dict[str, Any]) -> ModelFinding | None:
    item = case.get("finding")
    if not item:
        return None
    return ModelFinding(
        claim=item["claim"],
        category=item["category"],
        verification_state=item["state"],
        confidence=item.get("confidence"),
        evidence=[
            {"source_index": quote["source"], "quote": quote["quote"]}
            for quote in item.get("quotes", [])
        ],
    )


def _legacy_classify(finding: ModelFinding, sources: list[EvidenceMaterial]) -> dict[str, Any]:
    """Frozen pre-upgrade behavior, retained to reproduce the 4/9 result."""
    indexes: list[int] = []
    for evidence in finding.evidence:
        if evidence.source_index >= len(sources) or evidence.source_index in indexes:
            continue
        quote = " ".join(evidence.quote.split()).casefold()
        excerpt = " ".join(sources[evidence.source_index].excerpt.split()).casefold()
        if quote in excerpt:
            indexes.append(evidence.source_index)
    state = finding.verification_state
    if state == "supported" and not indexes:
        state = "unverified"
    if state == "conflicting" and len(indexes) < 2:
        state = "unverified"
    return {
        "verification_state": state,
        "confidence": finding.confidence if state != "unverified" else None,
        "source_indexes": indexes,
    }


def _evaluate_original_case(case: dict[str, Any], *, current: bool) -> dict[str, Any]:
    sources = _sources(case)
    finding = _finding(case)
    actual = None
    if finding is not None:
        actual = (
            classify_model_findings([finding], sources)[0]
            if current
            else _legacy_classify(finding, sources)
        )
    target_state = case.get("expected_state")
    state_matches = (
        "not_applicable"
        if target_state is None
        else (actual is not None and actual["verification_state"] == target_state)
    )
    published_dates = [source.published_at for source in sources if source.published_at]
    freshness = "not_applicable"
    if published_dates:
        as_of = _safe_datetime("2026-11-28T00:00:00+00:00")
        stale = any((as_of - date).days > 730 for date in published_dates)
        freshness = (
            "stale_source_not_downgraded"
            if stale and actual and actual["verification_state"] == "supported"
            else "stale_source_detected"
        )
    publishers = {
        source.get("publisher", "").strip().casefold()
        for source in case["sources"]
        if source.get("publisher")
    }
    independent_source_check = (
        "not_applicable"
        if target_state != "conflicting"
        else "pass_distinct_publishers"
        if len(publishers) > 1
        else "fail_duplicate_publisher"
    )
    source_company_numbers = {
        source.get("company_number") for source in case["sources"] if source.get("company_number")
    }
    entity_binding = (
        "not_checked_by_engine"
        if case.get("company_number") not in source_company_numbers
        else "fixture_entities_match"
    )
    return {
        "id": case["id"],
        "title": case["title"],
        "actual_verification_state": actual["verification_state"] if actual else None,
        "actual_confidence": actual["confidence"] if actual else None,
        "expected_cautious_disposition": target_state,
        "state_matches_expectation": state_matches,
        "deterministic_quote_verification": (
            "pass" if actual and actual.get("source_indexes") else "not_applicable_or_absent"
        ),
        "entity_binding": entity_binding,
        "independent_source_check": independent_source_check,
        "freshness_check": freshness,
        "summary_check": "not_implemented_by_engine" if case.get("summary") else "not_applicable",
        "semantic_entailment": "pending_human_label",
    }


def run_baseline() -> dict[str, Any]:
    """Return the immutable historical baseline, not a current-engine score."""
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    results = [_evaluate_original_case(case, current=False) for case in fixture["cases"]]
    return {
        "fixture_source": "backend/evaluation/corporate_research_synthetic.json",
        "baseline_type": "frozen_pre_upgrade_classifier",
        "provider_calls": 0,
        "semantic_entailment_scored": False,
        "case_count": len(results),
        "state_expectations_matched": sum(
            item["state_matches_expectation"] is True for item in results
        ),
        "state_expectations_missed": sum(
            item["state_matches_expectation"] is False for item in results
        ),
        "results": results,
    }


def run_current_original_benchmark() -> dict[str, Any]:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    results = [_evaluate_original_case(case, current=True) for case in fixture["cases"]]
    return {
        "fixture_source": "backend/evaluation/corporate_research_synthetic.json",
        "provider_calls": 0,
        "ai_calls": 0,
        "live_model_quality_evaluated": False,
        "semantic_entailment_scored": False,
        "case_count": len(results),
        "state_expectations_matched": sum(
            item["state_matches_expectation"] is True for item in results
        ),
        "state_expectations_missed": sum(
            item["state_matches_expectation"] is False for item in results
        ),
        "results": results,
    }


def run_reliability_evaluation() -> dict[str, Any]:
    fixture = json.loads(RELIABILITY_FIXTURE_PATH.read_text(encoding="utf-8"))
    as_of = _safe_datetime(fixture["as_of"])
    results = []
    total_checks = matched_checks = 0
    for case in fixture["cases"]:
        sources = _sources(case)
        finding = _finding(case)
        actual_finding = None
        if finding is not None:
            outputs = classify_model_findings(
                [finding],
                sources,
                company=case.get("company"),
                registry_profile=case.get("registry_profile"),
                as_of=as_of,
            )
            actual_finding = next(
                (item for item in outputs if item["claim"] == finding.claim),
                outputs[0] if outputs else None,
            )
        quality = actual_finding.get("evidence_quality", {}) if actual_finding else {}
        actual = {
            "verification_state": actual_finding.get("verification_state")
            if actual_finding
            else None,
            "confidence": actual_finding.get("confidence") if actual_finding else None,
            **quality,
            "summary_semantic_support": "not_assessed" if case.get("summary") else "not_applicable",
            "semantic_entailment": "not_scored_pending_human_label",
            "live_model_quality": "not_evaluated",
        }
        expected = case["expected"]
        checks = {key: actual.get(key) == value for key, value in expected.items()}
        total_checks += len(checks)
        matched_checks += sum(checks.values())
        results.append({"id": case["id"], "expected": expected, "actual": actual, "checks": checks})
    return {
        "fixture_source": "backend/evaluation/corporate_research_reliability.json",
        "provider_calls": 0,
        "ai_calls": 0,
        "semantic_entailment_scored": False,
        "live_model_quality_evaluated": False,
        "case_count": len(results),
        "deterministic_checks_matched": matched_checks,
        "deterministic_checks_total": total_checks,
        "deterministic_checks_missed": total_checks - matched_checks,
        "results": results,
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "historical_baseline": run_baseline(),
                "current_original_benchmark": run_current_original_benchmark(),
                "expanded_reliability_evaluation": run_reliability_evaluation(),
            },
            indent=2,
            sort_keys=True,
        )
    )
