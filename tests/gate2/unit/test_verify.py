import hashlib
import json
import copy

import pytest

from gate2.verify import verify_evidence


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@pytest.fixture
def bound_pair():
    contract = {
        "dependency_heads": {"F01": {"sha": "a" * 40, "tree": "b" * 40}, "F02": {"sha": "c" * 40, "tree": "d" * 40}},
        "preregistration_digest": "e" * 64,
        "freeze_digest": "f" * 64,
        "workload_digest": "1" * 64,
        "config_digest": "2" * 64,
        "fault_schedule_digest": "3" * 64,
        "metric_definitions": {"startup_ms": {"unit": "ms", "min": 0, "max": 1000, "repetitions": 3}},
        "decision_digest": "4" * 64,
        "candidate": {"sha": "6" * 40, "tree": "7" * 40},
    }
    observations = []
    for i in range(3):
        observations.append({
            "metric_id": "startup_ms", "status": "MEASURED", "value": 125,
            "unit": "ms", "evidence_class": "MEASURED", "carrier_path": f"metrics/{i}.json",
            "carrier_sha256": "5" * 64, "dependency_id": "F02",
            "dependency_heads": contract["dependency_heads"],
            "candidate": contract["candidate"],
            "preregistration_digest": contract["preregistration_digest"],
            "freeze_digest": contract["freeze_digest"], "workload_digest": contract["workload_digest"],
            "config_digest": contract["config_digest"], "fault_schedule_digest": contract["fault_schedule_digest"],
            "repetition": i,
        })
    evidence = copy.deepcopy({"version": "f03-evidence.v1", **contract, "observations": observations})
    return contract, evidence


def test_accepts_exact_current_carrier(bound_pair):
    contract, evidence = bound_pair
    result = verify_evidence(evidence, contract)
    assert result["verified"] is True
    assert result["production_eligible"] is False
    assert result["gate_promotion"] is False
    assert result["mechanism_adopted"] is False


@pytest.mark.parametrize("field,value", [
    ("preregistration_digest", "9" * 64), ("freeze_digest", "9" * 64),
    ("workload_digest", "9" * 64), ("config_digest", "9" * 64),
    ("fault_schedule_digest", "9" * 64),
])
def test_rejects_changed_identity(bound_pair, field, value):
    contract, evidence = bound_pair
    evidence[field] = value
    assert not verify_evidence(evidence, contract)["verified"]


def test_rejects_changed_dependency_head_metric_unit_bound_or_repetitions(bound_pair):
    contract, evidence = bound_pair
    evidence["dependency_heads"]["F02"]["sha"] = "9" * 40
    assert not verify_evidence(evidence, contract)["verified"]
    contract, evidence = bound_pair
    evidence["metric_definitions"]["startup_ms"]["unit"] = "seconds"
    assert not verify_evidence(evidence, contract)["verified"]
    contract, evidence = bound_pair
    evidence["metric_definitions"]["startup_ms"]["max"] = 999
    assert not verify_evidence(evidence, contract)["verified"]
    contract, evidence = bound_pair
    evidence["metric_definitions"]["startup_ms"]["repetitions"] = 4
    assert not verify_evidence(evidence, contract)["verified"]


def test_rejects_observation_unit_and_evidence_class_change(bound_pair):
    contract, evidence = bound_pair
    evidence["observations"][0]["unit"] = "seconds"
    assert not verify_evidence(evidence, contract)["verified"]
    evidence["observations"][0]["unit"] = "ms"
    evidence["observations"][0]["evidence_class"] = "EDITORIAL_INFERENCE"
    assert not verify_evidence(evidence, contract)["verified"]


def test_rejects_changed_decision_digest(bound_pair):
    contract, evidence = bound_pair
    evidence["decision_digest"] = "8" * 64
    assert not verify_evidence(evidence, contract)["verified"]


def test_historical_attempt4_cannot_be_a_current_measurement(bound_pair):
    contract, evidence = bound_pair
    evidence["observations"][0]["carrier_path"] = "persistent-index/attempt-4.json"
    evidence["observations"][0]["dependency_id"] = "persistent_index_attempt4"
    assert not verify_evidence(evidence, contract)["verified"]
