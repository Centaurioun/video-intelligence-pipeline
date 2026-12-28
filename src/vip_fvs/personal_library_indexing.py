"""Generated-capable library window execution through the CP04 shared owner.

This adapter performs no decoding itself and does not publish library generations.
The caller supplies prepared windows; production decoding/model quality remain
separate qualification activities. Durable video windows use the existing
personal-local persistence contract and generated tests use temporary roots.
"""
from __future__ import annotations

import hashlib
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
from .personal_library_jobs import ExecutionObservation, ExecutionOwner, JobRecord, JobStore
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


def _confirmed_job(job_store: JobStore, job_id: str, owner: ExecutionOwner) -> JobRecord:
    job = job_store.get(job_id)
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


def _verify_member(inventory_root, member, verified_members, stat_by_path):
    if member.occurrence_id not in verified_members:
        verify_source_revision(inventory_root, member)
        verified_members.add(member.occurrence_id)
    else:
        verify_source_stat(
            inventory_root,
            member,
            expected_stat=stat_by_path.get(member.relative_path),
        )


def _verify_preseal_sources(job_store, job_id, units, inventory_root, stat_by_path):
    job = job_store.get(job_id)
    if job.completed_units != job.total_units:
        raise IndexingError("INDEX_JOB_CHECKPOINTS_INCOMPLETE")
    preseal_verified: set[str] = set()
    for unit in units:
        _verify_member(inventory_root, unit.entry, preseal_verified, stat_by_path)
    return job


def _commit_window(video_store, unit, vector, job_store, job_id, references):
    append_video_window(
        video_store,
        unit.window,
        _unit_receipt(unit),
        unit.occurrence_bindings,
        np.asarray(vector, dtype=np.float32),
    )
    job_store.checkpoint(
        job_id,
        unit.fingerprint,
        artifact_ref=references[unit.fingerprint],
    )


def _run_model_batch(client, video_payloads, reusable, batch, job_store, job_id):
    try:
        vectors = _embed_missing_windows(client, video_payloads, reusable, batch)
    except PersonalModelExecutionError as exc:
        _record_model_failure(job_store, job_id, exc)
        raise
    return vectors


def _prepare_model_batch(batch, inventory_root, stat_by_path, reusable):
    for unit in batch:
        verify_source_stat(
            inventory_root,
            unit.entry,
            expected_stat=stat_by_path.get(unit.entry.relative_path),
        )
    video_payloads = tuple(
        tuple(frame_bytes(frame) for frame in unit.window.frames)
        for unit in batch if unit.fingerprint not in reusable
    )
    return video_payloads


def _embed_missing_windows(client, video_payloads, reusable, batch):
    fresh = client.embed_videos(video_payloads, timeout=120.0) if video_payloads else []
    if len(fresh) != len(video_payloads):
        raise IndexingError("SHARED_OWNER_VIDEO_RESULT_COUNT_INVALID")
    pending = iter(fresh)
    vectors = [reusable[u.fingerprint] if u.fingerprint in reusable else next(pending)
               for u in batch]
    return vectors


def _record_model_failure(job_store, job_id, exc):
    if job_store.get(job_id).state == "RUNNING":
        if exc.code in {"QUEUE_FULL", "RELEASE_MISMATCH"}:
            job_store.transition(job_id, "FAILED", error_code=exc.code)
        else:
            job_store.transition(job_id, "INTERRUPTED_UNCERTAIN")


def _recover_pending_units(video_store, job_store, job_id, units_by_fingerprint, ordered_fingerprints, inventory_root, stat_by_path):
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
            job_store.checkpoint(job_id, fingerprint,
                                 artifact_ref=references[fingerprint])
        elif fingerprint not in committed:
            remaining.append(unit)
    return references, remaining


def _prepare_index_units(inventory, inventory_root, video_store, units, batch_size):
    inventory_by_occurrence = {entry.occurrence_id: entry for entry in inventory.entries}
    stat_by_path = getattr(inventory, "_stat_by_path", {})
    verified_members: set[str] = set()
    expected_by_fingerprint = {
        item["window_fingerprint"]: item for item in video_store.identity.expected_coverage
    }
    units_by_fingerprint: dict[str, VideoWindowUnit] = {}
    for unit in units:
        batch_size = _validate_window_frames(unit, batch_size)
        fingerprint, entry = _validate_unit_binding(unit, units_by_fingerprint, expected_by_fingerprint, inventory_by_occurrence)
        _verify_bound_sources(unit, entry, inventory_by_occurrence, inventory_root, verified_members, stat_by_path)
        units_by_fingerprint[fingerprint] = unit
    ordered_fingerprints = tuple(item["window_fingerprint"] for item in video_store.identity.expected_coverage)
    if set(units_by_fingerprint) != set(ordered_fingerprints):
        raise IndexingError("INDEX_WINDOW_COVERAGE_MISMATCH")
    return ordered_fingerprints, units_by_fingerprint, stat_by_path, batch_size


def _verify_bound_sources(unit, entry, inventory_by_occurrence, inventory_root, verified_members, stat_by_path):
    for binding in unit.occurrence_bindings:
        member = inventory_by_occurrence.get(binding["occurrence_id"])
        if (member is None or member.sha256 != entry.sha256
                or member.source_revision_id != binding["source_revision_id"]):
            raise IndexingError("INDEX_WINDOW_REVISION_BINDING_MISMATCH")
        _verify_member(inventory_root, member, verified_members, stat_by_path)


def _validate_unit_binding(unit, units_by_fingerprint, expected_by_fingerprint, inventory_by_occurrence):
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
    return fingerprint, entry


def _validate_window_frames(unit, batch_size):
    for frame in unit.window.frames:
        if type(frame.payload) is bytes:
            frame_bytes(frame)
        else:
            _validate_staged_frame(frame)
            batch_size = 1
    return batch_size


def _validate_staged_frame(frame):
    from .personal_production import StagedFrame
    if type(frame.payload) is not StagedFrame or frame.payload.digest != frame.decoded_input_sha256:
        raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH")


def _authorized_batch_size(video_store, execution_owner, client, batch_size, job):
    if video_store.identity.generation["qualification_mode"] != "SYNTHETIC":
        from .personal_production import production_release, validate_identity
        validate_identity(video_store.identity)
        if (type(execution_owner) is not LiveIndexExecution or type(client) is not PersonalModelExecutionClient
                or client._release != production_release()):
            raise IndexingError("INDEX_PRODUCTION_OWNER_REQUIRED")
        batch_size = 1
    elif getattr(getattr(client, "_release", None), "production_images", False):
        raise IndexingError("INDEX_PROFILE_MISMATCH")
    if isinstance(execution_owner, LiveIndexExecution) and (
            execution_owner.client is not client or execution_owner.library_id != job.library_id):
        raise IndexingError("JOB_CLIENT_BINDING_MISMATCH")
    return batch_size


def _validate_index_inputs(inventory_root, inventory, batch_size, units):
    if (type(inventory_root) is not InventoryRoot or type(inventory) is not InventorySnapshot
            or inventory_root.library_id != inventory.library_id):
        raise IndexingError("INVENTORY_ROOT_OR_SNAPSHOT_INVALID")
    if type(batch_size) is not int or not 1 <= batch_size <= MAX_INDEX_WINDOWS_PER_BATCH:
        raise IndexingError("INDEX_BATCH_SIZE_INVALID")
    if not units or any(type(unit) is not VideoWindowUnit for unit in units):
        raise IndexingError("INDEX_WINDOW_UNITS_REQUIRED")


def _check_cancellation(cancellation_requested: Callable[[], bool], code: str) -> None:
    if cancellation_requested():
        raise IndexingCancelled(code)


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
) -> JobRecord:
    """Embed and persist declared source windows with revalidation and checkpoints.

    Each shared-owner request contains at most four windows and at most sixteen
    encoded frames per window (enforced by the IPC contract). A batch returns
    before another begins, allowing the Controller's round-robin scheduler to
    admit interactive search between indexing batches.
    """
    _validate_index_inputs(inventory_root, inventory, batch_size, units)
    job = _confirmed_job(job_store, job_id, execution_owner)
    if job.library_id != inventory.library_id or job.total_units != len(units):
        raise IndexingError("JOB_INVENTORY_BINDING_MISMATCH")

    batch_size = _authorized_batch_size(video_store, execution_owner, client, batch_size, job)
    ordered_fingerprints, units_by_fingerprint, stat_by_path, batch_size = _prepare_index_units(inventory, inventory_root, video_store, units, batch_size)
    if set(job_store.declared_unit_ids(job_id)) != set(units_by_fingerprint):
        raise IndexingError("JOB_DECLARED_UNITS_MISMATCH")

    references, remaining = _recover_pending_units(video_store, job_store, job_id, units_by_fingerprint, ordered_fingerprints, inventory_root, stat_by_path)

    reusable = {}
    if prior_generation is not None:
        from .personal_library_publication import reusable_windows

        reusable = reusable_windows(video_store.paths.root.parents[2], job.library_id, job_store,
                                    video_store.identity, prior_generation)
    for offset in range(0, len(remaining), batch_size):
        _check_cancellation(cancellation_requested, "INDEX_JOB_CANCELLED_AT_BATCH_BOUNDARY")
        batch = remaining[offset:offset + batch_size]
        video_payloads = _prepare_model_batch(batch, inventory_root, stat_by_path, reusable)
        _confirmed_job(job_store, job_id, execution_owner)
        vectors = _run_model_batch(client, video_payloads, reusable, batch, job_store, job_id)
        _check_cancellation(cancellation_requested, "INDEX_JOB_CANCELLED_AFTER_OWNER_RESPONSE")
        if len(vectors) != len(batch):
            raise IndexingError("SHARED_OWNER_VIDEO_RESULT_COUNT_INVALID")
        for unit, vector in zip(batch, vectors, strict=True):
            _check_cancellation(cancellation_requested, "INDEX_JOB_CANCELLED_BEFORE_WINDOW_COMMIT")
            verify_source_stat(
                inventory_root,
                unit.entry,
                expected_stat=stat_by_path.get(unit.entry.relative_path),
            )
            _confirmed_job(job_store, job_id, execution_owner)
            _commit_window(video_store, unit, vector, job_store, job_id, references)


    job = _verify_preseal_sources(job_store, job_id, units, inventory_root, stat_by_path)
    _confirmed_job(job_store, job_id, execution_owner)
    _check_cancellation(cancellation_requested, "INDEX_JOB_CANCELLED_BEFORE_FINALIZATION")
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
        current = jobs.get(job_id)
        if current.execution_id == execution_id and current.state in {"RUNNING", "CANCELLING"}:
            jobs.transition(job_id, "INTERRUPTED_UNCERTAIN")
