"""Unit tests for RC03 in-memory FD SHA-256 verification and deferred preview manifest fsyncs."""
from __future__ import annotations

import hashlib
import io
import json
import logging
import os
from pathlib import Path
import shutil
import stat
import subprocess
from types import SimpleNamespace

import pytest
from PIL import Image

from vip_fvs import personal_delivery as delivery_mod
from vip_fvs import personal_preview_adapter as preview_mod
from vip_fvs import personal_production as prod_mod
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint
from vip_fvs.personal_delivery import resolve_playback
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_preview_adapter import PersonalPreviewCache, PersonalPreviewService
from vip_fvs.personal_production import (
    _DEV_FD_FALLBACK_COUNTS,
    _open_pinned_source,
    _verify_fd_sha256,
    prepare_library,
)


def _make_png_bytes(color: tuple[int, int, int] = (40, 120, 200), size: tuple[int, int] = (64, 48)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


def _make_synthetic_mp4(path: Path, duration_s: int = 3) -> Path:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        pytest.skip("ffmpeg not available")
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-f", "lavfi", "-i", f"testsrc2=size=64x48:rate=3:duration={duration_s}",
            "-c:v", "mpeg4", "-pix_fmt", "yuv420p",
            str(path),
        ],
        check=True,
        timeout=30,
    )
    return path


def _probe_video_window(mp4: Path, relative_path: str, sha256: str) -> dict:
    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        pytest.skip("ffprobe not available")
    raw = subprocess.check_output(
        [
            ffprobe, "-v", "error", "-select_streams", "V:0",
            "-show_entries", "stream=index,time_base,start_pts,duration_ts",
            "-of", "json", str(mp4),
        ],
        timeout=15,
    )
    stream, = json.loads(raw)["streams"]
    tb_num, tb_den = (int(x) for x in stream["time_base"].split("/"))
    return {
        "relative_path": relative_path,
        "source_sha256": sha256,
        "stream_index": int(stream["index"]),
        "start_pts": int(stream["start_pts"]),
        "timebase_num": tb_num,
        "timebase_den": tb_den,
        "window_fingerprint": "f" * 64,
    }


# ---------------------------------------------------------------------------
# Requirement 1: _verify_fd_sha256
# ---------------------------------------------------------------------------


def test_verify_fd_sha256_streams_in_memory_and_rewinds_fd(tmp_path: Path) -> None:
    # Span multiple 1 MiB chunks to exercise streaming loop.
    payload = b"vip-chunk-" * 250_000  # ~2.5 MB
    target = tmp_path / "video.bin"
    target.write_bytes(payload)
    expected = hashlib.sha256(payload).hexdigest()

    fd, _before = _open_pinned_source(target)
    try:
        os.lseek(fd, 123, os.SEEK_SET)
        _verify_fd_sha256(fd, expected)
        assert os.lseek(fd, 0, os.SEEK_CUR) == 0
        assert os.read(fd, 10) == b"vip-chunk-"
    finally:
        os.close(fd)

    # Confirm no temporary files were created in tmp_path.
    assert [p.name for p in tmp_path.iterdir()] == ["video.bin"]


def test_verify_fd_sha256_raises_source_revision_changed_on_mismatch(tmp_path: Path) -> None:
    target = tmp_path / "video.bin"
    target.write_bytes(b"original-bytes")

    fd, _before = _open_pinned_source(target)
    try:
        with pytest.raises(ValueError, match="SOURCE_REVISION_CHANGED"):
            _verify_fd_sha256(fd, "0" * 64)
        with pytest.raises(ValueError, match="SOURCE_REVISION_CHANGED"):
            _verify_fd_sha256(fd, "")
    finally:
        os.close(fd)


# ---------------------------------------------------------------------------
# Requirement 2: resolve_playback uses /dev/fd/{fd} first + clean fallback
# ---------------------------------------------------------------------------


def test_resolve_playback_uses_dev_fd_without_stage_copy_and_falls_back_on_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        pytest.skip("ffprobe not available")
    monkeypatch.setenv("VIP_FFPROBE", ffprobe)

    lib_root = tmp_path / "library"
    lib_root.mkdir(mode=0o700)
    clip = _make_synthetic_mp4(lib_root / "clip.mp4", duration_s=2)
    sha256 = hashlib.sha256(clip.read_bytes()).hexdigest()
    window = _probe_video_window(clip, "clip.mp4", sha256)
    root = InventoryRoot.create(lib_root, "lib_" + "1" * 32)
    stage_dir = tmp_path / "stage"
    stage_dir.mkdir(mode=0o700)

    # 1. Primary path: /dev/fd/{fd} succeeds with zero _stage_verified_copy calls.
    stage_calls: list[Path] = []
    real_stage = prod_mod._stage_verified_copy

    def spy_stage(fd: int, stage: Path, expected_sha: str):
        stage_calls.append(stage)
        return real_stage(fd, stage, expected_sha)

    monkeypatch.setattr(prod_mod, "_stage_verified_copy", spy_stage)
    res = resolve_playback(root, "occ_1", "rev_1", window, stage=stage_dir)
    assert res["status"] == "OK"
    assert res["source_path"] == str(clip)
    assert stage_calls == []
    assert list(stage_dir.iterdir()) == []

    # 2. Fallback path: /dev/fd/{fd} raises CalledProcessError -> fallback runs and logs counter.
    real_check_output = subprocess.check_output
    seen_targets: list[str] = []

    def fail_dev_fd_once(cmd, *args, **kwargs):
        seen_targets.append(str(cmd[-1]))
        if str(cmd[-1]).startswith("/dev/fd/"):
            raise subprocess.CalledProcessError(1, cmd, output=b"simulated /dev/fd failure")
        return real_check_output(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "check_output", fail_dev_fd_once)
    before_count = _DEV_FD_FALLBACK_COUNTS.get("resolve_playback", 0)
    with caplog.at_level(logging.WARNING, logger=prod_mod.__name__):
        res_fallback = resolve_playback(root, "occ_1", "rev_1", window, stage=stage_dir)
    assert res_fallback["status"] == "OK"
    assert len(seen_targets) == 2
    assert seen_targets[0].startswith("/dev/fd/")
    assert str(stage_dir) in seen_targets[1]
    assert len(stage_calls) == 1
    assert _DEV_FD_FALLBACK_COUNTS["resolve_playback"] == before_count + 1
    assert any("dev_fd_fallback_triggered operation=resolve_playback" in rec.message for rec in caplog.records)
    assert list(stage_dir.iterdir()) == []


def test_resolve_playback_fails_closed_on_source_mutation_before_or_during_ffprobe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lib_root = tmp_path / "library"
    lib_root.mkdir(mode=0o700)
    clip = lib_root / "clip.mp4"
    original = b"original-video-content"
    clip.write_bytes(original)
    sha256 = hashlib.sha256(original).hexdigest()
    stage_dir = tmp_path / "stage"
    stage_dir.mkdir(mode=0o700)
    root = InventoryRoot.create(lib_root, "lib_" + "2" * 32)
    window = {
        "relative_path": "clip.mp4",
        "source_sha256": sha256,
        "stream_index": 0,
        "start_pts": 0,
        "timebase_num": 1,
        "timebase_den": 1000,
    }
    monkeypatch.setenv("VIP_FFPROBE", "/usr/bin/false")

    # Case A: Mutated BEFORE resolve_playback -> SOURCE_REVISION_CHANGED without calling ffprobe.
    clip.write_bytes(original + b"-tampered")
    called = {"probe": False}

    def unexpected_probe(*_a, **_kw):
        called["probe"] = True
        raise AssertionError("ffprobe must not run on digest mismatch")

    monkeypatch.setattr(subprocess, "check_output", unexpected_probe)
    with pytest.raises(ValueError, match="SOURCE_REVISION_CHANGED"):
        resolve_playback(root, "occ_1", "rev_1", window, stage=stage_dir)
    assert called["probe"] is False

    # Case B: Mutated DURING ffprobe -> _assert_source_stable raises SOURCE_REVISION_CHANGED.
    clip.write_bytes(original)
    probe_out = json.dumps({
        "streams": [{"index": 0, "time_base": "1/1000", "start_pts": 0, "duration_ts": 5000}]
    }).encode()

    def mutate_during_probe(cmd, timeout=15, **kwargs):
        assert str(cmd[-1]).startswith("/dev/fd/")
        clip.write_bytes(original + b"-mutated-mid-probe")
        return probe_out

    monkeypatch.setattr(subprocess, "check_output", mutate_during_probe)
    with pytest.raises(ValueError, match="SOURCE_REVISION_CHANGED"):
        resolve_playback(root, "occ_1", "rev_1", window, stage=stage_dir)

    # Case C: TimeoutExpired fails closed without triggering _stage_verified_copy fallback.
    clip.write_bytes(original)
    stage_called = {"called": False}
    monkeypatch.setattr(
        prod_mod, "_stage_verified_copy",
        lambda *_a, **_kw: stage_called.__setitem__("called", True),
    )

    def timeout_probe(cmd, timeout=15, **kwargs):
        raise subprocess.TimeoutExpired(cmd, timeout)

    monkeypatch.setattr(subprocess, "check_output", timeout_probe)
    with pytest.raises(subprocess.TimeoutExpired):
        resolve_playback(root, "occ_1", "rev_1", window, stage=stage_dir)
    assert stage_called["called"] is False


# ---------------------------------------------------------------------------
# Requirement 2: _extract_on_demand uses /dev/fd/{fd} first + clean fallback
# ---------------------------------------------------------------------------


def test_extract_on_demand_uses_dev_fd_first_falls_back_on_error_and_detects_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        pytest.skip("ffmpeg not available")
    monkeypatch.setenv("VIP_FFMPEG", ffmpeg)

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_root = tmp_path / "library"
    lib_root.mkdir(mode=0o700)
    clip = _make_synthetic_mp4(lib_root / "clip.mp4", duration_s=2)
    sha256 = hashlib.sha256(clip.read_bytes()).hexdigest()
    window = _probe_video_window(clip, "clip.mp4", sha256)
    root = InventoryRoot.create(lib_root, "lib_" + "3" * 32)
    manifest = SimpleNamespace(sha256="gen_" + "a" * 32)
    entry = SimpleNamespace(
        relative_path="clip.mp4",
        sha256=sha256,
        source_revision_id="rev_1",
    )
    service = PersonalPreviewService(state)
    cache = service.cache_for(root.library_id)

    # 1. Primary path: /dev/fd/{fd} succeeds without calling _stage_verified_copy.
    stage_calls: list[Path] = []
    real_stage = prod_mod._stage_verified_copy

    def spy_stage(fd: int, stage: Path, expected_sha: str):
        stage_calls.append(stage)
        return real_stage(fd, stage, expected_sha)

    monkeypatch.setattr(prod_mod, "_stage_verified_copy", spy_stage)
    real_run = preview_mod.subprocess.run
    seen_inputs: list[tuple[str, tuple]] = []

    def spy_run(cmd, *args, **kwargs):
        idx = cmd.index("-i")
        seen_inputs.append((str(cmd[idx + 1]), kwargs.get("pass_fds", ())))
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(preview_mod.subprocess, "run", spy_run)
    records = service._extract_on_demand(cache, root, manifest, window, entry)
    assert records is not None
    assert {r.profile for r in records} == {"CARD", "SELECTED"}
    assert len(seen_inputs) == 1
    assert seen_inputs[0][0].startswith("/dev/fd/")
    assert len(seen_inputs[0][1]) == 1
    assert stage_calls == []
    stage_dir = state / "stage"
    assert not stage_dir.exists() or list(stage_dir.iterdir()) == []

    # 2. Fallback path: /dev/fd/{fd} returns non-zero -> falls back to _stage_verified_copy.
    seen_inputs.clear()

    def fail_dev_fd_ffmpeg(cmd, *args, **kwargs):
        idx = cmd.index("-i")
        target = str(cmd[idx + 1])
        seen_inputs.append((target, kwargs.get("pass_fds", ())))
        if target.startswith("/dev/fd/"):
            return subprocess.CompletedProcess(cmd, 1, b"", b"simulated /dev/fd error")
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(preview_mod.subprocess, "run", fail_dev_fd_ffmpeg)
    before_count = _DEV_FD_FALLBACK_COUNTS.get("_extract_on_demand", 0)
    with caplog.at_level(logging.WARNING, logger=prod_mod.__name__):
        records_fb = service._extract_on_demand(cache, root, manifest, window, entry)
    assert records_fb is not None
    assert len(seen_inputs) == 2
    assert seen_inputs[0][0].startswith("/dev/fd/")
    assert str(stage_dir) in seen_inputs[1][0]
    assert len(stage_calls) == 1
    assert _DEV_FD_FALLBACK_COUNTS["_extract_on_demand"] == before_count + 1
    assert any("dev_fd_fallback_triggered operation=_extract_on_demand" in rec.message for rec in caplog.records)
    assert list(stage_dir.iterdir()) == []

    # 3. Concurrent mutation DURING ffmpeg -> _assert_source_stable rejects and returns None.
    def mutate_during_ffmpeg(cmd, *args, **kwargs):
        proc = real_run(cmd, *args, **kwargs)
        clip.write_bytes(clip.read_bytes() + b"mutated-mid-extract")
        return proc

    monkeypatch.setattr(preview_mod.subprocess, "run", mutate_during_ffmpeg)
    assert service._extract_on_demand(cache, root, manifest, window, entry) is None

    # 4. Source already mutated BEFORE _extract_on_demand -> fails before calling ffmpeg.
    ffmpeg_called = {"called": False}

    def fail_if_called(*_a, **_kw):
        ffmpeg_called["called"] = True
        raise AssertionError("ffmpeg must not run when SHA-256 fails")

    monkeypatch.setattr(preview_mod.subprocess, "run", fail_if_called)
    assert service._extract_on_demand(cache, root, manifest, window, entry) is None
    assert ffmpeg_called["called"] is False


# ---------------------------------------------------------------------------
# Requirement 3: In-memory manifest mirror and read-hit decoupling
# ---------------------------------------------------------------------------


def test_preview_cache_get_derivative_zero_fsync_and_deterministic_flush(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    cache = PersonalPreviewCache(state, "lib_" + "4" * 32)
    raw_png = _make_png_bytes()

    rec = cache.put_derivative(
        generation_id="gen_1",
        source_revision_id="rev_1",
        source_sha256="a" * 64,
        stream_index=0,
        window_fingerprint="fp_1",
        sample_id="s_0",
        pts=0,
        timebase_num=1,
        timebase_den=1000,
        profile="CARD",
        raw_frame_bytes=raw_png,
    )
    initial_disk = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    initial_access_ns = initial_disk[rec.derivative_id]["last_access_ns"]

    fsync_calls = 0
    atomic_write_calls = 0
    real_fsync = os.fsync
    real_atomic_write = preview_mod._atomic_write_0600

    def spy_fsync(fd: int) -> None:
        nonlocal fsync_calls
        fsync_calls += 1
        real_fsync(fd)

    def spy_atomic_write(target: Path, data: bytes) -> None:
        nonlocal atomic_write_calls
        atomic_write_calls += 1
        real_atomic_write(target, data)

    monkeypatch.setattr(os, "fsync", spy_fsync)
    monkeypatch.setattr(preview_mod, "_atomic_write_0600", spy_atomic_write)

    for _ in range(25):
        data = cache.get_derivative(rec.derivative_id)
        assert data is not None and len(data) > 0

    assert fsync_calls == 0
    assert atomic_write_calls == 0

    # Disk manifest still has the old timestamp until flush().
    disk_before_flush = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    assert disk_before_flush[rec.derivative_id]["last_access_ns"] == initial_access_ns

    # Explicit flush persists the updated last_access_ns deterministically.
    assert cache.flush() is True
    assert fsync_calls == 1
    assert atomic_write_calls == 1
    disk_after_flush = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    assert disk_after_flush[rec.derivative_id]["last_access_ns"] > initial_access_ns

    # Second flush with no further changes is a no-op.
    assert cache.flush() is False
    assert fsync_calls == 1

    # Missing .jpg file on get_derivative removes stale entry and flushes manifest.
    (cache.root / rec.rel_path).unlink()
    assert cache.get_derivative(rec.derivative_id) is None
    assert fsync_calls == 2
    disk_after_missing = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    assert rec.derivative_id not in disk_after_missing


def test_preview_cache_reloads_manifest_when_disk_stat_changes(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    library_id = "lib_" + "5" * 32
    cache_a = PersonalPreviewCache(state, library_id)
    cache_b = PersonalPreviewCache(state, library_id)

    rec1 = cache_a.put_derivative(
        generation_id="gen_1",
        source_revision_id="rev_1",
        source_sha256="b" * 64,
        stream_index=0,
        window_fingerprint="fp_a",
        sample_id="s_1",
        pts=0,
        timebase_num=1,
        timebase_den=1000,
        profile="CARD",
        raw_frame_bytes=_make_png_bytes((10, 20, 30)),
    )
    assert cache_b.get_derivative(rec1.derivative_id) is not None

    # External writer (cache_a) adds another entry -> cache_b detects stat change and reloads.
    rec2 = cache_a.put_derivative(
        generation_id="gen_1",
        source_revision_id="rev_1",
        source_sha256="b" * 64,
        stream_index=0,
        window_fingerprint="fp_b",
        sample_id="s_2",
        pts=1000,
        timebase_num=1,
        timebase_den=1000,
        profile="CARD",
        raw_frame_bytes=_make_png_bytes((200, 100, 50)),
    )
    assert cache_b.get_derivative(rec2.derivative_id) is not None

    # External removal of preview-cache directory resets in-memory mirror to empty.
    shutil.rmtree(state / "preview-cache")
    assert cache_b.get_derivative(rec1.derivative_id) is None


# ---------------------------------------------------------------------------
# Requirement 4: Batched manifest writes for make_sink + deterministic eviction
# ---------------------------------------------------------------------------


def test_make_sink_coalesces_card_and_selected_manifest_writes_and_preserves_0600_and_eviction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    library_id = "lib_" + "6" * 32
    service = PersonalPreviewService(state)
    cache = service.cache_for(library_id)

    manifest_writes = 0
    jpg_writes: list[Path] = []
    real_atomic_write = preview_mod._atomic_write_0600

    def spy_atomic_write(target: Path, data: bytes) -> None:
        nonlocal manifest_writes
        if target == cache._manifest_path:
            manifest_writes += 1
        elif target.suffix == ".jpg":
            jpg_writes.append(target)
        real_atomic_write(target, data)

    monkeypatch.setattr(preview_mod, "_atomic_write_0600", spy_atomic_write)

    raw_png = _make_png_bytes((30, 90, 180))
    frame_sha = hashlib.sha256(raw_png).hexdigest()
    source_sha = hashlib.sha256(b"sink-batch-source").hexdigest()
    frame = OrderedVideoFrame(
        frame_id="frame_0",
        pts=0,
        decoded_input_sha256=frame_sha,
        payload=raw_png,
    )
    window = OrderedVideoWindow(
        source_sha256=source_sha,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=1000,
        timebase_num=1,
        timebase_den=1000,
        construction_id="personal-window-v1",
        sampling_policy_id="personal-sampling-v1",
        sampling_policy_version=1,
        frames=(frame,),
    )
    entry = SimpleNamespace(source_revision_id="rev_1", sha256=source_sha)
    sink = service.make_sink(library_id, generation_id="gen_batch")

    # Standalone sink call writes CARD + SELECTED .jpg (0o600) with 1 coalesced manifest flush.
    sink(entry=entry, window=window, frame=frame, raw_bytes=raw_png)
    assert len(jpg_writes) == 2
    assert manifest_writes == 1
    for jpg in jpg_writes:
        assert stat.S_IMODE(jpg.stat().st_mode) == 0o600
    assert stat.S_IMODE(cache._manifest_path.stat().st_mode) == 0o600

    # Deterministic eviction order preserved under batch_write() with tight max_bytes.
    small_cache = PersonalPreviewCache(tmp_path / "small_state", library_id, max_bytes=700)
    with small_cache.batch_write():
        c1 = small_cache.put_derivative(
            generation_id="gen_cur",
            source_revision_id="rev_1",
            source_sha256="c" * 64,
            stream_index=0,
            window_fingerprint="fp_1",
            sample_id="card-1",
            pts=0,
            timebase_num=1,
            timebase_den=1000,
            profile="CARD",
            raw_frame_bytes=raw_png,
        )
        s1 = small_cache.put_derivative(
            generation_id="gen_cur",
            source_revision_id="rev_1",
            source_sha256="c" * 64,
            stream_index=0,
            window_fingerprint="fp_1",
            sample_id="sel-1",
            pts=0,
            timebase_num=1,
            timebase_den=1000,
            profile="SELECTED",
            raw_frame_bytes=raw_png,
        )
        c2 = small_cache.put_derivative(
            generation_id="gen_cur",
            source_revision_id="rev_1",
            source_sha256="c" * 64,
            stream_index=0,
            window_fingerprint="fp_2",
            sample_id="card-2",
            pts=1000,
            timebase_num=1,
            timebase_den=1000,
            profile="CARD",
            raw_frame_bytes=raw_png,
        )
    assert c1.size_bytes + s1.size_bytes + c2.size_bytes > small_cache.max_bytes
    # SELECTED is evicted before CARD in current generation.
    assert small_cache.get_derivative(s1.derivative_id) is None
    assert small_cache.get_derivative(c1.derivative_id) is not None
    assert small_cache.get_derivative(c2.derivative_id) is not None
    disk_entries = json.loads(small_cache._manifest_path.read_text(encoding="utf-8"))
    assert set(disk_entries) == {c1.derivative_id, c2.derivative_id}


def test_prepare_library_coalesces_manifest_flush_across_multiple_windows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if ffmpeg is None or ffprobe is None:
        pytest.skip("ffmpeg/ffprobe not available")
    monkeypatch.setenv("VIP_FFMPEG", ffmpeg)
    monkeypatch.setenv("VIP_FFPROBE", ffprobe)

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    # 10s video at 2s sampling -> 5 frames -> 2 windows (4 frames + 1 tail frame).
    _make_synthetic_mp4(lib_dir / "long_clip.mp4", duration_s=10)

    library_id = "lib_" + "7" * 32
    root = InventoryRoot.create(lib_dir, library_id)
    snapshot = scan_inventory(root)
    prep_stage = tmp_path / "prep_stage"
    prep_stage.mkdir(mode=0o700)

    service = PersonalPreviewService(state)
    cache = service.cache_for(library_id)
    manifest_writes = 0
    real_atomic_write = preview_mod._atomic_write_0600

    def spy_atomic_write(target: Path, data: bytes) -> None:
        nonlocal manifest_writes
        if target == cache._manifest_path:
            manifest_writes += 1
        real_atomic_write(target, data)

    monkeypatch.setattr(preview_mod, "_atomic_write_0600", spy_atomic_write)

    sink = service.make_sink(library_id, generation_id="gen_multi")
    _spec, units = prepare_library(root, snapshot, prep_stage, preview_sink=sink)
    assert len(units) >= 2
    # Entire multi-window preparation coalesces into 1 manifest.json flush.
    assert manifest_writes == 1
    for unit in units:
        fp = ordered_video_window_fingerprint(unit.window)
        recs = cache.find_derivatives(generation_id="gen_multi", window_fingerprint=fp)
        assert {r.profile for r in recs} == {"CARD", "SELECTED"}
