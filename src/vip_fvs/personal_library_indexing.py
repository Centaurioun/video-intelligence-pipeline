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

from .personal_model_ipc import MAX_VIDEO_PAYLOAD_BYTES, ReleaseIdentity
from dataclasses import dataclass
from collections.abc import Callable, Mapping, Sequence

from persistent_local_index.video_persistence import (
    VideoStore, VideoIdentity, VideoRevisionPaths,
    begin_video_finalization,
    recover_video_revision, video_revision_paths,
)
from vip_fvs.eg2_runtime import OrderedVideoWindow, ordered_video_window_fingerprint

from .personal_library_inventory import (
    InventoryEntry,
    InventoryRoot,
    InventorySnapshot,
    verify_source_revision,
    verify_source_stat,
)
from .personal_library_jobs import ExecutionObservation, ExecutionOwner, JobHeader, JobRecord, JobStore
from .personal_library_pipeline import (
    _IndexContext,
    _build_pipeline_state,
    _embed_and_commit_items,
    _run_pipelined_execution,
)
from .personal_model_client import PersonalModelExecutionClient

MAX_INDEX_WINDOWS_PER_BATCH = 4
DEFAULT_MAX_IN_FLIGHT_GROUPS = 2
DEFAULT_MAX_IN_FLIGHT_WINDOWS = 16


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


def _validate_inventory_pair(inventory_root: InventoryRoot, inventory: InventorySnapshot) -> None:
    if type(inventory_root) is not InventoryRoot or type(inventory) is not InventorySnapshot:
        raise IndexingError("INVENTORY_ROOT_OR_SNAPSHOT_INVALID")
    if inventory_root.library_id != inventory.library_id:
        raise IndexingError("INVENTORY_ROOT_OR_SNAPSHOT_INVALID")


def _validate_unit_sequence(units: Sequence[VideoWindowUnit]) -> None:
    if not units or any(type(unit) is not VideoWindowUnit for unit in units):
        raise IndexingError("INDEX_WINDOW_UNITS_REQUIRED")


def _validate_job_preconditions(
    inventory_root: InventoryRoot,
    inventory: InventorySnapshot,
    batch_size: int,
    units: Sequence[VideoWindowUnit],
) -> None:
    _validate_inventory_pair(inventory_root, inventory)
    if type(batch_size) is not int or not 1 <= batch_size <= MAX_INDEX_WINDOWS_PER_BATCH:
        raise IndexingError("INDEX_BATCH_SIZE_INVALID")
    _validate_unit_sequence(units)


def _validate_production_owner(
    video_store: VideoStore,
    execution_owner: ExecutionOwner,
    client: PersonalModelExecutionClient,
) -> None:
    from .personal_production import production_release, validate_identity

    validate_identity(video_store.identity)
    if type(execution_owner) is not LiveIndexExecution or type(client) is not PersonalModelExecutionClient:
        raise IndexingError("INDEX_PRODUCTION_OWNER_REQUIRED")
    if client._release != production_release():
        raise IndexingError("INDEX_PRODUCTION_OWNER_REQUIRED")


def _validate_live_owner_binding(
    execution_owner: ExecutionOwner,
    client: PersonalModelExecutionClient,
    library_id: str,
) -> None:
    if not isinstance(execution_owner, LiveIndexExecution):
        return
    if execution_owner.client is not client or execution_owner.library_id != library_id:
        raise IndexingError("JOB_CLIENT_BINDING_MISMATCH")


def _validate_owner_binding(
    video_store: VideoStore,
    execution_owner: ExecutionOwner,
    client: PersonalModelExecutionClient,
    library_id: str,
) -> bool:
    is_production = video_store.identity.generation["qualification_mode"] != "SYNTHETIC"
    if is_production:
        _validate_production_owner(video_store, execution_owner, client)
    elif getattr(getattr(client, "_release", None), "production_images", False):
        raise IndexingError("INDEX_PROFILE_MISMATCH")
    _validate_live_owner_binding(execution_owner, client, library_id)
    return is_production


def _validate_unit_frames(unit: VideoWindowUnit) -> None:
    from .personal_production import StagedFrame

    for frame in unit.window.frames:
        if type(frame.payload) is bytes:
            frame_bytes(frame)
            continue
        if type(frame.payload) is not StagedFrame or frame.payload.digest != frame.decoded_input_sha256:
            raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH")


def _verify_member_binding(
    binding: Mapping[str, object],
    entry: InventoryEntry,
    inventory_root: InventoryRoot,
    state: tuple[dict, dict, set[str]],
) -> None:
    inventory_by_occurrence, stat_by_path, verified_members = state
    member = inventory_by_occurrence.get(binding["occurrence_id"])
    if member is None or member.sha256 != entry.sha256:
        raise IndexingError("INDEX_WINDOW_REVISION_BINDING_MISMATCH")
    if member.source_revision_id != binding["source_revision_id"]:
        raise IndexingError("INDEX_WINDOW_REVISION_BINDING_MISMATCH")
    if member.occurrence_id not in verified_members:
        verify_source_revision(inventory_root, member)
        verified_members.add(member.occurrence_id)
    else:
        verify_source_stat(inventory_root, member, expected_stat=stat_by_path.get(member.relative_path))


def _bindings_as_dicts(bindings: Sequence[Mapping[str, object]]) -> tuple[dict, ...]:
    return tuple(dict(b) for b in bindings)


def _assert_unit_source_match(
    unit: VideoWindowUnit,
    expected: Mapping[str, object],
    inventory_by_occurrence: dict,
) -> InventoryEntry:
    entry = inventory_by_occurrence.get(unit.entry.occurrence_id)
    if entry != unit.entry or unit.window.source_sha256 != entry.sha256:
        raise IndexingError("INDEX_WINDOW_SOURCE_BINDING_MISMATCH")
    if _bindings_as_dicts(unit.occurrence_bindings) != _bindings_as_dicts(expected["occurrence_bindings"]):
        raise IndexingError("INDEX_WINDOW_SOURCE_BINDING_MISMATCH")
    return entry


def _has_primary_binding(unit: VideoWindowUnit, entry: InventoryEntry) -> bool:
    for binding in unit.occurrence_bindings:
        if binding["occurrence_id"] == entry.occurrence_id and binding["source_revision_id"] == entry.source_revision_id:
            return True
    return False


def _validate_single_unit(
    unit: VideoWindowUnit,
    inventory_root: InventoryRoot,
    expected_by_fp: dict,
    state: tuple[dict, dict, set[str]],
) -> str:
    _validate_unit_frames(unit)
    fingerprint = unit.fingerprint
    if fingerprint not in expected_by_fp:
        raise IndexingError("INDEX_WINDOW_IDENTITY_INVALID")
    entry = _assert_unit_source_match(unit, expected_by_fp[fingerprint], state[0])
    if not _has_primary_binding(unit, entry):
        raise IndexingError("INDEX_WINDOW_REVISION_BINDING_MISMATCH")
    for binding in unit.occurrence_bindings:
        _verify_member_binding(binding, entry, inventory_root, state)
    return fingerprint


def _collect_validated_units(
    units: Sequence[VideoWindowUnit],
    inventory_root: InventoryRoot,
    expected_by_fp: dict,
    state: tuple[dict, dict, set[str]],
) -> dict[str, VideoWindowUnit]:
    units_by_fp: dict[str, VideoWindowUnit] = {}
    for unit in units:
        fingerprint = _validate_single_unit(unit, inventory_root, expected_by_fp, state)
        if fingerprint in units_by_fp:
            raise IndexingError("INDEX_WINDOW_IDENTITY_INVALID")
        units_by_fp[fingerprint] = unit
    return units_by_fp


def _validate_and_index_units(
    units: Sequence[VideoWindowUnit],
    inventory_root: InventoryRoot,
    inventory: InventorySnapshot,
    video_store: VideoStore,
) -> tuple[dict[str, VideoWindowUnit], tuple[str, ...]]:
    inventory_by_occurrence = {entry.occurrence_id: entry for entry in inventory.entries}
    state = (inventory_by_occurrence, getattr(inventory, "_stat_by_path", {}), set())
    expected_by_fp = {item["window_fingerprint"]: item for item in video_store.identity.expected_coverage}
    units_by_fp = _collect_validated_units(units, inventory_root, expected_by_fp, state)
    ordered_fps = tuple(expected_by_fp)
    if set(units_by_fp) != set(ordered_fps):
        raise IndexingError("INDEX_WINDOW_COVERAGE_MISMATCH")
    return units_by_fp, ordered_fps


def _reconcile_one_unit(
    ctx: _IndexContext,
    unit: VideoWindowUnit,
    fingerprint: str,
    completed_set: set[str],
) -> bool:
    verify_source_stat(
        ctx.inventory_root,
        unit.entry,
        expected_stat=ctx.stat_by_path.get(unit.entry.relative_path),
    )
    if fingerprint in ctx.committed and fingerprint not in completed_set:
        ctx.job_store.checkpoint_unit(ctx.job_id, fingerprint, artifact_ref=ctx.references[fingerprint])
        return False
    return fingerprint not in ctx.committed


def _reconcile_remaining_units(
    ctx: _IndexContext,
    units_by_fp: dict[str, VideoWindowUnit],
    ordered_fps: tuple[str, ...],
    completed_unit_ids: Sequence[str],
) -> list[VideoWindowUnit]:
    completed_set = set(completed_unit_ids)
    return [
        units_by_fp[fp]
        for fp in ordered_fps
        if _reconcile_one_unit(ctx, units_by_fp[fp], fp, completed_set)
    ]


def _verify_preseal_sources(ctx: _IndexContext, units: Sequence[VideoWindowUnit]) -> None:
    preseal_verified: set[str] = set()
    for unit in units:
        if unit.entry.occurrence_id not in preseal_verified:
            verify_source_revision(ctx.inventory_root, unit.entry)
            preseal_verified.add(unit.entry.occurrence_id)
        else:
            verify_source_stat(
                ctx.inventory_root,
                unit.entry,
                expected_stat=ctx.stat_by_path.get(unit.entry.relative_path),
            )


def _load_reusable_windows(
    video_store: VideoStore,
    job: JobRecord,
    job_store: JobStore,
    prior_generation: str | None,
) -> dict:
    if prior_generation is None:
        return {}
    from .personal_library_publication import reusable_windows

    return reusable_windows(
        video_store.paths.root.parents[2], job.library_id, job_store, video_store.identity, prior_generation,
    )


def _assert_checkpoints_valid(
    job: JobRecord,
    committed: set[str],
    units_by_fp: dict[str, VideoWindowUnit],
    ref_check: tuple[dict[str, str], dict[str, str]],
) -> None:
    completed = set(job.completed_unit_ids)
    if not completed.issubset(committed) or not completed.issubset(units_by_fp):
        raise IndexingError("JOB_CHECKPOINT_WITHOUT_COMMITTED_WINDOW")
    references, checkpoint_refs = ref_check
    if any(references.get(key) != value for key, value in checkpoint_refs.items()):
        raise IndexingError("JOB_CHECKPOINT_REVISION_MISMATCH")


def _recover_job_state(
    video_store: VideoStore,
    job_store: JobStore,
    job_id: str,
    units_by_fp: dict[str, VideoWindowUnit],
) -> tuple[JobRecord, set[str], dict[str, str]]:
    if set(job_store.declared_unit_ids(job_id)) != set(units_by_fp):
        raise IndexingError("JOB_DECLARED_UNITS_MISMATCH")
    recover_video_revision(video_store)
    connection = video_store.require_writer()
    committed = {row[0] for row in connection.execute("SELECT window_fingerprint FROM video_windows")}
    job = job_store.get(job_id)
    references = _references(video_store.identity)
    _assert_checkpoints_valid(job, committed, units_by_fp, (references, job_store.checkpoint_refs(job_id)))
    return job, committed, references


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
    _validate_job_preconditions(inventory_root, inventory, batch_size, units)
    job_header = _confirmed_job(job_store, job_id, execution_owner)
    if job_header.library_id != inventory.library_id or job_header.total_units != len(units):
        raise IndexingError("JOB_INVENTORY_BINDING_MISMATCH")
    is_production = _validate_owner_binding(video_store, execution_owner, client, job_header.library_id)
    units_by_fp, ordered_fps = _validate_and_index_units(units, inventory_root, inventory, video_store)
    job, committed, references = _recover_job_state(video_store, job_store, job_id, units_by_fp)
    if diagnostics is not None:
        diagnostics.setdefault("mps_budget_retries", 0)
        diagnostics.setdefault("batches_submitted", 0)
    ctx = _IndexContext(
        inventory_root=inventory_root,
        inventory=inventory,
        job_store=job_store,
        job_id=job_id,
        execution_owner=execution_owner,
        video_store=video_store,
        client=client,
        stat_by_path=getattr(inventory, "_stat_by_path", {}),
        references=references,
        committed=committed,
        reusable=_load_reusable_windows(video_store, job, job_store, prior_generation),
        cancellation_requested=cancellation_requested,
        diagnostics=diagnostics,
        max_decoded_batch_bytes=(4 << 20) if is_production else MAX_VIDEO_PAYLOAD_BYTES,
        effective_batch_size=batch_size,
    )
    remaining = _reconcile_remaining_units(ctx, units_by_fp, ordered_fps, job.completed_unit_ids)
    if frame_cache is not None and remaining:
        state = _build_pipeline_state(frame_cache, decode_fn, max_in_flight_groups, max_in_flight_windows)
        _run_pipelined_execution(ctx, remaining, state)
    else:
        _embed_and_commit_items(ctx, [(u, None) for u in remaining])
    job = job_store.get(job_id)
    if job.completed_units != job.total_units:
        raise IndexingError("INDEX_JOB_CHECKPOINTS_INCOMPLETE")
    _verify_preseal_sources(ctx, units)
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
