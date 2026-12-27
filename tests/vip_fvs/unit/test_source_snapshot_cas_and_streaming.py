"""Tests for CAS schema_version 2 snapshot store, APFS clonefile fallback, O(1) lookup,
bounded streaming ISO-BMFF/pre-publication verification, and zero-copy indexer reuse.

All fixtures are synthetic local bytes/ISO-BMFF containers; no real media, models,
network, or protected archives are accessed. Native macOS APFS clonefile physical
block sharing (st_blocks) cannot be exercised on Linux and is tested here via
deterministic syscall simulation.
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import pathlib
import shutil
import sqlite3
import struct
import sys
import tracemalloc
from pathlib import Path

import numpy as np
import pytest

from gate3.fixturegen import build_mp4
import persistent_local_index.indexer as indexer_module
from persistent_local_index.model_space import build_generation_spec, SemanticSpace
from persistent_local_index.storage import connect_db, open_or_create_generation
import vip_fvs._streaming_iso_bmff as streaming_bmff_module
import vip_fvs.core_analysis as core_analysis_module
import vip_fvs.source_snapshot as snapshot_module
from vip_fvs.source_snapshot import (
    SourceSnapshotError,
    SourceSnapshotStore,
    VerifiedSourceSnapshot,
    verify_snapshot_evidence,
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _build_padded_mp4(total_size: int) -> bytes:
    base = build_mp4(
        media_timescale=1000,
        sample_deltas=(40, 40, 80, 80),
        ctts_offsets=(0, 80, -40, -40),
    )
    padding = total_size - len(base) - 8
    assert padding > 0
    return base + struct.pack(">I", 8 + padding) + b"free" + (b"P" * padding)


def _write_legacy_v1_snapshot(
    store: SourceSnapshotStore,
    source: Path,
    authorization_id: str,
    source_revision_id: str | None = "rev:legacy-v1",
) -> VerifiedSourceSnapshot:
    """Create a genuine schema_version: 1 UUID snapshot directory without CAS index."""
    snapshot_id = _sha256(authorization_id.encode("utf-8"))[:32]
    content = source.read_bytes()
    digest = _sha256(content)
    snap_dir = store.snapshots / snapshot_id
    snap_dir.mkdir(mode=0o700)
    payload_path = snap_dir / f"source{source.suffix}"
    payload_path.write_bytes(content)
    payload_path.chmod(0o400)
    manifest = {
        "schema_version": 1,
        "snapshot_id": snapshot_id,
        "source_locator": str(source),
        "source_revision_id": source_revision_id,
        "authorization_id": authorization_id,
        "snapshot_sha256": digest,
        "source_byte_count": len(content),
        "max_source_bytes": store.max_source_bytes,
        "max_store_bytes": store.max_store_bytes,
        "retention": "retain_while_evidence_replayable",
        "threat_model": (
            "protects_against_other_users_and_accidental_changes_not_malicious_same_user_processes"
        ),
    }
    manifest_bytes = SourceSnapshotStore._manifest_bytes(manifest)
    manifest_path = snap_dir / "manifest.json"
    manifest_path.write_bytes(manifest_bytes)
    manifest_path.chmod(0o400)
    return VerifiedSourceSnapshot(
        source_locator=str(source),
        snapshot_path=payload_path,
        manifest_path=manifest_path,
        sha256=digest,
        byte_count=len(content),
        authorization_id=authorization_id,
        source_revision_id=source_revision_id,
        manifest_sha256=_sha256(manifest_bytes),
        max_source_bytes=store.max_source_bytes,
        max_store_bytes=store.max_store_bytes,
    )


# ---------------------------------------------------------------------------
# 1. CAS layout & zero-copy reuse on duplicate / unchanged sources
# ---------------------------------------------------------------------------


def test_cas_v2_layout_deduplicates_blob_with_zero_payload_writes_on_reuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    content = b"synthetic-cas-video-payload" * 500
    digest = _sha256(content)
    source_a = tmp_path / "video-a.mp4"
    source_b = tmp_path / "video-b.mp4"
    source_a.write_bytes(content)
    source_b.write_bytes(content)

    store = SourceSnapshotStore(
        tmp_path / "cas-store", max_source_bytes=64_000, max_store_bytes=128_000,
    )
    copy_calls = 0
    real_copy = snapshot_module._copy_source_bytes

    def counting_copy(*args, **kwargs):
        nonlocal copy_calls
        copy_calls += 1
        return real_copy(*args, **kwargs)

    monkeypatch.setattr(snapshot_module, "_copy_source_bytes", counting_copy)

    first = store.capture(
        source_a,
        expected_sha256=digest,
        authorization_id="auth:cas-1",
        source_revision_id="rev:1",
    )
    assert copy_calls == 1
    expected_blob = store.root / "blobs" / digest[:2] / digest
    assert first.snapshot_path == expected_blob
    assert expected_blob.stat().st_mode & 0o777 == 0o400
    assert expected_blob.parent.stat().st_mode & 0o777 == 0o700
    first_manifest = json.loads(first.manifest_path.read_text())
    assert first_manifest["schema_version"] == 2
    assert first_manifest["blob_relpath"] == f"blobs/{digest[:2]}/{digest}"
    assert first_manifest["capture_method"] == "streaming_copy"
    blob_ino = expected_blob.stat().st_ino

    # Second capture of identical bytes from another locator skips payload copy.
    second = store.capture(
        source_b,
        expected_sha256=digest,
        authorization_id="auth:cas-2",
        source_revision_id="rev:2",
    )
    assert copy_calls == 1  # zero payload writes on CAS reuse
    assert second.snapshot_path == expected_blob
    assert expected_blob.stat().st_ino == blob_ino
    assert second.manifest_path != first.manifest_path
    second_manifest = json.loads(second.manifest_path.read_text())
    assert second_manifest["schema_version"] == 2
    assert second_manifest["capture_method"] == "cas_reuse"
    assert verify_snapshot_evidence(first.as_evidence()) is None
    assert verify_snapshot_evidence(second.as_evidence()) is None


def test_cas_reuse_refuses_corrupt_existing_blob_fail_closed(tmp_path: Path) -> None:
    content = b"original-immutable-bytes"
    digest = _sha256(content)
    source = tmp_path / "source.bin"
    source.write_bytes(content)
    store = SourceSnapshotStore(
        tmp_path / "corrupt-cas-store", max_source_bytes=4096, max_store_bytes=16_384,
    )
    snap = store.capture(source, expected_sha256=digest, authorization_id="auth:1")
    # Corrupt the CAS blob on disk while preserving 0o400 permissions.
    snap.snapshot_path.chmod(0o600)
    snap.snapshot_path.write_bytes(b"CORRUPTED-BLOB-CONTENT!!")
    snap.snapshot_path.chmod(0o400)

    with pytest.raises(SourceSnapshotError, match="SNAPSHOT_DIGEST_MISMATCH"):
        store.capture(source, expected_sha256=digest, authorization_id="auth:2")


# ---------------------------------------------------------------------------
# 2. Legacy schema_version: 1 read-only backward compatibility
# ---------------------------------------------------------------------------


def test_legacy_v1_snapshot_remains_readable_and_verifiable(tmp_path: Path) -> None:
    mp4 = build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40))
    source = tmp_path / "legacy.mp4"
    source.write_bytes(mp4)
    store = SourceSnapshotStore(
        tmp_path / "mixed-store", max_source_bytes=64_000, max_store_bytes=128_000,
    )
    legacy = _write_legacy_v1_snapshot(
        store, source, authorization_id="auth:legacy", source_revision_id="rev:legacy",
    )

    loaded = store.load_verified_snapshot(legacy.manifest_path.parent.name)
    assert loaded == legacy
    found = store.find_verified_snapshot(
        source,
        expected_sha256=legacy.sha256,
        authorization_id="auth:legacy",
        source_revision_id="rev:legacy",
    )
    assert found == legacy
    assert verify_snapshot_evidence(legacy.as_evidence()) is None

    binding = store.bind_temporal_authority(
        legacy, selected_stream_index=0, declared_vfr=False, declared_reordering=False,
    )
    assert binding.snapshot_id == legacy.manifest_path.parent.name
    assert binding.pts_ticks == (0, 40, 80, 120)


# ---------------------------------------------------------------------------
# 3. O(1) find_verified_snapshot without hashing unrelated blobs
# ---------------------------------------------------------------------------


def test_find_verified_snapshot_is_o1_and_never_hashes_unrelated_blobs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = SourceSnapshotStore(
        tmp_path / "o1-store", max_source_bytes=64_000, max_store_bytes=512_000,
    )
    captured: list[tuple[Path, VerifiedSourceSnapshot]] = []
    for i in range(10):
        src = tmp_path / f"clip-{i}.bin"
        payload = f"payload-number-{i}-".encode() * 200
        src.write_bytes(payload)
        snap = store.capture(
            src,
            expected_sha256=_sha256(payload),
            authorization_id=f"auth:{i}",
            source_revision_id=f"rev:{i}",
        )
        captured.append((src, snap))

    hashed_sizes: list[int] = []
    real_digest_fd = snapshot_module._digest_fd

    def tracking_digest_fd(fd: int, *, limit: int | None = None):
        hashed_sizes.append(os.fstat(fd).st_size)
        return real_digest_fd(fd, limit=limit)

    monkeypatch.setattr(snapshot_module, "_digest_fd", tracking_digest_fd)

    target_src, target_snap = captured[7]
    found = store.find_verified_snapshot(
        target_src,
        expected_sha256=target_snap.sha256,
        authorization_id="auth:7",
        source_revision_id="rev:7",
    )
    assert found == target_snap
    # Only target_snap's manifest (in load + verify) and target_snap's blob (once in verify)
    # should be hashed — ZERO unrelated blobs!
    blob_hashes = [sz for sz in hashed_sizes if sz == target_snap.byte_count]
    assert len(blob_hashes) == 1
    assert len(hashed_sizes) <= 3


def test_find_verified_snapshot_legacy_v1_skips_hashing_unrelated_blobs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = SourceSnapshotStore(
        tmp_path / "legacy-o1-store", max_source_bytes=64_000, max_store_bytes=512_000,
    )
    snaps: list[tuple[Path, VerifiedSourceSnapshot]] = []
    for i in range(5):
        src = tmp_path / f"v1-{i}.bin"
        src.write_bytes(f"legacy-payload-{i}-".encode() * 150)
        snaps.append((
            src,
            _write_legacy_v1_snapshot(
                store, src, authorization_id=f"auth:v1-{i}",
                source_revision_id=f"rev:v1-{i}",
            ),
        ))

    blob_digests = 0
    real_digest_fd = snapshot_module._digest_fd

    def tracking_digest_fd(fd: int, *, limit: int | None = None):
        nonlocal blob_digests
        if os.fstat(fd).st_size > 1500:
            blob_digests += 1
        return real_digest_fd(fd, limit=limit)

    monkeypatch.setattr(snapshot_module, "_digest_fd", tracking_digest_fd)

    target_src, target_snap = snaps[3]
    found = store.find_verified_snapshot(
        target_src,
        expected_sha256=target_snap.sha256,
        authorization_id="auth:v1-3",
        source_revision_id="rev:v1-3",
    )
    assert found == target_snap
    assert blob_digests == 1


# ---------------------------------------------------------------------------
# 4. Simulated macOS APFS clonefile path & automatic streaming fallback
# ---------------------------------------------------------------------------


def test_apfs_clonefile_verified_isolated_and_mutation_safe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    content = b"apfs-cow-clone-source-bytes" * 100
    digest = _sha256(content)
    source = tmp_path / "source.mp4"
    source.write_bytes(content)

    clone_calls: list[tuple[Path, Path]] = []

    def simulated_clonefile(src: Path, dst: Path) -> None:
        clone_calls.append((src, dst))
        shutil.copyfile(src, dst)

    monkeypatch.setattr(snapshot_module.sys, "platform", "darwin")
    monkeypatch.setattr(snapshot_module, "_same_device", lambda _s, _fd: True)
    monkeypatch.setattr(snapshot_module, "_clonefile_nofollow", simulated_clonefile)

    store = SourceSnapshotStore(
        tmp_path / "apfs-store",
        max_source_bytes=64_000,
        max_store_bytes=128_000,
        enable_clonefile=True,
    )
    snap = store.capture(source, expected_sha256=digest, authorization_id="auth:apfs")
    assert len(clone_calls) == 1
    assert snap.snapshot_path.stat().st_mode & 0o777 == 0o400
    manifest = json.loads(snap.manifest_path.read_text())
    assert manifest["capture_method"] == "apfs_clonefile"

    # Mutating original source leaves the retained CAS blob completely unchanged.
    source.write_bytes(b"MUTATED-BY-USER" * 200)
    assert snap.snapshot_path.read_bytes() == content
    assert store.verify(snap) is None


@pytest.mark.parametrize("err_no", [
    errno.EXDEV,
    getattr(errno, "ENOTSUP", errno.EOPNOTSUPP),
    errno.ENOSYS,
])
def test_apfs_clonefile_falls_back_cleanly_to_streaming_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, err_no: int,
) -> None:
    content = b"cross-volume-or-unsupported-bytes" * 50
    digest = _sha256(content)
    source = tmp_path / "external.mp4"
    source.write_bytes(content)

    clone_attempts = 0

    def failing_clonefile(src: Path, dst: Path) -> None:
        nonlocal clone_attempts
        clone_attempts += 1
        raise OSError(err_no, os.strerror(err_no), str(src), None, str(dst))

    monkeypatch.setattr(snapshot_module.sys, "platform", "darwin")
    monkeypatch.setattr(snapshot_module, "_same_device", lambda _s, _fd: True)
    monkeypatch.setattr(snapshot_module, "_clonefile_nofollow", failing_clonefile)

    store = SourceSnapshotStore(
        tmp_path / f"fallback-{err_no}",
        max_source_bytes=64_000,
        max_store_bytes=128_000,
        enable_clonefile=True,
    )
    snap = store.capture(source, expected_sha256=digest, authorization_id="auth:fallback")
    assert clone_attempts == 1
    manifest = json.loads(snap.manifest_path.read_text())
    assert manifest["capture_method"] == "streaming_copy"
    assert snap.snapshot_path.read_bytes() == content
    assert store.verify(snap) is None


def test_apfs_clonefile_cross_device_skips_clonefile_and_falls_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    content = b"cross-device-bytes" * 40
    digest = _sha256(content)
    source = tmp_path / "other-vol.mp4"
    source.write_bytes(content)

    def forbid_clonefile(src: Path, dst: Path) -> None:
        raise AssertionError("_clonefile_nofollow must not be called across devices")

    monkeypatch.setattr(snapshot_module.sys, "platform", "darwin")
    monkeypatch.setattr(snapshot_module, "_same_device", lambda _s, _fd: False)
    monkeypatch.setattr(snapshot_module, "_clonefile_nofollow", forbid_clonefile)

    store = SourceSnapshotStore(
        tmp_path / "xdev-store",
        max_source_bytes=64_000,
        max_store_bytes=128_000,
        enable_clonefile=True,
    )
    snap = store.capture(source, expected_sha256=digest, authorization_id="auth:xdev")
    manifest = json.loads(snap.manifest_path.read_text())
    assert manifest["capture_method"] == "streaming_copy"
    assert store.verify(snap) is None


def test_apfs_clonefile_unexpected_error_and_corrupt_clone_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    content = b"clone-failure-bytes" * 20
    digest = _sha256(content)
    source = tmp_path / "src.mp4"
    source.write_bytes(content)

    monkeypatch.setattr(snapshot_module.sys, "platform", "darwin")
    monkeypatch.setattr(snapshot_module, "_same_device", lambda _s, _fd: True)

    # 1. Unexpected EIO fails closed without fallback or retention.
    def eio_clonefile(src: Path, dst: Path) -> None:
        raise OSError(errno.EIO, "simulated I/O error")

    monkeypatch.setattr(snapshot_module, "_clonefile_nofollow", eio_clonefile)
    store_eio = SourceSnapshotStore(
        tmp_path / "eio-store", max_source_bytes=64_000, max_store_bytes=128_000, enable_clonefile=True,
    )
    with pytest.raises(SourceSnapshotError, match="SOURCE_SNAPSHOT_CAPTURE_FAILED"):
        store_eio.capture(source, expected_sha256=digest, authorization_id="auth:eio")
    assert store_eio._retained_bytes() == 0

    # 2. Cloned file whose bytes fail full SHA-256 verification fails closed.
    def corrupt_clonefile(src: Path, dst: Path) -> None:
        dst.write_bytes(b"X" * len(content))

    monkeypatch.setattr(snapshot_module, "_clonefile_nofollow", corrupt_clonefile)
    store_corrupt = SourceSnapshotStore(
        tmp_path / "corrupt-clone-store", max_source_bytes=64_000, max_store_bytes=128_000, enable_clonefile=True,
    )
    with pytest.raises(SourceSnapshotError, match="SOURCE_DIGEST_MISMATCH"):
        store_corrupt.capture(source, expected_sha256=digest, authorization_id="auth:corrupt")
    assert store_corrupt._retained_bytes() == 0


# ---------------------------------------------------------------------------
# 5. Deterministic quota accounting for CAS deduplication & CoW clones
# ---------------------------------------------------------------------------


def test_quota_accounting_deduplicates_cas_blob_and_enforces_receipt_limit(
    tmp_path: Path,
) -> None:
    content = b"Q" * 3000
    digest = _sha256(content)
    source = tmp_path / "quota.bin"
    source.write_bytes(content)
    # Tight store quota: room for 1 blob (3000) + 4096 reservation + several receipts,
    # NOT enough for 2 copies of the 3000-byte blob if they were duplicated.
    store = SourceSnapshotStore(
        tmp_path / "quota-store", max_source_bytes=4000, max_store_bytes=7500,
    )
    snap1 = store.capture(source, expected_sha256=digest, authorization_id="auth:q1")
    snap2 = store.capture(source, expected_sha256=digest, authorization_id="auth:q2")
    snap3 = store.capture(source, expected_sha256=digest, authorization_id="auth:q3")
    assert snap1.snapshot_path == snap2.snapshot_path == snap3.snapshot_path

    # A different 1000-byte source must fail closed with STORE_QUOTA_EXCEEDED.
    other = tmp_path / "other.bin"
    other.write_bytes(b"R" * 1000)
    with pytest.raises(SourceSnapshotError, match="STORE_QUOTA_EXCEEDED"):
        store.capture(other, expected_sha256=_sha256(b"R" * 1000), authorization_id="auth:q4")


# ---------------------------------------------------------------------------
# 6. Bounded streaming RAM for ISO-BMFF temporal binding & core_analysis
# ---------------------------------------------------------------------------


def test_streaming_iso_bmff_binding_and_parse_stay_bounded_in_ram(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    size = 8 * 1024 * 1024  # 8 MiB file with ~8 MiB 'free' box
    blob = _build_padded_mp4(size)
    digest = _sha256(blob)
    source = tmp_path / "large-padded.mp4"
    source.write_bytes(blob)
    store = SourceSnapshotStore(
        tmp_path / "stream-store", max_source_bytes=size * 2, max_store_bytes=size * 4,
    )
    snap = store.capture(
        source,
        expected_sha256=digest,
        authorization_id="auth:stream",
        source_revision_id="rev:stream",
    )
    del blob

    def forbid_read_bytes(self):
        raise AssertionError(f"Path.read_bytes() must not be called on {self}")

    monkeypatch.setattr(pathlib.Path, "read_bytes", forbid_read_bytes)

    tracemalloc.start()
    try:
        parsed = streaming_bmff_module.parse_iso_bmff_timing_streaming(snap.snapshot_path)
        binding_v1 = store.bind_temporal_authority(
            snap, selected_stream_index=0, declared_vfr=True, declared_reordering=True,
        )
        binding_v2 = store.bind_temporal_authority_v2(
            snap, selected_stream_index=0, declared_vfr=True, declared_reordering=True,
        )
        _cur, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert parsed["source_bytes_sha256"] == digest
    assert binding_v1.source_sha256 == digest
    assert binding_v2.source_sha256 == digest
    # Peak RAM must stay far below the 8 MiB file size (bounded 1 MiB chunk + tiny moov).
    assert peak < 3 * 1024 * 1024, f"peak RAM {peak} bytes exceeded 3 MiB on 8 MiB file"


def test_core_analysis_streaming_digest_avoids_read_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "video.mp4"
    content = b"0123456789abcdef" * 100_000
    source.write_bytes(content)

    def forbid_read_bytes(self):
        raise AssertionError("read_bytes must not be called")

    monkeypatch.setattr(pathlib.Path, "read_bytes", forbid_read_bytes)
    assert core_analysis_module._sha256_file_streaming(source) == _sha256(content)


# ---------------------------------------------------------------------------
# 7. Indexer unchanged & duplicate reuse: 1 streaming SHA-256 pass, 0 copies
# ---------------------------------------------------------------------------


def _seed_complete_indexer_generation(tmp_path: Path):
    """Create a synthetic generation with one COMPLETE source and two identical files."""
    media = tmp_path / "media"
    media.mkdir()
    src_a = media / "clip-a.mp4"
    src_b = media / "clip-b-dup.mp4"
    content = b"synthetic-indexer-video-bytes" * 200
    src_a.write_bytes(content)
    src_b.write_bytes(content)
    digest = _sha256(content)

    space = SemanticSpace(
        model_identity="synthetic/test",
        frozen_revision="rev-1",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="v1",
        embedding_dim=4,
        dtype="float32",
        normalization="l2",
    )
    spec = build_generation_spec(space, sampling_interval_seconds=2.0)
    generation = open_or_create_generation(tmp_path / "index-root", spec)

    conn = connect_db(generation)
    try:
        with conn:
            conn.execute(
                "INSERT INTO source_objects (source_sha256, source_revision, size_bytes,"
                " stream_index, codec, width, height, timebase_num, timebase_den,"
                " duration_seconds, state, active, row_start, row_end)"
                " VALUES (?, NULL, ?, 0, 'h264', 16, 16, 1, 1000, 1.0, 'COMPLETE', 1, 0, 1)",
                (digest, len(content)),
            )
            conn.execute(
                "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
                " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)",
                (str(src_a), digest, len(content), src_a.stat().st_mtime_ns, "2026-01-01T00:00:00Z"),
            )
            conn.execute(
                "INSERT INTO samples (row_id, source_sha256, stream_index, pts,"
                " timebase_num, timebase_den, pts_time, timestamp_human, thumbnail_relpath, active)"
                " VALUES (0, ?, 0, 0, 1, 1000, 0.0, '00:00:00.000', 'thumbs/000000.jpg', 1)",
                (digest,),
            )
            conn.execute(
                "UPDATE generation_state SET committed_row_count=1, committed_vector_bytes=16 WHERE singleton=1"
            )
        generation.vectors.write_bytes(np.zeros((1, 4), dtype="<f4").tobytes())
    finally:
        conn.close()
    return generation, spec, src_a, src_b, digest


def _forbid_copy_and_embed(monkeypatch: pytest.MonkeyPatch):
    def forbid_copy(*_args, **_kwargs):
        raise AssertionError("_copy_source_snapshot must not be called for COMPLETE sources")

    def dummy_embedder(_paths):
        raise AssertionError("embedder must not be called for COMPLETE sources")

    monkeypatch.setattr(indexer_module, "_copy_source_snapshot", forbid_copy)
    return dummy_embedder


def test_indexer_skips_copy_and_double_hash_for_unchanged_and_duplicate_sources(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    generation, spec, src_a, src_b, digest = _seed_complete_indexer_generation(tmp_path)
    dummy_embedder = _forbid_copy_and_embed(monkeypatch)

    observe_calls: list[Path] = []
    sha256_calls: list[Path] = []
    real_observe = indexer_module._observe_source_locator
    real_sha256 = indexer_module.sha256_file

    def counting_observe(path: Path):
        observe_calls.append(Path(path))
        return real_observe(path)

    def counting_sha256(path: Path) -> str:
        sha256_calls.append(Path(path))
        return real_sha256(path)

    monkeypatch.setattr(indexer_module, "_observe_source_locator", counting_observe)
    monkeypatch.setattr(indexer_module, "sha256_file", counting_sha256)

    res_unchanged = indexer_module.index_one_source(src_a, generation, spec, dummy_embedder)
    assert res_unchanged.disposition == "SKIPPED_UNCHANGED"
    assert res_unchanged.source_sha256 == digest
    assert observe_calls == [src_a]
    assert sha256_calls == []

    observe_calls.clear()
    res_dup = indexer_module.index_one_source(src_b, generation, spec, dummy_embedder)
    assert res_dup.disposition == "REUSED_DUPLICATE"
    assert res_dup.source_sha256 == digest
    assert observe_calls == [src_b]
    assert sha256_calls == []


def test_indexer_reuse_fails_closed_on_mid_check_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    generation, spec, src_a, _src_b, _digest = _seed_complete_indexer_generation(tmp_path)
    dummy_embedder = _forbid_copy_and_embed(monkeypatch)

    real_fp = indexer_module._source_stat_fingerprint
    fp_calls = 0

    def mutating_fp(video: Path):
        nonlocal fp_calls
        fp_calls += 1
        fp = real_fp(video)
        if fp_calls == 3:
            return (fp[0], fp[1], fp[2] + 1, fp[3], fp[4])
        return fp

    monkeypatch.setattr(indexer_module, "_source_stat_fingerprint", mutating_fp)
    res_mutated = indexer_module.index_one_source(src_a, generation, spec, dummy_embedder)
    assert res_mutated.disposition == "FAILED"
    assert res_mutated.error is not None and "SOURCE_CHANGED_DURING_INDEXING" in res_mutated.error
