"""Contract checks for the bounded H3-F03 synthetic measurement receipt."""
import json
import hashlib
from pathlib import Path


RECEIPT = Path(__file__).parents[3] / ".orchestration/remaining-work/runs/H3-F03/measurement/metrics-001/measurement.json"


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
