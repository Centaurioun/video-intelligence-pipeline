"""Single-source launcher policy materialisation and sandbox attestation transport."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

try:  # pragma: no cover - POSIX-only hardening (Gate-0 runs under bwrap)
    import resource as _resource
except ImportError:  # pragma: no cover
    _resource = None

from gate0.canonical_json import canonical_text
from gate0.identity import digest_json, opaque_id, validate_digest

NOT_OBSERVED_VERSION = "NOT_OBSERVED"
SYNTHETIC_VERSION = "synthetic"
#: Bound for every host-observation ``--version`` probe (F-SANDBOX-003).  The
#: probed path is config-declared, untrusted data; a launcher/interpreter whose
#: ``--version`` never returns must not stall the preflight boundary.  A probe
#: that exceeds this bound is ``NOT_OBSERVED``, never a fabricated observation.
BINARY_PROBE_TIMEOUT_SECONDS = 30.0
#: Hard BYTE bound for every host-observation ``--version`` probe (V-ST-001).
#: The time bound alone left the probe unbounded in bytes: ``capture_output=True``
#: buffered the child's entire stdout in memory and the whole first line was
#: persisted as ``manifest.sandbox.<role>_version`` (measured: a 268,436,605-byte
#: manifest and 1.23 GB RSS from a 256 MiB emission, extrapolating to ~7.5 GB of
#: output inside the 30 s bound).  ``--version`` output is realistically a few
#: hundred bytes, so this cap is generous; anything beyond it is refused or
#: truncated, never buffered.
BINARY_PROBE_OUTPUT_LIMIT_BYTES = 64 * 1024

ARGV_TEMPLATE = (
    "/usr/bin/bwrap", "--die-with-parent", "--unshare-net", "--clearenv",
    "--ro-bind", "REPO_ROOT", "REPO_ROOT", "--ro-bind", "INPUT_ROOT", "INPUT_ROOT",
    "--bind", "OUTPUT_ROOT", "OUTPUT_ROOT", "--dev", "/dev", "--proc", "/proc",
    "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib",
    "--ro-bind", "/lib64", "/lib64", "--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache",
    "--chdir", "REPO_ROOT", "--setenv", "PATH", "/usr/bin:/bin",
    "--setenv", "PYTHONNOUSERSITE", "1", "--setenv", "PYTHONPATH", "REPO_ROOT/src",
    "--setenv", "GATE0_CHILD_NETWORK_SENTINEL", "1", "--setenv",
    "GATE0_SANDBOX_ATTESTATION_JSON", "ATTESTATION_JSON", "--", "/usr/bin/python3.11",
    "-m", "gate0.cli", "STAGE", "--run", "RUN_DIR", "--config",
    "config/gate0/default.json", "--input-root", "INPUT_ROOT", "--output-root",
    "OUTPUT_ROOT", "--run-id", "RUN_ID",
)
MOUNT_POLICY = (
    {"mode": "ro", "source": "REPO_ROOT", "target": "REPO_ROOT"},
    {"mode": "ro", "source": "INPUT_ROOT", "target": "INPUT_ROOT"},
    {"mode": "rw", "source": "OUTPUT_ROOT", "target": "OUTPUT_ROOT"},
    {"mode": "dev", "target": "/dev"}, {"mode": "proc", "target": "/proc"},
    {"mode": "ro", "source": "/usr", "target": "/usr"},
    {"mode": "ro", "source": "/lib", "target": "/lib"},
    {"mode": "ro", "source": "/lib64", "target": "/lib64"},
    {"mode": "ro", "source": "/etc/ld.so.cache", "target": "/etc/ld.so.cache"},
)

def expected_argv_digest() -> str:
    return digest_json(ARGV_TEMPLATE)

def expected_mount_policy_digest() -> str:
    return digest_json(MOUNT_POLICY)

def build_bwrap_argv(context: Mapping[str, object], attestation_json: str) -> tuple[str, ...]:
    """Materialise the only supported launcher shape from run inputs."""
    required = ("repo_root", "input_root", "output_root", "run_id", "run_dir", "stage")
    if any(key not in context or not str(context[key]) for key in required):
        raise ValueError("launcher context is incomplete")
    values = {"REPO_ROOT": str(context["repo_root"]), "INPUT_ROOT": str(context["input_root"]),
              "OUTPUT_ROOT": str(context["output_root"]), "RUN_ID": str(context["run_id"]),
              "RUN_DIR": str(context["run_dir"]), "STAGE": str(context["stage"]),
              "ATTESTATION_JSON": attestation_json,
              "REPO_ROOT/src": str(context["repo_root"]) + "/src"}
    return tuple(values.get(token, token) for token in ARGV_TEMPLATE)

def normalize_actual_argv(actual_argv: tuple[str, ...] | list[str], context: Mapping[str, object]) -> tuple[str, ...]:
    """Normalize only dynamic slots at their contract-defined positions.

    Dynamic values are deliberately not replaced globally: a run value appearing
    in a flag or a literal argument is an unexpected launcher shape and must
    remain visible to the exact-template check.
    """
    if len(actual_argv) != len(ARGV_TEMPLATE):
        raise ValueError("SANDBOX_ATTESTATION")
    dynamic = {"REPO_ROOT": str(context["repo_root"]), "INPUT_ROOT": str(context["input_root"]),
               "OUTPUT_ROOT": str(context["output_root"]), "RUN_ID": str(context["run_id"]),
               "RUN_DIR": str(context["run_dir"]), "STAGE": str(context["stage"])}
    normalized: list[str] = []
    for actual, expected in zip(actual_argv, ARGV_TEMPLATE):
        actual = str(actual)
        if expected in dynamic:
            if actual != dynamic[expected]:
                raise ValueError("SANDBOX_ATTESTATION")
            normalized.append(expected)
        elif expected == "REPO_ROOT/src":
            if actual != dynamic["REPO_ROOT"] + "/src":
                raise ValueError("SANDBOX_ATTESTATION")
            normalized.append(expected)
        elif expected == "ATTESTATION_JSON":
            if not actual:
                raise ValueError("SANDBOX_ATTESTATION")
            normalized.append(expected)
        elif actual != expected:
            raise ValueError("SANDBOX_ATTESTATION")
        else:
            normalized.append(expected)
    return tuple(normalized)

def derive_normalized_mount_policy(actual_argv: tuple[str, ...] | list[str], context: Mapping[str, object]) -> tuple[dict[str, str], ...]:
    norm = normalize_actual_argv(tuple(actual_argv), context)
    mounts: list[dict[str, str]] = []
    i = 0
    while i < len(norm):
        if norm[i] in ("--ro-bind", "--bind"):
            if i + 2 >= len(norm): raise ValueError("malformed mount")
            mounts.append({"mode": "ro" if norm[i] == "--ro-bind" else "rw", "source": norm[i+1], "target": norm[i+2]}); i += 3
        elif norm[i] in ("--dev", "--proc"):
            if i + 1 >= len(norm): raise ValueError("malformed mount")
            mounts.append({"mode": norm[i][2:], "target": norm[i+1]}); i += 2
        else: i += 1
    return tuple(mounts)

BINARY_PATH_REFUSAL = "SANDBOX_BINARY_PATH"
BINARY_IDENTITY_REFUSAL = "SANDBOX_BINARY_IDENTITY"
BINARY_IDENTITY_NOT_OBSERVED_REFUSAL = "SANDBOX_BINARY_IDENTITY_NOT_OBSERVED"
BINARY_IDENTITY_MIXED_REFUSAL = "SANDBOX_BINARY_IDENTITY_MIXED"
#: OWNER RULING ``UNCHECKABLE_CONFIGURED_BINARY=BLOCKED_PREREQUISITE``: the
#: configured path cannot be resolved/observed on this host, so nothing can
#: witness the declaration.  It is a NAMED prerequisite refusal, never a reason
#: to admit a substitute.
BINARY_CONFIGURED_UNAVAILABLE_REFUSAL = "SANDBOX_CONFIGURED_BINARY_UNAVAILABLE"
ZERO_DIGEST = "0" * 64

#: Per-binary binding outcomes.
BIND_BOUND = "bound"
BIND_SYNTHETIC = "synthetic"
BIND_SHAPE_BOUND = "shape_bound"
BIND_NOT_OBSERVED = "not_observed"
BIND_OBSERVED = "observed"
BIND_UNWITNESSABLE = "unwitnessable"

#: Each declared binary is (role, config path key, config version key, config digest key).
DECLARED_BINARIES = (
    ("bwrap", "bwrap_path", "bwrap_version", "bwrap_digest"),
    ("interpreter", "interpreter_path", "interpreter_version", "interpreter_digest"),
)


def _sha256_file(path: Path) -> str:
    """Stream a file's SHA-256 so no size of binary is ever held in memory.

    The previous ``path.read_bytes()`` form slurped the whole config-nominated
    file into memory before hashing it (V-ST-001's unbounded-read sibling).  The
    digest is byte-identical; only the peak memory changes.
    """
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _child_file_size_limiter(limit_bytes: int) -> Callable[[], None]:
    """Return the ``preexec_fn`` that caps how many bytes the child may write.

    This MUST be a factory: the returned callable runs in the forked CHILD, so
    the probe's stdout temporary FILE is un-growable past ``limit_bytes`` and a
    child that floods stdout is stopped by the kernel at the cap instead of
    filling memory or disk for the whole time bound.  Calling the limiter in the
    parent would lower the PARENT's own ``RLIMIT_FSIZE`` (a real regression this
    lane hit and pinned), which is why the body is nested here and only ever
    reached through ``preexec_fn``.  Platforms without ``resource`` simply skip
    it; the parent-side bounded read still caps what is retained.
    """
    def _limit_child_file_size() -> None:
        if _resource is None:  # pragma: no cover - non-POSIX
            return
        try:
            _resource.setrlimit(_resource.RLIMIT_FSIZE, (limit_bytes, limit_bytes))
        except (OSError, ValueError):  # pragma: no cover - defensive
            return

    return _limit_child_file_size


def probe_stdout_bounded(argv: Sequence[str], *, limit_bytes: int = BINARY_PROBE_OUTPUT_LIMIT_BYTES,
                         timeout_seconds: float) -> bytes | None:
    """Run one host-observation probe with BOTH a time bound and a byte bound.

    Returns at most ``limit_bytes`` of the child's stdout, or ``None`` when the
    probe is unusable: a spawn failure, a non-zero exit, a child that outlives
    ``timeout_seconds``, or an empty capture.  ``stderr`` is discarded instead of
    captured so unbounded stderr cannot accumulate either, and stdout goes to a
    size-capped temporary file rather than an unbounded ``capture_output=True``
    buffer, so nothing here retains more than the cap.

    ``timeout_seconds`` is a REQUIRED keyword: the callers' module-level
    ``BINARY_PROBE_TIMEOUT_SECONDS`` is deliberately re-read at call time so a
    test (or a future policy) can rebind it without the probe capturing a stale
    default.
    """
    argv = [str(item) for item in argv]
    with tempfile.TemporaryFile() as sink:
        try:
            completed = subprocess.run(argv, shell=False, stdout=sink,
                                       stderr=subprocess.DEVNULL,
                                       timeout=timeout_seconds,
                                       preexec_fn=_child_file_size_limiter(limit_bytes))
        except (OSError, subprocess.SubprocessError):
            return None
        if completed.returncode != 0:
            return None
        output = completed.stdout
        if output is None:
            try:
                sink.seek(0)
                output = sink.read(limit_bytes)
            except (OSError, ValueError):
                return None
    if not isinstance(output, (bytes, bytearray)) or not output:
        return None
    return bytes(output[:limit_bytes])


def probe_binary_command_identity(path: Path) -> tuple[str, str]:
    """Observe one declared binary without ever building a shell command.

    ``path`` is config-declared and attestation-transported data, so it reaches
    the OS as exactly one argv element with ``shell=False``: no shell exists to
    split on ``;``, ``&&``, ``$()``, backticks, quotes or newlines. A missing
    file raises ``OSError``; a present but non-executable file, an empty first
    stdout line, or a failed/non-zero probe is deterministically ``NOT_OBSERVED``.

    The probe is bounded in TIME by ``BINARY_PROBE_TIMEOUT_SECONDS``: a binary
    whose ``--version`` does not return in time is ``NOT_OBSERVED`` as well (a
    ``subprocess.TimeoutExpired`` is a ``SubprocessError``), so an unresponsive
    config-nominated executable fails closed into the named prerequisite refusal
    instead of hanging the caller forever.

    V-ST-001: it is ALSO bounded in BYTES by
    ``BINARY_PROBE_OUTPUT_LIMIT_BYTES`` via :func:`probe_stdout_bounded`, so a
    binary that floods stdout can neither inflate the caller's memory nor the
    persisted ``manifest.sandbox.<role>_version``.
    """
    if not path.is_file():
        raise OSError(str(path))
    digest = _sha256_file(path)
    if not os.access(path, os.X_OK):
        return NOT_OBSERVED_VERSION, digest
    output = probe_stdout_bounded([str(path), "--version"],
                                  timeout_seconds=BINARY_PROBE_TIMEOUT_SECONDS)
    if output is None:
        return NOT_OBSERVED_VERSION, digest
    try:
        text = output.decode("utf-8")
    except UnicodeDecodeError:
        return NOT_OBSERVED_VERSION, digest
    lines = text.splitlines()
    if not lines:
        return NOT_OBSERVED_VERSION, digest
    return lines[0].strip().removeprefix("Python "), digest


def _observe_declared_binary(path: str, *, binary_probe: Callable[[Path], tuple[str, str]] | None = None) -> tuple[str, str]:
    """Re-observe one declared binary; an absent path is ``NOT_OBSERVED``.

    ``probe_binary_command_identity`` refuses an absent file with ``OSError``;
    the binding contract reports that as a never-observed identity so callers
    can fail closed with a named refusal instead of propagating an error.

    ``binary_probe`` is the explicit **test-only injection seam** (see
    ``attestation_identity_refusal``); production callers never pass it, so
    ``None`` always means "observe this host for real".
    """
    probe = probe_binary_command_identity if binary_probe is None else binary_probe
    try:
        return probe(Path(path))
    except (OSError, ValueError):
        return NOT_OBSERVED_VERSION, ""


def _bind_declared_binary(attestation: Any, config: Mapping[str, object],
                          spec: tuple[str, str, str, str], *,
                          binary_probe: Callable[[Path], tuple[str, str]] | None = None) -> tuple[str | None, str]:
    """Bind ONE declared binary to config, then re-observe it when it is real.

    Returns ``(refusal_or_None, mode)`` where mode is one of ``bound`` (the
    declaration disagrees with config), ``synthetic`` (the local/synthetic
    transport marker for THIS binary), ``shape_bound`` (a real marker whose
    config-declared identity is still a placeholder digest), ``not_observed``
    (never observed by declaration), ``observed`` (re-observed here and
    matching) or ``unwitnessable`` (the configured path cannot be observed on
    this host, so the declaration cannot be accepted at all).

    Path, version and digest are compared against the config *before* any host
    probe, because a self-declared identity is not evidence.

    ``PRODUCTION_PATH_BINDING=UNCONDITIONAL_CONFIG_PATH_IDENTITY``: the declared
    path must EQUAL the configured path, with no conditional bypass.  When the
    config declares a checkable path, any other path is ``SANDBOX_BINARY_PATH``.
    When the configured path cannot be resolved/observed on this host, a
    self-evidencing substitute -- the V1-001 attack -- is
    ``SANDBOX_CONFIGURED_BINARY_UNAVAILABLE`` (a named ``BLOCKED_PREREQUISITE``)
    rather than accepted launcher identity.  Only the explicit local/synthetic
    transport marker, which carries no host identity at all, keeps its
    path-bound shape-only binding.
    """
    role, path_key, version_key, digest_key = spec
    declared_path = str(getattr(attestation, f"{role}_path"))
    declared_version = str(getattr(attestation, f"{role}_version"))
    declared_digest = str(getattr(attestation, f"{role}_digest"))
    configured_path = str(config[path_key])
    configured_version = str(config[version_key])
    configured_digest = str(config[digest_key])
    if declared_version == SYNTHETIC_VERSION or configured_version == SYNTHETIC_VERSION:
        # The local/synthetic transport marker is scoped to THIS binary only: it
        # carries no host identity, so the config path is its only binding. It
        # keeps the pre-existing shape-and-path-only binding and never excuses
        # the other binary's real identity.
        if declared_path != configured_path:
            return BINARY_PATH_REFUSAL, BIND_BOUND
        return None, BIND_SYNTHETIC
    # Whether the CONFIG's own declared binary can be resolved on this host.
    # This is the fact the old conditional path binding used to skip binding
    # over; under the ruling it decides the NAME of the refusal, never whether
    # a substitute may be accepted.
    configured_path_resolvable = Path(configured_path).is_file()
    version_declared = configured_version not in (SYNTHETIC_VERSION, NOT_OBSERVED_VERSION)
    digest_declared = configured_digest not in ("", ZERO_DIGEST)
    observed: tuple[str, str] | None = None

    def observation() -> tuple[str, str]:
        nonlocal observed
        if observed is None:
            observed = _observe_declared_binary(declared_path, binary_probe=binary_probe)
        return observed

    self_evidenced = False
    if declared_version not in (SYNTHETIC_VERSION, NOT_OBSERVED_VERSION):
        observed_version, observed_digest = observation()
        self_evidenced = (observed_version == declared_version
                          and observed_digest == declared_digest)
    if declared_path != configured_path:
        if configured_path_resolvable or (not self_evidenced and (version_declared or digest_declared)):
            return BINARY_PATH_REFUSAL, BIND_BOUND
        if self_evidenced:
            # The declared path is not the configured path AND the configured
            # path cannot be witnessed here, so the substitute's own
            # self-reported identity is the only evidence for it. That is
            # exactly the V1-001 hole: fail closed with the named prerequisite.
            return BINARY_CONFIGURED_UNAVAILABLE_REFUSAL, BIND_UNWITNESSABLE
        # Neither side is self-evidencing: fall through to the identity and
        # never-observed checks below, which refuse this declaration.
    if version_declared and declared_version != configured_version:
        return BINARY_PATH_REFUSAL, BIND_BOUND
    if digest_declared and declared_digest != configured_digest:
        return BINARY_PATH_REFUSAL, BIND_BOUND
    if declared_version == NOT_OBSERVED_VERSION:
        return BINARY_IDENTITY_NOT_OBSERVED_REFUSAL, BIND_NOT_OBSERVED
    if (declared_digest in ("", ZERO_DIGEST) and configured_digest in ("", ZERO_DIGEST)
            and declared_version == configured_version):
        # The config itself still declares a placeholder digest for this role, so
        # the declaration is only the frozen shape-bound transport (the
        # local/synthetic interpreter): bind its shape and claim nothing beyond
        # it. Any other real version is treated as a real observation and
        # re-observed below.
        if declared_path != configured_path:
            return BINARY_PATH_REFUSAL, BIND_BOUND
        return None, BIND_SHAPE_BOUND
    observed_version, observed_digest = observation()
    if observed_version != declared_version or observed_digest != declared_digest:
        return BINARY_IDENTITY_REFUSAL, BIND_OBSERVED
    if declared_path != configured_path:
        # Defence in depth: acceptance is only ever for the configured path.
        return BINARY_PATH_REFUSAL, BIND_BOUND
    return None, BIND_OBSERVED


def combine_binding_outcomes(outcomes: list[tuple[str | None, str]]) -> str | None:
    """Reduce the per-binary binding outcomes to a single named refusal or None.

    Refusals keep their own specific name and are ordered by specificity: a
    config-binding mismatch outranks a host re-observation mismatch, which
    outranks an unobservable declaration, which outranks an unwitnessable
    configured path. Otherwise a mix of a synthetic side and a fully
    re-observed side is the mixed-claim refusal; two synthetic sides and two
    observed sides are accepted.
    """
    priority = (BIND_BOUND, BIND_OBSERVED, BIND_NOT_OBSERVED, BIND_UNWITNESSABLE)
    for mode in priority:
        for refusal, observed_mode in outcomes:
            if refusal is not None and observed_mode == mode:
                return refusal
    modes = {mode for _refusal, mode in outcomes}
    if BIND_SYNTHETIC in modes and BIND_OBSERVED in modes:
        return BINARY_IDENTITY_MIXED_REFUSAL
    return None


def attestation_identity_refusal(
    attestation: Any,
    config: Mapping[str, object],
    *,
    hermetic_binary_probe: Callable[[Path], tuple[str, str]] | None = None,
) -> str | None:
    """Fail closed unless each declared binary binds to config, per binary.

    The local/synthetic marker is scoped to the ONE binary that carries it; the
    other binary must still bind path/version/digest to ``config.sandbox`` and,
    when it declares a real observation, be re-observed on this host. A mixed
    claim (one side synthetic, the other real-observed) is a named refusal.

    ``hermetic_binary_probe`` is an **explicit, keyword-only, test-only
    injection seam** for hermetic fixtures whose configured binaries cannot be
    materialised on disk.  It defaults to ``None`` and is never supplied by a
    production caller (``gate0.cli`` passes exactly
    ``(attestation, sandbox_config)``), and it cannot weaken the production
    path: path equality against the configured path is enforced before -- and
    independently of -- any observation, so the seam can witness an identity
    but can never admit a substitute path.  It is also unreachable from
    configuration: config is JSON data and no JSON key is ever read as a
    callable.
    """
    try:
        outcomes = [_bind_declared_binary(attestation, config, spec,
                                          binary_probe=hermetic_binary_probe)
                    for spec in DECLARED_BINARIES]
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError):
        return BINARY_IDENTITY_REFUSAL
    return combine_binding_outcomes(outcomes)


def unobserved_identity_claim(attestation: Any) -> bool:
    """True when a binary is declared never observed with a placeholder digest.

    A never-observed declaration carrying an all-zero digest is a placeholder,
    not an observation, so it must fail closed instead of succeeding by shape.
    """
    for role, _path_key, _version_key, _digest_key in DECLARED_BINARIES:
        version = str(getattr(attestation, f"{role}_version", ""))
        digest = str(getattr(attestation, f"{role}_digest", ""))
        if version == NOT_OBSERVED_VERSION and digest in ("", ZERO_DIGEST):
            return True
    return False


def validate_launch_policy(actual_argv: tuple[str, ...] | list[str], context: Mapping[str, object], sandbox_config: Mapping[str, object]) -> tuple[str, str]:
    normalized = normalize_actual_argv(tuple(actual_argv), context)
    if normalized != ARGV_TEMPLATE: raise ValueError("SANDBOX_ATTESTATION")
    mounts = derive_normalized_mount_policy(tuple(actual_argv), context)
    if mounts != MOUNT_POLICY: raise ValueError("SANDBOX_ATTESTATION")
    argv_digest, mount_digest = digest_json(normalized), digest_json(mounts)
    if sandbox_config.get("argv_digest") != argv_digest or sandbox_config.get("mount_policy_digest") != mount_digest:
        raise ValueError("SANDBOX_ATTESTATION")
    return argv_digest, mount_digest

def build_launcher_attestation(
    sandbox_config: Mapping[str, object], *, argv_digest: str, mount_policy_digest: str,
    binary_probe: Callable[[Path], tuple[str, str]]
) -> Any:
    from gate0.stages.preflight import SandboxAttestation
    if (sandbox_config.get("argv_digest") != argv_digest
            or sandbox_config.get("mount_policy_digest") != mount_policy_digest):
        raise ValueError("SANDBOX_ATTESTATION")
    bp, bd = binary_probe(Path(str(sandbox_config["bwrap_path"])))
    ip, idigest = binary_probe(Path(str(sandbox_config["interpreter_path"])))
    return SandboxAttestation(str(sandbox_config["bwrap_path"]), bp, bd, str(sandbox_config["interpreter_path"]), ip, idigest,
      tuple(sandbox_config["read_only_mounts"]), tuple(sandbox_config["writable_mounts"]), bool(sandbox_config["clearenv"]),
      bool(sandbox_config["net_unshared"]), bool(sandbox_config["child_network_sentinel"]),
      argv_digest, mount_policy_digest)


def prepare_validated_launch(
    context: Mapping[str, object], sandbox_config: Mapping[str, object], *,
    binary_probe: Callable[[Path], tuple[str, str]],
) -> tuple[tuple[str, ...], Any]:
    """Validate the final launcher and bind its observed policy to attestation."""
    placeholder_argv = build_bwrap_argv(context, "ATTESTATION_JSON")
    observed_argv_digest, observed_mount_digest = validate_launch_policy(
        placeholder_argv, context, sandbox_config
    )
    attestation = build_launcher_attestation(
        sandbox_config,
        argv_digest=observed_argv_digest,
        mount_policy_digest=observed_mount_digest,
        binary_probe=binary_probe,
    )
    final_argv = build_bwrap_argv(context, encode_attestation(attestation))
    final_argv_digest, final_mount_digest = validate_launch_policy(
        final_argv, context, sandbox_config
    )
    if not (final_argv_digest == attestation.argv_digest == sandbox_config.get("argv_digest")):
        raise ValueError("SANDBOX_ATTESTATION")
    if not (final_mount_digest == attestation.mount_policy_digest == sandbox_config.get("mount_policy_digest")):
        raise ValueError("SANDBOX_ATTESTATION")
    return final_argv, attestation


def launch(
    context: Mapping[str, object], sandbox_config: Mapping[str, object], *,
    binary_probe: Callable[[Path], tuple[str, str]],
    execv: Callable[[str, list[str]], object],
) -> None:
    """Execute exactly the final argv that passed policy validation."""
    final_argv, _attestation = prepare_validated_launch(
        context, sandbox_config, binary_probe=binary_probe
    )
    execv(final_argv[0], list(final_argv))

def encode_attestation(attestation: Any) -> str:
    return canonical_text(attestation.to_dict(), trailing_lf=False)

def decode_attestation(value: str) -> Any:
    from gate0.stages.preflight import SandboxAttestation
    if not isinstance(value, str): raise ValueError("SANDBOX_ATTESTATION")
    try: obj = json.loads(value)
    except (TypeError, json.JSONDecodeError) as exc: raise ValueError("SANDBOX_ATTESTATION") from exc
    if canonical_text(obj, trailing_lf=False) != value: raise ValueError("SANDBOX_ATTESTATION")
    att = SandboxAttestation.from_mapping(obj)
    if att.argv_digest != expected_argv_digest() or att.mount_policy_digest != expected_mount_policy_digest(): raise ValueError("SANDBOX_ATTESTATION")
    return att

def sentinel_ledger_events(*, run_id: str, attempt_id: str, policy_decision_id: str, egress_manifest_digest: str, now: str) -> tuple[dict[str, object], ...]:
    validate_digest(egress_manifest_digest)
    return tuple({"event_id": opaque_id("egress", {"attempt": attempt_id, "tool": "child-network-sentinel", "destination": d, "timestamp": now}),
      "attempt_id": attempt_id, "policy_decision_id": policy_decision_id, "tool_identity": "child-network-sentinel", "timestamp": now,
      "decision": "DENY", "outcome": "BLOCKED", "destination": d, "protocol": p, "attempted_bytes": 1, "transmitted_bytes": 0, "payload": None}
      for p, d in (("DNS", "dns://sentinel.invalid"), ("HTTP_PROXY", "http://proxy.invalid"), ("PROVIDER", "https://provider.invalid"), ("LOOPBACK", "http://127.0.0.1")))

def main() -> None:
    """Materialise and immediately execute the validated final launcher."""
    if len(sys.argv) != 7:
        raise SystemExit(20)
    repo, inp, out, run_id, stage, run_dir = sys.argv[1:]
    config_path = Path(repo) / "config/gate0/default.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))["sandbox"]
    context = {"repo_root": repo, "input_root": inp, "output_root": out, "run_id": run_id, "stage": stage, "run_dir": run_dir}
    # The declared path is exec'd directly as one argv element; no shell exists
    # to interpret metacharacters inside a config or transport supplied path.
    launch(context, config, binary_probe=probe_binary_command_identity, execv=os.execv)

if __name__ == "__main__":
    try: main()
    except Exception as exc:
        print("SANDBOX_ATTESTATION", file=sys.stderr)
        raise SystemExit(20) from exc
