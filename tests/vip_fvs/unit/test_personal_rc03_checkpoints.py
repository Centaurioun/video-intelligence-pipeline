"""Unit tests for RC03 O(1) checkpoint queries and cancel/resume durability."""
from __future__ import annotations

from dataclasses import replace
import hashlib
from pathlib import Path
import tempfile
from types import SimpleNamespace

import pytest

from persistent_local_index.video_persistence import (
    build_video_identity,
    open_video_revision,
    resume_video_finalization,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs import personal_production as prod
from vip_fvs.eg2_runtime import OrderedVideoFrame, ordered_video_window_fingerprint
from vip_fvs.personal_library_indexing import (
    IndexingCancelled,
    VideoWindowUnit,
    execute_video_index_job,
    finish_video_index_job,
    live_index_execution,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import ExecutionObservation, JobError, JobHeader, JobStore
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_production import prepare_library, production_release
from personal_library_examples import _generated_video_spec

from _rc03_test_helpers import ProductionStubGuardian, make_synthetic_decoder


class _ScaleOwner:
    def inspect(self, jid, eid):
        return ExecutionObservation(True, jid, eid, running=True)

    def embed_videos(self, videos, *, timeout):
        return [[0.6, 0.8] for _ in videos]


def _make_synthetic_unit_and_cov(template: tuple, idx: int):
    entry, spec, base_window, bindings = template
    payload = f"frame-{idx}".encode()
    digest = hashlib.sha256(payload).hexdigest()
    frame = OrderedVideoFrame(f"f-{idx}", idx * 1000, digest, payload)
    window = replace(base_window, start_pts=idx * 1000, end_pts_exclusive=(idx + 1) * 1000, frames=(frame,))
    unit_fp = ordered_video_window_fingerprint(window)
    win_bindings = tuple(
        {
            **dict(b),
            "temporal_binding_sha256": temporal_binding_sha256(
                window_fingerprint=unit_fp, occurrence_id=b["occurrence_id"],
                source_revision_id=b["source_revision_id"], source_sha256=window.source_sha256,
                authorization_ref=b["authorization_ref"], stream_index=window.stream_index,
                start_pts=window.start_pts, end_pts_exclusive=window.end_pts_exclusive,
                timebase_num=window.timebase_num, timebase_den=window.timebase_den,
            ),
        }
        for b in bindings
    )
    unit = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=win_bindings)
    cov = dict(spec.expected_coverage[0])
    cov.update(
        expected_ordinal=idx, window_fingerprint=unit_fp,
        start_pts=window.start_pts, end_pts_exclusive=window.end_pts_exclusive,
        occurrence_bindings=list(win_bindings),
    )
    return unit, cov


def _build_synthetic_dataset(tmp_path: Path, count: int):
    lib_id = "lib_" + f"{count:032x}"
    source_root = tmp_path / f"src_{count}"
    source_root.mkdir()
    (source_root / "clip.mp4").write_bytes(f"clip-{count}".encode())
    root = InventoryRoot.create(source_root, lib_id)
    inventory = scan_inventory(root)
    entry = inventory.entries[0]
    spec, base_window, bindings = _generated_video_spec(entry, b"frame-0")
    template = (entry, spec, base_window, bindings)
    pairs = [_make_synthetic_unit_and_cov(template, i) for i in range(count)]
    units = tuple(u for u, _ in pairs)
    spec = replace(spec, expected_coverage=tuple(c for _, c in pairs))
    return lib_id, root, inventory, spec, units


def _run_synthetic_w_windows(tmp_path: Path, count: int) -> tuple[int, int]:
    lib_id, root, inventory, spec, units = _build_synthetic_dataset(tmp_path, count)
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path / f"idx_{count}", identity.video_generation_id, identity.video_revision_id)
    jobs = JobStore(tmp_path / f"jobs_{count}.sqlite3")
    job = jobs.create_job(lib_id, unit_ids=tuple(u.fingerprint for u in units))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-scale")
    counts = {"full_scans": 0, "total_selects": 0}

    def trace(sql: str) -> None:
        if "job_checkpoints" not in sql:
            return
        if sql.lstrip().upper().startswith("SELECT"):
            counts["total_selects"] += 1
        if "ORDER BY unit_id" in sql:
            counts["full_scans"] += 1

    jobs._db.set_trace_callback(trace)
    try:
        with open_video_revision(paths, identity, create=True) as store:
            result = execute_video_index_job(
                inventory_root=root, inventory=inventory, job_store=jobs,
                job_id=job.job_id, execution_owner=_ScaleOwner(), video_store=store,
                units=units, client=_ScaleOwner(), batch_size=4,
            )
            assert result.completed_units == count
    finally:
        jobs._db.set_trace_callback(None)
        jobs.close()
    return counts["full_scans"], counts["total_selects"]


def test_checkpoint_queries_scale_linearly_from_50_to_500_windows(tmp_path):
    scans_50, total_50 = _run_synthetic_w_windows(tmp_path, 50)
    scans_500, total_500 = _run_synthetic_w_windows(tmp_path, 500)
    assert scans_50 == 2
    assert scans_500 == 2
    assert total_500 / total_50 < 12.0


def test_job_store_get_header_and_checkpoint_unit_o1_contracts(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "5" * 32, unit_ids=("u1", "u2"))
    store.transition(job.job_id, "RUNNING", execution_id="exec-o1")
    queries: list[str] = []
    store._db.set_trace_callback(queries.append)
    try:
        header = store.get_header(job.job_id)
        assert header == JobHeader(job.job_id, job.library_id, "RUNNING", 2, "exec-o1", None)
        assert not any("job_checkpoints" in q for q in queries)

        queries.clear()
        store.checkpoint_unit(job.job_id, "u1", artifact_ref="ref-1")
        assert not any("ORDER BY unit_id" in q for q in queries)
        store.checkpoint_unit(job.job_id, "u1", artifact_ref="ref-1")
        with pytest.raises(JobError, match="JOB_CHECKPOINT_CONFLICT"):
            store.checkpoint_unit(job.job_id, "u1", artifact_ref="ref-other")
        with pytest.raises(JobError, match="JOB_CHECKPOINT_UNDECLARED_UNIT"):
            store.checkpoint_unit(job.job_id, "u999", artifact_ref="ref-999")
    finally:
        store._db.set_trace_callback(None)
        store.close()


def _run_cancelled_first_batch(ctx: dict, job_id: str, sock: Path, cancel_fn) -> None:
    with live_index_execution(ctx["jobs"], job_id, sock, ctx["release"]) as live:
        with open_video_revision(ctx["paths"], ctx["identity"], create=True) as store:
            with pytest.raises(IndexingCancelled, match="BATCH_BOUNDARY"):
                execute_video_index_job(
                    inventory_root=ctx["root"], inventory=ctx["inventory"], job_store=ctx["jobs"],
                    job_id=job_id, execution_owner=live, video_store=store,
                    units=ctx["units"], client=live.client, batch_size=2,
                    cancellation_requested=cancel_fn,
                )
            committed = store.require_writer().execute("SELECT count(*) FROM video_windows").fetchone()[0]
            assert committed == 2


def _reconcile_and_resume(ctx: dict, job_id: str, sock: Path) -> None:
    jobs, root, units = ctx["jobs"], ctx["root"], ctx["units"]
    jobs.reconcile_interrupted(
        job_id,
        SimpleNamespace(
            inspect=lambda jid, eid: ExecutionObservation(
                True, jid, eid, running=False, controller_lifetime="ctrl-1"
            )
        ),
        library_id=root.library_id,
        execution_id=jobs.get_header(job_id).execution_id,
        controller_lifetime="ctrl-1",
        lock_free_confirmed=True,
    )
    job2 = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in units))
    with live_index_execution(jobs, job2.job_id, sock, ctx["release"]) as live2:
        with open_video_revision(ctx["paths"], ctx["identity"], create=False) as store:
            execute_video_index_job(
                inventory_root=root, inventory=ctx["inventory"], job_store=jobs,
                job_id=job2.job_id, execution_owner=live2, video_store=store,
                units=units, client=live2.client, batch_size=2,
            )
        finish_video_index_job(ctx["paths"], ctx["identity"], root, ctx["inventory"], jobs, job2.job_id, live2)


def test_cancel_and_resume_preserves_committed_windows_and_manifest(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    for i in range(4):
        (source / f"clip_{i}.mp4").write_bytes(f"cancel-clip-{i}".encode())
    root = InventoryRoot.create(source, "lib_" + "8" * 32)
    inventory = scan_inventory(root)
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)
    monkeypatch.setattr(prod, "decode_windows", make_synthetic_decoder(green=40, blue=60))
    spec, units = prepare_library(root, inventory, stage)
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path / "index", identity.video_generation_id, identity.video_revision_id)
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in units))
    ctx = dict(root=root, inventory=inventory, jobs=jobs, paths=paths,
               identity=identity, units=units, release=production_release())
    guardian = ProductionStubGuardian()
    checks = {"count": 0}

    def cancel_after_first_batch() -> bool:
        checks["count"] += 1
        return checks["count"] >= 5

    try:
        with tempfile.TemporaryDirectory(dir="/tmp") as td:
            sock = Path(td) / "owner"
            controller = PersonalModelController(sock, guardian, ctx["release"])
            try:
                _run_cancelled_first_batch(ctx, job.job_id, sock, cancel_after_first_batch)
                assert len(list(stage.iterdir())) == 2
                assert jobs.get(job.job_id).completed_units == 2
                guardian.batch_sizes.clear()
                _reconcile_and_resume(ctx, job.job_id, sock)
                assert resume_video_finalization(paths, identity)["coverage_state"] == "COMPLETE"
                assert guardian.batch_sizes == [2]
                assert list(stage.iterdir()) == []
            finally:
                controller.close()
    finally:
        jobs.close()
