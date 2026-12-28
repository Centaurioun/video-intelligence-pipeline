"""Gate 2 Challenger regression tests for Stage A & Stage B (Defects A2, A3, A5, A6, A6-bis)."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)
from vip_fvs.personal_preview_adapter import PersonalPreviewService


def test_a5_preview_make_sink_accepts_ordered_video_window_and_frame(tmp_path: Path) -> None:
    """A5: PersonalPreviewService.make_sink must read OrderedVideoFrame.frame_id and compute window_fingerprint."""
    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)

    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(20, 80, 160)).save(buf, format="PNG")
    raw_png = buf.getvalue()
    frame_sha = hashlib.sha256(raw_png).hexdigest()
    source_sha = hashlib.sha256(b"synthetic-source-a5").hexdigest()

    frame = OrderedVideoFrame(
        frame_id="frame_0000",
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
    expected_fp = ordered_video_window_fingerprint(window)
    assert expected_fp

    entry = SimpleNamespace(source_revision_id="rev_a5_0001", sha256=source_sha)
    library_id = "lib_" + "a" * 32
    generation_id = "gen_a5_direct"
    preview_service = PersonalPreviewService(state)
    sink = preview_service.make_sink(library_id, generation_id=generation_id)

    sink(entry=entry, window=window, frame=frame, raw_bytes=raw_png)

    cache = preview_service.cache_for(library_id)
    records = cache.find_derivatives(generation_id=generation_id, window_fingerprint=expected_fp)
    assert {r.profile for r in records} == {"CARD", "SELECTED"}
    for record in records:
        assert record.sample_id == frame.frame_id
        assert record.sample_id != ""
        assert record.window_fingerprint == expected_fp
        assert record.window_fingerprint != ""


def test_preview_cache_rekey_generation_atomic_and_prunes(tmp_path: Path) -> None:
    """rekey_generation atomically updates derivative_id, filenames, manifest.json, and prunes."""
    from vip_fvs.personal_preview_adapter import PersonalPreviewCache, compute_derivative_id

    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)

    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(10, 120, 200)).save(buf, format="PNG")
    raw_png = buf.getvalue()

    library_id = "lib_" + "c" * 32
    cache = PersonalPreviewCache(state, library_id)
    staging_gen = "pending:job_001"
    sealed_gen = "e" * 64
    source_sha = "d" * 64

    staged_card = cache.put_derivative(
        generation_id=staging_gen,
        source_revision_id="rev_001",
        source_sha256=source_sha,
        stream_index=0,
        window_fingerprint="fp_001",
        sample_id="frame_0000",
        pts=1234,
        timebase_num=1,
        timebase_den=1000,
        profile="CARD",
        raw_frame_bytes=raw_png,
    )
    staged_sel = cache.put_derivative(
        generation_id=staging_gen,
        source_revision_id="rev_001",
        source_sha256=source_sha,
        stream_index=0,
        window_fingerprint="fp_001",
        sample_id="frame_0000",
        pts=1234,
        timebase_num=1,
        timebase_den=1000,
        profile="SELECTED",
        raw_frame_bytes=raw_png,
    )
    old_card_bytes = cache.get_derivative(staged_card.derivative_id)
    assert old_card_bytes is not None

    rekeyed = cache.rekey_generation(staging_gen, sealed_gen)
    assert rekeyed == 2

    # Staging files and manifest entries are gone.
    assert cache.find_derivatives(generation_id=staging_gen, window_fingerprint="fp_001") == []
    assert not (cache.root / staged_card.rel_path).exists()
    assert not (cache.root / staged_sel.rel_path).exists()

    # Sealed entries have recomputed content-addressed derivative_ids and preserved bytes.
    bound = cache.find_derivatives(generation_id=sealed_gen, window_fingerprint="fp_001")
    assert {r.profile for r in bound} == {"CARD", "SELECTED"}
    by_profile = {r.profile: r for r in bound}
    expected_card_id = compute_derivative_id(
        library_id=library_id,
        generation_id=sealed_gen,
        source_revision_id="rev_001",
        source_sha256=source_sha,
        stream_index=0,
        window_fingerprint="fp_001",
        sample_id="frame_0000",
        pts=1234,
        timebase_num=1,
        timebase_den=1000,
        profile="CARD",
        render_sha256=staged_card.render_sha256,
    )
    assert by_profile["CARD"].derivative_id == expected_card_id
    assert by_profile["CARD"].pts == 1234
    assert (cache.root / f"{expected_card_id}.jpg").is_file()
    assert cache.get_derivative(expected_card_id) == old_card_bytes

    manifest_raw = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    assert all(entry["generation_id"] == sealed_gen for entry in manifest_raw.values())
    assert set(manifest_raw) == {r.derivative_id for r in bound}


def test_preview_cache_discard_generation_removes_only_target_generation(tmp_path: Path) -> None:
    """discard_generation purges target staged files and manifest entries while keeping others."""
    from vip_fvs.personal_preview_adapter import PersonalPreviewCache

    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)

    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(180, 40, 40)).save(buf, format="PNG")
    raw_png = buf.getvalue()

    library_id = "lib_" + "d" * 32
    cache = PersonalPreviewCache(state, library_id)
    keep_rec = cache.put_derivative(
        generation_id="1" * 64,
        source_revision_id="rev_keep",
        source_sha256="a" * 64,
        stream_index=0,
        window_fingerprint="fp_keep",
        sample_id="frame_keep",
        pts=0,
        timebase_num=1,
        timebase_den=1000,
        profile="CARD",
        raw_frame_bytes=raw_png,
    )
    drop_rec = cache.put_derivative(
        generation_id="pending:job_drop",
        source_revision_id="rev_drop",
        source_sha256="b" * 64,
        stream_index=0,
        window_fingerprint="fp_drop",
        sample_id="frame_drop",
        pts=500,
        timebase_num=1,
        timebase_den=1000,
        profile="CARD",
        raw_frame_bytes=raw_png,
    )
    assert (cache.root / drop_rec.rel_path).is_file()

    removed = cache.discard_generation("pending:job_drop")
    assert removed == 1
    assert not (cache.root / drop_rec.rel_path).exists()
    assert cache.find_derivatives(generation_id="pending:job_drop", window_fingerprint="fp_drop") == []
    assert cache.get_derivative(keep_rec.derivative_id) is not None
    assert len(cache.find_derivatives(generation_id="1" * 64, window_fingerprint="fp_keep")) == 1


def test_preview_manifest_ignores_mismatched_cache_file_identity(tmp_path):
    from vip_fvs.personal_preview_adapter import PersonalPreviewCache

    cache = PersonalPreviewCache(tmp_path, "lib_" + "a" * 32)
    key = "b" * 64
    entry = dict(derivative_id=key, library_id=cache.library_id,
                 generation_id="pending:job", rel_path="unrelated.jpg")
    cache._save_manifest({key: entry})
    assert cache._load_manifest() == {}
