"""Lane G5 regression coverage for two Gate-0 preflight defects.

DEFECT 1 - ``SandboxAttestation.matches`` built ``{key: expected[key] for key in
self.to_dict()}``, so a *partial* ``expected`` mapping raised an uncaught
``KeyError`` instead of the module's named ``SANDBOX_ATTESTATION`` refusal. The
call on the ``sandbox_expected`` path sits outside the surrounding ``try``, so
the ``KeyError`` escaped ``preflight`` entirely.

DEFECT 2 - ``gate0.cli._preflight_binding`` compared only 7 of the 13
attestation fields and never cross-checked the host-observed binary identity, so
an attestation could claim a sandbox while its ``bwrap_digest`` /
``interpreter_digest`` were all zeros (or its version marker was
``NOT_OBSERVED``) and the CLI still persisted it into ``run_manifest.json``.

The frozen byte-for-byte sibling tests
(``test_cli_repeatability.py::test_cli_preflight_binds_attestation_and_four_child_sentinels``,
``test_preflight_egress.py``) pin the synthetic transport path; the tests here
prove that path is preserved exactly while the real-observation path fails
closed with a named, machine-readable refusal.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from gate0.launcher_attestation import encode_attestation
from gate0.policy import PolicyDecision
from gate0.stages.preflight import SandboxAttestation, preflight

ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = ROOT / "config/gate0/default.json"
DIGEST = "a" * 64
NOW = "2026-09-12T12:00:00Z"
FROZEN_SYNTHETIC_ARGV_DIGEST = "5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e"
BINARY_IDENTITY_REASON = "SANDBOX_BINARY_IDENTITY"
BINARY_IDENTITY_NOT_OBSERVED_REASON = "SANDBOX_BINARY_IDENTITY_NOT_OBSERVED"


# --------------------------------------------------------------------------
# shared helpers
# --------------------------------------------------------------------------

def _decision(purpose: str, artifacts: tuple[str, ...]) -> PolicyDecision:
    return PolicyDecision("policy_" + purpose.lower(), ("rev_1",), purpose,
        "PUBLIC", artifacts, "local_only", "DERIVED_REPLAYABLE",
        "2026-09-13T00:00:00Z", None, DIGEST, "ALLOW", True)


def _allowed_processing() -> PolicyDecision:
    return _decision("PROCESS", ("window_sample_manifest",))


def _discovery() -> PolicyDecision:
    return _decision("DISCOVER", ("source_manifest", "discovery_authorization"))


def _sandbox_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["sandbox"]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _python_version_marker() -> str:
    completed = subprocess.run([sys.executable, "--version"], text=True, capture_output=True)
    return completed.stdout.strip().removeprefix("Python ")


def _real_attestation(*, bwrap_path: Path, bwrap_version: str, bwrap_digest: str,
                      interpreter_path: Path, interpreter_version: str,
                      interpreter_digest: str) -> SandboxAttestation:
    config = _sandbox_config()
    return SandboxAttestation(
        str(bwrap_path), bwrap_version, bwrap_digest,
        str(interpreter_path), interpreter_version, interpreter_digest,
        tuple(config["read_only_mounts"]), tuple(config["writable_mounts"]),
        bool(config["clearenv"]), bool(config["net_unshared"]),
        bool(config["child_network_sentinel"]), config["argv_digest"],
        config["mount_policy_digest"])


def _fake_binary(tmp_path: Path, version_line: str) -> Path:
    path = tmp_path / "fake-binary"
    path.write_text(f'#!/bin/sh\necho "{version_line}"\n', encoding="utf-8")
    path.chmod(0o755)
    return path


def _named_binary(tmp_path: Path, name: str, version_line: str) -> Path:
    """A distinct real executable whose ``--version`` output this test controls."""
    path = tmp_path / name
    path.write_text(f'#!/bin/sh\necho "{version_line}"\n', encoding="utf-8")
    path.chmod(0o755)
    return path


def _temp_config(tmp_path: Path, overrides: dict) -> Path:
    """A config derived from the real one, as the CLI's ``--config`` accepts.

    Only ``sandbox`` is overridden, so policy/mount/argv contracts stay those of
    the shipped config and only the declared binary paths change.
    """
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    config["sandbox"] = {**config["sandbox"], **overrides}
    target = tmp_path / "config-checkable-binaries.json"
    target.write_text(json.dumps(config), encoding="utf-8")
    return target


def _attestation_from_sandbox(sandbox: dict, **overrides) -> SandboxAttestation:
    fields = {
        "bwrap_path": sandbox["bwrap_path"], "bwrap_version": sandbox["bwrap_version"],
        "bwrap_digest": sandbox["bwrap_digest"],
        "interpreter_path": sandbox["interpreter_path"],
        "interpreter_version": sandbox["interpreter_version"],
        "interpreter_digest": sandbox["interpreter_digest"],
        "read_only_mounts": tuple(sandbox["read_only_mounts"]),
        "writable_mounts": tuple(sandbox["writable_mounts"]),
        "clearenv": bool(sandbox["clearenv"]), "net_unshared": bool(sandbox["net_unshared"]),
        "child_network_sentinel": bool(sandbox["child_network_sentinel"]),
        "argv_digest": sandbox["argv_digest"],
        "mount_policy_digest": sandbox["mount_policy_digest"],
    }
    fields.update(overrides)
    return SandboxAttestation(**fields)


def _preflight_run(tmp_path: Path, attestation: SandboxAttestation,
                   config_path: Path | str = "config/gate0/default.json") -> tuple[subprocess.CompletedProcess, Path]:
    run = tmp_path / "run-1"
    run.mkdir()
    transition = {"transition_id": "transition-label", "run_id": "run-1",
                  "attempt_id": "attempt-label", "stage": "label",
                  "from_status": "RUNNING", "to_status": "SUCCEEDED"}
    manifest = {"run_id": "run-1", "stage_transitions": [transition],
                "policy_decision_ids": ["policy_process"]}
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    ledger = {"schema_version": "gate0.runtime_and_failure_ledger.v1", "events": []}
    (run / "runtime_and_failure_ledger.json").write_text(json.dumps(ledger), encoding="utf-8")
    env = {**os.environ,
           "GATE0_SANDBOX_ATTESTATION_JSON": encode_attestation(attestation),
           "GATE0_CHILD_NETWORK_SENTINEL": "1"}
    result = subprocess.run(
        [sys.executable, "-m", "gate0.cli", "preflight", "--run", str(run),
         "--config", str(config_path), "--input-root", str(tmp_path),
         "--output-root", str(tmp_path), "--run-id", "run-1"],
        cwd=ROOT, text=True, capture_output=True, env=env)
    return result, run


def _manifest(run: Path) -> dict:
    return json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))


def _ledger(run: Path) -> dict:
    return json.loads((run / "runtime_and_failure_ledger.json").read_text(encoding="utf-8"))


# --------------------------------------------------------------------------
# DEFECT 1 - named refusal instead of an uncaught KeyError
# --------------------------------------------------------------------------

def test_matches_rejects_partial_expected_mapping_with_named_error():
    sandbox = SandboxAttestation.synthetic(DIGEST)
    with pytest.raises(ValueError, match="SANDBOX_ATTESTATION"):
        sandbox.matches({"bwrap_path": sandbox.bwrap_path})


def test_matches_rejects_non_mapping_expected_with_named_error():
    sandbox = SandboxAttestation.synthetic(DIGEST)
    with pytest.raises(ValueError, match="SANDBOX_ATTESTATION"):
        sandbox.matches(None)  # type: ignore[arg-type]


def test_matches_accepts_full_field_set_and_still_detects_drift():
    sandbox = SandboxAttestation.synthetic(DIGEST)
    assert sandbox.matches(sandbox.to_dict()) is True
    assert sandbox.matches({**sandbox.to_dict(), "net_unshared": False}) is False
    # The frozen sibling test uses this `to_dict() | {...}` shape; the union
    # keeps exactly the 13 contract fields, so it must remain accepted.
    updated = sandbox.to_dict() | {"argv_digest": DIGEST, "mount_policy_digest": DIGEST}
    assert SandboxAttestation.from_mapping(updated).matches(updated) is True


def test_preflight_partial_sandbox_expected_is_named_refusal_not_keyerror():
    sandbox = SandboxAttestation.synthetic(DIGEST)
    result = preflight(revision_id="rev_1", discovery_decision=_discovery(),
                       processing_decision=_allowed_processing(),
                       expected_egress_manifest_digest=DIGEST, sandbox=sandbox,
                       sandbox_expected={"bwrap_path": sandbox.bwrap_path})
    assert result.exit_code == 20
    assert result.preflight_status == "BLOCKED_PREREQUISITE"
    assert result.failure_refs == ("SANDBOX_ATTESTATION",)


def test_preflight_full_sandbox_expected_keeps_previous_success():
    sandbox = SandboxAttestation.synthetic(DIGEST)
    result = preflight(revision_id="rev_1", discovery_decision=_discovery(),
                       processing_decision=_allowed_processing(),
                       expected_egress_manifest_digest=DIGEST, sandbox=sandbox,
                       sandbox_expected=sandbox.to_dict())
    assert result.exit_code == 0
    assert result.sandbox_attestation == sandbox


# --------------------------------------------------------------------------
# DEFECT 2 - host-observed binary identity cross-verification in the CLI
# --------------------------------------------------------------------------

def test_cli_refuses_real_observed_attestation_with_mismatched_binary_digest(tmp_path):
    fake = _fake_binary(tmp_path, "Python 9.9.9")
    interpreter = Path(sys.executable)
    attestation = _real_attestation(
        bwrap_path=fake, bwrap_version="9.9.9", bwrap_digest="0" * 64,
        interpreter_path=interpreter, interpreter_version=_python_version_marker(),
        interpreter_digest=_sha256(interpreter))
    result, run = _preflight_run(tmp_path, attestation)
    assert result.returncode == 20, result.stderr
    projection = json.loads(result.stdout)
    assert projection["status"] == "BLOCKED_PREREQUISITE"
    assert projection["reason"] == BINARY_IDENTITY_REASON
    assert "sandbox" not in _manifest(run)
    assert _ledger(run)["events"] == []


def test_cli_refuses_real_observed_attestation_with_mismatched_binary_version(tmp_path):
    fake = _fake_binary(tmp_path, "Python 9.9.9")
    interpreter = Path(sys.executable)
    attestation = _real_attestation(
        bwrap_path=fake, bwrap_version="8.8.8", bwrap_digest=_sha256(fake),
        interpreter_path=interpreter, interpreter_version=_python_version_marker(),
        interpreter_digest=_sha256(interpreter))
    result, run = _preflight_run(tmp_path, attestation)
    assert result.returncode == 20, result.stderr
    projection = json.loads(result.stdout)
    assert projection["status"] == "BLOCKED_PREREQUISITE"
    assert projection["reason"] == BINARY_IDENTITY_REASON
    assert "sandbox" not in _manifest(run)


def test_cli_refuses_real_observed_attestation_when_declared_binary_is_absent(tmp_path):
    missing = tmp_path / "missing-bwrap"
    interpreter = Path(sys.executable)
    attestation = _real_attestation(
        bwrap_path=missing, bwrap_version="9.9.9", bwrap_digest="0" * 64,
        interpreter_path=interpreter, interpreter_version=_python_version_marker(),
        interpreter_digest=_sha256(interpreter))
    result, run = _preflight_run(tmp_path, attestation)
    assert result.returncode == 20, result.stderr
    projection = json.loads(result.stdout)
    assert projection["status"] == "BLOCKED_PREREQUISITE"
    assert projection["reason"] == BINARY_IDENTITY_REASON
    assert "sandbox" not in _manifest(run)


def test_cli_refuses_never_observed_binary_identity_marker(tmp_path):
    interpreter = Path(sys.executable)
    attestation = _real_attestation(
        bwrap_path=interpreter, bwrap_version="NOT_OBSERVED", bwrap_digest="0" * 64,
        interpreter_path=interpreter, interpreter_version=_python_version_marker(),
        interpreter_digest=_sha256(interpreter))
    result, run = _preflight_run(tmp_path, attestation)
    assert result.returncode == 20, result.stderr
    projection = json.loads(result.stdout)
    assert projection["status"] == "BLOCKED_PREREQUISITE"
    assert projection["reason"] == BINARY_IDENTITY_NOT_OBSERVED_REASON
    assert "sandbox" not in _manifest(run)
    assert _ledger(run)["events"] == []


def test_cli_accepts_real_observed_attestation_matching_on_disk_binary(tmp_path):
    fake = _fake_binary(tmp_path, "Python 9.9.9")
    interpreter = Path(sys.executable)
    attestation = _real_attestation(
        bwrap_path=fake, bwrap_version="9.9.9", bwrap_digest=_sha256(fake),
        interpreter_path=interpreter, interpreter_version=_python_version_marker(),
        interpreter_digest=_sha256(interpreter))
    result, run = _preflight_run(tmp_path, attestation)
    assert result.returncode == 20, result.stderr
    assert json.loads(result.stdout)["status"] == "NOT_OBSERVED"
    manifest = _manifest(run)
    assert manifest["sandbox"]["bwrap_digest"] == _sha256(fake)
    assert manifest["sandbox"]["bwrap_version"] == "9.9.9"
    assert manifest["sandbox"]["interpreter_digest"] == _sha256(interpreter)
    ledger = _ledger(run)
    assert len(ledger["events"]) == 4
    assert {event["protocol"] for event in ledger["events"]} == {"DNS", "HTTP_PROXY", "PROVIDER", "LOOPBACK"}


def test_cli_synthetic_attestation_keeps_frozen_exit_code_and_status(tmp_path):
    attestation = SandboxAttestation.synthetic("0" * 64)
    result, run = _preflight_run(tmp_path, attestation)
    assert result.returncode == 20, result.stderr
    assert json.loads(result.stdout)["status"] == "NOT_OBSERVED"
    manifest = _manifest(run)
    assert manifest["sandbox"]["argv_digest"] == FROZEN_SYNTHETIC_ARGV_DIGEST
    ledger = _ledger(run)
    assert len(ledger["events"]) == 4
    assert {event["protocol"] for event in ledger["events"]} == {"DNS", "HTTP_PROXY", "PROVIDER", "LOOPBACK"}


# --------------------------------------------------------------------------
# SECURITY PROPERTY - the config path binds whenever it is checkable
# --------------------------------------------------------------------------

def test_cli_refuses_a_different_existing_binary_when_the_config_path_is_checkable(tmp_path):
    """A different, EXISTING binary may never stand in for a checkable config path.

    The shipped config declares ``/usr/bin/bwrap`` / ``/usr/bin/python3.11``,
    neither of which exists on this host, so the substituted-binary case is
    reconstructed against a temp config derived from the real one whose declared
    paths DO exist. The substitute is a real, executable, self-consistent binary
    (so nothing but the config path binding can refuse it), which is exactly the
    load-bearing defect that must stay closed.
    """
    configured_bwrap = _named_binary(tmp_path, "configured-bwrap", "configured 1.1.1")
    configured_interpreter = _named_binary(tmp_path, "configured-interpreter", "configured 2.2.2")
    config_path = _temp_config(tmp_path, {
        "bwrap_path": str(configured_bwrap), "bwrap_version": "configured 1.1.1",
        "bwrap_digest": _sha256(configured_bwrap),
        "interpreter_path": str(configured_interpreter),
        "interpreter_version": "configured 2.2.2",
        "interpreter_digest": _sha256(configured_interpreter)})
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    substitute = _named_binary(tmp_path, "substituted-bwrap", "substituted 9.9.9")
    attestation = _attestation_from_sandbox(
        sandbox, bwrap_path=str(substitute), bwrap_version="substituted 9.9.9",
        bwrap_digest=_sha256(substitute))
    result, run = _preflight_run(tmp_path, attestation, config_path)
    assert result.returncode == 20, result.stderr
    projection = json.loads(result.stdout)
    assert projection["status"] == "BLOCKED_PREREQUISITE"
    assert projection["reason"] == "SANDBOX_BINARY_PATH"
    assert "sandbox" not in _manifest(run)
    assert _ledger(run)["events"] == []


def test_cli_skips_path_binding_only_when_the_config_path_is_absent(tmp_path):
    """The conditionality that lets a hermetic binary stand in for an absent one.

    When the config's own declared path does not exist on this host the path
    cannot bind, so a genuinely re-observed substitute is accepted; the same
    substitute is refused by the test above as soon as the config path is
    checkable. Path binding is therefore skipped, never weakened.
    """
    absent = tmp_path / "configured-but-absent-bwrap"
    configured_interpreter = _named_binary(tmp_path, "configured-interpreter", "configured 2.2.2")
    config_path = _temp_config(tmp_path, {
        "bwrap_path": str(absent), "bwrap_version": "NOT_OBSERVED", "bwrap_digest": "0" * 64,
        "interpreter_path": str(configured_interpreter),
        "interpreter_version": "configured 2.2.2",
        "interpreter_digest": _sha256(configured_interpreter)})
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    observed = _named_binary(tmp_path, "observed-bwrap", "observed 3.3.3")
    attestation = _attestation_from_sandbox(
        sandbox, bwrap_path=str(observed), bwrap_version="observed 3.3.3",
        bwrap_digest=_sha256(observed))
    result, run = _preflight_run(tmp_path, attestation, config_path)
    assert result.returncode == 20, result.stderr
    assert json.loads(result.stdout)["status"] == "NOT_OBSERVED"
    manifest = _manifest(run)
    assert manifest["sandbox"]["bwrap_path"] == str(observed)
    assert manifest["sandbox"]["bwrap_digest"] == _sha256(observed)
    assert manifest["sandbox"]["bwrap_version"] == "observed 3.3.3"
    assert len(_ledger(run)["events"]) == 4


# --------------------------------------------------------------------------
# NEVER-OBSERVED IDENTITY - must keep firing, whatever the config path is
# --------------------------------------------------------------------------

def test_unobserved_identity_claim_fires_for_empty_and_all_zero_digests():
    """The never-observed guard must cover BOTH placeholder digest spellings."""
    from gate0.launcher_attestation import unobserved_identity_claim
    interpreter = Path(sys.executable)
    for digest in ("", "0" * 64):
        attestation = _real_attestation(
            bwrap_path=interpreter, bwrap_version="NOT_OBSERVED", bwrap_digest=digest,
            interpreter_path=interpreter, interpreter_version=_python_version_marker(),
            interpreter_digest=_sha256(interpreter))
        assert unobserved_identity_claim(attestation) is True


def test_cli_refuses_never_observed_marker_with_an_empty_digest(tmp_path):
    interpreter = Path(sys.executable)
    attestation = _real_attestation(
        bwrap_path=interpreter, bwrap_version="NOT_OBSERVED", bwrap_digest="",
        interpreter_path=interpreter, interpreter_version=_python_version_marker(),
        interpreter_digest=_sha256(interpreter))
    result, run = _preflight_run(tmp_path, attestation)
    assert result.returncode == 20, result.stderr
    projection = json.loads(result.stdout)
    assert projection["status"] == "BLOCKED_PREREQUISITE"
    assert projection["reason"] == BINARY_IDENTITY_NOT_OBSERVED_REASON
    assert "sandbox" not in _manifest(run)
    assert _ledger(run)["events"] == []
