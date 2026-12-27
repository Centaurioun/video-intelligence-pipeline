"""Unit and crash-recovery tests for VideoBuildSession, O(1) VideoStore maps, and streaming SHA-256."""
from __future__ import annotations

from dataclasses import replace
import hashlib
from pathlib import Path

import numpy as np
import pytest

from persistent_local_index import video_persistence as vp
from persistent_local_index.video_persistence import (
    VideoBuildSession,
    VideoBuildSpec,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    open_video_revision,
    recover_video_revision,
    resume_video_finalization,
    sha256_file_streaming,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ProcessorReceipt,
    ordered_video_window_fingerprint,
)


def _multi_window_fixture(window_count: int, *, occurrence_count: int = 2):
    template = VideoBuildSpec.synthetic_fixture()
    base_inv = template.declared_inventory[0]
    base_cov = template.expected_coverage[0]
    inventory = tuple(
        {
            **base_inv,
            "inventory_ordinal": idx,
            "occurrence_id": f"occ-{idx}",
            "source_revision_id": f"rev-{idx}",
        }
        for idx in range(occurrence_count)
    )
    expected_coverage = []
    windows = []
    receipts = []
    bindings_list = []
    vectors = []
    for ordinal in range(window_count):
        start_pts = ordinal * 10
        end_pts = start_pts + 10
        frame = OrderedVideoFrame(
            f"frame-{ordinal}",
            start_pts,
            f"{ordinal + 1:064x}",
            None,
        )
        window = OrderedVideoWindow(
            source_sha256=base_cov["source_sha256"],
            stream_index=base_cov["stream_index"],
            start_pts=start_pts,
            end_pts_exclusive=end_pts,
            timebase_num=base_cov["timebase_num"],
            timebase_den=base_cov["timebase_den"],
            construction_id=base_cov["construction_id"],
            sampling_policy_id=base_cov["sampling_policy_id"],
            sampling_policy_version=base_cov["sampling_policy_version"],
            frames=(frame,),
        )
        fingerprint = ordered_video_window_fingerprint(window)
        occ = inventory[ordinal % occurrence_count]
        binding = {
            "occurrence_id": occ["occurrence_id"],
            "source_revision_id": occ["source_revision_id"],
            "authorization_ref": occ["authorization_ref"],
            "temporal_binding_sha256": temporal_binding_sha256(
                window_fingerprint=fingerprint,
                occurrence_id=occ["occurrence_id"],
                source_revision_id=occ["source_revision_id"],
                source_sha256=window.source_sha256,
                authorization_ref=occ["authorization_ref"],
                stream_index=window.stream_index,
                start_pts=start_pts,
                end_pts_exclusive=end_pts,
                timebase_num=window.timebase_num,
                timebase_den=window.timebase_den,
            ),
        }
        expected_coverage.append(
            {
                **base_cov,
                "expected_ordinal": ordinal,
                "window_fingerprint": fingerprint,
                "start_pts": start_pts,
                "end_pts_exclusive": end_pts,
                "occurrence_bindings": (binding,),
            }
        )
        windows.append(window)
        receipts.append(
            ProcessorReceipt(
                window_fingerprint=fingerprint,
                frame_ids=(frame.frame_id,),
                decoded_input_sha256s=(frame.decoded_input_sha256,),
                retained_frame_count=1,
                output_frame_ids=None,
                evidence_scope="preflight",
                processor_tensor_sha256=None,
                model_consumed_tensor_sha256=None,
            )
        )
        bindings_list.append((binding,))
        angle = (ordinal + 1) * 0.13
        vec = np.asarray([np.cos(angle), np.sin(angle)], dtype=np.float32)
        vec = vec / np.linalg.norm(vec.astype(np.float64)).astype(np.float32)
        vectors.append(vec)
    spec = replace(
        template,
        declared_inventory=inventory,
        expected_coverage=tuple(expected_coverage),
    )
    identity = build_video_identity(spec)
    return identity, windows, receipts, bindings_list, vectors


def test_video_store_o1_maps_and_buffered_segment_parity(tmp_path, monkeypatch):
    identity, windows, receipts, bindings_list, vectors = _multi_window_fixture(10, occurrence_count=2)
    base_paths = video_revision_paths(tmp_path / "baseline", identity.video_generation_id, identity.video_revision_id)
    seg_paths = video_revision_paths(tmp_path / "segmented", identity.video_generation_id, identity.video_revision_id)

    with open_video_revision(base_paths, identity, create=True) as store:
        assert len(store.expected_by_fingerprint) == 10
        assert store.last_expected_ordinal_by_occurrence == {"occ-0": 8, "occ-1": 9}
        for window, receipt, bindings, vector in zip(windows, receipts, bindings_list, vectors, strict=True):
            append_video_window(store, window, receipt, bindings, vector)
        begin_video_finalization(store)
    baseline_seal = resume_video_finalization(base_paths, identity)

    mirror_calls = 0
    original_mirror = vp._write_committed_mirror

    def counting_mirror(*args, **kwargs):
        nonlocal mirror_calls
        mirror_calls += 1
        return original_mirror(*args, **kwargs)

    monkeypatch.setattr(vp, "_write_committed_mirror", counting_mirror)
    flushed_batches: list[list[str]] = []
    with open_video_revision(seg_paths, identity, create=True) as store:
        with VideoBuildSession(store, max_windows=4) as session:
            for window, receipt, bindings, vector in zip(windows, receipts, bindings_list, vectors, strict=True):
                committed = session.stage(window, receipt, bindings, vector)
                if committed:
                    flushed_batches.append(committed)
            tail = session.flush()
            if tail:
                flushed_batches.append(tail)
        begin_video_finalization(store)
    segmented_seal = resume_video_finalization(seg_paths, identity)

    assert [len(batch) for batch in flushed_batches] == [4, 4, 2]
    assert mirror_calls == 3
    assert seg_paths.vectors.read_bytes() == base_paths.vectors.read_bytes()
    assert segmented_seal["logical_records_sha256"] == baseline_seal["logical_records_sha256"]
    assert segmented_seal["vector_file_sha256"] == baseline_seal["vector_file_sha256"]
    assert segmented_seal["committed_window_count"] == 10
    assert segmented_seal["committed_vector_bytes"] == baseline_seal["committed_vector_bytes"]


def test_video_build_session_max_vector_bytes_threshold(tmp_path):
    identity, windows, receipts, bindings_list, vectors = _multi_window_fixture(5, occurrence_count=1)
    paths = video_revision_paths(tmp_path / "idx", identity.video_generation_id, identity.video_revision_id)
    flush_sizes: list[int] = []

    with open_video_revision(paths, identity, create=True) as store:
        # 2 float32 values = 8 bytes/vector -> max_vector_bytes=16 flushes every 2 windows
        with VideoBuildSession(store, max_windows=128, max_vector_bytes=16) as session:
            for window, receipt, bindings, vector in zip(windows, receipts, bindings_list, vectors, strict=True):
                committed = session.stage(window, receipt, bindings, vector)
                if committed:
                    flush_sizes.append(len(committed))
            tail = session.flush()
            if tail:
                flush_sizes.append(len(tail))
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    assert flush_sizes == [2, 2, 1]
    assert seal["committed_window_count"] == 5


@pytest.mark.parametrize("fault_point", ["vector_fsynced", "sqlite_committed"])
def test_video_build_session_crash_recovery_mid_segment(tmp_path, fault_point):
    identity, windows, receipts, bindings_list, vectors = _multi_window_fixture(6, occurrence_count=2)
    paths = video_revision_paths(tmp_path / "crash", identity.video_generation_id, identity.video_revision_id)
    ref_paths = video_revision_paths(tmp_path / "ref", identity.video_generation_id, identity.video_revision_id)

    with open_video_revision(ref_paths, identity, create=True) as store:
        for window, receipt, bindings, vector in zip(windows, receipts, bindings_list, vectors, strict=True):
            append_video_window(store, window, receipt, bindings, vector)
        begin_video_finalization(store)
    ref_seal = resume_video_finalization(ref_paths, identity)

    flush_count = 0

    def fault_hook(stage: str) -> None:
        nonlocal flush_count
        if stage == "vector_fsynced":
            flush_count += 1
        if stage == fault_point and flush_count == 2:
            raise RuntimeError(f"SIMULATED_CRASH_{fault_point}")

    with open_video_revision(paths, identity, create=True) as store:
        store.fault_hook = fault_hook
        with pytest.raises(RuntimeError, match=f"SIMULATED_CRASH_{fault_point}"):
            with VideoBuildSession(store, max_windows=3) as session:
                for window, receipt, bindings, vector in zip(windows, receipts, bindings_list, vectors, strict=True):
                    session.stage(window, receipt, bindings, vector)

    with open_video_revision(paths, identity, create=False) as store:
        rows, committed_bytes = recover_video_revision(store)
        expected_after_recovery = 3 if fault_point == "vector_fsynced" else 6
        assert rows == expected_after_recovery
        assert committed_bytes == expected_after_recovery * 8
        assert paths.vectors.stat().st_size == committed_bytes
        with VideoBuildSession(store, max_windows=3) as session:
            for idx in range(rows, len(windows)):
                session.stage(windows[idx], receipts[idx], bindings_list[idx], vectors[idx])
            session.flush()
        begin_video_finalization(store)
    recovered_seal = resume_video_finalization(paths, identity)
    assert recovered_seal["logical_records_sha256"] == ref_seal["logical_records_sha256"]
    assert paths.vectors.read_bytes() == ref_paths.vectors.read_bytes()


def test_begin_video_finalization_rejects_unflushed_buffer(tmp_path):
    identity, windows, receipts, bindings_list, vectors = _multi_window_fixture(2, occurrence_count=1)
    paths = video_revision_paths(tmp_path / "unflushed", identity.video_generation_id, identity.video_revision_id)

    with open_video_revision(paths, identity, create=True) as store:
        with VideoBuildSession(store, max_windows=4) as session:
            assert session.stage(windows[0], receipts[0], bindings_list[0], vectors[0]) == []
            assert session.buffered_count == 1
            with pytest.raises(ValueError, match="VIDEO_BUILD_SESSION_UNFLUSHED_BUFFER"):
                begin_video_finalization(store)
        # Exiting normally without flush still leaves store refusing finalization until recovery
        with pytest.raises(ValueError, match="VIDEO_BUILD_SESSION_UNFLUSHED_BUFFER"):
            begin_video_finalization(store)
        rows, _ = recover_video_revision(store)
        assert rows == 0
        with VideoBuildSession(store, max_windows=4) as session:
            for window, receipt, bindings, vector in zip(windows, receipts, bindings_list, vectors, strict=True):
                session.stage(window, receipt, bindings, vector)
            flushed = session.flush()
            assert len(flushed) == 2
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    assert seal["committed_window_count"] == 2


def test_stage_validation_failure_does_not_mutate_buffer(tmp_path):
    identity, windows, receipts, bindings_list, vectors = _multi_window_fixture(2, occurrence_count=1)
    paths = video_revision_paths(tmp_path / "invalid", identity.video_generation_id, identity.video_revision_id)

    with open_video_revision(paths, identity, create=True) as store:
        with VideoBuildSession(store, max_windows=4) as session:
            assert session.stage(windows[0], receipts[0], bindings_list[0], vectors[0]) == []
            bad_vector = np.asarray([0.0, 0.0], dtype=np.float32)
            with pytest.raises(ValueError, match="VIDEO_VECTOR_NORM_INVALID"):
                session.stage(windows[1], receipts[1], bindings_list[1], bad_vector)
            assert session.buffered_count == 1
            assert session.stage(windows[1], receipts[1], bindings_list[1], vectors[1]) == []
            committed = session.flush()
            assert len(committed) == 2
        begin_video_finalization(store)


def test_periodic_passive_wal_checkpoint_bounds_wal_growth(tmp_path, monkeypatch):
    from persistent_local_index import _video_build_session as vbs

    identity, windows, receipts, bindings_list, vectors = _multi_window_fixture(120, occurrence_count=4)
    paths = video_revision_paths(tmp_path / "wal", identity.video_generation_id, identity.video_revision_id)
    wal_path = Path(str(paths.database) + "-wal")
    observed_wal_sizes: list[int] = []
    checkpoint_calls = 0
    original_checkpoint = vbs.maybe_passive_wal_checkpoint

    def counted_checkpoint(store, threshold_bytes):
        nonlocal checkpoint_calls
        ran = original_checkpoint(store, threshold_bytes)
        if ran:
            checkpoint_calls += 1
        return ran

    monkeypatch.setattr(vbs, "maybe_passive_wal_checkpoint", counted_checkpoint)

    with open_video_revision(paths, identity, create=True) as store:
        with VideoBuildSession(store, max_windows=20) as session:
            session.wal_checkpoint_threshold_bytes = 4096
            for window, receipt, bindings, vector in zip(windows, receipts, bindings_list, vectors, strict=True):
                committed = session.stage(window, receipt, bindings, vector)
                if committed and wal_path.exists():
                    observed_wal_sizes.append(wal_path.stat().st_size)
            session.flush()
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    assert seal["committed_window_count"] == 120
    assert checkpoint_calls == 6
    assert observed_wal_sizes
    # PASSIVE checkpoint resets WAL write head in-place so the sidecar does not grow across segments
    assert max(observed_wal_sizes) == observed_wal_sizes[0]


@pytest.mark.parametrize("size", [0, 137, 1024 * 1024, (2 * 1024 * 1024) + 777])
def test_sha256_file_streaming_matches_read_bytes(tmp_path, size):
    target = tmp_path / f"payload-{size}.bin"
    rng = np.random.default_rng(size + 7)
    data = rng.bytes(size)
    target.write_bytes(data)
    assert sha256_file_streaming(target) == hashlib.sha256(data).hexdigest()


def test_sha256_file_streaming_rejects_invalid_chunk_size(tmp_path):
    target = tmp_path / "empty.bin"
    target.write_bytes(b"")
    with pytest.raises(ValueError, match="SHA256_CHUNK_BYTES_INVALID"):
        sha256_file_streaming(target, chunk_bytes=0)
