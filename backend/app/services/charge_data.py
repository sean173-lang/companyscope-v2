"""Privacy-safe normalization helpers for registered charge records."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

_SORT_CODE = re.compile(
    r"(?i)\b(sort[\s-]*code)\b\s*(?:is\s+|[:#-]\s*)?\d{2}[\s-]?\d{2}[\s-]?\d{2}\b"
)
_ACCOUNT_NUMBER = re.compile(
    r"(?i)\b((?:bank\s+)?account\s*(?:number|no\.?))(?=\s|[:#-]|$)"
    r"\s*(?:(?:is\s+)|[:#-]\s*)?\d(?:[\s-]?\d){5,17}\b"
)
_IBAN = re.compile(
    r"(?i)\b(IBAN)\b\s*(?:is\s+|[:#-]\s*)?"
    r"[A-Z]{2}\d{2}(?:[\s-]?[A-Z0-9]){11,30}\b"
)
_LEGAL_ENTITY_NAME = re.compile(
    r"(?i)(?:\b(?:limited|ltd\.?|plc|llp|lp|incorporated|inc\.?|corporation|corp\.?|"
    r"gmbh|ag|s\.?a\.?|s\.?r\.?l\.?|n\.?v\.?|b\.?v\.?|sarl|company)\s*)$"
)


def redact_sensitive_financial_details(value: Any) -> Any:
    """Copy JSON-like values while redacting labelled bank identifiers in text."""
    if isinstance(value, str):
        value = _SORT_CODE.sub(r"\1 [REDACTED]", value)
        value = _ACCOUNT_NUMBER.sub(r"\1 [REDACTED]", value)
        return _IBAN.sub(r"\1 [REDACTED]", value)
    if isinstance(value, dict):
        return {key: redact_sensitive_financial_details(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact_sensitive_financial_details(item) for item in value]
    return value


def is_explicit_legal_entity_name(value: str) -> bool:
    """Return true only when the registry name carries a recognizable legal suffix."""
    return bool(_LEGAL_ENTITY_NAME.search(value.strip()))


def redact_charge_snapshot_text(data: Any) -> Any:
    """Sanitize a snapshot copy for comparison or profile responses, never in storage."""
    sanitized = deepcopy(data)
    if not isinstance(sanitized, dict):
        return sanitized
    registry_profile = sanitized.get("registry_profile")
    profile_data = registry_profile.get("data") if isinstance(registry_profile, dict) else None
    risk = profile_data.get("risk") if isinstance(profile_data, dict) else None
    charges = risk.get("charges") if isinstance(risk, dict) else None
    items = charges.get("items") if isinstance(charges, dict) else None
    if isinstance(items, list):
        charges["items"] = [redact_sensitive_financial_details(item) for item in items]
    return sanitized
