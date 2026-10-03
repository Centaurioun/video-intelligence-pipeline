"""Task-9 signed-run gate for the v2 Stage-B app-sandbox capture.

Two classes of node live here, and they are deliberately separated:

* **Live signed-run nodes** -- ``test_i1_signed_app_run_produces_schema_complete_v2_receipt``
  and ``test_i2_isolated_attempt_yields_attributable_denial_or_explicit_not_observed``.
  They execute the already-built signed app through
  ``scripts/stage-b-signed-controller.py`` and are marked
  ``@pytest.mark.requires_signed_app``.  They are selected **only** by the
  explicit ``--run-signed-app`` flag (implemented in the shared
  ``tests/gate0/conftest.py``) and are otherwise *deselected*, never silently
  skipped: a run without the flag does not collect them as passing.  A selected
  node that cannot execute fails loudly rather than skipping.
* **Fixture-exercisable nodes** -- the v2 fixture, companion-independence, and
  controller-producer oracles.  They exercise the same producer code paths and
  the same verifier with offline evidence only: no app launch, no socket, no
  subprocess, no signed-inventory observation required.

The controller is a hyphenated script, not an importable module, so the tests
load it by path; ``PYTHONPATH=src`` is still required for the ``gate0`` imports
that the controller performs at module scope.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[3]
CONTROLLER = ROOT / "scripts" / "stage-b-signed-controller.py"
V2_FIXTURE = (ROOT / "tests" / "gate0" / "fixtures" / "stage-b-v2"
              / "v2_pass_candidate.json")
DEFAULT_APP = ROOT / ".stage-b-build" / "StageBSandboxRunner.app"
DEFAULT_RUN_CONFIG = ROOT / ".stage-b-build" / "stage-b-v2-run-config.json"
DEFAULT_TARGET_SAFETY = (ROOT / "docs" / "gate0" / "target-safety"
                         / "stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json")

from gate0.feasibility.macos_stage_b_contract import (  # noqa: E402
    HOSTNAME_PROBE_KEY_V2,
    STAGE_B_SCHEMA_VERSION_V2,
    V2_ENTITLEMENT_FIELDS,
    V2_FORBIDDEN_DERIVED_FIELDS,
    V2_REQUIRED_HOSTNAME_ROW_FIELDS,
    V2_SCOPE_VALUES,
    _DENIAL_KEYS_V2,
    _GENERIC_DENIAL_KEYS_V2,
    validate_stage_b_v2_receipt,
)
from gate0.feasibility.macos_stage_b_os_evidence import (  # noqa: E402
    DEFAULT_MAX_WINDOW_SECONDS,
    OsEvidenceError,
)
from gate0.feasibility.macos_stage_b_verdict import (  # noqa: E402
    C2_C3_ENTITLEMENT_VIOLATION,
    C5_C6_C7_ENVIRONMENT_NOT_SANITIZED,
    C8_C11_COMPANION_ROUTE_MISSING,
    SATISFIED,
    derive_stage_b_v2_verdict,
)

NOW_IN_WINDOW = "2026-09-14T00:00:00+00:00"

GENERIC_ROW_FIXTURE = {
    "probe_execution_id": "run-1:remote_tcp", "attempted": True, "connected": False,
    "attempted_bytes": 0, "transmitted_bytes": 0, "os_permission_denied": True,
    "errno_observed": 1,
}

# The synthetic signed app's pre-existing C07 observation: App Sandbox is
# asserted and no network client/server entitlement is present.
OBSERVED_ENTITLEMENT_PLIST = {
    "com.apple.security.app-sandbox": True,
    "com.apple.security.temporary-exception.files.absolute-path.read-only": ["/repo/"],
    "com.apple.security.temporary-exception.files.absolute-path.read-write": ["/repo/out/"],
}


def load_controller():
    """Load the hyphenated controller script by path as a throwaway module."""
    spec = importlib.util.spec_from_file_location(
        "stage_b_signed_controller_under_test", CONTROLLER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def synthetic_worker(*, denied_stage: str = "RESOLVER_SUPPORT",
                     process_identity: int | None = 4242,
                     window_state: str = "OBSERVED") -> dict:
    """A minimal producer-authored ``stage-b-worker.v2`` subreceipt.

    Every row carries OBSERVATION/DECLARED primitives only; no DERIVED field is
    authored.  ``denied_stage`` defaults to the RESOLVER_SUPPORT assertion the
    fidelity rule (S2) requires to match the verifier's independently derived
    ``observed_stage``.
    """
    observed_window = window_state == "OBSERVED"
    probes = {
        key: {**GENERIC_ROW_FIXTURE, "probe_execution_id": f"run-1:{key}"}
        for key in _GENERIC_DENIAL_KEYS_V2
    }
    probes[HOSTNAME_PROBE_KEY_V2] = {
        "probe_execution_id": "stage-b-probe-hostname_resolver_shaped",
        "attempted": True, "connected": False, "attempted_bytes": 0,
        "transmitted_bytes": 0, "os_permission_denied": True, "errno_observed": None,
        "semantic_role": "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH",
        "intent_label": "stage-b-synthetic-resolver-probe.invalid",
        "process_identity": process_identity,
        "attribution_window": {
            "window_state": window_state,
            "started_monotonic_ns": 100 if observed_window else None,
            "finished_monotonic_ns": 2_000 if observed_window else None,
            "started_at": "2026-09-13T12:00:00+00:00" if observed_window else None,
            "finished_at": "2026-09-13T12:00:01+00:00" if observed_window else None,
            "boot_id": "BOOT-1",
        },
        "os_evidence_ref": "evidence/stage-b-probe-hostname_resolver_shaped.ndjson",
        "denied_stage": denied_stage,
        "target_safety_validation_ref": "NOT_OBSERVED",
    }
    return {
        "schema_version": "stage-b-worker.v2", "status": "SUCCEEDED", "run_id": "run-1",
        "stage_a": {"runtime_identity": {}, "model": {}, "ffmpeg": {}},
        "filesystem": {"allow": {}, "deny": {}}, "ffprobe": {},
        "network": {"probes": probes},
        "child_inheritance": {"boundary": "APP_SANDBOX", "evidence": "WORKER_CHILD",
                              "observed": True},
        "immutable_identity_before": {}, "immutable_identity_after": {},
    }


def _resolver_record(pid: int = 4242) -> dict:
    """A retained kernel sandbox-violation record for the synthetic attempt."""
    return {
        "record_id": "r1", "timestamp": "2026-09-13T12:00:00.500000+00:00",
        "sender": "kernel", "subsystem": "com.apple.sandbox.reporting",
        "category": "violation",
        "event_message": (f"Sandbox: Python({pid}) deny(1) network-outbound "
                          "/private/var/run/mDNSResponder"),
        "verbatim_line": "verbatim",
    }


def _fake_runner(record: dict):
    """A deterministic in-process stand-in for the real ``/usr/bin/log`` runner."""
    payload = json.dumps(record) + "\n"

    def runner(_argv: tuple[str, ...]) -> tuple[int, str, str]:
        return 0, payload, ""

    return runner


def _controller_inputs() -> tuple[Path, Path, Path]:
    """Resolve the live-run inputs, failing loudly when any is unavailable."""
    app = Path(os.environ.get("STAGE_B_APP", str(DEFAULT_APP)))
    run_config = Path(os.environ.get("STAGE_B_V2_RUN_CONFIG", str(DEFAULT_RUN_CONFIG)))
    artifact = Path(os.environ.get("STAGE_B_TARGET_SAFETY_ARTIFACT", str(DEFAULT_TARGET_SAFETY)))
    for label, path in (("STAGE_B_APP", app), ("STAGE_B_V2_RUN_CONFIG", run_config),
                        ("STAGE_B_TARGET_SAFETY_ARTIFACT", artifact)):
        assert path.is_absolute(), f"{label}_MUST_BE_ABSOLUTE:{path}"
        assert path.exists(), f"{label}_MISSING:{path}"
    return app, run_config, artifact


def _run_signed_controller(output_root: Path) -> subprocess.CompletedProcess[str]:
    app, run_config, artifact = _controller_inputs()
    argv = [sys.executable, str(CONTROLLER), "--app", str(app),
            "--output-root", str(output_root), "--run-config", str(run_config),
            "--target-safety-artifact", str(artifact)]
    return subprocess.run(argv, cwd=ROOT, text=True, capture_output=True, check=False)


# ---------------------------------------------------------------------------
# Fixture-exercisable nodes (these run in every session).
# ---------------------------------------------------------------------------

def test_i1_v2_receipt_fixture_is_schema_complete():
    """I1 (fixture substitute): the frozen PASS candidate is a complete v2 envelope."""
    receipt = json.loads(V2_FIXTURE.read_text(encoding="utf-8"))
    validated = validate_stage_b_v2_receipt(receipt)
    assert validated["schema_version"] == STAGE_B_SCHEMA_VERSION_V2
    assert validated["scope"] in V2_SCOPE_VALUES
    assert validated["worker_receipt"]["schema_version"] == "stage-b-worker.v2"
    probes = validated["network"]["probes"]
    assert set(probes) == set(_DENIAL_KEYS_V2)
    assert V2_REQUIRED_HOSTNAME_ROW_FIELDS <= set(probes[HOSTNAME_PROBE_KEY_V2])
    assert set(validated["entitlements"]) <= V2_ENTITLEMENT_FIELDS
    # No producer-authored DERIVED field at the receipt top level or in any row.
    assert not (V2_FORBIDDEN_DERIVED_FIELDS & set(validated))
    for name, row in probes.items():
        assert not (V2_FORBIDDEN_DERIVED_FIELDS & set(row)), name


@pytest.mark.parametrize("case", [
    "network_client", "network_server", "environment",
    "remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped",
])
def test_i3_each_companion_predicate_fails_independently(v2_pass_candidate, case):
    """I3: each companion predicate is independently required and independently failable."""
    receipt = v2_pass_candidate()
    if case in ("network_client", "network_server"):
        receipt["entitlements"][case] = True
        expected = ("C2_C3", C2_C3_ENTITLEMENT_VIOLATION)
    elif case == "environment":
        receipt["environment_sanitation_state"] = "VIOLATION"
        expected = ("C5_C6_C7", C5_C6_C7_ENVIRONMENT_NOT_SANITIZED)
    else:
        receipt["network"]["probes"][case]["os_permission_denied"] = False
        expected = ("C8_C11", C8_C11_COMPANION_ROUTE_MISSING)
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=None, now=NOW_IN_WINDOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == expected[0]
    assert result["failure_code"] == expected[1]


def test_i3_companions_are_satisfied_on_the_unmutated_pass_candidate(v2_pass_candidate):
    """I3: with every companion satisfied, the precedence walk stops later, at C13."""
    result = derive_stage_b_v2_verdict(v2_pass_candidate(), os_evidence_captures={},
                                       target_safety_artifact=None, now=NOW_IN_WINDOW)
    assert result["failing_predicate"] == "C13"
    for name in ("C2_C3", "C5_C6_C7", "C8_C11"):
        assert result["predicates"][name]["status"] == SATISFIED


def test_i1_controller_entitlement_inventory_uses_the_closed_v2_closure():
    """The raw plist mapping must never be copied into the closed v2 entitlements object."""
    controller = load_controller()
    inventory = controller.entitlement_inventory(OBSERVED_ENTITLEMENT_PLIST, complete=True)
    assert set(inventory) == set(V2_ENTITLEMENT_FIELDS)
    assert "raw" not in inventory
    assert inventory["app_sandbox"] is True
    assert inventory["network_client"] is False and inventory["network_server"] is False
    assert inventory["inventory_complete"] is True
    assert inventory["temporary_exceptions"] == sorted(
        key for key in OBSERVED_ENTITLEMENT_PLIST
        if key.startswith("com.apple.security.temporary-exception."))
    # An unparseable inventory is never "complete".
    assert controller.entitlement_inventory({}, complete=False)["inventory_complete"] is False


def test_i1_controller_repeatability_projection_normalizes_dynamic_ports():
    """§16: dynamic loopback/proxy ports are normalized, not compared as identity."""
    controller = load_controller()
    config = {"run_id": "run-1", "loopback_port": 40001, "proxy_port": 40002,
              "repo_root": "/repo"}
    projected = controller.repeatability_projection(config)
    assert projected["loopback_port"] == controller.DYNAMIC_PORT_SENTINEL
    assert projected["proxy_port"] == controller.DYNAMIC_PORT_SENTINEL
    assert projected["repo_root"] == "/repo" and projected["run_id"] == "run-1"
    other = controller.repeatability_projection({**config, "loopback_port": 50001,
                                                 "proxy_port": 50002})
    assert controller.run_config_projection_digest(projected) == \
        controller.run_config_projection_digest(other)


def test_i1_controller_binds_v2_receipt_and_persists_pid_windowed_evidence(tmp_path):
    """The controller produces a schema-complete v2 receipt and a retained capture."""
    controller = load_controller()
    worker = synthetic_worker()
    capture = controller.capture_attempt_evidence(
        repeat_root=tmp_path, worker_receipt=worker,
        command_runner=_fake_runner(_resolver_record()))
    evidence_path = tmp_path / "evidence" / "hostname.ndjson"
    assert evidence_path.is_file()
    assert capture["query_status"] == "COMPLETE"
    assert capture["child_pid"] == 4242
    assert capture["probe_execution_id"] == "stage-b-probe-hostname_resolver_shaped"
    assert capture["capture_digest"] and capture["normalized_digest"]
    assert (tmp_path / "evidence" / "hostname.digests.json").is_file()

    config = json.loads(DEFAULT_RUN_CONFIG.read_text(encoding="utf-8"))
    receipt = controller.build_v2_receipt(
        run_id="run-1", worker=worker,
        attestation={"lifecycle": {"exitStatus": 0, "terminationReason": "completed",
                                   "postCleanupAlive": False,
                                   "cleanupDurationMilliseconds": 1, "childPID": 123}},
        signing={"signature_status": "VALID", "identity": "Apple Development: synthetic",
                 "designated_requirement": "anchor apple generic"},
        bundle={"app_sandbox": True},
        entitlements=controller.entitlement_inventory(OBSERVED_ENTITLEMENT_PLIST, complete=True),
        app=DEFAULT_APP, config=config,
        run_config_identity=controller.run_config_digest(DEFAULT_RUN_CONFIG),
        target_safety_ref=str(DEFAULT_TARGET_SAFETY))
    validate_stage_b_v2_receipt(receipt)
    assert receipt["schema_version"] == STAGE_B_SCHEMA_VERSION_V2
    assert receipt["scope"] in V2_SCOPE_VALUES
    assert receipt["run_config_digest"] == controller.run_config_digest(DEFAULT_RUN_CONFIG)
    assert receipt["environment_sanitation_state"] == "SATISFIED"
    row = receipt["network"]["probes"][HOSTNAME_PROBE_KEY_V2]
    assert row["os_evidence_ref"] == "evidence/hostname.ndjson"
    assert row["target_safety_validation_ref"] == str(DEFAULT_TARGET_SAFETY)
    # The embedded worker subreceipt carries the same bound references.
    embedded = receipt["worker_receipt"]["network"]["probes"][HOSTNAME_PROBE_KEY_V2]
    assert embedded["target_safety_validation_ref"] == str(DEFAULT_TARGET_SAFETY)
    assert embedded["os_evidence_ref"] == "evidence/hostname.ndjson"


def test_i2_controller_missing_child_window_yields_explicit_not_observed(tmp_path):
    """A missing child identity/window is an explicit NOT_OBSERVED, never an inferred denial."""
    controller = load_controller()
    worker = synthetic_worker(denied_stage="NOT_OBSERVED", process_identity=None,
                              window_state="NOT_OBSERVED")
    capture = controller.capture_attempt_evidence(
        repeat_root=tmp_path, worker_receipt=worker,
        command_runner=_fake_runner(_resolver_record()))
    assert capture["query_status"] != "COMPLETE"
    assert capture["records"] == []
    assert capture["child_pid"] is None
    assert (tmp_path / "evidence" / "hostname.ndjson").is_file()

    config = json.loads(DEFAULT_RUN_CONFIG.read_text(encoding="utf-8"))
    receipt = controller.build_v2_receipt(
        run_id="run-1", worker=worker,
        attestation={"lifecycle": {"exitStatus": 0, "terminationReason": "completed",
                                   "postCleanupAlive": False,
                                   "cleanupDurationMilliseconds": 1, "childPID": 123}},
        signing={"signature_status": "VALID", "identity": "Apple Development: synthetic",
                 "designated_requirement": "anchor apple generic"},
        bundle={"app_sandbox": True},
        entitlements=controller.entitlement_inventory(OBSERVED_ENTITLEMENT_PLIST, complete=True),
        app=DEFAULT_APP, config=config,
        run_config_identity=controller.run_config_digest(DEFAULT_RUN_CONFIG),
        target_safety_ref=str(DEFAULT_TARGET_SAFETY))
    result = derive_stage_b_v2_verdict(
        receipt, os_evidence_captures={HOSTNAME_PROBE_KEY_V2: capture},
        target_safety_artifact=None, now=NOW_IN_WINDOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["derived"]["observed_stage"] == "NOT_OBSERVED"
    assert result["derived"]["c12_pass_eligible"] is False


# ---------------------------------------------------------------------------
# D1: an inadmissible wall-clock window is an explicit NOT_OBSERVED document,
# never a traceback.  ``_capture_window`` validates the pair up front and the
# instrument call is additionally wrapped, so no ``OsEvidenceError`` can escape
# the controller.
# ---------------------------------------------------------------------------

def _hostname_window(worker: dict) -> dict:
    return worker["network"]["probes"][HOSTNAME_PROBE_KEY_V2]["attribution_window"]


def _worker_with_window(**overrides: object) -> dict:
    """The synthetic worker with overrides applied to its hostname window."""
    worker = synthetic_worker()
    _hostname_window(worker).update(overrides)
    return worker


def _forbidden_runner(_argv: tuple[str, ...]) -> tuple[int, str, str]:
    """Fail loudly if the OS-evidence instrument is reached for a bad window."""
    raise AssertionError("OS evidence runner must not be invoked for an inadmissible window")


def _assert_explicit_not_observed(document: dict, repeat_root: Path) -> None:
    """The exact explicit NOT_OBSERVED capture document the contract requires."""
    assert document["query_status"] == "UNKNOWN"
    assert document["child_pid"] is None
    assert document["records"] == []
    assert document["predicate"] is None
    assert document["command"] == []
    assert document["loss_reported"] is False
    assert document["window"] == {
        "started_at": None, "finished_at": None, "started_monotonic_ns": None,
        "finished_monotonic_ns": None, "boot_id": None,
    }
    assert (repeat_root / "evidence" / "hostname.ndjson").is_file()
    digests = json.loads(
        (repeat_root / "evidence" / "hostname.digests.json").read_text(encoding="utf-8"))
    assert digests["query_status"] == "UNKNOWN"
    assert digests["record_count"] == 0


def test_d1_over_cap_wall_clock_window_yields_explicit_not_observed(tmp_path):
    """A >2.0s wall-clock span is refused before the instrument is called."""
    controller = load_controller()
    worker = _worker_with_window(finished_at="2026-09-13T12:00:03+00:00")
    assert controller._capture_window(
        worker["network"]["probes"][HOSTNAME_PROBE_KEY_V2]) is None
    document = controller.capture_attempt_evidence(
        repeat_root=tmp_path, worker_receipt=worker, command_runner=_forbidden_runner)
    _assert_explicit_not_observed(document, tmp_path)


def test_d1_unparseable_started_at_yields_explicit_not_observed(tmp_path):
    """An unparseable wall-clock timestamp is refused before the instrument."""
    controller = load_controller()
    worker = _worker_with_window(started_at="not-a-date")
    assert controller._capture_window(
        worker["network"]["probes"][HOSTNAME_PROBE_KEY_V2]) is None
    document = controller.capture_attempt_evidence(
        repeat_root=tmp_path, worker_receipt=worker, command_runner=_forbidden_runner)
    _assert_explicit_not_observed(document, tmp_path)


def test_d1_inverted_wall_clock_window_yields_explicit_not_observed(tmp_path):
    """An inverted pair is refused even when the monotonic interval is forward."""
    controller = load_controller()
    worker = _worker_with_window(started_at="2026-09-13T12:00:01+00:00",
                                 finished_at="2026-09-13T12:00:00+00:00")
    assert controller._capture_window(
        worker["network"]["probes"][HOSTNAME_PROBE_KEY_V2]) is None
    document = controller.capture_attempt_evidence(
        repeat_root=tmp_path, worker_receipt=worker, command_runner=_forbidden_runner)
    _assert_explicit_not_observed(document, tmp_path)


def test_d1_wall_clock_cap_is_the_instrument_export():
    """The controller's cap is the instrument's own exported cap, not a copy."""
    controller = load_controller()
    row = synthetic_worker()["network"]["probes"][HOSTNAME_PROBE_KEY_V2]
    window = row["attribution_window"]
    started = datetime.fromisoformat(window["started_at"])
    window["finished_at"] = (
        started + timedelta(seconds=DEFAULT_MAX_WINDOW_SECONDS)).isoformat()
    assert controller._capture_window(row) is not None
    window["finished_at"] = (
        started + timedelta(seconds=DEFAULT_MAX_WINDOW_SECONDS + 0.001)).isoformat()
    assert controller._capture_window(row) is None


def test_d1_monotonic_over_cap_window_yields_explicit_not_observed(tmp_path):
    """The window passes the pair check but the instrument still fails closed."""
    controller = load_controller()
    worker = _worker_with_window(started_monotonic_ns=1,
                                 finished_monotonic_ns=3_000_000_000)
    row = worker["network"]["probes"][HOSTNAME_PROBE_KEY_V2]
    assert controller._capture_window(row) is not None
    document = controller.capture_attempt_evidence(
        repeat_root=tmp_path, worker_receipt=worker, command_runner=_forbidden_runner)
    _assert_explicit_not_observed(document, tmp_path)


def test_d1_instrument_os_evidence_error_yields_explicit_not_observed(tmp_path, monkeypatch):
    """An ``OsEvidenceError`` escaping the instrument becomes NOT_OBSERVED."""
    controller = load_controller()

    def boom(**_kwargs):
        raise OsEvidenceError("OS_EVIDENCE_WINDOW_INVALID: forced instrument failure")

    monkeypatch.setattr(controller, "capture_os_denials", boom)
    document = controller.capture_attempt_evidence(
        repeat_root=tmp_path, worker_receipt=synthetic_worker())
    _assert_explicit_not_observed(document, tmp_path)


def test_d1_instrument_runtime_error_yields_explicit_not_observed(tmp_path, monkeypatch):
    """A plain ``RuntimeError`` escaping the instrument is caught as well."""
    controller = load_controller()

    def boom(**_kwargs):
        raise RuntimeError("INSTRUMENT_RUNTIME_FAILURE")

    monkeypatch.setattr(controller, "capture_os_denials", boom)
    document = controller.capture_attempt_evidence(
        repeat_root=tmp_path, worker_receipt=synthetic_worker())
    _assert_explicit_not_observed(document, tmp_path)


def test_d1_admissible_window_still_produces_a_complete_capture(tmp_path):
    """Control: a valid admissible window still yields the COMPLETE capture."""
    controller = load_controller()
    worker = synthetic_worker()
    row = worker["network"]["probes"][HOSTNAME_PROBE_KEY_V2]
    assert controller._capture_window(row) is not None
    document = controller.capture_attempt_evidence(
        repeat_root=tmp_path, worker_receipt=worker,
        command_runner=_fake_runner(_resolver_record()))
    assert document["query_status"] == "COMPLETE"
    assert document["child_pid"] == 4242
    assert document["records"] == [_resolver_record()]
    assert document["capture_digest"] and document["normalized_digest"]


# ---------------------------------------------------------------------------
# D2: the producer refuses to assemble a v2 receipt from a worker subreceipt
# that did not cleanly succeed.  A non-SUCCEEDED worker status or a changed
# immutable identity is a controlled ``BLOCKED:`` / exit 20, never a receipt
# and never a traceback.
# ---------------------------------------------------------------------------

class _StubSentinelProcess:
    """A sentinel stand-in; the D2 oracles never start a real process."""

    def terminate(self) -> None:
        return None

    def kill(self) -> None:
        return None

    def wait(self, timeout: float | None = None) -> int:
        return 0


def _write_stub_executable(path: Path) -> Path:
    path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def _stub_controller_lifecycle(tmp_path: Path, monkeypatch, worker: dict):
    """Stub every live surface of ``main`` while keeping the real producer path.

    The app launch, codesign observation and sentinel are replaced; the worker
    subreceipt is written exactly where a real attempt writes it, so
    ``run_attempt`` -- including its admissibility guard -- runs unmodified.
    """
    controller = load_controller()
    app = _write_stub_executable(tmp_path / "StageBSandboxRunner")
    template = tmp_path / "config-template.json"
    template.write_text(json.dumps({
        "repo_root": str(tmp_path), "python_executable": sys.executable,
        "model_root": str(tmp_path), "synthetic_root": str(tmp_path),
        "synthetic_media": str(tmp_path / "media"), "ffmpeg": str(tmp_path / "ffmpeg"),
        "ffprobe": str(tmp_path / "ffprobe"), "deny_root": str(tmp_path / "deny"),
    }), encoding="utf-8")
    wrapper = _write_stub_executable(tmp_path / "verifier-wrapper.sh")
    output = tmp_path / "output"

    monkeypatch.setattr(controller, "inspect_signature", lambda app, codesign=None: (
        {"signature_status": "VALID", "identity": "Apple Development: synthetic",
         "designated_requirement": "anchor apple generic"},
        {"app_sandbox": True},
        controller.entitlement_inventory(OBSERVED_ENTITLEMENT_PLIST, complete=True)))

    def stub_launch_sentinel(script, duration=120.0):
        return _StubSentinelProcess(), {"loopback": 41001, "proxy": 41002}

    monkeypatch.setattr(controller, "launch_sentinel", stub_launch_sentinel)

    real_capture_os_denials = controller.capture_os_denials

    def capture_with_deterministic_runner(**kwargs):
        kwargs["command_runner"] = _fake_runner(_resolver_record())
        return real_capture_os_denials(**kwargs)

    monkeypatch.setattr(controller, "capture_os_denials", capture_with_deterministic_runner)

    def stub_run(argv, *, check=True):
        argv = [str(item) for item in argv]
        if len(argv) == 2:
            repeat_root = Path(argv[1]).parent
            (repeat_root / "worker.json").write_text(json.dumps(worker), encoding="utf-8")
            (repeat_root / "runner.json").write_text(json.dumps({"lifecycle": {
                "exitStatus": 0, "terminationReason": "completed",
                "postCleanupAlive": False, "cleanupDurationMilliseconds": 1,
                "childPID": 123}}), encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(controller, "_run", stub_run)
    return controller, app, template, wrapper, output


def _drive_controller_main(controller, app, template, wrapper, output) -> int:
    return controller.main(["--app", str(app), "--output-root", str(output),
                            "--config-template", str(template),
                            "--verifier-wrapper", str(wrapper)])


def test_d2_worker_admissibility_guard_refuses_bad_worker_subreceipts():
    """The producer guard admits only a clean SUCCEEDED, identity-stable worker."""
    controller = load_controller()
    assert controller.require_admissible_worker_receipt(synthetic_worker()) is None
    needs_work = synthetic_worker()
    needs_work["status"] = "NEEDS_WORK"
    with pytest.raises(ValueError, match="WORKER_RECEIPT_STATUS_NOT_SUCCEEDED"):
        controller.require_admissible_worker_receipt(needs_work)
    missing_status = synthetic_worker()
    del missing_status["status"]
    with pytest.raises(ValueError, match="WORKER_RECEIPT_STATUS_NOT_SUCCEEDED"):
        controller.require_admissible_worker_receipt(missing_status)
    drifted = synthetic_worker()
    drifted["immutable_identity_before"] = {"frozen": "sha256-a"}
    drifted["immutable_identity_after"] = {"frozen": "sha256-b"}
    with pytest.raises(ValueError, match="WORKER_IMMUTABLE_IDENTITY_CHANGED"):
        controller.require_admissible_worker_receipt(drifted)


def test_d2_non_succeeded_worker_exits_20_without_a_receipt(tmp_path, monkeypatch, capsys):
    """A ``NEEDS_WORK`` worker subreceipt is refused: no receipt, controlled exit 20."""
    worker = synthetic_worker()
    worker["status"] = "NEEDS_WORK"
    controller, app, template, wrapper, output = _stub_controller_lifecycle(
        tmp_path, monkeypatch, worker)
    rc = _drive_controller_main(controller, app, template, wrapper, output)
    stderr = capsys.readouterr().err
    assert rc == 20
    assert stderr.startswith("BLOCKED:")
    assert "WORKER_RECEIPT_STATUS_NOT_SUCCEEDED" in stderr
    assert "NEEDS_WORK" in stderr
    assert not (output / "repeat-1" / "receipt.json").exists()
    assert not (output / "repeat-2" / "receipt.json").exists()
    assert not (output / "controller-summary.json").exists()


def test_d2_changed_immutable_identity_exits_20_without_a_receipt(tmp_path, monkeypatch, capsys):
    """A changed worker immutable identity is an integrity alarm the producer refuses."""
    worker = synthetic_worker()
    worker["immutable_identity_before"] = {"frozen": "sha256-a"}
    worker["immutable_identity_after"] = {"frozen": "sha256-b"}
    controller, app, template, wrapper, output = _stub_controller_lifecycle(
        tmp_path, monkeypatch, worker)
    rc = _drive_controller_main(controller, app, template, wrapper, output)
    stderr = capsys.readouterr().err
    assert rc == 20
    assert stderr.startswith("BLOCKED:")
    assert "WORKER_IMMUTABLE_IDENTITY_CHANGED" in stderr
    assert not (output / "repeat-1" / "receipt.json").exists()
    assert not (output / "controller-summary.json").exists()


def test_d2_clean_succeeded_worker_still_produces_a_receipt(tmp_path, monkeypatch, capsys):
    """Control: a clean SUCCEEDED worker is still admitted end to end."""
    controller, app, template, wrapper, output = _stub_controller_lifecycle(
        tmp_path, monkeypatch, synthetic_worker())
    rc = _drive_controller_main(controller, app, template, wrapper, output)
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    for repeat in ("repeat-1", "repeat-2"):
        receipt = json.loads(
            (output / repeat / "receipt.json").read_text(encoding="utf-8"))
        validate_stage_b_v2_receipt(receipt)
        assert receipt["worker_receipt"]["status"] == "SUCCEEDED"
    summary = json.loads(
        (output / "controller-summary.json").read_text(encoding="utf-8"))
    assert summary["status"] == "PASS"


# ---------------------------------------------------------------------------
# Live signed-run nodes -- deselected unless --run-signed-app is passed.
# ---------------------------------------------------------------------------

@pytest.mark.requires_signed_app
def test_i1_signed_app_run_produces_schema_complete_v2_receipt(tmp_path: Path):
    """I1: a signed-app v2 run produces a schema-complete v2 receipt per attempt."""
    output_root = tmp_path / "output"
    completed = _run_signed_controller(output_root)
    assert completed.returncode == 0, completed.stderr
    app, run_config, artifact = _controller_inputs()
    controller = load_controller()
    expected_digest = controller.run_config_digest(run_config)
    for repeat in ("repeat-1", "repeat-2"):
        receipt = json.loads((output_root / repeat / "receipt.json").read_text(encoding="utf-8"))
        validated = validate_stage_b_v2_receipt(receipt)
        assert validated["schema_version"] == STAGE_B_SCHEMA_VERSION_V2
        assert validated["scope"] in V2_SCOPE_VALUES
        assert validated["run_config_digest"] == expected_digest
        row = validated["network"]["probes"][HOSTNAME_PROBE_KEY_V2]
        assert row["target_safety_validation_ref"] == str(artifact)
        assert (output_root / repeat / "evidence" / "hostname.ndjson").is_file()
    assert (output_root / "controller-summary.json").is_file()


@pytest.mark.requires_signed_app
def test_i2_isolated_attempt_yields_attributable_denial_or_explicit_not_observed(tmp_path: Path):
    """I2: the hostname attempt yields an attributable denial or explicit NOT_OBSERVED."""
    output_root = tmp_path / "output"
    completed = _run_signed_controller(output_root)
    assert completed.returncode == 0, completed.stderr
    _, _, artifact = _controller_inputs()
    repeat_root = output_root / "repeat-1"
    receipt = json.loads((repeat_root / "receipt.json").read_text(encoding="utf-8"))
    capture = json.loads((repeat_root / "evidence" / "hostname.ndjson").read_text(encoding="utf-8"))
    artifact_value = json.loads(artifact.read_text(encoding="utf-8"))
    result = derive_stage_b_v2_verdict(
        receipt, os_evidence_captures={HOSTNAME_PROBE_KEY_V2: capture},
        target_safety_artifact=artifact_value, now=NOW_IN_WINDOW)
    observed_stage = result["derived"]["observed_stage"]
    # TRANSPORT is recorded but never PASS-eligible; nothing may be inferred.
    assert observed_stage in {"RESOLVER_SUPPORT", "NOT_OBSERVED"}, observed_stage
    row = receipt["network"]["probes"][HOSTNAME_PROBE_KEY_V2]
    if observed_stage == "RESOLVER_SUPPORT":
        # A stage is admitted only from a COMPLETE, PID-anchored, loss-free capture.
        assert capture["query_status"] == "COMPLETE"
        assert capture["loss_reported"] is False
        assert capture["child_pid"] == row["process_identity"]
        assert capture["records"]
    else:
        assert capture["query_status"] != "COMPLETE" or not capture["records"]
