"""Unit and Linux-compatible integration tests for preview generation binding and fallback PTS verification."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace

from PIL import Image
import pytest

from persistent_local_index.video_persistence import VideoBuildSpec, temporal_binding_sha256
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)
from vip_fvs.media_presentation_contracts import MediaSample, MediaScope
from vip_fvs.personal_delivery import DeliveryService
from vip_fvs.personal_library_indexing import VideoWindowUnit
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_publication import completed_generation_with_inventory
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_preview_adapter import (
    PersonalPreviewCache,
    PersonalPreviewService,
    compute_derivative_id,
)
from vip_fvs.personal_production import CONSTRUCTION, SAMPLING, production_profile, production_release


def _png_bytes(color: tuple[int, int, int] = (40, 120, 200), size: tuple[int, int] = (64, 48)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


def _make_stub_prepare_library(raw_png: bytes, *, start_pts: int = 90_000, frame_pts: int = 93_600,
                               end_pts_exclusive: int = 270_000, tb_num: int = 1, tb_den: int = 90_000):
    frame_sha = hashlib.sha256(raw_png).hexdigest()

    def _prepare(root, inventory, stage, cancelled=lambda: False, *, preview_sink=None):
        entry = inventory.entries[0]
        frame = OrderedVideoFrame(
            frame_id=f"0-{frame_pts}",
            pts=frame_pts,
            decoded_input_sha256=frame_sha,
            payload=raw_png,
        )
        window = OrderedVideoWindow(
            source_sha256=entry.sha256,
            stream_index=0,
            start_pts=start_pts,
            end_pts_exclusive=end_pts_exclusive,
            timebase_num=tb_num,
            timebase_den=tb_den,
            construction_id=CONSTRUCTION,
            sampling_policy_id=SAMPLING,
            sampling_policy_version=1,
            frames=(frame,),
        )
        fingerprint = ordered_video_window_fingerprint(window)
        reference = "personal-selected-root-" + root.library_id
        temporal = dict(
            stream_index=0,
            start_pts=start_pts,
            end_pts_exclusive=end_pts_exclusive,
            timebase_num=tb_num,
            timebase_den=tb_den,
        )
        binding = dict(
            occurrence_id=entry.occurrence_id,
            source_revision_id=entry.source_revision_id,
            authorization_ref=reference,
        )
        binding["temporal_binding_sha256"] = temporal_binding_sha256(
            window_fingerprint=fingerprint,
            source_sha256=entry.sha256,
            **binding,
            **temporal,
        )
        declared = (
            dict(
                inventory_ordinal=0,
                occurrence_id=entry.occurrence_id,
                source_revision_id=entry.source_revision_id,
                source_sha256=entry.sha256,
                authorization_ref=reference,
            ),
        )
        expected = (
            dict(
                expected_ordinal=0,
                window_fingerprint=fingerprint,
                source_sha256=entry.sha256,
                construction_id=CONSTRUCTION,
                sampling_policy_id=SAMPLING,
                sampling_policy_version=1,
                occurrence_bindings=(binding,),
                **temporal,
            ),
        )
        units = (VideoWindowUnit(entry, window, (binding,)),)
        if preview_sink is not None:
            preview_sink(entry=entry, window=window, frame=frame, raw_bytes=raw_png)
        spec = VideoBuildSpec(
            *production_profile(),
            declared,
            expected,
            qualification_mode="PERSONAL_LOCAL",
        )
        return spec, units

    return _prepare


def test_rekey_generation_atomically_updates_ids_files_manifest_and_prunes(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    library_id = "lib_" + "1" * 32
    raw_png = _png_bytes()
    cache = PersonalPreviewCache(state, library_id)

    staging_gen = "pending:job_1234"
    sealed_gen = "a" * 64
    source_sha = "b" * 64
    staged_card = cache.put_derivative(
        generation_id=staging_gen,
        source_revision_id="rev_1",
        source_sha256=source_sha,
        stream_index=0,
        window_fingerprint="fp_window_1",
        sample_id="0-93600",
        pts=93_600,
        timebase_num=1,
        timebase_den=90_000,
        profile="CARD",
        raw_frame_bytes=raw_png,
    )
    staged_sel = cache.put_derivative(
        generation_id=staging_gen,
        source_revision_id="rev_1",
        source_sha256=source_sha,
        stream_index=0,
        window_fingerprint="fp_window_1",
        sample_id="0-93600",
        pts=93_600,
        timebase_num=1,
        timebase_den=90_000,
        profile="SELECTED",
        raw_frame_bytes=raw_png,
    )
    old_card_path = cache.root / staged_card.rel_path
    old_sel_path = cache.root / staged_sel.rel_path
    assert old_card_path.is_file() and old_sel_path.is_file()

    count = cache.rekey_generation(staging_gen, sealed_gen)
    assert count == 2
    assert not old_card_path.exists()
    assert not old_sel_path.exists()
    assert cache.find_derivatives(generation_id=staging_gen, window_fingerprint="fp_window_1") == []

    rekeyed = cache.find_derivatives(generation_id=sealed_gen, window_fingerprint="fp_window_1")
    assert {r.profile for r in rekeyed} == {"CARD", "SELECTED"}
    by_profile = {r.profile: r for r in rekeyed}

    expected_card_id = compute_derivative_id(
        library_id=library_id,
        generation_id=sealed_gen,
        source_revision_id="rev_1",
        source_sha256=source_sha,
        stream_index=0,
        window_fingerprint="fp_window_1",
        sample_id="0-93600",
        pts=93_600,
        timebase_num=1,
        timebase_den=90_000,
        profile="CARD",
        render_sha256=staged_card.render_sha256,
    )
    assert by_profile["CARD"].derivative_id == expected_card_id
    assert by_profile["CARD"].pts == 93_600
    assert (cache.root / f"{expected_card_id}.jpg").is_file()
    assert cache.get_derivative(expected_card_id) is not None

    manifest_on_disk = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    assert set(manifest_on_disk) == {by_profile["CARD"].derivative_id, by_profile["SELECTED"].derivative_id}
    assert all(e["generation_id"] == sealed_gen for e in manifest_on_disk.values())


def test_rekey_generation_prunes_older_generations_first_under_budget(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    library_id = "lib_" + "2" * 32
    raw_png = _png_bytes(color=(10, 200, 30))

    # Measure one CARD JPEG size to set a tight budget that fits 1 CARD but not 2.
    probe_cache = PersonalPreviewCache(state, "lib_" + "9" * 32)
    sample_rec = probe_cache.put_derivative(
        generation_id="probe",
        source_revision_id="rev_p",
        source_sha256="c" * 64,
        stream_index=0,
        window_fingerprint="fp_p",
        sample_id="0-0",
        pts=0,
        timebase_num=1,
        timebase_den=30,
        profile="CARD",
        raw_frame_bytes=raw_png,
    )
    budget = sample_rec.size_bytes + 50
    cache = PersonalPreviewCache(state, library_id, max_bytes=budget)

    old_rec = cache.put_derivative(
        generation_id="old_gen",
        source_revision_id="rev_1",
        source_sha256="c" * 64,
        stream_index=0,
        window_fingerprint="fp_old",
        sample_id="0-0",
        pts=0,
        timebase_num=1,
        timebase_den=30,
        profile="CARD",
        raw_frame_bytes=raw_png,
    )
    # Write staging entry directly into a larger-budget phase, then shrink max_bytes before rekey
    cache.max_bytes = budget * 10
    cache.put_derivative(
        generation_id="pending:job_new",
        source_revision_id="rev_2",
        source_sha256="d" * 64,
        stream_index=0,
        window_fingerprint="fp_new",
        sample_id="0-30",
        pts=30,
        timebase_num=1,
        timebase_den=30,
        profile="CARD",
        raw_frame_bytes=raw_png,
    )
    cache.max_bytes = budget

    rekeyed = cache.rekey_generation("pending:job_new", "new_gen")
    assert rekeyed == 1
    assert cache.get_derivative(old_rec.derivative_id) is None
    assert len(cache.find_derivatives(generation_id="new_gen", window_fingerprint="fp_new")) == 1


def test_discard_generation_removes_only_target_staging_files(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    library_id = "lib_" + "3" * 32
    raw_png = _png_bytes()
    cache = PersonalPreviewCache(state, library_id)

    kept = cache.put_derivative(
        generation_id="sealed_gen",
        source_revision_id="rev_1",
        source_sha256="a" * 64,
        stream_index=0,
        window_fingerprint="fp_kept",
        sample_id="0-0",
        pts=0,
        timebase_num=1,
        timebase_den=30,
        profile="CARD",
        raw_frame_bytes=raw_png,
    )
    staged = cache.put_derivative(
        generation_id="pending:aborted_job",
        source_revision_id="rev_2",
        source_sha256="b" * 64,
        stream_index=0,
        window_fingerprint="fp_staged",
        sample_id="0-30",
        pts=30,
        timebase_num=1,
        timebase_den=30,
        profile="CARD",
        raw_frame_bytes=raw_png,
    )
    staged_path = cache.root / staged.rel_path
    assert staged_path.is_file()

    removed = cache.discard_generation("pending:aborted_job")
    assert removed == 1
    assert not staged_path.exists()
    assert cache.find_derivatives(generation_id="pending:aborted_job", window_fingerprint="fp_staged") == []
    assert cache.get_derivative(kept.derivative_id) is not None


def test_make_sink_does_not_default_to_shared_pending_key(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    library_id = "lib_" + "4" * 32
    raw_png = _png_bytes()
    svc = PersonalPreviewService(state)

    sink1 = svc.make_sink(library_id)
    sink2 = svc.make_sink(library_id)

    frame = OrderedVideoFrame("0-0", 0, hashlib.sha256(raw_png).hexdigest(), raw_png)
    window = OrderedVideoWindow(
        source_sha256="e" * 64,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=100,
        timebase_num=1,
        timebase_den=30,
        construction_id=CONSTRUCTION,
        sampling_policy_id=SAMPLING,
        sampling_policy_version=1,
        frames=(frame,),
    )
    entry = SimpleNamespace(source_revision_id="rev_1", sha256="e" * 64)
    sink1(entry=entry, window=window, frame=frame, raw_bytes=raw_png)
    sink2(entry=entry, window=window, frame=frame, raw_bytes=raw_png)

    manifest = json.loads(svc.cache_for(library_id)._manifest_path.read_text(encoding="utf-8"))
    generations = {e["generation_id"] for e in manifest.values()}
    assert "pending" not in generations
    assert len(generations) == 2
    assert all(g.startswith("pending:") for g in generations)


def test_delivery_process_binds_previews_and_serves_first_view_without_on_demand_ffmpeg(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.personal_delivery as personal_delivery

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    (lib_dir / "clip.mp4").write_bytes(b"synthetic-mp4-bytes-for-delivery-test")

    raw_png = _png_bytes(color=(90, 40, 180))
    monkeypatch.setattr(
        personal_delivery,
        "prepare_library",
        _make_stub_prepare_library(raw_png, start_pts=90_000, frame_pts=93_600, end_pts_exclusive=270_000),
    )

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, client=None, allowed=None, desktop=True)
    preview_service = PersonalPreviewService(state, service=service)
    service.preview_service = preview_service

    created = service.desktop("library_create", {"path": str(lib_dir)})
    library_id = created["library_id"]
    source = InventoryRoot.create(lib_dir, library_id)
    job = jobs.begin_preparation(library_id)

    class _StubWorker:
        def request(self, _request, *, timeout):
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767]}}

    with tempfile.TemporaryDirectory(dir="/tmp") as sock_dir:
        sock_path = Path(sock_dir) / "owner.sock"
        controller = PersonalModelController(sock_path, _StubWorker(), production_release())
        # Point DeliveryService.process owner.sock at short temp path
        monkeypatch.setattr(service, "state", state)
        (state / "owner.sock").symlink_to(sock_path)
        try:
            service.process(source, job)
        finally:
            controller.close()

    manifest, identity, _snapshot = completed_generation_with_inventory(state / "index", library_id, jobs)
    window = identity.expected_coverage[0]
    binding = window["occurrence_bindings"][0]

    # Verify zero staging entries remain and sealed generation is bound in cache
    cache = preview_service.cache_for(library_id)
    raw_manifest = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    assert all(e["generation_id"] == manifest.sha256 for e in raw_manifest.values())
    assert len(raw_manifest) == 2

    # First desktop view MUST hit cache with zero _extract_on_demand calls
    def _forbid_extract(*args, **kwargs):
        raise AssertionError("_extract_on_demand should not be called on first view after publish")

    monkeypatch.setattr(preview_service, "_extract_on_demand", _forbid_extract)
    scope = MediaScope(
        kind="RETAINED_WINDOW",
        selection_id=(
            f"personal:{library_id}:{manifest.sha256}"
            f":{binding['occurrence_id']}:{window['window_fingerprint']}"
        ),
    )
    res = preview_service.personal_manifest(scope, limit=8, offset=0)
    assert res["status"] == "OK"
    assert len(res["samples"]) == 2
    for sample_dict in res["samples"]:
        parsed = MediaSample.from_dict(sample_dict)
        assert parsed.media_state.value == "READY"
        assert parsed.timing_basis == "SOURCE_NATIVE_PTS"
        assert parsed.requested_position is None
        assert parsed.pts == 93_600
        assert parsed.timebase_num == 1
        assert parsed.timebase_den == 90_000

    jobs.close()
    registry.close()


def test_delivery_process_discards_staged_previews_on_failure_and_cancellation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.personal_delivery as personal_delivery

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    (lib_dir / "clip.mp4").write_bytes(b"synthetic-mp4-bytes-for-discard-test")

    raw_png = _png_bytes()
    stub_prepare = _make_stub_prepare_library(raw_png)

    def _prepare_then_fail(root, inventory, stage, cancelled=lambda: False, *, preview_sink=None):
        stub_prepare(root, inventory, stage, cancelled, preview_sink=preview_sink)
        raise ValueError("DECODE_FAILED")

    monkeypatch.setattr(personal_delivery, "prepare_library", _prepare_then_fail)

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, client=None, allowed=None, desktop=True)
    preview_service = PersonalPreviewService(state, service=service)
    service.preview_service = preview_service

    created = service.desktop("library_create", {"path": str(lib_dir)})
    library_id = created["library_id"]
    source = InventoryRoot.create(lib_dir, library_id)
    job = jobs.begin_preparation(library_id)

    service.process(source, job)

    assert jobs.get(job.job_id).state == "FAILED"
    cache = preview_service.cache_for(library_id)
    manifest_on_disk = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    assert manifest_on_disk == {}
    assert list(cache.root.glob("*.jpg")) == []

    jobs.close()
    registry.close()


def test_extract_on_demand_verifies_showinfo_pts_for_vfr_nonzero_start_and_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.personal_preview_adapter as adapter

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    clip = lib_dir / "vfr_clip.mp4"
    clip_bytes = b"synthetic-vfr-clip-content"
    clip.write_bytes(clip_bytes)
    clip_sha = hashlib.sha256(clip_bytes).hexdigest()

    monkeypatch.setenv("VIP_FFMPEG", "/usr/bin/fake-ffmpeg")
    svc = PersonalPreviewService(state)
    library_id = "lib_" + "5" * 32
    cache = svc.cache_for(library_id)
    root = SimpleNamespace(path=lib_dir, library_id=library_id)
    manifest = SimpleNamespace(sha256="f" * 64)
    entry = SimpleNamespace(
        relative_path="vfr_clip.mp4",
        sha256=clip_sha,
        source_revision_id="rev_vfr",
    )
    window = {
        "window_fingerprint": "abcdef0123456789" * 4,
        "stream_index": 0,
        "start_pts": 90_000,
        "end_pts_exclusive": 270_000,
        "timebase_num": 1,
        "timebase_den": 90_000,
    }
    raw_png = _png_bytes(color=(200, 100, 30))
    observed_commands: list[list[str]] = []

    def _run_verified(cmd, **kwargs):
        observed_commands.append(list(cmd))
        stderr = (
            b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/90000, frame_rate: 30000/1001\n"
            b"[Parsed_showinfo_1 @ 0x1] n:   0 pts:  94500 pts_time:1.05    fmt:rgb24\n"
        )
        return subprocess.CompletedProcess(cmd, 0, raw_png, stderr)

    monkeypatch.setattr(adapter.subprocess, "run", _run_verified)
    records = svc._extract_on_demand(cache, root, manifest, window, entry)
    assert records is not None and len(records) == 2
    assert {r.profile for r in records} == {"CARD", "SELECTED"}
    for rec in records:
        assert rec.pts == 94_500
        assert rec.sample_id == f"w-{window['window_fingerprint'][:16]}-p94500"

    # Verify FFmpeg flags: -copyts, accurate -ss AFTER -i, showinfo filter, whitelists
    assert len(observed_commands) == 1
    cmd = observed_commands[0]
    assert "-copyts" in cmd
    assert "-protocol_whitelist" in cmd and cmd[cmd.index("-protocol_whitelist") + 1] == "file"
    assert "-format_whitelist" in cmd
    assert "-i" in cmd and "-ss" in cmd
    assert cmd.index("-ss") > cmd.index("-i"), "Output accurate seek must place -ss after -i"
    assert "-vf" in cmd and "showinfo" in cmd[cmd.index("-vf") + 1]
    assert "-v" not in cmd  # -v error would suppress showinfo

    # Fail-closed cases:
    fail_stderrs = [
        b"",  # missing showinfo output
        b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/1000\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   0 pts:  94500 pts_time:94.5\n",  # timebase mismatch
        b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/90000\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   0 pts:  89999 pts_time:0.999989\n",  # pts < start_pts
        b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/90000\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   0 pts: 270000 pts_time:3.0\n",  # pts == end_pts_exclusive
        b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/90000\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   0 pts: NOPTS pts_time:NOPTS\n",  # NOPTS
        b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/90000\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   0 pts:  94500 pts_time:1.05\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   1 pts:  99000 pts_time:1.10\n",  # ambiguous multiple frames
    ]
    for bad_stderr in fail_stderrs:
        monkeypatch.setattr(
            adapter.subprocess,
            "run",
            lambda cmd, _err=bad_stderr, **kw: subprocess.CompletedProcess(cmd, 0, raw_png, _err),
        )
        assert svc._extract_on_demand(cache, root, manifest, window, entry) is None
