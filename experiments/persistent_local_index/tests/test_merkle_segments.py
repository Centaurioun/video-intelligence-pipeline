"""Core schema v3 Merkle segment tests: O(delta) append, splitting, query equivalence, and staging locks."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import persistent_local_index.generation_provenance as provenance
import persistent_local_index.indexer as indexer
import persistent_local_index.search as search
import persistent_local_index.segments as segments_mod
from persistent_local_index.storage import WriterLock, generation_paths

from merkle_segment_test_helpers import (
    SyntheticTrustedSession,
    attest_latest,
    deterministic_embed,
    latest_receipt_sha,
    make_v3_spec,
    patch_synthetic_media_and_session,
)


def _track_segment_hashes(monkeypatch) -> list[str]:
    hashed: list[str] = []
    orig_hash = segments_mod._hash_segment_file

    def _tracked(path: Path):
        hashed.append(path.name)
        return orig_hash(path)

    monkeypatch.setattr(segments_mod, "_hash_segment_file", _tracked)
    return hashed


def _assert_rev2_merkle_chain(paths, spec, seg_m1, rev1_chain: tuple[str, str]) -> None:
    r1_sha, att1_sha = rev1_chain
    seg_m2 = segments_mod.load_segment_manifest(paths.segment_manifest, spec)
    assert len(seg_m2.segments) == 2
    assert seg_m2.committed_rows == 8
    assert seg_m2.merkle_root != seg_m1.merkle_root
    assert seg_m2.base_receipt_sha256 == r1_sha
    r2_sha = latest_receipt_sha(paths)
    r2_data = json.loads((paths.root / "provenance" / "receipts" / f"{r2_sha}.json").read_text())
    assert r2_data["artifact_revision"] == 2
    assert r2_data["base_receipt_sha256"] == r1_sha
    assert r2_data["base_attestation_sha256"] == att1_sha
    assert r2_data["artifacts"]["vectors_merkle"]["merkle_root"] == seg_m2.merkle_root


def test_incremental_append_hashes_only_new_segments_and_chains_merkle_root(
    tmp_path: Path, monkeypatch
):
    patch_synthetic_media_and_session(monkeypatch, frames_per_video=4)
    spec = make_v3_spec(dim=16)
    root = tmp_path / "index"
    session = SyntheticTrustedSession(spec.space, lambda p: deterministic_embed(p, dim=16))

    v1, v2, v3 = tmp_path / "clip1.mp4", tmp_path / "clip2.mp4", tmp_path / "clip3.mp4"
    v1.write_bytes(b"video-one-payload")
    v2.write_bytes(b"video-two-payload")
    v3.write_bytes(b"video-three-payload")

    s1 = indexer.index_inputs(v1, root, spec, session, execution_authorization_ref="auth-1")
    assert s1.indexed == 1
    assert s1.failed == 0
    paths = generation_paths(root / "generations" / spec.generation_id)
    assert not paths.vectors.exists(), "schema v3 must not create monolithic vectors.f32"
    seg_m1 = segments_mod.load_segment_manifest(paths.segment_manifest, spec)
    assert len(seg_m1.segments) == 1
    assert seg_m1.committed_rows == 4
    first_seg = paths.segments / f"{seg_m1.segments[0].segment_sha256}.f32"
    assert first_seg.is_file()
    assert (first_seg.stat().st_mode & 0o777) == 0o444
    r1_sha, att1_sha = attest_latest(paths)

    hashed = _track_segment_hashes(monkeypatch)
    s2 = indexer.index_inputs(
        v2, root, spec, session, base_attestation_sha256=att1_sha, execution_authorization_ref="auth-2"
    )
    assert s2.indexed == 1
    assert s2.failed == 0
    assert hashed == [], "incremental append must NOT re-read prior sealed segments"
    _assert_rev2_merkle_chain(paths, spec, seg_m1, (r1_sha, att1_sha))

    hashed.clear()
    _, att2_sha = attest_latest(paths)
    assert len(hashed) == 2

    hashed.clear()
    s3 = indexer.index_inputs(
        v3, root, spec, session, base_attestation_sha256=att2_sha, execution_authorization_ref="auth-3"
    )
    assert s3.indexed == 1
    assert s3.failed == 0
    assert hashed == []
    _, att3_sha = attest_latest(paths)
    assert provenance.audit_generation_segments(paths, att3_sha).receipt["committed_rows"] == 12


def _assert_hits_match_exact_top_k(root: Path, spec, q_vec: np.ndarray, hot_hits) -> None:
    gen_paths, seg_matrix, _mask, close = search.open_generation_for_query(root, spec)
    try:
        dense = seg_matrix.to_numpy()
    finally:
        close()
    all_meta = search.fetch_sample_metadata(gen_paths, 10, list(range(10)), immutable=True)
    ref_hits = search.exact_top_k(dense, q_vec, all_meta, top_k=5)
    assert [h.row_id for h in hot_hits] == [h.row_id for h in ref_hits]
    assert np.allclose(
        [h.score for h in hot_hits], [h.score for h in ref_hits], atol=1e-6, rtol=1e-6
    )


def test_fixed_cap_segment_splitting_and_bit_for_bit_query_equivalence(
    tmp_path: Path, monkeypatch
):
    patch_synthetic_media_and_session(monkeypatch, frames_per_video=5)
    spec = make_v3_spec(dim=16)
    root = tmp_path / "index"
    session = SyntheticTrustedSession(spec.space, lambda p: deterministic_embed(p, dim=16))

    v1, v2 = tmp_path / "clip1.mp4", tmp_path / "clip2.mp4"
    v1.write_bytes(b"alpha-video")
    v2.write_bytes(b"beta-video")

    summary = indexer.index_sources_batch(
        [v1, v2], root, spec, session,
        execution_authorization_ref="auth-split",
        max_segment_bytes=2 * 16 * 4,
    )
    assert summary.indexed == 2
    paths = generation_paths(root / "generations" / spec.generation_id)
    seg_manifest = segments_mod.load_segment_manifest(paths.segment_manifest, spec)
    assert [s.row_count for s in seg_manifest.segments] == [2, 2, 1, 2, 2, 1]
    _, att_sha = attest_latest(paths)

    q_vec = deterministic_embed([v1], dim=16)[0]
    text_embedder = lambda texts: np.stack([q_vec for _ in texts])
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
    _assert_hits_match_exact_top_k(root, spec, q_vec, hot_hits)


def test_staging_runs_outside_creation_and_writer_locks_for_parallel_safety(
    tmp_path: Path, monkeypatch
):
    patch_synthetic_media_and_session(monkeypatch, frames_per_video=2)
    spec = make_v3_spec(dim=16)
    root = tmp_path / "index"
    v1, v2 = tmp_path / "clip1.mp4", tmp_path / "clip2.mp4"
    v1.write_bytes(b"first-video")
    v2.write_bytes(b"second-video")

    base_session = SyntheticTrustedSession(spec.space, lambda p: deterministic_embed(p, dim=16))
    indexer.index_inputs(v1, root, spec, base_session, execution_authorization_ref="auth-1")
    paths = generation_paths(root / "generations" / spec.generation_id)
    _, att1 = attest_latest(paths)

    lock_free_observed = []

    def check_locks_free(_paths):
        with WriterLock(root / "generations" / ".creation.lock"):
            with WriterLock(paths.lock):
                lock_free_observed.append(True)

    observed_session = SyntheticTrustedSession(
        spec.space, lambda p: deterministic_embed(p, dim=16), on_embed=check_locks_free
    )
    s2 = indexer.index_inputs(
        v2, root, spec, observed_session,
        base_attestation_sha256=att1, execution_authorization_ref="auth-2",
    )
    assert s2.indexed == 1
    assert lock_free_observed == [True], "staging/embedding must execute outside exclusive locks"
