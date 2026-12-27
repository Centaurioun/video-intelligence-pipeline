from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from dataclasses import replace
from pathlib import Path
from types import MappingProxyType

import numpy as np
import pytest

from persistent_local_index import video_persistence as vp
from persistent_local_index.video_persistence import (
    AdmissionDecision,
    AdmissionTrustExpectation,
    MappedVideoVectorSequence,
    VideoBuildSpec,
    _authenticated_snapshot_digest,
    _domain_sha,
    _logical_records_sha256,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    canonical_json_bytes,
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
from vip_fvs.video_retrieval import _score_video_window_snapshot

_SOURCE_SHA = "a" * 64


def _open_fd_count() -> int:
    return len(os.listdir("/proc/self/fd"))


def _make_unit_vector(dimension: int, hot_index: int) -> np.ndarray:
    vec = np.zeros(dimension, dtype=np.float32)
    vec[hot_index] = np.float32(1.0)
    return vec


def _make_test_profile(prefix: str, dimension: int) -> SyntheticEG2Profile:
    return SyntheticEG2Profile(
        profile_id=f"vip07-{prefix}-test-d{dimension}-v1",
        model_identity=f"vip07-{prefix}-model-v1",
        processor_identity=f"vip07-{prefix}-processor-v1",
        encoder_contract_id=f"vip07-{prefix}-encoder-v1",
        preprocessing_id=f"vip07-{prefix}-preprocess-v1",
        dimension=dimension,
        normalization_tolerance=1e-6,
        runtime_identity=f"vip07-{prefix}-runtime-v1",
    )


def _make_window_and_coverage(
    profile: SyntheticEG2Profile, idx: int, frame_digest: str,
) -> tuple[OrderedVideoWindow, dict[str, object], ProcessorReceipt]:
    start_pts, end_pts = idx * 2, idx * 2 + 2
    frame_id = f"frame-{idx}"
    frame = OrderedVideoFrame(frame_id, start_pts, frame_digest, None)
    window = OrderedVideoWindow(
        source_sha256=_SOURCE_SHA, stream_index=0, start_pts=start_pts,
        end_pts_exclusive=end_pts, timebase_num=1, timebase_den=30,
        construction_id=profile.window_construction_id,
        sampling_policy_id=profile.sampling_policy_id,
        sampling_policy_version=profile.sampling_policy_version,
        frames=(frame,),
    )
    fp = ordered_video_window_fingerprint(window)
    binding = {
        "occurrence_id": "synthetic-occurrence-0",
        "source_revision_id": "synthetic-source-revision-0",
        "authorization_ref": "synthetic-authorization-0",
        "temporal_binding_sha256": temporal_binding_sha256(
            window_fingerprint=fp, occurrence_id="synthetic-occurrence-0",
            source_revision_id="synthetic-source-revision-0", source_sha256=_SOURCE_SHA,
            authorization_ref="synthetic-authorization-0", stream_index=0,
            start_pts=start_pts, end_pts_exclusive=end_pts, timebase_num=1, timebase_den=30,
        ),
    }
    coverage = {
        "expected_ordinal": idx, "window_fingerprint": fp, "source_sha256": _SOURCE_SHA,
        "stream_index": 0, "start_pts": start_pts, "end_pts_exclusive": end_pts,
        "timebase_num": 1, "timebase_den": 30,
        "construction_id": profile.window_construction_id,
        "sampling_policy_id": profile.sampling_policy_id,
        "sampling_policy_version": profile.sampling_policy_version,
        "occurrence_bindings": (binding,),
    }
    receipt = ProcessorReceipt(fp, (frame_id,), (frame_digest,), 1, None, "preflight", None, None)
    return window, coverage, receipt


def _make_build_spec(
    profile: SyntheticEG2Profile, expected_coverage: list[dict[str, object]], revision_id: str,
) -> VideoBuildSpec:
    inventory = ({
        "inventory_ordinal": 0,
        "occurrence_id": "synthetic-occurrence-0",
        "source_revision_id": "synthetic-source-revision-0",
        "source_sha256": _SOURCE_SHA,
        "authorization_ref": "synthetic-authorization-0",
    },)
    space = {
        "schema_id": "vip07.video-space.v1", "representation_kind": "VIDEO_WINDOW",
        "model_identity": profile.model_identity, "processor_identity": profile.processor_identity,
        "encoder_contract_id": profile.encoder_contract_id, "d01_fingerprint": profile.d01_fingerprint,
        "dimension": profile.dimension, "dtype": "<f4",
        "normalization_tolerance": profile.normalization_tolerance,
    }
    policy = {
        "schema_id": "vip07.video-policy.v1",
        "window_construction_id": profile.window_construction_id,
        "sampling_policy_id": profile.sampling_policy_id,
        "sampling_policy_version": profile.sampling_policy_version,
        "preprocessing_id": profile.preprocessing_id,
        "stream_selection_policy_id": profile.stream_selection_policy_id,
        "source_time_policy_id": profile.source_time_policy_id,
    }
    return VideoBuildSpec(
        space=space, policy=policy, runtime_identity=profile.profile_fingerprint,
        declared_inventory=inventory, expected_coverage=tuple(expected_coverage),
        revision_id=revision_id, qualification_mode="SYNTHETIC",
    )


def _seal_and_admit(paths, identity, auth_ref: str) -> AdmissionTrustExpectation:
    seal = resume_video_finalization(paths, identity)
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": _domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_json_bytes(seal)),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
        "trusted_authorization_ref": auth_ref,
    }
    trust = AdmissionTrustExpectation(
        identity.video_generation_id, identity.video_revision_id,
        _domain_sha(b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\x00", canonical_json_bytes(admission)),
        expected_qualification_mode="SYNTHETIC",
    )
    publish_video_admission(paths, seal, AdmissionDecision("ADMITTED", auth_ref), trust)
    return trust


def _build_synthetic_admitted_archive(index_root: Path, *, num_windows: int, dimension: int = 8):
    profile = _make_test_profile("streaming", dimension)
    windows, coverage, receipts = [], [], []
    for idx in range(num_windows):
        digest = hashlib.sha256(f"decoded-{idx}".encode("ascii")).hexdigest()
        win, cov, rec = _make_window_and_coverage(profile, idx, digest)
        windows.append(win)
        coverage.append(cov)
        receipts.append(rec)
    spec = _make_build_spec(profile, coverage, "123e4567-e89b-42d3-a456-426614174000")
    identity = build_video_identity(spec)
    paths = video_revision_paths(index_root, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        for idx in range(num_windows):
            vec = _make_unit_vector(dimension, idx % dimension)
            append_video_window(store, windows[idx], receipts[idx], coverage[idx]["occurrence_bindings"], vec)
        begin_video_finalization(store)
    trust = _seal_and_admit(paths, identity, "streaming-synthetic-trust")
    return profile, identity, paths, trust


def _make_bulk_row_payloads(
    profile: SyntheticEG2Profile, idx: int, coverage: dict[str, object], vec_sha: str,
) -> tuple[tuple, tuple, tuple, tuple]:
    start_pts, end_pts = idx * 2, idx * 2 + 2
    frame_id, frame_digest = f"frame-{idx}", f"{idx:064x}"
    fp = coverage["window_fingerprint"]
    binding = coverage["occurrence_bindings"][0]
    meta_bytes = canonical_json_bytes({
        "schema_id": "vip07.video-window-metadata.v1", "source_sha256": _SOURCE_SHA,
        "stream_index": 0, "start_pts": start_pts, "end_pts_exclusive": end_pts,
        "timebase_num": 1, "timebase_den": 30,
        "construction_id": profile.window_construction_id,
        "sampling_policy_id": profile.sampling_policy_id,
        "sampling_policy_version": profile.sampling_policy_version,
        "window_fingerprint": fp,
        "frames": [{"ordinal": 0, "frame_id": frame_id, "pts": start_pts, "decoded_input_sha256": frame_digest}],
    })
    meta_sha = _domain_sha(b"VIP07:VIDEO-WINDOW-METADATA:v1\x00", meta_bytes)
    receipt_bytes = canonical_json_bytes({
        "schema_id": "vip07.video-processor-receipt.v1", "window_fingerprint": fp,
        "frame_ids": [frame_id], "decoded_input_sha256s": [frame_digest],
        "retained_frame_count": 1, "output_frame_ids": None, "evidence_scope": "preflight",
        "processor_tensor_sha256": None, "model_consumed_tensor_sha256": None,
    })
    receipt_sha = _domain_sha(b"VIP07:VIDEO-PROCESSOR-RECEIPT:v1\x00", receipt_bytes)
    return (
        (idx, fp, meta_bytes, meta_sha, vec_sha, receipt_sha),
        (idx, 0, frame_id, start_pts, frame_digest),
        (idx, binding["occurrence_id"], binding["source_revision_id"],
         binding["authorization_ref"], binding["temporal_binding_sha256"]),
        (idx, "vip07.video-processor-receipt.v1", receipt_sha, receipt_bytes, "preflight", 1),
    )


def _bulk_insert_rows(conn: sqlite3.Connection, rows_bundle: tuple, coverage: list[dict[str, object]], committed_bytes: int) -> None:
    window_rows, frame_rows, occ_rows, receipt_rows = rows_bundle
    num_windows = len(coverage)
    conn.execute("BEGIN IMMEDIATE")
    conn.executemany("INSERT INTO video_windows VALUES (?,?,?,?,?,?)", window_rows)
    conn.executemany("INSERT INTO video_window_frames VALUES (?,?,?,?,?)", frame_rows)
    conn.executemany("INSERT INTO video_window_occurrences VALUES (?,?,?,?,?)", occ_rows)
    conn.executemany("INSERT INTO video_processor_receipts VALUES (?,?,?,?,?,?)", receipt_rows)
    conn.execute("UPDATE video_execution_outcomes SET status='COMMITTED' WHERE subject_kind='OCCURRENCE'")
    conn.executemany(
        "UPDATE video_execution_outcomes SET status='COMMITTED',vector_row_id=? "
        "WHERE subject_kind='WINDOW' AND subject_id=?",
        [(idx, coverage[idx]["window_fingerprint"]) for idx in range(num_windows)],
    )
    conn.execute(
        "UPDATE video_generation_state SET committed_window_count=?,committed_vector_bytes=? WHERE singleton=1",
        (num_windows, committed_bytes),
    )
    conn.execute("COMMIT")


def _write_basis_vectors(vectors_path: Path, num_windows: int, basis_bytes: list[bytes]) -> None:
    with vectors_path.open("wb") as vf:
        for idx in range(num_windows):
            vf.write(basis_bytes[0 if idx in (7, 42) else (1 + (idx % 3))])


def _build_large_admitted_archive_fast(index_root: Path, *, num_windows: int, dimension: int):
    """Build a >64 MiB valid sealed+admitted synthetic archive directly via bulk SQLite + file writes."""
    profile = _make_test_profile("large", dimension)
    basis = [_make_unit_vector(dimension, i) for i in range(4)]
    basis_bytes = [v.tobytes(order="C") for v in basis]
    basis_sha = [_domain_sha(b"VIP07:VIDEO-WINDOW-VECTOR:v1\x00", b) for b in basis_bytes]
    coverage, win_rows, frm_rows, occ_rows, rec_rows = [], [], [], [], []
    for idx in range(num_windows):
        _, cov, _ = _make_window_and_coverage(profile, idx, f"{idx:064x}")
        slot = 0 if idx in (7, 42) else (1 + (idx % 3))
        w_row, f_row, o_row, r_row = _make_bulk_row_payloads(profile, idx, cov, basis_sha[slot])
        coverage.append(cov)
        win_rows.append(w_row)
        frm_rows.append(f_row)
        occ_rows.append(o_row)
        rec_rows.append(r_row)
    identity = build_video_identity(_make_build_spec(profile, coverage, "223e4567-e89b-42d3-a456-426614174000"))
    paths = video_revision_paths(index_root, identity.video_generation_id, identity.video_revision_id)
    committed_bytes = num_windows * dimension * 4
    with open_video_revision(paths, identity, create=True) as store:
        _write_basis_vectors(paths.vectors, num_windows, basis_bytes)
        _bulk_insert_rows(store.require_writer(), (win_rows, frm_rows, occ_rows, rec_rows), coverage, committed_bytes)
        vp._write_committed_mirror(paths, identity, num_windows, committed_bytes)
        begin_video_finalization(store)
    trust = _seal_and_admit(paths, identity, "large-synthetic-trust")
    return profile, identity, paths, trust, basis[0]


def _decode_json_blobs(row: sqlite3.Row) -> dict[str, object]:
    item = dict(row)
    for key in ("metadata_json", "canonical_json"):
        if key in item and isinstance(item[key], bytes):
            item[key] = json.loads(item[key].decode("utf-8"))
    return item


def _compute_reference_logical_records_sha256(conn: sqlite3.Connection) -> str:
    queries = (
        ("declared_inventory", "SELECT * FROM video_source_inventory ORDER BY inventory_ordinal"),
        ("execution_outcomes", "SELECT * FROM video_execution_outcomes ORDER BY outcome_ordinal"),
        ("windows", "SELECT * FROM video_windows ORDER BY vector_row_id"),
        ("window_frames", "SELECT * FROM video_window_frames ORDER BY vector_row_id,ordinal"),
        ("occurrence_bindings", "SELECT * FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id"),
        ("processor_receipts", "SELECT * FROM video_processor_receipts ORDER BY vector_row_id"),
    )
    ref_records = {name: [_decode_json_blobs(row) for row in conn.execute(sql)] for name, sql in queries}
    exp_cov = []
    for row in conn.execute("SELECT * FROM video_expected_windows ORDER BY expected_ordinal"):
        item = dict(row)
        item["occurrence_bindings"] = [
            dict(b) for b in conn.execute(
                "SELECT occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
                "FROM video_expected_occurrences WHERE expected_ordinal=? ORDER BY occurrence_id",
                (row["expected_ordinal"],),
            )
        ]
        exp_cov.append(item)
    ref_records["expected_coverage"] = exp_cov
    return _domain_sha(b"VIP07:VIDEO-LOGICAL-RECORDS:v1\x00", canonical_json_bytes(ref_records))


def _count_snapshot_open_queries(monkeypatch, paths, trust) -> int:
    original_open = vp._open_video_database_snapshot
    statements: list[str] = []

    def traced_open(fd: int) -> sqlite3.Connection:
        conn = original_open(fd)
        conn.set_trace_callback(statements.append)
        return conn

    monkeypatch.setattr(vp, "_open_video_database_snapshot", traced_open)
    with read_admitted_video_revision(paths, trust):
        pass
    return len(statements)


def test_admitted_archive_exceeding_64_mib_opens_with_readonly_mmap_and_exact_top_k(tmp_path: Path):
    # 520 * 32768 * 4 = 68,157,440 bytes (> 64 MiB).
    profile, _, paths, trust, query_vec = _build_large_admitted_archive_fast(
        tmp_path / "index", num_windows=520, dimension=32768,
    )
    assert paths.vectors.stat().st_size > 64 * 1024 * 1024
    fds_before = _open_fd_count()
    snapshot = read_admitted_video_revision(paths, trust)
    try:
        assert isinstance(snapshot.vectors, MappedVideoVectorSequence)
        assert snapshot.vectors.backing_kind == "mmap"
        arr = snapshot.vectors.as_float32_array()
        assert arr.shape == (520, 32768) and arr.dtype == np.dtype("<f4") and arr.flags.writeable is False
        del arr
        assert len(snapshot.records) == len(snapshot.vectors) == 520
        assert snapshot.vectors[7] == query_vec.astype("<f4").tobytes()
        assert len(snapshot.vectors[5:8]) == 3
        hits = _score_video_window_snapshot(snapshot, query_vec, profile, top_k=5)
        assert [(h.expected_ordinal, h.vector_row_id) for h in hits[:2]] == [(7, 7), (42, 42)]
        assert hits[0].score == pytest.approx(1.0) and hits[1].score == pytest.approx(1.0)
        assert hits[2].score == pytest.approx(0.0) and hits[2].expected_ordinal == 0
    finally:
        snapshot.close()
    assert snapshot.vectors.closed is True
    assert _open_fd_count() == fds_before


def test_batched_sqlite_queries_are_o1_and_preserve_logical_records_sha256_parity(tmp_path: Path, monkeypatch):
    _, _, paths_small, trust_small = _build_synthetic_admitted_archive(tmp_path / "small", num_windows=4)
    _, _, paths_medium, trust_medium = _build_synthetic_admitted_archive(tmp_path / "medium", num_windows=40)
    small_queries = _count_snapshot_open_queries(monkeypatch, paths_small, trust_small)
    medium_queries = _count_snapshot_open_queries(monkeypatch, paths_medium, trust_medium)
    assert small_queries == medium_queries
    assert small_queries < 60
    conn = sqlite3.connect(f"file:{paths_medium.database}?mode=ro&immutable=1", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        assert _logical_records_sha256(conn) == _compute_reference_logical_records_sha256(conn)
    finally:
        conn.close()


@pytest.mark.parametrize("artifact", ("manifest", "database", "vectors", "seal", "admission"))
def test_tampering_any_sealed_file_fails_closed_with_zero_leaked_fds(tmp_path: Path, artifact: str):
    _, _, paths, trust = _build_synthetic_admitted_archive(tmp_path / "index", num_windows=4)
    target = {
        "manifest": paths.manifest, "database": paths.database, "vectors": paths.vectors,
        "seal": paths.seal_receipt, "admission": paths.admission_receipt,
    }[artifact]
    raw = target.read_bytes()
    target.write_bytes(bytes([raw[0] ^ 0xFF]) + raw[1:])
    fds_before = _open_fd_count()
    with pytest.raises((ValueError, sqlite3.DatabaseError)):
        read_admitted_video_revision(paths, trust)
    assert _open_fd_count() == fds_before


def test_symlink_artifact_rejected_with_zero_leaked_fds(tmp_path: Path):
    _, _, paths, trust = _build_synthetic_admitted_archive(tmp_path / "index", num_windows=2)
    real_target = tmp_path / "decoy_vectors.f32"
    real_target.write_bytes(paths.vectors.read_bytes())
    paths.vectors.unlink()
    paths.vectors.symlink_to(real_target)
    fds_before = _open_fd_count()
    with pytest.raises((OSError, ValueError)):
        read_admitted_video_revision(paths, trust)
    assert _open_fd_count() == fds_before


def test_authenticated_snapshot_digest_is_commitment_based_and_detects_tamper(tmp_path: Path):
    _, _, paths, trust = _build_synthetic_admitted_archive(tmp_path / "index", num_windows=4)
    with read_admitted_video_revision(paths, trust) as snapshot:
        assert snapshot.authentication_sha256 == _authenticated_snapshot_digest(snapshot)
        mutated_commitments = replace(
            snapshot, artifact_commitments=MappingProxyType({**dict(snapshot.artifact_commitments), "vectors": "0" * 64}),
        )
        assert _authenticated_snapshot_digest(mutated_commitments) != snapshot.authentication_sha256
        mutated_logical = replace(
            snapshot, seal=MappingProxyType({**dict(snapshot.seal), "logical_records_sha256": "f" * 64}),
        )
        assert _authenticated_snapshot_digest(mutated_logical) != snapshot.authentication_sha256
