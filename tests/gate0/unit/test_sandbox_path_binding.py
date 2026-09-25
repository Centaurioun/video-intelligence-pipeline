"""Lane I1 / family I-R1 regression coverage for the OWNER ARCHITECTURE RULING.

Binding ruling (``BOUNDED_REMEDIATION_RECORD.json`` -> ``NEW_SANDBOX_ARCHITECTURE_RULING``)::

    PRODUCTION_PATH_BINDING=UNCONDITIONAL_CONFIG_PATH_IDENTITY
    UNCHECKABLE_CONFIGURED_BINARY=BLOCKED_PREREQUISITE
    HERMETIC_TEST_SUBSTITUTION=MUST_NOT_WEAKEN_PRODUCTION_PATH

The closed defect is V1-001: ``_bind_declared_binary`` made the config path
binding CONDITIONAL on ``Path(config.sandbox.<role>_path).is_file()``.  The
shipped config declares ``/usr/bin/bwrap`` and ``/usr/bin/python3.11``, neither
of which exists on this Darwin host, so ``path_binds`` was ``False`` and a
*self-evidencing substitute* -- a declaration that reproduces its own version
AND digest on this host -- was accepted and persisted as launcher identity even
though its path was never the configured one.  Two live forms were reproduced:

* ``bwrap_path='/usr/bin/git'`` with its true version+digest;
* two attacker-authored executables written into the writable ``OUTPUT_ROOT``
  (one of them printing ``Python 3.11.9``).

These are the unit-level regressions.  The CLI-level siblings live in
``tests/gate0/integration/test_preflight_attestation_equality.py``.
"""
from __future__ import annotations

import hashlib
import importlib.util
import inspect
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

import gate0.launcher_attestation as launcher
import gate0.stages.preflight as preflight_stage
from gate0.contracts.validator import ContractError, validate_artifact_set
from gate0.stages.preflight import SandboxAttestation

ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = ROOT / "config/gate0/default.json"
VERIFIER_PATH = ROOT / "scripts" / "verify-gate0.py"
CLOSURE_FIXTURE = ROOT / "tests/gate0/fixtures/semantic-closure"

CONFIGURED_UNAVAILABLE = "SANDBOX_CONFIGURED_BINARY_UNAVAILABLE"
PATH_REFUSAL = "SANDBOX_BINARY_PATH"
IDENTITY_REFUSAL = "SANDBOX_BINARY_IDENTITY"
NOT_OBSERVED_REFUSAL = "SANDBOX_BINARY_IDENTITY_NOT_OBSERVED"
ZERO = "0" * 64
DIGEST = "a" * 64


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _sandbox_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["sandbox"]


def _attestation(sandbox: dict, **overrides) -> SandboxAttestation:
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


def _marker(tmp_path: Path, name: str, version_line: str) -> Path:
    """A real, executable marker binary whose ``--version`` this test controls."""
    path = tmp_path / name
    path.write_text(f'#!/bin/sh\necho "{version_line}"\n', encoding="utf-8")
    path.chmod(0o755)
    return path


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _declared(path: Path) -> tuple[str, str]:
    """The identity this host really observes for *path* (config-declared data)."""
    return launcher.probe_binary_command_identity(path)


def _totally_absent(configured: dict) -> dict:
    """A config whose declared binaries cannot be witnessed on THIS host.

    The shipped config is already such a config, but the paths are pinned to the
    absolute ``/usr/bin`` values; deriving fresh absent paths keeps the test
    honest on a host where ``/usr/bin/bwrap`` might one day exist.
    """
    return {**configured,
            "bwrap_path": str(Path("/nonexistent/bwrap-does-not-exist")),
            "interpreter_path": str(Path("/nonexistent/python-does-not-exist"))}


# ---------------------------------------------------------------------------
# ruling rule 1+2 - an uncheckable configured path may never admit a substitute
# ---------------------------------------------------------------------------

def test_self_evidencing_substitute_for_an_unwitnessable_config_path_is_refused():
    """V1-001 core: ``/usr/bin/git`` for a configured path that cannot be witnessed."""
    git = Path("/usr/bin/git")
    if not git.is_file():
        pytest.skip("this host has no /usr/bin/git to use as the substitute")
    version, digest = _declared(git)
    configured = _totally_absent(_sandbox_config())
    attestation = _attestation(configured, bwrap_path=str(git),
                               bwrap_version=version, bwrap_digest=digest)
    assert launcher.attestation_identity_refusal(attestation, configured) == CONFIGURED_UNAVAILABLE


def test_writable_output_root_executable_cannot_become_launcher_identity(tmp_path: Path):
    """V1-001 sharper form: attacker-authored executables inside the writable root.

    One of them even self-reports the configured ``Python 3.11.9`` interpreter
    version, which is exactly the self-report the old conditional binding
    treated as proof.
    """
    attacker_bwrap = _marker(tmp_path, "attacker-bwrap", "bwrap 0.8.0")
    attacker_python = _marker(tmp_path, "attacker-python", "Python 3.11.9")
    configured = _totally_absent(_sandbox_config())
    bwrap_version, bwrap_digest = _declared(attacker_bwrap)
    interpreter_version, interpreter_digest = _declared(attacker_python)
    attestation = _attestation(
        configured,
        bwrap_path=str(attacker_bwrap), bwrap_version=bwrap_version, bwrap_digest=bwrap_digest,
        interpreter_path=str(attacker_python), interpreter_version=interpreter_version,
        interpreter_digest=interpreter_digest)
    # OUTPUT_ROOT is the sandbox's writable mount: claiming launcher identity
    # from it is precisely the defect.
    assert "OUTPUT_ROOT" in configured["writable_mounts"]
    assert launcher.attestation_identity_refusal(attestation, configured) == CONFIGURED_UNAVAILABLE


def test_shipped_config_refuses_the_self_evidencing_substitute(tmp_path: Path):
    """The shipped config parses exactly the two documented substitute payloads."""
    configured = _sandbox_config()
    attacker = _marker(tmp_path, "attacker-bwrap", "bwrap 0.8.0")
    version, digest = _declared(attacker)
    attestation = _attestation(configured, bwrap_path=str(attacker),
                               bwrap_version=version, bwrap_digest=digest)
    assert launcher.attestation_identity_refusal(attestation, configured) == CONFIGURED_UNAVAILABLE


def test_borrowed_config_identity_without_reproduction_is_still_refused(tmp_path: Path):
    """The refusal that was already correct: a declaration that borrows a
    config-carried version/digest WITHOUT reproducing it on this host is a
    named path refusal -- the V1-001 hole was specifically the self-evidencing
    substitute, not this case.
    """
    borrower = tmp_path / "borrowing-bwrap"
    borrower.write_text("original\n", encoding="utf-8")
    configured = _totally_absent({**_sandbox_config(),
                                  "bwrap_version": "1.2.3", "bwrap_digest": DIGEST})
    attestation = _attestation(configured, bwrap_path=str(borrower))
    assert launcher.attestation_identity_refusal(attestation, configured) == PATH_REFUSAL


# ---------------------------------------------------------------------------
# ruling rule 1 - unconditional path equality when the config path IS checkable
# ---------------------------------------------------------------------------

def test_configured_path_present_and_a_wrong_existing_binary_is_refused(tmp_path: Path):
    configured_bwrap = _marker(tmp_path, "configured-bwrap", "configured 1.1.1")
    configured_python = _marker(tmp_path, "configured-python", "configured 2.2.2")
    configured = {**_sandbox_config(),
                  "bwrap_path": str(configured_bwrap), "bwrap_version": "configured 1.1.1",
                  "bwrap_digest": _sha256(configured_bwrap),
                  "interpreter_path": str(configured_python),
                  "interpreter_version": "configured 2.2.2",
                  "interpreter_digest": _sha256(configured_python)}
    substitute = _marker(tmp_path, "substituted-bwrap", "substituted 9.9.9")
    version, digest = _declared(substitute)
    attestation = _attestation(configured, bwrap_path=str(substitute),
                               bwrap_version=version, bwrap_digest=digest)
    assert launcher.attestation_identity_refusal(attestation, configured) == PATH_REFUSAL


def test_configured_path_present_and_exact_observed_identity_is_accepted(tmp_path: Path):
    configured_bwrap = _marker(tmp_path, "configured-bwrap", "configured 1.1.1")
    configured_python = _marker(tmp_path, "configured-python", "configured 2.2.2")
    configured = {**_sandbox_config(),
                  "bwrap_path": str(configured_bwrap), "bwrap_version": "configured 1.1.1",
                  "bwrap_digest": _sha256(configured_bwrap),
                  "interpreter_path": str(configured_python),
                  "interpreter_version": "configured 2.2.2",
                  "interpreter_digest": _sha256(configured_python)}
    assert launcher.attestation_identity_refusal(_attestation(configured), configured) is None


def test_declared_real_observation_is_re_observed_and_must_match(tmp_path: Path):
    """The declaration matches config; the binary changes afterwards."""
    configured_bwrap = _marker(tmp_path, "configured-bwrap", "configured 1.1.1")
    configured_python = _marker(tmp_path, "configured-python", "configured 2.2.2")
    configured = {**_sandbox_config(),
                  "bwrap_path": str(configured_bwrap), "bwrap_version": "configured 1.1.1",
                  "bwrap_digest": _sha256(configured_bwrap),
                  "interpreter_path": str(configured_python),
                  "interpreter_version": "configured 2.2.2",
                  "interpreter_digest": _sha256(configured_python)}
    attestation = _attestation(configured)
    configured_bwrap.write_text("#!/bin/sh\necho configured 1.1.1\n# mutated\n", encoding="utf-8")
    configured_bwrap.chmod(0o755)
    assert launcher.attestation_identity_refusal(attestation, configured) == IDENTITY_REFUSAL


# ---------------------------------------------------------------------------
# never-observed declarations
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("digest", ["", ZERO])
def test_never_observed_declaration_with_a_placeholder_digest_is_refused(digest: str):
    configured = _totally_absent(_sandbox_config())
    attestation = _attestation(configured, bwrap_version="NOT_OBSERVED", bwrap_digest=digest)
    assert launcher.attestation_identity_refusal(attestation, configured) == NOT_OBSERVED_REFUSAL
    assert launcher.unobserved_identity_claim(attestation) is True


# ---------------------------------------------------------------------------
# ruling rule 4 - the hermetic seam is explicit, test-only and path-bound
# ---------------------------------------------------------------------------

def _hermetic_probe(mapping: dict[str, tuple[str, str]]):
    def probe(path: Path) -> tuple[str, str]:
        key = str(path)
        if key not in mapping:
            raise OSError(key)
        return mapping[key]
    return probe


def test_hermetic_seam_positive_control_accepts_a_test_specific_config(tmp_path: Path):
    """The sanctioned hermetic affordance: a config the test owns, plus its witness."""
    absent_bwrap = tmp_path / "hermetic-bwrap-not-on-disk"
    absent_python = tmp_path / "hermetic-python-not-on-disk"
    configured = {**_sandbox_config(),
                  "bwrap_path": str(absent_bwrap), "bwrap_version": "1.0.0",
                  "bwrap_digest": "b" * 64,
                  "interpreter_path": str(absent_python), "interpreter_version": "3.11.9",
                  "interpreter_digest": "c" * 64}
    attestation = _attestation(configured)
    witness = _hermetic_probe({str(absent_bwrap): ("1.0.0", "b" * 64),
                               str(absent_python): ("3.11.9", "c" * 64)})
    assert launcher.attestation_identity_refusal(
        attestation, configured, hermetic_binary_probe=witness) is None


def test_hermetic_seam_cannot_weaken_the_production_path_binding(tmp_path: Path):
    """HERMETIC_TEST_SUBSTITUTION=MUST_NOT_WEAKEN_PRODUCTION_PATH."""
    git = Path("/usr/bin/git")
    if not git.is_file():
        pytest.skip("this host has no /usr/bin/git to use as the substitute")
    configured = _totally_absent(_sandbox_config())
    version, digest = _declared(git)
    attestation = _attestation(configured, bwrap_path=str(git),
                               bwrap_version=version, bwrap_digest=digest)
    # The seam witnesses the substitute honestly; the config path still wins.
    witness = _hermetic_probe({str(git): (version, digest)})
    assert launcher.attestation_identity_refusal(
        attestation, configured, hermetic_binary_probe=witness) == CONFIGURED_UNAVAILABLE


def test_hermetic_seam_is_keyword_only_and_defaults_to_none():
    signature = inspect.signature(launcher.attestation_identity_refusal)
    parameter = signature.parameters["hermetic_binary_probe"]
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
    assert parameter.default is None
    positional = [name for name, item in signature.parameters.items()
                  if item.kind in (inspect.Parameter.POSITIONAL_ONLY,
                                   inspect.Parameter.POSITIONAL_OR_KEYWORD)]
    assert positional == ["attestation", "config"]


def test_production_cli_call_site_never_passes_the_hermetic_seam():
    import gate0.cli as cli

    assert "hermetic_binary_probe" not in inspect.getsource(cli)
    call_site = inspect.getsource(cli._binary_identity_refusal)
    assert "attestation_identity_refusal(attestation, sandbox_config)" in call_site


def test_shipped_config_cannot_supply_a_callable_seam():
    """JSON configuration is data: it cannot name or carry the test-only probe."""
    configured = _sandbox_config()
    assert "hermetic_binary_probe" not in configured
    # Even a config that *does* carry that key changes nothing: the binding never
    # reads it, so an extra JSON key cannot activate the seam.
    poisoned = {**configured, "hermetic_binary_probe": "/usr/bin/git"}
    substitute = Path("/usr/bin/git")
    if not substitute.is_file():
        pytest.skip("this host has no /usr/bin/git to use as the substitute")
    version, digest = _declared(substitute)
    attestation = _attestation(poisoned, bwrap_path=str(substitute),
                               bwrap_version=version, bwrap_digest=digest)
    assert launcher.attestation_identity_refusal(attestation, poisoned) == CONFIGURED_UNAVAILABLE


# ---------------------------------------------------------------------------
# F-SANDBOX-003 - every host-observation probe is bounded
# ---------------------------------------------------------------------------

def _slow_marker(tmp_path: Path, name: str, version_line: str, *, sleep_seconds: int = 2) -> Path:
    """A real executable that only answers ``--version`` after a long sleep."""
    path = _marker(tmp_path, name, version_line)
    path.write_text(f"#!/bin/sh\nsleep {sleep_seconds}\necho \"{version_line}\"\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def test_preflight_probe_binary_identity_times_out_to_not_observed(tmp_path, monkeypatch):
    """The stage-level probe must fail closed, not wait for a hanging binary."""
    slow = _slow_marker(tmp_path, "slow-bwrap", "bwrap 0.8.0")
    digest = _sha256(slow)
    monkeypatch.setattr(preflight_stage, "BINARY_PROBE_TIMEOUT_SECONDS", 0.25, raising=False)

    started = time.monotonic()
    version, observed_digest = preflight_stage.probe_binary_identity(slow)
    elapsed = time.monotonic() - started

    assert version == "NOT_OBSERVED"
    assert observed_digest == digest
    assert elapsed < 1.0, f"stage probe was not bounded by its timeout: {elapsed:.2f}s"


def test_observe_sandbox_times_out_to_the_named_refusal(tmp_path, monkeypatch):
    """``observe_sandbox`` is a host observation too: bound it and refuse by name."""
    slow_bwrap = _slow_marker(tmp_path, "slow-bwrap", "bwrap 0.8.0")
    slow_python = _slow_marker(tmp_path, "slow-python", "Python 3.11.9")
    monkeypatch.setattr(preflight_stage, "BINARY_PROBE_TIMEOUT_SECONDS", 0.25, raising=False)

    started = time.monotonic()
    attestation, reason = preflight_stage.observe_sandbox(
        {"bwrap_path": str(slow_bwrap), "interpreter_path": str(slow_python)}
    )
    elapsed = time.monotonic() - started

    assert attestation is None
    assert reason == "SANDBOX_ATTESTATION"
    assert elapsed < 1.0, f"observe_sandbox was not bounded by its timeout: {elapsed:.2f}s"


# ---------------------------------------------------------------------------
# V-ST-001 - the host-observation probes are bounded in BYTES, not only in TIME
# ---------------------------------------------------------------------------

#: The explicit cap this lane pins (mirrors `BINARY_PROBE_OUTPUT_LIMIT_BYTES`).
PROBE_OUTPUT_CAP = 64 * 1024
FLOOD_BYTES = 16 * 1024 * 1024


def _flooding_marker(tmp_path: Path, name: str, *, total_bytes: int = FLOOD_BYTES) -> Path:
    """A real executable whose ``--version`` emits far more than a probe may keep.

    V-ST-001: both ``probe_binary_identity`` and ``observe_sandbox`` used
    ``capture_output=True`` and persisted the captured bytes as the sandbox
    ``<role>_version``, so a config-nominated binary emitting hundreds of MiB
    inflated the manifest (268,436,605 bytes measured for a 256 MiB emission) and
    the caller's RSS (1.23 GB) inside the 30 s time bound.
    """
    path = tmp_path / name
    path.write_text(
        f"#!{sys.executable}\n"
        "import sys\n"
        f"sys.stdout.write('A' * {total_bytes})\n",
        encoding="utf-8",
    )
    path.chmod(0o755)
    return path


def test_stage_probe_binary_identity_bounds_retained_stdout_bytes(tmp_path):
    """A flooding ``--version`` must not inflate the retained version line."""
    flood = _flooding_marker(tmp_path, "flood-bwrap")
    digest = _sha256(flood)

    started = time.monotonic()
    version, observed_digest = preflight_stage.probe_binary_identity(flood)
    elapsed = time.monotonic() - started

    assert observed_digest == digest
    assert len(version) <= PROBE_OUTPUT_CAP, (
        f"the stage probe retained {len(version)} bytes of child output")
    assert elapsed < 10.0, f"the byte bound did not terminate the flood promptly: {elapsed:.2f}s"


def test_observe_sandbox_never_persists_an_unbounded_version_line(tmp_path):
    """``observe_sandbox`` must either refuse by name or keep a bounded line."""
    flood = _flooding_marker(tmp_path, "flood-bwrap")
    normal = _marker(tmp_path, "normal-python", "Python 3.11.9")

    started = time.monotonic()
    attestation, reason = preflight_stage.observe_sandbox(
        {"bwrap_path": str(flood), "interpreter_path": str(normal)}
    )
    elapsed = time.monotonic() - started

    if attestation is None:
        assert reason == "SANDBOX_ATTESTATION"
    else:  # a truncated-but-honest line is allowed; an unbounded one is not
        assert len(attestation.bwrap_version) <= PROBE_OUTPUT_CAP, (
            f"observe_sandbox persisted {len(attestation.bwrap_version)} bytes")
    assert elapsed < 10.0, f"the byte bound did not terminate the flood promptly: {elapsed:.2f}s"


def test_observed_identity_conflict_carries_no_dead_tautology():
    """V-ST-003: the unreachable ``x != x`` comparison is gone from ``cli.py``.

    ``_observed_identity_conflict`` contained
    ``str(observed.get(path_key)) != str(observed.get(path_key))``, a provably
    unreachable branch: the re-attack lane enumerated 2160 paths and none reached
    it. No path observation exists in that function (``observed_identities`` maps
    a role to ``(version, digest)`` only), so there was no intended check to
    restore; deleting it is behaviour-preserving.
    """
    source = (ROOT / "src/gate0/cli.py").read_text(encoding="utf-8")
    assert "!= str(observed.get(path_key))" not in source
    assert "str(observed.get(path_key))" not in source


# ---------------------------------------------------------------------------
# PRODUCED_CONTRACT_DELTA - validator must accept the producer's FAILED shape
# ---------------------------------------------------------------------------

def _load_verifier():
    spec = importlib.util.spec_from_file_location("i1_verifier_under_test", VERIFIER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["i1_verifier_under_test"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def verifier():
    """The frozen ``scripts/verify-gate0.py`` module (its loader builds the candidate)."""
    return _load_verifier()


def _closed_candidate() -> dict:
    return _load_verifier().load_candidate_root(CLOSURE_FIXTURE)


def _producer_representation(*, window_id: str, attempt_id: str, fail: bool) -> dict:
    """One representation record exactly as the frozen semantic arm emits it."""
    from gate0.adapters.embedding import FakeEmbeddingAdapter
    from gate0.arms.semantic import embed_windows
    from gate0.temporal import Rational, SampleTarget

    rows = [
        SampleTarget(f"target_{tick}", window_id, "interval_1", tick, Rational(tick, 2), None, None,
                     "VALID", "SELECTED", f"{window_id}_frame_{tick}")
        for tick in range(4)
    ]
    pixels = {} if fail else {f"{window_id}_frame_{tick}": f"pixels-{tick}".encode() for tick in range(4)}
    adapter = FakeEmbeddingAdapter({value: (1.0, 0.0, 0.0, 1.0) for value in pixels.values()})
    produced = embed_windows(rows, adapter, pixels_by_frame=pixels, revision_id="rev_1",
                             sampling_manifest_digest=DIGEST, generation_attempt_id=attempt_id)
    assert len(produced) == 1
    return produced[0].to_dict()


def _sampling_digest() -> str:
    """The digest the closed fixture's sampling envelope carries."""
    candidate = _closed_candidate()
    representations = candidate["run_manifest.json"]["representations"]
    return representations[0]["sampling_manifest_digest"]


def test_producer_failed_shape_has_no_accumulation_order_and_zero_dimension():
    failed = _producer_representation(window_id="window_2", attempt_id="attempt_2", fail=True)
    assert failed["representation_status"] == "FAILED"
    assert failed["dimension"] == 0
    assert "accumulation_order" not in failed


def test_validate_artifact_set_accepts_the_real_producer_failed_representation():
    """The producer may not emit an artifact its own verifier necessarily rejects."""
    failed = {**_producer_representation(window_id="window_2", attempt_id="attempt_2", fail=True),
              "sampling_manifest_digest": _sampling_digest()}
    candidate = _closed_candidate()
    candidate["run_manifest.json"]["representations"] = [failed]
    assert validate_artifact_set(candidate) is True


def test_validate_artifact_set_still_requires_accumulation_order_for_succeeded_rows():
    """The SUCCEEDED path keeps the frozen requirement; only FAILED is relaxed."""
    succeeded = {**_producer_representation(window_id="window_1", attempt_id="attempt_1", fail=False),
                 "sampling_manifest_digest": _sampling_digest()}
    without = {key: value for key, value in succeeded.items() if key != "accumulation_order"}
    for representation, refused in ((succeeded, False), (without, True)):
        candidate = _closed_candidate()
        candidate["run_manifest.json"]["representations"] = [representation]
        if refused:
            with pytest.raises(ContractError, match="representation target-slot declaration mismatch"):
                validate_artifact_set(candidate)
        else:
            assert validate_artifact_set(candidate) is True


# ---------------------------------------------------------------------------
# V2-001 - a non-mapping `sandbox` config is a named fail-closed refusal.
# ---------------------------------------------------------------------------

def _preflight_run_dir(tmp_path: Path) -> Path:
    run = tmp_path / "run-1"
    run.mkdir(exist_ok=True)
    transition = {"transition_id": "transition-label", "run_id": "run-1",
                  "attempt_id": "attempt-label", "stage": "label",
                  "from_status": "RUNNING", "to_status": "SUCCEEDED"}
    (run / "run_manifest.json").write_text(json.dumps(
        {"run_id": "run-1", "stage_transitions": [transition],
         "policy_decision_ids": ["policy_process"]}), encoding="utf-8")
    (run / "runtime_and_failure_ledger.json").write_text(json.dumps(
        {"schema_version": "gate0.runtime_and_failure_ledger.v1", "events": []}), encoding="utf-8")
    return run


def _non_mapping_sandbox_config(tmp_path: Path, sandbox_value: object) -> Path:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    config["sandbox"] = sandbox_value
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    return config_path


@pytest.mark.parametrize("sandbox_value", ["not-a-mapping", ["not", "a", "mapping"]],
                         ids=["string", "list"])
def test_preflight_non_mapping_sandbox_is_a_named_refusal(tmp_path: Path, monkeypatch, sandbox_value):
    """The boundary must refuse by name instead of raising an uncaught AttributeError.

    V2-002 supersession: the shape refusal is now produced by the canonical Gate-0
    config loader, so a non-mapping ``sandbox`` is the config-contract refusal
    ``SANDBOX_CONFIG`` (still exit 20, still no traceback, still nothing
    persisted) instead of the attestation-transport name ``SANDBOX_ATTESTATION``
    the raw-read boundary had to synthesise.
    """
    import gate0.cli as cli

    config_path = _non_mapping_sandbox_config(tmp_path, sandbox_value)
    run = _preflight_run_dir(tmp_path)
    monkeypatch.setenv("GATE0_SANDBOX_ATTESTATION_JSON",
                       launcher.encode_attestation(SandboxAttestation.synthetic(DIGEST)))
    monkeypatch.setenv("GATE0_CHILD_NETWORK_SENTINEL", "1")

    code, projection = cli._preflight_binding(run, config_path, "run-1")

    assert code == 20
    assert projection == {"command": "preflight", "status": "BLOCKED_PREREQUISITE",
                          "reason": SANDBOX_CONFIG_REFUSAL}


@pytest.mark.parametrize("sandbox_value", ["not-a-mapping", ["not", "a", "mapping"]],
                         ids=["string", "list"])
def test_preflight_cli_non_mapping_sandbox_exits_20_with_named_refusal(tmp_path: Path, sandbox_value):
    config_path = _non_mapping_sandbox_config(tmp_path, sandbox_value)
    run = _preflight_run_dir(tmp_path)
    env = {**os.environ,
           "PYTHONPATH": os.pathsep.join(
               [str(ROOT / "src"), *[p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]]),
           "GATE0_SANDBOX_ATTESTATION_JSON":
               launcher.encode_attestation(SandboxAttestation.synthetic(DIGEST)),
           "GATE0_CHILD_NETWORK_SENTINEL": "1"}
    result = subprocess.run(
        [sys.executable, "-m", "gate0.cli", "preflight", "--run", str(run),
         "--config", str(config_path), "--input-root", str(tmp_path),
         "--output-root", str(tmp_path), "--run-id", "run-1"],
        cwd=ROOT, text=True, capture_output=True, env=env)

    assert result.returncode == 20, (result.returncode, result.stdout, result.stderr)
    assert "Traceback" not in result.stderr, result.stderr
    assert "AttributeError" not in result.stderr, result.stderr
    payload = json.loads(result.stdout)
    assert payload["status"] == "BLOCKED_PREREQUISITE"
    assert payload["reason"] == SANDBOX_CONFIG_REFUSAL


# ---------------------------------------------------------------------------
# V2-002 - a caller-supplied `--config` is sandbox identity authority ONLY
# through the canonical Gate-0 config contract (``gate0.config.load_config``),
# never through a raw ``_load_json`` read.
#
# The old boundary read the caller's JSON directly, so a config that the frozen
# contract rejects was still consumed as authority.  The reproduced forms are
# the four schema-invalid vectors named by the design (unknown sandbox key,
# invalid ``interpreter_version`` enum, non-mapping ``sandbox``, non-object
# config / unknown top-level key) plus the caller-authored-executable form,
# whose configured binaries cannot be observed on this host.
# ---------------------------------------------------------------------------

SANDBOX_CONFIG_REFUSAL = "SANDBOX_CONFIG"

SCHEMA_INVALID_V2_DEFECTS = ("unknown_sandbox_key", "invalid_interpreter_version",
                             "non_mapping_sandbox", "unknown_top_level_key",
                             "non_object_config")


def _v2_config(tmp_path: Path, defect: str) -> Path:
    """One caller-supplied ``--config`` payload per reproduced defect form."""
    config: object = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if defect == "unknown_sandbox_key":
        config["sandbox"] = {**config["sandbox"], "hermetic_binary_probe": "/usr/bin/git"}
    elif defect == "invalid_interpreter_version":
        config["sandbox"] = {**config["sandbox"], "interpreter_version": "synthetic"}
    elif defect == "non_mapping_sandbox":
        config["sandbox"] = "not-a-mapping"
    elif defect == "unknown_top_level_key":
        config["hermetic_binary_probe"] = "/usr/bin/git"
    elif defect == "non_object_config":
        config = ["not", "a", "config", "object"]
    elif defect == "self_authored_executables":
        # A caller-authored config naming the caller's OWN executables, whose
        # declared version/digest pair reproduces that same config.  Neither
        # configured binary can be observed on this host, so the frozen rule
        # ("schema-validated config PLUS host observation of the configured
        # binary") has no observation to stand on.
        config["sandbox"] = {**config["sandbox"],
                             "bwrap_path": str(tmp_path / "authored-bwrap-not-on-disk"),
                             "bwrap_version": "synthetic", "bwrap_digest": ZERO,
                             "interpreter_path": str(tmp_path / "authored-python-not-on-disk"),
                             "interpreter_version": "3.11.9", "interpreter_digest": ZERO}
    else:
        raise AssertionError(defect)
    path = tmp_path / f"config-{defect}.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    return path


def _preflight_env(attestation_json: str) -> dict:
    return {**os.environ,
            "PYTHONPATH": os.pathsep.join(
                [str(ROOT / "src"),
                 *[p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]]),
            "GATE0_SANDBOX_ATTESTATION_JSON": attestation_json,
            "GATE0_CHILD_NETWORK_SENTINEL": "1"}


def _v2_preflight_cli(tmp_path: Path, config_path: Path, attestation_json: str):
    run = _preflight_run_dir(tmp_path)
    result = subprocess.run(
        [sys.executable, "-m", "gate0.cli", "preflight", "--run", str(run),
         "--config", str(config_path), "--input-root", str(tmp_path),
         "--output-root", str(tmp_path), "--run-id", "run-1"],
        cwd=ROOT, text=True, capture_output=True, env=_preflight_env(attestation_json))
    return result, run


@pytest.mark.parametrize("defect", SCHEMA_INVALID_V2_DEFECTS)
def test_preflight_schema_invalid_caller_config_is_refused_by_name(tmp_path, monkeypatch, defect):
    """V2-002: invalid supplied config -> SANDBOX_CONFIG, nothing persisted."""
    import gate0.cli as cli

    config_path = _v2_config(tmp_path, defect)
    run = _preflight_run_dir(tmp_path)
    monkeypatch.setenv("GATE0_SANDBOX_ATTESTATION_JSON",
                       launcher.encode_attestation(SandboxAttestation.synthetic(DIGEST)))
    monkeypatch.setenv("GATE0_CHILD_NETWORK_SENTINEL", "1")

    code, projection = cli._preflight_binding(run, config_path, "run-1")

    assert code == 20
    assert projection == {"command": "preflight", "status": "BLOCKED_PREREQUISITE",
                          "reason": SANDBOX_CONFIG_REFUSAL}
    assert "sandbox" not in json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    assert json.loads((run / "runtime_and_failure_ledger.json").read_text(encoding="utf-8"))["events"] == []


@pytest.mark.parametrize("defect", SCHEMA_INVALID_V2_DEFECTS)
def test_preflight_cli_schema_invalid_caller_config_exits_20_without_traceback(tmp_path, defect):
    """V2-002 at the production boundary: named refusal, no traceback, no state."""
    config_path = _v2_config(tmp_path, defect)
    result, run = _v2_preflight_cli(
        tmp_path, config_path, launcher.encode_attestation(SandboxAttestation.synthetic(DIGEST)))

    assert result.returncode == 20, (result.returncode, result.stdout, result.stderr)
    assert "Traceback" not in result.stderr, result.stderr
    assert json.loads(result.stdout) == {"command": "preflight", "status": "BLOCKED_PREREQUISITE",
                                         "reason": SANDBOX_CONFIG_REFUSAL}
    assert "sandbox" not in json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    assert json.loads((run / "runtime_and_failure_ledger.json").read_text(encoding="utf-8"))["events"] == []


def test_preflight_caller_authored_unobservable_executables_are_refused(tmp_path, monkeypatch):
    """V2-002 attack form: a schema-valid config naming its OWN executables.

    The declared version/digest pair reproduces the config exactly, so the old
    raw-read boundary ACCEPTED and PERSISTED it even though neither configured
    binary exists on this host.  Authority requires the host observation too.
    """
    import gate0.cli as cli

    config_path = _v2_config(tmp_path, "self_authored_executables")
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    attestation = SandboxAttestation(
        sandbox["bwrap_path"], sandbox["bwrap_version"], sandbox["bwrap_digest"],
        sandbox["interpreter_path"], sandbox["interpreter_version"], sandbox["interpreter_digest"],
        tuple(sandbox["read_only_mounts"]), tuple(sandbox["writable_mounts"]),
        bool(sandbox["clearenv"]), bool(sandbox["net_unshared"]),
        bool(sandbox["child_network_sentinel"]), sandbox["argv_digest"],
        sandbox["mount_policy_digest"])
    run = _preflight_run_dir(tmp_path)
    monkeypatch.setenv("GATE0_SANDBOX_ATTESTATION_JSON", launcher.encode_attestation(attestation))
    monkeypatch.setenv("GATE0_CHILD_NETWORK_SENTINEL", "1")

    code, projection = cli._preflight_binding(run, config_path, "run-1")

    assert code == 20
    assert projection["status"] == "BLOCKED_PREREQUISITE"
    assert projection["reason"] == CONFIGURED_UNAVAILABLE
    assert "sandbox" not in json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    assert json.loads((run / "runtime_and_failure_ledger.json").read_text(encoding="utf-8"))["events"] == []


def test_preflight_cli_caller_authored_unobservable_executables_are_refused(tmp_path):
    config_path = _v2_config(tmp_path, "self_authored_executables")
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    attestation = SandboxAttestation(
        sandbox["bwrap_path"], sandbox["bwrap_version"], sandbox["bwrap_digest"],
        sandbox["interpreter_path"], sandbox["interpreter_version"], sandbox["interpreter_digest"],
        tuple(sandbox["read_only_mounts"]), tuple(sandbox["writable_mounts"]),
        bool(sandbox["clearenv"]), bool(sandbox["net_unshared"]),
        bool(sandbox["child_network_sentinel"]), sandbox["argv_digest"],
        sandbox["mount_policy_digest"])
    result, run = _v2_preflight_cli(tmp_path, config_path, launcher.encode_attestation(attestation))

    assert result.returncode == 20, (result.returncode, result.stdout, result.stderr)
    assert "Traceback" not in result.stderr, result.stderr
    payload = json.loads(result.stdout)
    assert payload["status"] == "BLOCKED_PREREQUISITE"
    assert payload["reason"] == CONFIGURED_UNAVAILABLE
    assert "sandbox" not in json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    assert json.loads((run / "runtime_and_failure_ledger.json").read_text(encoding="utf-8"))["events"] == []


def test_preflight_dependency_lock_is_resolved_from_repository_authority(tmp_path, monkeypatch):
    """The canonical loader needs the lock; the boundary must not depend on cwd.

    ``gate0.config.load_config`` defaults its lock path to the CWD-relative
    ``requirements/gate0.lock``.  The preflight boundary therefore passes the
    repository-relative lock explicitly, so ``cwd = repository root`` (the
    declared entrypoint) and ``cwd = /tmp`` behave identically.
    """
    import gate0.cli as cli

    config_path = _v2_config(tmp_path, "unknown_sandbox_key")
    run = _preflight_run_dir(tmp_path)
    monkeypatch.setenv("GATE0_SANDBOX_ATTESTATION_JSON",
                       launcher.encode_attestation(SandboxAttestation.synthetic(DIGEST)))
    monkeypatch.setenv("GATE0_CHILD_NETWORK_SENTINEL", "1")
    monkeypatch.chdir(tmp_path)

    code, projection = cli._preflight_binding(run, config_path, "run-1")

    assert code == 20
    assert projection["reason"] == SANDBOX_CONFIG_REFUSAL


# ---------------------------------------------------------------------------
# SANDBOX_ATTESTATION - the transport cross-check keeps its own CLI coverage.
#
# The V2-001 shape refusal (non-mapping `sandbox`) moved to the canonical config
# contract's `SANDBOX_CONFIG` name, so the transport refusal is pinned here on
# its own two triggers: no attestation transport at all, and a well-formed
# transport whose policy fields disagree with the (schema-valid) config.
# ---------------------------------------------------------------------------

SANDBOX_ATTESTATION_REFUSAL = "SANDBOX_ATTESTATION"


def test_preflight_cli_refuses_a_missing_attestation_transport(tmp_path):
    """A canonical config with NO attestation transport is SANDBOX_ATTESTATION."""
    config_path = tmp_path / "config-valid.json"
    config_path.write_text(CONFIG_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    run = _preflight_run_dir(tmp_path)
    env = _preflight_env("1")
    env.pop("GATE0_SANDBOX_ATTESTATION_JSON")
    result = subprocess.run(
        [sys.executable, "-m", "gate0.cli", "preflight", "--run", str(run),
         "--config", str(config_path), "--input-root", str(tmp_path),
         "--output-root", str(tmp_path), "--run-id", "run-1"],
        cwd=ROOT, text=True, capture_output=True, env=env)

    assert result.returncode == 20, (result.returncode, result.stdout, result.stderr)
    assert "Traceback" not in result.stderr, result.stderr
    payload = json.loads(result.stdout)
    assert payload == {"command": "preflight", "status": "BLOCKED_PREREQUISITE",
                       "reason": SANDBOX_ATTESTATION_REFUSAL}
    assert "sandbox" not in json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    assert json.loads((run / "runtime_and_failure_ledger.json").read_text(encoding="utf-8"))["events"] == []


def test_preflight_cli_refuses_a_transport_whose_policy_disagrees_with_config(tmp_path):
    """A canonical config plus a transport whose mounts drift is SANDBOX_ATTESTATION."""
    config_path = tmp_path / "config-valid.json"
    config_path.write_text(CONFIG_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    sandbox = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    drifted = SandboxAttestation(
        sandbox["bwrap_path"], sandbox["bwrap_version"], sandbox["bwrap_digest"],
        sandbox["interpreter_path"], sandbox["interpreter_version"], sandbox["interpreter_digest"],
        (*tuple(sandbox["read_only_mounts"]), "/etc"),
        tuple(sandbox["writable_mounts"]), bool(sandbox["clearenv"]), bool(sandbox["net_unshared"]),
        bool(sandbox["child_network_sentinel"]), sandbox["argv_digest"], sandbox["mount_policy_digest"])
    run = _preflight_run_dir(tmp_path)
    result = subprocess.run(
        [sys.executable, "-m", "gate0.cli", "preflight", "--run", str(run),
         "--config", str(config_path), "--input-root", str(tmp_path),
         "--output-root", str(tmp_path), "--run-id", "run-1"],
        cwd=ROOT, text=True, capture_output=True,
        env=_preflight_env(launcher.encode_attestation(drifted)))

    assert result.returncode == 20, (result.returncode, result.stdout, result.stderr)
    assert "Traceback" not in result.stderr, result.stderr
    payload = json.loads(result.stdout)
    assert payload == {"command": "preflight", "status": "BLOCKED_PREREQUISITE",
                       "reason": SANDBOX_ATTESTATION_REFUSAL}
    assert "sandbox" not in json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    assert json.loads((run / "runtime_and_failure_ledger.json").read_text(encoding="utf-8"))["events"] == []
