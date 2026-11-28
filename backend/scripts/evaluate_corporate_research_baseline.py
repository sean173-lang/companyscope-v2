"""Run a deterministic, synthetic-only baseline without invoking providers."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from app.services.corporate_research import (
    EvidenceMaterial,
    ModelFinding,
    _safe_datetime,
    classify_model_findings,
)

FIXTURE_PATH = (
    Path(__file__).resolve().parents[1]
    / "evaluation"
    / "corporate_research_synthetic.json"
)


def evaluate_fixture(case: dict[str, Any]) -> dict[str, Any]:
    sources = [
        EvidenceMaterial(
            canonical_url=source["url"],
            title="Synthetic fixture source",
            publisher=source["publisher"],
            source_type="synthetic_fixture",
            excerpt=source["excerpt"],
            published_at=_safe_datetime(source.get("published_at")),
        )
        for source in case["sources"]
    ]
    finding_data = case.get("finding")
    if finding_data is None:
        actual = None
        quote_verification = "not_applicable"
    else:
        finding = ModelFinding(
            claim=finding_data["claim"],
            category=finding_data["category"],
            verification_state=finding_data["state"],
            confidence=finding_data.get("confidence"),
            evidence=[
                {"source_index": reference["source"], "quote": reference["quote"]}
                for reference in finding_data["quotes"]
            ],
        )
        actual = classify_model_findings([finding], sources)[0]
        quote_verification = (
            "pass" if actual["source_indexes"] else "fail_no_verbatim_reference"
        )

    target_state = case.get("expected_state")
    state_matches_expectation = (
        "not_applicable" if target_state is None else actual["verification_state"] == target_state
    )
    source_company_numbers = {
        source.get("company_number") for source in case["sources"] if source.get("company_number")
    }
    entity_binding = (
        "not_checked_by_engine"
        if case.get("company_number") not in source_company_numbers
        else "fixture_entities_match"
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
    published_dates = [
        parsed
        for source in case["sources"]
        if (parsed := _safe_datetime(source.get("published_at"))) is not None
    ]
    freshness_check = (
        "not_checked_by_engine"
        if published_dates
        else "not_applicable"
    )
    if published_dates:
        as_of = datetime.fromisoformat("2026-11-28T00:00:00+00:00")
        stale = any((as_of - published).days > 730 for published in published_dates)
        freshness_check = "stale_source_not_downgraded" if stale and actual and actual["verification_state"] == "supported" else "stale_source_detected"

    summary_check = (
        "not_implemented_by_engine" if case.get("summary") else "not_applicable"
    )
    return {
        "id": case["id"],
        "title": case["title"],
        "actual_verification_state": actual["verification_state"] if actual else None,
        "actual_confidence": actual["confidence"] if actual else None,
        "expected_cautious_disposition": target_state,
        "state_matches_expectation": state_matches_expectation,
        "deterministic_quote_verification": quote_verification,
        "entity_binding": entity_binding,
        "independent_source_check": independent_source_check,
        "freshness_check": freshness_check,
        "summary_check": summary_check,
        "semantic_entailment": "pending_human_label",
    }


def run_baseline() -> dict[str, Any]:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    results = [evaluate_fixture(case) for case in fixture["cases"]]
    return {
        "fixture_source": "backend/evaluation/corporate_research_synthetic.json",
        "provider_calls": 0,
        "semantic_entailment_scored": False,
        "semantic_label_note": fixture["semantic_labels"],
        "case_count": len(results),
        "state_expectations_matched": sum(
            result["state_matches_expectation"] is True for result in results
        ),
        "state_expectations_missed": sum(
            result["state_matches_expectation"] is False for result in results
        ),
        "known_unimplemented_checks": sum(
            result["summary_check"] == "not_implemented_by_engine" for result in results
        ),
        "results": results,
    }


if __name__ == "__main__":
    print(json.dumps(run_baseline(), indent=2, sort_keys=True))
