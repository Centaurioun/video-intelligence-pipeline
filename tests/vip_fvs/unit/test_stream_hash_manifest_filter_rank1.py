"""Unit and failure-injection tests for Rank 1 streaming and manifest-first filtering.

Covers:
- Manifest-first candidate filtering in ``SourceSnapshotStore.find_verified_snapshot``
  (verifying ``_digest_fd`` is only called on manifest-matched candidates and
  tampered manifests/payloads fail closed).
- Streaming pre-publication SHA-256 in ``vip_fvs.core_analysis`` (zero
  ``Path.read_bytes`` calls; preserves ``SOURCE_CHANGED_BEFORE_PUBLICATION``).
- Streaming ISO-BMFF inspection in ``source_snapshot._read_snapshot_bytes`` and
  ``gate3.container`` (bounded RAM independent of large ``mdat``/``free`` payloads,
  byte-for-byte parity on valid/malformed fixtures, and fail-closed handling for
  truncated reads, oversized ``moov`` boxes, invalid box bounds, unsafe
  permissions, and quota exhaustion).
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import struct
import tracemalloc
from pathlib import Path

import pytest

import gate3.container as container_module
from gate3.fixturegen import build_mp4
import vip_fvs.core_analysis as core_analysis
import vip_fvs.source_snapshot as source_snapshot
from vip_fvs.source_snapshot import (
    SourceSnapshotError,
    SourceSnapshotStore,
)


def _capture_blob(
    store: SourceSnapshotStore,
    tmp_path: Path,
    name: str,
    blob: bytes,
    *,
    authorization_id: str = "auth:synthetic",
    source_revision_id: str | None = "rev:synthetic",
):
    src = tmp_path / name
    src.write_bytes(blob)
    return src, store.capture(
        src,
        expected_sha256=hashlib.sha256(blob).hexdigest(),
        authorization_id=authorization_id,
        source_revision_id=source_revision_id,
    )


# ---------------------------------------------------------------------------
# 1. Manifest-first filtering in SourceSnapshotStore.find_verified_snapshot
# ---------------------------------------------------------------------------


def test_find_verified_snapshot_hashes_only_manifest_matched_candidates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """_digest_fd is called only for the manifest-matched candidate, not all N snapshots."""
    store = SourceSnapshotStore(
        tmp_path / "store", max_source_bytes=1024 * 1024, max_store_bytes=32 * 1024 * 1024,
    )
    captured = []
    for i in range(12):
        blob = f"synthetic-video-payload-{i:02d}-".encode() + bytes([i]) * 2048
        src, snap = _capture_blob(
            store,
            tmp_path,
            f"vid-{i:02d}.mp4",
            blob,
            authorization_id=f"auth:{i:02d}",
            source_revision_id=f"rev:{i:02d}",
        )
        captured.append((src, blob, snap))

    # Re-open a fresh store instance to also exercise cold manifest-index build from disk.
    cold_store = SourceSnapshotStore(
        tmp_path / "store", max_source_bytes=1024 * 1024, max_store_bytes=32 * 1024 * 1024,
    )

    digested_inodes: list[int] = []
    real_digest_fd = source_snapshot._digest_fd

    def counting_digest_fd(fd: int, *, limit: int | None = None):
        digested_inodes.append(os.fstat(fd).st_ino)
        return real_digest_fd(fd, limit=limit)

    monkeypatch.setattr(source_snapshot, "_digest_fd", counting_digest_fd)

    target_src, target_blob, target_snap = captured[7]
    target_sha = hashlib.sha256(target_blob).hexdigest()
    target_media_ino = target_snap.snapshot_path.stat().st_ino
    target_manifest_ino = target_snap.manifest_path.stat().st_ino

    found = cold_store.find_verified_snapshot(
        target_src,
        expected_sha256=target_sha,
        authorization_id="auth:07",
        source_revision_id="rev:07",
    )
    assert found == target_snap
    # Every _digest_fd call must belong strictly to the matched snapshot (its media or manifest).
    assert digested_inodes, "matched candidate must still be cryptographically verified"
    assert set(digested_inodes) <= {target_media_ino, target_manifest_ino}

    # Non-matching authorization_id must trigger zero _digest_fd calls.
    digested_inodes.clear()
    miss = cold_store.find_verified_snapshot(
        target_src,
        expected_sha256=target_sha,
        authorization_id="auth:does-not-exist",
        source_revision_id="rev:07",
    )
    assert miss is None
    assert digested_inodes == []


def test_find_verified_snapshot_fails_closed_on_tampered_payload_or_manifest(
    tmp_path: Path,
) -> None:
    """Tampering with either the matched snapshot bytes or manifest fails closed (returns None)."""
    store = SourceSnapshotStore(
        tmp_path / "store", max_source_bytes=64_000, max_store_bytes=256_000,
    )
    blob1 = b"snapshot-payload-one"
    src1, snap1 = _capture_blob(store, tmp_path, "one.mp4", blob1)
    sha1 = hashlib.sha256(blob1).hexdigest()

    # Tamper media bytes of snap1.
    snap1.snapshot_path.chmod(0o600)
    snap1.snapshot_path.write_bytes(b"snapshot-payload-TAM")
    snap1.snapshot_path.chmod(0o400)

    assert store.find_verified_snapshot(
        src1, expected_sha256=sha1, authorization_id="auth:synthetic", source_revision_id="rev:synthetic",
    ) is None

    # Capture a second snapshot and tamper its manifest permissions (unsafe mode 0o644).
    blob2 = b"snapshot-payload-two"
    src2, snap2 = _capture_blob(store, tmp_path, "two.mp4", blob2)
    sha2 = hashlib.sha256(blob2).hexdigest()
    snap2.manifest_path.chmod(0o644)

    assert store.find_verified_snapshot(
        src2, expected_sha256=sha2, authorization_id="auth:synthetic", source_revision_id="rev:synthetic",
    ) is None

    # Restore mode and tamper manifest JSON content.
    snap2.manifest_path.chmod(0o600)
    manifest = json.loads(snap2.manifest_path.read_text(encoding="utf-8"))
    manifest["authorization_id"] = "auth:tampered"
    snap2.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    snap2.manifest_path.chmod(0o400)

    assert store.find_verified_snapshot(
        src2, expected_sha256=sha2, authorization_id="auth:tampered", source_revision_id="rev:synthetic",
    ) is None


# ---------------------------------------------------------------------------
# 2. Streaming SHA-256 in core_analysis.py (no full-file read_bytes)
# ---------------------------------------------------------------------------


def test_core_analysis_streaming_hash_never_calls_read_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """_sha256_file_streaming computes exact SHA-256 across >1 MiB files without Path.read_bytes."""
    source = tmp_path / "large.bin"
    payload = b"Z" * (1536 * 1024)  # 1.5 MiB
    source.write_bytes(payload)
    expected = hashlib.sha256(payload).hexdigest()

    def forbidden_read_bytes(self: Path) -> bytes:
        raise AssertionError(f"Path.read_bytes must not be called: {self}")

    monkeypatch.setattr(pathlib.Path, "read_bytes", forbidden_read_bytes)
    assert core_analysis._sha256_file_streaming(source) == expected


# ---------------------------------------------------------------------------
# 3. Streaming ISO-BMFF inspection: bounded RAM, parity, and failure injection
# ---------------------------------------------------------------------------


def test_streaming_temporal_binding_bounds_ram_for_large_mdat_payload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Streaming ISO-BMFF binding keeps peak memory O(1) independent of a 16 MiB mdat payload."""
    base_mp4 = build_mp4(
        media_timescale=1000,
        sample_deltas=(40, 40, 80, 80),
        ctts_offsets=(0, 80, -40, -40),
    )
    mdat_payload_size = 16 * 1024 * 1024
    mdat_header = struct.pack(">I4s", 8 + mdat_payload_size, b"mdat")
    # Write large synthetic container directly to disk without holding two copies.
    source = tmp_path / "large-mdat.mp4"
    hasher = hashlib.sha256()
    with source.open("wb") as handle:
        handle.write(base_mp4)
        hasher.update(base_mp4)
        handle.write(mdat_header)
        hasher.update(mdat_header)
        zero_chunk = b"\x00" * (1 << 20)
        for _ in range(16):
            handle.write(zero_chunk)
            hasher.update(zero_chunk)
    expected_sha = hasher.hexdigest()

    store = SourceSnapshotStore(
        tmp_path / "store",
        max_source_bytes=32 * 1024 * 1024,
        max_store_bytes=64 * 1024 * 1024,
    )
    snapshot = store.capture(
        source,
        expected_sha256=expected_sha,
        authorization_id="auth:large",
        source_revision_id="rev:large",
    )

    def forbidden_read_bytes(self: Path) -> bytes:
        raise AssertionError(f"Path.read_bytes must not be called: {self}")

    monkeypatch.setattr(pathlib.Path, "read_bytes", forbidden_read_bytes)

    tracemalloc.start()
    try:
        binding_v1 = store.bind_temporal_authority(
            snapshot, selected_stream_index=0, declared_vfr=True, declared_reordering=True,
        )
        binding_v2 = store.bind_temporal_authority_v2(
            snapshot, selected_stream_index=0, declared_vfr=True, declared_reordering=True,
        )
        _current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert binding_v1.source_sha256 == expected_sha
    assert binding_v2.source_sha256 == expected_sha
    assert binding_v1.pts_ticks == (0, 40, 120, 120)
    assert binding_v2.pts_ticks == (0, 40, 120, 120)
    # Peak Python allocation must stay far below the 16 MiB mdat size (bounded ~1-4 MiB).
    assert peak < 6 * 1024 * 1024, f"streaming peak {peak} bytes was not bounded below mdat size"

    # Also verify container.parse_iso_bmff_timing streams without Path.read_bytes.
    measured = container_module.parse_iso_bmff_timing(snapshot.snapshot_path)
    assert measured["source_bytes_sha256"] == expected_sha
    assert measured["pts_ticks"] == (0, 40, 120, 120)


def test_streaming_failure_injection_oversized_moov_truncated_read_and_invalid_bounds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fail-closed accounting for oversized moov, truncated read, invalid top-level bounds, and quotas."""
    base_mp4 = build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40))

    # 1. Oversized moov metadata cap fails closed with SNAPSHOT_TEMPORAL_METADATA_TOO_LARGE.
    moov_file = tmp_path / "moov.mp4"
    moov_file.write_bytes(base_mp4)
    with pytest.raises(SourceSnapshotError, match="SNAPSHOT_TEMPORAL_METADATA_TOO_LARGE"):
        source_snapshot._read_snapshot_bytes(moov_file, limit=len(base_mp4), max_moov_bytes=16)

    # 2. Truncated read (EOF before fstat size) fails closed with SNAPSHOT_READ_INCOMPLETE.
    real_os_read = os.read
    truncated_once = False

    def short_read(fd: int, n: int) -> bytes:
        nonlocal truncated_once
        if not truncated_once:
            truncated_once = True
            return real_os_read(fd, 8)
        return b""

    monkeypatch.setattr(container_module.os, "read", short_read)
    with pytest.raises(SourceSnapshotError, match="SNAPSHOT_READ_INCOMPLETE"):
        source_snapshot._read_snapshot_bytes(moov_file, limit=len(base_mp4))
    monkeypatch.setattr(container_module.os, "read", real_os_read)

    # 3. Invalid top-level box bounds (declared box extends past EOF) fails closed.
    bad_top_level = base_mp4 + struct.pack(">I4s", 1024, b"free") + b"short"
    bad_file = tmp_path / "bad-top-level.mp4"
    bad_file.write_bytes(bad_top_level)
    with pytest.raises(SourceSnapshotError, match="SNAPSHOT_TEMPORAL_BOX_BOUNDS_INVALID"):
        source_snapshot._read_snapshot_bytes(bad_file, limit=len(bad_top_level))

    # 4. Trailing sub-header bytes (< 8 bytes) fail closed.
    trailing_file = tmp_path / "trailing.mp4"
    trailing_file.write_bytes(base_mp4 + b"123")
    with pytest.raises(SourceSnapshotError, match="SNAPSHOT_TEMPORAL_BOX_BOUNDS_INVALID"):
        source_snapshot._read_snapshot_bytes(trailing_file, limit=len(base_mp4) + 3)

    # 5. Store quota exhaustion fails closed with STORE_QUOTA_EXCEEDED.
    tight_store = SourceSnapshotStore(
        tmp_path / "tight-store", max_source_bytes=64_000, max_store_bytes=1024,
    )
    big_src = tmp_path / "big.bin"
    big_src.write_bytes(b"X" * 2048)
    with pytest.raises(SourceSnapshotError, match="STORE_QUOTA_EXCEEDED"):
        tight_store.capture(
            big_src,
            expected_sha256=hashlib.sha256(b"X" * 2048).hexdigest(),
            authorization_id="auth:quota",
        )


def test_resolved_byte_source_path_streams_without_read_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """gate3.container._resolved_byte_source_path hashes via 1 MiB streaming reads, not read_bytes."""
    source = tmp_path / "resolved.mp4"
    payload = b"R" * (1200 * 1024)
    source.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()

    def forbidden_read_bytes(self: Path) -> bytes:
        raise AssertionError(f"Path.read_bytes must not be called: {self}")

    monkeypatch.setattr(pathlib.Path, "read_bytes", forbidden_read_bytes)
    resolved = container_module._resolved_byte_source_path(
        {"source_path": str(source)}, digest,
    )
    assert resolved == str(source)
