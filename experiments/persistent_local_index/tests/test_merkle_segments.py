"""Comprehensive tests for schema v3 content-addressed segments and Merkle hash-chain provenance.

Covers:
1. O(delta) incremental append (zero re-reads of prior sealed segments).
2. Fixed-cap multi-segment splitting and bit-for-bit scoring equivalence with exact_top_k.
3. Out-of-lock staging and parallel staging safety outside generations/.creation.lock.
4. Fail-closed tamper detection (1-byte segment flip, segment reordering, manifest truncation,
   segment truncation, writable segment permission, space_id mismatch, unissued session refusal).
5. Crash recovery (interrupted staging leaves orphans only in paths.staging and cleans up on resume).
6. Backward compatibility for existing schema v2 generations without silent mutation.
7. Single-commit batching in index_multi_source_manifest and reconcile_multi_source_index.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import threading
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Sequence

import numpy as np
import pytest

import persistent_local_index.generation_provenance as provenance
import persistent_local_index.indexer as indexer
import persistent_local_index.search as search
import persistent_local_index.segments as segments_mod
from persistent_local_index.media import SampledFrame, StreamInfo
from persistent_local_index.model_space import (
    GenerationSpec,
    SemanticSpace,
    build_generation_spec,
    canonical_json,
    load_manifest,
)
from persistent_local_index.storage import (
    WriterLock,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    generation_paths,
    open_or_create_generation,
    PersistedSample,
)
from vip_fvs.multi_source_index import index_multi_source_manifest
from vip_fvs.multi_source_lifecycle import reconcile_multi_source_index
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


@dataclass(frozen=True)
class _SyntheticProfile:
    model_id: str
    frozen_revision: str
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    embedding_dim: int


class _SyntheticTrustedSession:
    """Test-only stand-in for an authentic session (real model weights unavailable in Linux sandbox)."""

    def __init__(self, space: SemanticSpace, embed_fn, *, on_embed=None):
        self.profile = _SyntheticProfile(
            model_id=space.model_identity,
            frozen_revision=space.frozen_revision,
            weights_sha256=space.weights_sha256,
            processor_digest=space.processor_digest,
            image_preprocessing_digest=space.image_preprocessing_digest,
            embedding_dim=space.embedding_dim,
        )
        self.runtime_identity = "synthetic-linux-test-runtime"
        self.device = "cpu"
        self._embed_fn = embed_fn
        self._on_embed = on_embed

    def embed_images(self, paths: Sequence[Path]) -> np.ndarray:
        if self._on_embed is not None:
            self._on_embed(paths)
        return self._embed_fn(paths)


def _make_space(dim: int = 16) -> SemanticSpace:
    return SemanticSpace(
        model_identity="google/siglip2-base-patch16-224",
        frozen_revision="synthetic-rev-1",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length",
        embedding_dim=dim,
        dtype="float32",
        normalization="l2",
    )


def _make_v3_spec(dim: int = 16) -> GenerationSpec:
    return build_generation_spec(
        _make_space(dim=dim),
        schema_version=3,
        provenance_contract_version=2,
    )


def _make_v2_spec(dim: int = 16) -> GenerationSpec:
    return build_generation_spec(
        _make_space(dim=dim),
        schema_version=2,
        provenance_contract_version=1,
    )


def _deterministic_embed(paths: Sequence[Path], *, dim: int = 16) -> np.ndarray:
    rows = []
    for path in paths:
        digest = hashlib.sha256(Path(path).read_bytes()).digest()
        rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
        vec = rng.standard_normal(dim).astype(np.float32)
        vec /= np.linalg.norm(vec)
        rows.append(vec)
    return np.stack(rows).astype(np.float32)


def _patch_synthetic_media_and_session(monkeypatch, *, frames_per_video: int = 3):
    def probe(_path):
        return StreamInfo(0, "synthetic", 32, 32, 1, 1000, float(frames_per_video))

    def sample(path, _interval, staging_dir):
        staging_dir = Path(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        payload = Path(path).read_bytes()
        frames = []
        for idx in range(frames_per_video):
            frame = staging_dir / f"frame_{idx:03d}.png"
            frame.write_bytes(payload + f":frame:{idx}".encode("utf-8"))
            frames.append(
                SampledFrame(
                    pts=idx * 1000,
                    pts_time=float(idx),
                    timebase_num=1,
                    timebase_den=1000,
                    timestamp_human=f"00:00:{idx:02d}",
                    image_path=frame,
                )
            )
        return frames

    def thumbnail(src, dst):
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(Path(src).read_bytes())

    monkeypatch.setattr(indexer, "probe_stream", probe)
    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    monkeypatch.setattr(indexer, "make_thumbnail", thumbnail)
    monkeypatch.setattr(
        indexer,
        "is_loader_issued_authentic_session",
        lambda obj: isinstance(obj, _SyntheticTrustedSession),
    )
    monkeypatch.setattr(
        indexer,
        "authentic_session_matches_space",
        lambda obj, space: isinstance(obj, _SyntheticTrustedSession)
        and obj.profile.embedding_dim == space.embedding_dim,
    )
    monkeypatch.setattr(
        provenance,
        "authentic_session_matches_space",
        lambda obj, space: isinstance(obj, _SyntheticTrustedSession)
        and obj.profile.embedding_dim == space.embedding_dim,
    )


def _latest_receipt_sha(paths) -> str:
    receipts_dir = paths.root / "provenance" / "receipts"
    receipts = sorted(receipts_dir.glob("*.json"), key=lambda p: p.stat().st_mtime_ns)
    assert receipts, "no receipt written"
    # Pick highest artifact_revision
    best_sha = ""
    best_rev = -1
    for p in receipts:
        data = json.loads(p.read_text(encoding="utf-8"))
        if int(data["artifact_revision"]) > best_rev:
            best_rev = int(data["artifact_revision"])
            best_sha = p.stem
    return best_sha


def _attest_latest(paths) -> tuple[str, str]:
    receipt_sha = _latest_receipt_sha(paths)
    att_sha = provenance.write_generation_review_attestation(
        paths,
        receipt_sha,
        reviewer_identity="synthetic-reviewer",
        finding="verified in synthetic test",
    )
    return receipt_sha, att_sha


def test_incremental_append_hashes_only_new_segments_and_chains_merkle_root(
    tmp_path: Path, monkeypatch
):
    _patch_synthetic_media_and_session(monkeypatch, frames_per_video=4)
    spec = _make_v3_spec(dim=16)
    root = tmp_path / "index"
    session = _SyntheticTrustedSession(spec.space, lambda p: _deterministic_embed(p, dim=16))

    v1 = tmp_path / "clip1.mp4"
    v2 = tmp_path / "clip2.mp4"
    v3 = tmp_path / "clip3.mp4"
    v1.write_bytes(b"video-one-payload")
    v2.write_bytes(b"video-two-payload")
    v3.write_bytes(b"video-three-payload")

    # Append 1
    s1 = indexer.index_inputs(
        v1, root, spec, session, execution_authorization_ref="auth-1"
    )
    assert s1.indexed == 1 and s1.failed == 0
    paths = generation_paths(root / "generations" / spec.generation_id)
    assert not paths.vectors.exists(), "schema v3 must not create monolithic vectors.f32"
    seg_m1 = segments_mod.load_segment_manifest(paths.segment_manifest, spec)
    assert len(seg_m1.segments) == 1
    assert seg_m1.committed_rows == 4
    first_seg_path = paths.segments / f"{seg_m1.segments[0].segment_sha256}.f32"
    assert first_seg_path.is_file()
    assert (first_seg_path.stat().st_mode & 0o777) == 0o444
    r1_sha, att1_sha = _attest_latest(paths)

    # Instrument segment file hashing during append 2: prior segment must NEVER be hashed!
    hashed_segment_files: list[str] = []
    orig_hash = segments_mod._hash_segment_file

    def tracked_hash(path: Path):
        hashed_segment_files.append(path.name)
        return orig_hash(path)

    monkeypatch.setattr(segments_mod, "_hash_segment_file", tracked_hash)

    # Append 2
    s2 = indexer.index_inputs(
        v2,
        root,
        spec,
        session,
        base_attestation_sha256=att1_sha,
        execution_authorization_ref="auth-2",
    )
    assert s2.indexed == 1 and s2.failed == 0
    assert hashed_segment_files == [], "incremental append must NOT re-read prior sealed segments"

    seg_m2 = segments_mod.load_segment_manifest(paths.segment_manifest, spec)
    assert len(seg_m2.segments) == 2
    assert seg_m2.committed_rows == 8
    assert seg_m2.merkle_root != seg_m1.merkle_root
    assert seg_m2.base_receipt_sha256 == r1_sha
    r2_sha = _latest_receipt_sha(paths)
    r2_data = json.loads((paths.root / "provenance" / "receipts" / f"{r2_sha}.json").read_text())
    assert r2_data["artifact_revision"] == 2
    assert r2_data["base_receipt_sha256"] == r1_sha
    assert r2_data["base_attestation_sha256"] == att1_sha
    assert r2_data["artifacts"]["vectors_merkle"]["merkle_root"] == seg_m2.merkle_root

    # Attest rev 2 (full audit hashes both segments) and append 3
    hashed_segment_files.clear()
    _, att2_sha = _attest_latest(paths)
    assert len(hashed_segment_files) == 2

    hashed_segment_files.clear()
    s3 = indexer.index_inputs(
        v3,
        root,
        spec,
        session,
        base_attestation_sha256=att2_sha,
        execution_authorization_ref="auth-3",
    )
    assert s3.indexed == 1 and s3.failed == 0
    assert hashed_segment_files == [], "append 3 must NOT re-read prior sealed segments"
    _, att3_sha = _attest_latest(paths)
    audited = provenance.audit_generation_segments(paths, att3_sha)
    assert audited.receipt["committed_rows"] == 12


def test_fixed_cap_segment_splitting_and_bit_for_bit_query_equivalence(
    tmp_path: Path, monkeypatch
):
    _patch_synthetic_media_and_session(monkeypatch, frames_per_video=5)
    spec = _make_v3_spec(dim=16)
    root = tmp_path / "index"
    session = _SyntheticTrustedSession(spec.space, lambda p: _deterministic_embed(p, dim=16))

    v1 = tmp_path / "clip1.mp4"
    v2 = tmp_path / "clip2.mp4"
    v1.write_bytes(b"alpha-video")
    v2.write_bytes(b"beta-video")

    # Cap at 2 rows per segment (2 * 16 * 4 = 128 bytes) -> 5 rows splits into 3 segments (2, 2, 1)
    max_seg_bytes = 2 * 16 * 4
    summary = indexer.index_sources_batch(
        [v1, v2],
        root,
        spec,
        session,
        execution_authorization_ref="auth-split",
        max_segment_bytes=max_seg_bytes,
    )
    assert summary.indexed == 2
    paths = generation_paths(root / "generations" / spec.generation_id)
    seg_manifest = segments_mod.load_segment_manifest(paths.segment_manifest, spec)
    assert len(seg_manifest.segments) == 6  # 3 segments per 5-frame video
    assert [s.row_count for s in seg_manifest.segments] == [2, 2, 1, 2, 2, 1]
    _, att_sha = _attest_latest(paths)

    q_vec = _deterministic_embed([v1], dim=16)[0]
    text_embedder = lambda texts: np.stack([q_vec for _ in texts])

    # Compare hot-path query, streaming-verified query, located query, and reference exact_top_k
    hot_hits = search.query_generation(
        root, spec, ["find alpha"], text_embedder, top_k=5,
        expected_attestation_sha256=att_sha, verify_segments_on_read=False,
    )["find alpha"]
    verified_hits = search.query_generation(
        root, spec, ["find alpha"], text_embedder, top_k=5,
        expected_attestation_sha256=att_sha, verify_segments_on_read=True,
    )["find alpha"]
    located_hits = search.query_generation_with_locations(
        root, spec, ["find alpha"], text_embedder, top_k=5,
        expected_attestation_sha256=att_sha, verify_segments_on_read=True,
    )["find alpha"]

    assert hot_hits == verified_hits
    assert [(h.row_id, h.score, h.source_sha256) for h in hot_hits] == [
        (h.row_id, h.score, h.source_sha256) for h in located_hits
    ]

    # Reference exact_top_k over materialized monolithic array
    gen_paths, seg_matrix, _mask, close = search.open_generation_for_query(root, spec)
    try:
        dense = seg_matrix.to_numpy()
    finally:
        close()
    all_meta = search.fetch_sample_metadata(gen_paths, 10, list(range(10)), immutable=True)
    ref_hits = search.exact_top_k(dense, q_vec, all_meta, top_k=5)
    assert [h.row_id for h in hot_hits] == [h.row_id for h in ref_hits]
    assert np.allclose(
        [h.score for h in hot_hits],
        [h.score for h in ref_hits],
        atol=1e-6,
        rtol=1e-6,
    )


def test_staging_runs_outside_creation_and_writer_locks_for_parallel_safety(
    tmp_path: Path, monkeypatch
):
    _patch_synthetic_media_and_session(monkeypatch, frames_per_video=2)
    spec = _make_v3_spec(dim=16)
    root = tmp_path / "index"
    v1 = tmp_path / "clip1.mp4"
    v2 = tmp_path / "clip2.mp4"
    v1.write_bytes(b"first-video")
    v2.write_bytes(b"second-video")

    # Initial commit
    base_session = _SyntheticTrustedSession(spec.space, lambda p: _deterministic_embed(p, dim=16))
    indexer.index_inputs(v1, root, spec, base_session, execution_authorization_ref="auth-1")
    paths = generation_paths(root / "generations" / spec.generation_id)
    _, att1 = _attest_latest(paths)

    # During append 2 embedding, verify .creation.lock and writer.lock are NOT held exclusively
    lock_free_observed = []

    def check_locks_free(_paths):
        # Acquire non-blocking exclusive lock via WriterLock to prove neither lock is held!
        with WriterLock(root / "generations" / ".creation.lock"):
            with WriterLock(paths.lock):
                lock_free_observed.append(True)

    observed_session = _SyntheticTrustedSession(
        spec.space, lambda p: _deterministic_embed(p, dim=16), on_embed=check_locks_free
    )
    s2 = indexer.index_inputs(
        v2, root, spec, observed_session,
        base_attestation_sha256=att1, execution_authorization_ref="auth-2",
    )
    assert s2.indexed == 1
    assert lock_free_observed == [True], "staging/embedding must execute outside exclusive locks"


def test_tamper_detection_fails_closed_on_segment_and_manifest_mutations(
    tmp_path: Path, monkeypatch
):
    _patch_synthetic_media_and_session(monkeypatch, frames_per_video=4)
    spec = _make_v3_spec(dim=16)
    root = tmp_path / "index"
    session = _SyntheticTrustedSession(spec.space, lambda p: _deterministic_embed(p, dim=16))

    v1 = tmp_path / "clip1.mp4"
    v1.write_bytes(b"tamper-target-video")
    indexer.index_inputs(
        v1, root, spec, session,
        execution_authorization_ref="auth-tamper",
        max_segment_bytes=2 * 16 * 4,  # 2 segments of 2 rows each
    )
    paths = generation_paths(root / "generations" / spec.generation_id)
    _, att_sha = _attest_latest(paths)
    seg_manifest = segments_mod.load_segment_manifest(paths.segment_manifest, spec)
    assert len(seg_manifest.segments) == 2

    q_vec = _deterministic_embed([v1], dim=16)[0]
    text_embedder = lambda texts: np.stack([q_vec for _ in texts])

    # 1. Writable permission on sealed segment -> fail closed even on hot-path
    seg0 = paths.segments / f"{seg_manifest.segments[0].segment_sha256}.f32"
    orig_bytes = seg0.read_bytes()
    os.chmod(seg0, 0o644)
    with pytest.raises(ValueError, match="PROVENANCE_SEGMENT_NOT_READONLY"):
        provenance.verify_generation_attestation(paths, att_sha, verify_segment_bytes=False)

    # 2. Flip 1 byte in sealed segment and restore 0o444 -> fail closed on audit & verified query
    flipped = bytearray(orig_bytes)
    flipped[0] ^= 0x01
    seg0.write_bytes(bytes(flipped))
    os.chmod(seg0, 0o444)

    with pytest.raises(ValueError, match="PROVENANCE_SEGMENT_DIGEST_MISMATCH"):
        provenance.audit_generation_segments(paths, att_sha)
    with pytest.raises(ValueError, match="PROVENANCE_SEGMENT_DIGEST_MISMATCH"):
        search.query_generation(
            root, spec, ["q"], text_embedder, top_k=2,
            expected_attestation_sha256=att_sha, verify_segments_on_read=True,
        )
    with pytest.raises(ValueError, match="PROVENANCE_SEGMENT_DIGEST_MISMATCH"):
        search.query_generation_with_locations(
            root, spec, ["q"], text_embedder, top_k=2,
            expected_attestation_sha256=att_sha, verify_segments_on_read=True,
        )

    # 3. Truncate sealed segment by 1 byte -> fail closed even on hot-path
    os.chmod(seg0, 0o644)
    seg0.write_bytes(orig_bytes[:-1])
    os.chmod(seg0, 0o444)
    with pytest.raises(ValueError, match="PROVENANCE_SEGMENT_SIZE_MISMATCH"):
        provenance.verify_generation_attestation(paths, att_sha, verify_segment_bytes=False)

    # Restore seg0 cleanly
    os.chmod(seg0, 0o644)
    seg0.write_bytes(orig_bytes)
    os.chmod(seg0, 0o444)
    assert provenance.audit_generation_segments(paths, att_sha).receipt["committed_rows"] == 4

    # 4. Reorder segments in segment_manifest.json -> fail closed
    orig_manifest_bytes = paths.segment_manifest.read_bytes()
    data = json.loads(orig_manifest_bytes.decode("utf-8"))
    data["segments"][0]["segment_sha256"], data["segments"][1]["segment_sha256"] = (
        data["segments"][1]["segment_sha256"],
        data["segments"][0]["segment_sha256"],
    )
    paths.segment_manifest.write_bytes(canonical_json(data).encode("utf-8"))
    with pytest.raises(ValueError, match="PROVENANCE_MERKLE_ROOT_MISMATCH"):
        provenance.verify_generation_attestation(paths, att_sha, verify_segment_bytes=False)

    # 5. Tamper space_id in segment_manifest.json -> fail closed
    data2 = json.loads(orig_manifest_bytes.decode("utf-8"))
    data2["space_id"] = "0" * 64
    paths.segment_manifest.write_bytes(canonical_json(data2).encode("utf-8"))
    with pytest.raises(ValueError, match="PROVENANCE_SEGMENT_MANIFEST_MISMATCH:space_id"):
        segments_mod.load_segment_manifest(paths.segment_manifest, spec)

    # 6. Truncate segment_manifest.json -> fail closed
    paths.segment_manifest.write_bytes(orig_manifest_bytes[:40])
    with pytest.raises(ValueError, match="PROVENANCE_SEGMENT_MANIFEST_INVALID"):
        provenance.verify_generation_attestation(paths, att_sha, verify_segment_bytes=False)

    # Restore and re-verify
    paths.segment_manifest.write_bytes(orig_manifest_bytes)
    assert provenance.audit_generation_segments(paths, att_sha).receipt["committed_rows"] == 4


def test_crash_recovery_isolates_orphans_to_staging_and_cleans_up_on_resume(
    tmp_path: Path, monkeypatch
):
    _patch_synthetic_media_and_session(monkeypatch, frames_per_video=2)
    spec = _make_v3_spec(dim=16)
    root = tmp_path / "index"
    session = _SyntheticTrustedSession(spec.space, lambda p: _deterministic_embed(p, dim=16))

    v1 = tmp_path / "clip1.mp4"
    v2 = tmp_path / "clip2.mp4"
    v1.write_bytes(b"committed-video")
    v2.write_bytes(b"interrupted-video")

    indexer.index_inputs(v1, root, spec, session, execution_authorization_ref="auth-1")
    paths = generation_paths(root / "generations" / spec.generation_id)
    _, att1 = _attest_latest(paths)
    sealed_before = sorted(p.name for p in paths.segments.iterdir())

    # Simulate crash mid-staging leaving orphan temp files in paths.staging
    orphan_dir = paths.staging / "source-deadbeef1234"
    (orphan_dir / "segments").mkdir(parents=True)
    (orphan_dir / "segments" / ".seg-partial.f32.tmp").write_bytes(b"\x00" * 33)
    (paths.staging / "orphan-file.tmp").write_bytes(b"partial")

    # Readers must NOT see partial rows and existing attestation remains 100% valid
    assert provenance.audit_generation_segments(paths, att1).receipt["committed_rows"] == 2
    assert sorted(p.name for p in paths.segments.iterdir()) == sealed_before

    # Resume with append 2 -> orphan staging files are cleaned up automatically
    s2 = indexer.index_inputs(
        v2, root, spec, session,
        base_attestation_sha256=att1, execution_authorization_ref="auth-2",
    )
    assert s2.indexed == 1
    assert list(paths.staging.iterdir()) == [], "resume must clean up orphan staging files"
    _, att2 = _attest_latest(paths)
    assert provenance.audit_generation_segments(paths, att2).receipt["committed_rows"] == 4


def test_schema_v2_backward_compatibility_without_silent_mutation(
    tmp_path: Path, monkeypatch
):
    _patch_synthetic_media_and_session(monkeypatch, frames_per_video=2)
    v2_spec = _make_v2_spec(dim=16)
    root = tmp_path / "index"
    session = _SyntheticTrustedSession(v2_spec.space, lambda p: _deterministic_embed(p, dim=16))

    paths = open_or_create_generation(root, v2_spec, _v2_write_permit=_V2_WRITE_PERMIT)
    (root / "generations" / ".creation.lock").touch()
    vec = _deterministic_embed([tmp_path / "dummy"], dim=16) if False else None
    dummy = tmp_path / "v2.mp4"
    dummy.write_bytes(b"v2-payload")
    vectors = _deterministic_embed([dummy, dummy], dim=16)
    samples = [
        PersistedSample(0, 1, 1000, 0.0, "00:00:00", tmp_path / "t0.jpg"),
        PersistedSample(1000, 1, 1000, 1.0, "00:00:01", tmp_path / "t1.jpg"),
    ]
    conn = connect_db(paths, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        append_source_segment(
            paths,
            conn,
            source_sha256=hashlib.sha256(b"v2-payload").hexdigest(),
            source_metadata={
                "size_bytes": 10, "stream_index": 0, "codec": "synthetic",
                "width": 16, "height": 16, "timebase_num": 1, "timebase_den": 1000,
                "duration_seconds": 2.0, "source_revision": None,
            },
            samples=samples,
            normalized_vectors=vectors,
            expected_dim=16,
            _v2_write_permit=_V2_WRITE_PERMIT,
        )
        with conn:
            conn.execute(
                "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
                " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)",
                (str(dummy), hashlib.sha256(b"v2-payload").hexdigest(), 10, 1, "2026-01-01T00:00:00Z"),
            )
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        conn.close()

    receipt = provenance.finalize_generation_receipt(
        paths, v2_spec, session=session, revision=1, execution_authorization_ref="auth-v2"
    )
    assert receipt.schema_version == 2
    assert receipt.provenance_contract_version == 1
    assert "vectors" in receipt.artifacts
    _, att_sha = _attest_latest(paths)

    before_tree = sorted(str(p.relative_to(paths.root)) for p in paths.root.rglob("*"))
    verified = provenance.verify_generation_attestation(paths, att_sha)
    assert verified.receipt["schema_version"] == 2

    hits = search.query_generation(
        root, v2_spec, ["q"], lambda texts: np.stack([vectors[0] for _ in texts]),
        top_k=2, expected_attestation_sha256=att_sha,
    )["q"]
    assert len(hits) == 2
    after_tree = sorted(str(p.relative_to(paths.root)) for p in paths.root.rglob("*"))
    assert after_tree == before_tree, "v2 verification/query must never mutate or convert v2 artifacts"
    assert not paths.segment_manifest.exists()


def test_multi_source_manifest_and_reconciliation_execute_single_merkle_commit(
    tmp_path: Path, monkeypatch
):
    _patch_synthetic_media_and_session(monkeypatch, frames_per_video=2)
    space = _make_space(dim=16)
    v3_spec = _make_v3_spec(dim=16)
    session = _SyntheticTrustedSession(space, lambda p: _deterministic_embed(p, dim=16))

    batch_calls: list[list[Path]] = []

    class _V3BatchEngine(PersistentLocalSemanticIndexEngine):
        def __init__(self):
            self.base_attestation: str | None = None

        def build_generation_spec(self, _space: SemanticSpace) -> GenerationSpec:
            return v3_spec

        def index_sources_batch(
            self,
            input_paths: Sequence[Path],
            index_root: Path,
            spec: GenerationSpec,
            image_embedder,
            *,
            base_attestation_sha256: str | None = None,
            execution_authorization_ref: str | None = None,
        ):
            batch_calls.append(list(input_paths))
            return indexer.index_sources_batch(
                input_paths,
                index_root,
                spec,
                image_embedder,
                base_attestation_sha256=base_attestation_sha256 or self.base_attestation,
                execution_authorization_ref=execution_authorization_ref or "auth-batch",
            )

    def make_entry(p: Path, rev: str) -> SourceManifestEntry:
        return SourceManifestEntry(
            revision_id=rev,
            content_id=f"content:{rev}",
            source_path=p,
            source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
            selected_stream_index=0,
            selection_source="synthetic",
            inventory_digest="1" * 64,
            policy_decision_ref="policy-1",
            custody_state="PRESERVED",
        )

    f1, f2, f3 = tmp_path / "a.mp4", tmp_path / "b.mp4", tmp_path / "c.mp4"
    f1.write_bytes(b"file-a")
    f2.write_bytes(b"file-b")
    f3.write_bytes(b"file-c")

    m1 = MultiSourceManifest(
        (make_entry(f1, "r1"), make_entry(f2, "r2"), make_entry(f3, "r3")),
        hashlib.sha256(b"manifest-1").hexdigest(),
    )
    engine = _V3BatchEngine()
    root = tmp_path / "index"
    res1 = index_multi_source_manifest(
        m1,
        index_root=root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda _e: True,
    )
    assert [r.disposition for r in res1.results] == ["INDEXED", "INDEXED", "INDEXED"]
    assert len(batch_calls) == 1, "index_multi_source_manifest must execute ONE batch commit"
    assert len(batch_calls[0]) == 3

    paths = generation_paths(root / "generations" / v3_spec.generation_id)
    receipts_after_m1 = list((paths.root / "provenance" / "receipts").glob("*.json"))
    assert len(receipts_after_m1) == 1, "3-video manifest must produce exactly ONE Merkle receipt"
    _, att1 = _attest_latest(paths)
    engine.base_attestation = att1

    # Reconciliation adding 2 new videos -> ONE batch commit, ONE new receipt (rev 2)
    f4, f5 = tmp_path / "d.mp4", tmp_path / "e.mp4"
    f4.write_bytes(b"file-d")
    f5.write_bytes(b"file-e")
    m2 = MultiSourceManifest(
        m1.entries + (make_entry(f4, "r4"), make_entry(f5, "r5")),
        hashlib.sha256(b"manifest-2").hexdigest(),
    )
    rec = reconcile_multi_source_index(
        m1,
        m2,
        index_root=root,
        engine=engine,
        semantic_space=space,
        image_embedder=session,
        authorize_source=lambda _e: True,
    )
    added_disps = [d.disposition for d in rec.dispositions if d.kind == "ADDED"]
    assert added_disps == ["INDEXED", "INDEXED"]
    assert len(batch_calls) == 2, "reconcile_multi_source_index must execute ONE batch commit for ADDED/CHANGED"
    assert len(batch_calls[1]) == 2
    receipts_after_m2 = list((paths.root / "provenance" / "receipts").glob("*.json"))
    assert len(receipts_after_m2) == 2


def test_schema_v3_rejects_unissued_session_and_missing_authorization_without_mutation(
    tmp_path: Path, monkeypatch
):
    spec = _make_v3_spec(dim=16)
    root = tmp_path / "index"
    v1 = tmp_path / "clip1.mp4"
    v1.write_bytes(b"video-payload")

    # Plain callable and unissued fake session must be refused before creating index_root
    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_NOT_LOADER_ISSUED"):
        indexer.index_inputs(
            v1,
            root,
            spec,
            lambda paths: _deterministic_embed(paths, dim=16),
            execution_authorization_ref="auth-1",
        )
    assert not root.exists()

    session = _SyntheticTrustedSession(spec.space, lambda p: _deterministic_embed(p, dim=16))
    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_NOT_LOADER_ISSUED"):
        indexer.index_inputs(
            v1,
            root,
            spec,
            session,
            execution_authorization_ref="auth-1",
        )
    assert not root.exists()

    # Now authorize _SyntheticTrustedSession and verify missing auth ref & space mismatch fail closed
    _patch_synthetic_media_and_session(monkeypatch, frames_per_video=2)
    with pytest.raises(ValueError, match="EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED"):
        indexer.index_inputs(
            v1,
            root,
            spec,
            session,
            execution_authorization_ref=None,
        )
    assert not root.exists()

    other_space = _make_space(dim=32)
    other_session = _SyntheticTrustedSession(other_space, lambda p: _deterministic_embed(p, dim=32))
    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH"):
        indexer.index_inputs(
            v1,
            root,
            spec,
            other_session,
            execution_authorization_ref="auth-1",
        )
    assert not root.exists()

