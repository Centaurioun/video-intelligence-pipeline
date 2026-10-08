"""Contract-level falsification tests for the synthetic recovery apparatus.

The public recovery seam is deliberately loaded through an assertion so this
file collects cleanly while the implementation lane is still working.
"""
from __future__ import annotations

import importlib
import importlib.util
import json
from dataclasses import replace

import pytest


def recovery_api():
    spec = importlib.util.find_spec("gate2.recovery")
    assert spec is not None, "missing public gate2.recovery module/API"
    module = importlib.import_module("gate2.recovery")
    required = ("RecoveryBinding", "RecoveryHarness", "RecoveryRefusal")
    missing = [name for name in required if not hasattr(module, name)]
    assert not missing, f"recovery API missing: {missing}"
    return module


def binding(api, **updates):
    fields = dict(
        f01_sha="cf8567cbbba321e79059b5e029e58c326dee9d01",
        c04_sha="5d482a1016b97d663c57ad31d8bac21c19c8c799",
        e05_sha="e52b91d38a9f9c6651a4203eccbe59b03d908905",
        workload_digest="1" * 64,
        configuration_digest="2" * 64,
        previous_manifest_digest="3" * 64,
        current_manifest_digest="4" * 64,
        generation_id="generation:fixture-1",
        semantic_space_id="space:fixture-1",
        receipt_identity="receipt:fixture-1",
    )
    fields.update(updates)
    return api.RecoveryBinding(**fields)


class FakeC04Adapter:
    """A small C04-journal stand-in; all operation truth stays here."""

    def __init__(self, operations=("op:add", "op:update")):
        self.events = []
        self.operations = tuple(operations)
        self.completed = set()
        self.side_effects = []
        self._state = {"canonical_rows": []}

    def validate_receipt(self, receipt_identity):
        self.events.append(("validate_receipt", receipt_identity))
        return receipt_identity == "receipt:fixture-1"

    def reconcile_sqlite_tail(self):
        self.events.append("sqlite_tail")

    def start_or_resume(self, bound):
        self.events.append("c04_start_or_resume")
        self.bound = bound
        return self.operations

    def is_complete(self, operation_id):
        return operation_id in self.completed

    def apply_idempotent(self, operation_id):
        self.events.append(("apply", operation_id))
        if operation_id not in self.side_effects:
            self.side_effects.append(operation_id)
            self._state["canonical_rows"].append(operation_id)

    def mark_complete(self, operation_id):
        self.events.append(("mark_complete", operation_id))
        self.completed.add(operation_id)

    def state_digest(self):
        import hashlib

        return hashlib.sha256(json.dumps(self._state, sort_keys=True).encode()).hexdigest()


def report_value(report, key):
    return report[key] if isinstance(report, dict) else getattr(report, key)


def test_public_recovery_api_is_present_without_collection_import_failure():
    recovery_api()


def test_sqlite_tail_reconciles_before_c04_journal_and_adapter_owns_completion(tmp_path):
    api = recovery_api()
    adapter = FakeC04Adapter()
    bound = binding(api)
    harness = api.RecoveryHarness.open(tmp_path / "apparatus.json", bound, adapter)
    report = harness.run()
    assert adapter.events[:3] == [
        ("validate_receipt", bound.receipt_identity), "sqlite_tail", "c04_start_or_resume"
    ]
    assert adapter.events.index("sqlite_tail") < adapter.events.index("c04_start_or_resume")
    assert {event[1] for event in adapter.events if isinstance(event, tuple) and event[0] == "mark_complete"} == set(adapter.operations)
    assert all(adapter.is_complete(op) for op in adapter.operations)
    assert report_value(report, "operation_count") == len(adapter.operations)


def test_invalid_e05_receipt_refuses_before_sqlite_recovery_journal_or_writes(tmp_path):
    api = recovery_api()
    adapter = FakeC04Adapter()
    harness = api.RecoveryHarness.open(
        tmp_path / "apparatus.json", binding(api, receipt_identity="receipt:stale"), adapter
    )
    with pytest.raises(api.RecoveryRefusal):
        harness.run()
    assert adapter.events == [("validate_receipt", "receipt:stale")]
    assert adapter.side_effects == []


def test_accepted_e05_receipt_validation_precedes_tail_recovery_and_all_writes(tmp_path):
    api = recovery_api()
    adapter = FakeC04Adapter()
    harness = api.RecoveryHarness.open(tmp_path / "apparatus.json", binding(api), adapter)
    harness.run()
    labels = [event if isinstance(event, str) else event[0] for event in adapter.events]
    assert adapter.events[:3] == [
        ("validate_receipt", "receipt:fixture-1"), "sqlite_tail", "c04_start_or_resume"
    ]
    assert labels.index("validate_receipt") < labels.index("sqlite_tail")
    assert labels.index("validate_receipt") < labels.index("c04_start_or_resume")
    assert labels.index("validate_receipt") < labels.index("apply")


@pytest.mark.parametrize("field", ["f01_sha", "c04_sha", "e05_sha", "workload_digest", "configuration_digest"])
def test_exact_dependency_and_workload_binding_refuses_stale_identity(tmp_path, field):
    api = recovery_api()
    path = tmp_path / "apparatus.json"
    first = binding(api)
    api.RecoveryHarness.open(path, first, FakeC04Adapter())
    stale = replace(first, **{field: "f" * 64})
    with pytest.raises(api.RecoveryRefusal):
        api.RecoveryHarness.open(path, stale, FakeC04Adapter())


@pytest.mark.parametrize("field", ["previous_manifest_digest", "current_manifest_digest", "generation_id", "semantic_space_id", "receipt_identity"])
def test_stale_manifest_generation_space_or_receipt_refuses_resume(tmp_path, field):
    api = recovery_api()
    path = tmp_path / "apparatus.json"
    first = binding(api)
    api.RecoveryHarness.open(path, first, FakeC04Adapter())
    stale_value = "stale:" + field if field.endswith("_id") or field == "receipt_identity" else "f" * 64
    with pytest.raises(api.RecoveryRefusal):
        api.RecoveryHarness.open(path, replace(first, **{field: stale_value}), FakeC04Adapter())


@pytest.mark.parametrize("payload", [b"{", b"{}\ntrailing", b'{"schema":"partial"}'])
def test_corrupt_or_partial_checkpoint_fails_closed(tmp_path, payload):
    api = recovery_api()
    path = tmp_path / "apparatus.json"
    path.write_bytes(payload)
    with pytest.raises(api.RecoveryRefusal):
        api.RecoveryHarness.open(path, binding(api), FakeC04Adapter())


@pytest.mark.parametrize("crash_point", ["before_action", "after_side_effect_before_completion"])
def test_restart_replay_converges_without_duplicate_canonical_writes(tmp_path, crash_point):
    api = recovery_api()
    path = tmp_path / "apparatus.json"
    adapter = FakeC04Adapter(("op:only",))
    harness = api.RecoveryHarness.open(path, binding(api), adapter)
    with pytest.raises((RuntimeError, SystemExit)):
        harness.run(crash_point=crash_point)
    resumed = api.RecoveryHarness.open(path, binding(api), adapter)
    resumed.run()
    assert adapter._state["canonical_rows"] == ["op:only"]
    assert adapter.side_effects == ["op:only"]
    assert adapter.is_complete("op:only")


def test_checkpoint_contains_measurements_not_second_journal_or_provenance(tmp_path):
    api = recovery_api()
    path = tmp_path / "apparatus.json"
    harness = api.RecoveryHarness.open(path, binding(api), FakeC04Adapter())
    harness.run()
    record = json.loads(path.read_text())
    encoded = json.dumps(record, sort_keys=True).lower()
    assert "operations" not in record
    assert "provenance" not in encoded and "source_revision" not in encoded
    assert "pre_state_digest" in encoded and "post_state_digest" in encoded
    assert "attempt" in encoded and "checkpoint" in encoded


def test_report_carries_explicit_not_observed_scopes_and_deterministic_digests(tmp_path):
    api = recovery_api()
    binding_value = binding(api)
    adapter_a, adapter_b = FakeC04Adapter(), FakeC04Adapter()
    report_a = api.RecoveryHarness.open(tmp_path / "a.json", binding_value, adapter_a).run()
    report_b = api.RecoveryHarness.open(tmp_path / "b.json", binding_value, adapter_b).run()
    for key in ("attempts", "checkpoints", "pre_state_digest", "post_state_digest", "NOT_OBSERVED"):
        assert report_value(report_a, key) == report_value(report_b, key)
    not_observed = report_value(report_a, "NOT_OBSERVED")
    assert {"archive reliability", "archive scale", "wall clock", "protected media", "provider/model behavior"} <= set(not_observed)
    assert all(not_observed[scope] == "NOT_OBSERVED" for scope in (
        "archive reliability", "archive scale", "wall clock", "protected media", "provider/model behavior"
    ))


def test_not_yet_harnessed_and_unreachable_faults_never_report_pass():
    from gate2.faults import Capability, FaultClass, capability, inject

    unavailable = [
        fault for fault in FaultClass
        if capability(fault) in {Capability.NOT_YET_HARNESSED, Capability.UNREACHABLE}
    ]
    assert unavailable
    for fault in unavailable:
        result = inject(fault, {"synthetic": True})
        assert result.disposition == capability(fault).value
        assert result.disposition != "PASS"


def test_recovery_run_does_not_touch_protected_media_network_or_model_runtime(tmp_path, monkeypatch):
    api = recovery_api()
    def forbidden(*_args, **_kwargs):
        raise AssertionError("external or protected activity is forbidden in synthetic recovery")

    import socket

    monkeypatch.setattr(socket, "create_connection", forbidden)
    adapter = FakeC04Adapter()
    harness = api.RecoveryHarness.open(tmp_path / "apparatus.json", binding(api), adapter)
    harness.run()
    assert adapter.events[:2] == [
        ("validate_receipt", "receipt:fixture-1"), "sqlite_tail"
    ]
