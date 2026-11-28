import uuid
from datetime import UTC, datetime
from decimal import Decimal

from app.services.snapshots import (
    build_corporate_change_record,
    compare_snapshots,
    snapshot_fingerprint,
)


def test_snapshot_fingerprint_is_independent_of_mapping_key_order() -> None:
    first = {"name": "Example Ltd", "registration": {"number": "123", "capital": Decimal("10.00")}}
    second = {"registration": {"capital": Decimal("10.00"), "number": "123"}, "name": "Example Ltd"}

    assert snapshot_fingerprint(first) == snapshot_fingerprint(second)


def test_snapshot_diff_is_stable_and_reports_added_removed_and_updated_fields() -> None:
    previous = {"status": "active", "address": {"town": "Leeds", "postcode": "LS1"}}
    current = {"status": "dissolved", "address": {"town": "Leeds"}, "company_number": "123"}

    changes = compare_snapshots(previous, current)

    assert [(item.field_path, item.change_type) for item in changes] == [
        ("address.postcode", "removed"),
        ("company_number", "added"),
        ("status", "updated"),
    ]
    assert compare_snapshots(previous, current) == changes


def test_snapshot_fingerprint_normalizes_utc_datetime() -> None:
    instant = datetime(2026, 1, 2, 3, 4, tzinfo=UTC)

    assert snapshot_fingerprint({"at": instant}) == snapshot_fingerprint(
        {"at": instant.isoformat()}
    )


def test_identical_snapshots_do_not_generate_change_differences() -> None:
    snapshot = {
        "snapshot_schema_version": 2,
        "jurisdiction": "GB",
        "register_id": "01234567",
        "status": "active",
        "registry_profile": {"data": {"sic_codes": ["62020"]}},
    }

    assert compare_snapshots(snapshot, snapshot) == []


def test_model_intelligence_is_not_reported_as_a_corporate_registry_change() -> None:
    previous = {
        "snapshot_schema_version": 7,
        "name": "Synthetic Ltd",
        "intelligence": {"summary": "First run"},
    }
    current = {
        "snapshot_schema_version": 7,
        "name": "Synthetic Ltd",
        "intelligence": {"summary": "Different model wording"},
    }
    assert compare_snapshots(previous, current) == []


def test_registry_field_capture_metadata_does_not_create_false_company_change() -> None:
    previous = {
        "snapshot_schema_version": 7,
        "registry_profile": {
            "data": {"sic_codes": [], "registry_field_coverage": {"sic_codes": "not_returned"}}
        },
    }
    current = {
        "snapshot_schema_version": 7,
        "registry_profile": {
            "data": {
                "sic_codes": [],
                "registry_field_coverage": {"sic_codes": "returned_without_value"},
            }
        },
    }
    assert compare_snapshots(previous, current) == []


def test_legacy_snapshot_does_not_report_new_registry_profile_as_company_change() -> None:
    legacy = {
        "jurisdiction": "GB",
        "register_id": "01234567",
        "name": "Synthetic Example Limited",
        "status": "active",
        "source_urls": ["https://registry.example/SYN-001"],
    }
    enriched = {
        **legacy,
        "snapshot_schema_version": 2,
        "registry_profile": {
            "data": {
                "sic_codes": ["62020"],
                "accounts": {"overdue": False},
            },
            "source": {"provider": "Companies House"},
        },
    }

    assert compare_snapshots(legacy, enriched) == []


def test_registry_profile_changes_are_compared_after_both_snapshots_are_enriched() -> None:
    previous = {
        "snapshot_schema_version": 2,
        "name": "Synthetic Example Limited",
        "registry_profile": {"data": {"sic_codes": ["62020"]}},
    }
    current = {
        "snapshot_schema_version": 2,
        "name": "Synthetic Example Limited",
        "registry_profile": {"data": {"sic_codes": ["63110"]}},
    }

    changes = compare_snapshots(previous, current)

    assert [(change.field_path, change.change_type) for change in changes] == [
        ("registry_profile.data.sic_codes", "updated")
    ]


def test_first_governance_capture_does_not_create_false_change_from_v2_snapshot() -> None:
    previous = {
        "snapshot_schema_version": 2,
        "name": "Synthetic Example Limited",
        "registry_profile": {"data": {"sic_codes": ["62020"]}},
    }
    current = {
        "snapshot_schema_version": 3,
        "name": "Synthetic Example Limited",
        "registry_profile": {
            "data": {
                "sic_codes": ["62020"],
                "governance": {"officers": {"status": "complete", "items": []}},
            }
        },
    }

    assert compare_snapshots(previous, current) == []


def test_governance_differences_are_compared_after_both_snapshots_are_v3() -> None:
    previous = {
        "snapshot_schema_version": 3,
        "registry_profile": {
            "data": {"governance": {"officers": {"status": "complete", "items": []}}}
        },
    }
    current = {
        "snapshot_schema_version": 3,
        "registry_profile": {
            "data": {
                "governance": {
                    "officers": {"status": "complete", "items": [{"name": "Synthetic Director"}]}
                }
            }
        },
    }

    changes = compare_snapshots(previous, current)

    assert [(change.field_path, change.change_type) for change in changes] == [
        ("registry_profile.data.governance.officers.items", "updated")
    ]


def test_incomplete_or_unavailable_governance_cannot_emit_resignation_or_cessation_changes() -> (
    None
):
    previous = {
        "snapshot_schema_version": 3,
        "registry_profile": {
            "data": {
                "governance": {
                    "officers": {
                        "status": "complete",
                        "items": [
                            {"name": "Synthetic Director", "status": "current", "resigned_on": None}
                        ],
                    },
                    "significant_control": {
                        "status": "complete",
                        "items": [
                            {
                                "name": "Synthetic Controller Ltd",
                                "status": "current",
                                "ceased_on": None,
                            }
                        ],
                    },
                }
            }
        },
    }
    current = {
        "snapshot_schema_version": 3,
        "registry_profile": {
            "data": {
                "governance": {
                    "officers": {
                        "status": "incomplete",
                        "items": [
                            {
                                "name": "Synthetic Director",
                                "status": "former",
                                "resigned_on": "2026-11-01",
                            }
                        ],
                    },
                    "significant_control": {"status": "unavailable", "items": []},
                }
            }
        },
    }
    previous_copy = {
        **previous,
        "registry_profile": {
            "data": {
                "governance": {
                    name: {**collection, "items": [dict(item) for item in collection["items"]]}
                    for name, collection in previous["registry_profile"]["data"][
                        "governance"
                    ].items()
                }
            }
        },
    }

    assert compare_snapshots(previous, current) == []
    assert previous == previous_copy


def test_governance_capture_status_and_retrieval_timestamps_are_not_company_changes() -> None:
    previous = {
        "snapshot_schema_version": 3,
        "registry_profile": {
            "data": {
                "governance": {
                    "officers": {
                        "status": "complete",
                        "items": [],
                        "retrieval": {"retrieved_at": "2026-01-01T00:00:00Z", "pages": 1},
                    },
                    "significant_control": {
                        "status": "complete",
                        "items": [],
                        "retrieval": {"retrieved_at": "2026-01-01T00:00:00Z", "pages": 1},
                    },
                }
            }
        },
    }
    current = {
        "snapshot_schema_version": 3,
        "registry_profile": {
            "data": {
                "governance": {
                    "officers": {
                        "status": "incomplete",
                        "items": [],
                        "retrieval": {"retrieved_at": "2026-01-02T00:00:00Z", "pages": 3},
                    },
                    "significant_control": {
                        "status": "unavailable",
                        "items": [],
                        "retrieval": {"retrieved_at": "2026-01-02T00:00:00Z", "pages": 0},
                    },
                }
            }
        },
    }

    assert compare_snapshots(previous, current) == []


def test_first_filings_and_risk_capture_does_not_create_v3_to_v4_changes() -> None:
    previous = {
        "snapshot_schema_version": 3,
        "registry_profile": {"data": {"sic_codes": ["62020"]}},
    }
    current = {
        "snapshot_schema_version": 4,
        "registry_profile": {
            "data": {
                "sic_codes": ["62020"],
                "filings": {
                    "status": "complete",
                    "items": [{"transaction_id": "synthetic-filing"}],
                },
                "risk": {
                    "charges": {
                        "status": "complete",
                        "items": [{"official_identifier": "synthetic-charge"}],
                    },
                    "insolvency": {"status": "confirmed_empty", "items": []},
                },
            }
        },
    }

    assert compare_snapshots(previous, current) == []


def test_v4_incomplete_filing_charge_and_insolvency_collections_do_not_emit_removals() -> None:
    previous = {
        "snapshot_schema_version": 4,
        "registry_profile": {
            "data": {
                "filings": {"status": "complete", "items": [{"transaction_id": "filing-1"}]},
                "risk": {
                    "charges": {
                        "status": "complete",
                        "items": [{"official_identifier": "charge-1"}],
                    },
                    "insolvency": {"status": "complete", "items": [{"case_number": "case-1"}]},
                },
            }
        },
    }
    current = {
        "snapshot_schema_version": 4,
        "registry_profile": {
            "data": {
                "filings": {"status": "incomplete", "items": []},
                "risk": {
                    "charges": {"status": "unavailable", "items": []},
                    "insolvency": {"status": "incomplete", "items": []},
                },
            }
        },
    }
    previous_copy = {
        "snapshot_schema_version": 4,
        "registry_profile": {
            "data": {
                "filings": {"status": "complete", "items": [{"transaction_id": "filing-1"}]},
                "risk": {
                    "charges": {
                        "status": "complete",
                        "items": [{"official_identifier": "charge-1"}],
                    },
                    "insolvency": {"status": "complete", "items": [{"case_number": "case-1"}]},
                },
            }
        },
    }

    assert compare_snapshots(previous, current) == []
    assert previous == previous_copy


def test_complete_v4_filing_and_charge_changes_are_compared() -> None:
    previous = {
        "snapshot_schema_version": 4,
        "registry_profile": {
            "data": {
                "filings": {"status": "complete", "items": []},
                "risk": {"charges": {"status": "complete", "items": []}},
            }
        },
    }
    current = {
        "snapshot_schema_version": 4,
        "registry_profile": {
            "data": {
                "filings": {"status": "complete", "items": [{"transaction_id": "filing-1"}]},
                "risk": {
                    "charges": {
                        "status": "complete",
                        "items": [{"official_identifier": "charge-1"}],
                    }
                },
            }
        },
    }

    changes = compare_snapshots(previous, current)

    assert [(change.field_path, change.change_type) for change in changes] == [
        ("registry_profile.data.filings.items", "updated"),
        ("registry_profile.data.risk.charges.items", "updated"),
    ]


def test_v4_to_v5_charge_detail_enrichment_is_not_reported_as_a_company_change() -> None:
    previous = {
        "snapshot_schema_version": 4,
        "registry_profile": {
            "data": {
                "risk": {
                    "charges": {
                        "status": "complete",
                        "items": [
                            {
                                "official_identifier": "charge-1",
                                "charge_number": 1,
                                "status": "outstanding",
                                "created_on": "2009-11-04",
                            }
                        ],
                    }
                }
            }
        },
    }
    current = {
        "snapshot_schema_version": 5,
        "registry_profile": {
            "data": {
                "risk": {
                    "charges": {
                        "status": "complete",
                        "items": [
                            {
                                "official_identifier": "charge-1",
                                "charge_number": 1,
                                "status": "outstanding",
                                "created_on": "2009-11-04",
                                "charge_id": "charge-1",
                                "acquired_on": "2009-11-04",
                                "covering_instrument_date": "2009-11-04",
                                "particulars": [
                                    {
                                        "type": "charged-property-description",
                                        "description": "Synthetic asset description",
                                    }
                                ],
                                "secured_details": [
                                    {
                                        "type": "obligations-secured",
                                        "description": "Synthetic obligation",
                                    }
                                ],
                                "transactions": [
                                    {
                                        "filing_type": "MR04",
                                        "delivered_on": "2009-11-25",
                                        "links": [],
                                    }
                                ],
                            }
                        ],
                    }
                }
            }
        },
    }

    assert compare_snapshots(previous, current) == []


def test_retrieval_provenance_and_source_discovery_are_not_company_changes() -> None:
    previous = {
        "snapshot_schema_version": 2,
        "name": "Synthetic Example Limited",
        "source_urls": ["https://source.example/previous"],
        "registry_profile": {
            "data": {"sic_codes": ["62020"]},
            "source": {
                "provider": "Companies House",
                "canonical_url": "https://registry.example/01234567",
                "retrieved_at": "2026-11-27T12:00:00+00:00",
            },
        },
    }
    current = {
        "snapshot_schema_version": 2,
        "name": "Synthetic Example Limited",
        "source_urls": ["https://source.example/current"],
        "registry_profile": {
            "data": {"sic_codes": ["62020"]},
            "source": {
                "provider": "Companies House",
                "canonical_url": "https://registry.example/01234567",
                "retrieved_at": "2026-11-28T12:00:00+00:00",
            },
        },
    }

    assert compare_snapshots(previous, current) == []


def test_multiple_snapshot_differences_aggregate_under_one_unique_pair_event() -> None:
    previous = {
        "snapshot_schema_version": 2,
        "status": "active",
        "registry_profile": {
            "data": {
                "sic_codes": ["62020"],
                "registered_office_address": {"locality": "Oldtown"},
            }
        },
    }
    current = {
        "snapshot_schema_version": 2,
        "status": "dissolved",
        "registry_profile": {
            "data": {
                "sic_codes": ["63110"],
                "registered_office_address": {"locality": "Newtown"},
            }
        },
    }
    differences = compare_snapshots(previous, current)

    record = build_corporate_change_record(
        workspace_id=uuid.uuid4(),
        company_id=uuid.uuid4(),
        from_snapshot_id=uuid.uuid4(),
        to_snapshot_id=uuid.uuid4(),
        differences=differences,
    )

    assert len(differences) == 3
    assert record is not None
    assert record.change_type == "updated"
    assert record.summary == "3 profile fields changed"
    assert record.details["difference_count"] == 3
    assert len(record.details["differences"]) == 3
    assert (
        build_corporate_change_record(
            workspace_id=record.workspace_id,
            company_id=record.company_id,
            from_snapshot_id=record.from_snapshot_id,
            to_snapshot_id=record.to_snapshot_id,
            differences=[],
        )
        is None
    )


def test_charge_entity_capture_and_redaction_do_not_create_false_v5_to_v6_changes() -> None:
    previous = {
        "snapshot_schema_version": 5,
        "registry_profile": {
            "data": {
                "risk": {
                    "charges": {
                        "status": "complete",
                        "items": [
                            {
                                "official_identifier": "charge-a",
                                "particulars": [{"description": "Sort code 12-34-56"}],
                            },
                        ],
                    }
                }
            }
        },
    }
    current = {
        "snapshot_schema_version": 6,
        "registry_profile": {
            "data": {
                "risk": {
                    "charges": {
                        "status": "complete",
                        "items": [
                            {
                                "official_identifier": "charge-a",
                                "particulars": [{"description": "Sort code [REDACTED]"}],
                                "corporate_entities_entitled": [],
                            },
                        ],
                    }
                }
            }
        },
    }

    assert compare_snapshots(previous, current) == []


def test_evidence_quality_metadata_is_not_reported_as_a_corporate_change() -> None:
    previous = {
        "snapshot_schema_version": 7,
        "name": "Synthetic Example Limited",
        "analysis_quality": {
            "summary_semantic_support": "not_assessed",
            "findings": {"finding-a": {"semantic_support": "not_assessed"}},
        },
    }
    current = {
        "snapshot_schema_version": 7,
        "name": "Synthetic Example Limited",
        "analysis_quality": {
            "summary_semantic_support": "not_assessed",
            "findings": {"finding-b": {"semantic_support": "not_assessed"}},
        },
    }

    assert compare_snapshots(previous, current) == []
