"""Generated-capable library window execution through the CP04 shared owner.

This adapter performs no decoding itself and does not publish library generations.
The caller supplies prepared windows; production decoding/model quality remain
separate qualification activities. Durable video windows use the existing
personal-local persistence contract and generated tests use temporary roots.
"""
from __future__ import annotations

import hashlib
import queue
import threading
import uuid
from contextlib import contextmanager
from pathlib import Path

from .personal_model_ipc import MAX_VIDEO_PAYLOAD_BYTES, ReleaseIdentity
from dataclasses import dataclass
from collections.abc import Callable, Mapping, Sequence

import numpy as np

from persistent_local_index.video_persistence import (
    VideoStore, VideoIdentity, VideoRevisionPaths,
    append_video_window,
    begin_video_finalization,
    recover_video_revision, video_revision_paths,
)
from vip_fvs.eg2_runtime import OrderedVideoWindow, ProcessorReceipt, ordered_video_window_fingerprint

from .personal_library_inventory import (
    InventoryEntry,
    InventoryRoot,
    InventorySnapshot,
    verify_source_revision,
    verify_source_stat,
)
from .personal_library_jobs import ExecutionObservation, ExecutionOwner, JobHeader, JobRecord, JobStore
from .personal_model_client import PersonalModelExecutionClient, PersonalModelExecutionError

MAX_INDEX_WINDOWS_PER_BATCH = 4
DEFAULT_MAX_IN_FLIGHT_GROUPS = 2
DEFAULT_MAX_IN_FLIGHT_WINDOWS = 16
_PRODUCER_FAILURE_CODES = frozenset({
    "STAGING_EXHAUSTED",
    "SAMPLE_LIMIT_EXCEEDED",
    "UNSUPPORTED_STREAM_TIMING",
    "SOURCE_REVISION_CHANGED",
    "DECODE_FAILED",
    "DECODE_TIMEOUT",
    "UNVERIFIED_NATIVE_TIMING",
    "INVALID_STAGING_FILE",
    "STAGING_DIGEST_MISMATCH",
})


class IndexingError(RuntimeError):
    """A generated indexing unit cannot safely be admitted or persisted."""


class IndexingCancelled(IndexingError):
    """Cancellation was observed at a safe boundary between bounded batches."""


@dataclass(frozen=True, slots=True)
class VideoWindowUnit:
    entry: InventoryEntry
    window: OrderedVideoWindow
    occurrence_bindings: tuple[Mapping[str, object], ...]

    @property
    def fingerprint(self) -> str:
        return ordered_video_window_fingerprint(self.window)


def _confirmed_job(job_store: JobStore, job_id: str, owner: ExecutionOwner) -> JobHeader:
    job = job_store.get_header(job_id)
    if job.state != "RUNNING" or not job.execution_id:
        raise IndexingError("JOB_NOT_RUNNING")
    try:
        observed = owner.inspect(job.job_id, job.execution_id)
    except Exception:
        observed = None
    if (type(observed) is not ExecutionObservation or observed.authority_confirmed is not True
            or observed.running is not True
            or observed.job_id != job.job_id or observed.execution_id != job.execution_id):
        job_store.transition(job_id, "INTERRUPTED_UNCERTAIN")
        raise IndexingError("JOB_EXECUTION_OWNERSHIP_UNCONFIRMED")
    return job


def frame_bytes(frame) -> bytes:
    payload = frame.payload
    if type(payload) is not bytes:
        from .personal_production import StagedFrame
        if type(payload) is not StagedFrame:
            raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH")
        try:
            payload = payload.read()
        except (OSError, ValueError) as error:
            raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH") from error
    if hashlib.sha256(payload).hexdigest() != frame.decoded_input_sha256:
        raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH")
    return payload


def _unit_receipt(unit: VideoWindowUnit) -> ProcessorReceipt:
    return ProcessorReceipt(
        window_fingerprint=unit.fingerprint,
        frame_ids=tuple(frame.frame_id for frame in unit.window.frames),
        decoded_input_sha256s=tuple(frame.decoded_input_sha256 for frame in unit.window.frames),
        retained_frame_count=len(unit.window.frames),
        output_frame_ids=None,
        evidence_scope="preflight",
        processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )


def _group_contiguous_by_source(units: Sequence[VideoWindowUnit]) -> list[tuple[str, list[VideoWindowUnit]]]:
    groups: list[tuple[str, list[VideoWindowUnit]]] = []
    for unit in units:
        sha = unit.entry.sha256
        if groups and groups[-1][0] == sha:
            groups[-1][1].append(unit)
        else:
            groups.append((sha, [unit]))
    return groups


def _pack_next_batch(
    items: Sequence[tuple[VideoWindowUnit, tuple[bytes, ...] | None]],
    start: int,
    max_windows: int,
    max_decoded_bytes: int,
) -> tuple[list[tuple[VideoWindowUnit, tuple[bytes, ...] | None]], int]:
    """Pack up to max_windows consecutive items without exceeding max_decoded_bytes."""
    batch: list[tuple[VideoWindowUnit, tuple[bytes, ...] | None]] = []
    total_bytes = 0
    idx = start
    while idx < len(items) and len(batch) < max_windows:
        unit, payloads = items[idx]
        item_bytes = sum(len(p) for p in payloads) if payloads is not None else 0
        if batch and total_bytes + item_bytes > max_decoded_bytes:
            break
        batch.append((unit, payloads))
        total_bytes += item_bytes
        idx += 1
    return batch, idx


def execute_video_index_job(
    *,
    inventory_root: InventoryRoot,
    inventory: InventorySnapshot,
    job_store: JobStore,
    job_id: str,
    execution_owner: ExecutionOwner,
    video_store: VideoStore,
    units: Sequence[VideoWindowUnit],
    client: PersonalModelExecutionClient,
    batch_size: int = MAX_INDEX_WINDOWS_PER_BATCH,
    prior_generation: str | None = None,
    cancellation_requested: Callable[[], bool] = lambda: False,
    frame_cache: object | None = None,
    decode_fn: Callable | None = None,
    max_in_flight_groups: int = DEFAULT_MAX_IN_FLIGHT_GROUPS,
    max_in_flight_windows: int = DEFAULT_MAX_IN_FLIGHT_WINDOWS,
    diagnostics: dict[str, int] | None = None,
) -> JobRecord:
    """Embed and persist declared source windows with revalidation and checkpoints.

    Each shared-owner request contains at most four windows and at most sixteen
    encoded frames per window (enforced by the IPC contract). A batch returns
    before another begins, allowing the Controller's round-robin scheduler to
    admit interactive search between indexing batches.
    """
    if (type(inventory_root) is not InventoryRoot or type(inventory) is not InventorySnapshot
            or inventory_root.library_id != inventory.library_id):
        raise IndexingError("INVENTORY_ROOT_OR_SNAPSHOT_INVALID")
    if type(batch_size) is not int or not 1 <= batch_size <= MAX_INDEX_WINDOWS_PER_BATCH:
        raise IndexingError("INDEX_BATCH_SIZE_INVALID")
    if not units or any(type(unit) is not VideoWindowUnit for unit in units):
        raise IndexingError("INDEX_WINDOW_UNITS_REQUIRED")
    job_header = _confirmed_job(job_store, job_id, execution_owner)
    if job_header.library_id != inventory.library_id or job_header.total_units != len(units):
        raise IndexingError("JOB_INVENTORY_BINDING_MISMATCH")

    is_production = video_store.identity.generation["qualification_mode"] != "SYNTHETIC"
    if is_production:
        from .personal_production import production_release, validate_identity
        validate_identity(video_store.identity)
        if (type(execution_owner) is not LiveIndexExecution or type(client) is not PersonalModelExecutionClient
                or client._release != production_release()):
            raise IndexingError("INDEX_PRODUCTION_OWNER_REQUIRED")
    elif getattr(getattr(client, "_release", None), "production_images", False):
        raise IndexingError("INDEX_PROFILE_MISMATCH")
    if isinstance(execution_owner, LiveIndexExecution) and (
            execution_owner.client is not client or execution_owner.library_id != job_header.library_id):
        raise IndexingError("JOB_CLIENT_BINDING_MISMATCH")
    inventory_by_occurrence = {entry.occurrence_id: entry for entry in inventory.entries}
    stat_by_path = getattr(inventory, "_stat_by_path", {})
    verified_members: set[str] = set()
    expected_by_fingerprint = {
        item["window_fingerprint"]: item for item in video_store.identity.expected_coverage
    }
    units_by_fingerprint: dict[str, VideoWindowUnit] = {}
    for unit in units:
        for frame in unit.window.frames:
            if type(frame.payload) is bytes:
                frame_bytes(frame)
            else:
                from .personal_production import StagedFrame
                if type(frame.payload) is not StagedFrame or frame.payload.digest != frame.decoded_input_sha256:
                    raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH")
        fingerprint = unit.fingerprint
        if fingerprint in units_by_fingerprint or fingerprint not in expected_by_fingerprint:
            raise IndexingError("INDEX_WINDOW_IDENTITY_INVALID")
        entry = inventory_by_occurrence.get(unit.entry.occurrence_id)
        expected = expected_by_fingerprint[fingerprint]
        if (entry != unit.entry or unit.window.source_sha256 != entry.sha256
                or tuple(dict(binding) for binding in unit.occurrence_bindings)
                != tuple(dict(binding) for binding in expected["occurrence_bindings"])):
            raise IndexingError("INDEX_WINDOW_SOURCE_BINDING_MISMATCH")
        if not any(binding["occurrence_id"] == entry.occurrence_id
                   and binding["source_revision_id"] == entry.source_revision_id
                   for binding in unit.occurrence_bindings):
            raise IndexingError("INDEX_WINDOW_REVISION_BINDING_MISMATCH")
        for binding in unit.occurrence_bindings:
            member = inventory_by_occurrence.get(binding["occurrence_id"])
            if (member is None or member.sha256 != entry.sha256
                    or member.source_revision_id != binding["source_revision_id"]):
                raise IndexingError("INDEX_WINDOW_REVISION_BINDING_MISMATCH")
            if member.occurrence_id not in verified_members:
                verify_source_revision(inventory_root, member)
                verified_members.add(member.occurrence_id)
            else:
                verify_source_stat(
                    inventory_root,
                    member,
                    expected_stat=stat_by_path.get(member.relative_path),
                )
        units_by_fingerprint[fingerprint] = unit
    ordered_fingerprints = tuple(item["window_fingerprint"] for item in video_store.identity.expected_coverage)
    if set(units_by_fingerprint) != set(ordered_fingerprints):
        raise IndexingError("INDEX_WINDOW_COVERAGE_MISMATCH")
    if set(job_store.declared_unit_ids(job_id)) != set(units_by_fingerprint):
        raise IndexingError("JOB_DECLARED_UNITS_MISMATCH")

    # Recovery reconciles only the existing persistence log; RUNNING job state
    # is separately checked against the live execution owner above.
    recover_video_revision(video_store)
    connection = video_store.require_writer()
    committed = {row[0] for row in connection.execute("SELECT window_fingerprint FROM video_windows")}
    job = job_store.get(job_id)
    if (not set(job.completed_unit_ids).issubset(committed)
            or not set(job.completed_unit_ids).issubset(units_by_fingerprint)):
        raise IndexingError("JOB_CHECKPOINT_WITHOUT_COMMITTED_WINDOW")

    references = _references(video_store.identity)
    if any(references.get(key) != value for key, value in job_store.checkpoint_refs(job_id).items()):
        raise IndexingError("JOB_CHECKPOINT_REVISION_MISMATCH")
    remaining: list[VideoWindowUnit] = []
    for fingerprint in ordered_fingerprints:
        unit = units_by_fingerprint[fingerprint]
        verify_source_stat(
            inventory_root,
            unit.entry,
            expected_stat=stat_by_path.get(unit.entry.relative_path),
        )
        if fingerprint in committed and fingerprint not in job.completed_unit_ids:
            job_store.checkpoint_unit(job_id, fingerprint,
                                      artifact_ref=references[fingerprint])
        elif fingerprint not in committed:
            remaining.append(unit)

    reusable = {}
    if prior_generation is not None:
        from .personal_library_publication import reusable_windows

        reusable = reusable_windows(video_store.paths.root.parents[2], job.library_id, job_store,
                                    video_store.identity, prior_generation)

    max_decoded_batch_bytes = (4 << 20) if is_production else MAX_VIDEO_PAYLOAD_BYTES
    effective_batch_size = batch_size
    if diagnostics is not None:
        diagnostics.setdefault("mps_budget_retries", 0)
        diagnostics.setdefault("batches_submitted", 0)

    def _submit_embed(video_payloads: tuple[tuple[bytes, ...], ...], *, all_staged: bool) -> list[list[float]]:
        if diagnostics is not None:
            diagnostics["batches_submitted"] = diagnostics.get("batches_submitted", 0) + 1
        if isinstance(client, PersonalModelExecutionClient):
            return client.embed_videos(video_payloads, timeout=120.0, prevalidated=all_staged)
        return client.embed_videos(video_payloads, timeout=120.0)

    def _embed_and_commit_items(
        items: Sequence[tuple[VideoWindowUnit, tuple[bytes, ...] | None]],
    ) -> None:
        nonlocal effective_batch_size
        pos = 0
        while pos < len(items):
            if cancellation_requested():
                raise IndexingCancelled("INDEX_JOB_CANCELLED_AT_BATCH_BOUNDARY")
            batch_items, next_pos = _pack_next_batch(
                items, pos, effective_batch_size, max_decoded_batch_bytes
            )
            batch_units = [u for u, _ in batch_items]
            for unit in batch_units:
                verify_source_stat(
                    inventory_root,
                    unit.entry,
                    expected_stat=stat_by_path.get(unit.entry.relative_path),
                )
            fresh_entries: list[tuple[VideoWindowUnit, tuple[bytes, ...]]] = []
            all_staged = True
            for unit, pre_bytes in batch_items:
                if unit.fingerprint in reusable:
                    continue
                if pre_bytes is not None:
                    payloads = pre_bytes
                else:
                    from .personal_production import StagedFrame
                    if not all(type(f.payload) is StagedFrame for f in unit.window.frames):
                        all_staged = False
                    payloads = tuple(frame_bytes(frame) for frame in unit.window.frames)
                fresh_entries.append((unit, payloads))
            video_payloads = tuple(p for _, p in fresh_entries)
            _confirmed_job(job_store, job_id, execution_owner)
            try:
                fresh = _submit_embed(video_payloads, all_staged=all_staged) if video_payloads else []
                if len(fresh) != len(video_payloads):
                    raise IndexingError("SHARED_OWNER_VIDEO_RESULT_COUNT_INVALID")
                pending_vecs = iter(fresh)
                vectors = [reusable[u.fingerprint] if u.fingerprint in reusable else next(pending_vecs)
                           for u in batch_units]
            except PersonalModelExecutionError as exc:
                if exc.code == "MPS_BUDGET_EXCEEDED" and (len(video_payloads) > 1 or effective_batch_size > 1):
                    effective_batch_size = 1
                    if diagnostics is not None:
                        diagnostics["mps_budget_retries"] = diagnostics.get("mps_budget_retries", 0) + 1
                    # Retry current window range one window at a time without advancing pos.
                    continue
                if job_store.get_header(job_id).state == "RUNNING":
                    if exc.code in {"QUEUE_FULL", "RELEASE_MISMATCH", "MPS_BUDGET_EXCEEDED"}:
                        job_store.transition(job_id, "FAILED", error_code=exc.code)
                    else:
                        job_store.transition(job_id, "INTERRUPTED_UNCERTAIN")
                raise
            if cancellation_requested():
                raise IndexingCancelled("INDEX_JOB_CANCELLED_AFTER_OWNER_RESPONSE")
            if len(vectors) != len(batch_units):
                raise IndexingError("SHARED_OWNER_VIDEO_RESULT_COUNT_INVALID")
            for unit, vector in zip(batch_units, vectors, strict=True):
                if cancellation_requested():
                    raise IndexingCancelled("INDEX_JOB_CANCELLED_BEFORE_WINDOW_COMMIT")
                verify_source_stat(
                    inventory_root,
                    unit.entry,
                    expected_stat=stat_by_path.get(unit.entry.relative_path),
                )
                _confirmed_job(job_store, job_id, execution_owner)
                append_video_window(
                    video_store,
                    unit.window,
                    _unit_receipt(unit),
                    unit.occurrence_bindings,
                    np.asarray(vector, dtype=np.float32),
                )
                job_store.checkpoint_unit(
                    job_id,
                    unit.fingerprint,
                    artifact_ref=references[unit.fingerprint],
                )
                committed.add(unit.fingerprint)
            pos = next_pos

    if frame_cache is not None and remaining:
        from .personal_production import FRAME_PROFILE, SAMPLING, decode_windows as _default_decode

        active_decode = decode_fn if decode_fn is not None else _default_decode
        groups = _group_contiguous_by_source(remaining)
        group_queue: queue.Queue = queue.Queue(maxsize=max(1, max_in_flight_groups))
        window_budget = threading.Semaphore(max(1, max_in_flight_windows))
        stop_event = threading.Event()

        def _producer_cancelled() -> bool:
            return stop_event.is_set() or cancellation_requested()

        def _put_item(item: object) -> bool:
            while not stop_event.is_set():
                try:
                    group_queue.put(item, timeout=0.05)
                    return True
                except queue.Full:
                    if cancellation_requested():
                        stop_event.set()
                        return False
            return False

        def _acquire_window_slots(count: int) -> int:
            acquired = 0
            while acquired < count:
                if _producer_cancelled():
                    return acquired
                if window_budget.acquire(timeout=0.05):
                    acquired += 1
            return acquired

        def _producer() -> None:
            try:
                for source_sha, group_units in groups:
                    if _producer_cancelled():
                        return
                    all_reusable = all(u.fingerprint in reusable for u in group_units)
                    if all_reusable:
                        items = tuple((u, None) for u in group_units)
                        if not _put_item(("group", source_sha, False, 0, items)):
                            return
                        continue

                    slots_needed = min(len(group_units), max(1, max_in_flight_windows))
                    acquired = _acquire_window_slots(slots_needed)
                    if acquired < slots_needed:
                        for _ in range(acquired):
                            window_budget.release()
                        return

                    pinned = False
                    try:
                        first_entry = group_units[0].entry
                        # Try persistent content-addressed cache first.
                        cached_windows = None
                        try:
                            cached_windows = frame_cache.load_bundle(
                                source_sha, SAMPLING, FRAME_PROFILE, pin=True, verify_frames=True
                            )
                            if cached_windows is not None:
                                pinned = True
                        except ValueError as exc:
                            if str(exc) == "STAGING_DIGEST_MISMATCH":
                                frame_cache.invalidate_corrupt_bundle(source_sha, SAMPLING, FRAME_PROFILE)
                                cached_windows = None
                            else:
                                raise

                        if cached_windows is None:
                            decoded_windows = active_decode(
                                inventory_root, first_entry, frame_cache.root, _producer_cancelled,
                                frame_cache=frame_cache,
                            )
                            frame_cache.store_bundle(
                                source_sha, SAMPLING, FRAME_PROFILE, decoded_windows,
                                pin=True, cancelled=_producer_cancelled,
                            )
                            pinned = True
                            cached_windows = decoded_windows

                        by_fp = {ordered_video_window_fingerprint(w): w for w in cached_windows}
                        prepared_items: list[tuple[VideoWindowUnit, tuple[bytes, ...] | None]] = []
                        for u in group_units:
                            if _producer_cancelled():
                                raise InterruptedError
                            if u.fingerprint in reusable:
                                prepared_items.append((u, None))
                                continue
                            resolved_win = by_fp.get(u.fingerprint)
                            if resolved_win is None:
                                raise ValueError("SOURCE_REVISION_CHANGED")
                            payloads = tuple(frame_bytes(f) for f in resolved_win.frames)
                            prepared_items.append((u, payloads))

                        if not _put_item(("group", source_sha, pinned, acquired, tuple(prepared_items))):
                            if pinned:
                                frame_cache.unpin_bundle(source_sha, SAMPLING, FRAME_PROFILE, committed=False)
                            for _ in range(acquired):
                                window_budget.release()
                            return
                        pinned = False  # Ownership transferred to consumer
                        acquired = 0
                    except Exception:
                        if pinned:
                            frame_cache.unpin_bundle(source_sha, SAMPLING, FRAME_PROFILE, committed=False)
                        for _ in range(acquired):
                            window_budget.release()
                        raise
            except InterruptedError:
                return
            except Exception as exc:
                _put_item(("error", exc))
            finally:
                if not stop_event.is_set():
                    _put_item(("done",))

        producer_thread = threading.Thread(
            target=_producer, name=f"vip-decode-producer-{job_id[:8]}", daemon=True
        )
        producer_thread.start()
        try:
            while True:
                if cancellation_requested():
                    raise IndexingCancelled("INDEX_JOB_CANCELLED_AT_BATCH_BOUNDARY")
                try:
                    msg = group_queue.get(timeout=0.05)
                except queue.Empty:
                    if not producer_thread.is_alive():
                        break
                    continue
                kind = msg[0]
                if kind == "done":
                    break
                if kind == "error":
                    exc = msg[1]
                    code = str(exc)
                    if isinstance(exc, TimeoutError) and not code:
                        code = "DECODE_TIMEOUT"
                    if code in _PRODUCER_FAILURE_CODES and job_store.get_header(job_id).state == "RUNNING":
                        job_store.transition(job_id, "FAILED", error_code=code)
                    raise exc
                _, source_sha, pinned, acquired, items = msg
                group_committed = False
                try:
                    _embed_and_commit_items(items)
                    group_committed = True
                finally:
                    if pinned:
                        frame_cache.unpin_bundle(source_sha, SAMPLING, FRAME_PROFILE, committed=group_committed)
                    for _ in range(acquired):
                        window_budget.release()
        finally:
            stop_event.set()
            if hasattr(frame_cache, "notify_cancelled"):
                frame_cache.notify_cancelled()
            # Drain any queued items so producer cannot block on group_queue.put()
            while True:
                try:
                    leftover = group_queue.get_nowait()
                except queue.Empty:
                    break
                if leftover and leftover[0] == "group":
                    _, l_sha, l_pinned, l_acquired, _ = leftover
                    if l_pinned:
                        frame_cache.unpin_bundle(l_sha, SAMPLING, FRAME_PROFILE, committed=False)
                    for _ in range(l_acquired):
                        window_budget.release()
            producer_thread.join(timeout=30.0)
    else:
        _embed_and_commit_items([(u, None) for u in remaining])

    job = job_store.get(job_id)
    if job.completed_units != job.total_units:
        raise IndexingError("INDEX_JOB_CHECKPOINTS_INCOMPLETE")
    preseal_verified: set[str] = set()
    for unit in units:
        if unit.entry.occurrence_id not in preseal_verified:
            verify_source_revision(inventory_root, unit.entry)
            preseal_verified.add(unit.entry.occurrence_id)
        else:
            verify_source_stat(
                inventory_root,
                unit.entry,
                expected_stat=stat_by_path.get(unit.entry.relative_path),
            )
    _confirmed_job(job_store, job_id, execution_owner)
    if cancellation_requested():
        raise IndexingCancelled("INDEX_JOB_CANCELLED_BEFORE_FINALIZATION")
    begin_video_finalization(video_store)
    return job


def _references(identity: VideoIdentity) -> dict[str, str]:
    return {item["window_fingerprint"]: f"{identity.immutable_manifest_sha256}:{ordinal}:{item['window_fingerprint']}"
            for ordinal, item in enumerate(identity.expected_coverage)}


def finish_video_index_job(paths: VideoRevisionPaths, identity: VideoIdentity,
                           root: InventoryRoot, inventory: InventorySnapshot,
                           jobs: JobStore, job_id: str, owner: ExecutionOwner) -> JobRecord:
    """Resume sealing after the writer has released the revision lock."""
    from persistent_local_index.video_persistence import resume_video_finalization

    job = _confirmed_job(jobs, job_id, owner)
    if identity.generation["qualification_mode"] != "SYNTHETIC":
        from .personal_production import validate_identity
        validate_identity(identity)
    if (job.library_id != inventory.library_id or root.library_id != job.library_id
            or jobs.checkpoint_refs(job_id) != _references(identity)):
        raise IndexingError("JOB_SEAL_BINDING_MISMATCH")
    if paths != video_revision_paths(paths.root.parent.parent.parent, identity.video_generation_id,
                                     identity.video_revision_id):
        raise IndexingError("JOB_SEAL_PATH_MISMATCH")
    entries = {entry.occurrence_id: entry for entry in inventory.entries}

    def verify_members():
        for member in identity.declared_inventory:
            entry = entries.get(member["occurrence_id"])
            if (entry is None or entry.sha256 != member["source_sha256"]
                    or entry.source_revision_id != member["source_revision_id"]):
                raise IndexingError("JOB_SEAL_SOURCE_MISMATCH")
            verify_source_revision(root, entry)

    verify_members()
    seal = resume_video_finalization(paths, identity)
    if seal["coverage_state"] != "COMPLETE":
        raise IndexingError("JOB_SEAL_INCOMPLETE")
    verify_members()
    _confirmed_job(jobs, job_id, owner)
    return jobs.transition(job_id, "COMPLETE")


@dataclass
class LiveIndexExecution:
    library_id: str
    job_id: str
    execution_id: str
    client: PersonalModelExecutionClient
    active: bool = True

    def inspect(self, job_id: str, execution_id: str) -> ExecutionObservation:
        matches = self.active and (job_id, execution_id) == (self.job_id, self.execution_id)
        return ExecutionObservation(matches, job_id, execution_id, running=matches)

    def cancel_request(self, request_id: str) -> bool:
        return (self.active and request_id == self.client.active_request_id
                and self.client.cancel(request_id, timeout=2))


@contextmanager
def live_index_execution(jobs: JobStore, job_id: str, socket_path: Path, release: ReleaseIdentity):
    """Claim only a queued job. Dropping a client cannot prove worker exit."""
    execution_id = uuid.uuid4().hex
    job = jobs.transition(job_id, "RUNNING", execution_id=execution_id)
    live = None
    try:
        client = PersonalModelExecutionClient(socket_path, release, client_id="index-" + execution_id)
        live = LiveIndexExecution(job.library_id, job_id, execution_id, client)
        yield live
    finally:
        if live is not None:
            live.active = False
            live.client.close()
        current = jobs.get_header(job_id)
        if current.execution_id == execution_id and current.state in {"RUNNING", "CANCELLING"}:
            jobs.transition(job_id, "INTERRUPTED_UNCERTAIN")
