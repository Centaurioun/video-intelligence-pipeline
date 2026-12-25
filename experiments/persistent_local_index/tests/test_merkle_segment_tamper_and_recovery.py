"""Schema v3 tamper detection, crash recovery, and v2 backward-compatibility tests."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pytest

import persistent_local_index.generation_provenance as provenance
import persistent_local_index.indexer as indexer
import persistent_local_index.search as search
import persistent_local_index.segments as segments_mod
from persistent_local_index.model_space import canonical_json
from persistent_local_index.storage import (
    PersistedSample,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    generation_paths,
    open_or_create_generation,
)

from merkle_segment_test_helpers import (
    SyntheticTrustedSession,
    attest_latest,
    deterministic_embed,
    make_v2_spec,
    make_v3_spec,
    patch_synthetic_media_and_session,
)


def _assert_segment_byte_tamper_fails(paths, target: tuple[Path, object], att_sha: str, text_embedder) -> None:
    root, spec = target
    seg_manifest = segments_mod.load_segment_manifest(paths.segment_manifest, spec)
    seg0 = paths.segments / f"{seg_manifest.segments[0].segment_sha256}.f32"
    orig_bytes = seg0.read_bytes()

    os.chmod(seg0, 0o644)
    with pytest.raises(ValueError, match="PROVENANCE_SEGMENT_NOT_READONLY"):
        provenance.verify_generation_attestation(paths, att_sha, verify_segment_bytes=False)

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

    os.chmod(seg0, 0o644)
    seg0.write_bytes(orig_bytes[:-1])
    os.chmod(seg0, 0o444)
    with pytest.raises(ValueError, match="PROVENANCE_SEGMENT_SIZE_MISMATCH"):
        provenance.verify_generation_attestation(paths, att_sha, verify_segment_bytes=False)

    os.chmod(seg0, 0o644)
    seg0.write_bytes(orig_bytes)
    os.chmod(seg0, 0o444)


def _assert_manifest_tamper_fails(paths, spec, att_sha: str) -> None:
    orig_bytes = paths.segment_manifest.read_bytes()
    data = json.loads(orig_bytes.decode("utf-8"))
    data["segments"][0]["segment_sha256"], data["segments"][1]["segment_sha256"] = (
        data["segments"][1]["segment_sha256"],
        data["segments"][0]["segment_sha256"],
    )
    paths.segment_manifest.write_bytes(canonical_json(data).encode("utf-8"))
    with pytest.raises(ValueError, match="PROVENANCE_MERKLE_ROOT_MISMATCH"):
        provenance.verify_generation_attestation(paths, att_sha, verify_segment_bytes=False)

    data2 = json.loads(orig_bytes.decode("utf-8"))
    data2["space_id"] = "0" * 64
    paths.segment_manifest.write_bytes(canonical_json(data2).encode("utf-8"))
    with pytest.raises(ValueError, match="PROVENANCE_SEGMENT_MANIFEST_MISMATCH:space_id"):
        segments_mod.load_segment_manifest(paths.segment_manifest, spec)

    paths.segment_manifest.write_bytes(orig_bytes[:40])
    with pytest.raises(ValueError, match="PROVENANCE_SEGMENT_MANIFEST_INVALID"):
        provenance.verify_generation_attestation(paths, att_sha, verify_segment_bytes=False)

    paths.segment_manifest.write_bytes(orig_bytes)


def test_tamper_detection_fails_closed_on_segment_and_manifest_mutations(
    tmp_path: Path, monkeypatch
):
    patch_synthetic_media_and_session(monkeypatch, frames_per_video=4)
    spec = make_v3_spec(dim=16)
    root = tmp_path / "index"
    session = SyntheticTrustedSession(spec.space, lambda p: deterministic_embed(p, dim=16))

    v1 = tmp_path / "clip1.mp4"
    v1.write_bytes(b"tamper-target-video")
    indexer.index_inputs(
        v1, root, spec, session, execution_authorization_ref="auth-tamper",
        max_segment_bytes=2 * 16 * 4,
    )
    paths = generation_paths(root / "generations" / spec.generation_id)
    _, att_sha = attest_latest(paths)
    assert len(segments_mod.load_segment_manifest(paths.segment_manifest, spec).segments) == 2

    q_vec = deterministic_embed([v1], dim=16)[0]
    text_embedder = lambda texts: np.stack([q_vec for _ in texts])
    _assert_segment_byte_tamper_fails(paths, (root, spec), att_sha, text_embedder)
    assert provenance.audit_generation_segments(paths, att_sha).receipt["committed_rows"] == 4
    _assert_manifest_tamper_fails(paths, spec, att_sha)
    assert provenance.audit_generation_segments(paths, att_sha).receipt["committed_rows"] == 4


def test_crash_recovery_isolates_orphans_to_staging_and_cleans_up_on_resume(
    tmp_path: Path, monkeypatch
):
    patch_synthetic_media_and_session(monkeypatch, frames_per_video=2)
    spec = make_v3_spec(dim=16)
    root = tmp_path / "index"
    session = SyntheticTrustedSession(spec.space, lambda p: deterministic_embed(p, dim=16))

    v1, v2 = tmp_path / "clip1.mp4", tmp_path / "clip2.mp4"
    v1.write_bytes(b"committed-video")
    v2.write_bytes(b"interrupted-video")
    indexer.index_inputs(v1, root, spec, session, execution_authorization_ref="auth-1")
    paths = generation_paths(root / "generations" / spec.generation_id)
    _, att1 = attest_latest(paths)
    sealed_before = sorted(p.name for p in paths.segments.iterdir())

    orphan_dir = paths.staging / "source-deadbeef1234"
    (orphan_dir / "segments").mkdir(parents=True)
    (orphan_dir / "segments" / ".seg-partial.f32.tmp").write_bytes(b"\x00" * 33)
    (paths.staging / "orphan-file.tmp").write_bytes(b"partial")

    assert provenance.audit_generation_segments(paths, att1).receipt["committed_rows"] == 2
    assert sorted(p.name for p in paths.segments.iterdir()) == sealed_before

    s2 = indexer.index_inputs(
        v2, root, spec, session, base_attestation_sha256=att1, execution_authorization_ref="auth-2"
    )
    assert s2.indexed == 1
    assert list(paths.staging.iterdir()) == [], "resume must clean up orphan staging files"
    _, att2 = attest_latest(paths)
    assert provenance.audit_generation_segments(paths, att2).receipt["committed_rows"] == 4


def _seed_v2_generation(tmp_path: Path, paths, dummy: Path) -> np.ndarray:
    vectors = deterministic_embed([dummy, dummy], dim=16)
    samples = [
        PersistedSample(0, 1, 1000, 0.0, "00:00:00", tmp_path / "t0.jpg"),
        PersistedSample(1000, 1, 1000, 1.0, "00:00:01", tmp_path / "t1.jpg"),
    ]
    sha = hashlib.sha256(b"v2-payload").hexdigest()
    conn = connect_db(paths, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        append_source_segment(
            paths, conn, source_sha256=sha,
            source_metadata={
                "size_bytes": 10, "stream_index": 0, "codec": "synthetic",
                "width": 16, "height": 16, "timebase_num": 1, "timebase_den": 1000,
                "duration_seconds": 2.0, "source_revision": None,
            },
            samples=samples, normalized_vectors=vectors, expected_dim=16,
            _v2_write_permit=_V2_WRITE_PERMIT,
        )
        with conn:
            conn.execute(
                "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
                " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)",
                (str(dummy), sha, 10, 1, "2026-01-01T00:00:00Z"),
            )
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        conn.close()
    return vectors


def test_schema_v2_backward_compatibility_without_silent_mutation(
    tmp_path: Path, monkeypatch
):
    patch_synthetic_media_and_session(monkeypatch, frames_per_video=2)
    v2_spec = make_v2_spec(dim=16)
    root = tmp_path / "index"
    session = SyntheticTrustedSession(v2_spec.space, lambda p: deterministic_embed(p, dim=16))

    paths = open_or_create_generation(root, v2_spec, _v2_write_permit=_V2_WRITE_PERMIT)
    (root / "generations" / ".creation.lock").touch()
    dummy = tmp_path / "v2.mp4"
    dummy.write_bytes(b"v2-payload")
    vectors = _seed_v2_generation(tmp_path, paths, dummy)

    receipt = provenance.finalize_generation_receipt(
        paths, v2_spec, session=session, revision=1, execution_authorization_ref="auth-v2"
    )
    assert receipt.schema_version == 2 and receipt.provenance_contract_version == 1
    assert "vectors" in receipt.artifacts
    _, att_sha = attest_latest(paths)

    before_tree = sorted(str(p.relative_to(paths.root)) for p in paths.root.rglob("*"))
    assert provenance.verify_generation_attestation(paths, att_sha).receipt["schema_version"] == 2
    hits = search.query_generation(
        root, v2_spec, ["q"], lambda texts: np.stack([vectors[0] for _ in texts]),
        top_k=2, expected_attestation_sha256=att_sha,
    )["q"]
    assert len(hits) == 2
    after_tree = sorted(str(p.relative_to(paths.root)) for p in paths.root.rglob("*"))
    assert after_tree == before_tree, "v2 verification/query must never mutate or convert v2 artifacts"
    assert not paths.segment_manifest.exists()
