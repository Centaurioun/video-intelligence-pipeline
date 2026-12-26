"""Generated-capable library window execution through the CP04 shared owner.

This adapter performs no decoding itself and does not publish library generations.
The caller supplies prepared windows; production decoding/model quality remain
separate qualification activities. Durable video windows use the existing
personal-local persistence contract and generated tests use temporary roots.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import logging
import uuid
from contextlib import contextmanager
from pathlib import Path

from .personal_model_ipc import ReleaseIdentity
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


def _validate_reused_frame(frame, fingerprint: str, reusable: Mapping[str, object]) -> None:
    if fingerprint not in reusable or frame.payload.digest != frame.decoded_input_sha256:
        raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH")


def _validate_single_frame(frame, fingerprint: str, reusable: Mapping[str, object]) -> None:
    from .personal_production import ReusedFrame, StagedFrame

    payload = frame.payload
    if type(payload) is bytes:
        frame_bytes(frame)
        return
    if type(payload) is ReusedFrame:
        _validate_reused_frame(frame, fingerprint, reusable)
        return
    if type(payload) is StagedFrame and payload.digest == frame.decoded_input_sha256:
        return
    raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH")


def _validate_unit_frames(unit: VideoWindowUnit, reusable: Mapping[str, object]) -> None:
    for frame in unit.window.frames:
        _validate_single_frame(frame, unit.fingerprint, reusable)


def _needs_deferred_restage(payload) -> bool:
    from .personal_production import StagedFrame

    if type(payload) is not StagedFrame or not payload.deferred:
        return False
    return not payload.path.exists()


def _restage_unit_if_needed(inventory_root: InventoryRoot, unit: VideoWindowUnit,
                            restaged: set[tuple[str, Path]],
                            cancellation_requested: Callable[[], bool]) -> None:
    from .personal_production import decode_windows

    for frame in unit.window.frames:
        if not _needs_deferred_restage(frame.payload):
            continue
        key = (unit.entry.occurrence_id, frame.payload.path.parent)
        if key not in restaged:
            decode_windows(inventory_root, unit.entry, frame.payload.path.parent,
                           cancelled=cancellation_requested)
            restaged.add(key)


def _ensure_batch_staged(inventory_root: InventoryRoot, batch: Sequence[VideoWindowUnit],
                         reusable: Mapping[str, object], cancellation_requested: Callable[[], bool]) -> None:
    restaged: set[tuple[str, Path]] = set()
    for unit in batch:
        if unit.fingerprint not in reusable:
            _restage_unit_if_needed(inventory_root, unit, restaged, cancellation_requested)


def _release_one_staged_frame(payload, remaining_paths: Counter[Path],
                              stats: dict[str, int]) -> None:
    path = payload.path
    remaining_paths[path] -= 1
    if remaining_paths[path] > 0:
        return
    remaining_paths.pop(path, None)
    if path.exists():
        path.unlink(missing_ok=True)
        stats["staged_frames_deleted"] += 1


def _release_staged_frames(unit: VideoWindowUnit, remaining_paths: Counter[Path],
                           stats: dict[str, int]) -> None:
    from .personal_production import StagedFrame

    for frame in unit.window.frames:
        if type(frame.payload) is StagedFrame:
            _release_one_staged_frame(frame.payload, remaining_paths, stats)


def _init_index_stats(metrics: dict[str, int] | None,
                      remaining: Sequence[VideoWindowUnit]) -> tuple[dict[str, int], Counter[Path]]:
    from .personal_production import StagedFrame

    stats = metrics if metrics is not None else {}
    for key in ("reused_windows", "fresh_windows", "failed_windows", "mps_retries", "staged_frames_deleted"):
        stats.setdefault(key, 0)
    remaining_paths: Counter[Path] = Counter()
    for unit in remaining:
        for frame in unit.window.frames:
            if type(frame.payload) is StagedFrame:
                remaining_paths[frame.payload.path] += 1
    return stats, remaining_paths


def _all_staged_frames(fresh_units: Sequence[VideoWindowUnit]) -> bool:
    from .personal_production import StagedFrame

    if not fresh_units:
        return False
    for unit in fresh_units:
        for frame in unit.window.frames:
            if type(frame.payload) is not StagedFrame:
                return False
    return True


def _handle_embed_failure(exc: PersonalModelExecutionError, job_store: JobStore,
                          job_id: str, stats: dict[str, int],
                          batch_ctx: tuple[int, int, int]) -> bool:
    active_batch_size, offset, failed_count = batch_ctx
    if exc.code == "MPS_BUDGET_EXCEEDED" and active_batch_size > 1:
        logging.warning(
            "MPS_BUDGET_EXCEEDED for job=%s at offset=%d; falling back from batch_size=%d to 1",
            job_id, offset, active_batch_size,
        )
        stats["mps_retries"] += 1
        return True
    stats["failed_windows"] += failed_count
    if job_store.get_header(job_id).state == "RUNNING":
        if exc.code in {"QUEUE_FULL", "RELEASE_MISMATCH", "MPS_BUDGET_EXCEEDED"}:
            job_store.transition(job_id, "FAILED", error_code=exc.code)
        else:
            job_store.transition(job_id, "INTERRUPTED_UNCERTAIN")
    return False


def _record_committed_unit(unit: VideoWindowUnit, remaining_staged_paths: Counter[Path],
                           reusable: Mapping[str, object], stats: dict[str, int]) -> None:
    _release_staged_frames(unit, remaining_staged_paths, stats)
    key = "reused_windows" if unit.fingerprint in reusable else "fresh_windows"
    stats[key] += 1


def _call_embed_videos(client: PersonalModelExecutionClient,
                       video_payloads: Sequence[Sequence[bytes]], *,
                       verified_staged: bool) -> list[list[float]]:
    if isinstance(client, PersonalModelExecutionClient):
        return client.embed_videos(video_payloads, timeout=120.0, verified_staged=verified_staged)
    return client.embed_videos(video_payloads, timeout=120.0)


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
    metrics: dict[str, int] | None = None,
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
    job = _confirmed_job(job_store, job_id, execution_owner)
    if job.library_id != inventory.library_id or job.total_units != len(units):
        raise IndexingError("JOB_INVENTORY_BINDING_MISMATCH")

    if video_store.identity.generation["qualification_mode"] != "SYNTHETIC":
        from .personal_production import production_release, validate_identity
        validate_identity(video_store.identity)
        if (type(execution_owner) is not LiveIndexExecution or type(client) is not PersonalModelExecutionClient
                or client._release != production_release()):
            raise IndexingError("INDEX_PRODUCTION_OWNER_REQUIRED")
    elif getattr(getattr(client, "_release", None), "production_images", False):
        raise IndexingError("INDEX_PROFILE_MISMATCH")
    if isinstance(execution_owner, LiveIndexExecution) and (
            execution_owner.client is not client or execution_owner.library_id != job.library_id):
        raise IndexingError("JOB_CLIENT_BINDING_MISMATCH")
    reusable = {}
    if prior_generation is not None:
        from .personal_library_publication import reusable_windows

        reusable = reusable_windows(video_store.paths.root.parents[2], job.library_id, job_store,
                                    video_store.identity, prior_generation)
    inventory_by_occurrence = {entry.occurrence_id: entry for entry in inventory.entries}
    stat_by_path = getattr(inventory, "_stat_by_path", {})
    verified_members: set[str] = set()
    expected_by_fingerprint = {
        item["window_fingerprint"]: item for item in video_store.identity.expected_coverage
    }
    units_by_fingerprint: dict[str, VideoWindowUnit] = {}
    for unit in units:
        _validate_unit_frames(unit, reusable)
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

    stats, remaining_staged_paths = _init_index_stats(metrics, remaining)
    active_batch_size = batch_size
    offset = 0
    while offset < len(remaining):
        if cancellation_requested():
            raise IndexingCancelled("INDEX_JOB_CANCELLED_AT_BATCH_BOUNDARY")
        batch = remaining[offset:offset + active_batch_size]
        for unit in batch:
            verify_source_stat(
                inventory_root,
                unit.entry,
                expected_stat=stat_by_path.get(unit.entry.relative_path),
            )
        _ensure_batch_staged(inventory_root, batch, reusable, cancellation_requested)
        fresh_units = [unit for unit in batch if unit.fingerprint not in reusable]
        video_payloads = tuple(
            tuple(frame_bytes(frame) for frame in unit.window.frames)
            for unit in fresh_units
        )
        all_staged = _all_staged_frames(fresh_units)
        _confirmed_job(job_store, job_id, execution_owner)
        try:
            fresh = _call_embed_videos(
                client, video_payloads, verified_staged=all_staged
            ) if video_payloads else []
            if len(fresh) != len(video_payloads):
                raise IndexingError("SHARED_OWNER_VIDEO_RESULT_COUNT_INVALID")
            pending = iter(fresh)
            vectors = [reusable[u.fingerprint] if u.fingerprint in reusable else next(pending)
                       for u in batch]
        except PersonalModelExecutionError as exc:
            batch_ctx = (active_batch_size, offset, len(fresh_units) or len(batch))
            if _handle_embed_failure(exc, job_store, job_id, stats, batch_ctx):
                active_batch_size = 1
                continue
            raise
        if cancellation_requested():
            raise IndexingCancelled("INDEX_JOB_CANCELLED_AFTER_OWNER_RESPONSE")
        if len(vectors) != len(batch):
            raise IndexingError("SHARED_OWNER_VIDEO_RESULT_COUNT_INVALID")
        for unit, vector in zip(batch, vectors, strict=True):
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
            _record_committed_unit(unit, remaining_staged_paths, reusable, stats)
        offset += len(batch)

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
