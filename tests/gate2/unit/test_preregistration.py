"""Adversarial freeze and closed-contract tests for Gate 2 preregistration."""
from copy import deepcopy
from pathlib import Path

import pytest

from gate2.preregistration import Preregistration


ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = {
    "gate2_synthetic_candidate": "88bff2e1be00bf3717a48c00a3529cabce3d16b5",
    "gate2_reconciliation": "063ae16e9ae6122bd5a460e80a4b167aa0d60a4e",
    "canonical_contracts": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
    "resource_policy_v5": "4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9",
    "gate2_protocol_candidate": "04ea5cd54eada4ac0d0610f8f4628a7c871987b7",
    "gate2_measure_candidate": "07588fc7c721068b678f41023f7358b53c275c0b",
    "gate2_preregistration_schema_candidate": "3530190eabd6efccfae0cb090423c310c6e12c02",
    "gate2_measurement_schema_candidate": "0bf2b12cd75a0d72e815e82089f180a7d5e04070",
}


def policy():
    # Keep the tests runnable in the frozen Gate-0 venv, which intentionally
    # does not carry a YAML parser. Extract only the exercised v5 lease entries.
    text = (ROOT / "docs/portfolio/portfolio-v1/resource-policy-v5.yaml").read_text()
    assert "schema_version: 5" in text
    assert "LIGHTWEIGHT_CPU_TEST:" in text
    assert "ENV_ADMIN:" in text and "max_concurrent: 1" in text
    return {"schema_version": 5, "resource_leases": {
        "LIGHTWEIGHT_CPU_TEST": {"policy": "ADAPTIVE_READY_WORK"},
        "ENV_ADMIN": {"policy": "SERIALIZED", "max_concurrent": 1},
    }}


def valid_payload():
    return {
        "schema_version": "gate2.preregistration.v1",
        "workload_identity": {"workload_id": "synthetic-batch-01", "digest": "c" * 64},
        "configuration_identity": {"config_id": "cfg-v1", "digest": "d" * 64},
        "dependency_generations": {"gate2-protocol": "generation-7"},
        "fault_schedule": {"seed": 17, "repetitions": 2, "events": [{"at": 1, "fault": "timeout"}]},
        "metrics": [{"name": "latency_ms", "unit": "ms", "aggregation": "p95"}],
        "numeric_bounds": {"latency_ms": 1200},
        "classification_rule": {"rule_id": "latency-v1", "threshold": "latency_ms<=1200"},
        "evidence_declarations": {"source": "MEASURED"},
        "run_attempt_identity": {"run_id": "run-001", "attempt_id": "attempt-001"},
        "policy_authority": {"policy_id": "gate2-local", "authority": "approved local synthetic run"},
        "resource_request": {"resource_class": "LIGHTWEIGHT_CPU_TEST", "concurrency": 1},
        "baseline": {"storage": "SQLite descriptive baseline", "index": "local descriptive index"},
        "contract_fingerprints": dict(CONTRACTS),
        "resource_policy_identity": CONTRACTS["resource_policy_v5"],
    }


def freeze(payload=None, *, contracts=None, resource_policy=None):
    return Preregistration.from_payload(
        payload or valid_payload(),
        consumed_contracts=contracts or CONTRACTS,
        resource_policy=resource_policy or policy(),
    ).seal()


def test_freeze_is_deterministic_and_digest_tracks_material_inputs():
    original = valid_payload()
    frozen = freeze(original)
    assert freeze(deepcopy(original)).to_dict() == frozen.to_dict()
    assert freeze(deepcopy(original)).freeze_digest == frozen.freeze_digest
    assert freeze(deepcopy(original)).canonical_bytes() == frozen.canonical_bytes()

    mutations = [
        ("workload_identity", "workload_id", "synthetic-batch-02"),
        ("configuration_identity", "config_id", "cfg-v2"),
        ("numeric_bounds", "latency_ms", 1300),
        ("fault_schedule", "seed", 18),
        ("dependency_generations", "gate2-protocol", "generation-8"),
    ]
    for section, key, value in mutations:
        changed = deepcopy(original)
        changed[section][key] = value
        assert freeze(changed).freeze_digest != frozen.freeze_digest, section


@pytest.mark.parametrize("bad", [None, "", "TODO", "TBD", "NOT_OBSERVED", "null"])
def test_null_or_placeholder_fingerprints_fail_closed(bad):
    payload = valid_payload()
    payload["contract_fingerprints"]["gate2-experiment"] = bad
    with pytest.raises((TypeError, ValueError)):
        freeze(payload)


def test_stale_fingerprint_map_fails_closed():
    stale = dict(CONTRACTS)
    stale["gate2_synthetic_candidate"] = "d" * 40
    with pytest.raises((TypeError, ValueError)):
        freeze(contracts=stale)


def test_every_frozen_consumed_contract_is_required():
    payload = valid_payload()
    incomplete = dict(CONTRACTS)
    incomplete.pop("gate2_measure_candidate")
    payload["contract_fingerprints"] = incomplete
    with pytest.raises(ValueError, match="all frozen consumed contracts"):
        freeze(payload, contracts=incomplete)


def test_null_placeholder_fingerprint_is_rejected_even_when_expected_map_matches():
    payload = valid_payload()
    contracts = dict(CONTRACTS)
    contracts["gate2_reconciliation"] = "null"
    payload["contract_fingerprints"] = contracts
    with pytest.raises(ValueError, match="placeholder"):
        freeze(payload, contracts=contracts)


def test_open_top_level_and_nested_keys_fail_closed():
    payload = valid_payload()
    payload["unexpected"] = "accepted?"
    with pytest.raises((TypeError, ValueError)):
        freeze(payload)
    payload = valid_payload()
    payload["baseline"]["desired_mechanism"] = "vector database"
    with pytest.raises((TypeError, ValueError)):
        freeze(payload)


@pytest.mark.parametrize("key", ["desired_mechanism", "adoption", "disposition"])
def test_prospective_decisions_are_rejected(key):
    payload = valid_payload()
    payload[key] = "choose this"
    with pytest.raises((TypeError, ValueError)):
        freeze(payload)


def test_descriptive_current_baseline_storage_and_index_identity_is_allowed():
    frozen = freeze()
    assert frozen.payload["baseline"] == {
        "storage": "SQLite descriptive baseline",
        "index": "local descriptive index",
    }


def test_resource_class_and_concurrency_follow_supplied_v5_semantics():
    supplied = policy()
    payload = valid_payload()
    # This adaptive class has no numeric max_concurrent in v5; do not freeze in
    # a historical static ceiling copied into preregistration code.
    payload["resource_request"] = {"resource_class": "LIGHTWEIGHT_CPU_TEST", "concurrency": 9}
    assert freeze(payload, resource_policy=supplied).payload["resource_request"]["concurrency"] == 9

    payload["resource_request"] = {"resource_class": "ENV_ADMIN", "concurrency": 2}
    with pytest.raises((TypeError, ValueError)):
        freeze(payload, resource_policy=supplied)

    payload["resource_request"] = {"resource_class": "MIXED_HEAVY", "concurrency": 1}
    supplied["resource_leases"]["MIXED_HEAVY"] = {"policy": "CALIBRATE_SEPARATELY"}
    with pytest.raises(ValueError, match="requires calibration"):
        freeze(payload, resource_policy=supplied)

    payload["resource_request"] = {"resource_class": "UNKNOWN_CLASS", "concurrency": 1}
    with pytest.raises((TypeError, ValueError)):
        freeze(payload, resource_policy=supplied)
