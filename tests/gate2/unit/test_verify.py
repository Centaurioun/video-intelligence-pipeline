import hashlib
import json
import copy
from pathlib import Path

import pytest

from gate2.verify import verify_evidence
from gate2.preregistration import Preregistration


F01_CONSUMED_CONTRACTS = {
    "gate2_synthetic_candidate": "88bff2e1be00bf3717a48c00a3529cabce3d16b5",
    "gate2_reconciliation": "063ae16e9ae6122bd5a460e80a4b167aa0d60a4e",
    "canonical_contracts": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
    "resource_policy_v5": "4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9",
    "gate2_protocol_candidate": "04ea5cd54eada4ac0d0610f8f4628a7c871987b7",
    "gate2_measure_candidate": "07588fc7c721068b678f41023f7358b53c275c0b",
    "gate2_preregistration_schema_candidate": "3530190eabd6efccfae0cb090423c310c6e12c02",
    "gate2_measurement_schema_candidate": "0bf2b12cd75a0d72e815e82089f180a7d5e04070",
}
F01_RESOURCE_POLICY = {
    "schema_version": 5,
    "resource_leases": {
        "HEAVY_CPU": {
            "policy": "ADAPTIVE_MEASURED_LEASE",
            "initial_max_concurrent": 2,
            "calibration_target_max_concurrent": 3,
            "fallback_max_concurrent": 1,
        },
    },
}
F03_TEST_METRIC = "fixture_generation_wall_time"
F01_PAYLOAD = {
    "schema_version": "gate2.preregistration.v1",
    "workload_identity": {"workload_id": "synthetic-scale-v1", "digest": "a" * 64},
    "configuration_identity": {"config_id": "cfg-f03-v1", "digest": "b" * 64},
    "dependency_generations": {"F01": "345f9526d54f4fbd582c15f4b0f613bc8ab3996e", "F02": "d8c42ba7c276e8df86991904efaf0dc09ed5fd01"},
    "fault_schedule": {"seed": 20261017, "repetitions": 2, "events": [{"at": 1, "fault": "process_restart"}]},
    "metrics": [{"name": F03_TEST_METRIC, "unit": "milliseconds", "aggregation": "median"}],
    "numeric_bounds": {F03_TEST_METRIC: 30000},
    "classification_rule": {"rule_id": "f03-bounded-v1", "threshold": "within_numeric_bound"},
    "evidence_declarations": {F03_TEST_METRIC: "MEASURED"},
    "run_attempt_identity": {"run_id": "f03-run-002", "attempt_id": "f03-attempt-001"},
    "policy_authority": {"policy_id": "f03-synthetic-v1", "authority": "owner-approved-local-synthetic-only"},
    "resource_request": {"resource_class": "HEAVY_CPU", "concurrency": 1},
    "baseline": {"storage": "local-generated-fixture", "index": "synthetic-in-memory"},
    "contract_fingerprints": F01_CONSUMED_CONTRACTS,
    "resource_policy_identity": F01_CONSUMED_CONTRACTS["resource_policy_v5"],
}


def _f01_bound_evidence(root, payload=None):
    payload = copy.deepcopy(F01_PAYLOAD if payload is None else payload)
    frozen = Preregistration.from_payload(
        payload,
        consumed_contracts=F01_CONSUMED_CONTRACTS,
        resource_policy=F01_RESOURCE_POLICY,
    ).seal()
    preregistration_path = root / "preregistration.json"
    preregistration_path.write_bytes(frozen.canonical_bytes())
    dependency_heads = {
        "F01": {"sha": "345f9526d54f4fbd582c15f4b0f613bc8ab3996e", "tree": "daea7e43cfae051a56927daaf51da5e2a221759d"},
        "F02": {"sha": "d8c42ba7c276e8df86991904efaf0dc09ed5fd01", "tree": "720459d545f387688bd1eae1c9a5656d39b75aee"},
    }
    metric = payload["metrics"][0]
    metric_id = metric["name"]
    contract = {
        "dependency_heads": dependency_heads,
        "preregistration_path": "preregistration.json",
        "preregistration_digest": hashlib.sha256(preregistration_path.read_bytes()).hexdigest(),
        "freeze_digest": frozen.freeze_digest,
        "workload_digest": payload["workload_identity"]["digest"],
        "config_digest": payload["configuration_identity"]["digest"],
        "fault_schedule_digest": _digest(payload["fault_schedule"]),
        "metric_definitions": {
            metric_id: {
                "unit": metric["unit"],
                "min": 0,
                "max": payload["numeric_bounds"][metric_id],
                "repetitions": payload["fault_schedule"]["repetitions"],
            },
        },
        "decision_digest": "e" * 64,
        "candidate": dependency_heads["F02"],
    }
    evidence = {"version": "f03-evidence.v1", **copy.deepcopy(contract), "observations": []}
    for repetition in range(1, payload["fault_schedule"]["repetitions"] + 1):
        evidence["observations"].append({
            "metric_id": metric_id,
            "status": "NOT_OBSERVED",
            "value": None,
            "unit": metric["unit"],
            "evidence_class": None,
            "carrier_path": None,
            "carrier_sha256": None,
            "dependency_id": "F01+F02",
            "dependency_heads": dependency_heads,
            "candidate": dependency_heads["F02"],
            "preregistration_digest": contract["preregistration_digest"],
            "freeze_digest": frozen.freeze_digest,
            "workload_digest": contract["workload_digest"],
            "config_digest": contract["config_digest"],
            "fault_schedule_digest": contract["fault_schedule_digest"],
            "repetition": repetition,
        })
    return contract, evidence


def test_accepts_exact_accepted_f01_v1_preregistration(tmp_path):
    contract, evidence = _f01_bound_evidence(tmp_path)
    result = verify_evidence(evidence, contract, carrier_root=tmp_path)
    assert result["verified"] is True
    assert result["production_eligible"] is False
    assert result["gate_promotion"] is False
    assert result["mechanism_adopted"] is False


@pytest.mark.parametrize("mutation", [
    lambda payload: payload.update(unexpected="open field"),
    lambda payload: payload["contract_fingerprints"].update(gate2_synthetic_candidate="0" * 40),
])
def test_rejects_open_or_stale_accepted_f01_preregistration(tmp_path, mutation):
    contract, evidence = _f01_bound_evidence(tmp_path)
    preregistration_path = tmp_path / "preregistration.json"
    preregistration = json.loads(preregistration_path.read_text(encoding="utf-8"))
    mutation(preregistration)
    preregistration_path.write_text(json.dumps(preregistration, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    contract["preregistration_digest"] = hashlib.sha256(preregistration_path.read_bytes()).hexdigest()
    evidence["preregistration_digest"] = contract["preregistration_digest"]
    result = verify_evidence(evidence, contract, carrier_root=tmp_path)
    assert result["verified"] is False


def test_rejects_modified_f01_freeze_digest_even_when_file_digest_is_rebound(tmp_path):
    contract, evidence = _f01_bound_evidence(tmp_path)
    preregistration_path = tmp_path / "preregistration.json"
    preregistration = json.loads(preregistration_path.read_text(encoding="utf-8"))
    preregistration["freeze_digest"] = "f" * 64
    preregistration_path.write_text(json.dumps(preregistration, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    contract["preregistration_digest"] = hashlib.sha256(preregistration_path.read_bytes()).hexdigest()
    evidence["preregistration_digest"] = contract["preregistration_digest"]
    result = verify_evidence(evidence, contract, carrier_root=tmp_path)
    assert result["verified"] is False


@pytest.mark.parametrize("field", ["workload_digest", "config_digest", "fault_schedule_digest"])
def test_rejects_contract_digests_not_derived_from_f01_payload(tmp_path, field):
    contract, evidence = _f01_bound_evidence(tmp_path)
    forged = "9" * 64
    contract[field] = forged
    evidence[field] = forged
    for observation in evidence["observations"]:
        observation[field] = forged
    result = verify_evidence(evidence, contract, carrier_root=tmp_path)
    assert result["verified"] is False


def test_rejects_unknown_observation_fields(bound_pair):
    contract, evidence, root = bound_pair
    evidence["observations"][0]["unreviewed_metadata"] = "must not be ignored"
    result = verify_evidence(evidence, contract, carrier_root=root)
    assert result["verified"] is False
    assert any("unknown observation fields" in error for error in result["errors"])


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@pytest.fixture
def bound_pair(tmp_path):
    contract, evidence = _f01_bound_evidence(tmp_path)
    metric_id, definition = next(iter(contract["metric_definitions"].items()))
    for observation in evidence["observations"]:
        repetition = observation["repetition"]
        carrier = tmp_path / "metrics" / f"{repetition}.json"
        carrier.parent.mkdir(parents=True, exist_ok=True)
        carrier.write_text(json.dumps([{
            "repetition": repetition,
            "metric_id": metric_id,
            "unit": definition["unit"],
            "value": 125,
        }]), encoding="utf-8")
        observation.update({
            "status": "MEASURED",
            "value": 125,
            "evidence_class": "MEASURED",
            "carrier_path": f"metrics/{repetition}.json",
            "carrier_sha256": hashlib.sha256(carrier.read_bytes()).hexdigest(),
        })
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
    evidence["metric_definitions"][F03_TEST_METRIC]["unit"] = "seconds"
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]
    contract, evidence, root = bound_pair
    evidence["metric_definitions"][F03_TEST_METRIC]["max"] = 999
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]
    contract, evidence, root = bound_pair
    evidence["metric_definitions"][F03_TEST_METRIC]["repetitions"] = 4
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
    carrier.write_text(json.dumps({"metric_id": F03_TEST_METRIC, "observations": [{"repetition": 1, "unit": "milliseconds", "value": 999}]}), encoding="utf-8")
    assert not verify_evidence(evidence, contract, carrier_root=root)["verified"]


def test_rejects_path_escape(bound_pair, tmp_path):
    contract, evidence, root = bound_pair
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps([{"repetition": 1, "metric_id": F03_TEST_METRIC, "unit": "milliseconds", "value": 125}]), encoding="utf-8")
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
        forged["metric_definitions"][F03_TEST_METRIC].update(field_value)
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
