from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator

from tests.gate1.compat.test_three_arm_compat import _case


ROOT = Path(__file__).resolve().parents[3]


def _load(name: str):
    return json.loads((ROOT / "schemas/gate1_compat_v2" / name).read_text())


def test_three_arm_compat_schemas_are_closed_and_valid_draft_2020_12():
    contract = _load("three_arm_compat_contract.json")
    report = _load("three_arm_compat_report.json")

    Draft202012Validator.check_schema(contract)
    Draft202012Validator.check_schema(report)
    assert contract["additionalProperties"] is False
    assert report["additionalProperties"] is False
    assert contract["$schema"].endswith("draft/2020-12/schema")
    assert report["$schema"].endswith("draft/2020-12/schema")

    compatibility_contract = _case()[0]
    Draft202012Validator(contract).validate(compatibility_contract)
