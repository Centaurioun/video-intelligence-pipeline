"""Contract parity tests for config/management.json session_capabilities decoding."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from vip_fvs.personal_management_settings import session_capabilities

_FIXTURE_PATH = (
    Path(__file__).resolve().parents[2] / "fixtures" / "mcp_access_contract.json"
)
_VALID_SWIFT_STATES = frozenset(
    {
        "configured",
        "missingSessionCapabilities",
        "invalidSessionCapabilities",
    }
)


def _load_fixture() -> dict[str, Any]:
    return json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))


def _cases() -> list[dict[str, Any]]:
    return _load_fixture()["cases"]


def test_contract_fixture_schema_is_well_formed() -> None:
    payload = _load_fixture()
    assert payload.get("schema_version") == 1
    cases = payload.get("cases")
    assert isinstance(cases, list) and len(cases) >= 10

    seen_ids: set[str] = set()
    seen_states: set[str] = set()
    for case in cases:
        case_id = case["id"]
        assert isinstance(case_id, str) and case_id
        assert case_id not in seen_ids
        seen_ids.add(case_id)

        assert isinstance(case["management_json"], dict)
        expected = case["expected_effective"]
        for key in ("folders", "read", "write"):
            assert type(expected[key]) is bool

        swift_state = case["expected_swift_state"]
        assert swift_state in _VALID_SWIFT_STATES
        seen_states.add(swift_state)

    assert seen_states == _VALID_SWIFT_STATES


@pytest.mark.parametrize(
    "case",
    _cases(),
    ids=lambda case: case["id"],
)
def test_session_capabilities_matches_shared_contract_fixture(
    tmp_path: Path,
    case: dict[str, Any],
) -> None:
    config_dir = tmp_path / "config"
    config_dir.mkdir(mode=0o700)
    config_dir.chmod(0o700)
    management_path = config_dir / "management.json"
    management_path.write_text(
        json.dumps(case["management_json"], indent=2, sort_keys=True),
        encoding="utf-8",
    )
    management_path.chmod(0o600)

    expected = case["expected_effective"]
    expected_tuple = (
        expected["folders"],
        expected["read"],
        expected["write"],
    )
    assert session_capabilities(management_path) == expected_tuple
