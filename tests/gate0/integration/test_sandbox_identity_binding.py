"""Lane R1 regression coverage: DEFECT 2 (identity binding) and DEFECT 3 (zero-digest fail-open).

DEFECT 2 - ``gate0.cli._binary_identity_refusal`` treated the string
``synthetic`` in EITHER version marker as a reason to skip host re-observation of
BOTH binaries, and never compared ``bwrap_path`` / ``interpreter_path`` against
``config.sandbox``. Two consequences were reproduced end to end:

  (a) ``bwrap_version='synthetic'`` + ``interpreter_version='NOT_OBSERVED'`` with
      all-zero digests was ACCEPTED and persisted into ``run_manifest.json``;
  (b) an attestation naming a different binary as the bwrap was accepted and
      persisted while the config declared another path.

DEFECT 3 - ``gate0.stages.preflight.preflight`` returned SUCCEEDED/exit 0 for a
config-shaped attestation whose ``bwrap_version='NOT_OBSERVED'`` with 64-zero
digests.

The frozen sibling tests (``test_cli_repeatability.py``,
``test_preflight_egress.py``, ``test_preflight_attestation_equality.py``) pin the
local/synthetic transport; these tests prove the per-binary binding and the
fail-closed path while keeping that synthetic path exactly as it was.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from gate0.launcher_attestation import encode_attestation
from gate0.policy import PolicyDecision
from gate0.stages.preflight import SandboxAttestation, probe_binary_identity, preflight

ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = ROOT / "config/gate0/default.json"
DIGEST = "a" * 64
ZERO = "0" * 64
FROZEN_SYNTHETIC_ARGV_DIGEST = "5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e"
PATH_REFUSAL = "SANDBOX_BINARY_PATH"
IDENTITY_REFUSAL = "SANDBOX_BINARY_IDENTITY"
NOT_OBSERVED_REFUSAL = "SANDBOX_BINARY_IDENTITY_NOT_OBSERVED"
MIXED_REFUSAL = "SANDBOX_BINARY_IDENTITY_MIXED"


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def _shipped_sandbox() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["sandbox"]


def _write_config(sandbox: dict, tmp_path: Path, name: str = "default.json") -> Path:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    config["sandbox"] = sandbox
    target = tmp_path / name
    target.write_text(json.dumps(config), encoding="utf-8")
    return target


def _sandbox_from_paths(bwrap: Path, interpreter: Path, *, bwrap_synthetic: bool = False,
                        interpreter_observed: bool = True, **overrides) -> dict:
    """A config whose declared identity is whatever this host really observes."""
    sandbox = _shipped_sandbox()
    bwrap_version, bwrap_digest = probe_binary_identity(bwrap)
    interpreter_version, interpreter_digest = probe_binary_identity(interpreter)
    sandbox.update({
        "bwrap_path": str(bwrap), "bwrap_version": "synthetic" if bwrap_synthetic else bwrap_version,
        "bwrap_digest": ZERO if bwrap_synthetic else bwrap_digest,
        "interpreter_path": str(interpreter),
        "interpreter_version": interpreter_version if interpreter_observed else "NOT_OBSERVED",
        "interpreter_digest": interpreter_digest if interpreter_observed else ZERO,
    })
    sandbox.update(overrides)
    return sandbox


def _script(path: Path) -> Path:
    """A real executable whose ``--version`` output this test fully controls."""
    path.write_text("#!/bin/sh\necho probe-version\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def _decision(purpose: str, artifacts: tuple[str, ...]) -> PolicyDecision:
    return PolicyDecision("policy_" + purpose.lower(), ("rev_1",), purpose,
        "PUBLIC", artifacts, "local_only", "DERIVED_REPLAYABLE",
        "2026-09-13T00:00:00Z", None, DIGEST, "ALLOW", True)


def _attestation(sandbox: dict, **overrides) -> SandboxAttestation:
    fields = {
        "bwrap_path": sandbox["bwrap_path"], "bwrap_version": sandbox["bwrap_version"],
        "bwrap_digest": sandbox["bwrap_digest"], "interpreter_path": sandbox["interpreter_path"],
        "interpreter_version": sandbox["interpreter_version"],
        "interpreter_digest": sandbox["interpreter_digest"],
        "read_only_mounts": tuple(sandbox["read_only_mounts"]),
        "writable_mounts": tuple(sandbox["writable_mounts"]),
        "clearenv": bool(sandbox["clearenv"]), "net_unshared": bool(sandbox["net_unshared"]),
        "child_network_sentinel": bool(sandbox["child_network_sentinel"]),
        "argv_digest": sandbox["argv_digest"], "mount_policy_digest": sandbox["mount_policy_digest"],
    }
    fields.update(overrides)
    return SandboxAttestation(**fields)


def _preflight_run(tmp_path: Path, attestation: SandboxAttestation, config_path: Path = CONFIG_PATH):
    run = tmp_path / "run-1"
    run.mkdir()
    transition = {"transition_id": "transition-label", "run_id": "run-1",
                  "attempt_id": "attempt-label", "stage": "label",
                  "from_status": "RUNNING", "to_status": "SUCCEEDED"}
    (run / "run_manifest.json").write_text(json.dumps(
        {"run_id": "run-1", "stage_transitions": [transition], "policy_decision_ids": ["policy_process"]}))
    (run / "runtime_and_failure_ledger.json").write_text(json.dumps(
        {"schema_version": "gate0.runtime_and_failure_ledger.v1", "events": []}))
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"),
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


def _assert_refused(result, run: Path, reason: str) -> None:
    assert result.returncode == 20, result.stderr
    projection = json.loads(result.stdout)
    assert projection["status"] == "BLOCKED_PREREQUISITE"
    assert projection["reason"] == reason
    assert "sandbox" not in _manifest(run)
    assert _ledger(run)["events"] == []


# --------------------------------------------------------------------------
# DEFECT 2a - the synthetic skip must be scoped PER BINARY
# --------------------------------------------------------------------------

def test_frozen_synthetic_attestation_is_still_accepted_and_persisted(tmp_path: Path):
    """FROZEN constraint: ``SandboxAttestation.synthetic`` -> NOT_OBSERVED + 4 sentinels."""
    result, run = _preflight_run(tmp_path, SandboxAttestation.synthetic(ZERO))
    assert result.returncode == 20, result.stderr
    assert json.loads(result.stdout)["status"] == "NOT_OBSERVED"
    manifest = _manifest(run)
    assert manifest["sandbox"]["argv_digest"] == FROZEN_SYNTHETIC_ARGV_DIGEST
    assert manifest["sandbox"]["bwrap_version"] == "synthetic"
    assert manifest["sandbox"]["interpreter_version"] == "3.11.9"
    ledger = _ledger(run)
    assert len(ledger["events"]) == 4
    assert {event["protocol"] for event in ledger["events"]} == {"DNS", "HTTP_PROXY", "PROVIDER", "LOOPBACK"}


def test_mixed_synthetic_and_unobserved_zero_digest_on_shipped_config_is_refused(tmp_path: Path):
    """DEFECT 2a reproduction against the shipped config: was accepted + persisted."""
    attestation = _attestation(_shipped_sandbox(), bwrap_version="synthetic", bwrap_digest=ZERO,
                               interpreter_version="NOT_OBSERVED", interpreter_digest=ZERO)
    result, run = _preflight_run(tmp_path, attestation)
    _assert_refused(result, run, PATH_REFUSAL)


def test_mixed_synthetic_and_not_observed_zero_digest_is_refused_and_persists_nothing(tmp_path: Path):
    """DEFECT 2a with the config itself declaring a never-observed interpreter."""
    bwrap = _script(tmp_path / "synthetic-bwrap")
    config_path = _write_config(_sandbox_from_paths(bwrap, bwrap, bwrap_synthetic=True,
                                                    interpreter_observed=False), tmp_path)
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    result, run = _preflight_run(tmp_path, _attestation(sandbox), config_path)
    _assert_refused(result, run, NOT_OBSERVED_REFUSAL)


def test_synthetic_bwrap_with_a_substituted_interpreter_is_refused(tmp_path: Path):
    other = _script(tmp_path / "other-interpreter")
    real_version, real_digest = probe_binary_identity(Path(sys.executable))
    sandbox = _sandbox_from_paths(other, other, bwrap_synthetic=True)
    config_path = _write_config(sandbox, tmp_path)
    # The bwrap side carries the synthetic marker; the interpreter side claims a
    # real observation of a binary the config never declared.
    attestation = _attestation(sandbox, interpreter_path=str(other),
                               interpreter_version=real_version, interpreter_digest=real_digest)
    result, run = _preflight_run(tmp_path, attestation, config_path)
    _assert_refused(result, run, PATH_REFUSAL)


def test_both_declared_not_observed_is_refused_as_never_observed(tmp_path: Path):
    bwrap = _script(tmp_path / "never-observed-bwrap")
    sandbox = _sandbox_from_paths(bwrap, bwrap, interpreter_observed=False)
    sandbox.update({"bwrap_version": sandbox["interpreter_version"], "bwrap_digest": ZERO})
    config_path = _write_config(sandbox, tmp_path)
    result, run = _preflight_run(tmp_path, _attestation(sandbox), config_path)
    _assert_refused(result, run, NOT_OBSERVED_REFUSAL)


# --------------------------------------------------------------------------
# DEFECT 2b - the declared paths must be bound to config.sandbox
# --------------------------------------------------------------------------

def test_declared_bwrap_path_must_equal_the_config_value(tmp_path: Path):
    """DEFECT 2b reproduction: an all-synthetic claim for a DIFFERENT bwrap path."""
    distinct = tmp_path / "different-would-be-bwrap"
    distinct.write_text("original\n", encoding="utf-8")
    attestation = _attestation(_shipped_sandbox(), bwrap_path=str(distinct),
                               bwrap_version="synthetic", bwrap_digest=ZERO)
    result, run = _preflight_run(tmp_path, attestation)
    _assert_refused(result, run, PATH_REFUSAL)


def test_declared_interpreter_path_must_equal_the_config_value(tmp_path: Path):
    distinct = tmp_path / "different-would-be-interpreter"
    distinct.write_text("original\n", encoding="utf-8")
    attestation = _attestation(_shipped_sandbox(), interpreter_path=str(distinct),
                               interpreter_digest="f" * 64)
    result, run = _preflight_run(tmp_path, attestation)
    _assert_refused(result, run, PATH_REFUSAL)


def test_real_declared_bwrap_path_must_equal_the_config_value(tmp_path: Path):
    """A REAL declaration may not substitute a path the config never declared."""
    bwrap = _script(tmp_path / "declared-bwrap")
    interpreter = Path(sys.executable)
    config_path = _write_config(_sandbox_from_paths(bwrap, interpreter), tmp_path)
    distinct = _script(tmp_path / "substituted-bwrap")
    version, digest = probe_binary_identity(distinct)
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    attestation = _attestation(sandbox, bwrap_path=str(distinct), bwrap_version=version,
                               bwrap_digest=digest)
    result, run = _preflight_run(tmp_path, attestation, config_path)
    _assert_refused(result, run, PATH_REFUSAL)


def test_declared_identity_must_equal_the_config_identity(tmp_path: Path):
    """Declared version/digest are bound to config before any host probe."""
    bwrap = _script(tmp_path / "declared-bwrap")
    interpreter = Path(sys.executable)
    config_path = _write_config(_sandbox_from_paths(bwrap, interpreter), tmp_path)
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    result, run = _preflight_run(tmp_path, _attestation(sandbox, bwrap_digest="f" * 64), config_path)
    _assert_refused(result, run, PATH_REFUSAL)


def test_declared_real_binary_is_re_observed_and_matching_identity_is_accepted(tmp_path: Path):
    bwrap = _script(tmp_path / "declared-bwrap")
    interpreter = Path(sys.executable)
    config_path = _write_config(_sandbox_from_paths(bwrap, interpreter), tmp_path)
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    result, run = _preflight_run(tmp_path, _attestation(sandbox), config_path)
    assert result.returncode == 20, result.stderr
    assert json.loads(result.stdout)["status"] == "NOT_OBSERVED"
    manifest = _manifest(run)
    assert manifest["sandbox"]["bwrap_path"] == str(bwrap)
    assert manifest["sandbox"]["bwrap_version"] == "probe-version"
    assert manifest["sandbox"]["bwrap_digest"] == hashlib.sha256(bwrap.read_bytes()).hexdigest()
    assert manifest["sandbox"]["interpreter_digest"] == hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest()
    assert len(_ledger(run)["events"]) == 4


def test_re_observation_of_a_declared_real_binary_mismatch_is_refused(tmp_path: Path):
    """The declaration matches config; the binary changed after that observation."""
    bwrap = _script(tmp_path / "declared-bwrap")
    interpreter = Path(sys.executable)
    config_path = _write_config(_sandbox_from_paths(bwrap, interpreter), tmp_path)
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    bwrap.write_text("#!/bin/sh\necho probe-version\n# changed after observation\n", encoding="utf-8")
    bwrap.chmod(0o755)
    result, run = _preflight_run(tmp_path, _attestation(sandbox), config_path)
    _assert_refused(result, run, IDENTITY_REFUSAL)


def test_declared_real_binary_absent_from_the_host_is_refused(tmp_path: Path):
    absent = tmp_path / "absent-bwrap"
    interpreter = Path(sys.executable)
    config_path = _write_config(_sandbox_from_paths(interpreter, interpreter), tmp_path)
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    sandbox.update({"bwrap_path": str(absent), "bwrap_version": "probe-version", "bwrap_digest": "e" * 64})
    config_path.write_text(json.dumps({"sandbox": sandbox}), encoding="utf-8")
    result, run = _preflight_run(tmp_path, _attestation(sandbox), config_path)
    _assert_refused(result, run, IDENTITY_REFUSAL)


# --------------------------------------------------------------------------
# DEFECT 3 - preflight() must fail closed on a never-observed zero-digest claim
# --------------------------------------------------------------------------

def _preflight_result(sandbox: SandboxAttestation, sandbox_expected: dict | None = None):
    return preflight(
        revision_id="rev_1",
        discovery_decision=_decision("DISCOVER", ("source_manifest", "discovery_authorization")),
        processing_decision=_decision("PROCESS", ("window_sample_manifest",)),
        expected_egress_manifest_digest=DIGEST, sandbox=sandbox, sandbox_expected=sandbox_expected)


def test_preflight_refuses_config_shaped_never_observed_zero_digest_claim():
    """DEFECT 3 reproduction: this returned SUCCEEDED / exit 0."""
    config = _shipped_sandbox()
    result = _preflight_result(_attestation(config), dict(config))
    assert result.failure_refs == ("SANDBOX_ATTESTATION",)
    assert result.exit_code == 20
    assert result.preflight_status == "BLOCKED_PREREQUISITE"


def test_preflight_refuses_declared_real_binary_that_was_never_observed():
    config = _shipped_sandbox()
    attestation = _attestation(config, bwrap_version="NOT_OBSERVED", bwrap_digest=ZERO)
    result = _preflight_result(attestation, dict(config))
    assert result.exit_code == 20
    assert result.preflight_status == "BLOCKED_PREREQUISITE"


def test_preflight_synthetic_attestation_matching_full_expectation_still_succeeds():
    """Preserves ``test_preflight_egress.py``: synthetic(DIGEST) vs a full to_dict()."""
    sandbox = SandboxAttestation.synthetic(DIGEST)
    result = _preflight_result(sandbox, sandbox.to_dict())
    assert result.exit_code == 0
    assert result.preflight_status == "SUCCEEDED"
    assert result.sandbox_attestation == sandbox


def test_preflight_unauthorized_synthetic_digest_claim_still_blocks():
    config = _shipped_sandbox()
    attestation = _attestation(config, bwrap_version="synthetic", interpreter_version="synthetic")
    result = _preflight_result(attestation, dict(config))
    assert result.exit_code == 20
    assert "SANDBOX_ATTESTATION" in result.failure_refs
