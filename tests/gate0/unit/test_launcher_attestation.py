from __future__ import annotations

import copy
import hashlib
import json
import sys
import time
import tracemalloc
from dataclasses import replace
from pathlib import Path

import pytest

import gate0.launcher_attestation as launcher

ROOT = Path(__file__).resolve().parents[3]
CONFIG = json.loads((ROOT / "config/gate0/default.json").read_text())["sandbox"]
CONTEXT = {
    "repo_root": "/repo",
    "input_root": "/input",
    "output_root": "/output",
    "run_id": "run-1",
    "run_dir": "/output/run-1",
    "stage": "preflight",
}


def valid_argv(attestation_json: str = "{}") -> list[str]:
    return list(launcher.build_bwrap_argv(CONTEXT, attestation_json))


def assert_policy_rejects(argv: list[str], config: dict[str, object] | None = None) -> None:
    with pytest.raises(ValueError, match="SANDBOX_ATTESTATION"):
        launcher.validate_launch_policy(argv, CONTEXT, CONFIG if config is None else config)


def fake_binary_probe(path: Path) -> tuple[str, str]:
    return ("synthetic", "a" * 64)


def test_rejects_security_flag_drift():
    argv = valid_argv()
    argv.remove("--unshare-net")
    assert_policy_rejects(argv)


def test_rejects_mount_mode_drift():
    argv = valid_argv()
    i = argv.index("--ro-bind")
    argv[i] = "--bind"
    assert_policy_rejects(argv)


def test_rejects_mount_order_drift():
    argv = valid_argv()
    first = argv.index("--ro-bind")
    second = argv.index("--ro-bind", first + 1)
    first_triplet = argv[first:first + 3]
    second_triplet = argv[second:second + 3]
    argv[first:first + 3] = second_triplet
    argv[second:second + 3] = first_triplet
    assert_policy_rejects(argv)


def test_rejects_environment_binding_drift():
    argv = valid_argv()
    i = argv.index("PYTHONPATH")
    argv[i + 1] = "/unexpected"
    assert_policy_rejects(argv)


def test_rejects_interpreter_invocation_drift():
    argv = valid_argv()
    i = argv.index("/usr/bin/python3.11")
    argv[i] = "/usr/bin/python3.12"
    assert_policy_rejects(argv)


def test_rejects_cli_argument_shape_drift():
    argv = valid_argv()
    i = argv.index("--run")
    argv[i] = "--runtime-dir"
    assert_policy_rejects(argv)


def test_rejects_config_bound_argv_digest_drift():
    config = copy.deepcopy(CONFIG)
    config["argv_digest"] = "0" * 64
    assert_policy_rejects(valid_argv(), config)


def test_rejects_config_bound_mount_digest_drift():
    config = copy.deepcopy(CONFIG)
    config["mount_policy_digest"] = "0" * 64
    assert_policy_rejects(valid_argv(), config)


def test_prepare_validated_launch_binds_final_observed_digests_to_transported_attestation():
    final_argv, attestation = launcher.prepare_validated_launch(
        CONTEXT, CONFIG, binary_probe=fake_binary_probe
    )
    observed_argv, observed_mount = launcher.validate_launch_policy(
        final_argv, CONTEXT, CONFIG
    )
    assert observed_argv == attestation.argv_digest == CONFIG["argv_digest"]
    assert observed_mount == attestation.mount_policy_digest == CONFIG["mount_policy_digest"]


def test_prepare_validated_launch_rejects_attestation_digest_mismatch(monkeypatch):
    real_builder = launcher.build_launcher_attestation

    def bad_builder(*args, **kwargs):
        attestation = real_builder(*args, **kwargs)
        return replace(attestation, argv_digest="f" * 64)

    monkeypatch.setattr(launcher, "build_launcher_attestation", bad_builder)
    with pytest.raises(ValueError, match="SANDBOX_ATTESTATION"):
        launcher.prepare_validated_launch(CONTEXT, CONFIG, binary_probe=fake_binary_probe)


def slow_executable(tmp_path: Path, *, sleep_seconds: int, version_line: str) -> Path:
    """A config-nominated executable that answers late but answers ``--version``."""
    script = tmp_path / "slow-launcher"
    script.write_text(
        f"#!/bin/sh\nsleep {sleep_seconds}\necho '{version_line}'\n", encoding="utf-8"
    )
    script.chmod(0o755)
    return script


def test_probe_binary_command_identity_times_out_to_not_observed(tmp_path, monkeypatch):
    """F-SANDBOX-003: a never-returning ``--version`` must not stall preflight.

    ``probe_binary_command_identity`` is the host-observation probe on the
    production preflight path.  A config-nominated executable is untrusted input:
    if its ``--version`` never returns, the probe must give up within its bound
    and return the explicit ``NOT_OBSERVED`` outcome -- never a fabricated
    observation -- so the caller can emit the named
    ``SANDBOX_CONFIGURED_BINARY_UNAVAILABLE`` refusal instead of hanging forever.
    """
    script = slow_executable(tmp_path, sleep_seconds=2, version_line="bwrap 0.8.0")
    digest = hashlib.sha256(script.read_bytes()).hexdigest()
    monkeypatch.setattr(launcher, "BINARY_PROBE_TIMEOUT_SECONDS", 0.25, raising=False)

    started = time.monotonic()
    version, observed_digest = launcher.probe_binary_command_identity(script)
    elapsed = time.monotonic() - started

    assert version == launcher.NOT_OBSERVED_VERSION
    # The digest is still a real observation of the file; only the version
    # observation is refused, and nothing about the late process is guessed.
    assert observed_digest == digest
    assert elapsed < 1.0, f"probe was not bounded by its timeout: {elapsed:.2f}s"


# ---------------------------------------------------------------------------
# V-ST-001 - the probe is bounded in BYTES as well as in TIME
# ---------------------------------------------------------------------------

#: The explicit cap this lane pins.  A ``--version`` line is realistically a few
#: hundred bytes; anything beyond a small fixed budget is refused or truncated.
PROBE_OUTPUT_CAP = 64 * 1024
FLOOD_BYTES = 16 * 1024 * 1024


def flooding_executable(tmp_path: Path, *, total_bytes: int = FLOOD_BYTES,
                        ignore_file_limit_signal: bool = False) -> Path:
    """A real executable whose ``--version`` emits far more than a probe may keep.

    V-ST-001: the pre-repair probe used ``capture_output=True`` (buffering the
    child's ENTIRE stdout in memory) and then persisted the whole first line as
    ``manifest.sandbox.<role>_version``. The fresh re-attack lane measured a
    268,436,605-byte manifest and 1.23 GB RSS from a 256 MiB emission, and
    extrapolated ~7.5 GB of output inside the 30 s time bound.

    ``ignore_file_limit_signal`` makes the child ignore ``SIGXFSZ`` so its write
    fails with ``EFBIG`` instead of killing it: that exercises the
    "truncated-but-honest line" branch, where the byte bound must come from the
    parent-side capped read rather than from the kernel killing the flood.
    """
    script = tmp_path / "flood-launcher"
    body = ["import sys"]
    if ignore_file_limit_signal:
        body += ["import signal", "signal.signal(signal.SIGXFSZ, signal.SIG_IGN)"]
        body += ["try:", f"    sys.stdout.write('A' * {total_bytes})",
                 "    sys.stdout.flush()", "except OSError:", "    pass"]
    else:
        body += [f"sys.stdout.write('A' * {total_bytes})"]
    script.write_text(f"#!{sys.executable}\n" + "\n".join(body) + "\n", encoding="utf-8")
    script.chmod(0o755)
    return script


def test_probe_binary_command_identity_bounds_retained_stdout_bytes(tmp_path):
    """A flooding ``--version`` must not inflate the retained version line."""
    script = flooding_executable(tmp_path)
    digest = hashlib.sha256(script.read_bytes()).hexdigest()

    tracemalloc.start()
    try:
        started = time.monotonic()
        version, observed_digest = launcher.probe_binary_command_identity(script)
        elapsed = time.monotonic() - started
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert observed_digest == digest
    assert len(version) <= PROBE_OUTPUT_CAP, (
        f"the probe retained {len(version)} bytes of child output")
    # The bound is an explicit, small constant -- not an incidental by-product.
    assert launcher.BINARY_PROBE_OUTPUT_LIMIT_BYTES == PROBE_OUTPUT_CAP
    # Nothing buffered the flood: peak Python allocation stays a small fraction
    # of what the child emitted.
    assert peak < FLOOD_BYTES // 4, f"the flood was buffered: {peak} bytes peak"
    assert elapsed < 10.0, f"the byte bound did not terminate the flood promptly: {elapsed:.2f}s"


def test_bounded_probe_never_lowers_the_callers_own_file_limit(tmp_path):
    """The byte bound applies to the CHILD only, never to the caller's process.

    A limiter executed in the parent (instead of through ``preexec_fn``) lowers
    the CALLER's own ``RLIMIT_FSIZE``, and every later file write in that process
    fails with ``OSError: [Errno 27] File too large`` -- this lane hit exactly
    that with the verifier-tree copy in
    ``tests/gate0/unit/test_schema_validator_fidelity.py``.  The bound must be
    the child's alone.
    """
    resource = pytest.importorskip("resource")
    before = resource.getrlimit(resource.RLIMIT_FSIZE)
    assert before[0] > PROBE_OUTPUT_CAP, "test host already has a tiny file limit"

    script = flooding_executable(tmp_path, total_bytes=1024 * 1024)
    launcher.probe_binary_command_identity(script)

    assert resource.getrlimit(resource.RLIMIT_FSIZE) == before


def test_probe_stdout_is_capped_even_when_the_child_ignores_the_file_limit(tmp_path):
    """The retained prefix is capped by the probe, not only by the kernel.

    The child ignores ``SIGXFSZ``, so its write fails with ``EFBIG`` and it exits
    successfully with the full 8 MiB still in flight. The probe must retain at
    most the cap (truncated-but-honest) and return promptly.
    """
    script = flooding_executable(tmp_path, total_bytes=8 * 1024 * 1024,
                                 ignore_file_limit_signal=True)
    digest = hashlib.sha256(script.read_bytes()).hexdigest()

    started = time.monotonic()
    version, observed_digest = launcher.probe_binary_command_identity(script)
    elapsed = time.monotonic() - started

    assert observed_digest == digest
    assert len(version) <= PROBE_OUTPUT_CAP, (
        f"the probe retained {len(version)} bytes when the child survived the limit")
    assert elapsed < 10.0, f"the read was not capped promptly: {elapsed:.2f}s"


def test_launch_execs_exact_last_validated_final_argv(monkeypatch):
    validated: list[tuple[str, ...]] = []
    executed: list[tuple[str, ...]] = []
    real_validate = launcher.validate_launch_policy

    def recording_validate(actual_argv, context, sandbox_config):
        result = real_validate(actual_argv, context, sandbox_config)
        validated.append(tuple(actual_argv))
        return result

    def fake_execv(path: str, argv: list[str]) -> None:
        assert path == argv[0]
        executed.append(tuple(argv))

    monkeypatch.setattr(launcher, "validate_launch_policy", recording_validate)
    launcher.launch(
        CONTEXT,
        CONFIG,
        binary_probe=fake_binary_probe,
        execv=fake_execv,
    )

    assert len(validated) >= 2
    assert executed == [validated[-1]]
