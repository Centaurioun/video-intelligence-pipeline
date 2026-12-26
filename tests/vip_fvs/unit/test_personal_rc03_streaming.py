"""Unit tests for RC03 reuse-first preparation and per-source bounded staging."""
from __future__ import annotations

from dataclasses import replace
import hashlib
from pathlib import Path
import uuid

import pytest

from persistent_local_index.video_persistence import (
    build_video_identity,
    open_video_revision,
    video_revision_paths,
)
from vip_fvs import personal_library_inventory as inv_mod
from vip_fvs import personal_production as prod
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
from vip_fvs.personal_library_indexing import (
    IndexingError,
    VideoWindowUnit,
    execute_video_index_job,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import ExecutionObservation, JobStore
from vip_fvs.personal_library_publication import load_reusable_source_windows
from vip_fvs.personal_production import ReusedFrame, StagedFrame, prepare_library
from personal_library_examples import _generated_video_spec

from _rc03_test_helpers import (
    JobEnv,
    JobRunOptions,
    ProductionStubGuardian,
    bind_ffmpeg,
    make_mp4,
    make_png,
    run_production_job,
)


def _install_decode_and_verify_spies(monkeypatch) -> tuple[list[str], list[str]]:
    decoded_paths: list[str] = []
    verified_paths: list[str] = []
    real_decode = prod.decode_windows
    real_verify = inv_mod.verify_source_revision

    def spy_decode(r, entry, st, cancelled=lambda: False):
        decoded_paths.append(entry.relative_path)
        return real_decode(r, entry, st, cancelled)

    def spy_verify(r, entry):
        verified_paths.append(entry.relative_path)
        return real_verify(r, entry)

    monkeypatch.setattr(prod, "decode_windows", spy_decode)
    monkeypatch.setattr(inv_mod, "verify_source_revision", spy_verify)
    return decoded_paths, verified_paths


def test_reuse_first_preparation_skips_decode_and_matches_fresh_manifest(tmp_path, monkeypatch):
    bind_ffmpeg(monkeypatch)
    source = tmp_path / "source"
    source.mkdir()
    make_mp4(source / "a.mp4", duration=3, color="red")
    root = InventoryRoot.create(source, "lib_" + "1" * 32)
    index = tmp_path / "index"
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    stage1, stage2, stage_cold = tmp_path / "s1", tmp_path / "s2", tmp_path / "sc"
    for d in (stage1, stage2, stage_cold):
        d.mkdir(mode=0o700)
    try:
        inv1 = scan_inventory(root)
        spec_units1 = prepare_library(root, inv1, stage1)
        g1, _id1, _ = run_production_job(
            JobEnv(index, root, inv1, jobs), spec_units1, ProductionStubGuardian()
        )

        make_mp4(source / "b.mp4", duration=3, color="green")
        inv2 = scan_inventory(root)
        prior_sources = load_reusable_source_windows(index, root.library_id, jobs, g1.sha256)
        assert inv1.entries[0].sha256 in prior_sources

        decoded_paths, verified_paths = _install_decode_and_verify_spies(monkeypatch)
        prep_metrics: dict[str, int] = {}
        spec2_reused, units2_reused = prepare_library(
            root, inv2, stage2, prior_source_windows=prior_sources, metrics=prep_metrics,
        )
        assert decoded_paths == ["b.mp4"]
        assert "a.mp4" in verified_paths
        assert prep_metrics["reused_windows"] >= 1
        assert prep_metrics["fresh_windows"] >= 1

        spec2_cold, _ = prepare_library(root, inv2, stage_cold)
        assert spec2_reused == spec2_cold
        fixed_rev = str(uuid.uuid4())
        assert build_video_identity(replace(spec2_reused, revision_id=fixed_rev)).immutable_manifest_sha256 == (
            build_video_identity(replace(spec2_cold, revision_id=fixed_rev)).immutable_manifest_sha256
        )

        guardian2 = ProductionStubGuardian()
        exec_metrics: dict[str, int] = {}
        run_production_job(
            JobEnv(index, root, inv2, jobs), (spec2_reused, units2_reused), guardian2,
            JobRunOptions(prior=g1.sha256, metrics=exec_metrics),
        )
        assert sum(guardian2.batch_sizes) == prep_metrics["fresh_windows"]
        assert exec_metrics["reused_windows"] == prep_metrics["reused_windows"]
        assert exec_metrics["fresh_windows"] == prep_metrics["fresh_windows"]
        assert list(stage2.iterdir()) == []
    finally:
        jobs.close()


class _SimpleOwner:
    def inspect(self, jid, eid):
        return ExecutionObservation(True, jid, eid, running=True)

    def embed_videos(self, videos, *, timeout):
        return [[1.0, 0.0] for _ in videos]


def test_reused_frame_without_prior_generation_fails_closed(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "clip.mp4").write_bytes(b"synthetic clip")
    root = InventoryRoot.create(source, "lib_" + "2" * 32)
    inventory = scan_inventory(root)
    entry = inventory.entries[0]
    spec, window, bindings = _generated_video_spec(entry, b"frame")
    reused_window = replace(
        window,
        frames=(replace(window.frames[0], payload=ReusedFrame(window.frames[0].decoded_input_sha256)),),
    )
    unit = VideoWindowUnit(entry, reused_window, bindings)
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path / "index", identity.video_generation_id, identity.video_revision_id)
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(root.library_id, unit_ids=(unit.fingerprint,))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-1")
    try:
        with open_video_revision(paths, identity, create=True) as store:
            with pytest.raises(IndexingError, match="INDEX_FRAME_DIGEST_MISMATCH"):
                execute_video_index_job(
                    inventory_root=root, inventory=inventory, job_store=jobs,
                    job_id=job.job_id, execution_owner=_SimpleOwner(), video_store=store,
                    units=(unit,), client=_SimpleOwner(), prior_generation=None,
                )
    finally:
        jobs.close()


def _dir_tree_bytes(root: Path) -> int:
    return sum(p.stat().st_size for p in root.rglob("*") if p.is_file())


def test_per_source_staging_over_1gib_cumulative_without_staging_exhausted(tmp_path, monkeypatch):
    """3 sources each staging 400 MiB (1.2 GiB cumulative > 1 GiB) stay under 1 GiB peak."""
    source = tmp_path / "source"
    source.mkdir()
    for i in range(3):
        (source / f"clip_{i}.mp4").write_bytes(f"video-source-{i}".encode())
    root = InventoryRoot.create(source, "lib_" + "3" * 32)
    inventory = scan_inventory(root)
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)

    chunk_bytes = 400 * 1024 * 1024
    tracker = {"peak": 0, "cumulative": 0}

    def fake_decode_windows(_r, entry, target_stage: Path, cancelled=lambda: False):
        assert prod.sample_budget(target_stage) == 512
        digest = hashlib.sha256(entry.relative_path.encode()).hexdigest()
        frame_path = target_stage / digest
        with frame_path.open("wb") as handle:
            handle.truncate(chunk_bytes)
        tracker["cumulative"] += chunk_bytes
        tracker["peak"] = max(tracker["peak"], _dir_tree_bytes(stage))
        frame = OrderedVideoFrame(f"0-{entry.relative_path}", 0, digest, StagedFrame(frame_path, digest))
        return (
            OrderedVideoWindow(
                entry.sha256, 0, 0, 2000, 1, 1000,
                prod.CONSTRUCTION, prod.SAMPLING, 1, (frame,),
            ),
        )

    monkeypatch.setattr(prod, "decode_windows", fake_decode_windows)
    spec, units = prepare_library(root, inventory, stage)
    assert len(units) == 3
    assert len(spec.expected_coverage) == 3
    assert tracker["cumulative"] == 3 * chunk_bytes > (1 << 30)
    assert tracker["peak"] <= (1 << 30)
    assert any(u.window.frames[0].payload.deferred for u in units)


def _make_budget_decoder(png_by_sha: dict[str, bytes], stage: Path, peak: dict[str, int]):
    def fake_decode(_r, entry, target_stage: Path, cancelled=lambda: False):
        raw = png_by_sha[entry.sha256]
        digest = hashlib.sha256(raw).hexdigest()
        frame_path = target_stage / digest
        if not frame_path.exists():
            frame_path.write_bytes(raw)
        peak["bytes"] = max(peak["bytes"], _dir_tree_bytes(stage))
        frame = OrderedVideoFrame("0-0", 0, digest, StagedFrame(frame_path, digest))
        return (
            OrderedVideoWindow(
                entry.sha256, 0, 0, 2000, 1, 1000,
                prod.CONSTRUCTION, prod.SAMPLING, 1, (frame,),
            ),
        )

    return fake_decode


def test_deferred_restaging_and_post_commit_cleanup_end_to_end(tmp_path, monkeypatch):
    """Cumulative real PNGs exceeding staging_budget_bytes restage on demand and unlink after commit."""
    source = tmp_path / "source"
    source.mkdir()
    for i in range(4):
        (source / f"clip_{i}.mp4").write_bytes(f"clip-bytes-{i}".encode())
    root = InventoryRoot.create(source, "lib_" + "4" * 32)
    inventory = scan_inventory(root)
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)

    png_by_sha = {e.sha256: make_png((256, 256), random_pixels=True) for e in inventory.entries}
    budget = int(min(len(v) for v in png_by_sha.values()) * 1.5)
    peak = {"bytes": 0}
    monkeypatch.setattr(prod, "decode_windows", _make_budget_decoder(png_by_sha, stage, peak))
    spec, units = prepare_library(root, inventory, stage, staging_budget_bytes=budget)
    assert sum(len(v) for v in png_by_sha.values()) > budget
    assert any(u.window.frames[0].payload.deferred for u in units)

    jobs = JobStore(tmp_path / "jobs.sqlite3")
    exec_metrics: dict[str, int] = {}
    try:
        run_production_job(
            JobEnv(tmp_path / "index", root, inventory, jobs), (spec, units),
            ProductionStubGuardian(), JobRunOptions(batch_size=1, metrics=exec_metrics),
        )
        assert exec_metrics["fresh_windows"] == 4
        assert exec_metrics["staged_frames_deleted"] == 4
        assert list(stage.iterdir()) == []
        assert peak["bytes"] <= budget * 2
    finally:
        jobs.close()
