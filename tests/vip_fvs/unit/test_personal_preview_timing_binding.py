"""Unit and contract tests for binding indexing previews and requested-offset fallback labeling."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image
import pytest

from persistent_local_index.video_persistence import (
    VideoBuildSpec,
    build_video_identity,
    temporal_binding_sha256,
)
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint
from vip_fvs.media_presentation_contracts import HitKey, MediaSample, MediaScope, SourceKey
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


def _make_png(color: tuple[int, int, int] = (40, 120, 200), size: tuple[int, int] = (64, 64)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


class _StubWorker:
    def request(self, _request, *, timeout):
        return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767]}}


def _synthetic_prepare_library(raw_png: bytes, *, start_pts: int = 1500, timebase_den: int = 1000):
    """Build a deterministic prepare_library replacement that exercises preview_sink without ffmpeg."""
    frame_sha = hashlib.sha256(raw_png).hexdigest()

    def _fake_prepare(root, inventory, stage, cancelled=lambda: False, *, preview_sink=None):
        entry = inventory.entries[0]
        frame = OrderedVideoFrame(
            frame_id="frame_0000",
            pts=start_pts,
            decoded_input_sha256=frame_sha,
            payload=raw_png,
        )
        window = OrderedVideoWindow(
            source_sha256=entry.sha256,
            stream_index=0,
            start_pts=start_pts,
            end_pts_exclusive=start_pts + 1000,
            timebase_num=1,
            timebase_den=timebase_den,
            construction_id=CONSTRUCTION,
            sampling_policy_id=SAMPLING,
            sampling_policy_version=1,
            frames=(frame,),
        )
        fp = ordered_video_window_fingerprint(window)
        ref = "personal-selected-root-" + root.library_id
        temporal = {
            "stream_index": window.stream_index,
            "start_pts": window.start_pts,
            "end_pts_exclusive": window.end_pts_exclusive,
            "timebase_num": window.timebase_num,
            "timebase_den": window.timebase_den,
        }
        binding = dict(
            occurrence_id=entry.occurrence_id,
            source_revision_id=entry.source_revision_id,
            authorization_ref=ref,
        )
        binding["temporal_binding_sha256"] = temporal_binding_sha256(
            window_fingerprint=fp,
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
                authorization_ref=ref,
            ),
        )
        expected = (
            dict(
                expected_ordinal=0,
                window_fingerprint=fp,
                source_sha256=entry.sha256,
                construction_id=CONSTRUCTION,
                sampling_policy_id=SAMPLING,
                sampling_policy_version=1,
                occurrence_bindings=(binding,),
                **temporal,
            ),
        )
        if preview_sink is not None:
            preview_sink(entry=entry, window=window, frame=frame, raw_bytes=raw_png)
        spec = VideoBuildSpec(
            *production_profile(),
            declared,
            expected,
            qualification_mode="PERSONAL_LOCAL",
        )
        return spec, (VideoWindowUnit(entry, window, (binding,)),)

    return _fake_prepare


def test_rekey_generation_updates_derivative_ids_preserves_timing_and_prunes(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_id = "lib_" + "1" * 32
    raw_png = _make_png()
    cache = PersonalPreviewCache(state, lib_id)

    rec = cache.put_derivative(
        generation_id="pending:job_123",
        source_revision_id="rev_1",
        source_sha256="a" * 64,
        stream_index=0,
        window_fingerprint="b" * 64,
        sample_id="frame_0000",
        pts=500,
        timebase_num=1,
        timebase_den=1000,
        profile="CARD",
        raw_frame_bytes=raw_png,
        timing_basis="SOURCE_NATIVE_PTS",
        requested_position=None,
    )
    old_file = cache.root / rec.rel_path
    assert old_file.is_file()

    new_gen = "c" * 64
    rekeyed = cache.rekey_generation("pending:job_123", new_gen)
    assert rekeyed == 1
    assert not old_file.exists()

    assert cache.find_derivatives(generation_id="pending:job_123", window_fingerprint="b" * 64) == []
    found = cache.find_derivatives(generation_id=new_gen, window_fingerprint="b" * 64)
    assert len(found) == 1
    bound = found[0]
    expected_id = compute_derivative_id(
        library_id=lib_id,
        generation_id=new_gen,
        source_revision_id="rev_1",
        source_sha256="a" * 64,
        stream_index=0,
        window_fingerprint="b" * 64,
        sample_id="frame_0000",
        pts=500,
        timebase_num=1,
        timebase_den=1000,
        profile="CARD",
        render_sha256=rec.render_sha256,
        timing_basis="SOURCE_NATIVE_PTS",
        requested_position=None,
    )
    assert bound.derivative_id == expected_id
    assert bound.generation_id == new_gen
    assert bound.timing_basis == "SOURCE_NATIVE_PTS"
    assert bound.requested_position is None
    assert (cache.root / bound.rel_path).is_file()
    assert cache.get_derivative(bound.derivative_id) is not None


def test_discard_generation_purges_staged_entries_and_files(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_id = "lib_" + "2" * 32
    raw_png = _make_png()
    cache = PersonalPreviewCache(state, lib_id)

    rec = cache.put_derivative(
        generation_id="pending:job_abort",
        source_revision_id="rev_1",
        source_sha256="a" * 64,
        stream_index=0,
        window_fingerprint="b" * 64,
        sample_id="frame_0000",
        pts=0,
        timebase_num=1,
        timebase_den=1000,
        profile="CARD",
        raw_frame_bytes=raw_png,
    )
    assert (cache.root / rec.rel_path).is_file()
    removed = cache.discard_generation("pending:job_abort")
    assert removed == 1
    assert not (cache.root / rec.rel_path).exists()
    assert cache.find_derivatives(generation_id="pending:job_abort", window_fingerprint="b" * 64) == []


def test_delivery_process_binds_previews_and_first_view_hits_cache_without_extract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    (lib_dir / "clip.mp4").write_bytes(b"synthetic-video-bytes-for-indexing-preview-bind")

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, object(), allowed=lib_dir, desktop=True)
    preview_service = PersonalPreviewService(state, service=service)
    service.preview_service = preview_service

    created = service.desktop("library_create", {"path": str(lib_dir)})
    library_id = created["library_id"]
    source = InventoryRoot.create(lib_dir, library_id)
    job = jobs.begin_preparation(library_id)

    raw_png = _make_png((30, 180, 90))
    monkeypatch.setattr(
        "vip_fvs.personal_delivery.prepare_library",
        _synthetic_prepare_library(raw_png, start_pts=1500, timebase_den=1000),
    )

    controller = PersonalModelController(state / "owner.sock", _StubWorker(), production_release())
    try:
        service.process(source, job)
    finally:
        controller.close()

    assert jobs.get(job.job_id).state == "COMPLETE"
    manifest, identity, _snapshot = completed_generation_with_inventory(state / "index", library_id, jobs)
    window = identity.expected_coverage[0]
    binding = window["occurrence_bindings"][0]

    # Staging key must be gone; published manifest.sha256 must hold the bound previews.
    cache = preview_service.cache_for(library_id)
    assert cache.find_derivatives(
        generation_id=f"pending:{job.job_id}", window_fingerprint=window["window_fingerprint"]
    ) == []
    bound_records = cache.find_derivatives(
        generation_id=manifest.sha256, window_fingerprint=window["window_fingerprint"]
    )
    assert {r.profile for r in bound_records} == {"CARD", "SELECTED"}
    assert all(r.timing_basis == "SOURCE_NATIVE_PTS" and r.requested_position is None for r in bound_records)

    # First desktop view must NOT call _extract_on_demand.
    def _fail_extract(*args, **kwargs):
        raise AssertionError("_extract_on_demand should not run on cache hit")

    monkeypatch.setattr(preview_service, "_extract_on_demand", _fail_extract)

    selection_id = (
        f"personal:{library_id}:{manifest.sha256}:{binding['occurrence_id']}:{window['window_fingerprint']}"
    )
    scope = MediaScope(kind="RETAINED_WINDOW", selection_id=selection_id)
    res = preview_service.personal_manifest(scope, limit=8, offset=0)
    assert res["status"] == "OK"
    assert len(res["samples"]) == 2
    for sample in res["samples"]:
        assert sample["media_state"] == "READY"
        assert sample["timing_basis"] == "SOURCE_NATIVE_PTS"
        assert sample["requested_position"] is None
        parsed = MediaSample.from_dict(sample, scope=scope)
        assert parsed.timing_basis == "SOURCE_NATIVE_PTS"

    jobs.close()
    registry.close()


def test_delivery_process_discards_staged_previews_on_failure_and_cancellation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    (lib_dir / "clip.mp4").write_bytes(b"synthetic-video-bytes-for-discard")

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, object(), allowed=lib_dir, desktop=True)
    preview_service = PersonalPreviewService(state, service=service)
    service.preview_service = preview_service

    created = service.desktop("library_create", {"path": str(lib_dir)})
    library_id = created["library_id"]
    source = InventoryRoot.create(lib_dir, library_id)

    raw_png = _make_png((200, 40, 40))
    base_prepare = _synthetic_prepare_library(raw_png)

    # 1. Preparation failure after staging previews
    def _failing_prepare(root, inventory, stage, cancelled=lambda: False, *, preview_sink=None):
        base_prepare(root, inventory, stage, cancelled, preview_sink=preview_sink)
        raise ValueError("DECODE_FAILED")

    monkeypatch.setattr("vip_fvs.personal_delivery.prepare_library", _failing_prepare)
    job_fail = jobs.begin_preparation(library_id)
    service.process(source, job_fail)
    assert jobs.get(job_fail.job_id).state == "FAILED"
    cache = preview_service.cache_for(library_id)
    assert cache._load_manifest() == {}

    # 2. Cancellation after staging previews (queued.state != "QUEUED")
    job_cancel = jobs.begin_preparation(library_id)

    def _cancelling_prepare(root, inventory, stage, cancelled=lambda: False, *, preview_sink=None):
        res = base_prepare(root, inventory, stage, cancelled, preview_sink=preview_sink)
        jobs.transition(job_cancel.job_id, "CANCELLED")
        return res

    monkeypatch.setattr("vip_fvs.personal_delivery.prepare_library", _cancelling_prepare)
    service.process(source, job_cancel)
    assert jobs.get(job_cancel.job_id).state == "CANCELLED"
    assert cache._load_manifest() == {}

    jobs.close()
    registry.close()


@pytest.mark.parametrize(
    "start_pts,timebase_den,expected_seek",
    [
        (0, 1000, 0),
        (1500, 1000, 1.5),
    ],
)
def test_post_eviction_on_demand_fallback_emits_requested_offsets_and_preserves_remaining_card(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    start_pts: int,
    timebase_den: int,
    expected_seek: int | float,
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    (lib_dir / "clip.mp4").write_bytes(b"synthetic-video-bytes-for-fallback")

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, object(), allowed=lib_dir, desktop=True)
    preview_service = PersonalPreviewService(state, service=service)
    service.preview_service = preview_service

    created = service.desktop("library_create", {"path": str(lib_dir)})
    library_id = created["library_id"]
    source = InventoryRoot.create(lib_dir, library_id)
    job = jobs.begin_preparation(library_id)

    raw_png = _make_png((80, 90, 210))
    monkeypatch.setattr(
        "vip_fvs.personal_delivery.prepare_library",
        _synthetic_prepare_library(raw_png, start_pts=start_pts, timebase_den=timebase_den),
    )

    controller = PersonalModelController(state / "owner.sock", _StubWorker(), production_release())
    try:
        service.process(source, job)
    finally:
        controller.close()

    manifest, identity, _snapshot = completed_generation_with_inventory(state / "index", library_id, jobs)
    window = identity.expected_coverage[0]
    binding = window["occurrence_bindings"][0]
    selection_id = (
        f"personal:{library_id}:{manifest.sha256}:{binding['occurrence_id']}:{window['window_fingerprint']}"
    )
    scope = MediaScope(kind="RETAINED_WINDOW", selection_id=selection_id)

    # Mock fast-seek ffmpeg subprocess so this contract test runs deterministically without ffmpeg.
    monkeypatch.setenv("VIP_FFMPEG", "/usr/bin/fake-ffmpeg")
    fallback_png = _make_png((220, 140, 20))
    captured_cmds: list[list[str]] = []

    def _fake_run(cmd, capture_output=True, timeout=15):
        captured_cmds.append(list(cmd))
        return SimpleNamespace(returncode=0, stdout=fallback_png, stderr=b"")

    monkeypatch.setattr("vip_fvs.personal_preview_adapter.subprocess.run", _fake_run)

    # 1. Partial eviction: evict only SELECTED, keep verified CARD.
    cache = preview_service.cache_for(library_id)
    manifest_map = cache._load_manifest()
    selected_key = next(k for k, v in manifest_map.items() if v["profile"] == "SELECTED")
    (cache.root / manifest_map[selected_key]["rel_path"]).unlink()
    manifest_map.pop(selected_key)
    cache._save_manifest(manifest_map)

    res_partial = preview_service.personal_manifest(scope, limit=8, offset=0)
    by_prof = {s["profile"]: s for s in res_partial["samples"]}
    assert by_prof["CARD"]["timing_basis"] == "SOURCE_NATIVE_PTS"
    assert by_prof["CARD"]["requested_position"] is None
    assert by_prof["SELECTED"]["timing_basis"] == "REQUESTED_OFFSETS_NOT_NATIVE_PTS"
    assert by_prof["SELECTED"]["requested_position"] == {
        "requested_start_pts": start_pts,
        "requested_seek_seconds": expected_seek,
    }
    assert len(captured_cmds) == 1
    assert captured_cmds[0].index("-ss") < captured_cmds[0].index("-i")

    # 2. Full eviction: discard everything, verify both CARD and SELECTED emit requested offsets.
    cache.discard_generation(manifest.sha256)
    res_full = preview_service.personal_manifest(scope, limit=8, offset=0)
    assert len(res_full["samples"]) == 2
    for sample in res_full["samples"]:
        assert sample["media_state"] == "READY"
        assert sample["timing_basis"] == "REQUESTED_OFFSETS_NOT_NATIVE_PTS"
        assert sample["requested_position"] == {
            "requested_start_pts": start_pts,
            "requested_seek_seconds": expected_seek,
        }
        parsed = MediaSample.from_dict(sample, scope=scope)
        assert parsed.timing_basis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS"
        assert parsed.requested_position == sample["requested_position"]

    # Verify personal_image works for requested-offset derivatives too.
    card_sample = next(s for s in res_full["samples"] if s["profile"] == "CARD")
    img_res = preview_service.personal_image(scope, card_sample["derivative_id"])
    assert img_res["status"] == "OK"
    assert img_res["sample"]["timing_basis"] == "REQUESTED_OFFSETS_NOT_NATIVE_PTS"

    jobs.close()
    registry.close()


def test_media_presentation_contracts_scope_gated_timing_basis() -> None:
    retained_scope = MediaScope(kind="RETAINED_WINDOW", selection_id="personal:lib:gen:occ:fp")
    source_scope = MediaScope(
        kind="SOURCE",
        source=SourceKey(
            catalog_sha256="a" * 64,
            occurrence_id="occ",
            source_revision_id="rev",
            source_sha256="b" * 64,
            stream_index=0,
        ),
    )
    window_scope = MediaScope(
        kind="WINDOW",
        hit=HitKey(
            query_id="q1",
            query_sha256="1" * 64,
            snapshot_sha256="2" * 64,
            compatibility_sha256="3" * 64,
            generation_id="g1",
            revision_id="r1",
            row_id=0,
            expected_ordinal=0,
            window_fingerprint="4" * 64,
            occurrence_id="occ",
            source_revision_id="rev",
            source_sha256="5" * 64,
            stream_index=0,
            start_pts=0,
            end_pts_exclusive=1000,
            timebase_num=1,
            timebase_den=1000,
        ),
    )
    base_sample = {
        "sample_id": "s1",
        "pts": 500,
        "timebase_num": 1,
        "timebase_den": 1000,
        "timing_basis": "REQUESTED_OFFSETS_NOT_NATIVE_PTS",
        "requested_position": {"requested_start_pts": 500, "requested_seek_seconds": 0.5},
        "media_state": "READY",
        "derivative_id": "deriv-1",
        "profile": "CARD",
        "artifact_sha256": "a" * 64,
        "mime": "image/jpeg",
        "byte_length": 128,
        "width": 64,
        "height": 64,
        "parent_commitment_sha256": "b" * 64,
    }

    # Allowed for RETAINED_WINDOW when requested_position is present and <= 1024 B.
    parsed = MediaSample.from_dict(base_sample, scope=retained_scope)
    assert parsed.timing_basis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS"

    # Rejected if requested_position is missing.
    missing_pos = dict(base_sample, requested_position=None)
    with pytest.raises(ValueError, match="MEDIA_TIMING_BASIS_INVALID"):
        MediaSample.from_dict(missing_pos, scope=retained_scope)

    # Rejected if requested_position exceeds 1,024 serialized bytes.
    oversized_pos = dict(base_sample, requested_position={"pad": "x" * 1100})
    with pytest.raises(ValueError, match="MEDIA_REQUESTED_POSITION_INVALID"):
        MediaSample.from_dict(oversized_pos, scope=retained_scope)

    # Rejected for WINDOW and SOURCE scopes both at from_dict(..., scope=...) and validate_for_scope(...).
    for strict_scope in (window_scope, source_scope):
        with pytest.raises(ValueError, match="MEDIA_TIMING_BASIS_INVALID"):
            MediaSample.from_dict(base_sample, scope=strict_scope)
        with pytest.raises(ValueError, match="MEDIA_TIMING_BASIS_INVALID"):
            parsed.validate_for_scope(strict_scope)

    # Unknown timing_basis is always rejected.
    unknown_basis = dict(base_sample, timing_basis="APPROXIMATE")
    with pytest.raises(ValueError, match="MEDIA_TIMING_BASIS_INVALID"):
        MediaSample.from_dict(unknown_basis, scope=retained_scope)
