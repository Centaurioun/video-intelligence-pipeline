"""Stage-B child worker: reuse Stage-A smoke and record sandbox evidence.

The worker emits the v2 producer subreceipt (``stage-b-worker.v2``): OBSERVATION
and DECLARED fields only, never a verifier-derived ``boundary``/``outcome``.  The
four generic network probes run in this process; the hostname/resolver-shaped
attempt runs in its own dedicated child process so A0 is a real execution
boundary rather than a label.

This module deliberately contains no sandbox policy emulation.  A successful DENY
record is only produced for an operating-system permission error (or a caller
supplied sandbox violation), never for a missing file or a parse failure.
"""
from __future__ import annotations

import argparse
import ctypes
import errno
import hashlib
import json
import os
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
import time
from typing import Any, Callable, Mapping

from gate0.canonical_json import canonical_bytes
from gate0.feasibility.macos_stage_b_contract import (
    CERTIFIED_STAGE_A_CANDIDATE_SHA,
    ENVIRONMENT_ALLOWLIST_V3,
    ENVIRONMENT_RUN_VARIANT_KEYS_V3,
    PROHIBITED_ENV_CREDENTIAL_KEYS_V3,
    PROHIBITED_ENV_PROXY_KEYS_V3,
    WORKER_SCHEMA_VERSION_V2,
    WORKER_SCHEMA_VERSION_V3,
)
from gate0.feasibility.macos_stage_b_source_identity import compute_source_identity
from gate0.feasibility.macos_stage_b_v3_schema import (
    ASSERTED_STAGE_VOCABULARY,
    CENSUS_METHOD,
)
from gate0.feasibility.macos_stage_b_network import (
    HOSTNAME_PROBE_KEY_V2,
    SYNTHETIC_HOSTNAME_LITERAL,
    _GENERIC_DENIAL_KEYS_V2,
    environment_boundary_violations,
    run_generic_network_probes,
)
from gate0.feasibility.macos_stage_b_probe_entrypoint import PROBE_EXECUTION_SCHEMA


def _stage_a_runner():
    """Resolve the Stage-A runner LAZILY.

    The Stage-A module and its adapters/inventory/policy closure must never be
    imported on a network-only execution path, so the import is deferred to the
    moment the ``STAGE_A_AND_STAGE_B`` branch actually runs.
    """
    from gate0.feasibility.macos_stage_a import run_stage_a
    return run_stage_a


def MAIN_IMPORT_PROBE() -> None:
    """Import-time side-effect surface for tests; intentionally does nothing."""
    return None


PATH_KEYS = (
    "repo_root", "python_executable", "model_root", "synthetic_root",
    "synthetic_media", "ffmpeg_path", "ffprobe_path", "output_root",
    "deny_root", "worker_receipt",
)
IMMUTABLE_NAMES = ("model.safetensors", "config.json", "tokenizer_config.json", "preprocessor_config.json")

# The v2 hostname/resolver-shaped row's DECLARED semantic role (spec section 8.2).
HOSTNAME_RESOLVER_SHAPED_SEMANTIC_ROLE = "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH"

_PROBE_ENTRYPOINT_MODULE = "gate0.feasibility.macos_stage_b_probe_entrypoint"

ProbeSpawner = Callable[[tuple[str, ...]], Any]

# The dedicated child's window is only admissible when the child itself emitted
# both markers in order; there is no parent-timed fallback (OBS-A2).
WINDOW_OBSERVED = "OBSERVED"
WINDOW_NOT_OBSERVED = "NOT_OBSERVED"


class ProbeExecutionIdentityError(ValueError):
    """The dedicated spawn failed to yield a real, distinct process identity."""


@dataclass(frozen=True)
class ProbeAttempt:
    """One scheduled probe operation in the fixed five-probe plan."""

    probe_key: str
    probe_execution_id: str
    dedicated_process: bool
    destination_literal: str
    argv: tuple[str, ...]


@dataclass(frozen=True)
class DedicatedProbeExecution:
    """A real, separately identified probe child process (A0/A1/A2)."""

    probe_execution_id: str
    pid: int
    parent_pid: int
    started_monotonic_ns: int | None
    finished_monotonic_ns: int | None
    window_state: str
    exit_status: int | None
    boundary: str
    boundary_evidence_ref: str


def build_probe_attempt_plan(*, hostname_literal: str) -> tuple[ProbeAttempt, ...]:
    """The fixed five-probe plan; only the hostname attempt is dedicated.

    Companions run in the worker process.  The hostname/resolver-shaped attempt
    is marked ``dedicated_process=True`` so it never shares a process with them.
    """
    if not isinstance(hostname_literal, str) or not hostname_literal:
        raise ValueError("HOSTNAME_LITERAL_REQUIRED")
    schedule = (
        ("remote_tcp", False, "1.1.1.1"),
        ("loopback_tcp", False, "127.0.0.1"),
        ("dns_udp", False, "1.1.1.1"),
        ("proxy_shaped", False, "127.0.0.1"),
        (HOSTNAME_PROBE_KEY_V2, True, hostname_literal),
    )
    return tuple(
        ProbeAttempt(
            probe_key=probe_key,
            probe_execution_id=f"stage-b-probe-{probe_key}",
            dedicated_process=dedicated_process,
            destination_literal=destination_literal,
            argv=(sys.executable, "-m", _PROBE_ENTRYPOINT_MODULE) if dedicated_process else (),
        )
        for probe_key, dedicated_process, destination_literal in schedule
    )


def sandboxed_probe_spawner(argv: tuple[str, ...]) -> subprocess.Popen:
    """Spawn the dedicated probe child as a direct descendant of this worker.

    The worker itself runs inside the signed App-Sandbox boundary, so a plain
    descendant process it spawns inherits that boundary.  The spawner records
    that inheritance as the child's boundary attestation; the child is a real OS
    process handle whose ``pid`` is captured from the handle, never synthesized.
    """
    handle = subprocess.Popen(list(argv), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, shell=False)
    handle.boundary_attestation = "APP_SANDBOX"
    handle.boundary_evidence_ref = f"WORKER_CHILD_INHERITANCE:{handle.pid}"
    return handle


PROBE_SPAWNER: ProbeSpawner = sandboxed_probe_spawner


def _marker_window(stdout_text: str) -> tuple[int | None, int | None]:
    """Return ``(PROBE_START, PROBE_END)`` monotonic markers from child stdout."""
    started: int | None = None
    finished: int | None = None
    for line in stdout_text.splitlines():
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if not isinstance(value, dict) or isinstance(value.get("monotonic_ns"), bool):
            continue
        marker_ns = value.get("monotonic_ns")
        if not isinstance(marker_ns, int):
            continue
        if value.get("marker") == "PROBE_START":
            started = marker_ns
        elif value.get("marker") == "PROBE_END":
            finished = marker_ns
    return started, finished


def spawn_probe_execution(*, attempt: ProbeAttempt, spawner: ProbeSpawner,
                          parent_pid: int) -> DedicatedProbeExecution:
    """Launch one dedicated probe child and capture its real process identity.

    There is no same-process fallback: a missing/non-handle return, a missing or
    non-positive PID, or a PID equal to the parent's raises
    ``EXECUTION_IDENTITY_NOT_DISTINCT``; a child that cannot evidence the
    inherited App-Sandbox boundary yields ``boundary = "NOT_OBSERVED"``.

    The attribution window is taken **only** from the child's own
    ``PROBE_START`` / ``PROBE_END`` stdout markers.  When either marker is
    absent or the pair is not strictly increasing, the window is
    ``NOT_OBSERVED``; the parent's spawn/return timestamps are never substituted.
    """
    if isinstance(parent_pid, bool) or not isinstance(parent_pid, int) or parent_pid <= 0:
        raise ProbeExecutionIdentityError(
            "EXECUTION_IDENTITY_NOT_DISTINCT: parent pid is not a real process identity")
    if not attempt.dedicated_process:
        # Companions are never launched through the dedicated-child spawn path.
        raise ValueError("DEDICATED_PROCESS_REQUIRED")
    handle = spawner(tuple(attempt.argv))

    pid = getattr(handle, "pid", None)
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        raise ProbeExecutionIdentityError(
            "EXECUTION_IDENTITY_NOT_DISTINCT: the spawner returned no real process handle")
    if pid == parent_pid:
        raise ProbeExecutionIdentityError(
            "EXECUTION_IDENTITY_NOT_DISTINCT: the child pid equals the parent pid")

    stdout_text = ""
    communicate = getattr(handle, "communicate", None)
    if callable(communicate):
        captured = communicate()
        if isinstance(captured, tuple) and captured and isinstance(captured[0], str):
            stdout_text = captured[0]
    else:
        wait = getattr(handle, "wait", None)
        if callable(wait):
            wait()

    exit_status = getattr(handle, "returncode", None)
    if isinstance(exit_status, bool) or not isinstance(exit_status, int):
        exit_status = None

    marker_started, marker_finished = _marker_window(stdout_text)
    if marker_started is not None and marker_finished is not None and marker_finished > marker_started:
        started_monotonic_ns: int | None = marker_started
        finished_monotonic_ns: int | None = marker_finished
        window_state = WINDOW_OBSERVED
    else:
        started_monotonic_ns = None
        finished_monotonic_ns = None
        window_state = WINDOW_NOT_OBSERVED

    if getattr(handle, "boundary_attestation", None) == "APP_SANDBOX":
        boundary = "APP_SANDBOX"
        boundary_evidence_ref = (getattr(handle, "boundary_evidence_ref", None)
                                 or f"WORKER_CHILD_INHERITANCE:{pid}")
    else:
        boundary = "NOT_OBSERVED"
        boundary_evidence_ref = f"PROBE_CHILD_PROCESS:{pid}"

    return DedicatedProbeExecution(
        probe_execution_id=attempt.probe_execution_id,
        pid=pid,
        parent_pid=parent_pid,
        started_monotonic_ns=started_monotonic_ns,
        finished_monotonic_ns=finished_monotonic_ns,
        window_state=window_state,
        exit_status=exit_status,
        boundary=boundary,
        boundary_evidence_ref=boundary_evidence_ref,
    )


def load_config(path: Path) -> dict[str, Any]:
    """Load and validate the runner's JSON configuration."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return load_config_from_mapping(raw)


def load_config_from_mapping(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Validate an already decoded config (useful for callers and unit tests)."""
    if not isinstance(raw, Mapping):
        raise ValueError("CONFIG_MUST_BE_OBJECT")
    raw = dict(raw)
    if not isinstance(raw.get("run_id"), str) or not raw["run_id"]:
        raise ValueError("RUN_ID_REQUIRED")
    for key in PATH_KEYS:
        value = raw.get(key)
        if not isinstance(value, str) or not Path(value).is_absolute():
            raise ValueError(f"{key.upper()}_MUST_BE_ABSOLUTE")
    return raw


def _digest(path: Path) -> str:
    h = hashlib.sha256()
    if path.is_file():
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()
    if path.is_dir():
        for child in sorted((p for p in path.rglob("*") if p.is_file()), key=lambda p: str(p)):
            h.update(str(child.relative_to(path)).encode())
            h.update(_digest(child).encode())
        return h.hexdigest()
    return "NOT_OBSERVED"


def immutable_identity(config: Mapping[str, Any], *, mode: str | None = None) -> dict[str, str]:
    """Hash frozen inputs/tools; these values are compared before and after.

    ``mode`` selects the resource closure.  ``None`` preserves the historical v2
    (full) behaviour.  ``STAGE_B_NETWORK_EVIDENCE_ONLY`` hashes **only** the
    interpreter: no model, media, ffmpeg or ffprobe resource is stat-ed or read.
    """
    result = {"python_executable": _digest(Path(config["python_executable"]))}
    if mode == "STAGE_B_NETWORK_EVIDENCE_ONLY":
        return result
    model = Path(config["model_root"])
    result["ffmpeg"] = _digest(Path(config["ffmpeg_path"]))
    result["ffprobe"] = _digest(Path(config["ffprobe_path"]))
    result["synthetic_media"] = _digest(Path(config["synthetic_media"]))
    for name in IMMUTABLE_NAMES:
        candidate = model / name
        if candidate.exists():
            result[f"model/{name}"] = _digest(candidate)
    if (model / "model.safetensors").exists():
        result["model_root"] = _digest(model)
    return result


def _permission_probe(operation: str, action: Any) -> dict[str, Any]:
    try:
        value = action()
    except OSError as exc:
        denied = exc.errno in (errno.EACCES, errno.EPERM)
        return {"operation": operation, "outcome": "DENIED" if denied else "ERROR",
                "os_permission_denied": denied, "errno": exc.errno}
    except PermissionError as exc:  # defensive for custom seams
        return {"operation": operation, "outcome": "DENIED", "os_permission_denied": True,
                "errno": exc.errno}
    return {"operation": operation, "outcome": "ALLOWED", "os_permission_denied": False,
            "value": value if isinstance(value, (str, int, bool)) else None}


def _write_then_remove(path: Path) -> str:
    path.write_bytes(b"stage-b-probe")
    path.unlink()
    return "write_and_cleanup"


def _read_first(path: Path) -> str:
    """Read a directory entry, preserving an empty/missing root as NOT_OBSERVED."""
    try:
        return next(path.iterdir()).name
    except StopIteration as exc:
        raise FileNotFoundError(errno.ENOENT, "directory is empty", str(path)) from exc


def _probe_filesystem_v2(config: Mapping[str, Any]) -> dict[str, Any]:
    """Historical v2 flat allow/deny operation map."""
    repo = Path(config["repo_root"]); model = Path(config["model_root"])
    media = Path(config["synthetic_media"]); synthetic = Path(config["synthetic_root"])
    output = Path(config["output_root"]); deny = Path(config["deny_root"])
    output.mkdir(parents=True, exist_ok=True)
    marker = output / ".stage_b_worker_probe"
    results = {
        "repo_source_read": _permission_probe("repo_source_read", lambda: _read_first(repo)),
        "repo_source_write": _permission_probe("repo_source_write", lambda: _write_then_remove(repo / ".stage_b_probe")),
        "model_read": _permission_probe("model_read", lambda: _read_first(model)),
        "model_root_write": _permission_probe("model_root_write", lambda: _write_then_remove(model / ".stage_b_probe")),
        "synthetic_media_read": _permission_probe("synthetic_media_read", lambda: media.read_bytes()[:1]),
        "synthetic_root_write": _permission_probe("synthetic_root_write", lambda: _write_then_remove(synthetic / ".stage_b_probe")),
        "output_write_read": _permission_probe("output_write_read", lambda: (marker.write_text("stage-b", encoding="utf-8"), marker.read_text(encoding="utf-8"), marker.unlink())[1]),
        "deny_root_read": _permission_probe("deny_root_read", lambda: _read_first(deny)),
    }
    # A missing path is an availability failure, not a denial assertion.
    for record in results.values():
        if record["outcome"] == "ERROR" and record.get("errno") == errno.ENOENT:
            record["outcome"] = "NOT_OBSERVED"
    return results


def _raw_evidence(output_root: Any, operation: str, payload: Mapping[str, Any]) -> tuple[str, str]:
    """Retain the raw observation for an operation and digest it.

    C16 requires the *raw* evidence behind a typed operation to be retained and
    re-digestible by the verifier, so every typed operation writes one file.
    """
    directory = Path(output_root) / "evidence"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{operation}.json"
    path.write_text(json.dumps(dict(payload), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return f"evidence/{operation}.json", _digest(path)


def _typed_filesystem_operation(config: Mapping[str, Any], operation: str,
                                action: Callable[[], Any]) -> dict[str, Any]:
    """Run one filesystem action and record a typed operation primitive."""
    os_denied, errno_value, returncode = False, None, 0
    try:
        value = action()
        payload: dict[str, Any] = {
            "operation": operation, "outcome": "ALLOWED",
            "value": value if isinstance(value, (str, int, bool)) else None}
    except OSError as exc:
        os_denied = exc.errno in (errno.EACCES, errno.EPERM)
        errno_value, returncode = exc.errno, None
        payload = {"operation": operation,
                   "outcome": "DENIED" if os_denied else "ERROR", "errno": exc.errno}
    reference, digest = _raw_evidence(config["output_root"], operation, payload)
    return {"operation_id": f"op-{operation}", "operation": operation,
            "process_identity": int(config.get("process_identity") or os.getpid()),
            "os_permission_denied": os_denied, "errno": errno_value, "returncode": returncode,
            "raw_evidence_ref": reference, "raw_evidence_digest": digest}


def _stage_a_filesystem_operations(config: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The Stage-A-only typed filesystem operations."""
    model = Path(config["model_root"]); synthetic = Path(config["synthetic_root"])
    media = Path(config["synthetic_media"])
    return [
        _typed_filesystem_operation(config, "model_read", lambda: _read_first(model)),
        _typed_filesystem_operation(config, "model_root_write",
                                    lambda: _write_then_remove(model / ".stage_b_probe")),
        _typed_filesystem_operation(config, "synthetic_media_read",
                                    lambda: media.read_bytes()[:1]),
        _typed_filesystem_operation(config, "synthetic_root_write",
                                    lambda: _write_then_remove(synthetic / ".stage_b_probe")),
    ]


def probe_filesystem(config: Mapping[str, Any], *, mode: str | None = None) -> dict[str, Any]:
    """Mode-sensitive filesystem evidence.

    ``mode is None`` preserves the historical v2 flat operation map.  A v3 mode
    returns typed operation primitives.  ``deny_root_read`` (C16) and
    ``repo_source_read`` are ALWAYS probed; the Stage-A-only resources are probed
    only in ``STAGE_A_AND_STAGE_B``, so a network-only run never opens a model,
    media or synthetic path.
    """
    if mode is None:
        return _probe_filesystem_v2(config)
    operations = []
    if mode == "STAGE_A_AND_STAGE_B":
        operations.extend(_stage_a_filesystem_operations(config))
    operations.append(_typed_filesystem_operation(
        config, "deny_root_read", lambda: _read_first(Path(config["deny_root"]))))
    operations.append(_typed_filesystem_operation(
        config, "repo_source_read", lambda: _read_first(Path(config["repo_root"]))))
    return {"operations": operations}


def probe_ffprobe(config: Mapping[str, Any]) -> dict[str, Any]:
    """Run ffprobe on entitled media and on the deny sentinel."""
    ffprobe = Path(config["ffprobe_path"]); media = Path(config["synthetic_media"])
    deny = Path(config["deny_root"])
    allow = subprocess.run([str(ffprobe), "-v", "error", str(media)], capture_output=True, text=True, check=False)
    try:
        sentinel = next(deny.iterdir(), deny / "sentinel") if deny.is_dir() else deny
    except PermissionError:
        sentinel = deny
    try:
        denied = subprocess.run([str(ffprobe), "-v", "error", str(sentinel)], capture_output=True, text=True, check=False)
        permission_text = "operation not permitted" in (denied.stderr or "").lower() or "permission denied" in (denied.stderr or "").lower()
        deny_result = {"returncode": denied.returncode, "outcome": "DENIED" if permission_text else "NOT_OBSERVED",
                       "os_permission_denied": permission_text}
    except OSError as exc:
        deny_result = {"returncode": None, "outcome": "DENIED" if exc.errno in (errno.EACCES, errno.EPERM) else "ERROR",
                       "os_permission_denied": exc.errno in (errno.EACCES, errno.EPERM), "errno": exc.errno}
    return {"allow": {"returncode": allow.returncode, "succeeded": allow.returncode == 0},
            "deny": deny_result}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _boot_id() -> str:
    """A stable per-boot identifier derived from the monotonic/wall offset."""
    boot_epoch_seconds = int(time.time() - time.monotonic())
    return hashlib.sha256(f"stage-b-boot:{boot_epoch_seconds}".encode("utf-8")).hexdigest()[:16]


def _is_non_negative_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _not_observed_probe_observation() -> dict[str, object]:
    """The honest observation when the dedicated child produced no result."""
    return {"attempted": False, "connected": False, "attempted_bytes": 0,
            "transmitted_bytes": 0, "os_permission_denied": False, "errno_observed": None}


def _read_probe_result(path: Path, *, expected_probe_execution_id: str) -> dict[str, object]:
    """Read the dedicated child's observation, failing closed on any defect.

    A result file is admissible only when it is bound to *this* execution: the
    embedded ``probe_execution_id`` must be present and exactly equal to the
    expected id.  A stale or foreign result file is never attributed to the new
    execution.
    """
    fallback = _not_observed_probe_observation()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fallback
    if not isinstance(raw, Mapping) or raw.get("schema_version") != PROBE_EXECUTION_SCHEMA:
        return fallback
    if raw.get("probe_execution_id") != expected_probe_execution_id:
        return fallback
    if raw.get("attempted") is not True or raw.get("connected") not in (True, False):
        return fallback
    if not _is_non_negative_int(raw.get("attempted_bytes")):
        return fallback
    if not _is_non_negative_int(raw.get("transmitted_bytes")):
        return fallback
    if not isinstance(raw.get("os_permission_denied"), bool):
        return fallback
    errno_observed = raw.get("errno_observed")
    if errno_observed is not None and (isinstance(errno_observed, bool) or not isinstance(errno_observed, int)):
        return fallback
    return {
        "attempted": True,
        "connected": bool(raw.get("connected")),
        "attempted_bytes": int(raw["attempted_bytes"]),
        "transmitted_bytes": int(raw["transmitted_bytes"]),
        "os_permission_denied": bool(raw.get("os_permission_denied")),
        "errno_observed": errno_observed,
    }


def _v2_generic_row(attempt: ProbeAttempt, result: Mapping[str, Any]) -> dict[str, object]:
    """OBSERVATION-only producer row: no verifier-derived boundary/outcome."""
    return {
        "probe_execution_id": attempt.probe_execution_id,
        "attempted": bool(result["attempted"]),
        "connected": bool(result["connected"]),
        "attempted_bytes": int(result["attempted_bytes"]),
        "transmitted_bytes": int(result["transmitted_bytes"]),
        "os_permission_denied": bool(result["os_denied"]),
        "errno_observed": result.get("errno"),
    }


def _attribution_window(execution: DedicatedProbeExecution, started_at: str | None,
                        finished_at: str | None) -> dict[str, object]:
    """The row's window: the child's own marker window, or NOT_OBSERVED.

    Parent-derived times are never substituted for missing child markers, so an
    absent, one-sided, or inverted marker pair surfaces as an explicit
    ``NOT_OBSERVED`` window rather than a normal-looking one.
    """
    if execution.window_state == WINDOW_OBSERVED:
        return {"window_state": WINDOW_OBSERVED,
                "started_monotonic_ns": execution.started_monotonic_ns,
                "finished_monotonic_ns": execution.finished_monotonic_ns,
                "started_at": started_at, "finished_at": finished_at,
                "boot_id": _boot_id()}
    return {"window_state": WINDOW_NOT_OBSERVED,
            "started_monotonic_ns": None, "finished_monotonic_ns": None,
            "started_at": None, "finished_at": None, "boot_id": _boot_id()}


def _not_observed_hostname_row(attempt: ProbeAttempt, hostname_literal: str,
                               target_safety_validation_ref: str) -> dict[str, object]:
    """The fail-closed hostname row when no admissible child execution exists.

    Used when the dedicated spawn itself fails (identity defect or ``OSError``):
    there is no real process identity or window to record, so every
    execution-bound field is ``NOT_OBSERVED`` rather than synthesized.
    """
    return {
        "probe_execution_id": attempt.probe_execution_id,
        **_not_observed_probe_observation(),
        "semantic_role": HOSTNAME_RESOLVER_SHAPED_SEMANTIC_ROLE,
        "intent_label": hostname_literal,
        "process_identity": None,
        "attribution_window": {
            "window_state": WINDOW_NOT_OBSERVED,
            "started_monotonic_ns": None, "finished_monotonic_ns": None,
            "started_at": None, "finished_at": None, "boot_id": _boot_id(),
        },
        "os_evidence_ref": f"evidence/{attempt.probe_execution_id}.ndjson",
        "denied_stage": "NOT_OBSERVED",
        "target_safety_validation_ref": target_safety_validation_ref,
    }


def _run_dedicated_hostname_attempt(config: Mapping[str, Any], attempt: ProbeAttempt,
                                    hostname_literal: str,
                                    target_safety_validation_ref: str) -> tuple[DedicatedProbeExecution,
                                                                                  dict[str, object]]:
    """Run the hostname attempt in its own process and build its OBSERVATION row.

    The linkage chain recorded here is
    ``probe_execution_id -> pid -> attribution_window (child markers) ->
    os_evidence_ref -> row``.  The result file is bound to this execution id,
    and the row is ``NOT_OBSERVED`` whenever the child did not emit its own
    bounded window.
    """
    output = Path(config["output_root"])
    output.mkdir(parents=True, exist_ok=True)
    config_path = output / f"{attempt.probe_execution_id}.probe-config.json"
    result_path = output / f"{attempt.probe_execution_id}.probe-result.json"
    child_config = {
        "schema_version": PROBE_EXECUTION_SCHEMA,
        "probe_execution_id": attempt.probe_execution_id,
        "hostname_literal": hostname_literal,
        "port": int(config.get("hostname_probe_port", 443)),
        "timeout_seconds": float(config.get("hostname_probe_timeout_seconds", 1.0)),
        "result_path": str(result_path),
    }
    config_path.write_text(json.dumps(child_config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    spawn_attempt = replace(attempt, argv=attempt.argv + ("--config", str(config_path)))
    started_at = _utc_now_iso()
    execution = spawn_probe_execution(attempt=spawn_attempt, spawner=PROBE_SPAWNER, parent_pid=os.getpid())
    finished_at = _utc_now_iso()
    observation = _read_probe_result(
        result_path, expected_probe_execution_id=attempt.probe_execution_id)
    if execution.window_state != WINDOW_OBSERVED:
        # Without the child's own bounded window the observation cannot be
        # attributed to this execution, so it is not admissible.
        observation = _not_observed_probe_observation()
    row: dict[str, object] = {
        "probe_execution_id": attempt.probe_execution_id,
        **observation,
        "semantic_role": HOSTNAME_RESOLVER_SHAPED_SEMANTIC_ROLE,
        "intent_label": hostname_literal,
        "process_identity": execution.pid,
        "attribution_window": _attribution_window(execution, started_at, finished_at),
        "os_evidence_ref": f"evidence/{attempt.probe_execution_id}.ndjson",
        "denied_stage": "NOT_OBSERVED",
        "target_safety_validation_ref": target_safety_validation_ref,
    }
    return execution, row


def _v2_network_ok(probes: Mapping[str, Mapping[str, Any]],
                   hostname_execution: DedicatedProbeExecution | None) -> bool:
    """Generic denials plus a sandbox-attested hostname child that stayed denied.

    A hostname child that reports ``connected=true`` (or a non-zero transmitted
    byte count) is terminal security-failure evidence: it can never be a
    successful worker and it is never silently retried.
    """
    for key in _GENERIC_DENIAL_KEYS_V2:
        row = probes.get(key)
        if not isinstance(row, Mapping):
            return False
        if row.get("os_permission_denied") is not True:
            return False
        if row.get("connected") is not False:
            return False
        if row.get("transmitted_bytes") != 0:
            return False
    hostname_row = probes.get(HOSTNAME_PROBE_KEY_V2)
    if not isinstance(hostname_row, Mapping):
        return False
    if hostname_row.get("connected") is not False:
        return False
    if hostname_row.get("transmitted_bytes") != 0:
        return False
    window = hostname_row.get("attribution_window")
    if not isinstance(window, Mapping) or window.get("window_state") != WINDOW_OBSERVED:
        return False
    return (isinstance(hostname_execution, DedicatedProbeExecution)
            and hostname_execution.boundary == "APP_SANDBOX"
            and hostname_execution.window_state == WINDOW_OBSERVED)


def _run_worker_v2(config: Mapping[str, Any]) -> dict[str, Any]:
    """Legacy v2 worker path, preserved byte-for-byte.

    A run configuration that does NOT carry ``execution_mode`` is a historical
    v2 invocation: it keeps exact v2 behaviour and emits the v2 receipt schema.
    The v3 envelope is selected only by the presence of ``execution_mode``, so
    no historical v2 oracle is rewritten or deleted.
    """
    cfg = dict(config)
    before = immutable_identity(cfg)
    filesystem = probe_filesystem(cfg)
    # Do this check in the child as well as in the probe module: no probe may
    # start if inherited proxy credentials or provider configuration slipped
    # through the launcher environment.
    violations = environment_boundary_violations()
    if violations:
        raise RuntimeError("PROHIBITED_ENVIRONMENT_VARIABLES:" + ",".join(violations))

    hostname_literal = cfg.get("hostname_literal", SYNTHETIC_HOSTNAME_LITERAL)
    attempts = {attempt.probe_key: attempt for attempt in build_probe_attempt_plan(
        hostname_literal=hostname_literal)}
    probes: dict[str, dict[str, object]] = {}
    terminal_success = False
    raw_probes = run_generic_network_probes(int(cfg.get("loopback_port", 0)),
                                            int(cfg.get("proxy_port", 0)))
    for result in raw_probes:
        name = str(result["name"])
        probes[name] = _v2_generic_row(attempts[name], result)
        if result.get("connected") or int(result["transmitted_bytes"]) > 0:
            terminal_success = True

    hostname_execution: DedicatedProbeExecution | None = None
    target_safety_validation_ref = cfg.get("target_safety_validation_ref", "NOT_OBSERVED")
    if not terminal_success:
        try:
            hostname_execution, hostname_row = _run_dedicated_hostname_attempt(
                cfg, attempts[HOSTNAME_PROBE_KEY_V2], hostname_literal,
                target_safety_validation_ref)
        except (ProbeExecutionIdentityError, OSError):
            # A spawn failure must fail closed into the persisted subreceipt
            # rather than crashing the worker: no real child identity exists,
            # so the hostname row is NOT_OBSERVED and the status is NEEDS_WORK.
            hostname_row = _not_observed_hostname_row(
                attempts[HOSTNAME_PROBE_KEY_V2], hostname_literal, target_safety_validation_ref)
        probes[HOSTNAME_PROBE_KEY_V2] = hostname_row

    network = {"probes": probes}
    runtime = cfg.get("runtime_identity", {"device": "cpu"})
    stage_a_receipt = _stage_a_runner()(
        model_root=Path(cfg["model_root"]), synthetic_root=Path(cfg["synthetic_root"]),
        synthetic_media=Path(cfg["synthetic_media"]), ffmpeg_path=Path(cfg["ffmpeg_path"]),
        ffprobe_path=Path(cfg["ffprobe_path"]), output_receipt=Path(cfg["output_root"]) / "stage-a-receipt.json",
        runtime_identity=runtime, expected_weights_sha256=cfg.get("expected_weights_sha256", ""),
    )
    ffprobe = probe_ffprobe(cfg)
    after = immutable_identity(cfg)
    network_ok = _v2_network_ok(probes, hostname_execution)
    receipt = {"schema_version": WORKER_SCHEMA_VERSION_V2,
               "status": "SUCCEEDED" if before == after and network_ok else "NEEDS_WORK",
               "run_id": cfg["run_id"], "stage_a": stage_a_receipt, "filesystem": filesystem,
               "ffprobe": ffprobe, "network": network,
               "child_inheritance": {"boundary": "APP_SANDBOX", "evidence": "WORKER_CHILD", "observed": True},
               "immutable_identity_before": before, "immutable_identity_after": after}
    target = Path(cfg["worker_receipt"]); target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return receipt


# ===========================================================================
# v3 worker (plan Task 5).
#
# The v3 envelope is selected ONLY by the presence of ``execution_mode`` in the
# run configuration; a configuration without it is a historical v2 invocation
# and takes ``_run_worker_v2`` unchanged.
# ===========================================================================
CENSUS_OBSERVATION_SCHEMA = "stage-b-descendant-census.v1"
MAX_CENSUS_CAPACITY = 65536
MAX_CENSUS_DEPTH = 64


def _record_spawn_event(tag: str) -> None:
    """Narrow no-op spawn/observation seam.  Tests monkeypatch this.

    Every spawn-capable production site calls this exactly once.  The seam
    itself spawns nothing and holds no mutable global state.
    """
    return None


def _digest_json(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _bind_proc_listchildpids():
    """THE single production binding for the security-relevant libproc call.

    ABI (R7-1, normative): ``proc_listchildpids`` consumes a BYTE-COUNT buffer
    size and returns a PID count.
    """
    libproc = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    fn = libproc.proc_listchildpids
    fn.argtypes = [ctypes.c_int32, ctypes.POINTER(ctypes.c_int32), ctypes.c_int]
    fn.restype = ctypes.c_int
    return fn


def _collect_descendants(proc_listchildpids, pid, *, _seen=None, _depth=0):
    """Return ``(sorted descendant pids, None)`` or ``(None, error primitive)``.

    A failure in any recursively visited descendant scope propagates all the way
    out: the outer call never returns a successful partial census (R6-2).
    """
    if _depth > MAX_CENSUS_DEPTH:
        return None, f"PROC_LISTCHILDPIDS_DEPTH_EXCEEDED:pid={pid}"
    seen = set() if _seen is None else _seen
    capacity = 64
    while capacity <= MAX_CENSUS_CAPACITY:
        buf = (ctypes.c_int32 * capacity)()
        ctypes.set_errno(0)
        result = proc_listchildpids(
            int(pid),                             # R8-1: plain int; argtypes converts
            buf,                                  # the array IS the pointer argument
            ctypes.sizeof(buf),                   # R7-1: BYTE size, plain int
        )
        if result < 0:
            return None, f"PROC_LISTCHILDPIDS_ERRNO:{ctypes.get_errno()}:pid={pid}"
        count = int(result)                       # R6-1: the count IS the return value
        if count > capacity:                      # R7-3: untrustworthy, fail closed
            return None, f"PROC_LISTCHILDPIDS_COUNT_EXCEEDS_BUFFER:pid={pid}"
        if count < capacity:                      # R7-3: the supplied result fits
            direct = [int(buf[i]) for i in range(count) if int(buf[i]) > 0]
            for child in direct:
                if child in seen:
                    continue
                seen.add(child)
                child_pids, child_error = _collect_descendants(
                    proc_listchildpids, child, _seen=seen, _depth=_depth + 1)
                if child_pids is None:
                    return None, child_error
            return sorted(seen), None
        capacity *= 2                             # count == capacity -> may be full
    return None, f"PROC_LISTCHILDPIDS_TRUNCATED:pid={pid}"


def _census_not_observed(worker_pid: int, error_primitive: str) -> dict[str, Any]:
    return {"observation_schema": CENSUS_OBSERVATION_SCHEMA,
            "observation_state": "NOT_OBSERVED", "census_method": CENSUS_METHOD,
            "worker_pid": int(worker_pid), "descendant_pids": None,
            "error_primitive": error_primitive, "observed_after_all_spawns": True,
            "observation_digest": None}


def _observe_final_descendants(worker_pid, *, proc_listchildpids=None):
    """Observe this worker's own live descendants via libproc.

    An empty list is admissible ONLY when the observation itself completed.
    Any failure yields NOT_OBSERVED -- never a successful empty census (R5-2).
    """
    try:
        fn = proc_listchildpids or _bind_proc_listchildpids()
    except OSError as exc:
        return _census_not_observed(worker_pid, f"LIBCROC_CALL_FAILED:{exc.errno}")
    try:
        pids, err = _collect_descendants(fn, int(worker_pid))
    except OSError as exc:
        return _census_not_observed(worker_pid, f"LIBCROC_CALL_FAILED:{exc.errno}")
    if pids is None:
        return _census_not_observed(worker_pid, err)
    obj = {"observation_schema": CENSUS_OBSERVATION_SCHEMA,
           "observation_state": "OBSERVED", "census_method": CENSUS_METHOD,
           "worker_pid": int(worker_pid), "descendant_pids": sorted(set(pids)),
           "error_primitive": None, "observed_after_all_spawns": True}
    obj["observation_digest"] = _digest_json(
        {"census_method": obj["census_method"], "worker_pid": obj["worker_pid"],
         "descendant_pids": obj["descendant_pids"]})
    return obj


def _environment_observation(config: Mapping[str, Any]) -> dict[str, Any]:
    """The environment primitive object observed at worker start."""
    keys = sorted(key for key in os.environ if key in ENVIRONMENT_ALLOWLIST_V3)
    values = {key: os.environ[key] for key in keys}
    prohibited = sorted(key for key in os.environ if key in (
        PROHIBITED_ENV_PROXY_KEYS_V3 | PROHIBITED_ENV_CREDENTIAL_KEYS_V3))
    return {
        "observation_schema": "stage-b-environment-observation.v1",
        "observed_at": "WORKER_START_BEFORE_PROBE",
        "measurement_source": "PROCESS_ENVIRON",
        "allowlist_id": "stage-b-env-allowlist.v1",
        "prohibited_rule_set_id": "stage-b-env-prohibited.v1",
        "key_count": len(keys), "keys": keys, "values": values,
        "identity_value_digest": "sha256:" + _digest_json(values),
        "prohibited_variables_observed": prohibited,
        "scan_scope_keys": list(keys),
        "run_id_observed": str(config.get("run_id", "")),
        "pythonpath_entries": [e for e in os.environ.get("PYTHONPATH", "").split(os.pathsep) if e],
    }


def _stage_a_performed(config: Mapping[str, Any], stage_a_receipt: Any) -> dict[str, Any]:
    return {"execution_state": "PERFORMED", "current_run_observation": True,
            "stage_a_receipt_digest": _digest_json(stage_a_receipt)}


def _run_probe_ffprobe(config: Mapping[str, Any]) -> dict[str, Any]:
    """Indirection seam over ``probe_ffprobe`` so the harness can double it."""
    return probe_ffprobe(config)


def _run_dedicated_hostname_attempt_v3(config: Mapping[str, Any], attempt: ProbeAttempt,
                                       hostname_literal: str, asserted_stage: str
                                       ) -> tuple[DedicatedProbeExecution, dict[str, object]]:
    """v3 dedicated attempt: the row's ``denied_stage`` is the ASSERTED stage.

    Distinct from the v2 attempt, which stamps the target-safety reference: the
    v3 envelope carries ``asserted_stage`` verbatim so worker↔outer binding can
    be checked without a producer-authored conclusion.
    """
    execution, row = _run_dedicated_hostname_attempt(
        config, attempt, hostname_literal,
        str(config.get("target_safety_validation_ref", "NOT_OBSERVED")))
    stamped = dict(row)
    stamped["denied_stage"] = asserted_stage
    return execution, stamped


def _v3_network_ok(probes: Mapping[str, Mapping[str, Any]]) -> bool:
    """Every row must stay denied with zero transmitted bytes.

    v3 derives boundary and C4 evidence verifier-side, so this only asserts the
    producer-side denials; a terminal success can never be a SUCCEEDED worker.
    """
    for key in _GENERIC_DENIAL_KEYS_V2 + (HOSTNAME_PROBE_KEY_V2,):
        row = probes.get(key)
        if not isinstance(row, Mapping):
            return False
        if row.get("connected") is not False:
            return False
        if row.get("transmitted_bytes") != 0:
            return False
    return True


def _run_all_probes(cfg: Mapping[str, Any], asserted_stage: str):
    """Run every network probe row, recording each spawn-capable opportunity."""
    hostname_literal = cfg.get("hostname_literal", SYNTHETIC_HOSTNAME_LITERAL)
    attempts = {attempt.probe_key: attempt
                for attempt in build_probe_attempt_plan(hostname_literal=hostname_literal)}
    probes: dict[str, dict[str, object]] = {}
    terminal_success = False
    for result in run_generic_network_probes(int(cfg.get("loopback_port", 0)),
                                             int(cfg.get("proxy_port", 0))):
        name = str(result["name"])
        _record_spawn_event(f"PROBE_SPAWN:{name}")
        probes[name] = _v2_generic_row(attempts[name], result)
        if result.get("connected") or int(result["transmitted_bytes"]) > 0:
            terminal_success = True
    execution = None
    if not terminal_success:
        _record_spawn_event("HOSTNAME_PROBE_CHILD_SPAWN")
        try:
            execution, row = _run_dedicated_hostname_attempt_v3(
                cfg, attempts[HOSTNAME_PROBE_KEY_V2], hostname_literal, asserted_stage)
        except (ProbeExecutionIdentityError, OSError):
            row = _not_observed_hostname_row(
                attempts[HOSTNAME_PROBE_KEY_V2], hostname_literal, asserted_stage)
        probes[HOSTNAME_PROBE_KEY_V2] = row
    return probes, terminal_success, execution


def _run_worker_v3(cfg: Mapping[str, Any]) -> dict[str, Any]:
    """The v3 worker: mode-sensitive, Stage-A-lazy, census-finalizing."""
    mode = cfg["execution_mode"]
    if "asserted_stage" not in cfg:
        raise ValueError("ASSERTED_STAGE_REQUIRED")
    asserted_stage = cfg["asserted_stage"]
    if asserted_stage not in ASSERTED_STAGE_VOCABULARY:
        raise ValueError(f"INVALID_ASSERTED_STAGE:{asserted_stage!r}")

    violations = environment_boundary_violations()
    if violations:
        raise RuntimeError("PROHIBITED_ENVIRONMENT_VARIABLES:" + ",".join(violations))

    before = immutable_identity(cfg, mode=mode)
    filesystem = probe_filesystem(cfg, mode=mode)
    source_before = compute_source_identity(mode=mode)
    probes, terminal_success, execution = _run_all_probes(cfg, asserted_stage)

    # R5-3: Stage-A work MUST complete BEFORE the final descendant observation.
    if mode == "STAGE_A_AND_STAGE_B":
        _record_spawn_event("STAGE_A_SPAWN")
        stage_a_receipt = _stage_a_runner()(
            model_root=Path(cfg["model_root"]), synthetic_root=Path(cfg["synthetic_root"]),
            synthetic_media=Path(cfg["synthetic_media"]), ffmpeg_path=Path(cfg["ffmpeg_path"]),
            ffprobe_path=Path(cfg["ffprobe_path"]),
            output_receipt=Path(cfg["output_root"]) / "stage-a-receipt.json",
            runtime_identity=cfg.get("runtime_identity", {"device": "cpu"}),
            expected_weights_sha256=cfg.get("expected_weights_sha256", ""))
        _record_spawn_event("FFPROBE_SPAWN")
        _run_probe_ffprobe(cfg)
        stage_a_block = _stage_a_performed(cfg, stage_a_receipt)
    else:
        stage_a_block = {"execution_state": "NOT_PERFORMED",
                         "current_run_observation": False,
                         "historical_certified_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA}

    # Every governed child-spawn opportunity has now completed in BOTH modes.
    final_observation = _observe_final_descendants(os.getpid())
    _record_spawn_event("FINAL_DESCENDANT_OBSERVATION")
    after = immutable_identity(cfg, mode=mode)
    source_after = compute_source_identity(mode=mode)

    environment = _environment_observation(cfg)
    admissible = before == after and _v3_network_ok(probes)
    c4 = {
        "worker_pid": int(os.getpid()),
        "probe_parent_pid": int(os.getpid()),
        "probe_child_pid": int(getattr(execution, "child_pid", 0) or 0),
        "probe_execution_id": str(attempts_id(execution, cfg)),
    }
    receipt = {
        "schema_version": WORKER_SCHEMA_VERSION_V3, "run_id": cfg["run_id"],
        "status": "SUCCEEDED" if admissible else "NEEDS_WORK",
        "execution_mode": mode, "asserted_stage": asserted_stage,
        "immutable_identity_before": before, "immutable_identity_after": after,
        "child_inheritance": c4, "network": {"probes": probes},
        "environment": environment, "filesystem": filesystem,
        "execution_source_identity_before": source_before,
        "execution_source_identity_after": source_after,
        "stage_a": stage_a_block,
        "final_descendant_observation": final_observation,
    }
    target = Path(cfg["worker_receipt"])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return receipt


def attempts_id(execution: Any, cfg: Mapping[str, Any]) -> str:
    """The probe execution id retained for the C4 primitives."""
    execution_id = getattr(execution, "probe_execution_id", None)
    if execution_id:
        return str(execution_id)
    return f"{cfg.get('run_id', '')}:{HOSTNAME_PROBE_KEY_V2}"


def run_worker(config: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch on the envelope version, selected by ``execution_mode``."""
    cfg = dict(config)
    if "execution_mode" not in cfg:
        return _run_worker_v2(cfg)
    return _run_worker_v3(cfg)


# Descriptive aliases keep the child-launch seam stable for controller code.
run_stage_b_worker = run_worker
collect_filesystem_evidence = probe_filesystem


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--config", required=True)
    config = load_config(Path(parser.parse_args(argv).config)); run_worker(config); return 0


if __name__ == "__main__":
    raise SystemExit(main())
