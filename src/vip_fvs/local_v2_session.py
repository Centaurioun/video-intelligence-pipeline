"""Supervised, process-owned sessions for explicitly selected local V2 serving.

The public entry point accepts only operator selection and one independently pinned
startup configuration. Proof parsing, model ownership and per-session accounting
belong to the spawned child; no authority objects are sent over IPC.
"""
from __future__ import annotations

from ._implementation_sources import qualification_digest

from datetime import datetime, timezone
import hashlib
import json
import os
import re
import stat
import math
import multiprocessing
from multiprocessing.connection import Connection
from pathlib import Path
import subprocess
import threading
import time
from typing import Mapping

from ._local_v2_session_setup import (
    _expected_scope,
    _load_trust_snapshot,
    _open_private_model_free_fixture_context,
    _ordinary_admission_snapshot,
    _parse_grant,
    _read_ordinary_snapshot,
    _revalidate_serving_grant,
    _search_context,
    _search_production_context,
    open_production_context_impl as _open_production_context_impl,
)
from ._local_v2_session_types import (
    LocalV2SessionError,
    _ChildStartup,
    _MAX_ENCODED_INPUTS,
    _MAX_MPS_DRIVER_BYTES,
    _MAX_QUERIES,
    _MAX_QUERY_CHARS,
    _MAX_RSS_BYTES,
    _MAX_SESSION_SECONDS,
    _MAX_TEMP_BYTES,
    _MAX_TOP_K,
    _PrivateModelFreeFixtureContext,
    _ProductionContext,
    _ResourceContext,
    _TERMINATION_GRACE_SECONDS,
    _enforce_sampled_resources,
    _grant_expiry,
    _minimum_authority_expiry,
    _read_config,
    _read_local_config_path,
    _read_pinned_file,
    _require_construction_deadline,
    _require_exact_query_commitment,
    _require_production_authority_unexpired,
)


def _open_production_context(
    config: object,
    *,
    started: float | None = None,
    before_construct: object = None,
) -> object:
    """Independently verify startup authority and construct one child-owned runtime."""
    return _open_production_context_impl(
        config,
        verify_app_identity_fn=lambda record: _verify_application_identity(record, config.release_manifest_sha256),
        started=started,
        before_construct=before_construct,
    )


def _read_qualification_digest(root: Path) -> str:
    try:
        return qualification_digest(root)
    except OSError as exc:
        raise LocalV2SessionError("LOCAL_V2_APPLICATION_IMPLEMENTATION_UNAVAILABLE") from exc


def _read_application_implementation_digests(root: Path) -> dict[str, str]:
    paths = {
        "local_semantic": root / "src/vip_fvs/local_semantic.py",
        "model_loader": root / "src/vip_fvs/eg2_model_loader.py",
        "observer": root / "scripts/vip-eg2-direct-modality-qualification.py",
    }
    observed: dict[str, str] = {"qualification": _read_qualification_digest(root)}
    for name, path in paths.items():
        if path.is_symlink() or not path.is_file():
            raise LocalV2SessionError("LOCAL_V2_APPLICATION_IMPLEMENTATION_UNAVAILABLE")
        observed[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return observed


def _read_git_head_identity(root: Path) -> tuple[str, str]:
    try:
        commit = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            timeout=3,
        ).stdout.strip()
        tree = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD^{tree}"],
            check=True,
            capture_output=True,
            text=True,
            timeout=3,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise LocalV2SessionError("LOCAL_V2_APPLICATION_GIT_IDENTITY_UNAVAILABLE") from exc
    return commit, tree


def _release_identity(root: Path, pin: str) -> tuple[str, str]:
    """Check the independently pinned source release before comparing the grant."""
    release = root.parent
    manifest = release / "release-manifest.json"
    invalid = "LOCAL_V2_RELEASE_IDENTITY_INVALID"
    try:
        raw = _read_pinned_file(manifest, pin)
        doc = json.loads(raw)
        commit, tree = doc["source_commit"], doc["source_tree"]
        if (root.name != "application" or doc["schema"] != "vip-runtime-release.v1"
                or not all(re.fullmatch("[0-9a-f]{40}", value) for value in (commit, tree))
                or doc["release_id"] != f"{commit[:12]}-{tree[:12]}"
                or doc["application_roots"] != ["application/src", "application/experiments"]
                or not isinstance(doc["files"], dict) or not doc["files"]):
            raise LocalV2SessionError(invalid)
        remaining = dict(doc["files"])
        for path in release.rglob("*"):
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode):
                continue
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or info.st_uid != os.getuid() or info.st_mode & 0o022):
                raise LocalV2SessionError(invalid)
            if path != manifest:
                expected = remaining.pop(path.relative_to(release).as_posix())
                if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                    raise LocalV2SessionError(invalid)
        if remaining:
            raise LocalV2SessionError(invalid)
        return commit, tree
    except (OSError, KeyError, ValueError, TypeError, RecursionError) as exc:
        raise LocalV2SessionError(invalid) from exc


def _verify_application_identity(binding_record: Mapping[str, object], release_pin: str | None = None) -> None:
    """Match current repository commit/tree and the four closed implementation digests."""
    root = Path(__file__).resolve().parents[2]
    expected = binding_record.get("application_implementation_digests")
    if expected != _read_application_implementation_digests(root):
        raise LocalV2SessionError("LOCAL_V2_APPLICATION_IMPLEMENTATION_MISMATCH")
    commit, tree = _read_git_head_identity(root) if release_pin is None else _release_identity(root, release_pin)
    if binding_record.get("application_commit") != commit or binding_record.get("application_tree") != tree:
        raise LocalV2SessionError("LOCAL_V2_APPLICATION_GIT_IDENTITY_MISMATCH")


def _open_child_context(connection: Connection, startup: _ChildStartup, started: float) -> object:
    if startup.local_v2_selected is not True:
        raise LocalV2SessionError("LOCAL_V2_OPERATOR_SELECTION_REQUIRED")
    if startup.test_fixture is True:
        return _open_private_model_free_fixture_context()
    raw = _read_config(startup.config_bytes, startup.expected_config_sha256)
    from .local_v2_authority import load_local_v2_startup_config

    config = load_local_v2_startup_config(raw, expected_config_sha256=startup.expected_config_sha256)
    return _open_production_context(
        config,
        started=started,
        before_construct=lambda max_seconds, elapsed, authority_remaining: connection.send(
            {
                "kind": "constructing",
                "max_wall_clock_seconds": max_seconds,
                "elapsed_seconds": elapsed,
                "authority_remaining_seconds": authority_remaining,
            }
        ),
    )


def _poll_child_message(connection: Connection, started: float, max_wall_clock: float) -> dict[str, object]:
    limit = min(_MAX_SESSION_SECONDS, max_wall_clock)
    if time.monotonic() - started >= limit:
        raise LocalV2SessionError("LOCAL_V2_SESSION_EXPIRED")
    remaining = limit - (time.monotonic() - started)
    if remaining <= 0 or not connection.poll(remaining):
        raise LocalV2SessionError("LOCAL_V2_SESSION_EXPIRED")
    message = connection.recv()
    if not isinstance(message, dict) or message.get("kind") not in {"search", "close"}:
        raise LocalV2SessionError("LOCAL_V2_IPC_MESSAGE_INVALID")
    return message


def _extract_child_query(message: Mapping[str, object]) -> tuple[str, int]:
    query = message.get("query")
    top_k = message.get("top_k")
    if type(query) is not str or not query.strip() or len(query) > _MAX_QUERY_CHARS:
        raise LocalV2SessionError("LOCAL_V2_QUERY_INVALID")
    if type(top_k) is not int or not 1 <= top_k <= _MAX_TOP_K:
        raise LocalV2SessionError("LOCAL_V2_QUERY_INVALID")
    return query, top_k


def _sanitize_child_error_code(exc: BaseException) -> str:
    code = str(exc).partition(":")[0]
    if not code or len(code) > 120 or not code.replace("_", "").replace("-", "").isalnum():
        return "LOCAL_V2_SESSION_FAILED"
    return code


def _execute_child_search_step(
    context: object,
    message: Mapping[str, object],
    started: float,
    limits: Mapping[str, int],
    counts: list[int],
) -> dict[str, object]:
    query, top_k = _extract_child_query(message)
    if type(context) is _ProductionContext:
        _require_exact_query_commitment(context, query)
    if counts[0] >= limits["max_queries"] or counts[1] + 1 > limits["max_encoded_inputs"]:
        raise LocalV2SessionError("LOCAL_V2_SESSION_BUDGET_EXCEEDED")
    # Reserve before encoder entry; failures never refund an attempted input.
    counts[0] += 1
    counts[1] += 1
    result = _search_context(context, query=query, top_k=top_k)
    _enforce_sampled_resources(context, started)
    if type(context) is _ProductionContext:
        _require_production_authority_unexpired(context, datetime.now(timezone.utc))
    if time.monotonic() - started >= min(_MAX_SESSION_SECONDS, limits["max_wall_clock_seconds"]):
        raise LocalV2SessionError("LOCAL_V2_RESULT_AFTER_EXPIRY")
    return dict(result)


def _send_child_error_best_effort(connection: Connection, exc: BaseException) -> None:
    try:
        connection.send({"kind": "error", "code": _sanitize_child_error_code(exc)})
    except (BrokenPipeError, OSError):
        pass


def _serve_child_loop(connection: Connection, context: object, started: float) -> None:
    limits = context.limits
    connection.send({"kind": "ready", "max_wall_clock_seconds": limits["max_wall_clock_seconds"]})
    counts = [0, 0]
    while True:
        message = _poll_child_message(connection, started, limits["max_wall_clock_seconds"])
        if message["kind"] == "close":
            connection.send({"kind": "closed"})
            return
        result = _execute_child_search_step(context, message, started, limits, counts)
        connection.send({"kind": "result", "result": result})


def _serve_child(connection: Connection, startup: _ChildStartup) -> None:
    """Child entry point. It receives canonical paths and pins, never proof objects."""
    started = time.monotonic()
    context = None
    try:
        context = _open_child_context(connection, startup, started)
        _serve_child_loop(connection, context, started)
    except EOFError:
        return
    except BaseException as exc:
        _send_child_error_best_effort(connection, exc)
    finally:
        try:
            connection.close()
        finally:
            context = None


def _is_finite_number(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _is_valid_constructing_update(
    max_seconds: object,
    elapsed: object,
    authority_remaining: object,
) -> bool:
    if type(max_seconds) is not int or not 1 <= max_seconds <= _MAX_SESSION_SECONDS:
        return False
    if not _is_finite_number(elapsed) or not 0 <= elapsed < max_seconds:
        return False
    return _is_finite_number(authority_remaining) and authority_remaining > 0


def _close_endpoints_best_effort(*endpoints: Connection) -> None:
    for endpoint in endpoints:
        try:
            endpoint.close()
        except OSError:
            pass


def _send_close_gracefully(process: object, connection: Connection) -> None:
    if not process.is_alive() or not connection.writable:
        return
    try:
        connection.send({"kind": "close"})
        if connection.poll(_TERMINATION_GRACE_SECONDS):
            connection.recv()
    except (BrokenPipeError, EOFError, OSError):
        pass


class LocalV2ServingSupervisor:
    """Parent-owned IPC, deadline, shutdown, termination and child reaping."""

    def __init__(self, startup: _ChildStartup) -> None:
        self._lock = threading.Lock()
        self._closed = False
        self._shutdown_requested = threading.Event()
        self._started = time.monotonic()
        self._signed_session_seconds = _MAX_SESSION_SECONDS
        self._deadline_monotonic = self._started + _MAX_SESSION_SECONDS
        self._spawn_child(startup)
        self._await_child_ready()

    def _spawn_child(self, startup: _ChildStartup) -> None:
        context = multiprocessing.get_context("spawn")
        parent, child = context.Pipe(duplex=True)
        self._connection = parent
        self._process = context.Process(target=_serve_child, args=(child, startup), daemon=False)
        try:
            self._process.start()
        except BaseException:
            self._closed = True
            _close_endpoints_best_effort(child, self._connection)
            raise
        child.close()

    def _apply_constructing_update(self, response: Mapping[str, object]) -> None:
        max_seconds = response.get("max_wall_clock_seconds")
        elapsed = response.get("elapsed_seconds")
        authority_remaining = response.get("authority_remaining_seconds")
        if not _is_valid_constructing_update(max_seconds, elapsed, authority_remaining):
            self._close_locked()
            raise LocalV2SessionError("LOCAL_V2_CONSTRUCTION_DEADLINE_INVALID")
        self._signed_session_seconds = min(self._signed_session_seconds, max_seconds)
        self._deadline_monotonic = min(
            self._deadline_monotonic,
            self._started + max_seconds - elapsed,
            time.monotonic() + authority_remaining,
        )

    def _await_child_ready(self) -> None:
        response = self._receive()
        while response.get("kind") == "constructing":
            self._apply_constructing_update(response)
            response = self._receive()
        if response.get("kind") != "ready":
            self.close()
            raise LocalV2SessionError(response.get("code", "LOCAL_V2_CHILD_START_FAILED"))
        signed_seconds = response.get("max_wall_clock_seconds")
        if type(signed_seconds) is not int or not 1 <= signed_seconds <= _MAX_SESSION_SECONDS:
            self.close()
            raise LocalV2SessionError("LOCAL_V2_SIGNED_SESSION_DEADLINE_INVALID")
        self._signed_session_seconds = signed_seconds
        self._deadline_monotonic = min(self._deadline_monotonic, self._started + signed_seconds)

    @classmethod
    def _for_model_free_fixture_test(cls) -> LocalV2ServingSupervisor:
        """Private test-only route; never reachable from transport arguments or public opener."""
        return cls(_ChildStartup(b"", "0" * 64, True, test_fixture=True))

    def _current_deadline(self) -> float:
        return getattr(
            self,
            "_deadline_monotonic",
            self._started + min(_MAX_SESSION_SECONDS, self._signed_session_seconds),
        )

    def _fail_and_terminate(self, code: str, cause: BaseException | None = None) -> None:
        self._closed = True
        self._terminate()
        if cause is not None:
            raise LocalV2SessionError(code) from cause
        raise LocalV2SessionError(code)

    def _receive(self) -> dict[str, object]:
        deadline = self._current_deadline()
        remaining = deadline - time.monotonic()
        try:
            available = remaining > 0 and self._connection.poll(remaining)
        except (EOFError, OSError) as exc:
            self._fail_and_terminate("LOCAL_V2_CHILD_TERMINATED", exc)
        if not available:
            self._fail_and_terminate("LOCAL_V2_SESSION_DEADLINE_EXCEEDED")
        try:
            response = self._connection.recv()
        except (EOFError, OSError) as exc:
            self._fail_and_terminate("LOCAL_V2_CHILD_TERMINATED", exc)
        if time.monotonic() >= deadline:
            self._fail_and_terminate("LOCAL_V2_SESSION_DEADLINE_EXCEEDED")
        if not isinstance(response, dict):
            self._fail_and_terminate("LOCAL_V2_CHILD_RESPONSE_INVALID")
        return response

    def _unpack_search_response_locked(self, response: Mapping[str, object]) -> Mapping[str, object]:
        if self._shutdown_requested.is_set() or self._closed:
            raise LocalV2SessionError("LOCAL_V2_SESSION_CLOSED")
        if response.get("kind") == "error":
            self._close_locked()
            raise LocalV2SessionError(str(response.get("code", "LOCAL_V2_QUERY_FAILED")))
        if response.get("kind") != "result" or not isinstance(response.get("result"), dict):
            self._close_locked()
            raise LocalV2SessionError("LOCAL_V2_CHILD_RESPONSE_INVALID")
        return response["result"]

    def _search_locked(self, query: str, top_k: int) -> Mapping[str, object]:
        if self._closed or self._shutdown_requested.is_set():
            raise LocalV2SessionError("LOCAL_V2_SESSION_CLOSED")
        if time.monotonic() >= self._current_deadline():
            self._close_locked()
            raise LocalV2SessionError("LOCAL_V2_SESSION_EXPIRED")
        try:
            self._connection.send({"kind": "search", "query": query, "top_k": top_k})
        except (BrokenPipeError, EOFError, OSError) as exc:
            self._close_locked()
            raise LocalV2SessionError("LOCAL_V2_CHILD_TERMINATED") from exc
        return self._unpack_search_response_locked(self._receive())

    def search(self, query: str, *, top_k: int = 10) -> Mapping[str, object]:
        if type(query) is not str or not query.strip() or len(query) > _MAX_QUERY_CHARS:
            raise LocalV2SessionError("LOCAL_V2_QUERY_INVALID")
        if type(top_k) is not int or not 1 <= top_k <= _MAX_TOP_K:
            raise LocalV2SessionError("INVALID_TOP_K")
        if not self._lock.acquire(blocking=False):
            raise LocalV2SessionError("LOCAL_V2_SESSION_BUSY")
        try:
            return self._search_locked(query, top_k)
        finally:
            self._lock.release()

    def _terminate(self) -> None:
        process = self._process
        try:
            if process.is_alive():
                process.join(_TERMINATION_GRACE_SECONDS)
            if process.is_alive():
                process.terminate()
                process.join(_TERMINATION_GRACE_SECONDS)
            if process.is_alive() and hasattr(process, "kill"):
                process.kill()
                process.join(_TERMINATION_GRACE_SECONDS)
            if process.is_alive():
                raise LocalV2SessionError("LOCAL_V2_CHILD_REAP_FAILED")
        finally:
            _close_endpoints_best_effort(self._connection)

    def close(self) -> None:
        self._shutdown_requested.set()
        if not self._lock.acquire(blocking=False):
            self._closed = True
            self._terminate()
            return
        try:
            self._close_locked()
        finally:
            self._lock.release()

    def _close_locked(self) -> None:
        """Close and reap while the caller owns the supervisor lock."""
        if self._closed:
            return
        self._closed = True
        self._shutdown_requested.set()
        _send_close_gracefully(self._process, self._connection)
        self._terminate()


class LocalV2ServingSession:
    """Thin public handle to one supervised and bounded local V2 session."""

    def __init__(self, supervisor: LocalV2ServingSupervisor) -> None:
        self._supervisor = supervisor

    def search(self, query: str, *, top_k: int = 10) -> Mapping[str, object]:
        return self._supervisor.search(query, top_k=top_k)

    def close(self) -> None:
        self._supervisor.close()


def open_local_v2_serving_session(*, selection: object, startup_config: object) -> LocalV2ServingSession:
    """Open a session only after explicit local selection and independently pinned config."""
    from .local_v2_authority import LocalV2StartupConfig, _TRUST_SEAL

    if selection is not True:
        raise LocalV2SessionError("LOCAL_V2_OPERATOR_SELECTION_REQUIRED")
    if type(startup_config) is not LocalV2StartupConfig or startup_config._seal is not _TRUST_SEAL:
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_UNVERIFIED")
    supervisor = LocalV2ServingSupervisor(
        _ChildStartup(startup_config.canonical_bytes, startup_config.config_sha256, True)
    )
    return LocalV2ServingSession(supervisor)


def add_local_v2_startup_arguments(parser: object) -> None:
    """Add the one shared, closed startup contract to CLI-like transports."""
    parser.add_argument("--local-v2-selected", action="store_true", default=False)
    parser.add_argument("--local-v2-config", default=None)
    parser.add_argument("--expected-local-v2-config-sha256", default=None)


def _validate_absolute_config_path(config_path: str) -> Path:
    path = Path(config_path)
    if not path.is_absolute() or str(path) != str(path.resolve(strict=False)):
        raise LocalV2SessionError("LOCAL_V2_CONFIG_PATH_MUST_BE_ABSOLUTE")
    return path


def _parse_local_v2_transport_flags(args: object) -> tuple[Path, str] | None:
    selected = getattr(args, "local_v2_selected", False)
    config_path = getattr(args, "local_v2_config", None)
    digest = getattr(args, "expected_local_v2_config_sha256", None)
    if not any((selected, config_path is not None, digest is not None)):
        return None
    if selected is not True or type(digest) is not str:
        raise LocalV2SessionError("LOCAL_V2_STARTUP_FLAGS_INCOMPLETE")
    if type(config_path) is not str or not config_path:
        raise LocalV2SessionError("LOCAL_V2_STARTUP_FLAGS_INCOMPLETE")
    return _validate_absolute_config_path(config_path), digest


def open_local_v2_from_transport_args(args: object) -> LocalV2ServingSession | None:
    """Resolve the shared three-flag contract; partial or implicit selection refuses."""
    from .local_v2_authority import load_local_v2_startup_config

    parsed = _parse_local_v2_transport_flags(args)
    if parsed is None:
        return None
    path, digest = parsed
    raw = _read_local_config_path(path, digest)
    startup = load_local_v2_startup_config(raw, expected_config_sha256=digest)
    return open_local_v2_serving_session(selection=True, startup_config=startup)


__all__ = [
    "LocalV2ServingSession",
    "open_local_v2_serving_session",
    "add_local_v2_startup_arguments",
    "open_local_v2_from_transport_args",
]
