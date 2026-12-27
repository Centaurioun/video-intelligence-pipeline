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


def _open_fd_count() -> int:
    return len(os.listdir("/proc/self/fd"))


def _make_unit_vector(dimension: int, hot_index: int, secondary_weight: float = 0.0) -> np.ndarray:
    vec = np.zeros(dimension, dtype=np.float32)
    if secondary_weight != 0.0:
        vec[0] = np.float32(secondary_weight)
        vec[hot_index] = np.float32(1.0)
        vec = (vec.astype(np.float64) / np.linalg.norm(vec.astype(np.float64))).astype(np.float32)
    else:
        vec[hot_index] = np.float32(1.0)
    return vec


def _build_synthetic_admitted_archive(
    index_root: Path,
    *,
    num_windows: int,
    dimension: int = 8,
    vectors: list[np.ndarray] | None = None,
):
    profile = SyntheticEG2Profile(
        profile_id=f"vip07-streaming-test-d{dimension}-v1",
        model_identity="vip07-streaming-model-v1",
        processor_identity="vip07-streaming-processor-v1",
        encoder_contract_id="vip07-streaming-encoder-v1",
        preprocessing_id="vip07-streaming-preprocess-v1",
        dimension=dimension,
        normalization_tolerance=1e-6,
        runtime_identity="vip07-streaming-runtime-v1",
    )
    source_sha = "a" * 64
    inventory = (
        {
            "inventory_ordinal": 0,
            "occurrence_id": "synthetic-occurrence-0",
            "source_revision_id": "synthetic-source-revision-0",
            "source_sha256": source_sha,
            "authorization_ref": "synthetic-authorization-0",
        },
    )
    windows: list[OrderedVideoWindow] = []
    receipts: list[ProcessorReceipt] = []
    expected_coverage: list[dict[str, object]] = []
    for idx in range(num_windows):
        start_pts = idx * 2
        end_pts = start_pts + 2
        frame_id = f"frame-{idx}"
        frame_digest = hashlib.sha256(f"decoded-{idx}".encode("ascii")).hexdigest()
        frame = OrderedVideoFrame(frame_id, start_pts, frame_digest, None)
        window = OrderedVideoWindow(
            source_sha256=source_sha,
            stream_index=0,
            start_pts=start_pts,
            end_pts_exclusive=end_pts,
            timebase_num=1,
            timebase_den=30,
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
                window_fingerprint=fp,
                occurrence_id="synthetic-occurrence-0",
                source_revision_id="synthetic-source-revision-0",
                source_sha256=source_sha,
                authorization_ref="synthetic-authorization-0",
                stream_index=0,
                start_pts=start_pts,
                end_pts_exclusive=end_pts,
                timebase_num=1,
                timebase_den=30,
            ),
        }
        expected_coverage.append({
            "expected_ordinal": idx,
            "window_fingerprint": fp,
            "source_sha256": source_sha,
            "stream_index": 0,
            "start_pts": start_pts,
            "end_pts_exclusive": end_pts,
            "timebase_num": 1,
            "timebase_den": 30,
            "construction_id": profile.window_construction_id,
            "sampling_policy_id": profile.sampling_policy_id,
            "sampling_policy_version": profile.sampling_policy_version,
            "occurrence_bindings": (binding,),
        })
        windows.append(window)
        receipts.append(ProcessorReceipt(fp, (frame_id,), (frame_digest,), 1, None, "preflight", None, None))

    space = {
        "schema_id": "vip07.video-space.v1",
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": profile.model_identity,
        "processor_identity": profile.processor_identity,
        "encoder_contract_id": profile.encoder_contract_id,
        "d01_fingerprint": profile.d01_fingerprint,
        "dimension": dimension,
        "dtype": "<f4",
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
    spec = VideoBuildSpec(
        space=space,
        policy=policy,
        runtime_identity=profile.profile_fingerprint,
        declared_inventory=inventory,
        expected_coverage=tuple(expected_coverage),
        revision_id="123e4567-e89b-42d3-a456-426614174000",
        qualification_mode="SYNTHETIC",
    )
    identity = build_video_identity(spec)
    paths = video_revision_paths(index_root, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        for idx in range(num_windows):
            vec = (
                vectors[idx]
                if vectors is not None
                else _make_unit_vector(dimension, idx % dimension)
            )
            append_video_window(
                store,
                windows[idx],
                receipts[idx],
                expected_coverage[idx]["occurrence_bindings"],
                vec,
            )
        begin_video_finalization(store)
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
        "trusted_authorization_ref": "streaming-synthetic-trust",
    }
    trust = AdmissionTrustExpectation(
        identity.video_generation_id,
        identity.video_revision_id,
        _domain_sha(b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\x00", canonical_json_bytes(admission)),
        expected_qualification_mode="SYNTHETIC",
    )
    publish_video_admission(
        paths, seal, AdmissionDecision("ADMITTED", "streaming-synthetic-trust"), trust,
    )
    return profile, identity, paths, trust


def _build_large_admitted_archive_fast(index_root: Path, *, num_windows: int, dimension: int):
    """Build a >64 MiB valid sealed+admitted synthetic archive directly via bulk SQLite + file writes."""
    profile = SyntheticEG2Profile(
        profile_id=f"vip07-large-test-d{dimension}-v1",
        model_identity="vip07-large-model-v1",
        processor_identity="vip07-large-processor-v1",
        encoder_contract_id="vip07-large-encoder-v1",
        preprocessing_id="vip07-large-preprocess-v1",
        dimension=dimension,
        normalization_tolerance=1e-6,
        runtime_identity="vip07-large-runtime-v1",
    )
    source_sha = "a" * 64
    inventory = (
        {
            "inventory_ordinal": 0,
            "occurrence_id": "synthetic-occurrence-0",
            "source_revision_id": "synthetic-source-revision-0",
            "source_sha256": source_sha,
            "authorization_ref": "synthetic-authorization-0",
        },
    )
    expected_coverage: list[dict[str, object]] = []
    window_rows = []
    frame_rows = []
    occ_rows = []
    receipt_rows = []
    # Pre-build a small pool of normalized basis vectors for fast >64 MiB construction.
    basis = [_make_unit_vector(dimension, i) for i in range(4)]
    basis_bytes = [v.tobytes(order="C") for v in basis]
    basis_sha = [_domain_sha(b"VIP07:VIDEO-WINDOW-VECTOR:v1\x00", b) for b in basis_bytes]

    for idx in range(num_windows):
        start_pts = idx * 2
        end_pts = start_pts + 2
        frame_id = f"frame-{idx}"
        frame_digest = f"{idx:064x}"
        frame = OrderedVideoFrame(frame_id, start_pts, frame_digest, None)
        window = OrderedVideoWindow(
            source_sha256=source_sha,
            stream_index=0,
            start_pts=start_pts,
            end_pts_exclusive=end_pts,
            timebase_num=1,
            timebase_den=30,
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
                window_fingerprint=fp,
                occurrence_id="synthetic-occurrence-0",
                source_revision_id="synthetic-source-revision-0",
                source_sha256=source_sha,
                authorization_ref="synthetic-authorization-0",
                stream_index=0,
                start_pts=start_pts,
                end_pts_exclusive=end_pts,
                timebase_num=1,
                timebase_den=30,
            ),
        }
        expected_coverage.append({
            "expected_ordinal": idx,
            "window_fingerprint": fp,
            "source_sha256": source_sha,
            "stream_index": 0,
            "start_pts": start_pts,
            "end_pts_exclusive": end_pts,
            "timebase_num": 1,
            "timebase_den": 30,
            "construction_id": profile.window_construction_id,
            "sampling_policy_id": profile.sampling_policy_id,
            "sampling_policy_version": profile.sampling_policy_version,
            "occurrence_bindings": (binding,),
        })
        meta_bytes = canonical_json_bytes({
            "schema_id": "vip07.video-window-metadata.v1",
            "source_sha256": source_sha,
            "stream_index": 0,
            "start_pts": start_pts,
            "end_pts_exclusive": end_pts,
            "timebase_num": 1,
            "timebase_den": 30,
            "construction_id": profile.window_construction_id,
            "sampling_policy_id": profile.sampling_policy_id,
            "sampling_policy_version": profile.sampling_policy_version,
            "window_fingerprint": fp,
            "frames": [{"ordinal": 0, "frame_id": frame_id, "pts": start_pts, "decoded_input_sha256": frame_digest}],
        })
        meta_sha = _domain_sha(b"VIP07:VIDEO-WINDOW-METADATA:v1\x00", meta_bytes)
        receipt_bytes = canonical_json_bytes({
            "schema_id": "vip07.video-processor-receipt.v1",
            "window_fingerprint": fp,
            "frame_ids": [frame_id],
            "decoded_input_sha256s": [frame_digest],
            "retained_frame_count": 1,
            "output_frame_ids": None,
            "evidence_scope": "preflight",
            "processor_tensor_sha256": None,
            "model_consumed_tensor_sha256": None,
        })
        receipt_sha = _domain_sha(b"VIP07:VIDEO-PROCESSOR-RECEIPT:v1\x00", receipt_bytes)
        slot = 0 if idx in (7, 42) else (1 + (idx % 3))
        window_rows.append((idx, fp, meta_bytes, meta_sha, basis_sha[slot], receipt_sha))
        frame_rows.append((idx, 0, frame_id, start_pts, frame_digest))
        occ_rows.append((
            idx, binding["occurrence_id"], binding["source_revision_id"],
            binding["authorization_ref"], binding["temporal_binding_sha256"],
        ))
        receipt_rows.append((idx, "vip07.video-processor-receipt.v1", receipt_sha, receipt_bytes, "preflight", 1))

    space = {
        "schema_id": "vip07.video-space.v1",
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": profile.model_identity,
        "processor_identity": profile.processor_identity,
        "encoder_contract_id": profile.encoder_contract_id,
        "d01_fingerprint": profile.d01_fingerprint,
        "dimension": dimension,
        "dtype": "<f4",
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
    spec = VideoBuildSpec(
        space=space,
        policy=policy,
        runtime_identity=profile.profile_fingerprint,
        declared_inventory=inventory,
        expected_coverage=tuple(expected_coverage),
        revision_id="223e4567-e89b-42d3-a456-426614174000",
        qualification_mode="SYNTHETIC",
    )
    identity = build_video_identity(spec)
    paths = video_revision_paths(index_root, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        with paths.vectors.open("wb") as vf:
            for idx in range(num_windows):
                slot = 0 if idx in (7, 42) else (1 + (idx % 3))
                vf.write(basis_bytes[slot])
        conn = store.require_writer()
        committed_bytes = num_windows * dimension * 4
        conn.execute("BEGIN IMMEDIATE")
        conn.executemany("INSERT INTO video_windows VALUES (?,?,?,?,?,?)", window_rows)
        conn.executemany("INSERT INTO video_window_frames VALUES (?,?,?,?,?)", frame_rows)
        conn.executemany("INSERT INTO video_window_occurrences VALUES (?,?,?,?,?)", occ_rows)
        conn.executemany("INSERT INTO video_processor_receipts VALUES (?,?,?,?,?,?)", receipt_rows)
        conn.execute("UPDATE video_execution_outcomes SET status='COMMITTED' WHERE subject_kind='OCCURRENCE'")
        conn.executemany(
            "UPDATE video_execution_outcomes SET status='COMMITTED',vector_row_id=? "
            "WHERE subject_kind='WINDOW' AND subject_id=?",
            [(idx, expected_coverage[idx]["window_fingerprint"]) for idx in range(num_windows)],
        )
        conn.execute(
            "UPDATE video_generation_state SET committed_window_count=?,committed_vector_bytes=? WHERE singleton=1",
            (num_windows, committed_bytes),
        )
        conn.execute("COMMIT")
        vp._write_committed_mirror(paths, identity, num_windows, committed_bytes)
        begin_video_finalization(store)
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
        "trusted_authorization_ref": "large-synthetic-trust",
    }
    trust = AdmissionTrustExpectation(
        identity.video_generation_id,
        identity.video_revision_id,
        _domain_sha(b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\x00", canonical_json_bytes(admission)),
        expected_qualification_mode="SYNTHETIC",
    )
    publish_video_admission(
        paths, seal, AdmissionDecision("ADMITTED", "large-synthetic-trust"), trust,
    )
    return profile, identity, paths, trust, basis[0]


def test_admitted_archive_exceeding_64_mib_opens_with_readonly_mmap_and_exact_top_k(tmp_path: Path):
    # 520 * 32768 * 4 = 68,157,440 bytes (> 64 MiB).
    profile, identity, paths, trust, query_vec = _build_large_admitted_archive_fast(
        tmp_path / "index", num_windows=520, dimension=32768,
    )
    assert paths.vectors.stat().st_size > 64 * 1024 * 1024

    fds_before = _open_fd_count()
    snapshot = read_admitted_video_revision(paths, trust)
    try:
        assert isinstance(snapshot.vectors, MappedVideoVectorSequence)
        assert snapshot.vectors.backing_kind == "mmap"
        arr = snapshot.vectors.as_float32_array()
        assert arr.shape == (520, 32768)
        assert arr.dtype == np.dtype("<f4")
        assert arr.flags.writeable is False
        del arr
        assert len(snapshot.records) == len(snapshot.vectors) == 520
        assert isinstance(snapshot.vectors[7], bytes)
        assert snapshot.vectors[7] == query_vec.astype("<f4").tobytes()
        assert len(snapshot.vectors[5:8]) == 3

        hits = _score_video_window_snapshot(snapshot, query_vec, profile, top_k=5)
        assert len(hits) == 5
        # Rows 7 and 42 both have score 1.0; deterministic tie-breaking orders by (expected_ordinal, vector_row_id).
        assert [(h.expected_ordinal, h.vector_row_id) for h in hits[:2]] == [(7, 7), (42, 42)]
        assert hits[0].score == pytest.approx(1.0)
        assert hits[1].score == pytest.approx(1.0)
        assert hits[2].score == pytest.approx(0.0)
        assert hits[2].expected_ordinal == 0
    finally:
        snapshot.close()
    assert snapshot.vectors.closed is True
    assert _open_fd_count() == fds_before


def test_batched_sqlite_queries_are_o1_and_preserve_logical_records_sha256_parity(tmp_path: Path, monkeypatch):
    _, _, paths_small, trust_small = _build_synthetic_admitted_archive(
        tmp_path / "small", num_windows=4, dimension=8,
    )
    _, _, paths_medium, trust_medium = _build_synthetic_admitted_archive(
        tmp_path / "medium", num_windows=40, dimension=8,
    )

    original_open = vp._open_video_database_snapshot

    def count_queries(paths, trust) -> int:
        statements: list[str] = []

        def traced_open(fd: int) -> sqlite3.Connection:
            conn = original_open(fd)
            conn.set_trace_callback(statements.append)
            return conn

        monkeypatch.setattr(vp, "_open_video_database_snapshot", traced_open)
        snap = read_admitted_video_revision(paths, trust)
        snap.close()
        return len(statements)

    small_queries = count_queries(paths_small, trust_small)
    medium_queries = count_queries(paths_medium, trust_medium)
    assert small_queries == medium_queries
    assert small_queries < 60

    # Verify _logical_records_sha256 matches an explicit reference N+1 computation.
    conn = sqlite3.connect(f"file:{paths_medium.database}?mode=ro&immutable=1", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        actual_sha = _logical_records_sha256(conn)
        ref_records = {}
        for name, query in (
            ("declared_inventory", "SELECT * FROM video_source_inventory ORDER BY inventory_ordinal"),
            ("execution_outcomes", "SELECT * FROM video_execution_outcomes ORDER BY outcome_ordinal"),
            ("windows", "SELECT * FROM video_windows ORDER BY vector_row_id"),
            ("window_frames", "SELECT * FROM video_window_frames ORDER BY vector_row_id,ordinal"),
            ("occurrence_bindings", "SELECT * FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id"),
            ("processor_receipts", "SELECT * FROM video_processor_receipts ORDER BY vector_row_id"),
        ):
            vals = []
            for row in conn.execute(query):
                item = dict(row)
                for key in ("metadata_json", "canonical_json"):
                    if key in item and isinstance(item[key], bytes):
                        item[key] = json.loads(item[key].decode("utf-8"))
                vals.append(item)
            ref_records[name] = vals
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
        expected_sha = _domain_sha(b"VIP07:VIDEO-LOGICAL-RECORDS:v1\x00", canonical_json_bytes(ref_records))
        assert actual_sha == expected_sha
    finally:
        conn.close()


@pytest.mark.parametrize("artifact", ("manifest", "database", "vectors", "seal", "admission"))
def test_tampering_any_sealed_file_fails_closed_with_zero_leaked_fds(tmp_path: Path, artifact: str):
    _, _, paths, trust = _build_synthetic_admitted_archive(tmp_path / "index", num_windows=4, dimension=8)
    target = {
        "manifest": paths.manifest,
        "database": paths.database,
        "vectors": paths.vectors,
        "seal": paths.seal_receipt,
        "admission": paths.admission_receipt,
    }[artifact]
    raw = target.read_bytes()
    target.write_bytes(bytes([raw[0] ^ 0xFF]) + raw[1:])

    fds_before = _open_fd_count()
    with pytest.raises((ValueError, sqlite3.DatabaseError)):
        read_admitted_video_revision(paths, trust)
    assert _open_fd_count() == fds_before


def test_symlink_artifact_rejected_with_zero_leaked_fds(tmp_path: Path):
    _, _, paths, trust = _build_synthetic_admitted_archive(tmp_path / "index", num_windows=2, dimension=8)
    real_target = tmp_path / "decoy_vectors.f32"
    real_target.write_bytes(paths.vectors.read_bytes())
    paths.vectors.unlink()
    paths.vectors.symlink_to(real_target)

    fds_before = _open_fd_count()
    with pytest.raises((OSError, ValueError)):
        read_admitted_video_revision(paths, trust)
    assert _open_fd_count() == fds_before


def test_authenticated_snapshot_digest_is_commitment_based_and_detects_tamper(tmp_path: Path):
    _, _, paths, trust = _build_synthetic_admitted_archive(tmp_path / "index", num_windows=4, dimension=8)
    with read_admitted_video_revision(paths, trust) as snapshot:
        assert snapshot.authentication_sha256 == _authenticated_snapshot_digest(snapshot)
        mutated_commitments = replace(
            snapshot,
            artifact_commitments=MappingProxyType({
                **dict(snapshot.artifact_commitments),
                "vectors": "0" * 64,
            }),
        )
        assert _authenticated_snapshot_digest(mutated_commitments) != snapshot.authentication_sha256
        mutated_logical = replace(
            snapshot,
            seal=MappingProxyType({
                **dict(snapshot.seal),
                "logical_records_sha256": "f" * 64,
            }),
        )
        assert _authenticated_snapshot_digest(mutated_logical) != snapshot.authentication_sha256
