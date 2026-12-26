"""Private Personal Local Desktop library operations."""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import errno
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import socket
import stat
import tempfile
import threading
import uuid

from persistent_local_index.storage import WriterLock
from persistent_local_index.video_persistence import build_video_identity, open_video_revision, video_revision_paths
from .personal_library_inventory import InventoryRoot, scan_inventory
from .personal_library_jobs import JobStore, ExecutionObservation
from .personal_library_management import LibraryManagement
from .personal_library_indexing import (
    IndexingCancelled, execute_video_index_job, finish_video_index_job, live_index_execution,
)
from .personal_library_publication import reopen, publish
from .personal_model_client import PersonalModelExecutionError
from .personal_production import prepare_library, production_release


@dataclass(frozen=True)
class _StagedSearchAttribution:
    """Immutable server-owned attribution bound to one returned search hit."""

    receipt_id: str
    library_id: str
    generation: str
    generation_id: str
    compatibility_sha256: str
    original_query: str
    query_id: str
    query_sha256: str
    occurrence_id: str
    source_revision_id: str
    window_fingerprint: str
    start_pts: int
    end_pts_exclusive: int
    timebase_num: int
    timebase_den: int
    rank: int
    score: float


def _nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _valid_finite_score(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _valid_hit_timing(hit: dict) -> bool:
    return all(
        type(hit.get(key)) is int
        for key in ("start_pts", "end_pts_exclusive", "timebase_num", "timebase_den")
    )


@dataclass(frozen=True)
class _SearchResultHeader:
    library_id: str
    generation: str
    generation_id: str
    compatibility_sha256: str
    original_query: str
    query_id: str
    query_sha256: str


def _parse_search_result_header(query: str, result: dict) -> _SearchResultHeader | None:
    if type(query) is not str or not query.strip():
        return None
    fields = tuple(
        result.get(k)
        for k in ("library_id", "generation", "query_id", "query_sha256", "generation_id", "compatibility_sha256")
    )
    if not all(_nonempty_str(v) for v in fields) or not isinstance(result.get("hits"), list):
        return None
    library_id, generation, query_id, query_sha256, generation_id, compatibility_sha256 = fields
    expected_q_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
    if (query_sha256, query_id) != (expected_q_sha, f"q-{expected_q_sha[:16]}"):
        return None
    return _SearchResultHeader(
        library_id=library_id,
        generation=generation,
        generation_id=generation_id,
        compatibility_sha256=compatibility_sha256,
        original_query=query,
        query_id=query_id,
        query_sha256=query_sha256,
    )


def _valid_staged_hit(hit: object) -> bool:
    if not isinstance(hit, dict):
        return False
    id_fields = (hit.get("occurrence_id"), hit.get("source_revision_id"), hit.get("window_fingerprint"))
    rank = hit.get("rank")
    return (
        all(_nonempty_str(v) for v in id_fields)
        and _valid_hit_timing(hit)
        and type(rank) is int
        and rank >= 1
        and _valid_finite_score(hit.get("score"))
    )


def _build_hit_attribution(hit: dict, header: _SearchResultHeader) -> _StagedSearchAttribution | None:
    if not _valid_staged_hit(hit):
        return None
    return _StagedSearchAttribution(
        receipt_id=f"sr-{secrets.token_hex(24)}",
        library_id=header.library_id,
        generation=header.generation,
        generation_id=header.generation_id,
        compatibility_sha256=header.compatibility_sha256,
        original_query=header.original_query,
        query_id=header.query_id,
        query_sha256=header.query_sha256,
        occurrence_id=hit["occurrence_id"],
        source_revision_id=hit["source_revision_id"],
        window_fingerprint=hit["window_fingerprint"],
        start_pts=hit["start_pts"],
        end_pts_exclusive=hit["end_pts_exclusive"],
        timebase_num=hit["timebase_num"],
        timebase_den=hit["timebase_den"],
        rank=hit["rank"],
        score=float(hit["score"]),
    )


class _SearchHitReceiptStore:
    """Thread-safe bounded store of opaque server-minted search hit receipts."""

    def __init__(self, *, max_entries: int = 2048) -> None:
        self._max_entries = max_entries
        self._lock = threading.Lock()
        self._receipts: OrderedDict[str, _StagedSearchAttribution] = OrderedDict()

    def stage_search_result(self, query: str, result: dict) -> None:
        header = _parse_search_result_header(query, result)
        if header is None:
            return
        with self._lock:
            self._evict_library_locked(header.library_id)
            for hit in result["hits"]:
                self._record_hit_locked(hit, header)

    def _record_hit_locked(self, hit: dict, header: _SearchResultHeader) -> None:
        attribution = _build_hit_attribution(hit, header)
        if attribution is None:
            return
        self._receipts[attribution.receipt_id] = attribution
        self._receipts.move_to_end(attribution.receipt_id)
        hit["search_receipt"] = attribution.receipt_id
        while len(self._receipts) > self._max_entries:
            self._receipts.popitem(last=False)

    def resolve_receipt(self, receipt_id: str) -> _StagedSearchAttribution | None:
        if not _nonempty_str(receipt_id):
            return None
        with self._lock:
            return self._receipts.get(receipt_id)

    def clear_library(self, library_id: str) -> None:
        with self._lock:
            self._evict_library_locked(library_id)

    def _evict_library_locked(self, library_id: str) -> None:
        stale = [rid for rid, entry in self._receipts.items() if entry.library_id == library_id]
        for rid in stale:
            self._receipts.pop(rid, None)


class DeliveryService(LibraryManagement):
    operations = LibraryManagement.operations | {"library_playback"}
    _MAX_STAGED_SEARCH_HITS = 2048

    def __init__(self, state, registry, jobs, client, *, allowed, desktop=True):
        self.state = state
        self.allowed = allowed
        self._desktop = desktop
        self.threads = []
        self._active_lock = threading.Lock()
        self._active_live: dict[str, object] = {}
        self._search_receipts = _SearchHitReceiptStore(max_entries=self._MAX_STAGED_SEARCH_HITS)
        self.preview_service = None
        super().__init__(registry, jobs, state / "index", (), client=client,
                         enqueue=self.start if desktop else None)
        for item in registry.libraries():
            self.restore(item)

    def _stage_search_result(self, query: str, result: dict) -> None:
        self._search_receipts.stage_search_result(query, result)

    def resolve_search_receipt(self, receipt_id: str) -> _StagedSearchAttribution | None:
        return self._search_receipts.resolve_receipt(receipt_id)

    def clear_staged_search_hits(self, library_id: str) -> None:
        self._search_receipts.clear_library(library_id)

    def restore(self, item):
        path = Path(item.root_path)
        # Scope is checked before reading the persisted binding or touching
        # the root. Startup restoration also visits registry entries.
        if self.allowed is not None and path != self.allowed:
            self.clear_staged_search_hits(item.library_id)
            return False
        try:
            from .source_adapter import _read_regular_file_bytes
            expected = json.loads(_read_regular_file_bytes(
                self.state / item.library_id, allowed_root=self.state, max_bytes=4096,
                code_prefix="LIBRARY_BINDING",
            ))
            if (type(expected) is not list or len(expected) != 3
                    or type(expected[0]) is not str or type(expected[1]) is not int
                    or type(expected[2]) is not int):
                raise ValueError("LIBRARY_BINDING_INVALID")
            current = path.lstat()
            if (expected == [str(path), current.st_dev, current.st_ino] and path.is_dir()
                    and path.resolve() == path):
                self._roots[path] = current
                return True
        except (OSError, ValueError):
            pass
        self._roots.pop(path, None)
        self.clear_staged_search_hits(item.library_id)
        return False

    def desktop(self, operation, arguments):
        if not self._desktop:
            raise ValueError("DESKTOP_REQUIRED")
        if self.allowed is not None:
            self.validate_arguments(operation, arguments, values=True)
        # Check the target library before create/relink can modify registry
        # metadata or the persisted root binding. The supplied new path alone
        # does not authorize changing an existing library.
        if "library_id" in arguments and self.allowed is not None:
            try:
                target = self.registry.get(arguments["library_id"])
            except KeyError:
                raise ValueError("LIBRARY_SCOPE_DENIED") from None
            if Path(target.root_path) != self.allowed:
                raise ValueError("LIBRARY_SCOPE_DENIED")
        if operation == "library_list" and self.allowed is not None:
            return dict(status="OK", libraries=[
                dict(library_id=item.library_id, name=item.name)
                for item in self.registry.libraries() if Path(item.root_path) == self.allowed
            ])
        if operation in ("library_create", "library_relink"):
            if self.allowed is not None and arguments["path"] != str(self.allowed):
                raise ValueError("LIBRARY_SCOPE_DENIED")
            path = Path(arguments["path"])
            if (not path.is_absolute() or path.resolve() != path or not path.is_dir()
                    or path.is_relative_to(self.state) or self.state.is_relative_to(path)
                    or (self.allowed is not None and path != self.allowed)):
                raise ValueError("LIBRARY_SCOPE_DENIED")
            selected = path.lstat()
            self._roots[path] = selected
            result = super().desktop(operation, arguments)
            record = self.state / result["library_id"]
            tmp = self.state / uuid.uuid4().hex
            tmp.write_text(json.dumps([str(path), selected.st_dev, selected.st_ino]))
            os.replace(tmp, record)
            return result
        if "library_id" in arguments:
            item = self.registry.get(arguments["library_id"])
            if not self.restore(item):
                self._roots.pop(Path(item.root_path), None)
                if operation not in ("library_status", "library_cancel"):
                    raise ValueError("LIBRARY_OFFLINE")
        if operation == "library_playback":
            from .personal_library_publication import completed_generation_with_inventory
            from .personal_production import validate_identity
            if set(arguments) != {"library_id", "occurrence_id", "window_fingerprint", "generation"}:
                raise ValueError("INVALID_PLAYBACK_ARGUMENTS")
            manifest, identity, snapshot = completed_generation_with_inventory(
                self.index, item.library_id, self.jobs
            )
            validate_identity(identity)
            if manifest.sha256 != arguments["generation"]:
                raise ValueError("STALE_PLAYBACK_GENERATION")
            root = InventoryRoot.create(Path(item.root_path), item.library_id)
            if not os.path.samestat(root._selected, self._roots[root.path]):
                raise ValueError("LIBRARY_OFFLINE")
            entries_by_key = {
                (e.occurrence_id, e.source_revision_id): e for e in snapshot.entries
            }
            stage_dir = self.state / "stage"
            stage_dir.mkdir(exist_ok=True, mode=0o700)
            for window in identity.expected_coverage:
                if window["window_fingerprint"] == arguments["window_fingerprint"]:
                    for binding in window["occurrence_bindings"]:
                        if binding["occurrence_id"] == arguments["occurrence_id"]:
                            enriched = dict(window)
                            entry = entries_by_key.get(
                                (binding["occurrence_id"], binding["source_revision_id"])
                            )
                            if not enriched.get("relative_path"):
                                if entry is None:
                                    raise ValueError("STALE_PLAYBACK_SOURCE")
                                enriched["relative_path"] = entry.relative_path
                            if not enriched.get("source_sha256"):
                                if entry is None:
                                    raise ValueError("STALE_PLAYBACK_SOURCE")
                                enriched["source_sha256"] = entry.sha256
                            return resolve_playback(
                                root,
                                binding["occurrence_id"],
                                binding["source_revision_id"],
                                enriched,
                                stage=stage_dir,
                            )
            raise ValueError("PLAYBACK_NOT_FOUND")
        result = super().desktop(operation, arguments)
        return self._finalize_desktop_result(operation, arguments, result)

    def _finalize_desktop_result(self, operation, arguments, result):
        if operation == "library_search":
            self._maybe_stage_search_result(arguments, result)
        elif operation == "library_cancel":
            self._cancel_active_live_request(arguments)
        elif operation == "library_status":
            self._attach_latest_job_error(arguments, result)
        return result

    def _maybe_stage_search_result(self, arguments, result) -> None:
        if isinstance(result, dict) and result.get("status") == "OK":
            self._stage_search_result(arguments["query"], result)

    def _find_active_live_for_cancel(self, arguments):
        job_id = arguments.get("job_id")
        if job_id is None:
            return None
        with self._active_lock:
            live = self._active_live.get(job_id)
        if live is None or getattr(live, "library_id", None) != arguments.get("library_id"):
            return None
        return live

    def _cancel_active_live_request(self, arguments) -> None:
        live = self._find_active_live_for_cancel(arguments)
        active_req = getattr(getattr(live, "client", None), "active_request_id", None)
        if active_req is None:
            return
        try:
            live.cancel_request(active_req)
        except PersonalModelExecutionError as exc:
            if exc.code != "CLIENT_CLOSED":
                raise

    def _attach_latest_job_error(self, arguments, result) -> None:
        job = self.jobs.latest(arguments["library_id"])
        if job and job.error_code:
            result["error_code"] = job.error_code

    def start(self, item):
        source = InventoryRoot.create(Path(item.root_path), item.library_id)
        if not self.restore(item) or not os.path.samestat(source._selected, self._roots[source.path]):
            raise ValueError("LIBRARY_OFFLINE")
        job = self.jobs.begin_preparation(item.library_id)
        self.threads = [t for t in self.threads if t.is_alive()]
        thread = threading.Thread(target=self.process, args=(source, job))
        self.threads.append(thread)
        thread.start()
        return job

    def _prepare_execution(self, source, jobs, job, tmp):
        from .personal_library_publication import reuse_current

        inventory = scan_inventory(source)
        if reuse_current(self.index, source, inventory, jobs, job):
            return None
        preview_sink = self.preview_service.make_sink(job.library_id) if self.preview_service is not None else None
        spec, units = prepare_library(
            source, inventory, Path(tmp), lambda: jobs.get(job.job_id).state != "PREPARING",
            preview_sink=preview_sink,
        )
        if scan_inventory(source, previous=inventory) != inventory:
            raise ValueError("SOURCE_REVISION_CHANGED")
        identity = build_video_identity(spec)
        paths = video_revision_paths(self.index, identity.video_generation_id, identity.video_revision_id)
        pointer = self.index / job.library_id / "current"
        prior = reopen(self.index, job.library_id).sha256 if pointer.exists() else None
        queued = jobs.finish_preparation(job.job_id, job.execution_id, tuple(u.fingerprint for u in units))
        if queued.state != "QUEUED":
            return None
        return _PreparedExecution(source, inventory, identity, paths, units, prior)

    def _run_live_execution(self, jobs, key, prepared) -> bool:
        with live_index_execution(jobs, key, self.state / "owner.sock", production_release()) as live:
            with self._active_lock:
                self._active_live[key] = live
            try:
                completed = self._execute_live_store(jobs, key, prepared, live)
            finally:
                with self._active_lock:
                    self._active_live.pop(key, None)
            if not completed:
                return False
            finish_video_index_job(prepared.paths, prepared.identity, prepared.source, prepared.inventory, jobs, key, live)
        return True

    def _execute_live_store(self, jobs, key, prepared, live) -> bool:
        try:
            with open_video_revision(prepared.paths, prepared.identity, create=True) as store:
                execute_video_index_job(
                    inventory_root=prepared.source, inventory=prepared.inventory, job_store=jobs,
                    job_id=key, execution_owner=live, video_store=store, units=prepared.units,
                    client=live.client, batch_size=1, prior_generation=prepared.prior,
                    cancellation_requested=lambda: jobs.get(key).state == "CANCELLING",
                )
            return True
        except IndexingCancelled:
            if live.client.active_request_id is not None:
                raise
            _complete_cancelled_job(jobs, key, live.execution_id)
            return False
        except Exception as exc:
            if _is_cancelled_model_error(exc, jobs, key):
                _complete_cancelled_job(jobs, key, live.execution_id)
                return False
            raise

    def process(self, source, job):
        jobs = JobStore(self.state / "jobs")
        key = job.job_id
        try:
            with WriterLock(self.state / "preparation.lock"), tempfile.TemporaryDirectory(dir=self.state) as tmp:
                prepared = self._prepare_execution(source, jobs, job, tmp)
                if prepared is None or not self._run_live_execution(jobs, key, prepared):
                    return
                publish(
                    self.index, prepared.source, prepared.inventory, jobs, key,
                    prepared.identity, expected_current=prepared.prior,
                )
                self.clear_staged_search_hits(job.library_id)
        except Exception as exc:
            _record_process_failure(jobs, key, exc)
        finally:
            jobs.close()


@dataclass(frozen=True)
class _PreparedExecution:
    source: object
    inventory: object
    identity: object
    paths: object
    units: object
    prior: str | None


_PREPARATION_ERROR_CODES = frozenset({
    "STAGING_EXHAUSTED", "SAMPLE_LIMIT_EXCEEDED", "UNSUPPORTED_STREAM_TIMING",
    "SOURCE_REVISION_CHANGED", "CONCURRENT_WRITER", "DECODE_FAILED",
    "DECODE_TIMEOUT", "INVALID_SOURCE_INVENTORY", "UNVERIFIED_NATIVE_TIMING",
})


def _complete_cancelled_job(jobs, key: str, execution_id: str) -> None:
    class Terminal:
        def inspect(self, job_id, inspected_execution_id):
            return ExecutionObservation(
                (job_id, inspected_execution_id) == (key, execution_id),
                job_id, inspected_execution_id, running=False,
            )

    jobs.complete_cancellation(key, Terminal())


def _is_cancelled_model_error(exc: Exception, jobs, key: str) -> bool:
    from .personal_model_client import PersonalModelExecutionError

    return (
        isinstance(exc, PersonalModelExecutionError)
        and getattr(exc, "code", str(exc)) in {"CANCELED", "WORKER_REQUEST_CANCELED"}
        and jobs.get(key).state == "CANCELLING"
    )


def _record_process_failure(jobs, key: str, exc: Exception) -> None:
    if jobs.get(key).state == "PREPARING":
        raw_code = str(exc)
        code = raw_code if raw_code in _PREPARATION_ERROR_CODES else "PREPARATION_FAILED"
        jobs.transition(key, "FAILED", error_code=code)
        return
    import logging

    logging.error("Library operation ended in %s (%s)", jobs.get(key).state, type(exc).__name__)


def resolve_playback(root, occurrence, revision, window, *, stage: Path | None = None):
    import subprocess
    from .personal_production import (
        _assert_source_stable, _open_pinned_source, _stage_verified_copy, stream_timing,
    )
    rel = window.get("relative_path")
    if not isinstance(rel, str) or not rel:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    rel_path = Path(rel)
    if rel_path.is_absolute() or ".." in rel_path.parts:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    path = root.path / rel_path
    fd, before = _open_pinned_source(path)
    copy_dir = None
    try:
        probe_target = path
        if stage is not None:
            expected_sha256 = window.get("source_sha256")
            if not isinstance(expected_sha256, str) or not expected_sha256:
                raise ValueError("STALE_PLAYBACK_SOURCE")
            copy_dir, copy_path = _stage_verified_copy(fd, stage, expected_sha256)
            staged_stat = os.lstat(copy_path)
            if not stat.S_ISREG(staged_stat.st_mode) or staged_stat.st_nlink != 1:
                raise ValueError("INVALID_STAGING_FILE")
            probe_target = copy_path
        raw = subprocess.check_output([os.environ["VIP_FFPROBE"], "-v", "error",
            "-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts",
            "-select_streams", "V:0", "-show_entries", "stream=index,time_base,start_pts,duration_ts",
            "-of", "json", str(probe_target)], timeout=15)
        stream, = json.loads(raw)["streams"]
        tb, start, end = stream_timing(stream)
        if (stream["index"] != window["stream_index"] or not start <= window["start_pts"] < end
                or (tb.numerator, tb.denominator) != (window["timebase_num"], window["timebase_den"])):
            raise ValueError("PLAYBACK_TIMING_MISMATCH")
        _assert_source_stable(fd, before)
        return dict(status="OK", source_path=str(path),
                    source_pts=window["start_pts"], stream_start_pts=start,
                    relative_pts=window["start_pts"] - start,
                    timebase_num=tb.numerator, timebase_den=tb.denominator)
    finally:
        if copy_dir is not None:
            copy_dir.cleanup()
        os.close(fd)


from contextlib import contextmanager


@contextmanager
def attached(state):
    with WriterLock.blocking_exclusive(state / "startup.lock"):
        lease = state / "attachments"
        lease.touch(mode=0o600, exist_ok=True)
        reader = WriterLock.existing_shared(lease)
        reader.__enter__()
    try:
        yield
    finally:
        reader.__exit__(None, None, None)


def close_if_idle(state, close):
    with WriterLock.blocking_exclusive(state / "startup.lock"):
        try:
            with WriterLock(state / "attachments"):
                return close() is not False
        except RuntimeError as error:
            if str(error) != "CONCURRENT_WRITER":
                raise
            return False


def _probe_unix_socket(sock_path: Path, timeout: float = 1.0) -> bool:
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect(str(sock_path))
        return True
    except (FileNotFoundError, ConnectionRefusedError):
        return False
    finally:
        sock.close()


def ensure_owner(state, spawn, healthy, *, mps_lock_path: Path | None = None):
    with WriterLock.blocking_exclusive(state / "startup.lock"):
        sock_path = state / "owner.sock"
        if os.path.lexists(sock_path):
            info = os.lstat(sock_path)
            if (stat.S_ISLNK(info.st_mode) or not stat.S_ISSOCK(info.st_mode)
                    or info.st_uid != os.getuid()):
                raise RuntimeError("OWNER_SOCKET_INVALID")
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            sock.settimeout(1.0)
            try:
                sock.connect(str(sock_path))
            except ConnectionRefusedError:
                from .actual_pilot_search_transport import resolve_trusted_global_mps_lock_path
                lock_path = Path(mps_lock_path) if mps_lock_path is not None else resolve_trusted_global_mps_lock_path()
                flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                try:
                    lock_fd = os.open(lock_path, flags)
                except FileNotFoundError:
                    lock_fd = None
                except OSError as exc:
                    if exc.errno == errno.ELOOP:
                        raise RuntimeError("OWNER_ORPHAN_LOCK_INVALID") from exc
                    raise
                if lock_fd is not None:
                    try:
                        lock_info = os.fstat(lock_fd)
                        if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_uid != os.getuid():
                            raise RuntimeError("OWNER_ORPHAN_LOCK_INVALID")
                        try:
                            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        except BlockingIOError as exc:
                            raise RuntimeError("OWNER_ORPHAN_LOCK_BUSY") from exc
                        fcntl.flock(lock_fd, fcntl.LOCK_UN)
                    finally:
                        os.close(lock_fd)
                os.unlink(sock_path)
                spawn()
            except OSError as exc:
                raise RuntimeError("OWNER_UNAVAILABLE") from exc
            finally:
                sock.close()
        else:
            spawn()
        if not healthy():
            raise RuntimeError("OWNER_UNAVAILABLE")


def run_owner(state, config):
    import time
    from .personal_model_controller import PersonalModelController
    from .personal_model_guardian import WorkerGuardian
    from .personal_production import production_worker

    from .actual_pilot_search_transport import resolve_trusted_global_mps_lock_path
    guardian = WorkerGuardian(resolve_trusted_global_mps_lock_path(), production_worker, (config,),
                              startup_timeout=120, max_rss_bytes=6 * 1024**3)
    try:
        controller = PersonalModelController(state / "owner.sock", guardian, production_release())
        def shutdown():
            with controller._connection_lock:
                if controller._connections:
                    return False
            scheduler = controller._scheduler
            with scheduler._condition:
                if scheduler._active or scheduler._requests:
                    return False
            controller.close()
            guardian.close()
            return True
        try:
            while True:
                time.sleep(3)
                if close_if_idle(state, shutdown):
                    return
        finally:
            controller.close()
    finally:
        guardian.close()


def _open_owner_log(path: Path):
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o600)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        os.close(fd)
        raise RuntimeError("OWNER_LOG_INVALID")
    return os.fdopen(fd, "ab")


def _binding_matches_hit_key(binding: dict, hit_key: object) -> bool:
    return (
        binding.get("occurrence_id") == hit_key.occurrence_id
        and binding.get("source_revision_id") == hit_key.source_revision_id
    )


def _window_has_hit_binding(window: dict, hit_key: object) -> bool:
    if window.get("window_fingerprint") != hit_key.window_fingerprint:
        return False
    return any(_binding_matches_hit_key(b, hit_key) for b in window.get("occurrence_bindings", ()))


def _identity_has_window_binding(identity: object, hit_key: object) -> bool:
    coverage = getattr(identity, "expected_coverage", ()) or ()
    return any(_window_has_hit_binding(window, hit_key) for window in coverage)


def _single_match(matches: list[str]) -> str | None:
    return matches[0] if len(matches) == 1 else None


def _legacy_personal_library_id(hit_key: object) -> str | None:
    if isinstance(hit_key, dict):
        library_id = hit_key.get("library_id")
        return library_id if _nonempty_str(library_id) else None
    query_id = getattr(hit_key, "query_id", "")
    if isinstance(query_id, str) and query_id.startswith("personal:"):
        return query_id[len("personal:"):] or None
    return None


def _classify_library_for_hit_key(service: DeliveryService, library_id: str, hit_key: object) -> str | None:
    from .personal_library_publication import completed_generation

    try:
        manifest, identity = completed_generation(service.index, library_id, service.jobs)
    except Exception:
        return None
    if manifest.sha256 == hit_key.snapshot_sha256 or getattr(identity, "video_generation_id", None) == hit_key.generation_id:
        return "direct"
    return "fallback" if _identity_has_window_binding(identity, hit_key) else None


def _scan_registry_matches(service: DeliveryService, list_fn, hit_key: object) -> str | None:
    direct_matches: list[str] = []
    fallback_matches: list[str] = []
    for item in list_fn():
        kind = _classify_library_for_hit_key(service, item.library_id, hit_key)
        if kind == "direct":
            direct_matches.append(item.library_id)
        elif kind == "fallback":
            fallback_matches.append(item.library_id)
    return _single_match(direct_matches) if direct_matches else _single_match(fallback_matches)


def _resolve_personal_library_id(service: DeliveryService, hit_key: object) -> str | None:
    """Resolve library_id from a canonical HitKey or legacy dict hit_key."""
    from .media_presentation_contracts import HitKey

    if isinstance(hit_key, dict):
        return _legacy_personal_library_id(hit_key)
    if not isinstance(hit_key, HitKey):
        return None
    legacy = _legacy_personal_library_id(hit_key)
    if legacy is not None:
        return legacy
    list_fn = getattr(service.registry, "libraries", None) or getattr(service.registry, "list", None)
    return _scan_registry_matches(service, list_fn, hit_key) if callable(list_fn) else None


_REQUIRED_HIT_FIELDS = frozenset({
    "library_id", "generation", "occurrence_id", "window_fingerprint",
    "score", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
})


def _validate_hit_dict_fields(hit: dict) -> tuple[str, str, str, str]:
    if not _REQUIRED_HIT_FIELDS.issubset(hit):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    ids = (hit["library_id"], hit["generation"], hit["occurrence_id"], hit["window_fingerprint"])
    valid = all(_nonempty_str(v) for v in ids) and _valid_hit_timing(hit) and _valid_finite_score(hit["score"])
    if not valid:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return ids


def _window_timing_tuple(mapping: dict) -> tuple[int, int, int, int]:
    return (
        int(mapping["start_pts"]),
        int(mapping["end_pts_exclusive"]),
        int(mapping["timebase_num"]),
        int(mapping["timebase_den"]),
    )


def _find_window_binding(identity: object, window_fingerprint: str, occurrence_id: str):
    for row_idx, window in enumerate(identity.expected_coverage):
        if window["window_fingerprint"] != window_fingerprint:
            continue
        binding = next(
            (b for b in window["occurrence_bindings"] if b["occurrence_id"] == occurrence_id),
            None,
        )
        if binding is not None:
            return row_idx, window, binding
    raise ValueError("WINDOW_REFERENCE_NOT_FOUND")


def _match_sealed_window(identity: object, snapshot: object, hit: dict):
    row_idx, window, binding = _find_window_binding(identity, hit["window_fingerprint"], hit["occurrence_id"])
    if _window_timing_tuple(hit) != _window_timing_tuple(window):
        raise ValueError("WINDOW_TIMING_MISMATCH")
    entries_by_key = {(e.occurrence_id, e.source_revision_id): e for e in snapshot.entries}
    entry = entries_by_key.get((binding["occurrence_id"], binding["source_revision_id"]))
    if entry is None:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    return row_idx, window, binding, entry


def _verify_optional_hit_provenance(hit: dict, attribution: _StagedSearchAttribution) -> None:
    checks = (
        ("query", attribution.original_query),
        ("query_id", attribution.query_id),
        ("query_sha256", attribution.query_sha256),
        ("generation_id", attribution.generation_id),
        ("compatibility_sha256", attribution.compatibility_sha256),
    )
    for field_name, expected in checks:
        value = hit.get(field_name)
        if value is not None and (type(value) is not str or value != expected):
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")


@dataclass(frozen=True)
class _LiveReceiptContext:
    library_id: str
    generation: str
    generation_id: str
    compatibility_sha256: str
    window: dict
    binding: dict


def _attribution_matches_context(attribution: _StagedSearchAttribution, ctx: _LiveReceiptContext) -> bool:
    expected_q_sha = hashlib.sha256(attribution.original_query.encode("utf-8")).hexdigest()
    actual = (
        attribution.library_id,
        attribution.generation,
        attribution.generation_id,
        attribution.compatibility_sha256,
        attribution.occurrence_id,
        attribution.source_revision_id,
        attribution.window_fingerprint,
        attribution.start_pts,
        attribution.end_pts_exclusive,
        attribution.timebase_num,
        attribution.timebase_den,
        attribution.query_sha256,
        attribution.query_id,
    )
    expected = (
        ctx.library_id,
        ctx.generation,
        ctx.generation_id,
        ctx.compatibility_sha256,
        ctx.binding["occurrence_id"],
        ctx.binding["source_revision_id"],
        ctx.window["window_fingerprint"],
        *_window_timing_tuple(ctx.window),
        expected_q_sha,
        f"q-{expected_q_sha[:16]}",
    )
    return actual == expected


def _verify_search_receipt(service: object, hit: dict, ctx: _LiveReceiptContext) -> _StagedSearchAttribution:
    receipt_id = hit.get("search_receipt")
    resolver = getattr(service, "resolve_search_receipt", None)
    attribution = resolver(receipt_id) if callable(resolver) and _nonempty_str(receipt_id) else None
    if type(attribution) is not _StagedSearchAttribution or not _attribution_matches_context(attribution, ctx):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
    _verify_optional_hit_provenance(hit, attribution)
    return attribution


class DeliveryWindowReferenceVerifier:
    """Verify window references against current sealed generations (UIR-R02)."""

    def __init__(self, service: DeliveryService) -> None:
        self._service = service

    def verify(self, candidate) -> object:
        from .collections import VerifiedWindowReference
        from .media_presentation_contracts import HitKey
        from .personal_library_publication import completed_generation
        from .personal_production import validate_identity

        hit_key = candidate.hit_key
        library_id = _resolve_personal_library_id(self._service, hit_key)
        if not isinstance(library_id, str) or not library_id:
            raise ValueError("INVALID_LIBRARY_ID")
        try:
            item = self._service.registry.get(library_id)
        except KeyError as exc:
            raise ValueError("LIBRARY_NOT_FOUND") from exc
        if not self._service.restore(item):
            raise ValueError("LIBRARY_OFFLINE")
        manifest, identity = completed_generation(self._service.index, library_id, self._service.jobs)
        validate_identity(identity)
        if isinstance(hit_key, HitKey):
            target_fp = hit_key.window_fingerprint
            target_occ = hit_key.occurrence_id
            target_rev = hit_key.source_revision_id
        elif isinstance(hit_key, dict):
            target_fp = hit_key.get("window_fingerprint")
            target_occ = hit_key.get("occurrence_id")
            target_rev = hit_key.get("source_revision_id")
        else:
            raise ValueError("INVALID_HIT_KEY")
        for window in identity.expected_coverage:
            if window["window_fingerprint"] == target_fp:
                for binding in window["occurrence_bindings"]:
                    if binding["occurrence_id"] == target_occ:
                        if target_rev is not None and binding["source_revision_id"] != target_rev:
                            raise ValueError("SOURCE_REVISION_DRIFT")
                        return VerifiedWindowReference(
                            hit_key=candidate.hit_key,
                            original_query=candidate.original_query,
                            original_rank=candidate.original_rank,
                            score=candidate.score,
                            evidence_class=candidate.evidence_class,
                        )
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")


class PersonalCollectionWorkspace:
    """Collection workspace resolving seek requests across sealed generations (UIR-R02)."""

    def __init__(
        self,
        store,
        service: DeliveryService,
        verifier: DeliveryWindowReferenceVerifier,
        *,
        owns_store: bool = True,
    ) -> None:
        self.store = store
        self.collections = store
        self._service = service
        self._verifier = verifier
        self._owns_store = bool(owns_store)
        self._closed = False

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._owns_store:
            self.store.close()

    def _catalog_context(self):
        """Project only sealed generations of libraries admitted to this desktop."""
        from types import SimpleNamespace
        from .personal_library_publication import completed_generation_with_inventory

        entries = []
        generations = []
        for library in self._service.registry.libraries():
            # Never open another library's publication through a scoped surface.
            if self._service.allowed is not None and Path(library.root_path) != self._service.allowed:
                continue
            if not self._service.restore(library):
                raise ValueError("LIBRARY_OFFLINE")
            try:
                manifest, identity, inventory = completed_generation_with_inventory(
                    self._service.index, library.library_id, self._service.jobs
                )
            except FileNotFoundError:
                if os.path.lexists(self._service.index / library.library_id / "current"):
                    raise ValueError("LIBRARY_GENERATION_INVALID")
                continue
            generations.append((library.library_id, manifest.sha256))
            streams = {}
            for window in identity.expected_coverage:
                for binding in window["occurrence_bindings"]:
                    streams.setdefault((binding["occurrence_id"], binding["source_revision_id"]), set()).add(
                        window["stream_index"]
                    )
            included = set(manifest.included_occurrence_ids)
            for entry in inventory.entries:
                candidates = streams.get((entry.occurrence_id, entry.source_revision_id), set())
                stream = next(iter(candidates)) if len(candidates) == 1 else None
                entries.append(SimpleNamespace(
                    occurrence_id=entry.occurrence_id, revision_id=entry.source_revision_id,
                    source_sha256=entry.sha256, selected_stream_index=stream,
                    occurrence_identity_state="VERIFIED" if stream is not None else "UNKNOWN",
                    display_name=Path(entry.relative_path).name,
                    indexed=entry.occurrence_id in included,
                ))
        digest = hashlib.sha256(json.dumps(
            sorted(generations), separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")).hexdigest()
        return SimpleNamespace(manifest=SimpleNamespace(entries=tuple(entries), manifest_digest=digest))

    @staticmethod
    def _catalog_metadata(_context, entry):
        if entry.selected_stream_index is None:
            return None
        return dict(match_state="MATCHED", occurrence_id=entry.occurrence_id,
                    revision_id=entry.revision_id, source_sha256=entry.source_sha256,
                    stream_index=entry.selected_stream_index,
                    index_state="INDEXED" if entry.indexed else "UNINDEXED")

    def media_catalog(self, *, filter, limit, offset):
        from .media_catalog_projection import project_media_catalog, validate_catalog_arguments
        validate_catalog_arguments(filter, limit, offset)
        return project_media_catalog(self._catalog_context(), metadata_lookup=self._catalog_metadata,
                                     preview_summary=lambda _context: {},
                                     filter=filter, limit=limit, offset=offset)

    def media_catalog_summary(self):
        from .media_catalog_projection import summarize_media_catalog
        return summarize_media_catalog(self._catalog_context(), metadata_lookup=self._catalog_metadata,
                                       preview_summary=lambda _context: {})

    @staticmethod
    def _window_reference_record(reference: object) -> dict:
        return {
            "selection_id": reference.selection_id,
            "collection_id": reference.collection_id,
            "hit_key": reference.hit_key.to_dict(),
            "original_query": reference.original_query,
            "original_rank": reference.original_rank,
            "score": reference.score,
            "evidence_class": reference.evidence_class,
            "created_at": reference.created_at,
        }

    def collections_page(self, *, limit: int = 50, offset: int = 0) -> dict:
        return {
            "status": "OK",
            "collections": [
                c.__dict__ for c in self.store.list_collections(limit=limit, offset=offset)
            ],
        }

    def collection_detail(self, collection_id: str) -> dict:
        col = self.store.get(collection_id)
        return {"status": "OK", "collection": col.__dict__, "selections": []}

    def _build_dict_window_candidate(self, hit: dict):
        from .collections import WindowReferenceCandidate
        from .media_presentation_contracts import HitKey
        from .personal_library_publication import compatibility_digest, completed_generation_with_inventory
        from .personal_production import validate_identity

        library_id, generation, occurrence_id, window_fingerprint = _validate_hit_dict_fields(hit)
        try:
            item = self._service.registry.get(library_id)
        except KeyError as exc:
            raise ValueError("LIBRARY_NOT_FOUND") from exc
        if not self._service.restore(item):
            raise ValueError("LIBRARY_OFFLINE")
        manifest, identity, snapshot = completed_generation_with_inventory(
            self._service.index, library_id, self._service.jobs
        )
        validate_identity(identity)
        if manifest.sha256 != generation:
            raise ValueError("STALE_GENERATION")
        row_idx, window, binding, entry = _match_sealed_window(identity, snapshot, hit)
        expected_compat = compatibility_digest(identity)
        receipt_ctx = _LiveReceiptContext(
            library_id=library_id,
            generation=manifest.sha256,
            generation_id=identity.video_generation_id,
            compatibility_sha256=expected_compat,
            window=window,
            binding=binding,
        )
        attribution = _verify_search_receipt(self._service, hit, receipt_ctx)
        hit_key = HitKey(
            query_id=attribution.query_id,
            query_sha256=attribution.query_sha256,
            snapshot_sha256=manifest.sha256,
            compatibility_sha256=expected_compat,
            generation_id=identity.video_generation_id,
            revision_id=identity.video_revision_id,
            row_id=int(row_idx),
            expected_ordinal=int(window.get("expected_ordinal", row_idx)),
            window_fingerprint=window["window_fingerprint"],
            occurrence_id=binding["occurrence_id"],
            source_revision_id=binding["source_revision_id"],
            source_sha256=entry.sha256,
            stream_index=int(window["stream_index"]),
            start_pts=int(window["start_pts"]),
            end_pts_exclusive=int(window["end_pts_exclusive"]),
            timebase_num=int(window["timebase_num"]),
            timebase_den=int(window["timebase_den"]),
        )
        return WindowReferenceCandidate(
            hit_key=hit_key,
            original_query=attribution.original_query,
            original_rank=attribution.rank,
            score=attribution.score,
            evidence_class="VISUALLY_OBSERVED",
        )

    def add_window_reference(self, collection_id: str, hit: object) -> dict:
        from .collections import WindowReferenceCandidate

        if isinstance(hit, WindowReferenceCandidate):
            candidate = hit
        elif isinstance(hit, dict):
            candidate = self._build_dict_window_candidate(hit)
        else:
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
        saved = self.store.add_window_reference(collection_id, candidate)
        col = self.store.get(collection_id)
        return {
            "status": "OK",
            "collection": col.__dict__,
            "reference": self._window_reference_record(saved),
        }

    def list_window_references(self, collection_id: str, *, limit: int = 50, offset: int = 0) -> dict:
        refs = self.store.list_window_references(collection_id, limit=limit, offset=offset)
        return {
            "status": "OK",
            "references": [self._window_reference_record(r) for r in refs],
        }

    def remove_window_reference(self, collection_id: str, selection_id: str) -> dict:
        self.store.remove_window_reference(collection_id, selection_id)
        return {"status": "OK"}

    def collection_seek_request(self, collection_id: str, selection_id: str) -> dict:
        from .media_presentation_contracts import HitKey
        from .personal_library_publication import completed_generation_with_inventory
        from .personal_production import validate_identity

        denied = {
            "status": "UNAVAILABLE",
            "error_code": "SOURCE_SEEK_UNAVAILABLE",
            "source_locator": None,
        }
        try:
            self.store.get(collection_id)
            matches = []
            offset = 0
            while True:
                page = self.store.list_window_references(collection_id, limit=100, offset=offset)
                matches.extend(ref for ref in page if ref.selection_id == selection_id)
                if len(page) < 100 or len(matches) > 1:
                    break
                offset += len(page)
            if len(matches) != 1:
                return denied
            hit = matches[0].hit_key
            if not isinstance(hit, HitKey):
                return denied
            library_id = _resolve_personal_library_id(self._service, hit)
            if not isinstance(library_id, str) or not library_id:
                return denied
            item = self._service.registry.get(library_id)
            if not self._service.restore(item):
                return denied
            manifest, identity, snapshot = completed_generation_with_inventory(
                self._service.index, library_id, self._service.jobs
            )
            validate_identity(identity)
            entries_by_key = {
                (e.occurrence_id, e.source_revision_id): e for e in snapshot.entries
            }
            stage_dir = self._service.state / "stage"
            stage_dir.mkdir(exist_ok=True, mode=0o700)
            for window in identity.expected_coverage:
                if window["window_fingerprint"] != hit.window_fingerprint:
                    continue
                for binding in window["occurrence_bindings"]:
                    if binding["occurrence_id"] != hit.occurrence_id:
                        continue
                    if binding["source_revision_id"] != hit.source_revision_id:
                        return denied
                    entry = entries_by_key.get(
                        (binding["occurrence_id"], binding["source_revision_id"])
                    )
                    if entry is None or entry.sha256 != hit.source_sha256:
                        return denied
                    root = InventoryRoot.create(Path(item.root_path), item.library_id)
                    if not os.path.samestat(root._selected, self._service._roots[root.path]):
                        return denied
                    enriched = dict(window)
                    if not enriched.get("relative_path"):
                        enriched["relative_path"] = entry.relative_path
                    if not enriched.get("source_sha256"):
                        enriched["source_sha256"] = entry.sha256
                    # Re-verify live pinned source & timing; discard raw path from seek payload.
                    resolve_playback(
                        root,
                        binding["occurrence_id"],
                        binding["source_revision_id"],
                        enriched,
                        stage=stage_dir,
                    )
                    return {
                        "status": "OK",
                        "resolution_state": "AUTHORIZED_AT_RESOLUTION_TIME",
                        "seek_request": {
                            "selection_kind": "WINDOW",
                            "occurrence_id": hit.occurrence_id,
                            "source_revision_id": hit.source_revision_id,
                            "source_sha256": hit.source_sha256,
                            "stream_index": hit.stream_index,
                            "target_pts": hit.start_pts,
                            "end_pts_exclusive": hit.end_pts_exclusive,
                            "timebase_num": hit.timebase_num,
                            "timebase_den": hit.timebase_den,
                        },
                    }
            return denied
        except (OSError, RuntimeError, TypeError, ValueError, KeyError):
            return denied


def reconcile_interrupted_execution(
    state: Path,
    library_id: str,
    job_id: str,
    execution_id: str,
    *,
    owner_healthy_fn=None,
) -> object:
    """Reconcile an interrupted job while holding preparation.lock continuously."""
    with WriterLock(state / "preparation.lock"):
        jobs = JobStore(state / "jobs")
        try:
            job = jobs.get(job_id)
            if job.library_id != library_id or job.execution_id != execution_id:
                raise ValueError("EXECUTION_IDENTITY_MISMATCH")
            if owner_healthy_fn is not None and owner_healthy_fn():
                observation = ExecutionObservation(
                    matched=True, job_id=job_id, execution_id=execution_id, running=True
                )
                return jobs.reconcile_interrupted(job_id, observation)
            observation = ExecutionObservation(
                matched=True, job_id=job_id, execution_id=execution_id, running=False
            )
            return jobs.reconcile_interrupted(job_id, observation)
        finally:
            jobs.close()


def run_surface(mode, state, config, allowed):
    import asyncio
    import subprocess
    import sys
    import time
    from .personal_model_client import PersonalModelExecutionClient
    from .personal_model_ipc import Operation
    from .personal_library_registry import PersonalLibraryRegistry

    def launch():
        with _open_owner_log(state / "owner.log") as log:
            process = subprocess.Popen([sys.executable, "-P", "-B", "-m", "vip_fvs.personal_delivery", "owner"],
                                       cwd=state, stdin=subprocess.DEVNULL, stdout=log,
                                       stderr=log, start_new_session=True)
        until = time.monotonic() + 130
        while True:
            if _probe_unix_socket(state / "owner.sock", timeout=1.0):
                return
            if process.poll() is not None or time.monotonic() >= until:
                raise RuntimeError("OWNER_START_FAILED")
            time.sleep(.05)

    with attached(state):
        with WriterLock.blocking_exclusive(state / "init.lock"):
            registry = PersonalLibraryRegistry(state / "registry")
            jobs = JobStore(state / "jobs")
            (state / "index").mkdir(exist_ok=True, mode=0o700)
        client = PersonalModelExecutionClient(state / "owner.sock", production_release(),
                                              client_id=mode + "-" + uuid.uuid4().hex)
        try:
            ensure_owner(state, launch, lambda: client._exchange(Operation.HEALTH, (), timeout=5))
            service = DeliveryService(state, registry, jobs, client, allowed=allowed, desktop=mode=="desktop")
            if mode == "desktop":
                from .bridge import BridgeServer, run_stdio
                from .collections import CollectionStore
                from .personal_preview_adapter import PersonalPreviewService
                preview_service = PersonalPreviewService(state, service=service)
                service.preview_service = preview_service
                verifier = DeliveryWindowReferenceVerifier(service)
                collection_store = None
                server = None
                try:
                    collection_store = CollectionStore(
                        state / "collections.sqlite3",
                        window_reference_verifier=verifier,
                    )
                    workspace = PersonalCollectionWorkspace(collection_store, service, verifier)
                    server = BridgeServer(
                        object(),
                        library_management=service,
                        personal_workspace=workspace,
                        personal_preview_service=preview_service,
                    )
                    run_stdio(server)
                finally:
                    first_error = None
                    if server is not None:
                        try:
                            server.close()
                        except Exception as exc:
                            first_error = exc
                    if collection_store is not None:
                        try:
                            collection_store.close()
                        except Exception as exc:
                            if first_error is None:
                                first_error = exc
                    for thread in list(service.threads):
                        try:
                            thread.join()
                        except Exception as exc:
                            if first_error is None:
                                first_error = exc
                    if first_error is not None:
                        raise first_error
            elif mode == "mcp":
                _run_personal_mcp_surface(state, client, allowed, service)
        finally:
            client.close()
            jobs.close()
            registry.close()


def _invoke_personal_mcp_operation(state, client, allowed, operation, args):
    from .personal_library_registry import PersonalLibraryRegistry

    db = PersonalLibraryRegistry(state / "registry")
    store = JobStore(state / "jobs")
    try:
        view = DeliveryService(state, db, store, client, allowed=allowed, desktop=False)
        ids = [item.library_id for item in db.libraries() if view.restore(item)]
        return view.mcp_handlers(ids)[operation](**args)
    except (ValueError, KeyError) as exc:
        return _personal_mcp_error_response(operation, exc)
    finally:
        store.close()
        db.close()


def _run_personal_mcp_surface(state, client, allowed, service) -> None:
    import asyncio
    from .mcp_server import _make_server, _serve

    def dynamic(operation):
        def invoke(**args):
            return _invoke_personal_mcp_operation(state, client, allowed, operation, args)
        return invoke

    handlers = {op: dynamic(op) for op in service.mcp_handlers([])}
    asyncio.run(_serve(_make_server(handlers)))


_PERSONAL_MCP_ERROR_CODES = frozenset({
    "LIBRARY_SCOPE_DENIED",
    "LIBRARY_NOT_FOUND",
    "LIBRARY_QUERY_INVALID",
    "LIBRARY_QUERY_TOO_LONG",
    "LIBRARY_CLIENT_PROFILE_MISMATCH",
    "LIBRARY_INDEX_PROFILE_MISMATCH",
    "BRIDGE_ARGUMENTS_INVALID",
})


def _extract_personal_mcp_error_text(exc: Exception) -> str:
    if not isinstance(exc, KeyError):
        return str(exc)
    if not exc.args:
        return str(exc)
    first = exc.args[0]
    return first if isinstance(first, str) else str(exc)


def _personal_mcp_error_response(operation: str, exc: Exception) -> dict[str, object]:
    code = _extract_personal_mcp_error_text(exc).partition(":")[0].strip()
    if code not in _PERSONAL_MCP_ERROR_CODES:
        code = "DISCOVERY_FAILED"
    payload: dict[str, object] = {"status": "ERROR", "error_code": code}
    if operation == "library_search":
        payload["hits"] = []
    return payload


def main():
    import sys
    from .personal_production import ProductionConfig
    from .eg2_candidate_identity import _PINNED_MODEL
    os.umask(0o077)
    mode, = sys.argv[1:]
    if mode not in {"desktop", "mcp", "owner"} or "VIP_CP05_FIXTURE" in os.environ:
        raise ValueError("INVALID_PRODUCTION_SURFACE")
    workspace = Path(os.environ["VIP_WORKSPACE"])
    release = Path(os.environ["VIP_RUNTIME_RELEASE_PATH"])
    if (not workspace.is_absolute() or workspace.resolve() != workspace
            or workspace.stat().st_uid != os.getuid() or workspace.stat().st_mode & 0o077
            or release.parent != workspace / "runtime/releases"
            or release != (workspace / "runtime/current").resolve()
            or not Path(__file__).resolve().is_relative_to(release / "application")
            or (workspace / ".generated-only").exists()):
        raise ValueError("PRIVATE_RELEASE_REQUIRED")
    settings = json.loads((workspace / "config/runtime.json").read_text())
    model, = settings["models"]
    if model["revision"] != _PINNED_MODEL["model_revision"]:
        raise ValueError("MODEL_REVISION_MISMATCH")
    config = ProductionConfig(settings["authority"], Path(model["path"]))
    allowed = Path(settings["allowed_root"]) if settings["allowed_root"] else None
    state = workspace / "personal"
    state.mkdir(mode=0o700, exist_ok=True)
    if state.is_symlink() or state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
        raise ValueError("PRIVATE_STATE_REQUIRED")
    if mode == "owner":
        run_owner(state, config)
    else:
        run_surface(mode, state, config, allowed)


if __name__ == "__main__":
    main()
