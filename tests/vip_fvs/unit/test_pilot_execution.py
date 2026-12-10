from __future__ import annotations

import json
import hashlib
import os
import sys
import time

import pytest

from vip_fvs.pilot_execution import (
    PilotAttemptError,
    PilotAttemptRunner,
    consume_operational_reservation,
)


def _run(runner, attempt_id, code, *, timeout=5.0):
    return runner.run(
        attempt_id=attempt_id,
        command=[sys.executable, "-c", code],
        input_sha256="1" * 64,
        config_sha256="2" * 64,
        policy_sha256="3" * 64,
        timeout_seconds=timeout,
    )


def test_success_is_durably_recorded_and_cannot_be_replayed_after_reconstruction(tmp_path):
    runner = PilotAttemptRunner(tmp_path / "attempts")
    result = _run(runner, "attempt-001", "print('done')")

    assert result.status == "SUCCEEDED"
    assert result.returncode == 0
    assert result.stdout == b"done\n"
    record = json.loads((tmp_path / "attempts" / "attempt-001.json").read_text())
    assert record["status"] == "SUCCEEDED"
    assert record["input_sha256"] == "1" * 64
    assert record["command_sha256"]
    assert record["config_sha256"] == "2" * 64
    assert record["policy_sha256"] == "3" * 64
    assert record["evidence_root_sha256"] == hashlib.sha256(
        os.fsencode(str((tmp_path / "attempts").resolve()))
    ).hexdigest()
    assert record["stdout_b64"]

    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        _run(PilotAttemptRunner(tmp_path / "attempts"), "attempt-001", "print('again')")


def test_same_authorized_workload_cannot_be_replayed_with_changed_attempt_id(tmp_path):
    root = tmp_path / "attempts"
    _run(PilotAttemptRunner(root), "attempt-001", "print('done')")
    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        _run(PilotAttemptRunner(root), "attempt-002", "print('done')")
    assert not (root / "attempt-002.json").exists()


def test_reused_attempt_id_does_not_consume_a_different_workload(tmp_path):
    root = tmp_path / "attempts"
    _run(PilotAttemptRunner(root), "attempt-001", "print('first')")
    kwargs = {
        "attempt_id": "attempt-001",
        "command": [sys.executable, "-c", "print('second')"],
        "input_sha256": "4" * 64,
        "config_sha256": "5" * 64,
        "policy_sha256": "6" * 64,
        "timeout_seconds": 5.0,
    }
    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        PilotAttemptRunner(root).run(**kwargs)
    assert not (root / f"workload-{'4' * 64}.json").exists()


def test_nonzero_exit_preserves_partial_stdout_and_stderr(tmp_path):
    runner = PilotAttemptRunner(tmp_path / "attempts")
    result = _run(runner, "attempt-failed", "import sys; print('partial'); print('oops', file=sys.stderr); sys.exit(7)")

    assert result.status == "FAILED"
    assert result.returncode == 7
    assert result.stdout == b"partial\n"
    assert result.stderr == b"oops\n"
    record = json.loads((tmp_path / "attempts" / "attempt-failed.json").read_text())
    assert record["status"] == "FAILED"
    assert record["stdout_b64"]
    assert record["stderr_b64"]


def test_timeout_terminates_child_and_preserves_output_emitted_before_timeout(tmp_path):
    runner = PilotAttemptRunner(tmp_path / "attempts", termination_grace_seconds=0.1)
    code = "import sys,time; print('started', flush=True); time.sleep(30)"
    started = time.monotonic()
    result = _run(runner, "attempt-timeout", code, timeout=0.15)

    assert time.monotonic() - started < 3.0
    assert result.status == "TIMED_OUT"
    assert result.stdout == b"started\n"
    record = json.loads((tmp_path / "attempts" / "attempt-timeout.json").read_text())
    assert record["status"] == "TIMED_OUT"
    assert record["stdout_b64"]


def test_timeout_escalates_to_kill_when_child_ignores_termination(tmp_path):
    runner = PilotAttemptRunner(tmp_path / "attempts", termination_grace_seconds=0.1)
    code = "import signal,time; signal.signal(signal.SIGTERM, lambda *_: None); print('ready', flush=True); time.sleep(30)"
    started = time.monotonic()
    result = _run(runner, "attempt-kill", code, timeout=0.2)

    assert time.monotonic() - started < 3.0
    assert result.status == "TIMED_OUT"
    assert result.stdout == b"ready\n"
    assert result.returncode is not None and result.returncode < 0


def test_interrupted_running_reservation_is_never_reused(tmp_path):
    root = tmp_path / "attempts"
    root.mkdir()
    (root / "attempt-interrupted.json").write_text(json.dumps({"status": "RUNNING"}), encoding="utf-8")

    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        _run(PilotAttemptRunner(root), "attempt-interrupted", "print('unsafe retry')")


@pytest.mark.parametrize("field,value", [
    ("input_sha256", "bad"),
    ("config_sha256", "bad"),
    ("policy_sha256", "bad"),
])
def test_invalid_commitment_is_rejected_before_reserving(tmp_path, field, value):
    root = tmp_path / "attempts"
    runner = PilotAttemptRunner(root)
    kwargs = {
        "attempt_id": "attempt-invalid",
        "command": [sys.executable, "-c", "print('never')"],
        "input_sha256": "1" * 64,
        "config_sha256": "2" * 64,
        "policy_sha256": "3" * 64,
        "timeout_seconds": 1.0,
    }
    kwargs[field] = value

    with pytest.raises(PilotAttemptError, match="INVALID"):
        runner.run(**kwargs)
    assert not (root / "attempt-invalid.json").exists()


def test_spawn_failure_is_terminal_and_does_not_release_reservation(tmp_path):
    runner = PilotAttemptRunner(tmp_path / "attempts")
    with pytest.raises(PilotAttemptError, match="SPAWN_FAILED"):
        runner.run(
            attempt_id="attempt-spawn-failure",
            command=[str(tmp_path / "missing-executable")],
            input_sha256="1" * 64,
            config_sha256="2" * 64,
            policy_sha256="3" * 64,
            timeout_seconds=1.0,
        )
    record = json.loads((tmp_path / "attempts" / "attempt-spawn-failure.json").read_text())
    assert record["status"] == "FAILED"
    assert record["failure_code"] == "SPAWN_FAILED"
    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        _run(runner, "attempt-spawn-failure", "print('retry')")


def test_operational_reservation_is_atomically_consumed_once_without_refund(tmp_path):
    root = tmp_path / "r234-test"
    root.mkdir()
    command = ["python", "-c", "pass"]
    operational = {
        "reservation_id": "reservation-001", "workload_sha256": "4" * 64,
        "release_sha256": "5" * 64,
        "execution_command": command, "configuration_sha256": "6" * 64,
        "execution_identity_sha256": "7" * 64, "build_authority_sha256": "8" * 64,
        "runtime_representation_identity_sha256": "9" * 64, "evidence_namespace": str(root),
    }
    record = {
        "schema_id": "vip07.pilot-attempt.v1", "attempt_id": "attempt-001",
        "input_sha256": operational["workload_sha256"], "config_sha256": operational["configuration_sha256"],
        "command_sha256": hashlib.sha256(json.dumps(command, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest(),
        "status": "RUNNING", "evidence_root_sha256": hashlib.sha256(
            os.fsencode(str(root.resolve()))
        ).hexdigest(), "operational_reservation": operational,
    }
    PilotAttemptRunner._reserve(root / "attempt-001.json", record)
    snapshot = {**operational, "attempt_id": "attempt-001"}

    assert consume_operational_reservation(snapshot, reservation_dir=root) is True
    assert consume_operational_reservation(snapshot, reservation_dir=root) is False
    marker = list(root.glob("operational-*.consumed.json"))
    assert len(marker) == 1
    consumed = json.loads(marker[0].read_text())
    assert consumed["attempt_id"] == "attempt-001"
    assert consumed["release_sha256"] == "5" * 64


def test_operational_reservation_rejects_identity_substitution(tmp_path):
    root = tmp_path / "r234-test"
    root.mkdir()
    command = ["python", "-c", "pass"]
    operational = {
        "reservation_id": "reservation-001", "workload_sha256": "4" * 64,
        "release_sha256": "5" * 64, "execution_command": command,
        "configuration_sha256": "6" * 64, "execution_identity_sha256": "7" * 64,
        "build_authority_sha256": "8" * 64, "runtime_representation_identity_sha256": "9" * 64,
        "evidence_namespace": str(root),
    }
    PilotAttemptRunner._reserve(root / "attempt-001.json", {
        "schema_id": "vip07.pilot-attempt.v1", "attempt_id": "attempt-001",
        "input_sha256": operational["workload_sha256"], "config_sha256": operational["configuration_sha256"],
        "command_sha256": hashlib.sha256(json.dumps(command, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest(),
        "status": "RUNNING", "evidence_root_sha256": hashlib.sha256(
            os.fsencode(str(root.resolve()))
        ).hexdigest(), "operational_reservation": operational,
    })
    substituted = {
        **operational, "release_sha256": "0" * 64, "attempt_id": "attempt-001",
    }
    with pytest.raises(PilotAttemptError, match="MISMATCH"):
        consume_operational_reservation(substituted, reservation_dir=root)
    assert list(root.glob("operational-*.consumed.json")) == []


def test_operational_namespace_requires_exact_absolute_reservation_root(tmp_path):
    from vip_fvs.pilot_execution import _operational_namespace_matches

    root = tmp_path / "root-a" / "same-suffix"
    root.mkdir(parents=True)
    other_root = tmp_path / "root-b" / "same-suffix"
    other_root.mkdir(parents=True)
    assert _operational_namespace_matches(root, str(root)) is True
    assert _operational_namespace_matches(root, "same-suffix") is False
    assert _operational_namespace_matches(other_root, str(root)) is False
    assert _operational_namespace_matches(root, str(root.parent / ".." / "root-a" / "same-suffix")) is False
    assert _operational_namespace_matches(root.parent / ".." / "root-a" / "same-suffix", str(root)) is False


def test_operational_namespace_rejects_symlink_redirection(tmp_path):
    from vip_fvs.pilot_execution import _operational_namespace_matches

    actual = tmp_path / "actual" / "same-suffix"
    actual.mkdir(parents=True)
    redirected = tmp_path / "redirected"
    redirected.symlink_to(actual.parent, target_is_directory=True)
    signed = redirected / "same-suffix"
    assert _operational_namespace_matches(signed, str(signed)) is False
    assert _operational_namespace_matches(actual, str(signed)) is False


def test_operational_consumption_refuses_relocated_reservation_and_changed_attempt(tmp_path):
    original = tmp_path / "original" / "same-suffix"
    original.mkdir(parents=True)
    command = ["python", "-c", "pass"]
    operational = {
        "reservation_id": "reservation-relocation", "workload_sha256": "4" * 64,
        "release_sha256": "5" * 64, "execution_command": command,
        "configuration_sha256": "6" * 64, "execution_identity_sha256": "7" * 64,
        "build_authority_sha256": "8" * 64, "runtime_representation_identity_sha256": "9" * 64,
        "evidence_namespace": str(original),
    }
    PilotAttemptRunner._reserve(original / "attempt-original.json", {
        "schema_id": "vip07.pilot-attempt.v1", "attempt_id": "attempt-original",
        "input_sha256": operational["workload_sha256"], "config_sha256": operational["configuration_sha256"],
        "command_sha256": hashlib.sha256(json.dumps(command, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest(),
        "status": "RUNNING", "evidence_root_sha256": hashlib.sha256(os.fsencode(str(original.resolve()))).hexdigest(),
        "operational_reservation": operational,
    })
    snapshot = {**operational, "attempt_id": "attempt-original"}
    relocated = tmp_path / "relocated" / "same-suffix"
    relocated.mkdir(parents=True)
    (relocated / "attempt-original.json").write_bytes((original / "attempt-original.json").read_bytes())
    with pytest.raises(PilotAttemptError, match="INVALID_RESERVATION_DIRECTORY"):
        consume_operational_reservation(snapshot, reservation_dir=relocated)
    assert consume_operational_reservation(snapshot, reservation_dir=original) is True
    assert consume_operational_reservation(snapshot, reservation_dir=original) is False
    changed_attempt = {**snapshot, "attempt_id": "attempt-changed"}
    with pytest.raises(PilotAttemptError, match="OPERATIONAL_RESERVATION_NOT_FOUND"):
        consume_operational_reservation(changed_attempt, reservation_dir=original)


@pytest.mark.parametrize("mutation", ["command", "configuration", "workload", "namespace"])
def test_operational_runner_rejects_execution_substitution_before_spawn(tmp_path, mutation):
    command = [sys.executable, "-c", "print('child-ran')"]
    root = tmp_path / "r242-evidence"
    root.mkdir()
    operational = {
        "reservation_id": "reservation-r242", "workload_sha256": "4" * 64,
        "release_sha256": "5" * 64, "execution_command": command,
        "configuration_sha256": "6" * 64, "execution_identity_sha256": "7" * 64,
        "build_authority_sha256": "8" * 64, "runtime_representation_identity_sha256": "9" * 64,
        "evidence_namespace": str(root),
    }
    actual_command = list(command)
    config = operational["configuration_sha256"]
    workload = operational["workload_sha256"]
    actual_root = root
    if mutation == "command":
        actual_command[-1] = "print('substituted')"
    elif mutation == "configuration":
        config = "a" * 64
    elif mutation == "workload":
        workload = "b" * 64
    elif mutation == "namespace":
        actual_root = tmp_path / "moved-evidence"
        actual_root.mkdir()
    with pytest.raises(PilotAttemptError, match="INVALID_OPERATIONAL_RESERVATION"):
        PilotAttemptRunner(actual_root).run(
            attempt_id="attempt-r242", command=actual_command,
            input_sha256=workload, config_sha256=config, policy_sha256="c" * 64,
            timeout_seconds=5, operational_reservation=operational,
        )
    assert not (actual_root / "attempt-r242.json").exists()


def test_operational_runner_supervises_exact_signed_child_command(tmp_path):
    root = tmp_path / "r242-evidence"
    root.mkdir()
    snapshot_path = tmp_path / "verified-projection.json"
    constructor_path = tmp_path / "fake-constructor-observed"
    operational = {
        "reservation_id": "reservation-r242", "workload_sha256": "4" * 64,
        "release_sha256": "5" * 64, "execution_command": [],
        "configuration_sha256": "6" * 64, "execution_identity_sha256": "7" * 64,
        "build_authority_sha256": "8" * 64, "runtime_representation_identity_sha256": "9" * 64,
        "evidence_namespace": str(root),
    }
    snapshot = {**operational, "attempt_id": "attempt-r242"}
    snapshot_path.write_text(json.dumps(snapshot, sort_keys=True, separators=(",", ":")))
    child = (
        "import hashlib,json,sys; from pathlib import Path; "
        "from vip_fvs.pilot_execution import consume_operational_reservation; "
        "root=Path(sys.argv[1]); s=json.loads(Path(sys.argv[2]).read_text()); "
        "assert consume_operational_reservation(s,reservation_dir=root) is True; "
        "marker=root/('operational-'+hashlib.sha256(s['reservation_id'].encode()).hexdigest()+'.consumed.json'); "
        "assert marker.is_file(); Path(sys.argv[3]).write_text('constructed-after-consumption'); "
        "print('bounded-child-consumed-before-constructor')"
    )
    command = [sys.executable, "-c", child, str(root), str(snapshot_path), str(constructor_path)]
    operational["execution_command"] = command
    result = PilotAttemptRunner(root).run(
        attempt_id="attempt-r242", command=command, input_sha256=operational["workload_sha256"],
        config_sha256=operational["configuration_sha256"], policy_sha256="c" * 64,
        timeout_seconds=5, operational_reservation=operational,
    )
    assert result.status == "SUCCEEDED"
    assert result.stdout.strip() == b"bounded-child-consumed-before-constructor"
    assert constructor_path.read_text() == "constructed-after-consumption"
    consumed_markers = list(root.glob("operational-*.consumed.json"))
    assert len(consumed_markers) == 1
    reservation = json.loads(result.reservation_path.read_text())
    assert reservation["command_sha256"] == hashlib.sha256(json.dumps(
        command, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
