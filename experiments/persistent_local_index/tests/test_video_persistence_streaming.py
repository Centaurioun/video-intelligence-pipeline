"""Tests for streaming SHA-256 verification (>64 MiB), batched SQLite queries, tamper rejection, and fd cleanup."""
from __future__ import annotations

from dataclasses import replace
import hashlib
import os
from pathlib import Path
import sqlite3

import numpy as np
import pytest

from gate0.canonical_json import canonical_json_bytes
from persistent_local_index import video_persistence as vp
from persistent_local_index.video_persistence import (
    AdmissionDecision,
    AdmissionTrustExpectation,
    VideoBuildSpec,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    open_video_revision,
    publish_video_admission,
    read_admitted_video_revision,
    resume_video_finalization,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ProcessorReceipt,
    ordered_video_window_fingerprint,
)
from vip_fvs.local_semantic import SyntheticEG2Profile
from vip_fvs.video_retrieval import (
    ReadOnlyVectorSequence,
    _score_video_window_snapshot,
)


def _open_fd_count() -> int:
    fd_dir = "/proc/self/fd" if os.path.isdir("/proc/self/fd") else "/dev/fd"
    return len(os.listdir(fd_dir))


def _build_window_and_binding(
    original: dict[str, object],
    idx: int,
) -> tuple[OrderedVideoWindow, str, dict[str, object]]:
    start = idx * 2
    end = start + 2
    frames = (
        OrderedVideoFrame(f"frame-{idx}-0", start, f"{idx + 1:064x}", None),
    )
    window = OrderedVideoWindow(
        source_sha256=original["source_sha256"],
        stream_index=original["stream_index"],
        start_pts=start,
        end_pts_exclusive=end,
        timebase_num=original["timebase_num"],
        timebase_den=original["timebase_den"],
        construction_id=original["construction_id"],
        sampling_policy_id=original["sampling_policy_id"],
        sampling_policy_version=original["sampling_policy_version"],
        frames=frames,
    )
    fingerprint = ordered_video_window_fingerprint(window)
    binding = dict(original["occurrence_bindings"][0])
    binding["temporal_binding_sha256"] = temporal_binding_sha256(
        window_fingerprint=fingerprint,
        occurrence_id=binding["occurrence_id"],
        source_revision_id=binding["source_revision_id"],
        source_sha256=window.source_sha256,
        authorization_ref=binding["authorization_ref"],
        stream_index=window.stream_index,
        start_pts=start,
        end_pts_exclusive=end,
        timebase_num=window.timebase_num,
        timebase_den=window.timebase_den,
    )
    return window, fingerprint, binding


def _build_window_entry(
    original: dict[str, object],
    idx: int,
) -> tuple[dict[str, object], tuple[OrderedVideoWindow, ProcessorReceipt, tuple[dict[str, object], ...]]]:
    window, fingerprint, binding = _build_window_and_binding(original, idx)
    frame = window.frames[0]
    coverage_entry = {
        **original,
        "expected_ordinal": idx,
        "window_fingerprint": fingerprint,
        "start_pts": window.start_pts,
        "end_pts_exclusive": window.end_pts_exclusive,
        "occurrence_bindings": (binding,),
    }
    receipt = ProcessorReceipt(
        window_fingerprint=fingerprint,
        frame_ids=(frame.frame_id,),
        decoded_input_sha256s=(frame.decoded_input_sha256,),
        retained_frame_count=1,
        output_frame_ids=None,
        evidence_scope="preflight",
        processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )
    return coverage_entry, (window, receipt, (binding,))


def _default_unit_vectors(num_windows: int, dimension: int) -> np.ndarray:
    rng = np.random.default_rng(42 + num_windows)
    mat = rng.standard_normal((num_windows, dimension)).astype(np.float32)
    norms = np.linalg.norm(mat.astype(np.float64), axis=1, keepdims=True)
    return (mat / norms).astype(np.float32)


def _admit_sealed_revision(
    paths: vp.VideoRevisionPaths,
    identity: vp.VideoIdentity,
    seal: dict[str, object],
) -> AdmissionTrustExpectation:
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": hashlib.sha256(
            b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00" + canonical_json_bytes(seal)
        ).hexdigest(),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
        "trusted_authorization_ref": "streaming-sha256-test",
    }
    trust = AdmissionTrustExpectation(
        identity.video_generation_id,
        identity.video_revision_id,
        hashlib.sha256(
            b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\x00" + canonical_json_bytes(admission)
        ).hexdigest(),
    )
    publish_video_admission(
        paths,
        seal,
        AdmissionDecision("ADMITTED", "streaming-sha256-test"),
        trust,
    )
    return trust


def _build_admitted_archive(
    root: Path,
    *,
    num_windows: int,
    dimension: int,
    vectors: np.ndarray | None = None,
) -> tuple[vp.VideoRevisionPaths, AdmissionTrustExpectation, np.ndarray]:
    template = VideoBuildSpec.synthetic_fixture(window_start_pts=0)
    original = template.expected_coverage[0]
    entries = [_build_window_entry(original, idx) for idx in range(num_windows)]
    spec = replace(
        template,
        space={**dict(template.space), "dimension": dimension},
        expected_coverage=tuple(coverage for coverage, _ in entries),
    )
    identity = build_video_identity(spec)
    paths = video_revision_paths(
        root, identity.video_generation_id, identity.video_revision_id,
    )
    resolved_vectors = (
        _default_unit_vectors(num_windows, dimension) if vectors is None else vectors
    )
    with open_video_revision(paths, identity, create=True) as store:
        for idx, (_, (window, receipt, bindings)) in enumerate(entries):
            append_video_window(store, window, receipt, bindings, resolved_vectors[idx])
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    trust = _admit_sealed_revision(paths, identity, seal)
    return paths, trust, resolved_vectors


def _synthetic_profile(dimension: int, tolerance: float = 1e-6) -> SyntheticEG2Profile:
    return SyntheticEG2Profile(
        profile_id="video-streaming-test-v1",
        model_identity="synthetic-eg2-model-v1",
        processor_identity="synthetic-eg2-processor-v1",
        encoder_contract_id="synthetic-eg2-joint-window-v1",
        preprocessing_id="synthetic-eg2-preprocess-v1",
        dimension=dimension,
        normalization_tolerance=tolerance,
    )


def _build_large_tie_vectors(num_windows: int, dimension: int) -> np.ndarray:
    vectors = np.zeros((num_windows, dimension), dtype=np.float32)
    for i in range(num_windows):
        vectors[i, i] = 1.0
    vectors[5, :] = 0.0
    vectors[5, 0] = 1.0
    vectors[12, :] = 0.0
    vectors[12, 0] = 1.0
    return vectors


def test_streaming_reader_opens_and_scores_archive_over_64_mib(tmp_path: Path) -> None:
    """Archive exceeding 64 MiB opens via streaming SHA-256 and scores exact top-K hits."""
    dimension = 1048576  # 4 MiB per float32 vector row
    num_windows = 17  # 17 * 4 MiB = 68 MiB > 64 MiB
    paths, trust, _ = _build_admitted_archive(
        tmp_path / "index-over-64m",
        num_windows=num_windows,
        dimension=dimension,
        vectors=_build_large_tie_vectors(num_windows, dimension),
    )
    assert paths.vectors.stat().st_size > 64 * 1024 * 1024

    fds_before = _open_fd_count()
    snapshot = read_admitted_video_revision(paths, trust)
    assert _open_fd_count() == fds_before

    assert len(snapshot.records) == num_windows
    assert isinstance(snapshot.vectors, ReadOnlyVectorSequence)
    matrix = snapshot.vectors.as_float32_matrix()
    assert matrix.shape == (num_windows, dimension)
    assert matrix.flags.writeable is False
    with pytest.raises(ValueError):
        matrix[0, 0] = 0.5

    query = np.zeros((dimension,), dtype=np.float32)
    query[0] = 1.0
    hits = _score_video_window_snapshot(snapshot, query, _synthetic_profile(dimension), top_k=5)
    assert [(h.expected_ordinal, h.vector_row_id, h.score) for h in hits[:3]] == [
        (0, 0, 1.0), (5, 5, 1.0), (12, 12, 1.0),
    ]


def _measure_read_queries(
    paths: vp.VideoRevisionPaths,
    trust: AdmissionTrustExpectation,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[int, vp.AdmittedVideoRevisionSnapshot]:
    real_open = vp._open_video_database_snapshot
    statements: list[str] = []

    def traced_open(fd: int) -> sqlite3.Connection:
        conn = real_open(fd)
        conn.set_trace_callback(statements.append)
        return conn

    monkeypatch.setattr(vp, "_open_video_database_snapshot", traced_open)
    snapshot = read_admitted_video_revision(paths, trust)
    return len(statements), snapshot


def test_batched_sqlite_queries_are_constant_in_window_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """SQLite query count during verification and snapshot loading is O(1), independent of W."""
    paths_small, trust_small, vecs_small = _build_admitted_archive(
        tmp_path / "index-w4", num_windows=4, dimension=8,
    )
    paths_large, trust_large, _ = _build_admitted_archive(
        tmp_path / "index-w32", num_windows=32, dimension=8,
    )
    count_w4, snap_w4 = _measure_read_queries(paths_small, trust_small, monkeypatch)
    count_w32, snap_w32 = _measure_read_queries(paths_large, trust_large, monkeypatch)

    assert count_w4 == count_w32
    assert len(snap_w4.records) == 4
    assert len(snap_w32.records) == 32

    tuple_vectors = tuple(bytes(v) for v in snap_w4.vectors)
    snap_tuple = replace(snap_w4, vectors=tuple_vectors)
    assert vp._authenticated_snapshot_digest(snap_w4) == vp._authenticated_snapshot_digest(snap_tuple)

    profile = _synthetic_profile(8)
    query = vecs_small[2].copy()
    assert _score_video_window_snapshot(snap_w4, query, profile, top_k=4) == (
        _score_video_window_snapshot(snap_tuple, query, profile, top_k=4)
    )


@pytest.mark.parametrize(
    "artifact_attr",
    ("manifest", "database", "vectors", "seal_receipt", "admission_receipt"),
)
def test_tamper_rejection_all_five_sealed_files_and_zero_fd_leaks(
    tmp_path: Path, artifact_attr: str,
) -> None:
    """Mutating a single byte in any of the five sealed files fails closed with zero leaked fds."""
    paths, trust, _ = _build_admitted_archive(
        tmp_path / f"index-tamper-{artifact_attr}", num_windows=6, dimension=8,
    )
    target: Path = getattr(paths, artifact_attr)
    raw = bytearray(target.read_bytes())
    assert len(raw) > 0
    raw[len(raw) // 2] ^= 0x01
    target.write_bytes(bytes(raw))

    fds_before = _open_fd_count()
    with pytest.raises((ValueError, sqlite3.DatabaseError)):
        read_admitted_video_revision(paths, trust)
    fds_after = _open_fd_count()
    assert fds_after == fds_before


@pytest.mark.parametrize("artifact_attr", ("database", "vectors"))
def test_symlink_rejection_and_zero_fd_leaks(
    tmp_path: Path, artifact_attr: str,
) -> None:
    """Replacing a sealed file with a symlink fails closed via O_NOFOLLOW with zero leaked fds."""
    paths, trust, _ = _build_admitted_archive(
        tmp_path / f"index-symlink-{artifact_attr}", num_windows=4, dimension=8,
    )
    target: Path = getattr(paths, artifact_attr)
    relocated = tmp_path / f"relocated-{artifact_attr}"
    target.rename(relocated)
    target.symlink_to(relocated)

    fds_before = _open_fd_count()
    with pytest.raises((OSError, ValueError)):
        read_admitted_video_revision(paths, trust)
    fds_after = _open_fd_count()
    assert fds_after == fds_before


def test_read_only_vector_sequence_slicing_and_indexing() -> None:
    """ReadOnlyVectorSequence supports indexing, negative indices, slicing, equality, and read-only matrix."""
    arr = np.asarray(
        [[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0]],
        dtype="<f4",
    )
    seq = ReadOnlyVectorSequence(arr.tobytes(), row_count=3, dimension=2)
    assert len(seq) == 3
    assert seq[0] == arr[0].tobytes()
    assert seq[-1] == arr[2].tobytes()
    assert seq[1:] == (arr[1].tobytes(), arr[2].tobytes())
    assert seq[0].readonly is True
    matrix = seq.as_float32_matrix()
    assert matrix.flags.writeable is False
    assert np.array_equal(matrix, arr)
    with pytest.raises(IndexError):
        _ = seq[3]
    with pytest.raises(IndexError):
        _ = seq[-4]
