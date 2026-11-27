from pathlib import Path
from runpy import run_path

import pytest

_script = run_path(Path(__file__).resolve().parents[1] / "scripts" / "diagnose_provider_auth.py")
authentication_result = _script["authentication_result"]


@pytest.mark.parametrize("status", [200, 204])
def test_success_status_means_authentication_accepted(status: int) -> None:
    assert authentication_result(status) == "accepted"


@pytest.mark.parametrize("status", [401, 403])
def test_authentication_status_means_credential_rejected(status: int) -> None:
    assert authentication_result(status) == "rejected"


@pytest.mark.parametrize("status", [None, 404, 429, 500])
def test_other_statuses_are_indeterminate(status: int | None) -> None:
    assert authentication_result(status) == "indeterminate"
