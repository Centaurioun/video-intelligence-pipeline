"""Integration contract for Gate-2 preregistration sealing (no workload execution)."""
from copy import deepcopy

import pytest

from gate2.preregistration import Preregistration, PreregistrationError


CONSUMED = {
    "gate2_synthetic_candidate": "88bff2e1be00bf3717a48c00a3529cabce3d16b5",
    "gate2_reconciliation": "063ae16e9ae6122bd5a460e80a4b167aa0d60a4e",
    "canonical_contracts": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
    "resource_policy_v5": "4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9",
    "gate2_protocol_candidate": "04ea5cd54eada4ac0d0610f8f4628a7c871987b7",
    "gate2_measure_candidate": "07588fc7c721068b678f41023f7358b53c275c0b",
    "gate2_preregistration_schema_candidate": "3530190eabd6efccfae0cb090423c310c6e12c02",
    "gate2_measurement_schema_candidate": "0bf2b12cd75a0d72e815e82089f180a7d5e04070",
}
POLICY = {
    "schema_version": 5,
    "resource_leases": {
        "LIGHTWEIGHT_CPU_TEST": {"policy": "ADAPTIVE_READY_WORK", "fixed_quota": False},
        "HEAVY_CPU": {"policy": "ADAPTIVE_MEASURED_LEASE", "initial_max_concurrent": 2, "calibration_target_max_concurrent": 3, "fallback_max_concurrent": 1},
    },
}


def valid_payload():
    return {
        "schema_version": "gate2.preregistration.v1",
        "workload_identity": {"workload_id": "synthetic-recovery-v1", "digest": "a" * 64},
        "configuration_identity": {"config_id": "cfg-v1", "digest": "b" * 64},
        "dependency_generations": {"index": "index-generation-7", "fvs": "fvs-generation-2"},
        "fault_schedule": {"seed": 17, "repetitions": 5, "events": [{"at": 2, "fault": "process_restart"}]},
        "metrics": [{"name": "recovery_latency_ms", "unit": "ms", "aggregation": "p95"}],
        "numeric_bounds": {"max_recovery_latency_ms": 900.0, "min_success_rate": 0.95},
        "classification_rule": {"rule_id": "recovery-v1", "threshold": "bounded_recovery"},
        "evidence_declarations": {"recovery_latency_ms": "MEASURED", "baseline_relation": "MATCHED"},
        "run_attempt_identity": {"run_id": "run-001", "attempt_id": "attempt-001"},
        "policy_authority": {"policy_id": "local-synthetic-policy-v1", "authority": "local_synthetic_only"},
        "resource_request": {"resource_class": "LIGHTWEIGHT_CPU_TEST", "concurrency": 8},
        "baseline": {"storage": "SQLite-backed index", "index": "current persistent index"},
        "contract_fingerprints": dict(CONSUMED),
        "resource_policy_identity": CONSUMED["resource_policy_v5"],
    }


def seal(payload=None, policy=POLICY):
    return Preregistration.from_payload(payload or valid_payload(), consumed_contracts=CONSUMED, resource_policy=policy).seal()


def test_freeze_is_canonical_and_binds_inputs_and_authority():
    first = seal()
    second = seal(deepcopy(valid_payload()))
    assert first.freeze_digest == second.freeze_digest
    changed = valid_payload()
    changed["fault_schedule"]["seed"] += 1
    assert seal(changed).freeze_digest != first.freeze_digest
    changed = valid_payload()
    changed["dependency_generations"]["index"] = "index-generation-8"
    assert seal(changed).freeze_digest != first.freeze_digest
    changed = valid_payload()
    changed["numeric_bounds"]["max_recovery_latency_ms"] = 901
    assert seal(changed).freeze_digest != first.freeze_digest
    assert first.to_dict()["freeze_digest"] == first.freeze_digest


@pytest.mark.parametrize("mutate", [
    lambda p: p.update(workload_identity=None),
    lambda p: p.update(unreviewed_extra="value"),
    lambda p: p["workload_identity"].update(workload_id="TBD"),
    lambda p: p["contract_fingerprints"].update(canonical_contracts="0" * 40),
    lambda p: p.update(desired_mechanism="ANN index"),
    lambda p: p.update(adoption="adopt durable queue"),
    lambda p: p.update(disposition="PASS"),
])
def test_invalid_or_preselected_inputs_fail_closed(mutate):
    payload = valid_payload()
    mutate(payload)
    with pytest.raises(PreregistrationError):
        seal(payload)


def test_descriptive_baseline_identity_is_not_mechanism_preselection():
    payload = valid_payload()
    payload["baseline"]["storage"] = "SQLite-backed index generation 7"
    assert seal(payload).freeze_digest


def test_resource_concurrency_follows_policy_without_historical_ceiling():
    payload = valid_payload()
    payload["resource_request"] = {"resource_class": "LIGHTWEIGHT_CPU_TEST", "concurrency": 64}
    assert seal(payload).freeze_digest
    payload["resource_request"] = {"resource_class": "HEAVY_CPU", "concurrency": 3}
    assert seal(payload).freeze_digest
    payload["resource_request"]["concurrency"] = 4
    with pytest.raises(PreregistrationError):
        seal(payload)
