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
CONFIGURED_UNAVAILABLE_REFUSAL = "SANDBOX_CONFIGURED_BINARY_UNAVAILABLE"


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


def _python_marker(tmp_path: Path, name: str = "python-marker") -> Path:
    """A real executable whose observed version IS the frozen canonical enum value.

    V2-002 requires every ``--config`` consumed by preflight to be
    canonical-valid, and the config schema pins ``interpreter_version`` to the
    single enum member ``"3.11.9"``.  ``probe_binary_command_identity`` strips
    the ``Python `` prefix, so this witness reproduces that enum value exactly.
    """
    path = tmp_path / name
    path.write_text("#!/bin/sh\necho Python 3.11.9\n", encoding="utf-8")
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

def test_frozen_synthetic_attestation_is_now_refused_and_persists_nothing(tmp_path: Path):
    """V2-003 [SUPERSEDED TEST] ``SandboxAttestation.synthetic`` no longer persists.

    This test used to be
    ``test_frozen_synthetic_attestation_is_still_accepted_and_persisted`` and
    pinned ``SandboxAttestation.synthetic(ZERO)`` against the SHIPPED config to
    exit 20 / ``status = NOT_OBSERVED`` with a persisted ``manifest["sandbox"]``
    (bwrap_version ``synthetic``, interpreter_version ``3.11.9``) and four
    sentinel ledger events.

    That expectation encodes V2-003 verbatim: production persisted launcher
    identity for configured binaries that this host cannot observe.  Under the
    owner-approved design 8.2/8.3 the frozen rule is

        PRODUCTION_SANDBOX_IDENTITY_AUTHORITY
        = SCHEMA_VALIDATED_CONFIG + HOST_OBSERVATION_OF_CONFIGURED_BINARY

    so the synthetic transport marker is no longer authority on its own: the
    named prerequisite refusal wins and NOTHING is persisted.  The hermetic
    software behaviour this test used to demonstrate is now proved by the direct
    keyword-only probe-seam test below, which production never reaches.
    """
    shipped = _shipped_sandbox()
    configured = [Path(shipped["bwrap_path"]), Path(shipped["interpreter_path"])]
    assert not any(path.is_file() for path in configured), (
        "V2-003 premise: the shipped config's configured binaries are ABSENT on this host; "
        "their absence is the behaviour under test")
    # The frozen transport SHAPE is unchanged; only its authority is gone.
    assert SandboxAttestation.synthetic(ZERO).argv_digest == FROZEN_SYNTHETIC_ARGV_DIGEST

    result, run = _preflight_run(tmp_path, SandboxAttestation.synthetic(ZERO))

    _assert_refused(result, run, CONFIGURED_UNAVAILABLE_REFUSAL)


def test_direct_probe_seam_proves_hermetic_behaviour_without_weakening_production(tmp_path: Path):
    """The sanctioned hermetic affordance: a DIRECT helper call with the seam.

    Production acceptance is gone, but hermetic software behaviour stays provable
    by injecting the observation witness explicitly ``(design 8.3)``.  The seam is
    keyword-only, defaults to ``None``, and ``gate0.cli`` never passes it.
    """
    import inspect

    import gate0.cli as cli
    from gate0.launcher_attestation import attestation_identity_refusal

    absent_bwrap = tmp_path / "hermetic-bwrap-not-on-disk"
    absent_python = tmp_path / "hermetic-python-not-on-disk"
    configured = {**_shipped_sandbox(),
                  "bwrap_path": str(absent_bwrap), "bwrap_version": "1.0.0",
                  "bwrap_digest": "b" * 64,
                  "interpreter_path": str(absent_python), "interpreter_version": "3.11.9",
                  "interpreter_digest": "c" * 64}
    attestation = _attestation(configured)

    def witness(path: Path) -> tuple[str, str]:
        return {str(absent_bwrap): ("1.0.0", "b" * 64),
                str(absent_python): ("3.11.9", "c" * 64)}[str(path)]

    # PRODUCTION (no seam): the configured binaries are absent on this host.
    assert attestation_identity_refusal(attestation, configured) == IDENTITY_REFUSAL
    # HERMETIC (explicit test-only injection): the software path binds.
    assert attestation_identity_refusal(attestation, configured,
                                        hermetic_binary_probe=witness) is None
    # LEASE: production neither names nor passes the seam.
    seam = inspect.signature(attestation_identity_refusal).parameters["hermetic_binary_probe"]
    assert seam.kind is inspect.Parameter.KEYWORD_ONLY and seam.default is None
    assert "hermetic_binary_probe" not in inspect.getsource(cli)


def test_mixed_synthetic_and_unobserved_zero_digest_on_shipped_config_is_refused(tmp_path: Path):
    """DEFECT 2a reproduction against the shipped config: was accepted + persisted."""
    attestation = _attestation(_shipped_sandbox(), bwrap_version="synthetic", bwrap_digest=ZERO,
                               interpreter_version="NOT_OBSERVED", interpreter_digest=ZERO)
    result, run = _preflight_run(tmp_path, attestation)
    _assert_refused(result, run, PATH_REFUSAL)


def test_mixed_synthetic_and_not_observed_zero_digest_is_refused_and_persists_nothing(tmp_path: Path):
    """DEFECT 2a with a CANONICAL-VALID derived config (V2-002 supersession).

    The recorded defect was a synthetic-marker bwrap plus a never-observed
    interpreter carrying an all-zero digest: both were ACCEPTED and persisted.

    The config schema pins ``interpreter_version`` to the enum ``["3.11.9"]``, so
    a never-observed INTERPRETER cannot be a canonical CONFIG declaration at all
    -- that spelling is now correctly the config-contract refusal
    ``SANDBOX_CONFIG`` (pinned by
    ``test_preflight_schema_invalid_caller_config_is_refused_by_name``).

    This test keeps the fail-closed assertion on a schema-valid config: the
    transport still declares the never-observed interpreter marker, the synthetic
    bwrap side is unchanged, and the pair is refused by NAME.  The refusal name
    is ``SANDBOX_BINARY_PATH`` because the never-observed marker can no longer
    equal a canonical configured version; the assertion still proves that one
    synthetic side never excuses the other side's unobservable claim and that
    nothing is persisted.
    """
    bwrap = _script(tmp_path / "synthetic-bwrap")
    interpreter = _python_marker(tmp_path, "canonical-python")
    configured = _sandbox_from_paths(bwrap, interpreter, bwrap_synthetic=True)
    configured.update({"interpreter_digest": ZERO})
    config_path = _write_config(configured, tmp_path, name="mixed-not-observed.json")
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    attestation = _attestation(sandbox, interpreter_version="NOT_OBSERVED",
                               interpreter_digest=ZERO)

    result, run = _preflight_run(tmp_path, attestation, config_path)

    _assert_refused(result, run, PATH_REFUSAL)


def test_synthetic_bwrap_with_a_substituted_interpreter_is_refused(tmp_path: Path):
    other = _script(tmp_path / "other-interpreter")
    configured_python = _python_marker(tmp_path, "configured-python")
    real_version, real_digest = probe_binary_identity(Path(sys.executable))
    sandbox = _sandbox_from_paths(other, configured_python, bwrap_synthetic=True)
    config_path = _write_config(sandbox, tmp_path, name="substituted-interpreter.json")
    # The bwrap side carries the synthetic marker; the interpreter side claims a
    # real observation of a binary the config never declared.
    attestation = _attestation(sandbox, interpreter_path=str(Path(sys.executable)),
                               interpreter_version=real_version, interpreter_digest=real_digest)
    result, run = _preflight_run(tmp_path, attestation, config_path)
    _assert_refused(result, run, PATH_REFUSAL)


def test_mixed_synthetic_and_really_observed_sides_are_refused(tmp_path: Path):
    """The MIXED refusal, exercised end to end on a canonical-valid config.

    One binary keeps the local/synthetic transport marker while the other is
    re-observed for real on this host; admitting that pair would let a synthetic
    claim ride along with a real launcher identity.
    """
    synthetic_bwrap = _script(tmp_path / "synthetic-bwrap")
    observed_python = _python_marker(tmp_path, "observed-python")
    configured = _sandbox_from_paths(synthetic_bwrap, observed_python, bwrap_synthetic=True)
    config_path = _write_config(configured, tmp_path, name="mixed-synthetic-observed.json")
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]

    result, run = _preflight_run(tmp_path, _attestation(sandbox), config_path)

    _assert_refused(result, run, MIXED_REFUSAL)


def test_both_declared_not_observed_is_refused_as_never_observed(tmp_path: Path):
    """Never-observed with a placeholder digest is refused, canonically.

    V2-002 supersession: the interpreter's ``interpreter_version`` is pinned by
    the schema to ``"3.11.9"``, so "both roles never observed" is not a
    canonically expressible config.  The never-observed marker is therefore
    declared on the bwrap role (unconstrained string) while the interpreter stays
    canonical-valid, and the refusal NAME is unchanged.
    """
    bwrap = _script(tmp_path / "never-observed-bwrap")
    interpreter = _python_marker(tmp_path, "canonical-python")
    configured = _sandbox_from_paths(bwrap, interpreter)
    configured.update({"bwrap_version": "NOT_OBSERVED", "bwrap_digest": ZERO})
    config_path = _write_config(configured, tmp_path, name="never-observed-bwrap.json")
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]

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
    """V2-002 supersession: the config is a FULL canonical config, not a fragment.

    This helper used to write ``{"sandbox": ...}`` only, which the raw-read
    boundary accepted; the canonical loader correctly refuses that fragment as
    ``SANDBOX_CONFIG``.  The test now writes a complete schema-valid config and
    keeps its original assertion: a declared real identity whose configured
    binary is absent from this host is ``SANDBOX_BINARY_IDENTITY``.
    """
    absent = tmp_path / "absent-bwrap"
    interpreter = Path(sys.executable)
    configured = {**_sandbox_from_paths(interpreter, interpreter),
                  "bwrap_path": str(absent), "bwrap_version": "probe-version",
                  "bwrap_digest": "e" * 64}
    config_path = _write_config(configured, tmp_path, name="absent-bwrap.json")
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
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
