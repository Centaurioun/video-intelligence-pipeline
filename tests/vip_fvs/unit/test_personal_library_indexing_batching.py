from __future__ import annotations

from dataclasses import replace
import hashlib

from persistent_local_index.video_persistence import (
    build_video_identity,
    open_video_revision,
    temporal_binding_sha256,
    video_revision_paths,
)
from personal_library_examples import _generated_video_spec
from vip_fvs import personal_library_indexing as indexing
from vip_fvs.eg2_runtime import OrderedVideoFrame, ordered_video_window_fingerprint
from vip_fvs.personal_library_indexing import VideoWindowUnit, execute_video_index_job
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import ExecutionObservation, JobStore


class _BatchOwner:
    def inspect(self, job_id, execution_id):
        return ExecutionObservation(True, job_id, execution_id, running=True)

    def embed_videos(self, videos, *, timeout):
        return [[0.6, 0.8] for _ in videos]


def _make_batching_inventory(tmp_path, library_id: str):
    source_root = tmp_path / "library"
    source_root.mkdir()
    (source_root / "clip.mp4").write_bytes(b"generated source fixture for batched commit")
    inventory_root = InventoryRoot.create(source_root, library_id)
    inventory = scan_inventory(inventory_root)
    return inventory_root, inventory, inventory.entries[0]


def _build_window_unit(entry, base_window, base_bindings, ordinal: int):
    payload = f"generated frame {ordinal}".encode()
    digest = hashlib.sha256(payload).hexdigest()
    frame = OrderedVideoFrame(f"f{ordinal}", ordinal * 10, digest, payload)
    window = replace(
        base_window,
        start_pts=ordinal * 10,
        end_pts_exclusive=(ordinal + 1) * 10,
        frames=(frame,),
    )
    fp = ordered_video_window_fingerprint(window)
    win_bindings = tuple(
        {
            **dict(binding),
            "temporal_binding_sha256": temporal_binding_sha256(
                window_fingerprint=fp,
                occurrence_id=binding["occurrence_id"],
                source_revision_id=binding["source_revision_id"],
                source_sha256=window.source_sha256,
                authorization_ref=binding["authorization_ref"],
                stream_index=window.stream_index,
                start_pts=window.start_pts,
                end_pts_exclusive=window.end_pts_exclusive,
                timebase_num=window.timebase_num,
                timebase_den=window.timebase_den,
            ),
        }
        for binding in base_bindings
    )
    return VideoWindowUnit(entry=entry, window=window, occurrence_bindings=win_bindings), fp


def _build_batching_identity_and_units(entry, count: int):
    spec, base_window, base_bindings = _generated_video_spec(entry, b"generated frame 0")
    base_cov = dict(spec.expected_coverage[0])
    units = []
    expected_coverage = []
    for ordinal in range(count):
        unit, fp = _build_window_unit(entry, base_window, base_bindings, ordinal)
        units.append(unit)
        expected_coverage.append({
            **base_cov,
            "expected_ordinal": ordinal,
            "window_fingerprint": fp,
            "start_pts": unit.window.start_pts,
            "end_pts_exclusive": unit.window.end_pts_exclusive,
            "occurrence_bindings": list(unit.occurrence_bindings),
        })
    full_spec = replace(spec, expected_coverage=tuple(expected_coverage))
    return build_video_identity(full_spec), tuple(units)


def _install_event_recorders(monkeypatch, jobs: JobStore, events: list[tuple[str, int]]) -> None:
    real_append_batch = indexing.append_video_windows
    real_checkpoint = jobs.checkpoint

    def tracked_append_batch(store, batch_items):
        batch_tuple = tuple(batch_items)
        events.append(("commit", len(batch_tuple)))
        return real_append_batch(store, batch_tuple)

    def tracked_checkpoint(jid, unit_id, *, artifact_ref):
        events.append(("checkpoint", 1))
        return real_checkpoint(jid, unit_id, artifact_ref=artifact_ref)

    monkeypatch.setattr(indexing, "append_video_windows", tracked_append_batch)
    monkeypatch.setattr(jobs, "checkpoint", tracked_checkpoint)


def test_execute_video_index_job_commits_batches_and_checkpoints_after_durable_commit(
    tmp_path, monkeypatch
):
    library_id = "lib_" + "f" * 32
    inventory_root, inventory, entry = _make_batching_inventory(tmp_path, library_id)
    identity, units = _build_batching_identity_and_units(entry, count=3)
    revision_paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id
    )
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(library_id, unit_ids=tuple(unit.fingerprint for unit in units))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-batch-commit")

    events: list[tuple[str, int]] = []
    _install_event_recorders(monkeypatch, jobs, events)
    owner = _BatchOwner()

    try:
        with open_video_revision(revision_paths, identity, create=True) as store:
            execute_video_index_job(
                inventory_root=inventory_root,
                inventory=inventory,
                job_store=jobs,
                job_id=job.job_id,
                execution_owner=owner,
                video_store=store,
                units=units,
                client=owner,
                batch_size=2,
            )
    finally:
        completed = jobs.get(job.job_id).completed_unit_ids
        jobs.close()

    assert completed == tuple(sorted(unit.fingerprint for unit in units))
    assert events == [
        ("commit", 2),
        ("checkpoint", 1),
        ("checkpoint", 1),
        ("commit", 1),
        ("checkpoint", 1),
    ]
