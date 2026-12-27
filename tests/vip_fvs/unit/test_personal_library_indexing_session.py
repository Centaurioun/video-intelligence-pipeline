"""Unit tests for buffered VideoBuildSession cancellation and crash recovery in personal library indexing."""
from __future__ import annotations

from dataclasses import replace
import hashlib

import pytest

from persistent_local_index.video_persistence import (
    VideoBuildSession,
    build_video_identity,
    open_video_revision,
    resume_video_finalization,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs import personal_library_indexing as indexing
from vip_fvs.eg2_runtime import OrderedVideoFrame
from vip_fvs.personal_library_indexing import (
    IndexingCancelled,
    VideoWindowUnit,
    execute_video_index_job,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import ExecutionObservation, JobStore
from test_personal_library_indexing import _generated_video_spec


class _StubOwner:
    def inspect(self, job_id, execution_id):
        return ExecutionObservation(True, job_id, execution_id, running=True)

    def embed_videos(self, videos, *, timeout):
        return [[0.6, 0.8] for _ in videos]


def _build_window_unit(base_fixture, idx: int):
    entry, spec, base_window, bindings = base_fixture
    payload = f"frame-{idx}".encode()
    frame = OrderedVideoFrame(
        frame_id=f"f-{idx}",
        pts=idx * 1000,
        decoded_input_sha256=hashlib.sha256(payload).hexdigest(),
        payload=payload,
    )
    window = replace(base_window, start_pts=idx * 1000, end_pts_exclusive=(idx + 1) * 1000, frames=(frame,))
    unit_fp = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=bindings).fingerprint
    win_bindings = tuple(
        {
            **dict(b),
            "temporal_binding_sha256": temporal_binding_sha256(
                window_fingerprint=unit_fp,
                occurrence_id=b["occurrence_id"],
                source_revision_id=b["source_revision_id"],
                source_sha256=window.source_sha256,
                authorization_ref=b["authorization_ref"],
                stream_index=window.stream_index,
                start_pts=window.start_pts,
                end_pts_exclusive=window.end_pts_exclusive,
                timebase_num=window.timebase_num,
                timebase_den=window.timebase_den,
            ),
        }
        for b in bindings
    )
    unit = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=win_bindings)
    cov = {
        **dict(spec.expected_coverage[0]),
        "expected_ordinal": idx,
        "window_fingerprint": unit.fingerprint,
        "start_pts": window.start_pts,
        "end_pts_exclusive": window.end_pts_exclusive,
        "occurrence_bindings": list(win_bindings),
    }
    return unit, cov


def _multi_window_indexing_setup(tmp_path, library_id: str, window_count: int):
    source_root = tmp_path / "library"
    source_root.mkdir()
    (source_root / "clip.mp4").write_bytes(b"multi-window source fixture")
    inventory_root = InventoryRoot.create(source_root, library_id)
    inventory = scan_inventory(inventory_root)
    entry = inventory.entries[0]
    spec, base_window, bindings = _generated_video_spec(entry, b"frame-0")
    base_fixture = (entry, spec, base_window, bindings)
    built = [_build_window_unit(base_fixture, idx) for idx in range(window_count)]
    units, expected_coverage = zip(*built, strict=True)
    identity = build_video_identity(replace(spec, expected_coverage=tuple(expected_coverage)))
    revision_paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id
    )
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(library_id, unit_ids=tuple(u.fingerprint for u in units))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-segment")
    return inventory_root, inventory, jobs, job, identity, revision_paths, tuple(units)


def _make_crash_hook(fault_point: str, target_flush: int):
    flushes = 0

    def crash_on_segment(stage: str) -> None:
        nonlocal flushes
        if stage == "vector_fsynced":
            flushes += 1
        if stage == fault_point and flushes == target_flush:
            raise RuntimeError(f"CRASH_{fault_point}")

    return crash_on_segment


def test_mid_segment_cancellation_discards_buffered_windows_and_resumes_cleanly(tmp_path, monkeypatch):
    inventory_root, inventory, jobs, job, identity, revision_paths, units = _multi_window_indexing_setup(
        tmp_path, "lib_" + "e" * 32, 5
    )
    monkeypatch.setattr(
        indexing, "VideoBuildSession", lambda store: VideoBuildSession(store, max_windows=2)
    )
    embed_calls = 0

    class CancellingOwner(_StubOwner):
        def embed_videos(self, videos, *, timeout):
            nonlocal embed_calls
            embed_calls += 1
            return super().embed_videos(videos, timeout=timeout)

    owner = CancellingOwner()
    try:
        with open_video_revision(revision_paths, identity, create=True) as store:
            with pytest.raises(IndexingCancelled):
                execute_video_index_job(
                    inventory_root=inventory_root,
                    inventory=inventory,
                    job_store=jobs,
                    job_id=job.job_id,
                    execution_owner=owner,
                    video_store=store,
                    units=units,
                    client=owner,
                    batch_size=1,
                    cancellation_requested=lambda: embed_calls >= 4,
                )
            committed = {
                row[0]
                for row in store.require_writer().execute("SELECT window_fingerprint FROM video_windows")
            }
            assert committed == {units[0].fingerprint, units[1].fingerprint}
            assert set(jobs.get(job.job_id).completed_unit_ids) == committed
        with open_video_revision(revision_paths, identity, create=False) as store:
            result = execute_video_index_job(
                inventory_root=inventory_root,
                inventory=inventory,
                job_store=jobs,
                job_id=job.job_id,
                execution_owner=_StubOwner(),
                video_store=store,
                units=units,
                client=_StubOwner(),
                batch_size=1,
            )
            assert result.completed_units == 5
        seal = resume_video_finalization(revision_paths, identity)
        assert seal["committed_window_count"] == 5
    finally:
        jobs.close()


@pytest.mark.parametrize("fault_point", ["vector_fsynced", "sqlite_committed"])
def test_mid_segment_crash_prevents_orphan_job_checkpoints_and_resumes(tmp_path, monkeypatch, fault_point):
    inventory_root, inventory, jobs, job, identity, revision_paths, units = _multi_window_indexing_setup(
        tmp_path, "lib_" + "f" * 32, 4
    )
    monkeypatch.setattr(
        indexing, "VideoBuildSession", lambda store: VideoBuildSession(store, max_windows=2)
    )
    try:
        with open_video_revision(revision_paths, identity, create=True) as store:
            store.fault_hook = _make_crash_hook(fault_point, target_flush=2)
            with pytest.raises(RuntimeError, match=f"CRASH_{fault_point}"):
                execute_video_index_job(
                    inventory_root=inventory_root,
                    inventory=inventory,
                    job_store=jobs,
                    job_id=job.job_id,
                    execution_owner=_StubOwner(),
                    video_store=store,
                    units=units,
                    client=_StubOwner(),
                    batch_size=1,
                )
        assert set(jobs.get(job.job_id).completed_unit_ids) == {
            units[0].fingerprint,
            units[1].fingerprint,
        }
        with open_video_revision(revision_paths, identity, create=False) as store:
            result = execute_video_index_job(
                inventory_root=inventory_root,
                inventory=inventory,
                job_store=jobs,
                job_id=job.job_id,
                execution_owner=_StubOwner(),
                video_store=store,
                units=units,
                client=_StubOwner(),
                batch_size=1,
            )
            assert result.completed_units == 4
        seal = resume_video_finalization(revision_paths, identity)
        assert seal["committed_window_count"] == 4
    finally:
        jobs.close()
