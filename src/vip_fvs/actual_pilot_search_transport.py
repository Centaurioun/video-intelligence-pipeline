"""Direct read-only actual-pilot retrieval transport for Bridge and MCP servers.

Implements VIP-RUL-373 Decision 1 (Option 2B):
- Closed, digest-pinned startup flags (--actual-pilot-retrieval-config and
  --expected-actual-pilot-retrieval-config-sha256).
- Strict ambiguity guards rejecting combination with fake-embedder, legacy
  real-eg2, local-v2, or personal-local startup modes.
- Reuses the complete authorized retrieval path in ``pilot_retrieval.py``
  (``authenticate_actual_pilot_video_snapshot`` and
  ``retrieve_actual_pilot_video_windows``), ``pilot_execution.py``
  (``consume_operational_reservation``), and ``pilot_operational_status.py``
  without bypassing authority, query commitment, budget, or resource checks.
- Cross-process global MPS concurrency lock (``fcntl.flock``) failing closed
  with ``ACTUAL_PILOT_GLOBAL_MPS_LOCK_CONTENTION``.
- Strict REAL_EG2 runtime provenance enforcement and fail-closed worker
  lifecycle teardown.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import errno
import fcntl
import hashlib
import inspect
import json
import math
import os
from pathlib import Path
import re
import resource
import stat
import sys
import tempfile
import threading
import time
from typing import Any

# Preserve the transport import surface for existing callers.
from ._pilot_transport_config import (
    ActualPilotRetrievalConfig,
    CONFIG_SCHEMA_ID,
    DEFAULT_GLOBAL_MPS_LOCK_PATH,
    DEFAULT_MAX_CAMPAIGN_MODEL_LOADS,
    DEFAULT_OPEN_QUERY_MAX_CHARS,
    DEFAULT_OPEN_QUERY_SESSION_TTL_SECONDS,
    DISCOVERY_LIMITATION_MARKER,
    GLOBAL_MPS_LOCK_FILENAME,
    HARD_MAX_CAMPAIGN_MODEL_LOADS,
    HARD_MAX_OPEN_QUERY_CHARS,
    HARD_MAX_OPEN_QUERY_SESSION_TTL_SECONDS,
    MAX_OPEN_QUERY_TOP_K,
    OPEN_QUERY_LOCAL_POLICY_MARKER,
    TRUSTED_GLOBAL_MPS_LOCK_DIR,
    VALID_QUERY_SCOPE_MODES,
    _ALL_CONFIG_FIELDS,
    _ATTEMPT_ID,
    _HARDWARE_SE_DISALLOWED_LOCAL_FIELDS,
    _HEX64,
    _LEGACY_REAL_EG2_ARGS,
    _OPEN_QUERY_ONLY_FIELDS,
    _OPTIONAL_CONFIG_FIELDS,
    _PERSONAL_LOCAL_ARGS,
    _PILOT_CONFLICT_FLAGS,
    _REQUIRED_CONFIG_FIELDS,
    _STARTUP_ARGUMENTS,
    _are_nonempty_strs,
    _build_pilot_config_from_doc,
    _canonical_ascii_json_line,
    _check_regular_single_link,
    _has_any_attr,
    _has_personal_mode_conflicts,
    _is_attempt_identifier,
    _is_hex64,
    _is_nonempty_str,
    _is_nonnegative_int,
    _is_positive_int,
    _parse_allowed_query_sha256s,
    _parse_bounded_int,
    _parse_hardware_se_config_fields,
    _parse_local_policy_config_fields,
    _parse_open_query_bounds,
    _parse_pinned_path_pair,
    _parse_query_scope_config_fields,
    _parse_strict_json_dict,
    _read_pinned_regular_file,
    _read_verified_pinned_file,
    _reject_json_constant,
    _reject_pilot_mode_conflicts,
    _require_hex64_fields,
    _require_nonempty_fields,
    _require_valid_query_scope_mode,
    _resolve_config_authority_mode,
    _unique_json_object,
    _validate_absolute_path_str,
    _validate_core_config_fields,
    _validate_personal_local_startup_args,
    add_actual_pilot_retrieval_startup_arguments,
    load_actual_pilot_retrieval_config,
    validate_actual_pilot_retrieval_ambiguity,
)
from ._pilot_transport_ledgers import (
    _DurableOpenQueryLedger,
    _DurableQueryBudgetLedger,
    _OPEN_QUERY_LEDGER_SCHEMA_ID,
    _OPEN_QUERY_MARKER_SCHEMA_ID,
    _QUERY_LEDGER_FIELDS,
    _QUERY_LEDGER_SCHEMA_ID,
    _atomic_write_nofollow_0600,
    _compute_open_query_budgets,
    _exclusive_regular_file_lock,
    _extract_open_query_ledger_counters,
    _extract_validated_query_ledger_used,
    _open_regular_lock_fd,
    _read_open_query_ledger_docs,
    _require_positive_open_query_budgets,
    _validate_open_query_ledger_identity,
    _validate_open_query_marker_doc,
)
from ._pilot_transport_query import (
    _ISO_UTC,
    _encode_strict_utf8_query,
    _is_disallowed_query_control_char,
    _parse_utc_timestamp,
    _require_open_query_run_budget,
    _validate_fixed_query_authority_scope,
    _validate_live_operational_status,
    _validate_open_query_authority_scope,
    _validate_open_query_input,
    _validate_operational_status_window,
    _validate_retrieval_authority_query_scope,
)

PERSONAL_LOCAL_MAX_QUERY_SECONDS = 300.0
PERSONAL_LOCAL_MAX_RSS_BYTES = 12 * 1024 * 1024 * 1024
PERSONAL_LOCAL_MAX_MPS_BYTES = 12 * 1024 * 1024 * 1024
PERSONAL_LOCAL_MAX_TEMP_BYTES = 8 * 1024 * 1024 * 1024


_SAFE_CODE = re.compile(r"^[A-Z0-9_]{1,64}$")


_APPROVED_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})


_REQUIRED_OFFLINE_ENV_FLAGS = ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "PYTHONNOUSERSITE")


def resolve_trusted_global_mps_lock_path() -> Path:
    """Return the single common trusted global MPS lock path (ignores client config overrides)."""
    return Path(TRUSTED_GLOBAL_MPS_LOCK_DIR) / GLOBAL_MPS_LOCK_FILENAME


def _require_offline_containment(env: Mapping[str, str] | None = None) -> None:
    """Enforce mandatory offline containment flags before loading any text encoder."""
    source = os.environ if env is None else env
    if any(source.get(flag) != "1" for flag in _REQUIRED_OFFLINE_ENV_FLAGS):
        raise ValueError("ACTUAL_PILOT_OFFLINE_CONTAINMENT_REQUIRED")


def _prepare_mps_lock_parent(parent: Path) -> None:
    if parent.is_symlink():
        raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not stat.S_ISDIR(parent.lstat().st_mode):
        raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")


class GlobalMPSConcurrencyLock:
    """Cross-process non-blocking exclusive lock enforcing global MPS limit = 1."""

    def __init__(self, lock_path: str | Path = DEFAULT_GLOBAL_MPS_LOCK_PATH) -> None:
        self.lock_path = Path(lock_path)

    def _open_lock_fd(self) -> int:
        _prepare_mps_lock_parent(self.lock_path.parent)
        if self.lock_path.is_symlink():
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(self.lock_path, flags, 0o600)
        except OSError as exc:
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_UNAVAILABLE") from exc
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")
            return fd
        except Exception:
            os.close(fd)
            raise

    def acquire_nonblocking_fd(self) -> int:
        """Acquire non-blocking exclusive MPS lock and return the held file descriptor."""
        fd = self._open_lock_fd()
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except BlockingIOError as exc:
            os.close(fd)
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_CONTENTION") from exc
        except OSError as exc:
            os.close(fd)
            if exc.errno in (errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES):
                raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_CONTENTION") from exc
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_UNAVAILABLE") from exc
        except BaseException:
            os.close(fd)
            raise

    @staticmethod
    def release_fd(fd: int) -> None:
        """Release and close a file descriptor obtained from acquire_nonblocking_fd()."""
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    @contextmanager
    def acquire(self):
        fd = self.acquire_nonblocking_fd()
        try:
            yield self.lock_path
        finally:
            self.release_fd(fd)


def _callable_accepts_kwarg(fn: Callable[..., Any], kwarg_name: str) -> bool:
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return False
    accepted_kinds = (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
    for param in sig.parameters.values():
        if param.kind == inspect.Parameter.VAR_KEYWORD:
            return True
        if param.name == kwarg_name and param.kind in accepted_kinds:
            return True
    return False


def _regular_file_size_nofollow(entry_path: str) -> int:
    try:
        info = os.lstat(entry_path)
    except OSError:
        return 0
    return int(info.st_size) if stat.S_ISREG(info.st_mode) else 0


def _measure_temp_dir_bytes(temp_dir: Path) -> int:
    """Measure regular-file bytes under temp_dir safely without following symlinks."""
    if not temp_dir.exists() or temp_dir.is_symlink():
        return 0
    total = 0
    for root, _dirs, files in os.walk(temp_dir, followlinks=False):
        total += sum(_regular_file_size_nofollow(os.path.join(root, name)) for name in files)
    return total


def _read_torch_mps_allocated_bytes() -> int:
    torch_mod = sys.modules.get("torch")
    if torch_mod is None:
        return 0
    mps_backend = getattr(getattr(torch_mod, "backends", None), "mps", None)
    is_available = getattr(mps_backend, "is_available", None)
    if not callable(is_available) or not is_available():
        return 0
    allocated_fn = getattr(getattr(torch_mod, "mps", None), "driver_allocated_memory", None)
    return int(allocated_fn()) if callable(allocated_fn) else 0


def _measure_standalone_session_telemetry(
    started_monotonic: float,
    text_query_inputs: int,
    *,
    temp_root: Path | None = None,
) -> object:
    """Measure real local process/session telemetry without importing torch."""
    from .pilot_retrieval import StandaloneRetrievalSessionTelemetry

    elapsed_seconds = max(0.0, time.monotonic() - started_monotonic)
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_rss_bytes = int(usage) if sys.platform == "darwin" else int(usage) * 1024
    temp_dir = Path(temp_root) if temp_root is not None else Path(tempfile.gettempdir())
    return StandaloneRetrievalSessionTelemetry(
        model_loads=1,
        video_inputs=0,
        image_inputs=0,
        text_query_inputs=text_query_inputs,
        is_test_double=False,
        terminal_stopped=False,
        elapsed_seconds=elapsed_seconds,
        peak_rss_bytes=peak_rss_bytes,
        mps_driver_bytes=_read_torch_mps_allocated_bytes(),
        temp_bytes=_measure_temp_dir_bytes(temp_dir),
    )


def _is_genuine_checked_eg2_runtime(candidate: object) -> bool:
    from .local_semantic import CheckedRealEG2Runtime

    if type(candidate) is not CheckedRealEG2Runtime:
        return False
    return getattr(candidate, "is_test_double", True) is False and getattr(candidate, "fake", False) is not True


def _verify_real_eg2_runtime_provenance(runtime: object) -> None:
    """Fail closed if runtime is missing, synthetic, fake, or a test double."""
    from .pilot_runtime import PilotRuntime

    if type(runtime) is not PilotRuntime:
        raise ValueError("ACTUAL_PILOT_FAKE_RUNTIME_REFUSED")
    point_rt = getattr(runtime, "point_runtime", None)
    video_rt = getattr(runtime, "video_runtime", None)
    if not _is_genuine_checked_eg2_runtime(point_rt) or not _is_genuine_checked_eg2_runtime(video_rt):
        raise ValueError("ACTUAL_PILOT_FAKE_RUNTIME_REFUSED")


def _verify_standalone_text_runtime_provenance(text_runtime: object) -> None:
    """Fail closed if standalone text runtime is missing, synthetic, fake, or a test double."""
    if not _is_genuine_checked_eg2_runtime(text_runtime):
        raise ValueError("ACTUAL_PILOT_FAKE_RUNTIME_REFUSED")


def _reservation_snapshot_from_authority(authority: object) -> dict[str, object]:
    release = getattr(authority, "operational_release", None)
    payload = getattr(release, "payload", None)
    if release is None or not isinstance(payload, Mapping):
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_RELEASE_REQUIRED")
    return {
        "release_sha256": release.digest,
        "attempt_id": payload.get("attempt_id"),
        "workload_sha256": payload.get("workload_sha256"),
        "reservation_id": payload.get("reservation_id"),
        "evidence_namespace": payload.get("evidence_namespace"),
        "execution_identity_sha256": payload.get("execution_identity_sha256"),
        "runtime_representation_identity_sha256": payload.get("runtime_representation_identity_sha256"),
        "build_authority_sha256": payload.get("build_authority_sha256"),
    }


def _worker_is_alive(worker: object) -> bool:
    poll = getattr(worker, "poll", None)
    if callable(poll):
        return poll() is None
    is_alive = getattr(worker, "is_alive", None)
    return bool(is_alive()) if callable(is_alive) else False


def _invoke_first_hook_quietly(target: object | None, hook_names: tuple[str, ...]) -> None:
    if target is None:
        return
    for hook_name in hook_names:
        hook = getattr(target, hook_name, None)
        if callable(hook):
            try:
                hook()
            except Exception:
                pass
            return


def _wait_worker_quietly(worker: object, grace_seconds: float) -> None:
    wait = getattr(worker, "wait", None)
    if callable(wait):
        try:
            wait(timeout=grace_seconds)
        except Exception:
            pass


def _terminate_worker_fail_closed(worker: object, *, grace_seconds: float) -> bool:
    """Attempt clean shutdown then forceful kill; return True iff worker exited."""
    if not _worker_is_alive(worker):
        return True
    _invoke_first_hook_quietly(worker, ("close", "terminate"))
    _wait_worker_quietly(worker, grace_seconds)
    if not _worker_is_alive(worker):
        return True
    _invoke_first_hook_quietly(worker, ("kill",))
    _wait_worker_quietly(worker, grace_seconds)
    return not _worker_is_alive(worker)


@dataclass(frozen=True)
class _SerializationOptions:
    admission_receipt_sha256: str
    operational_release_sha256: str | None
    runtime: object
    authority_mode: str = "HARDWARE_SE"
    local_policy_sha256: str | None = None
    query_scope_mode: str = "FIXED_QUERY"


_SERIALIZATION_REQUIRED_KEYS = frozenset({
    "admission_receipt_sha256", "operational_release_sha256", "runtime",
})
_SERIALIZATION_ALL_KEYS = _SERIALIZATION_REQUIRED_KEYS | {
    "authority_mode", "local_policy_sha256", "query_scope_mode",
}


def _bind_serialization_options(options: dict[str, Any]) -> _SerializationOptions:
    missing = _SERIALIZATION_REQUIRED_KEYS - set(options)
    if missing:
        raise TypeError(f"missing required keyword-only arguments: {sorted(missing)}")
    unknown = set(options) - _SERIALIZATION_ALL_KEYS
    if unknown:
        raise TypeError(f"unexpected keyword argument {sorted(unknown)[0]!r}")
    return _SerializationOptions(**options)


def _has_valid_pilot_hit_coordinates(hit: Any) -> bool:
    if not _is_positive_int(hit.rank) or not _is_nonnegative_int(hit.stream_index):
        return False
    if type(hit.start_pts) is not int or type(hit.end_pts_exclusive) is not int:
        return False
    if hit.end_pts_exclusive <= hit.start_pts:
        return False
    return _is_positive_int(hit.timebase_num) and _is_positive_int(hit.timebase_den)


def _has_valid_pilot_hit_score_and_evidence(hit: Any) -> bool:
    if not isinstance(hit.score, (int, float)) or isinstance(hit.score, bool):
        return False
    if not math.isfinite(float(hit.score)):
        return False
    return hit.evidence_class in _APPROVED_EVIDENCE_CLASSES


def _project_serialized_window_hit(hit: Any) -> dict[str, Any]:
    bindings = [
        {
            "occurrence_id": binding.occurrence_id,
            "source_revision_id": binding.source_revision_id,
            "authorization_ref": binding.authorization_ref,
            "temporal_binding_sha256": binding.temporal_binding_sha256,
        }
        for binding in hit.occurrence_bindings
    ]
    return {
        "rank": hit.rank,
        "score": float(hit.score),
        "window_fingerprint": hit.window_fingerprint,
        "source_sha256": hit.source_sha256,
        "occurrence_bindings": bindings,
        "stream_index": hit.stream_index,
        "start_pts": hit.start_pts,
        "end_pts_exclusive": hit.end_pts_exclusive,
        "timebase_num": hit.timebase_num,
        "timebase_den": hit.timebase_den,
        "evidence_class": hit.evidence_class,
    }


def _validate_and_project_pilot_hit(hit: Any) -> dict[str, Any]:
    if not _has_valid_pilot_hit_coordinates(hit) or not _has_valid_pilot_hit_score_and_evidence(hit):
        raise ValueError("ACTUAL_PILOT_HIT_PROVENANCE_INVALID")
    return _project_serialized_window_hit(hit)


def _build_pilot_authority_receipt(
    result: Any,
    opts: _SerializationOptions,
    is_open_query: bool,
    limitation_marker: str,
) -> dict[str, Any]:
    receipt: dict[str, Any] = {
        "authority_id": result.run_id,
        "authority_sha256": result.authority_sha256,
        "admission_receipt_sha256": opts.admission_receipt_sha256,
        "query_sha256": result.query_sha256,
        "operational_release_sha256": opts.operational_release_sha256,
        "limitation_marker": limitation_marker,
    }
    if opts.authority_mode == "LOCAL_POLICY":
        receipt["authority_mode"] = "LOCAL_POLICY"
        receipt["local_policy_sha256"] = opts.local_policy_sha256
        if is_open_query:
            receipt["query_scope_mode"] = "OPEN_QUERY"
    return receipt


def serialize_actual_pilot_retrieval_result(
    result: object,
    **options: Any,
) -> dict[str, Any]:
    """Serialize one verified actual-pilot retrieval result for Bridge & MCP parity."""
    from .local_semantic import CheckedRealEG2Runtime
    from .pilot_retrieval import PilotRetrievalResult

    opts = _bind_serialization_options(options)
    if type(opts.runtime) is CheckedRealEG2Runtime:
        _verify_standalone_text_runtime_provenance(opts.runtime)
    else:
        _verify_real_eg2_runtime_provenance(opts.runtime)
    if type(result) is not PilotRetrievalResult:
        raise ValueError("ACTUAL_PILOT_RESULT_INVALID")

    hits_payload = [_validate_and_project_pilot_hit(hit) for hit in result.hits]
    is_open_query = opts.authority_mode == "LOCAL_POLICY" and opts.query_scope_mode == "OPEN_QUERY"
    limitation_marker = OPEN_QUERY_LOCAL_POLICY_MARKER if is_open_query else DISCOVERY_LIMITATION_MARKER
    receipt = _build_pilot_authority_receipt(result, opts, is_open_query, limitation_marker)
    return {
        "status": "OK" if hits_payload else "NO_MATCH",
        "generation_id": result.generation_id,
        "revision_id": result.revision_id,
        "video_space_id": result.video_space_id,
        "profile_fingerprint": result.profile_fingerprint,
        "hits": hits_payload,
        "authority_receipt": receipt,
        "limitation_marker": limitation_marker,
        "runtime_mode": "REAL_EG2",
    }


@dataclass(frozen=True)
class _SessionInitOptions:
    config: object
    retrieval_authority: object | None
    admission_trust: object | None
    runtime: object | None = None
    historical_build_evidence: object | None = None
    text_runtime_loader: Callable[[], object] | None = None
    telemetry_sampler: Callable[[int], object] | None = None
    operational_status_checker: Callable[[], object] | None = None
    reservation_snapshot: Mapping[str, object] | None = None
    worker_handles: Sequence[object] = ()
    worker_termination_grace_seconds: float = 0.5
    now_provider: Callable[[], datetime] | None = None
    monotonic_provider: Callable[[], float] | None = None
    env_provider: Callable[[], Mapping[str, str]] | None = None
    snapshot_authenticator: Callable[..., Any] | None = None
    window_retriever: Callable[..., Any] | None = None
    reservation_consumer: Callable[..., bool] | None = None
    local_policy: object | None = None
    emergency_stop_monitor: object | None = None


_SESSION_INIT_REQUIRED = frozenset({"config", "retrieval_authority", "admission_trust"})
_SESSION_INIT_ALL = _SESSION_INIT_REQUIRED | {
    "runtime", "historical_build_evidence", "text_runtime_loader", "telemetry_sampler",
    "operational_status_checker", "reservation_snapshot", "worker_handles",
    "worker_termination_grace_seconds", "now_provider", "monotonic_provider", "env_provider",
    "snapshot_authenticator", "window_retriever", "reservation_consumer", "local_policy",
    "emergency_stop_monitor",
}


def _bind_session_init_options(options: dict[str, Any]) -> _SessionInitOptions:
    missing = _SESSION_INIT_REQUIRED - set(options)
    if missing:
        raise TypeError(f"ActualPilotRetrievalSession() missing required arguments: {sorted(missing)}")
    unknown = set(options) - _SESSION_INIT_ALL
    if unknown:
        raise TypeError(f"ActualPilotRetrievalSession() got unexpected keyword argument {sorted(unknown)[0]!r}")
    return _SessionInitOptions(**options)


def _require_personal_session_grants(opts: _SessionInitOptions) -> None:
    from .personal_local_retrieval import (
        PersonalLocalAdmissionTrustExpectation,
        PersonalLocalRetrievalAuthority,
    )

    if type(opts.retrieval_authority) is not PersonalLocalRetrievalAuthority:
        raise ValueError("PERSONAL_LOCAL_SESSION_CAPABILITIES_REQUIRED")
    if opts.retrieval_authority.mode != "PERSONAL_LOCAL":
        raise ValueError("PERSONAL_LOCAL_SESSION_CAPABILITIES_REQUIRED")
    if type(opts.admission_trust) is not PersonalLocalAdmissionTrustExpectation:
        raise ValueError("PERSONAL_LOCAL_SESSION_CAPABILITIES_REQUIRED")


def _validate_session_init_capabilities(opts: _SessionInitOptions) -> bool:
    from .personal_local_retrieval import PersonalLocalRetrievalConfig

    is_personal_local = type(opts.config) is PersonalLocalRetrievalConfig
    if type(opts.config) is not ActualPilotRetrievalConfig and not is_personal_local:
        raise TypeError("ACTUAL_PILOT_RETRIEVAL_CONFIG_REQUIRED")
    if opts.runtime is not None and opts.text_runtime_loader is not None:
        raise ValueError("ACTUAL_PILOT_RUNTIME_MODE_AMBIGUOUS")
    if is_personal_local:
        _require_personal_session_grants(opts)
    return is_personal_local


def _watch_personal_emergency_stop_loop(session: ActualPilotRetrievalSession) -> None:
    event = session._personal_stop_event
    if event is None:
        return
    while not event.wait(0.05):
        try:
            session._personal_stop_monitor.check()
        except ValueError:
            with session._session_lock:
                session._cancelled = True
                active_runtime = session._loaded_text_runtime
            _invoke_first_hook_quietly(active_runtime, ("cancel", "abort", "close"))
            survivors = session._terminate_tracked_workers()
            if not survivors:
                session._release_resident_after_active_execution()
            return


def _start_personal_emergency_stop_watcher(
    session: ActualPilotRetrievalSession,
    injected_monitor: object | None,
) -> None:
    from .local_policy_authority import EmergencyStopMonitor

    session._personal_stop_monitor = injected_monitor or EmergencyStopMonitor.for_personal_local()
    session._personal_stop_monitor.check()
    session._personal_stop_event = threading.Event()
    session._personal_stop_thread = threading.Thread(
        target=lambda: _watch_personal_emergency_stop_loop(session),
        name="vip-personal-emergency-stop-watcher",
        daemon=True,
    )
    session._personal_stop_thread.start()


def _stop_personal_emergency_stop_monitor(session: ActualPilotRetrievalSession) -> None:
    event = session._personal_stop_event
    thread = session._personal_stop_thread
    if event is not None:
        event.set()
    if thread is not None and thread is not threading.current_thread():
        thread.join(timeout=1.0)


def _terminate_run_budget_quietly(authority: object | None, reason: str, *, swallow: bool = True) -> None:
    run_budget = getattr(authority, "run_budget", None)
    terminate = getattr(run_budget, "terminate", None)
    if not callable(terminate):
        return
    if not swallow:
        terminate(reason)
        return
    try:
        terminate(reason)
    except Exception:
        pass


def _append_lifecycle_audit_quietly(
    session: ActualPilotRetrievalSession,
    cached_policy: object | None,
    outcome: str,
    reason: str | None = None,
) -> None:
    if cached_policy is None:
        return
    try:
        from .local_policy_authority import append_local_policy_audit_entry

        details: dict[str, Any] = {
            "generation_id": session._config.generation_id,
            "revision_id": session._config.revision_id,
        }
        if reason is not None:
            details["reason"] = reason
        append_local_policy_audit_entry(
            cached_policy,
            event_type=f"RETRIEVAL_SESSION_{outcome}",
            operation="RETRIEVAL",
            outcome=outcome,
            details=details,
            now_utc=session._now_provider(),
        )
    except Exception:
        pass


def _sample_session_telemetry(session: ActualPilotRetrievalSession, query_inputs: int) -> Any:
    if session._telemetry_sampler is not None:
        return session._telemetry_sampler(query_inputs)
    return _measure_standalone_session_telemetry(session._session_start_monotonic, query_inputs)


def _ensure_personal_local_runtime(session: ActualPilotRetrievalSession) -> object:
    if not session._standalone_mode:
        _verify_standalone_text_runtime_provenance(session._runtime)
        return session._runtime
    if session._loaded_text_runtime is None:
        runtime = session._text_runtime_loader()
        try:
            session._personal_stop_monitor.check()
        except ValueError:
            _invoke_first_hook_quietly(runtime, ("cancel", "abort", "close"))
            raise
        if session._cancelled:
            _invoke_first_hook_quietly(runtime, ("cancel", "abort", "close"))
            raise ValueError("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
        _verify_standalone_text_runtime_provenance(runtime)
        session._loaded_text_runtime = runtime
    _verify_standalone_text_runtime_provenance(session._loaded_text_runtime)
    return session._loaded_text_runtime


def _extract_personal_worker_telemetry(session: ActualPilotRetrievalSession, active_runtime: object) -> dict[str, Any] | None:
    if not session._standalone_mode:
        return None
    from .personal_local_model_worker import PersonalLocalModelWorker

    encoder = getattr(active_runtime, "text_encoder", None)
    worker = getattr(encoder, "__self__", None)
    if not isinstance(worker, PersonalLocalModelWorker):
        return None
    worker_telemetry = worker.last_telemetry
    if type(worker_telemetry) is not dict:
        raise ValueError("PERSONAL_LOCAL_WORKER_TELEMETRY_INVALID")
    return worker_telemetry


def _is_valid_personal_telemetry_counters(telemetry_after: object, elapsed: object) -> bool:
    if getattr(telemetry_after, "model_loads", None) != 1:
        return False
    if getattr(telemetry_after, "video_inputs", None) != 0 or getattr(telemetry_after, "image_inputs", None) != 0:
        return False
    if getattr(telemetry_after, "is_test_double", True) is not False:
        return False
    if getattr(telemetry_after, "terminal_stopped", True) is not False:
        return False
    if type(elapsed) not in (int, float) or not math.isfinite(elapsed):
        return False
    return 0 <= elapsed <= PERSONAL_LOCAL_MAX_QUERY_SECONDS


def _exceeds_personal_memory_ceilings(
    telemetry_after: object,
    worker_telemetry: dict[str, Any] | None,
) -> bool:
    if getattr(telemetry_after, "peak_rss_bytes", PERSONAL_LOCAL_MAX_RSS_BYTES + 1) > PERSONAL_LOCAL_MAX_RSS_BYTES:
        return True
    if getattr(telemetry_after, "mps_driver_bytes", PERSONAL_LOCAL_MAX_MPS_BYTES + 1) > PERSONAL_LOCAL_MAX_MPS_BYTES:
        return True
    if getattr(telemetry_after, "temp_bytes", PERSONAL_LOCAL_MAX_TEMP_BYTES + 1) > PERSONAL_LOCAL_MAX_TEMP_BYTES:
        return True
    if worker_telemetry is None:
        return False
    if worker_telemetry.get("peak_rss_bytes", PERSONAL_LOCAL_MAX_RSS_BYTES + 1) > PERSONAL_LOCAL_MAX_RSS_BYTES:
        return True
    return worker_telemetry.get("mps_driver_bytes", PERSONAL_LOCAL_MAX_MPS_BYTES + 1) > PERSONAL_LOCAL_MAX_MPS_BYTES


def _enforce_personal_resource_ceilings(
    telemetry_before: object,
    telemetry_after: object,
    worker_telemetry: dict[str, Any] | None,
) -> None:
    elapsed = getattr(telemetry_after, "elapsed_seconds", 0) - getattr(telemetry_before, "elapsed_seconds", 0)
    if not _is_valid_personal_telemetry_counters(telemetry_after, elapsed):
        raise ValueError("PERSONAL_LOCAL_RESOURCE_CEILING_EXCEEDED")
    if _exceeds_personal_memory_ceilings(telemetry_after, worker_telemetry):
        raise ValueError("PERSONAL_LOCAL_RESOURCE_CEILING_EXCEEDED")


def _run_personal_local_query_locked(
    session: ActualPilotRetrievalSession,
    query: str,
    top_k: int,
) -> Any:
    from .personal_local_retrieval import PersonalLocalRetrievalResult
    from .pilot_retrieval import (
        authenticate_personal_local_video_snapshot,
        retrieve_personal_local_video_windows,
    )

    cfg, authority = session._config, session._retrieval_authority
    session._check_not_closed_or_cancelled()
    authenticated = (session._snapshot_authenticator or authenticate_personal_local_video_snapshot)(
        cfg.index_root, authority, session._admission_trust,
    )
    active_runtime = _ensure_personal_local_runtime(session)
    telemetry_before = _sample_session_telemetry(session, session._standalone_text_query_inputs)
    result = (session._window_retriever or retrieve_personal_local_video_windows)(
        authenticated, active_runtime, query, authority, top_k=top_k,
    )
    session._personal_stop_monitor.check()
    if type(result) is not PersonalLocalRetrievalResult:
        raise ValueError("PERSONAL_LOCAL_RESULT_INVALID")
    worker_telemetry = _extract_personal_worker_telemetry(session, active_runtime)
    telemetry_after = _sample_session_telemetry(session, session._standalone_text_query_inputs + 1)
    _enforce_personal_resource_ceilings(telemetry_before, telemetry_after, worker_telemetry)
    if session._standalone_mode:
        session._standalone_text_query_inputs += 1
    return result


def _require_personal_local_capabilities(session: ActualPilotRetrievalSession) -> Any:
    from .personal_local_retrieval import PersonalLocalRetrievalAuthority, PersonalLocalRetrievalConfig

    if type(session._config) is not PersonalLocalRetrievalConfig:
        raise ValueError("PERSONAL_LOCAL_SESSION_CONFIGURATION_REQUIRED")
    if type(session._retrieval_authority) is not PersonalLocalRetrievalAuthority:
        raise ValueError("PERSONAL_LOCAL_SESSION_CONFIGURATION_REQUIRED")
    return session._config


def _validate_personal_local_search_preconditions(
    session: ActualPilotRetrievalSession,
    query: str,
    top_k: int,
) -> Any:
    cfg = _require_personal_local_capabilities(session)
    session._check_not_closed_or_cancelled()
    if type(top_k) is not int or not 1 <= top_k <= MAX_OPEN_QUERY_TOP_K:
        raise ValueError("PERSONAL_LOCAL_TOP_K_INVALID")
    if not _is_nonempty_str(query) or len(query) > cfg.max_query_chars:
        raise ValueError("PERSONAL_LOCAL_QUERY_INVALID")
    session._personal_stop_monitor.check()
    if session._standalone_mode:
        _require_offline_containment(session._env_provider() if session._env_provider is not None else None)
    return cfg


def _teardown_personal_local_on_failure(session: ActualPilotRetrievalSession) -> None:
    if session._personal_local_mode:
        if session._standalone_mode and session._workers:
            with session._session_lock:
                session._cancelled = True
        _invoke_first_hook_quietly(session._loaded_text_runtime, ("cancel", "abort", "close"))
    survivors = session._terminate_tracked_workers()
    if not survivors:
        session._release_resident_lock_and_runtime()


def _dispatch_personal_query_on_mps_lane(
    session: ActualPilotRetrievalSession,
    query: str,
    top_k: int,
) -> Any:
    if session._standalone_mode:
        if session._resident_mps_lock_fd is None:
            session._resident_mps_lock_fd = session._mps_lock.acquire_nonblocking_fd()
        return _run_personal_local_query_locked(session, query, top_k)
    with session._mps_lock.acquire():
        return _run_personal_local_query_locked(session, query, top_k)


def _execute_personal_local_search(
    session: ActualPilotRetrievalSession,
    query: str,
    top_k: int,
) -> dict[str, Any]:
    cfg = _validate_personal_local_search_preconditions(session, query, top_k)
    try:
        with session._query_execution_lock:
            session._query_execution_owner = threading.get_ident()
            try:
                result = _dispatch_personal_query_on_mps_lane(session, query, top_k)
                session._check_not_closed_or_cancelled()
            finally:
                session._query_execution_owner = None
    except BaseException:
        _teardown_personal_local_on_failure(session)
        raise
    hits = [_project_serialized_window_hit(hit) for hit in result.hits]
    receipt = {
        "runtime_mode": "PERSONAL_LOCAL",
        "admission_receipt_sha256": cfg.admission_receipt_sha256,
        "query_sha256": result.query_sha256,
    }
    return {
        "status": "OK" if hits else "NO_MATCH",
        "generation_id": result.generation_id,
        "revision_id": result.revision_id,
        "video_space_id": result.video_space_id,
        "profile_fingerprint": result.profile_fingerprint,
        "hits": hits,
        "runtime_mode": "PERSONAL_LOCAL",
        "authority_receipt": receipt,
    }


@dataclass(frozen=True)
class _EmergencyContainmentSpec:
    retriever: Callable[..., Any]
    args: tuple[Any, ...]
    kwargs: dict[str, Any]
    local_policy: object | None
    authority: object
    text_runtime: object | None


_CONTAINMENT_KEYS = frozenset({"retriever", "args", "kwargs", "local_policy", "authority", "text_runtime"})


def _bind_emergency_containment_spec(options: dict[str, Any]) -> _EmergencyContainmentSpec:
    if set(options) != _CONTAINMENT_KEYS:
        missing = _CONTAINMENT_KEYS - set(options)
        if missing:
            raise TypeError(f"missing required arguments: {sorted(missing)}")
        unknown = set(options) - _CONTAINMENT_KEYS
        raise TypeError(f"unexpected keyword argument {sorted(unknown)[0]!r}")
    return _EmergencyContainmentSpec(**options)


def _check_emergency_stop_or_teardown(
    session: ActualPilotRetrievalSession,
    local_policy: object,
    authority: object,
) -> None:
    from .local_policy_authority import assert_no_emergency_stop

    try:
        assert_no_emergency_stop(local_policy)
    except ValueError:
        authority.run_budget.terminate("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
        session._release_resident_lock_and_runtime()
        session._terminate_tracked_workers()
        raise


def _emergency_stop_watcher_loop(
    stop_event: threading.Event,
    emergency_triggered: threading.Event,
    session: ActualPilotRetrievalSession,
    spec: _EmergencyContainmentSpec,
) -> None:
    from .local_policy_authority import assert_no_emergency_stop

    while not stop_event.wait(0.05):
        try:
            assert_no_emergency_stop(spec.local_policy)
        except ValueError:
            emergency_triggered.set()
            _terminate_run_budget_quietly(spec.authority, "LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
            session._terminate_tracked_workers()
            _invoke_first_hook_quietly(spec.text_runtime, ("cancel", "abort", "close"))
            return


def _run_emergency_contained_retrieval(
    session: ActualPilotRetrievalSession,
    spec: _EmergencyContainmentSpec,
) -> Any:
    if spec.local_policy is None:
        return spec.retriever(*spec.args, **spec.kwargs)
    _check_emergency_stop_or_teardown(session, spec.local_policy, spec.authority)
    stop_event = threading.Event()
    emergency_triggered = threading.Event()
    watcher = threading.Thread(
        target=lambda: _emergency_stop_watcher_loop(stop_event, emergency_triggered, session, spec),
        name="vip-emergency-stop-watcher",
        daemon=True,
    )
    watcher.start()
    try:
        result = spec.retriever(*spec.args, **spec.kwargs)
    except BaseException as exc:
        stop_event.set()
        watcher.join(timeout=1.0)
        is_emergency = emergency_triggered.is_set() or (
            isinstance(exc, ValueError) and str(exc) == "LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"
        )
        if is_emergency:
            session._release_resident_lock_and_runtime()
            session._terminate_tracked_workers()
            if emergency_triggered.is_set():
                raise ValueError("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
        raise
    finally:
        stop_event.set()
        watcher.join(timeout=1.0)
    if emergency_triggered.is_set():
        session._release_resident_lock_and_runtime()
        session._terminate_tracked_workers()
        raise ValueError("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
    _check_emergency_stop_or_teardown(session, spec.local_policy, spec.authority)
    return result


@dataclass(frozen=True)
class _PreparedPilotQuery:
    query: str
    top_k: int
    is_open_query: bool
    query_sha256: str
    authority: Any
    admission_trust: Any
    payload: Mapping[str, Any]
    local_policy: Any
    now_utc: datetime
    effective_max_queries: int
    effective_max_campaign_model_loads: int


def _require_verified_pilot_retrieval_authority(authority: object) -> Any:
    from . import pilot_authority

    if type(authority) is not pilot_authority.PilotRetrievalAuthority or authority.test_only:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_GRANT_REQUIRED")
    if authority._seal is not pilot_authority._VERIFIED_AUTHORITY_SEAL:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_GRANT_REQUIRED")
    return authority


def _require_actual_pilot_admission_trust(admission_trust: object) -> Any:
    from persistent_local_index.video_persistence import ActualPilotAdmissionTrustExpectation

    if type(admission_trust) is not ActualPilotAdmissionTrustExpectation:
        raise ValueError("ACTUAL_PILOT_ADMISSION_TRUST_REQUIRED")
    return admission_trust


def _extract_sealed_authority_index(payload: Mapping[str, Any]) -> tuple[Mapping[str, Any], str]:
    try:
        sealed = payload["sealed_index"]
        admission_digest = payload["pilot_admission_receipt_sha256"]
    except (KeyError, TypeError) as exc:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID") from exc
    if not isinstance(sealed, Mapping):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    return sealed, admission_digest


def _verify_config_matches_sealed_index(
    config: ActualPilotRetrievalConfig,
    sealed: Mapping[str, Any],
    admission_digest: object,
) -> None:
    expected_pairs = (
        (sealed.get("generation_id"), config.generation_id),
        (sealed.get("revision_id"), config.revision_id),
        (sealed.get("space_id"), config.video_space_id),
        (admission_digest, config.admission_receipt_sha256),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")


def _verify_video_runtime_matches_config(video_runtime: Any, config: ActualPilotRetrievalConfig) -> None:
    video_profile = video_runtime.profile
    runtime_identity = getattr(video_profile, "runtime_identity", None) or getattr(
        video_runtime, "runtime_identity", None
    )
    if getattr(video_profile, "profile_fingerprint", None) != config.profile_fingerprint:
        raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")
    if runtime_identity != config.runtime_identity:
        raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")


def _check_live_hardware_se_status(
    config: ActualPilotRetrievalConfig,
    status_checker: Callable[[], object] | None,
    now_utc: datetime,
) -> None:
    from .pilot_operational_status import load_current_operational_status

    current_status = (
        status_checker()
        if status_checker is not None
        else load_current_operational_status(
            expected_release_sha256=config.expected_operational_release_sha256,
            expected_attempt_id=config.attempt_id,
        )
    )
    _validate_live_operational_status(
        current_status,
        expected_release_sha256=config.expected_operational_release_sha256,
        expected_attempt_id=config.attempt_id,
        now_utc=now_utc,
    )


def _validate_pilot_search_preconditions(
    session: ActualPilotRetrievalSession,
    query: str,
    top_k: int,
) -> tuple[bool, str, Any, Any]:
    session._check_not_closed_or_cancelled()
    if type(top_k) is not int or not 1 <= top_k <= MAX_OPEN_QUERY_TOP_K:
        raise ValueError("ACTUAL_PILOT_TOP_K_INVALID")
    is_open_query = session._is_open_query_mode()
    if is_open_query:
        query_sha256 = _validate_open_query_input(query, max_query_chars=session._config.max_query_chars)
    else:
        query_sha256 = hashlib.sha256(_encode_strict_utf8_query(query)).hexdigest()
    if session._standalone_mode:
        _require_offline_containment(session._env_provider() if session._env_provider is not None else None)
    authority = _require_verified_pilot_retrieval_authority(session._retrieval_authority)
    admission_trust = _require_actual_pilot_admission_trust(session._admission_trust)
    if not session._standalone_mode:
        _verify_real_eg2_runtime_provenance(session._runtime)
    return is_open_query, query_sha256, authority, admission_trust


def _revalidate_live_authority_for_query(
    session: ActualPilotRetrievalSession,
    authority: Any,
    now_utc: datetime,
) -> Any:
    if session._config.authority_mode == "LOCAL_POLICY":
        from .local_policy_authority import (
            assert_no_emergency_stop,
            load_pinned_local_policy_authority,
            require_local_policy_offline_env,
            require_local_policy_operation,
            require_local_policy_workspace,
        )

        local_policy = load_pinned_local_policy_authority(
            session._config.local_policy_path,
            session._config.expected_local_policy_sha256,
            now_utc=now_utc,
        )
        with session._session_lock:
            session._cached_local_policy = local_policy
        require_local_policy_operation(local_policy, "RETRIEVAL")
        try:
            assert_no_emergency_stop(local_policy)
        except ValueError:
            authority.run_budget.terminate("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
            raise
        require_local_policy_workspace(local_policy, session._config.reservation_dir)
        require_local_policy_offline_env(
            local_policy,
            session._env_provider() if session._env_provider is not None else None,
        )
        return local_policy
    try:
        _check_live_hardware_se_status(session._config, session._operational_status_checker, now_utc)
    except Exception as exc:
        authority.run_budget.terminate("OPERATIONAL_STATUS_INVALID")
        code = str(exc).partition(":")[0]
        if _SAFE_CODE.fullmatch(code) is not None and code.startswith("ACTUAL_PILOT_"):
            raise ValueError(code) from exc
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID") from exc
    return None


def _verify_fixed_query_authorization(
    config: ActualPilotRetrievalConfig,
    query_sha256: str,
    expected_query_sha256: str | None,
) -> None:
    if query_sha256 != expected_query_sha256:
        raise ValueError("ACTUAL_PILOT_QUERY_NOT_AUTHORIZED")
    if config.allowed_query_sha256s is not None and query_sha256 not in config.allowed_query_sha256s:
        raise ValueError("ACTUAL_PILOT_QUERY_NOT_AUTHORIZED")


def _resolve_effective_pilot_budgets(
    config: ActualPilotRetrievalConfig,
    is_open_query: bool,
    authority_max_queries: int,
    local_policy: Any,
) -> tuple[int, int]:
    if is_open_query:
        return _compute_open_query_budgets(
            config, authority_max_queries=authority_max_queries, local_policy=local_policy,
        )
    effective_max_queries = min(config.max_queries, authority_max_queries)
    if local_policy is not None:
        effective_max_queries = min(
            effective_max_queries, local_policy.payload["attempt_budget"]["max_queries"],
        )
    if not _is_positive_int(effective_max_queries):
        raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED")
    effective_loads = min(config.max_campaign_model_loads, effective_max_queries, HARD_MAX_CAMPAIGN_MODEL_LOADS)
    return effective_max_queries, effective_loads


def _verify_live_query_identity_and_commitment(
    session: ActualPilotRetrievalSession,
    authority: Any,
    local_policy: Any,
    query: str,
    query_sha256: str,
) -> tuple[str, int]:
    payload = authority.payload
    sealed, admission_digest = _extract_sealed_authority_index(payload)
    try:
        authority_max_queries = payload["limits"]["max_queries"]
    except (KeyError, TypeError) as exc:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID") from exc
    expected_query_sha256, effective_max_chars = _validate_retrieval_authority_query_scope(
        session._config, payload, authority.run_budget,
    )
    is_open = session._is_open_query_mode()
    if is_open and effective_max_chars is not None:
        query_sha256 = _validate_open_query_input(query, max_query_chars=effective_max_chars)
    session._check_session_ttl(authority=authority, authority_payload=payload, local_policy=local_policy)
    _verify_config_matches_sealed_index(session._config, sealed, admission_digest)
    if not session._standalone_mode:
        _verify_video_runtime_matches_config(session._runtime.video_runtime, session._config)
    if not is_open:
        _verify_fixed_query_authorization(session._config, query_sha256, expected_query_sha256)
    return query_sha256, authority_max_queries


def _prepare_authorized_pilot_query(
    session: ActualPilotRetrievalSession,
    query: str,
    top_k: int,
) -> _PreparedPilotQuery:
    is_open_query, query_sha256, authority, admission_trust = _validate_pilot_search_preconditions(
        session, query, top_k,
    )
    now_utc = session._now_provider()
    try:
        local_policy = _revalidate_live_authority_for_query(session, authority, now_utc)
        query_sha256, authority_max_queries = _verify_live_query_identity_and_commitment(
            session, authority, local_policy, query, query_sha256,
        )
        max_q, max_loads = _resolve_effective_pilot_budgets(
            session._config, is_open_query, authority_max_queries, local_policy,
        )
        return _PreparedPilotQuery(
            payload=authority.payload,
            query=query,
            top_k=top_k,
            is_open_query=is_open_query,
            query_sha256=query_sha256,
            authority=authority,
            admission_trust=admission_trust,
            local_policy=local_policy,
            now_utc=now_utc,
            effective_max_queries=max_q,
            effective_max_campaign_model_loads=max_loads,
        )
    except BaseException:
        if session._resident_mps_lock_fd is not None or session._loaded_text_runtime is not None:
            session._terminate_tracked_workers()
            session._release_resident_after_active_execution()
        raise


def _authenticate_pilot_snapshot_for_query(
    session: ActualPilotRetrievalSession,
    prepared: _PreparedPilotQuery,
) -> Any:
    from .pilot_retrieval import (
        authenticate_actual_pilot_video_snapshot,
        verify_historical_build_evidence,
    )

    authenticator = session._snapshot_authenticator or authenticate_actual_pilot_video_snapshot
    authenticated = authenticator(session._config.index_root, prepared.authority, prepared.admission_trust)
    snapshot = getattr(authenticated, "snapshot", None)
    if snapshot is None:
        raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")
    expected_pairs = (
        (getattr(snapshot, "generation_id", None), session._config.generation_id),
        (getattr(snapshot, "revision_id", None), session._config.revision_id),
        (getattr(snapshot, "video_space_id", None), session._config.video_space_id),
        (getattr(snapshot, "runtime_identity", None), session._config.profile_fingerprint),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")
    if session._standalone_mode:
        verify_historical_build_evidence(
            authenticated,
            prepared.authority,
            historical_build_evidence=session._historical_build_evidence,
        )
    return authenticated


def _consume_fixed_query_reservation_once(
    session: ActualPilotRetrievalSession,
    prepared: _PreparedPilotQuery,
) -> None:
    if prepared.is_open_query:
        return
    from .pilot_execution import consume_operational_reservation

    consumer = session._reservation_consumer or consume_operational_reservation
    with session._session_lock:
        if session._closed:
            raise ValueError("ACTUAL_PILOT_SESSION_CLOSED")
        if session._cancelled:
            raise ValueError("ACTUAL_PILOT_SESSION_CANCELLED")
        if session._reservation_consumed:
            return
        reservation_snapshot = (
            session._reservation_snapshot
            if session._reservation_snapshot is not None
            else _reservation_snapshot_from_authority(prepared.authority)
        )
        consumed = consumer(reservation_snapshot, reservation_dir=session._config.reservation_dir)
        if consumed is not True:
            raise ValueError("ACTUAL_PILOT_RESERVATION_REPLAY_REFUSED")
        session._reservation_consumed = True


def _reserve_durable_pilot_query_unit(
    session: ActualPilotRetrievalSession,
    prepared: _PreparedPilotQuery,
) -> int:
    if prepared.is_open_query:
        open_query_ledger = _DurableOpenQueryLedger(
            prepared.local_policy.audit_ledger_path.parent,
            policy_id=prepared.local_policy.policy_id,
            retrieval_authority_id=prepared.authority.authority_id,
            generation_id=session._config.generation_id,
        )
        return open_query_ledger.reserve_query_and_optional_model_load(
            need_model_load=bool(session._standalone_mode and session._loaded_text_runtime is None),
            max_queries=prepared.effective_max_queries,
            max_campaign_model_loads=prepared.effective_max_campaign_model_loads,
        )
    ledger = _DurableQueryBudgetLedger(session._config.reservation_dir, prepared.authority.digest)
    return ledger.reserve_query_unit(max_queries=prepared.effective_max_queries)


def _ensure_standalone_pilot_text_runtime(session: ActualPilotRetrievalSession) -> Any:
    session._check_not_closed_or_cancelled()
    if session._loaded_text_runtime is None:
        candidate_runtime = session._text_runtime_loader()
        _verify_standalone_text_runtime_provenance(candidate_runtime)
        _verify_video_runtime_matches_config(candidate_runtime, session._config)
        session._loaded_text_runtime = candidate_runtime
    text_runtime = session._loaded_text_runtime
    _verify_standalone_text_runtime_provenance(text_runtime)
    _verify_video_runtime_matches_config(text_runtime, session._config)
    return text_runtime


def _execute_standalone_pilot_query(
    session: ActualPilotRetrievalSession,
    prepared: _PreparedPilotQuery,
    authenticated: Any,
    queries_used: int,
) -> tuple[Any, object]:
    from .pilot_retrieval import retrieve_actual_pilot_video_windows_standalone

    text_runtime = _ensure_standalone_pilot_text_runtime(session)
    telemetry = _sample_session_telemetry(session, session._standalone_text_query_inputs)
    if prepared.local_policy is not None:
        from .local_policy_authority import require_local_policy_resource_and_budget

        _check_emergency_stop_or_teardown(session, prepared.local_policy, prepared.authority)
        require_local_policy_resource_and_budget(
            prepared.local_policy,
            model_loads=telemetry.model_loads,
            encoded_inputs=telemetry.text_query_inputs + 1,
            elapsed_seconds=telemetry.elapsed_seconds,
            peak_rss_bytes=telemetry.peak_rss_bytes,
            mps_driver_bytes=telemetry.mps_driver_bytes,
            temp_bytes=telemetry.temp_bytes,
            queries_used=queries_used,
        )
    session._check_not_closed_or_cancelled()
    retriever = session._window_retriever or retrieve_actual_pilot_video_windows_standalone
    retriever_kwargs: dict[str, Any] = {
        "historical_build_evidence": session._historical_build_evidence,
        "session_telemetry": telemetry,
        "expected_runtime_identity": session._config.runtime_identity,
        "top_k": prepared.top_k,
    }
    if retriever is retrieve_actual_pilot_video_windows_standalone or _callable_accepts_kwarg(retriever, "now_utc"):
        retriever_kwargs["now_utc"] = prepared.now_utc
    res = session._invoke_retriever_with_emergency_containment(
        retriever=retriever,
        args=(authenticated, text_runtime, prepared.query, prepared.authority),
        kwargs=retriever_kwargs,
        local_policy=prepared.local_policy,
        authority=prepared.authority,
        text_runtime=text_runtime,
    )
    session._standalone_text_query_inputs += 1
    return res, text_runtime


def _execute_pilot_query_under_mps_lock(
    session: ActualPilotRetrievalSession,
    prepared: _PreparedPilotQuery,
) -> tuple[Any, object]:
    from .pilot_retrieval import retrieve_actual_pilot_video_windows

    session._check_not_closed_or_cancelled()
    session._check_session_ttl(
        authority=prepared.authority,
        authority_payload=prepared.payload,
        local_policy=prepared.local_policy,
    )
    authenticated = _authenticate_pilot_snapshot_for_query(session, prepared)
    _consume_fixed_query_reservation_once(session, prepared)
    queries_used = _reserve_durable_pilot_query_unit(session, prepared)
    if session._standalone_mode:
        return _execute_standalone_pilot_query(session, prepared, authenticated, queries_used)
    retriever = session._window_retriever or retrieve_actual_pilot_video_windows
    res = retriever(authenticated, session._runtime, prepared.query, prepared.authority, top_k=prepared.top_k)
    return res, session._runtime


def _run_pilot_query_with_mps_lane(
    session: ActualPilotRetrievalSession,
    prepared: _PreparedPilotQuery,
) -> tuple[Any, object]:
    if not session._standalone_mode:
        with session._mps_lock.acquire():
            return _execute_pilot_query_under_mps_lock(session, prepared)
    with session._query_execution_lock:
        session._query_execution_owner = threading.get_ident()
        try:
            session._check_not_closed_or_cancelled()
            if session._resident_mps_lock_fd is None:
                session._resident_mps_lock_fd = session._mps_lock.acquire_nonblocking_fd()
            result, active_runtime = _execute_pilot_query_under_mps_lock(session, prepared)
            session._check_not_closed_or_cancelled()
            return result, active_runtime
        except BaseException:
            session._terminate_tracked_workers()
            session._release_resident_lock_and_runtime()
            raise
        finally:
            session._query_execution_owner = None


def _verify_result_bindings(
    config: ActualPilotRetrievalConfig,
    prepared: _PreparedPilotQuery,
    result: Any,
) -> None:
    expected_pairs = (
        (result.generation_id, config.generation_id),
        (result.revision_id, config.revision_id),
        (result.profile_fingerprint, config.profile_fingerprint),
        (result.query_sha256, prepared.query_sha256),
        (result.authority_sha256, prepared.authority.digest),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise ValueError("ACTUAL_PILOT_RESULT_BINDING_MISMATCH")


def _finalize_and_audit_pilot_result(
    session: ActualPilotRetrievalSession,
    prepared: _PreparedPilotQuery,
    result: Any,
    active_runtime: object,
) -> dict[str, Any]:
    try:
        _verify_result_bindings(session._config, prepared, result)
        local_sha = prepared.local_policy.policy_sha256 if prepared.local_policy is not None else None
        serialized = serialize_actual_pilot_retrieval_result(
            result,
            admission_receipt_sha256=session._config.admission_receipt_sha256,
            operational_release_sha256=session._config.expected_operational_release_sha256,
            runtime=active_runtime,
            authority_mode=session._config.authority_mode,
            local_policy_sha256=local_sha,
            query_scope_mode=session._config.query_scope_mode,
        )
    except BaseException:
        if session._resident_mps_lock_fd is not None or session._loaded_text_runtime is not None:
            session._terminate_tracked_workers()
            session._release_resident_after_active_execution()
        raise
    if prepared.local_policy is not None:
        from .local_policy_authority import append_local_policy_audit_entry

        append_local_policy_audit_entry(
            prepared.local_policy,
            event_type="RETRIEVAL_QUERY",
            operation="RETRIEVAL",
            outcome=serialized["status"],
            details={
                "generation_id": result.generation_id,
                "revision_id": result.revision_id,
                "query_sha256": prepared.query_sha256,
                "hit_count": len(result.hits),
            },
            now_utc=session._now_provider(),
        )
    return serialized


def _compute_effective_ttl_seconds(
    base_ttl: int,
    authority_payload: Mapping[str, Any],
    local_policy: object | None,
) -> int:
    candidates = [base_ttl]
    limits = authority_payload.get("limits")
    if isinstance(limits, Mapping) and _is_positive_int(limits.get("max_runtime_seconds")):
        candidates.append(limits["max_runtime_seconds"])
    if local_policy is not None:
        max_wall = local_policy.payload.get("resource_ceilings", {}).get("max_wall_clock_seconds")
        if _is_positive_int(max_wall):
            candidates.append(max_wall)
    return min(candidates)


class ActualPilotRetrievalSession:
    """Authorized, fail-closed read-only actual-pilot retrieval session."""

    def __init__(self, **options: Any) -> None:
        opts = _bind_session_init_options(options)
        is_personal_local = _validate_session_init_capabilities(opts)
        self._config = opts.config
        self._personal_local_mode = is_personal_local
        self._retrieval_authority = opts.retrieval_authority
        self._admission_trust = opts.admission_trust
        self._runtime = opts.runtime
        self._standalone_mode = opts.text_runtime_loader is not None
        self._historical_build_evidence = opts.historical_build_evidence
        self._text_runtime_loader = opts.text_runtime_loader
        self._loaded_text_runtime: object | None = None
        self._standalone_text_query_inputs = 0
        self._telemetry_sampler = opts.telemetry_sampler
        self._operational_status_checker = opts.operational_status_checker
        self._reservation_snapshot = (
            dict(opts.reservation_snapshot) if opts.reservation_snapshot is not None else None
        )
        self._workers: list[object] = list(opts.worker_handles)
        self._worker_grace = float(opts.worker_termination_grace_seconds)
        self._now_provider = opts.now_provider or (lambda: datetime.now(timezone.utc))
        self._monotonic_provider = opts.monotonic_provider or time.monotonic
        self._env_provider = opts.env_provider
        self._snapshot_authenticator = opts.snapshot_authenticator
        self._window_retriever = opts.window_retriever
        self._reservation_consumer = opts.reservation_consumer
        self._mps_lock = GlobalMPSConcurrencyLock(resolve_trusted_global_mps_lock_path())
        self._resident_mps_lock_fd: int | None = None
        self._session_start_monotonic = self._monotonic_provider()
        self._session_lock = threading.Lock()
        self._query_execution_lock = threading.Lock()
        self._query_execution_owner: int | None = None
        self._reservation_consumed = False
        self._closed = False
        self._cancelled = False
        self._cancel_audited = False
        self._close_audited = False
        self._cached_local_policy = opts.local_policy
        self._personal_stop_monitor = None
        self._personal_stop_event: threading.Event | None = None
        self._personal_stop_thread: threading.Thread | None = None
        if is_personal_local:
            _start_personal_emergency_stop_watcher(self, opts.emergency_stop_monitor)

    @property
    def config(self) -> object:
        return self._config

    @property
    def closed(self) -> bool:
        return self._closed

    @property
    def cancelled(self) -> bool:
        return self._cancelled

    def _is_open_query_mode(self) -> bool:
        if self._personal_local_mode:
            return False
        return self._config.authority_mode == "LOCAL_POLICY" and self._config.query_scope_mode == "OPEN_QUERY"

    def __enter__(self) -> ActualPilotRetrievalSession:
        return self

    def __exit__(self, _exc_type, _exc, _tb) -> None:
        self.close()

    def __del__(self) -> None:
        fd = getattr(self, "_resident_mps_lock_fd", None)
        if fd is not None:
            self._resident_mps_lock_fd = None
            self._loaded_text_runtime = None
            try:
                GlobalMPSConcurrencyLock.release_fd(fd)
            except Exception:
                pass

    def _release_resident_lock_and_runtime(self) -> None:
        """Deterministically unload resident text runtime and release the global MPS lock."""
        with self._session_lock:
            self._loaded_text_runtime = None
            fd = self._resident_mps_lock_fd
            self._resident_mps_lock_fd = None
        if fd is not None:
            try:
                GlobalMPSConcurrencyLock.release_fd(fd)
            except Exception:
                pass

    def _terminate_tracked_workers(self) -> list[object]:
        with self._session_lock:
            workers = list(self._workers)
        return [
            worker for worker in workers
            if not _terminate_worker_fail_closed(worker, grace_seconds=self._worker_grace)
        ]

    def register_worker(self, worker: object) -> None:
        """Track a spawned model/helper worker for guaranteed teardown on close()."""
        with self._session_lock:
            if self._closed or self._cancelled:
                _terminate_worker_fail_closed(worker, grace_seconds=self._worker_grace)
                raise RuntimeError(
                    "ACTUAL_PILOT_SESSION_CANCELLED" if self._cancelled else "ACTUAL_PILOT_SESSION_CLOSED"
                )
            self._workers.append(worker)

    def surviving_workers(self) -> tuple[object, ...]:
        """Return any tracked worker handles that are still alive."""
        with self._session_lock:
            return tuple(worker for worker in self._workers if _worker_is_alive(worker))

    def _release_resident_after_active_execution(self) -> None:
        """Release resident runtime and MPS lock ONLY after active MPS execution has exited."""
        if self._query_execution_owner == threading.get_ident():
            return
        with self._query_execution_lock:
            self._release_resident_lock_and_runtime()

    def cancel(self, reason: str = "CANCELLED_BY_CALLER") -> None:
        """Cancel this session, wait for active MPS execution to exit, tear down, and audit once."""
        safe_reason = reason if (type(reason) is str and _SAFE_CODE.fullmatch(reason)) else "CANCELLED_BY_CALLER"
        is_open_query = self._is_open_query_mode()
        with self._session_lock:
            self._cancelled = True
            active_runtime = self._loaded_text_runtime
            cached_policy = self._cached_local_policy if (is_open_query and not self._cancel_audited) else None
            if cached_policy is not None:
                self._cancel_audited = True
        if self._personal_local_mode:
            _stop_personal_emergency_stop_monitor(self)
        _terminate_run_budget_quietly(self._retrieval_authority, "SESSION_CANCELLED")
        _invoke_first_hook_quietly(active_runtime, ("cancel", "abort", "close"))
        _append_lifecycle_audit_quietly(self, cached_policy, "CANCELLED", safe_reason)
        if self._terminate_tracked_workers():
            raise RuntimeError("ACTUAL_PILOT_SURVIVING_MODEL_WORKERS_DETECTED")
        self._release_resident_after_active_execution()

    def close(self) -> None:
        """Shut down session, wait for active MPS execution, terminate workers, and release MPS lock."""
        is_open_query = self._is_open_query_mode()
        with self._session_lock:
            self._closed = True
            active_runtime = self._loaded_text_runtime
            cached_policy = self._cached_local_policy if (is_open_query and not self._close_audited) else None
            if cached_policy is not None:
                self._close_audited = True
        if self._personal_local_mode:
            _stop_personal_emergency_stop_monitor(self)
        survivors = self._terminate_tracked_workers()
        _invoke_first_hook_quietly(active_runtime, ("cancel", "abort", "close"))
        if survivors:
            raise RuntimeError("ACTUAL_PILOT_SURVIVING_MODEL_WORKERS_DETECTED")
        self._release_resident_after_active_execution()
        _append_lifecycle_audit_quietly(self, cached_policy, "CLOSED")

    def _effective_session_ttl_seconds(
        self,
        *,
        authority_payload: Mapping[str, Any],
        local_policy: object | None,
    ) -> int:
        return _compute_effective_ttl_seconds(
            self._config.session_ttl_seconds, authority_payload, local_policy,
        )

    def _check_session_ttl(
        self,
        *,
        authority: object,
        authority_payload: Mapping[str, Any],
        local_policy: object | None,
    ) -> None:
        if not self._is_open_query_mode():
            return
        effective_ttl = self._effective_session_ttl_seconds(
            authority_payload=authority_payload, local_policy=local_policy,
        )
        if self._monotonic_provider() - self._session_start_monotonic >= effective_ttl:
            _terminate_run_budget_quietly(authority, "SESSION_TTL_EXPIRED", swallow=False)
            self._release_resident_lock_and_runtime()
            self._terminate_tracked_workers()
            raise ValueError("ACTUAL_PILOT_SESSION_EXPIRED")

    def _check_not_closed_or_cancelled(self) -> None:
        with self._session_lock:
            if self._closed:
                raise ValueError("ACTUAL_PILOT_SESSION_CLOSED")
            if self._cancelled:
                raise ValueError("ACTUAL_PILOT_SESSION_CANCELLED")

    def _invoke_retriever_with_emergency_containment(self, **options: Any) -> Any:
        _ = self._session_lock
        return _run_emergency_contained_retrieval(self, _bind_emergency_containment_spec(options))

    def search(self, query: str, *, top_k: int = 10) -> dict[str, Any]:
        """Execute one fail-closed actual-pilot retrieval query."""
        if self._personal_local_mode:
            return _execute_personal_local_search(self, query, top_k)
        self._check_not_closed_or_cancelled()
        prepared = _prepare_authorized_pilot_query(self, query, top_k)
        result, active_runtime = _run_pilot_query_with_mps_lane(self, prepared)
        return _finalize_and_audit_pilot_result(self, prepared, result, active_runtime)


def execute_actual_pilot_video_search(
    session: object,
    *,
    query: str,
    top_k: int = 10,
) -> dict[str, Any]:
    """Execute one authorized actual-pilot search through a verified session."""
    if type(session) is not ActualPilotRetrievalSession:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SESSION_REQUIRED")
    return session.search(query, top_k=top_k)


def build_actual_pilot_video_search_handler(
    session: object,
) -> Callable[..., dict[str, Any]]:
    """Build an MCP/Bridge-compatible handler wrapping an ActualPilotRetrievalSession."""
    if type(session) is not ActualPilotRetrievalSession:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SESSION_REQUIRED")

    def search_actual_pilot_video(query: str, top_k: int = 10) -> dict[str, Any]:
        try:
            return execute_actual_pilot_video_search(session, query=query, top_k=top_k)
        except ValueError as exc:
            code = str(exc).partition(":")[0]
            if _SAFE_CODE.fullmatch(code) is None:
                code = "ACTUAL_PILOT_RETRIEVAL_FAILED"
            return {"status": "ERROR", "error_code": code, "hits": []}
        except Exception:
            return {"status": "ERROR", "error_code": "ACTUAL_PILOT_RETRIEVAL_FAILED", "hits": []}

    return search_actual_pilot_video


@dataclass(frozen=True)
class ActualPilotSupervisedContext:
    """Live BUILD-bound operational context supplied by a supervised runner."""

    retrieval_authority: object
    admission_trust: object
    runtime: object
    operational_status_checker: Callable[[], object] | None = None
    reservation_snapshot: Mapping[str, object] | None = None
    worker_handles: Sequence[object] = ()
    worker_termination_grace_seconds: float = 0.5
    now_provider: Callable[[], datetime] | None = None
    snapshot_authenticator: Callable[..., Any] | None = None
    window_retriever: Callable[..., Any] | None = None
    reservation_consumer: Callable[..., bool] | None = None


@dataclass(frozen=True)
class ActualPilotStandaloneContext:
    """Standalone post-BUILD RETRIEVAL context requiring no live BUILD runtime."""

    retrieval_authority: object | None
    admission_trust: object | None
    historical_build_evidence: object
    text_runtime_loader: Callable[[], object]
    telemetry_sampler: Callable[[int], object] | None = None
    operational_status_checker: Callable[[], object] | None = None
    reservation_snapshot: Mapping[str, object] | None = None
    worker_handles: Sequence[object] = ()
    worker_termination_grace_seconds: float = 0.5
    now_provider: Callable[[], datetime] | None = None
    monotonic_provider: Callable[[], float] | None = None
    env_provider: Callable[[], Mapping[str, str]] | None = None
    snapshot_authenticator: Callable[..., Any] | None = None
    reservation_consumer: Callable[..., bool] | None = None


def _load_verified_local_policy_output_attestation(
    config: ActualPilotRetrievalConfig,
    local_policy: object,
) -> Any:
    from .local_policy_authority import create_local_policy_output_attestation

    att_raw = _read_verified_pinned_file(
        str(config.local_policy_attestation_path),
        config.expected_local_policy_attestation_sha256,
        code="LOCAL_POLICY_ATTESTATION",
    )
    att_doc = _parse_strict_json_dict(att_raw, invalid_code="LOCAL_POLICY_OUTPUT_ATTESTATION_INVALID")
    local_att = create_local_policy_output_attestation(
        local_policy,
        generation_id=att_doc.get("generation_id"),
        revision_id=att_doc.get("revision_id"),
        output_evidence_sha256=att_doc.get("output_evidence_sha256"),
        seal_sha256=att_doc.get("seal_sha256"),
        inspection_verdict=att_doc.get("inspection_verdict"),
        inspector_id=att_doc.get("inspector_id"),
        inspected_at=att_doc.get("inspected_at"),
    )
    if att_doc.get("attestation_sha256") != local_att.attestation_sha256:
        raise ValueError("LOCAL_POLICY_OUTPUT_ATTESTATION_INVALID")
    return local_att


def _build_local_policy_admission_and_history(
    config: ActualPilotRetrievalConfig,
    local_policy: object,
    local_att: Any,
    authority_doc: Mapping[str, Any],
) -> tuple[Any, Any, dict[str, Any]]:
    from persistent_local_index.video_persistence import (
        ActualPilotAdmissionTrustExpectation,
        video_revision_paths,
    )
    from . import pilot_authority
    paths = video_revision_paths(config.index_root, config.generation_id, config.revision_id)
    admission_raw = _read_pinned_regular_file(
        str(paths.admission_receipt), max_bytes=1_048_576, code="ACTUAL_PILOT_ADMISSION_RECEIPT",
    )
    admission_doc = _parse_strict_json_dict(admission_raw, invalid_code="ACTUAL_PILOT_ADMISSION_RECEIPT_INVALID")
    op_auth = admission_doc.get("operational_authorization")
    if type(op_auth) is not dict:
        raise ValueError("ACTUAL_PILOT_ADMISSION_RECEIPT_INVALID")
    verified_att = pilot_authority.issue_local_policy_verified_output_attestation(
        local_att,
        local_policy,
        execution_identity_sha256=op_auth["execution_identity_sha256"],
        build_authority_sha256=op_auth["build_authority_sha256"],
        source_window_authorization_sha256=op_auth["source_window_authorization_sha256"],
        runtime_representation_identity_sha256=op_auth["runtime_representation_identity_sha256"],
        expected_generation_id=config.generation_id,
        expected_revision_id=config.revision_id,
        expected_output_evidence_sha256=op_auth["output_evidence_sha256"],
        expected_seal_sha256=admission_doc["seal_receipt_sha256"],
    )
    admission_trust = ActualPilotAdmissionTrustExpectation(
        video_generation_id=config.generation_id,
        video_revision_id=config.revision_id,
        admission_receipt_sha256=config.admission_receipt_sha256,
        operational_authorization=verified_att,
        operational_authority_verifier=pilot_authority.verify_actual_pilot_operational_authority,
    )
    window_count = len(tuple(authority_doc["planned_index"]["window_fingerprints"]))
    historical_build_evidence = _build_historical_evidence_from_admission(
        config, admission_doc, hashlib.sha256(admission_raw).hexdigest(), window_count,
    )
    return admission_trust, historical_build_evidence, op_auth


def _build_historical_evidence_from_admission(
    config: ActualPilotRetrievalConfig,
    admission_doc: Mapping[str, Any],
    admission_file_sha256: str,
    window_count: int,
) -> Any:
    from .pilot_retrieval import HistoricalBuildEvidence

    op_auth = admission_doc["operational_authorization"]
    commitments = {**dict(admission_doc["artifact_inventory"]), "admission": admission_file_sha256}
    return HistoricalBuildEvidence(
        generation_id=config.generation_id,
        revision_id=config.revision_id,
        video_space_id=config.video_space_id,
        admission_receipt_sha256=config.admission_receipt_sha256,
        seal_receipt_sha256=admission_doc["seal_receipt_sha256"],
        immutable_manifest_sha256=admission_doc["immutable_manifest_sha256"],
        output_evidence_sha256=op_auth["output_evidence_sha256"],
        build_authority_sha256=op_auth["build_authority_sha256"],
        historical_video_inputs=window_count,
        artifact_commitments=commitments,
        decision=admission_doc["decision"],
    )


def _build_local_policy_operational_release(
    config: ActualPilotRetrievalConfig,
    local_policy: Any,
    authority_doc: Mapping[str, Any],
    op_auth: Mapping[str, Any],
) -> Any:
    from . import pilot_authority
    from .source_authority.signature_check import TrustStore

    trust_snap = pilot_authority.PilotTrustSnapshot(TrustStore(anchors={}), {}, local_policy.policy_sha256)
    return pilot_authority.VerifiedPilotOperationalRelease(
        release_id=f"local-policy:{local_policy.policy_id}",
        digest=local_policy.policy_sha256,
        envelope_bytes=b"{}",
        payload={
            "attempt_id": config.attempt_id,
            "reservation_id": config.reservation_id,
            "workload_sha256": authority_doc.get("workload_sha256", config.expected_retrieval_authority_sha256),
            "evidence_namespace": str(config.reservation_dir.resolve(strict=False)),
            "execution_identity_sha256": op_auth["execution_identity_sha256"],
            "runtime_representation_identity_sha256": op_auth["runtime_representation_identity_sha256"],
            "build_authority_sha256": op_auth["build_authority_sha256"],
            "resource_ceilings": dict(local_policy.payload["resource_ceilings"]),
        },
        trust_snapshot=trust_snap,
        status_revalidator=lambda: trust_snap,
        test_only=False,
        current_status=None,
        trust_config_sha256=local_policy.policy_sha256,
        _seal=pilot_authority._VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )


def _build_local_policy_retrieval_authority(
    config: ActualPilotRetrievalConfig,
    local_policy: Any,
    authority_doc: Mapping[str, Any],
    op_auth: Mapping[str, Any],
) -> tuple[Any, dict[str, Any]]:
    from . import pilot_authority

    op_release = _build_local_policy_operational_release(config, local_policy, authority_doc, op_auth)
    corpus_assets = authority_doc["corpus"]["assets"]
    limits = dict(authority_doc["limits"])
    expected_query_sha, _ = _validate_retrieval_authority_query_scope(config, authority_doc)
    is_open_query = config.query_scope_mode == "OPEN_QUERY"
    authority_id = authority_doc.get("authority_id", f"local-policy-ret:{config.attempt_id}")
    run_budget = pilot_authority.PilotRunBudget(
        authority_id,
        op_auth["build_authority_sha256"],
        limits,
        None if is_open_query else expected_query_sha,
        tuple(asset["source_sha256"] for asset in corpus_assets),
        allow_open_queries=is_open_query,
        _seal=pilot_authority.PilotRunBudget._SEAL,
    )
    run_budget.bind_assets(
        tuple((asset["source_sha256"], asset["source_revision_id"]) for asset in corpus_assets)
    )
    build_authority = pilot_authority.PilotBuildAuthority(
        authority_id=f"local-policy-build:{config.attempt_id}",
        digest=op_auth["build_authority_sha256"],
        payload={"limits": limits},
        run_budget=run_budget,
        _seal=pilot_authority._VERIFIED_AUTHORITY_SEAL,
        test_only=False,
        trust_config_sha256=local_policy.policy_sha256,
        operational_release=op_release,
    )
    retrieval_authority = pilot_authority.PilotRetrievalAuthority(
        authority_id=authority_id,
        digest=config.expected_retrieval_authority_sha256,
        build_authority_sha256=op_auth["build_authority_sha256"],
        payload={
            **authority_doc,
            "authority_mode": "LOCAL_POLICY",
            "local_policy_path": str(config.local_policy_path),
        },
        build_authority=build_authority,
        run_budget=run_budget,
        _seal=pilot_authority._VERIFIED_AUTHORITY_SEAL,
        test_only=False,
        trust_config_sha256=local_policy.policy_sha256,
        operational_release=op_release,
    )
    return retrieval_authority, limits


def _load_optional_direct_modality_identity(config: ActualPilotRetrievalConfig) -> Any:
    if config.direct_modality_identity_path is None:
        return None
    from .local_semantic import DirectModalityEG2Identity

    dm_raw = _read_verified_pinned_file(
        str(config.direct_modality_identity_path),
        config.expected_direct_modality_identity_sha256,
        code="DIRECT_MODALITY_IDENTITY",
    )
    dm_doc = _parse_strict_json_dict(dm_raw, invalid_code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    return DirectModalityEG2Identity(**dm_doc)


def _resolve_direct_modality_precall_binding(
    config: ActualPilotRetrievalConfig,
    direct_identity: Any,
) -> tuple[tuple[str, str], Any, str]:
    from .eg2_candidate_identity import EG2CandidatePrecallBinding, LocalV2ServingPrecallBinding
    from .eg2_model_loader import _build_direct_modality_eg2_profiles

    if direct_identity is None:
        raise ValueError("ACTUAL_PILOT_DIRECT_MODALITY_IDENTITY_REQUIRED")
    profiles = _build_direct_modality_eg2_profiles(direct_identity)
    expected_fps = (profiles[0].profile_fingerprint, profiles[1].profile_fingerprint)
    if expected_fps[1] != config.profile_fingerprint:
        raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")
    if config.precall_binding_path is None or config.expected_precall_binding_sha256 is None:
        raise ValueError("EG2_PRECALL_BINDING_REQUIRED")
    binding_raw = _read_pinned_regular_file(
        str(config.precall_binding_path), max_bytes=1_048_576, code="ACTUAL_PILOT_PRECALL_BINDING",
    )
    try:
        binding = LocalV2ServingPrecallBinding.from_json(binding_raw)
    except ValueError:
        binding = EG2CandidatePrecallBinding.from_json(binding_raw)
    if binding.sha256 != config.expected_precall_binding_sha256:
        raise ValueError("ACTUAL_PILOT_PRECALL_BINDING_SHA256_MISMATCH")
    return expected_fps, binding, binding.sha256


def _make_local_policy_text_runtime_loader(
    config: ActualPilotRetrievalConfig,
    local_policy: Any,
    direct_identity: Any,
) -> Callable[[], object]:
    def _default_text_runtime_loader() -> object:
        from .eg2_model_loader import load_controlled_local_eg2_runtime

        ident = local_policy.payload["pinned_identities"]
        rep_version = ident["representation_version"]
        expected_fps, binding, binding_digest = (
            _resolve_direct_modality_precall_binding(config, direct_identity)
            if rep_version == "direct-modality-v2"
            else (None, None, None)
        )
        _point_rt, video_rt = load_controlled_local_eg2_runtime(
            model_root=config.model_root,
            model_revision=ident["model_revision"],
            weights_sha256=ident["weights_sha256"],
            processor_digest=ident["processor_digest"],
            processor_observations_out=[],
            model_entry_observations_out=[],
            artifact_inventory_sha256=ident["model_inventory_sha256"],
            representation_version=rep_version,
            direct_modality_identity=direct_identity,
            expected_profile_fingerprints=expected_fps,
            precall_binding=binding,
            expected_binding_digest=binding_digest,
        )
        return video_rt

    return _default_text_runtime_loader


def _record_open_query_session_opened(
    config: ActualPilotRetrievalConfig,
    local_policy: Any,
    retrieval_authority: Any,
    now_utc: datetime | None = None,
) -> None:
    from .local_policy_authority import append_local_policy_audit_entry

    authority_max_queries = retrieval_authority.payload.get("limits", {}).get("max_queries")
    if not _is_positive_int(authority_max_queries):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    assert isinstance(authority_max_queries, int)
    effective_max_queries, effective_max_loads = _compute_open_query_budgets(
        config, authority_max_queries=authority_max_queries, local_policy=local_policy,
    )
    open_ledger = _DurableOpenQueryLedger(
        local_policy.audit_ledger_path.parent,
        policy_id=local_policy.policy_id,
        retrieval_authority_id=retrieval_authority.authority_id,
        generation_id=config.generation_id,
    )
    open_ledger.record_session_opened(
        max_queries=effective_max_queries,
        max_campaign_model_loads=effective_max_loads,
    )
    audit_kwargs: dict[str, Any] = {"now_utc": now_utc} if now_utc is not None else {}
    append_local_policy_audit_entry(
        local_policy,
        event_type="RETRIEVAL_SESSION_OPENED",
        operation="RETRIEVAL",
        outcome="OPENED",
        details={
            "generation_id": config.generation_id,
            "revision_id": config.revision_id,
            "query_scope_mode": "OPEN_QUERY",
        },
        **audit_kwargs,
    )


def _require_complete_local_policy_standalone_paths(config: ActualPilotRetrievalConfig) -> None:
    if config.model_root is None or config.local_policy_attestation_path is None:
        raise ValueError("LOCAL_POLICY_STANDALONE_CONFIG_INCOMPLETE")
    if config.expected_local_policy_attestation_sha256 is None:
        raise ValueError("LOCAL_POLICY_STANDALONE_CONFIG_INCOMPLETE")


def _open_standalone_local_policy_from_config(
    config: ActualPilotRetrievalConfig,
    local_policy: object,
    authority_raw: bytes,
    *,
    runtime_loader_override: Callable[[], object] | None = None,
) -> ActualPilotRetrievalSession:
    """Open a standalone LOCAL_POLICY retrieval session directly from pinned disk artifacts."""
    from .local_policy_authority import require_local_policy_offline_env

    require_local_policy_offline_env(local_policy)
    _require_complete_local_policy_standalone_paths(config)
    authority_doc = _parse_strict_json_dict(authority_raw, invalid_code="ACTUAL_PILOT_RETRIEVAL_AUTHORITY_INVALID")
    local_att = _load_verified_local_policy_output_attestation(config, local_policy)
    admission_trust, historical_build_evidence, op_auth = _build_local_policy_admission_and_history(
        config, local_policy, local_att, authority_doc,
    )
    retrieval_authority, limits = _build_local_policy_retrieval_authority(
        config, local_policy, authority_doc, op_auth,
    )
    direct_identity = _load_optional_direct_modality_identity(config)
    loader = runtime_loader_override or _make_local_policy_text_runtime_loader(
        config, local_policy, direct_identity,
    )
    if config.query_scope_mode == "OPEN_QUERY":
        _record_open_query_session_opened(config, local_policy, retrieval_authority)
    return ActualPilotRetrievalSession(
        config=config,
        retrieval_authority=retrieval_authority,
        admission_trust=admission_trust,
        runtime=None,
        historical_build_evidence=historical_build_evidence,
        text_runtime_loader=loader,
        local_policy=local_policy,
    )


def _load_verified_personal_video_profile(config: Any) -> Any:
    from .eg2_model_loader import _build_direct_modality_eg2_profiles
    from .local_semantic import DirectModalityEG2Identity

    raw = _read_verified_pinned_file(
        str(config.direct_modality_identity_path),
        config.expected_direct_modality_identity_sha256,
        code="PERSONAL_LOCAL_DIRECT_MODALITY_IDENTITY",
    )
    identity = DirectModalityEG2Identity(**json.loads(raw.decode("utf-8", "strict")))
    profile = _build_direct_modality_eg2_profiles(identity)[1]
    if profile.profile_fingerprint != config.profile_fingerprint:
        raise ValueError("PERSONAL_LOCAL_RUNTIME_IDENTITY_MISMATCH")
    return profile


def _check_personal_worker_startup_telemetry(telemetry: Mapping[str, Any]) -> None:
    if telemetry.get("peak_rss_bytes", PERSONAL_LOCAL_MAX_RSS_BYTES + 1) > PERSONAL_LOCAL_MAX_RSS_BYTES:
        raise ValueError("PERSONAL_LOCAL_RESOURCE_CEILING_EXCEEDED")
    if telemetry.get("mps_driver_bytes", PERSONAL_LOCAL_MAX_MPS_BYTES + 1) > PERSONAL_LOCAL_MAX_MPS_BYTES:
        raise ValueError("PERSONAL_LOCAL_RESOURCE_CEILING_EXCEEDED")


def _issue_personal_local_session_grants(config: Any) -> tuple[Any, Any]:
    from .personal_local_retrieval import (
        issue_personal_local_admission_trust_expectation,
        issue_personal_local_retrieval_authority,
    )

    authority = issue_personal_local_retrieval_authority(
        generation_id=config.generation_id,
        revision_id=config.revision_id,
        video_space_id=config.video_space_id,
        profile_fingerprint=config.profile_fingerprint,
        runtime_identity=config.runtime_identity,
        admission_receipt_sha256=config.admission_receipt_sha256,
    )
    commits = config.artifact_commitments
    trust = issue_personal_local_admission_trust_expectation(
        generation_id=config.generation_id,
        revision_id=config.revision_id,
        admission_receipt_sha256=config.admission_receipt_sha256,
        manifest_sha256=commits["manifest"],
        database_sha256=commits["database"],
        vectors_sha256=commits["vectors"],
        seal_sha256=commits["seal"],
        model_identity=config.profile_fingerprint,
    )
    return authority, trust


def _open_personal_local_session_from_config(
    config: Any,
    supervised_context: object | None,
    standalone_context: object | None,
) -> ActualPilotRetrievalSession:
    if supervised_context is not None or standalone_context is not None:
        raise ValueError("PERSONAL_LOCAL_CONTEXT_AMBIGUOUS")
    _require_offline_containment()
    authority, trust = _issue_personal_local_session_grants(config)
    session_holder: dict[str, ActualPilotRetrievalSession] = {}

    def personal_runtime_loader() -> object:
        from .local_semantic import CheckedRealEG2Runtime
        from .personal_local_model_worker import PersonalLocalModelWorker

        profile = _load_verified_personal_video_profile(config)
        worker = PersonalLocalModelWorker(session_holder["session"], config)
        _check_personal_worker_startup_telemetry(worker.last_telemetry or {})
        return CheckedRealEG2Runtime(
            profile=profile,
            text_encoder=worker.embed_texts,
            video_encoder=lambda _windows: (_ for _ in ()).throw(
                ValueError("PERSONAL_LOCAL_VIDEO_ENCODER_NOT_AVAILABLE")
            ),
            image_encoder=None,
            is_test_double=False,
        )

    session = ActualPilotRetrievalSession(
        config=config,
        retrieval_authority=authority,
        admission_trust=trust,
        runtime=None,
        text_runtime_loader=personal_runtime_loader,
    )
    session_holder["session"] = session
    return session


def _resolve_context_startup_now(
    standalone_context: ActualPilotStandaloneContext | None,
    supervised_context: ActualPilotSupervisedContext | None,
) -> datetime | None:
    for ctx in (standalone_context, supervised_context):
        if ctx is not None and ctx.now_provider is not None:
            return ctx.now_provider()
    return None


def _verify_startup_release_and_authority_files(
    config: ActualPilotRetrievalConfig,
    standalone_context: ActualPilotStandaloneContext | None,
    supervised_context: ActualPilotSupervisedContext | None,
) -> tuple[Any, bytes]:
    local_policy = None
    if config.authority_mode == "LOCAL_POLICY":
        from .local_policy_authority import (
            assert_no_emergency_stop,
            load_pinned_local_policy_authority,
            require_local_policy_operation,
            require_local_policy_workspace,
        )

        local_policy = load_pinned_local_policy_authority(
            config.local_policy_path,
            config.expected_local_policy_sha256,
            now_utc=_resolve_context_startup_now(standalone_context, supervised_context),
        )
        require_local_policy_operation(local_policy, "RETRIEVAL")
        assert_no_emergency_stop(local_policy)
        require_local_policy_workspace(local_policy, config.reservation_dir)
    else:
        _read_verified_pinned_file(
            str(config.operational_release_path),
            config.expected_operational_release_sha256,
            code="ACTUAL_PILOT_OPERATIONAL_RELEASE",
        )
    authority_raw = _read_verified_pinned_file(
        str(config.retrieval_authority_path),
        config.expected_retrieval_authority_sha256,
        code="ACTUAL_PILOT_RETRIEVAL_AUTHORITY",
    )
    return local_policy, authority_raw


def _validate_standalone_context_grants(
    config: ActualPilotRetrievalConfig,
    standalone_context: object,
) -> Any:
    from .pilot_retrieval import HistoricalBuildEvidence

    if type(standalone_context) is not ActualPilotStandaloneContext:
        raise ValueError("ACTUAL_PILOT_STANDALONE_CONTEXT_INVALID")
    if not callable(standalone_context.text_runtime_loader):
        raise ValueError("ACTUAL_PILOT_TEXT_RUNTIME_LOADER_REQUIRED")
    _require_offline_containment(
        standalone_context.env_provider() if standalone_context.env_provider is not None else None
    )
    authority = _require_verified_pilot_retrieval_authority(standalone_context.retrieval_authority)
    _require_actual_pilot_admission_trust(standalone_context.admission_trust)
    if type(standalone_context.historical_build_evidence) is not HistoricalBuildEvidence:
        raise ValueError("ACTUAL_PILOT_HISTORICAL_BUILD_EVIDENCE_REQUIRED")
    if config.authority_mode != "LOCAL_POLICY":
        now = (standalone_context.now_provider or (lambda: datetime.now(timezone.utc)))()
        _check_live_hardware_se_status(config, standalone_context.operational_status_checker, now)
    return authority


def _open_from_standalone_context(
    config: ActualPilotRetrievalConfig,
    standalone_context: object,
    local_policy: Any,
    authority_raw: bytes,
) -> ActualPilotRetrievalSession:
    authority = _validate_standalone_context_grants(config, standalone_context)
    assert isinstance(standalone_context, ActualPilotStandaloneContext)
    sealed, admission_digest = _extract_sealed_authority_index(authority.payload)
    _verify_config_matches_sealed_index(config, sealed, admission_digest)
    _validate_retrieval_authority_query_scope(config, authority.payload, authority.run_budget)
    if config.authority_mode == "LOCAL_POLICY" and config.query_scope_mode == "OPEN_QUERY":
        disk_doc = _parse_strict_json_dict(authority_raw, invalid_code="ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
        _validate_retrieval_authority_query_scope(config, disk_doc)
        now_val = standalone_context.now_provider() if standalone_context.now_provider is not None else None
        _record_open_query_session_opened(config, local_policy, authority, now_utc=now_val)
    return ActualPilotRetrievalSession(
        config=config,
        retrieval_authority=authority,
        admission_trust=standalone_context.admission_trust,
        runtime=None,
        historical_build_evidence=standalone_context.historical_build_evidence,
        text_runtime_loader=standalone_context.text_runtime_loader,
        telemetry_sampler=standalone_context.telemetry_sampler,
        operational_status_checker=standalone_context.operational_status_checker,
        reservation_snapshot=standalone_context.reservation_snapshot,
        worker_handles=standalone_context.worker_handles,
        worker_termination_grace_seconds=standalone_context.worker_termination_grace_seconds,
        now_provider=standalone_context.now_provider,
        monotonic_provider=standalone_context.monotonic_provider,
        env_provider=standalone_context.env_provider,
        snapshot_authenticator=standalone_context.snapshot_authenticator,
        reservation_consumer=standalone_context.reservation_consumer,
        local_policy=local_policy if config.authority_mode == "LOCAL_POLICY" else None,
    )


def _open_without_injected_context(
    config: ActualPilotRetrievalConfig,
    local_policy: Any,
    authority_raw: bytes,
    runtime_loader_override: Callable[[], object] | None,
) -> ActualPilotRetrievalSession:
    if config.authority_mode == "LOCAL_POLICY":
        return _open_standalone_local_policy_from_config(
            config,
            local_policy,
            authority_raw,
            runtime_loader_override=runtime_loader_override,
        )
    from .pilot_trust_config import (
        load_pinned_operational_trust_config,
        require_pinned_operational_role,
    )

    trust_config = load_pinned_operational_trust_config()
    require_pinned_operational_role(trust_config, "RETRIEVAL")
    _check_live_hardware_se_status(config, None, datetime.now(timezone.utc))
    raise ValueError("ACTUAL_PILOT_LIVE_SUPERVISED_SESSION_REQUIRED")


def _open_from_supervised_context(
    config: ActualPilotRetrievalConfig,
    supervised_context: object,
) -> ActualPilotRetrievalSession:
    if type(supervised_context) is not ActualPilotSupervisedContext:
        raise ValueError("ACTUAL_PILOT_SUPERVISED_CONTEXT_INVALID")
    if config.query_scope_mode == "OPEN_QUERY":
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    authority = _require_verified_pilot_retrieval_authority(supervised_context.retrieval_authority)
    _require_actual_pilot_admission_trust(supervised_context.admission_trust)
    _verify_real_eg2_runtime_provenance(supervised_context.runtime)
    now = (supervised_context.now_provider or (lambda: datetime.now(timezone.utc)))()
    _check_live_hardware_se_status(config, supervised_context.operational_status_checker, now)
    sealed, admission_digest = _extract_sealed_authority_index(authority.payload)
    _verify_config_matches_sealed_index(config, sealed, admission_digest)
    _verify_video_runtime_matches_config(supervised_context.runtime.video_runtime, config)
    return ActualPilotRetrievalSession(
        config=config,
        retrieval_authority=authority,
        admission_trust=supervised_context.admission_trust,
        runtime=supervised_context.runtime,
        operational_status_checker=supervised_context.operational_status_checker,
        reservation_snapshot=supervised_context.reservation_snapshot,
        worker_handles=supervised_context.worker_handles,
        worker_termination_grace_seconds=supervised_context.worker_termination_grace_seconds,
        now_provider=supervised_context.now_provider,
        snapshot_authenticator=supervised_context.snapshot_authenticator,
        window_retriever=supervised_context.window_retriever,
        reservation_consumer=supervised_context.reservation_consumer,
    )


def _load_transport_retrieval_config(args: object) -> Any:
    personal_config_path = getattr(args, "personal_local_retrieval_config", None)
    if personal_config_path is not None:
        from .personal_local_retrieval import load_personal_local_retrieval_config

        return load_personal_local_retrieval_config(personal_config_path)
    return load_actual_pilot_retrieval_config(
        getattr(args, "actual_pilot_retrieval_config"),
        getattr(args, "expected_actual_pilot_retrieval_config_sha256"),
    )


def open_actual_pilot_retrieval_from_transport_args(
    args: object,
    *,
    supervised_context: ActualPilotSupervisedContext | None = None,
    standalone_context: ActualPilotStandaloneContext | None = None,
    _local_policy_runtime_loader_override: Callable[[], object] | None = None,
) -> ActualPilotRetrievalSession | None:
    """Validate flags, load pinned config, and open a supervised or standalone session."""
    from .personal_local_retrieval import PersonalLocalRetrievalConfig

    if not validate_actual_pilot_retrieval_ambiguity(args):
        return None
    if supervised_context is not None and standalone_context is not None:
        raise ValueError("ACTUAL_PILOT_CONTEXT_AMBIGUOUS")
    config = _load_transport_retrieval_config(args)
    if type(config) is PersonalLocalRetrievalConfig:
        return _open_personal_local_session_from_config(config, supervised_context, standalone_context)
    local_policy, authority_raw = _verify_startup_release_and_authority_files(
        config, standalone_context, supervised_context,
    )
    if standalone_context is not None:
        return _open_from_standalone_context(config, standalone_context, local_policy, authority_raw)
    if supervised_context is None:
        return _open_without_injected_context(
            config, local_policy, authority_raw, _local_policy_runtime_loader_override,
        )
    return _open_from_supervised_context(config, supervised_context)


__all__ = [
    "ActualPilotRetrievalConfig",
    "ActualPilotRetrievalSession",
    "ActualPilotStandaloneContext",
    "ActualPilotSupervisedContext",
    "CONFIG_SCHEMA_ID",
    "DEFAULT_GLOBAL_MPS_LOCK_PATH",
    "DEFAULT_MAX_CAMPAIGN_MODEL_LOADS",
    "DEFAULT_OPEN_QUERY_MAX_CHARS",
    "DEFAULT_OPEN_QUERY_SESSION_TTL_SECONDS",
    "DISCOVERY_LIMITATION_MARKER",
    "GLOBAL_MPS_LOCK_FILENAME",
    "GlobalMPSConcurrencyLock",
    "HARD_MAX_CAMPAIGN_MODEL_LOADS",
    "HARD_MAX_OPEN_QUERY_CHARS",
    "HARD_MAX_OPEN_QUERY_SESSION_TTL_SECONDS",
    "MAX_OPEN_QUERY_TOP_K",
    "OPEN_QUERY_LOCAL_POLICY_MARKER",
    "TRUSTED_GLOBAL_MPS_LOCK_DIR",
    "VALID_QUERY_SCOPE_MODES",
    "add_actual_pilot_retrieval_startup_arguments",
    "build_actual_pilot_video_search_handler",
    "execute_actual_pilot_video_search",
    "load_actual_pilot_retrieval_config",
    "open_actual_pilot_retrieval_from_transport_args",
    "resolve_trusted_global_mps_lock_path",
    "serialize_actual_pilot_retrieval_result",
    "validate_actual_pilot_retrieval_ambiguity",
]
