import hashlib
import json
import copy
from pathlib import Path

import pytest

from gate2.verify import verify_evidence


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@pytest.fixture
def bound_pair(tmp_path):
    preregistration = {
        "workload": {"repetitions": 3},
        "metrics": [{"metric_id": "startup_ms", "unit": "ms", "bound_max": 1000}],
    }
    preregistration_path = tmp_path / "preregistration.json"
    preregistration_path.write_text(json.dumps(preregistration), encoding="utf-8")
    preregistration_digest = hashlib.sha256(preregistration_path.read_bytes()).hexdigest()
    contract = {
        "dependency_heads": {"F01": {"sha": "a" * 40, "tree": "b" * 40}, "F02": {"sha": "c" * 40, "tree": "d" * 40}},
        "preregistration_path": "preregistration.json",
        "preregistration_digest": preregistration_digest,
        "freeze_digest": "f" * 64,
        "workload_digest": "1" * 64,
        "config_digest": "2" * 64,
        "fault_schedule_digest": "3" * 64,
        "metric_definitions": {"startup_ms": {"unit": "ms", "min": 0, "max": 1000, "repetitions": 3}},
        "decision_digest": "4" * 64,
        "candidate": {"sha": "c" * 40, "tree": "d" * 40},
    }
    observations = []
    for i in range(1, 4):
        carrier = tmp_path / "metrics" / f"{i}.json"
        carrier.parent.mkdir(parents=True, exist_ok=True)
        carrier.write_text(json.dumps([{"repetition": i, "metric_id": "startup_ms", "unit": "ms", "value": 125}]))
        observations.append({
            "metric_id": "startup_ms", "status": "MEASURED", "value": 125,
            "unit": "ms", "evidence_class": "MEASURED", "carrier_path": f"metrics/{i}.json",
            "carrier_sha256": hashlib.sha256(carrier.read_bytes()).hexdigest(), "dependency_id": "F02",
            "dependency_heads": contract["dependency_heads"],
            "candidate": contract["candidate"],
            "preregistration_digest": contract["preregistration_digest"],
            "freeze_digest": contract["freeze_digest"], "workload_digest": contract["workload_digest"],
            "config_digest": contract["config_digest"], "fault_schedule_digest": contract["fault_schedule_digest"],
            "repetition": i,
        })
    evidence = copy.deepcopy({"version": "f03-evidence.v1", **contract, "observations": observations})
    return contract, evidence, tmp_path


def test_accepts_exact_current_carrier(bound_pair):
    contract, evidence, root = bound_pair
    result = verify_evidence(evidence, contract, carrier_root=root)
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
    contract, evidence, root = bound_pair
    evidence[field] = value
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]


def test_rejects_changed_dependency_head_metric_unit_bound_or_repetitions(bound_pair):
    contract, evidence, root = bound_pair
    evidence["dependency_heads"]["F02"]["sha"] = "9" * 40
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]
    contract, evidence, root = bound_pair
    evidence["metric_definitions"]["startup_ms"]["unit"] = "seconds"
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]
    contract, evidence, root = bound_pair
    evidence["metric_definitions"]["startup_ms"]["max"] = 999
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]
    contract, evidence, root = bound_pair
    evidence["metric_definitions"]["startup_ms"]["repetitions"] = 4
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]


def test_rejects_observation_unit_and_evidence_class_change(bound_pair):
    contract, evidence, root = bound_pair
    evidence["observations"][0]["unit"] = "seconds"
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]
    evidence["observations"][0]["unit"] = "ms"
    evidence["observations"][0]["evidence_class"] = "EDITORIAL_INFERENCE"
    assert not verify_evidence(evidence, contract)["verified"]


def test_rejects_changed_decision_digest(bound_pair):
    contract, evidence, root = bound_pair
    evidence["decision_digest"] = "8" * 64
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]


def test_rejects_missing_carrier_even_with_well_formed_hash(bound_pair):
    contract, evidence, root = bound_pair
    (root / evidence["observations"][0]["carrier_path"]).unlink()
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]


def test_rejects_carrier_content_hash_or_value_mismatch(bound_pair):
    contract, evidence, root = bound_pair
    carrier = root / evidence["observations"][0]["carrier_path"]
    carrier.write_text('{"metric_id":"startup_ms","unit":"ms","observations":[{"repetition":1,"value":999}]}')
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]


def test_rejects_path_escape(bound_pair, tmp_path):
    contract, evidence, root = bound_pair
    outside = tmp_path / "outside.json"
    outside.write_text('[{"repetition":1,"metric_id":"startup_ms","unit":"ms","value":125}]')
    evidence["observations"][0]["carrier_path"] = "../outside.json"
    evidence["observations"][0]["carrier_sha256"] = hashlib.sha256(outside.read_bytes()).hexdigest()
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]


def test_accepts_not_observed_null_and_one_based_repetitions(bound_pair):
    contract, evidence, root = bound_pair
    obs = evidence["observations"][0]
    obs["status"] = "NOT_OBSERVED"
    obs["evidence_class"] = None
    obs["carrier_path"] = None
    obs["carrier_sha256"] = None
    obs["value"] = None
    assert verify_evidence(evidence, contract, carrier_root=root)["verified"]


def test_historical_attempt4_cannot_be_a_current_measurement(bound_pair):
    contract, evidence, root = bound_pair
    evidence["observations"][0]["carrier_path"] = "persistent-index/attempt-4.json"
    evidence["observations"][0]["dependency_id"] = "persistent_index_attempt4"
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]


def test_dependency_source_must_be_pinned_or_a_pinned_composite(bound_pair):
    contract, evidence, root = bound_pair
    evidence["observations"][0]["dependency_id"] = "F01+F02"
    assert verify_evidence(evidence, contract, carrier_root=root)["verified"]
    evidence["observations"][0]["dependency_id"] = "F03"
    result = verify_evidence(evidence, contract, carrier_root=root)
    assert result["verified"] is False
    assert any("unknown dependency source" in error for error in result["errors"])


def test_rejects_forged_contract_bounds_or_classes_even_when_envelope_matches(bound_pair):
    contract, evidence, root = bound_pair
    for field_value in ({"max": 999999}, {"deficit_class": "C5-recovery-time"}):
        forged = copy.deepcopy(contract)
        forged["metric_definitions"]["startup_ms"].update(field_value)
        forged_evidence = copy.deepcopy(evidence)
        forged_evidence["metric_definitions"] = copy.deepcopy(forged["metric_definitions"])
        result = verify_evidence(forged_evidence, forged, carrier_root=root)
        assert result["verified"] is False
        assert any("preregistration-derived" in error for error in result["errors"])


def test_rejects_envelope_top_level_candidate_mismatch(bound_pair):
    contract, evidence, root = bound_pair
    evidence["candidate"] = {"sha": "8" * 40, "tree": "9" * 40}
    result = verify_evidence(evidence, contract, carrier_root=root)
    assert result["verified"] is False
    assert any("candidate identity mismatch" in error for error in result["errors"])


def test_preregistration_bytes_must_match_pinned_digest(bound_pair):
    contract, evidence, root = bound_pair
    (root / "preregistration.json").write_text("{}", encoding="utf-8")
    result = verify_evidence(evidence, contract, carrier_root=root)
    assert result["verified"] is False
    assert any("preregistration digest does not match" in error for error in result["errors"])
