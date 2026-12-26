"""Unit tests for SQLite WAL PersonalPreviewCache and pinned-FD / APFS clonefile fallback."""
from __future__ import annotations

import errno
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
from types import SimpleNamespace

from PIL import Image
import pytest

from vip_fvs.personal_delivery import resolve_playback
from vip_fvs.personal_library_inventory import InventoryRoot
from vip_fvs.personal_preview_adapter import (
    PersonalPreviewCache,
    PersonalPreviewService,
    compute_derivative_id,
    encode_bounded_preview,
)
import vip_fvs.personal_preview_adapter as preview_adapter_mod
import vip_fvs.personal_production as prod_mod
from vip_fvs.personal_production import (
    _open_pinned_source,
    _stage_verified_clone_or_copy,
    _verify_fd_sha256,
    get_staging_counters,
    reset_staging_counters,
)


def _sample_png(color: tuple[int, int, int] = (40, 120, 200), size: tuple[int, int] = (64, 64)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


def _put_one(cache: PersonalPreviewCache, **overrides):
    color = overrides.get("color", (40, 120, 200))
    return cache.put_derivative(
        generation_id=overrides.get("generation_id", "gen_1"),
        source_revision_id="rev_1",
        source_sha256="a" * 64,
        stream_index=0,
        window_fingerprint=overrides.get("window_fingerprint", "wf_1"),
        sample_id=overrides.get("sample_id", "s_1"),
        pts=100,
        timebase_num=1,
        timebase_den=30,
        profile=overrides.get("profile", "CARD"),
        raw_frame_bytes=_sample_png(color=color),
    )


# ---------------------------------------------------------------------------
# Requirement 1 & 2: SQLite WAL (0o600), indexes, deferred read-hit LRU
# ---------------------------------------------------------------------------


def test_sqlite_wal_creation_0600_outside_index_and_query_plan(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)

    cache = PersonalPreviewCache(state, "lib_" + "1" * 32)
    try:
        db_path = cache.root / "preview_manifest.sqlite3"
        assert db_path.is_file()
        assert not (cache.root / "manifest.json").exists()
        assert not db_path.resolve().is_relative_to((state / "index").resolve())
        assert stat.S_IMODE(db_path.stat().st_mode) == 0o600

        with sqlite3.connect(str(db_path)) as conn:
            mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
            assert str(mode).lower() == "wal"
            plan = conn.execute(
                "EXPLAIN QUERY PLAN SELECT * FROM derivatives WHERE generation_id = ? AND window_fingerprint = ?",
                ("gen_1", "wf_1"),
            ).fetchall()
            plan_text = " ".join(str(row[-1]) for row in plan)
            assert "idx_derivatives_gen_window" in plan_text

        rec = _put_one(cache, generation_id="gen_1", window_fingerprint="wf_indexed", sample_id="s_idx")
        found = cache.find_derivatives(generation_id="gen_1", window_fingerprint="wf_indexed")
        assert len(found) == 1
        assert found[0].derivative_id == rec.derivative_id
        assert stat.S_IMODE((cache.root / rec.rel_path).stat().st_mode) == 0o600
    finally:
        cache.close()


def test_get_derivative_zero_writes_until_flush(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    cache = PersonalPreviewCache(state, "lib_" + "2" * 32)
    try:
        rec = _put_one(cache, sample_id="s_zero_write")
        initial_ts = rec.last_access_ns

        # Record SQLite total_changes before read hits.
        assert cache._conn is not None
        changes_before = cache._conn.total_changes
        for _ in range(10):
            data = cache.get_derivative(rec.derivative_id)
            assert data is not None and len(data) == rec.size_bytes
        # Zero SQLite mutations during read hits!
        assert cache._conn.total_changes == changes_before
        assert rec.derivative_id in cache._pending_access_ns

        # DB row still has initial timestamp before flush().
        row_before = cache._conn.execute(
            "SELECT last_access_ns FROM derivatives WHERE derivative_id = ?",
            (rec.derivative_id,),
        ).fetchone()
        assert int(row_before["last_access_ns"]) == initial_ts

        # Explicit flush() commits all pending read-hit timestamps in one transaction.
        cache.flush()
        assert not cache._pending_access_ns
        assert cache._conn.total_changes == changes_before + 1
        row_after = cache._conn.execute(
            "SELECT last_access_ns FROM derivatives WHERE derivative_id = ?",
            (rec.derivative_id,),
        ).fetchone()
        assert int(row_after["last_access_ns"]) > initial_ts
    finally:
        cache.close()


# ---------------------------------------------------------------------------
# Requirement 4: One-time legacy manifest.json migration
# ---------------------------------------------------------------------------


def _seed_legacy_manifest(cache_root: Path, lib_id: str) -> tuple[str, bytes, Path]:
    encoded = encode_bounded_preview(_sample_png(color=(90, 180, 30)), profile="CARD")
    render_sha = hashlib.sha256(encoded).hexdigest()
    dev_id = compute_derivative_id(
        library_id=lib_id,
        generation_id="gen_legacy",
        source_revision_id="rev_legacy",
        source_sha256="b" * 64,
        stream_index=0,
        window_fingerprint="wf_legacy",
        sample_id="s_legacy",
        pts=42,
        timebase_num=1,
        timebase_den=30,
        profile="CARD",
        render_sha256=render_sha,
    )
    rel_path = f"{dev_id}.jpg"
    (cache_root / rel_path).write_bytes(encoded)
    legacy_manifest = {
        dev_id: {
            "derivative_id": dev_id, "library_id": lib_id, "generation_id": "gen_legacy",
            "profile": "CARD", "render_sha256": render_sha, "size_bytes": len(encoded),
            "rel_path": rel_path, "last_access_ns": 123456, "width": 64, "height": 64,
            "pts": 42, "timebase_num": 1, "timebase_den": 30,
            "window_fingerprint": "wf_legacy", "sample_id": "s_legacy",
        },
        "missing_file_id": {
            "derivative_id": "missing_file_id", "library_id": lib_id, "generation_id": "gen_legacy",
            "profile": "CARD", "render_sha256": "c" * 64, "size_bytes": 100,
            "rel_path": "does_not_exist.jpg",
        },
    }
    legacy_path = cache_root / "manifest.json"
    legacy_path.write_text(json.dumps(legacy_manifest), encoding="utf-8")
    return dev_id, encoded, legacy_path


def test_legacy_manifest_json_migrates_once_and_unlinks(tmp_path: Path) -> None:
    state = tmp_path / "state"
    lib_id = "lib_" + "3" * 32
    cache_root = state / "preview-cache" / lib_id
    cache_root.mkdir(parents=True, mode=0o700)
    dev_id, encoded, legacy_path = _seed_legacy_manifest(cache_root, lib_id)

    cache = PersonalPreviewCache(state, lib_id)
    try:
        assert not legacy_path.exists()
        found = cache.find_derivatives(generation_id="gen_legacy", window_fingerprint="wf_legacy")
        assert len(found) == 1
        assert found[0].derivative_id == dev_id
        assert cache.get_derivative(dev_id) == encoded
        assert cache.get_derivative("missing_file_id") is None
    finally:
        cache.close()


# ---------------------------------------------------------------------------
# Deterministic three-tier eviction (older gen -> current SELECTED -> current CARD)
# ---------------------------------------------------------------------------


def test_deterministic_three_tier_eviction_and_lru_flush(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    # Measure single encoded derivative size first so we can pick an exact budget.
    probe_size = len(encode_bounded_preview(_sample_png(color=(10, 20, 30)), profile="CARD"))
    # Budget holds exactly 2 derivatives.
    budget = probe_size * 2 + 64
    cache = PersonalPreviewCache(state, "lib_" + "4" * 32, max_bytes=budget)
    try:
        old_gen_card = _put_one(cache, generation_id="gen_old", sample_id="s_old", profile="CARD")
        cur_selected = _put_one(cache, generation_id="gen_cur", sample_id="s_sel", profile="SELECTED")
        # Both fit right now (2 items).
        assert cache.get_derivative(old_gen_card.derivative_id) is not None
        assert cache.get_derivative(cur_selected.derivative_id) is not None

        # Adding a 3rd item (current CARD) must evict Tier 0 (older generation) first!
        cur_card_1 = _put_one(cache, generation_id="gen_cur", sample_id="s_c1", profile="CARD")
        assert cache.get_derivative(old_gen_card.derivative_id) is None
        assert cache.get_derivative(cur_selected.derivative_id) is not None
        assert cache.get_derivative(cur_card_1.derivative_id) is not None

        # Adding a 4th item (current CARD) must evict Tier 1 (current SELECTED) before Tier 2 (current CARD)!
        cur_card_2 = _put_one(cache, generation_id="gen_cur", sample_id="s_c2", profile="CARD")
        assert cache.get_derivative(cur_selected.derivative_id) is None
        assert cache.get_derivative(cur_card_1.derivative_id) is not None
        assert cache.get_derivative(cur_card_2.derivative_id) is not None

        # Touch cur_card_1 via get_derivative (deferred LRU update) so cur_card_1 becomes MORE recent than cur_card_2.
        assert cache.get_derivative(cur_card_1.derivative_id) is not None
        cur_card_3 = _put_one(cache, generation_id="gen_cur", sample_id="s_c3", profile="CARD")
        # Because deferred LRU was flushed before eviction, cur_card_2 (older access) is evicted and cur_card_1 survives!
        assert cache.get_derivative(cur_card_2.derivative_id) is None
        assert cache.get_derivative(cur_card_1.derivative_id) is not None
        assert cache.get_derivative(cur_card_3.derivative_id) is not None
    finally:
        cache.close()


# ---------------------------------------------------------------------------
# Corrupted preview_manifest.sqlite3 recovery without touching sealed index/
# ---------------------------------------------------------------------------


def test_corrupted_sqlite_rebuilds_cleanly_and_preserves_sealed_index(tmp_path: Path) -> None:
    state = tmp_path / "state"
    index_dir = state / "index"
    index_dir.mkdir(parents=True, mode=0o700)
    sealed_sentinel = index_dir / "sealed_generation.bin"
    sealed_sentinel.write_bytes(b"immutable-sealed-data")

    lib_id = "lib_" + "5" * 32
    cache = PersonalPreviewCache(state, lib_id)
    rec = _put_one(cache, sample_id="s_corrupt")
    orphan_jpg = cache.root / rec.rel_path
    assert orphan_jpg.is_file()
    cache.close()

    # Corrupt the SQLite file with garbage bytes.
    db_path = state / "preview-cache" / lib_id / "preview_manifest.sqlite3"
    db_path.write_bytes(b"NOT-A-VALID-SQLITE-DATABASE-HEADER" * 20)

    # Re-opening must fail closed by rebuilding DB and pruning orphan .jpg files.
    rebuilt = PersonalPreviewCache(state, lib_id)
    try:
        assert not orphan_jpg.exists()
        assert rebuilt.get_derivative(rec.derivative_id) is None
        assert stat.S_IMODE(db_path.stat().st_mode) == 0o600
        # Sealed index/ must remain completely untouched.
        assert sealed_sentinel.read_bytes() == b"immutable-sealed-data"
        # Rebuilt cache is fully functional.
        fresh = _put_one(rebuilt, sample_id="s_fresh")
        assert rebuilt.get_derivative(fresh.derivative_id) is not None
    finally:
        rebuilt.close()


# ---------------------------------------------------------------------------
# Requirement 3: /dev/fd/{fd} primary path, APFS fclonefileat, EXDEV fallback
# ---------------------------------------------------------------------------


def test_stage_verified_clone_or_copy_darwin_fclonefileat_and_0600_sha256(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = tmp_path / "source.mp4"
    payload = b"simulated-apfs-video-payload-12345"
    src.write_bytes(payload)
    expected_sha = hashlib.sha256(payload).hexdigest()
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)

    clone_calls: list[tuple[int, int, bytes, int]] = []

    def fake_fclonefileat(src_fd: int, dst_dir_fd: int, dst_name: bytes, flags: int = 0) -> None:
        clone_calls.append((src_fd, dst_dir_fd, dst_name, flags))
        # Simulate APFS clonefile creating a file with looser mode (0o644) so we verify fchmod(0o600).
        os.lseek(src_fd, 0, os.SEEK_SET)
        data = os.read(src_fd, 1 << 20)
        out_fd = os.open(dst_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, dir_fd=dst_dir_fd)
        try:
            os.write(out_fd, data)
        finally:
            os.close(out_fd)

    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(prod_mod, "_is_same_device", lambda _fd, _stage: True)
    monkeypatch.setattr(prod_mod, "_fclonefileat_darwin", fake_fclonefileat)

    fd, _before = _open_pinned_source(src)
    copy_dir = None
    try:
        copy_dir, copy_path, method = _stage_verified_clone_or_copy(fd, stage, expected_sha)
        assert method == "fclonefileat"
        assert len(clone_calls) == 1
        assert copy_path.is_file()
        assert stat.S_IMODE(copy_path.stat().st_mode) == 0o600
        assert copy_path.read_bytes() == payload
    finally:
        if copy_dir is not None:
            copy_dir.cleanup()
        os.close(fd)


def test_stage_verified_clone_or_copy_exdev_falls_back_to_byte_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = tmp_path / "source.mp4"
    payload = b"cross-device-video-payload"
    src.write_bytes(payload)
    expected_sha = hashlib.sha256(payload).hexdigest()
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)

    exdev_called = False

    def raise_exdev(_src_fd: int, _dst_dir_fd: int, _dst_name: bytes, _flags: int = 0) -> None:
        nonlocal exdev_called
        exdev_called = True
        raise OSError(errno.EXDEV, "Cross-device link")

    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(prod_mod, "_is_same_device", lambda _fd, _stage: True)
    monkeypatch.setattr(prod_mod, "_fclonefileat_darwin", raise_exdev)

    fd, _before = _open_pinned_source(src)
    copy_dir = None
    try:
        copy_dir, copy_path, method = _stage_verified_clone_or_copy(fd, stage, expected_sha)
        assert exdev_called is True
        assert method == "byte_copy"
        assert stat.S_IMODE(copy_path.stat().st_mode) == 0o600
        assert copy_path.read_bytes() == payload
    finally:
        if copy_dir is not None:
            copy_dir.cleanup()
        os.close(fd)


def test_stage_verified_clone_or_copy_cross_device_skips_fclonefileat(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = tmp_path / "source.mp4"
    payload = b"different-st-dev-video-payload"
    src.write_bytes(payload)
    expected_sha = hashlib.sha256(payload).hexdigest()
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)

    def forbid_clone(*_args, **_kwargs):
        raise AssertionError("fclonefileat must not be called across different st_dev")

    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(prod_mod, "_is_same_device", lambda _fd, _stage: False)
    monkeypatch.setattr(prod_mod, "_fclonefileat_darwin", forbid_clone)

    fd, _before = _open_pinned_source(src)
    copy_dir = None
    try:
        copy_dir, copy_path, method = _stage_verified_clone_or_copy(fd, stage, expected_sha)
        assert method == "byte_copy"
        assert copy_path.read_bytes() == payload
    finally:
        if copy_dir is not None:
            copy_dir.cleanup()
        os.close(fd)


def test_stage_verified_clone_or_copy_digest_mismatch_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = tmp_path / "source.mp4"
    src.write_bytes(b"actual-bytes")
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)

    def fake_fclonefileat(src_fd: int, dst_dir_fd: int, dst_name: bytes, flags: int = 0) -> None:
        out_fd = os.open(dst_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=dst_dir_fd)
        try:
            os.write(out_fd, b"corrupted-clone-bytes")
        finally:
            os.close(out_fd)

    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(prod_mod, "_is_same_device", lambda _fd, _stage: True)
    monkeypatch.setattr(prod_mod, "_fclonefileat_darwin", fake_fclonefileat)

    fd, _before = _open_pinned_source(src)
    try:
        with pytest.raises(ValueError, match="SOURCE_REVISION_CHANGED"):
            _stage_verified_clone_or_copy(fd, stage, hashlib.sha256(b"actual-bytes").hexdigest())
        # Temp dir must be cleaned up on failure.
        assert list(stage.iterdir()) == []
    finally:
        os.close(fd)


def _make_playback_fixture(tmp_path: Path):
    lib_root = tmp_path / "library"
    lib_root.mkdir()
    media = lib_root / "clip.mp4"
    payload = b"playback-source-bytes"
    media.write_bytes(payload)
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)
    probe_out = json.dumps({
        "streams": [{"index": 0, "time_base": "1/1000", "start_pts": 0, "duration_ts": 5000}]
    }).encode()
    root = InventoryRoot.create(lib_root, "lib_" + "6" * 32)
    window = {
        "relative_path": "clip.mp4",
        "source_sha256": hashlib.sha256(payload).hexdigest(),
        "stream_index": 0,
        "start_pts": 1000,
        "timebase_num": 1,
        "timebase_den": 1000,
    }
    return SimpleNamespace(root=root, media=media, payload=payload, stage=stage, window=window, probe_out=probe_out)


def test_resolve_playback_dev_fd_primary_and_fallback_counters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fx = _make_playback_fixture(tmp_path)
    monkeypatch.setenv("VIP_FFPROBE", "/usr/bin/false")

    # 1. Primary /dev/fd/{fd} succeeds -> dev_fd_hits increments, zero temp staging.
    reset_staging_counters()
    seen_targets: list[str] = []

    def primary_ok(cmd, **kwargs):
        seen_targets.append(cmd[-1])
        assert kwargs.get("pass_fds")
        return fx.probe_out

    monkeypatch.setattr("subprocess.check_output", primary_ok)
    res = resolve_playback(fx.root, "occ_1", "rev_1", fx.window, stage=fx.stage)
    assert res["status"] == "OK"
    assert seen_targets[0].startswith("/dev/fd/")
    assert get_staging_counters() == {"dev_fd_hits": 1, "fclonefileat_fallbacks": 0, "byte_copy_fallbacks": 0}

    # 2. /dev/fd/{fd} fails with CalledProcessError -> falls back cleanly to byte_copy on Linux.
    reset_staging_counters()
    fallback_targets: list[str] = []

    def fail_dev_fd_then_ok(cmd, **kwargs):
        fallback_targets.append(cmd[-1])
        if cmd[-1].startswith("/dev/fd/"):
            raise subprocess.CalledProcessError(1, cmd, b"seek failed on pipe")
        assert str(fx.stage) in cmd[-1]
        return fx.probe_out

    monkeypatch.setattr("subprocess.check_output", fail_dev_fd_then_ok)
    res2 = resolve_playback(fx.root, "occ_1", "rev_1", fx.window, stage=fx.stage)
    assert res2["status"] == "OK"
    assert len(fallback_targets) == 2
    assert fallback_targets[0].startswith("/dev/fd/")
    assert str(fx.stage) in fallback_targets[1]
    assert get_staging_counters() == {"dev_fd_hits": 0, "fclonefileat_fallbacks": 0, "byte_copy_fallbacks": 1}


def test_resolve_playback_fails_closed_on_mismatch_and_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fx = _make_playback_fixture(tmp_path)
    monkeypatch.setenv("VIP_FFPROBE", "/usr/bin/false")

    bad_window = {**fx.window, "source_sha256": "0" * 64}
    with pytest.raises(ValueError, match="SOURCE_REVISION_CHANGED"):
        resolve_playback(fx.root, "occ_1", "rev_1", bad_window, stage=fx.stage)

    def mutate_during_probe(cmd, **kwargs):
        fx.media.write_bytes(fx.payload + b"-mutated")
        return fx.probe_out

    monkeypatch.setattr("subprocess.check_output", mutate_during_probe)
    with pytest.raises(ValueError, match="SOURCE_REVISION_CHANGED"):
        resolve_playback(fx.root, "occ_1", "rev_1", fx.window, stage=fx.stage)


def _make_extract_fixture(tmp_path: Path):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    lib_root = tmp_path / "library"
    lib_root.mkdir()
    payload = b"extract-source-bytes"
    (lib_root / "clip.mp4").write_bytes(payload)
    lib_id = "lib_" + "7" * 32
    root = InventoryRoot.create(lib_root, lib_id)
    manifest = SimpleNamespace(sha256="gen_extract_1")
    window = {
        "window_fingerprint": "wf_extract_1",
        "start_pts": 1000,
        "timebase_num": 1,
        "timebase_den": 1000,
        "stream_index": 0,
    }
    entry = SimpleNamespace(
        relative_path="clip.mp4",
        source_revision_id="rev_ext_1",
        sha256=hashlib.sha256(payload).hexdigest(),
    )
    png_bytes = _sample_png(color=(120, 40, 200))
    return SimpleNamespace(
        state=state, lib_id=lib_id, root=root, manifest=manifest,
        window=window, entry=entry, png_bytes=png_bytes,
    )


def test_extract_on_demand_dev_fd_primary_and_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fx = _make_extract_fixture(tmp_path)
    service = PersonalPreviewService(fx.state)
    cache = service.cache_for(fx.lib_id)
    monkeypatch.setenv("VIP_FFMPEG", "/usr/bin/false")
    try:
        reset_staging_counters()
        seen_inputs: list[str] = []

        def ok_dev_fd(cmd, **kwargs):
            seen_inputs.append(cmd[cmd.index("-i") + 1])
            assert kwargs.get("pass_fds")
            return subprocess.CompletedProcess(cmd, 0, fx.png_bytes, b"")

        monkeypatch.setattr(preview_adapter_mod.subprocess, "run", ok_dev_fd)
        recs = service._extract_on_demand(cache, fx.root, fx.manifest, fx.window, fx.entry)
        assert recs is not None and len(recs) == 2
        assert seen_inputs[0].startswith("/dev/fd/")
        assert get_staging_counters() == {"dev_fd_hits": 1, "fclonefileat_fallbacks": 0, "byte_copy_fallbacks": 0}

        reset_staging_counters()
        fallback_inputs: list[str] = []

        def fail_dev_fd_then_stage(cmd, **kwargs):
            target = cmd[cmd.index("-i") + 1]
            fallback_inputs.append(target)
            if target.startswith("/dev/fd/"):
                return subprocess.CompletedProcess(cmd, 1, b"", b"pipe seek unsupported")
            return subprocess.CompletedProcess(cmd, 0, fx.png_bytes, b"")

        monkeypatch.setattr(preview_adapter_mod.subprocess, "run", fail_dev_fd_then_stage)
        recs2 = service._extract_on_demand(cache, fx.root, fx.manifest, fx.window, fx.entry)
        assert recs2 is not None and len(recs2) == 2
        assert fallback_inputs[0].startswith("/dev/fd/")
        assert str(fx.state / "stage") in fallback_inputs[1]
        assert get_staging_counters() == {"dev_fd_hits": 0, "fclonefileat_fallbacks": 0, "byte_copy_fallbacks": 1}
    finally:
        service.close()


def test_extract_on_demand_fails_closed_on_digest_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fx = _make_extract_fixture(tmp_path)
    service = PersonalPreviewService(fx.state)
    cache = service.cache_for(fx.lib_id)
    monkeypatch.setenv("VIP_FFMPEG", "/usr/bin/false")
    called = False

    def should_not_run(cmd, **kwargs):
        nonlocal called
        called = True
        return subprocess.CompletedProcess(cmd, 0, fx.png_bytes, b"")

    monkeypatch.setattr(preview_adapter_mod.subprocess, "run", should_not_run)
    try:
        bad_entry = SimpleNamespace(relative_path="clip.mp4", source_revision_id="rev_ext_1", sha256="f" * 64)
        assert service._extract_on_demand(cache, fx.root, fx.manifest, fx.window, bad_entry) is None
        assert not called
    finally:
        service.close()
