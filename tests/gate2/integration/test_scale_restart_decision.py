"""Contract checks for the bounded H3-F03 synthetic measurement receipt."""
import json
import hashlib
from pathlib import Path

from gate2.cli import main as gate2_main
from gate2.verify import verify_evidence


RECEIPT = Path(__file__).parents[3] / ".orchestration/remaining-work/runs/H3-F03/measurement/metrics-001/measurement.json"
CURRENT_RECEIPT = Path(__file__).parents[3] / ".orchestration/remaining-work/runs/H3-F03/measurement/metrics-002/measurement.json"


def test_receipt_binds_exact_dependencies_and_synthetic_scope():
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    assert receipt["scope"] == "synthetic_generated_only"
    assert receipt["dependencies"] == {
        "F01": {"sha": "cf8567cbbba321e79059b5e029e58c326dee9d01", "tree": "9d9b34accb355024b1936ebee08af5d7e158c36f"},
        "F02": {"sha": "83bfb1732e18d58688a008fae27785c9f6c6e4ee", "tree": "a4bcb06e8b7885da045d525ff25c14529007c7d0"},
    }
    assert receipt["corrections"] == ["Parent corrected F01 expected tree transcription; exact checkout tree verified against overlay."]


def test_only_carried_metrics_are_measured_and_unavailable_metrics_are_explicit():
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    observations = receipt["measurements"]
    measured = [m for m in observations if m["status"] == "MEASURED"]
    absent = [m for m in observations if m["status"] == "NOT_OBSERVED"]
    assert {m["metric_id"] for m in measured} == {
        "fixture_generation_wall_time", "restart_recovery_wall_time", "idempotent_duplicate_applications"
    }
    assert {m["metric_id"] for m in absent} == {"peak_memory", "materialization_latency"}
    assert all(m["unit"] == "milliseconds" for m in measured if m["metric_id"].endswith("wall_time"))
    assert all(m["carrier_path"] and m["carrier_sha256"] for m in measured)
    for m in measured:
        carrier = RECEIPT.parent / m["carrier_path"]
        assert hashlib.sha256(carrier.read_bytes()).hexdigest() == m["carrier_sha256"]
    assert all(m["repetition"] in (1, 2) for m in observations)


def test_workload_bounds_and_freeze_are_recorded_before_measurements():
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    assert receipt["preregistration"]["freeze_digest"]
    assert hashlib.sha256((RECEIPT.parent / "preregistration.json").read_bytes().rstrip(b"\n")).hexdigest() == receipt["preregistration"]["freeze_digest"]
    assert receipt["workload"] == {
        "jobs": 4,
        "stages": 3,
        "artifact_bytes_per_stage": 64,
        "cost_units_per_first_stage": 5,
        "concurrency": 1,
        "repetitions": 2,
        "seed": 20261007,
        "fault": "after_side_effect_before_completion",
    }
    assert receipt["bounds"]["max_generated_artifact_bytes"] == 8000000
    assert receipt["bounds"]["max_wall_time_ms"] == 30000


def test_metrics_002_binds_accepted_dependencies_and_frozen_f01_preregistration(capsys):
    receipt = json.loads(CURRENT_RECEIPT.read_text(encoding="utf-8"))
    assert receipt["scope"] == "synthetic_generated_only"
    assert receipt["dependencies"] == {
        "F01": {"sha": "345f9526d54f4fbd582c15f4b0f613bc8ab3996e", "tree": "daea7e43cfae051a56927daaf51da5e2a221759d"},
        "F02": {"sha": "d8c42ba7c276e8df86991904efaf0dc09ed5fd01", "tree": "720459d545f387688bd1eae1c9a5656d39b75aee"},
    }
    assert receipt["production_eligible"] is False
    assert receipt["gate_promotion"] is False
    assert receipt["mechanism_adopted"] is False
    assert receipt["decision_disposition"] == "BR-7"
    assert receipt["decision"]["notes"] == ["one or more preregistered metric carriers are absent"]

    preregistration_path = CURRENT_RECEIPT.parent / "preregistration.json"
    preregistration_bytes = preregistration_path.read_bytes()
    preregistration = json.loads(preregistration_bytes)
    freeze_digest = preregistration.pop("freeze_digest")
    canonical_payload = json.dumps(preregistration, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    assert hashlib.sha256(canonical_payload).hexdigest() == freeze_digest
    assert hashlib.sha256(preregistration_bytes).hexdigest() == receipt["preregistration"]["canonical_bytes_sha256"]
    assert preregistration["contract_fingerprints"] == {
        "gate2_synthetic_candidate": "88bff2e1be00bf3717a48c00a3529cabce3d16b5",
        "gate2_reconciliation": "063ae16e9ae6122bd5a460e80a4b167aa0d60a4e",
        "canonical_contracts": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
        "resource_policy_v5": "4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9",
        "gate2_protocol_candidate": "04ea5cd54eada4ac0d0610f8f4628a7c871987b7",
        "gate2_measure_candidate": "07588fc7c721068b678f41023f7358b53c275c0b",
        "gate2_preregistration_schema_candidate": "3530190eabd6efccfae0cb090423c310c6e12c02",
        "gate2_measurement_schema_candidate": "0bf2b12cd75a0d72e815e82089f180a7d5e04070",
    }
    assert preregistration["dependency_generations"] == {
        "F01": "345f9526d54f4fbd582c15f4b0f613bc8ab3996e",
        "F02": "d8c42ba7c276e8df86991904efaf0dc09ed5fd01",
    }
    assert hashlib.sha256(json.dumps(receipt["configuration"], sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest() == preregistration["configuration_identity"]["digest"]
    assert hashlib.sha256(json.dumps(receipt["workload_spec"], sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest() == preregistration["workload_identity"]["digest"]
    assert receipt["preregistration"]["freeze_digest"] == freeze_digest
    assert receipt["security_verification"]["verified"] is True
    assert receipt["preregistration"]["consumed_contracts"] == preregistration["contract_fingerprints"]

    contract_path = CURRENT_RECEIPT.parent / "expected-contract.json"
    evidence_path = CURRENT_RECEIPT.parent / "evidence.json"
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    verification = verify_evidence(evidence, contract, carrier_root=CURRENT_RECEIPT.parent)
    assert verification["verified"] is True
    assert gate2_main(["decide", "--input", str(evidence_path), "--contract", str(contract_path)]) == 0
    assert json.loads(capsys.readouterr().out) == receipt["decision"]

    measurements = receipt["measurements"]
    expected_repetitions = preregistration["fault_schedule"]["repetitions"]
    assert len(measurements) == len(preregistration["metrics"]) * expected_repetitions
    for observation in measurements:
        assert observation["repetition"] in range(1, expected_repetitions + 1)
        assert observation["freeze_digest"] == freeze_digest
        assert observation["dependencies"] == receipt["dependencies"]
        if observation["status"] == "MEASURED":
            carrier = CURRENT_RECEIPT.parent / observation["carrier_path"]
            assert hashlib.sha256(carrier.read_bytes()).hexdigest() == observation["carrier_sha256"]
            assert observation["evidence_class"] == "MEASURED"
            assert observation["value"] <= preregistration["numeric_bounds"][observation["metric_id"]]
        else:
            assert observation["status"] == "NOT_OBSERVED"
            assert observation["value"] is None
            assert observation["carrier_path"] is None
            assert observation["carrier_sha256"] is None
