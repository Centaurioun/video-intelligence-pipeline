"""Private Personal Local Desktop library operations."""
from __future__ import annotations

from dataclasses import dataclass
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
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
from .personal_search_receipts import (
    _LiveReceiptContext,
    _SearchHitReceiptStore,
    _StagedSearchAttribution,
    _find_window_binding,
    _match_sealed_window,
    _resolve_personal_library_id,
    _validate_hit_dict_fields,
    _verify_search_receipt,
)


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
            if set(arguments) != {"library_id", "occurrence_id", "window_fingerprint", "generation"}:
                raise ValueError("INVALID_PLAYBACK_ARGUMENTS")
            playback, _target = self.authorize_library_playback(
                library_id=arguments["library_id"],
                occurrence_id=arguments["occurrence_id"],
                window_fingerprint=arguments["window_fingerprint"],
                expected_generation=arguments["generation"],
            )
            return playback
        result = super().desktop(operation, arguments)
        return self._finalize_desktop_result(operation, arguments, result)

    def _lookup_scoped_library(self, library_id: str) -> object:
        try:
            item = self.registry.get(library_id)
        except KeyError:
            if self.allowed is not None:
                raise ValueError("LIBRARY_SCOPE_DENIED") from None
            raise ValueError("LIBRARY_NOT_FOUND") from None
        if self.allowed is not None and Path(item.root_path) != self.allowed:
            raise ValueError("LIBRARY_SCOPE_DENIED")
        return item

    def _enforce_library_scope(self, library_id: str) -> tuple[object, InventoryRoot]:
        item = self._lookup_scoped_library(library_id)
        if not self.restore(item):
            self._roots.pop(Path(item.root_path), None)
            raise ValueError("LIBRARY_OFFLINE")
        root = InventoryRoot.create(Path(item.root_path), item.library_id)
        if not _matches_restored_root(root, self._roots.get(root.path)):
            raise ValueError("LIBRARY_OFFLINE")
        return item, root

    def resolve_sealed_playback_target(
        self,
        *,
        library_id: str,
        occurrence_id: str,
        window_fingerprint: str,
        expected_generation: str | None = None,
        expected_source_revision_id: str | None = None,
        expected_source_sha256: str | None = None,
    ) -> _SealedPlaybackTarget:
        from .personal_library_publication import completed_generation_with_inventory
        from .personal_production import validate_identity

        item, root = self._enforce_library_scope(library_id)
        manifest, identity, snapshot = completed_generation_with_inventory(
            self.index, item.library_id, self.jobs
        )
        validate_identity(identity)
        if expected_generation is not None and manifest.sha256 != expected_generation:
            raise ValueError("STALE_PLAYBACK_GENERATION")
        enriched, binding, entry = _match_playback_window_binding(
            identity,
            snapshot,
            occurrence_id=occurrence_id,
            window_fingerprint=window_fingerprint,
            expected_source_revision_id=expected_source_revision_id,
            expected_source_sha256=expected_source_sha256,
        )
        return _SealedPlaybackTarget(
            library_id=item.library_id,
            root=root,
            window=enriched,
            occurrence_id=binding["occurrence_id"],
            source_revision_id=binding["source_revision_id"],
            entry=entry,
        )

    def authorize_library_playback(
        self,
        *,
        library_id: str,
        occurrence_id: str,
        window_fingerprint: str,
        expected_generation: str | None = None,
        expected_source_revision_id: str | None = None,
        expected_source_sha256: str | None = None,
    ) -> tuple[dict, _SealedPlaybackTarget]:
        target = self.resolve_sealed_playback_target(
            library_id=library_id,
            occurrence_id=occurrence_id,
            window_fingerprint=window_fingerprint,
            expected_generation=expected_generation,
            expected_source_revision_id=expected_source_revision_id,
            expected_source_sha256=expected_source_sha256,
        )
        stage_dir = self.state / "stage"
        stage_dir.mkdir(exist_ok=True, mode=0o700)
        playback = resolve_playback(
            target.root,
            target.occurrence_id,
            target.source_revision_id,
            target.window,
            stage=stage_dir,
        )
        return playback, target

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


@dataclass(frozen=True)
class _SealedPlaybackTarget:
    library_id: str
    root: InventoryRoot
    window: dict
    occurrence_id: str
    source_revision_id: str
    entry: object | None


def _matches_restored_root(root: InventoryRoot, restored_stat: object | None) -> bool:
    if restored_stat is None or root._selected is None:
        return False
    return os.path.samestat(root._selected, restored_stat)


def _find_window_occurrence_matches(
    identity: object, *, occurrence_id: str, window_fingerprint: str
) -> list[tuple[dict, dict]]:
    return [
        (window, binding)
        for window in identity.expected_coverage
        if window["window_fingerprint"] == window_fingerprint
        for binding in window["occurrence_bindings"]
        if binding["occurrence_id"] == occurrence_id
    ]


def _verify_expected_source_binding(
    binding: dict,
    entry: object | None,
    *,
    expected_source_revision_id: str | None,
    expected_source_sha256: str | None,
) -> None:
    if expected_source_revision_id is not None and binding["source_revision_id"] != expected_source_revision_id:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    if expected_source_sha256 is None:
        return
    if entry is None or entry.sha256 != expected_source_sha256:
        raise ValueError("STALE_PLAYBACK_SOURCE")


def _fill_window_field(enriched: dict, field: str, entry: object | None, attr: str) -> None:
    if enriched.get(field):
        return
    if entry is None:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    enriched[field] = getattr(entry, attr)


def _enrich_window_from_entry(window: dict, entry: object | None) -> dict:
    enriched = dict(window)
    _fill_window_field(enriched, "relative_path", entry, "relative_path")
    _fill_window_field(enriched, "source_sha256", entry, "sha256")
    return enriched


def _match_playback_window_binding(
    identity: object,
    snapshot: object,
    *,
    occurrence_id: str,
    window_fingerprint: str,
    expected_source_revision_id: str | None = None,
    expected_source_sha256: str | None = None,
) -> tuple[dict, dict, object | None]:
    matches = _find_window_occurrence_matches(
        identity, occurrence_id=occurrence_id, window_fingerprint=window_fingerprint
    )
    if not matches:
        raise ValueError("PLAYBACK_NOT_FOUND")
    if len(matches) != 1:
        raise ValueError("PLAYBACK_AMBIGUOUS")
    window, binding = matches[0]
    entries_by_key = {(e.occurrence_id, e.source_revision_id): e for e in snapshot.entries}
    entry = entries_by_key.get((binding["occurrence_id"], binding["source_revision_id"]))
    _verify_expected_source_binding(
        binding,
        entry,
        expected_source_revision_id=expected_source_revision_id,
        expected_source_sha256=expected_source_sha256,
    )
    return _enrich_window_from_entry(window, entry), binding, entry


def _validated_relative_source_path(window: dict) -> Path:
    rel = window.get("relative_path")
    if not isinstance(rel, str) or not rel:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    rel_path = Path(rel)
    if rel_path.is_absolute() or ".." in rel_path.parts:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    return rel_path


def _assert_pinned_stat_matches_entry(stat_tuple: tuple, entry: object | None) -> None:
    if entry is None:
        return
    _dev, _ino, size_bytes, modified_ns = stat_tuple
    if size_bytes != entry.size_bytes or modified_ns != entry.modified_ns:
        raise ValueError("SOURCE_REVISION_CHANGED")


def _verify_pinned_source_metadata(root: InventoryRoot, window: dict, entry: object | None) -> None:
    """Lightweight O(1) pinned-fd stat check without full-file staging or ffprobe."""
    from .personal_production import _open_pinned_source

    rel_path = _validated_relative_source_path(window)
    fd, before = _open_pinned_source(root.path / rel_path)
    try:
        _assert_pinned_stat_matches_entry(before, entry)
    finally:
        os.close(fd)


def _binding_matches_query(
    binding: dict, *, occurrence_id: str, source_revision_id: str | None
) -> bool:
    if binding["occurrence_id"] != occurrence_id:
        return False
    if source_revision_id is not None and binding["source_revision_id"] != source_revision_id:
        return False
    return True


def _window_matches_fingerprint(window: dict, window_fingerprint: str | None) -> bool:
    return window_fingerprint is None or window["window_fingerprint"] == window_fingerprint


def _matching_window_bindings(
    identity: object,
    *,
    occurrence_id: str,
    source_revision_id: str | None,
    window_fingerprint: str | None,
) -> list[tuple[str, str]]:
    return [
        (w["window_fingerprint"], b["source_revision_id"])
        for w in identity.expected_coverage
        if _window_matches_fingerprint(w, window_fingerprint)
        for b in w["occurrence_bindings"]
        if _binding_matches_query(b, occurrence_id=occurrence_id, source_revision_id=source_revision_id)
    ]


def _select_unique_unscoped_candidate(
    raw_matches: list[tuple[str, str, str]], *, exact_window: bool
) -> tuple[str, str, str]:
    if exact_window:
        if len(raw_matches) != 1:
            raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
        return raw_matches[0]
    candidates: dict[tuple[str, str], str] = {}
    for library_id, wf, rev in raw_matches:
        candidates.setdefault((library_id, rev), wf)
    if len(candidates) != 1:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
    (library_id, rev), wf = next(iter(candidates.items()))
    return library_id, wf, rev


def _verify_saved_hit_matches(
    hit: object,
    *,
    occurrence_id: str,
    source_revision_id: str | None,
    window_fingerprint: str | None,
) -> None:
    if hit.occurrence_id != occurrence_id:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
    if source_revision_id is not None and hit.source_revision_id != source_revision_id:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
    if window_fingerprint is not None and hit.window_fingerprint != window_fingerprint:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")


_UNAVAILABLE_SOURCE_PLAYBACK = {
    "status": "UNAVAILABLE",
    "availability": "UNAVAILABLE",
    "source_locator": None,
    "playback_identity_continuity": "NOT_ESTABLISHED",
    "error_code": "SOURCE_PLAYBACK_UNAVAILABLE",
}


def _authorized_source_identity_response(playback: dict, target: _SealedPlaybackTarget) -> dict:
    return {
        "status": "OK",
        "availability": "AVAILABLE",
        "source_locator": playback["source_path"],
        "occurrence_id": target.occurrence_id,
        "occurrence_identity_state": "VERIFIED",
        "custody_state": "PRESERVED",
        "source_revision_id": target.source_revision_id,
        "playback_identity_continuity": "NOT_ESTABLISHED",
        "source_pts": playback["source_pts"],
        "stream_start_pts": playback["stream_start_pts"],
        "relative_pts": playback["relative_pts"],
        "timebase_num": playback["timebase_num"],
        "timebase_den": playback["timebase_den"],
    }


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


def _require_matched_evidence_class(evidence_class: object) -> str:
    if type(evidence_class) is not str or evidence_class != "MATCHED":
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return evidence_class


def _restore_registered_library(service: DeliveryService, library_id: str) -> object:
    try:
        item = service.registry.get(library_id)
    except KeyError as exc:
        raise ValueError("LIBRARY_NOT_FOUND") from exc
    if not service.restore(item):
        raise ValueError("LIBRARY_OFFLINE")
    return item


def _extract_hit_key_targets(hit_key: object) -> tuple[object, object, object]:
    from .media_presentation_contracts import HitKey

    if isinstance(hit_key, HitKey):
        return hit_key.window_fingerprint, hit_key.occurrence_id, hit_key.source_revision_id
    if isinstance(hit_key, dict):
        return (
            hit_key.get("window_fingerprint"),
            hit_key.get("occurrence_id"),
            hit_key.get("source_revision_id"),
        )
    raise ValueError("INVALID_HIT_KEY")


class DeliveryWindowReferenceVerifier:
    """Verify window references against current sealed generations (UIR-R02)."""

    def __init__(self, service: DeliveryService) -> None:
        self._service = service

    def verify(self, candidate) -> object:
        from .collections import VerifiedWindowReference
        from .personal_library_publication import completed_generation
        from .personal_production import validate_identity

        _require_matched_evidence_class(getattr(candidate, "evidence_class", None))
        hit_key = candidate.hit_key
        library_id = _resolve_personal_library_id(self._service, hit_key)
        if not isinstance(library_id, str) or not library_id:
            raise ValueError("INVALID_LIBRARY_ID")
        _restore_registered_library(self._service, library_id)
        _manifest, identity = completed_generation(self._service.index, library_id, self._service.jobs)
        validate_identity(identity)
        target_fp, target_occ, target_rev = _extract_hit_key_targets(hit_key)
        _row_idx, _window, binding = _find_window_binding(identity, target_fp, target_occ)
        if target_rev is not None and binding["source_revision_id"] != target_rev:
            raise ValueError("SOURCE_REVISION_DRIFT")
        return VerifiedWindowReference(
            hit_key=candidate.hit_key,
            original_query=candidate.original_query,
            original_rank=candidate.original_rank,
            score=candidate.score,
            evidence_class=candidate.evidence_class,
        )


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

        library_id, generation, _occurrence_id, _window_fingerprint = _validate_hit_dict_fields(hit)
        evidence_class = _require_matched_evidence_class(hit.get("evidence_class", "MATCHED"))
        _restore_registered_library(self._service, library_id)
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
            evidence_class=evidence_class,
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

    def _lookup_saved_window_hit(self, collection_id: str, selection_id: str):
        from .media_presentation_contracts import HitKey

        self.store.get(collection_id)
        matches = []
        offset = 0
        while True:
            page = self.store.list_window_references(collection_id, limit=100, offset=offset)
            matches.extend(ref for ref in page if ref.selection_id == selection_id)
            if len(page) < 100 or len(matches) > 1:
                break
            offset += len(page)
        if len(matches) != 1 or not isinstance(matches[0].hit_key, HitKey):
            raise ValueError("COLLECTION_WINDOW_REFERENCE_NOT_FOUND")
        return matches[0].hit_key

    def _load_accessible_library_identity(self, library: object) -> object | None:
        from .personal_library_publication import completed_generation_with_inventory
        from .personal_production import validate_identity

        if self._service.allowed is not None and Path(library.root_path) != self._service.allowed:
            return None
        if not self._service.restore(library):
            return None
        try:
            _manifest, identity, _snapshot = completed_generation_with_inventory(
                self._service.index, library.library_id, self._service.jobs
            )
            validate_identity(identity)
        except (FileNotFoundError, OSError, RuntimeError, ValueError):
            return None
        return identity

    def _resolve_unscoped_playback_candidate(
        self,
        *,
        occurrence_id: str,
        source_revision_id: str | None,
        window_fingerprint: str | None,
    ) -> tuple[str, str, str]:
        raw_matches: list[tuple[str, str, str]] = []
        for library in self._service.registry.libraries():
            identity = self._load_accessible_library_identity(library)
            if identity is None:
                continue
            for wf, rev in _matching_window_bindings(
                identity,
                occurrence_id=occurrence_id,
                source_revision_id=source_revision_id,
                window_fingerprint=window_fingerprint,
            ):
                raw_matches.append((library.library_id, wf, rev))
        return _select_unique_unscoped_candidate(
            raw_matches, exact_window=window_fingerprint is not None
        )

    def _resolve_collection_playback_request(
        self,
        *,
        occurrence_id: str,
        source_revision_id: str | None,
        collection_id: str,
        selection_id: str,
        window_fingerprint: str | None,
    ) -> tuple[str, str, str, str]:
        hit = self._lookup_saved_window_hit(collection_id, selection_id)
        _verify_saved_hit_matches(
            hit,
            occurrence_id=occurrence_id,
            source_revision_id=source_revision_id,
            window_fingerprint=window_fingerprint,
        )
        library_id = _resolve_personal_library_id(self._service, hit)
        if not isinstance(library_id, str) or not library_id:
            raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
        return library_id, hit.window_fingerprint, hit.source_revision_id, hit.source_sha256

    def collection_seek_request(self, collection_id: str, selection_id: str) -> dict:
        denied = {
            "status": "UNAVAILABLE",
            "error_code": "SOURCE_SEEK_UNAVAILABLE",
            "source_locator": None,
        }
        try:
            hit = self._lookup_saved_window_hit(collection_id, selection_id)
            library_id = _resolve_personal_library_id(self._service, hit)
            if not isinstance(library_id, str) or not library_id:
                return denied
            target = self._service.resolve_sealed_playback_target(
                library_id=library_id,
                occurrence_id=hit.occurrence_id,
                window_fingerprint=hit.window_fingerprint,
                expected_source_revision_id=hit.source_revision_id,
                expected_source_sha256=hit.source_sha256,
            )
            _verify_pinned_source_metadata(target.root, target.window, target.entry)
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
        except (OSError, RuntimeError, TypeError, ValueError, KeyError):
            return denied

    def authorize_source_identity_playback(
        self,
        *,
        occurrence_id: str,
        source_revision_id: str | None = None,
        collection_id: str | None = None,
        selection_id: str | None = None,
        window_fingerprint: str | None = None,
    ) -> dict:
        try:
            expected_sha256: str | None = None
            if collection_id is not None and selection_id is not None:
                library_id, target_wf, expected_rev, expected_sha256 = (
                    self._resolve_collection_playback_request(
                        occurrence_id=occurrence_id,
                        source_revision_id=source_revision_id,
                        collection_id=collection_id,
                        selection_id=selection_id,
                        window_fingerprint=window_fingerprint,
                    )
                )
            else:
                library_id, target_wf, expected_rev = self._resolve_unscoped_playback_candidate(
                    occurrence_id=occurrence_id,
                    source_revision_id=source_revision_id,
                    window_fingerprint=window_fingerprint,
                )
            playback, target = self._service.authorize_library_playback(
                library_id=library_id,
                occurrence_id=occurrence_id,
                window_fingerprint=target_wf,
                expected_source_revision_id=expected_rev,
                expected_source_sha256=expected_sha256,
            )
            return _authorized_source_identity_response(playback, target)
        except (OSError, RuntimeError, TypeError, ValueError, KeyError):
            return _UNAVAILABLE_SOURCE_PLAYBACK.copy()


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
