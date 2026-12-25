"""Content-addressed fixed-cap vector segments and Merkle hash-chain provenance (schema v3 / contract v2).

Each sealed segment file lives at ``segments/<segment_sha256>.f32`` with read-only
permissions (``0o444``) and is never overwritten or appended in place. A deterministic
``segment_manifest.json`` maps ordered global ``row_id`` ranges ``[row_start, row_end)``
to segment digests and byte lengths, bound together by a domain-separated SHA-256
Merkle root.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np

from persistent_local_index.model_space import GenerationSpec, canonical_json

SEGMENT_SCHEMA_VERSION = 3
SEGMENT_PROVENANCE_CONTRACT_VERSION = 2

#: Default fixed cap per immutable segment file (16 MiB, row-aligned at write time).
DEFAULT_MAX_SEGMENT_BYTES = 16 * 1024 * 1024

#: L2-normalized rows must sit on the unit sphere; allow only float32 tolerance.
_UNIT_NORM_TOLERANCE = 1e-4

_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")

_MERKLE_EMPTY_PREFIX = b"vip-merkle-empty-v2"
_MERKLE_LEAF_PREFIX = b"vip-merkle-leaf-v2\0"
_MERKLE_NODE_PREFIX = b"vip-merkle-node-v2\0"


@dataclass(frozen=True)
class SegmentEntry:
    """One immutable content-addressed vector segment in global row order."""

    segment_index: int
    segment_sha256: str
    row_start: int
    row_end: int
    row_count: int
    byte_length: int

    def to_dict(self) -> dict[str, object]:
        return {
            "segment_index": self.segment_index,
            "segment_sha256": self.segment_sha256,
            "row_start": self.row_start,
            "row_end": self.row_end,
            "row_count": self.row_count,
            "byte_length": self.byte_length,
        }


@dataclass(frozen=True)
class StagedSegment:
    """A staged vector segment written outside the exclusive lock with digest computed once."""

    stage_path: Path
    segment_sha256: str
    row_count: int
    byte_length: int


@dataclass(frozen=True)
class SegmentManifest:
    """Deterministic segment index bound to a generation's space, sampling policy, and Merkle root."""

    schema_version: int
    provenance_contract_version: int
    generation_id: str
    space_id: str
    sampling_policy_id: str
    sampling_policy_version: int
    sampling_interval_seconds: float
    selected_stream_policy: str
    embedding_dim: int
    dtype: str
    normalization: str
    base_receipt_sha256: str | None
    committed_rows: int
    committed_vector_bytes: int
    merkle_root: str
    segments: tuple[SegmentEntry, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "provenance_contract_version": self.provenance_contract_version,
            "generation_id": self.generation_id,
            "space_id": self.space_id,
            "sampling_policy_id": self.sampling_policy_id,
            "sampling_policy_version": self.sampling_policy_version,
            "sampling_interval_seconds": self.sampling_interval_seconds,
            "selected_stream_policy": self.selected_stream_policy,
            "embedding_dim": self.embedding_dim,
            "dtype": self.dtype,
            "normalization": self.normalization,
            "base_receipt_sha256": self.base_receipt_sha256,
            "committed_rows": self.committed_rows,
            "committed_vector_bytes": self.committed_vector_bytes,
            "merkle_root": self.merkle_root,
            "segments": [entry.to_dict() for entry in self.segments],
        }


def _is_valid_sha256(value: object) -> bool:
    return isinstance(value, str) and _SHA256_HEX_RE.fullmatch(value) is not None


def segment_leaf_digest(
    segment_sha256: str,
    *,
    row_start: int,
    row_end: int,
    byte_length: int,
) -> str:
    """Domain-separated Merkle leaf digest binding content digest and global row range."""
    if not _is_valid_sha256(segment_sha256):
        raise ValueError(f"SEGMENT_DIGEST_INVALID:{segment_sha256!r}")
    payload = canonical_json(
        {
            "segment_sha256": segment_sha256,
            "row_start": int(row_start),
            "row_end": int(row_end),
            "byte_length": int(byte_length),
        }
    ).encode("utf-8")
    return hashlib.sha256(_MERKLE_LEAF_PREFIX + payload).hexdigest()


def compute_segments_merkle_root(segments: Sequence[SegmentEntry]) -> str:
    """Compute the deterministic binary Merkle root over ordered segment entries.

    Odd nodes at any level are promoted without duplication so second-preimage
    and odd-leaf duplication attacks are impossible.
    """
    if not segments:
        return hashlib.sha256(_MERKLE_EMPTY_PREFIX).hexdigest()
    level = [
        segment_leaf_digest(
            entry.segment_sha256,
            row_start=entry.row_start,
            row_end=entry.row_end,
            byte_length=entry.byte_length,
        )
        for entry in segments
    ]
    while len(level) > 1:
        next_level: list[str] = []
        for idx in range(0, len(level), 2):
            if idx + 1 < len(level):
                pair = level[idx].encode("ascii") + b":" + level[idx + 1].encode("ascii")
                next_level.append(hashlib.sha256(_MERKLE_NODE_PREFIX + pair).hexdigest())
            else:
                next_level.append(level[idx])
        level = next_level
    return level[0]


def build_segment_manifest(
    spec: GenerationSpec,
    segments: Sequence[SegmentEntry],
    *,
    base_receipt_sha256: str | None = None,
) -> SegmentManifest:
    """Construct a validated SegmentManifest from ordered segment entries."""
    if spec.schema_version != SEGMENT_SCHEMA_VERSION or spec.provenance_contract_version != SEGMENT_PROVENANCE_CONTRACT_VERSION:
        raise ValueError("SEGMENT_MANIFEST_REQUIRES_SCHEMA_V3_CONTRACT_V2")
    if base_receipt_sha256 is not None and not _is_valid_sha256(base_receipt_sha256):
        raise ValueError("SEGMENT_MANIFEST_BASE_RECEIPT_INVALID")
    row_width = spec.space.embedding_dim * 4
    expected_row = 0
    total_bytes = 0
    normalized: list[SegmentEntry] = []
    for idx, entry in enumerate(segments):
        if entry.segment_index != idx:
            raise ValueError(f"SEGMENT_INDEX_NON_CONTIGUOUS:{entry.segment_index}!={idx}")
        if not _is_valid_sha256(entry.segment_sha256):
            raise ValueError(f"SEGMENT_DIGEST_INVALID:{entry.segment_sha256!r}")
        if entry.row_count <= 0 or entry.row_start != expected_row or entry.row_end != expected_row + entry.row_count:
            raise ValueError(
                f"SEGMENT_ROW_RANGE_INVALID:idx={idx}:start={entry.row_start}:end={entry.row_end}:expected={expected_row}"
            )
        if entry.byte_length != entry.row_count * row_width:
            raise ValueError(
                f"SEGMENT_BYTE_LENGTH_INVALID:idx={idx}:bytes={entry.byte_length}:expected={entry.row_count * row_width}"
            )
        expected_row = entry.row_end
        total_bytes += entry.byte_length
        normalized.append(entry)
    ordered = tuple(normalized)
    merkle_root = compute_segments_merkle_root(ordered)
    return SegmentManifest(
        schema_version=spec.schema_version,
        provenance_contract_version=spec.provenance_contract_version,
        generation_id=spec.generation_id,
        space_id=spec.space_id,
        sampling_policy_id=spec.sampling_policy_id,
        sampling_policy_version=spec.sampling_policy_version,
        sampling_interval_seconds=spec.sampling_interval_seconds,
        selected_stream_policy=spec.selected_stream_policy,
        embedding_dim=spec.space.embedding_dim,
        dtype=spec.space.dtype,
        normalization=spec.space.normalization,
        base_receipt_sha256=base_receipt_sha256,
        committed_rows=expected_row,
        committed_vector_bytes=total_bytes,
        merkle_root=merkle_root,
        segments=ordered,
    )


def write_segment_manifest(path: Path, manifest: SegmentManifest) -> bytes:
    """Atomically write canonical JSON segment manifest via temp file + fsync + os.replace."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = canonical_json(manifest.to_dict()).encode("utf-8")
    handle, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".segment-manifest-", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as fh:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return encoded


def load_segment_manifest(path: Path, spec: GenerationSpec) -> SegmentManifest:
    """Load and fail-closed validate ``segment_manifest.json`` against ``spec``."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"PROVENANCE_SEGMENT_MANIFEST_MISSING:{path.name}")
    try:
        raw = path.read_bytes()
        payload = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise ValueError("PROVENANCE_SEGMENT_MANIFEST_INVALID") from exc
    if not isinstance(payload, dict):
        raise ValueError("PROVENANCE_SEGMENT_MANIFEST_INVALID")
    if canonical_json(payload).encode("utf-8") != raw:
        raise ValueError("PROVENANCE_SEGMENT_MANIFEST_NONCANONICAL")
    return parse_segment_manifest(payload, spec)


def parse_segment_manifest(payload: Mapping[str, object], spec: GenerationSpec) -> SegmentManifest:
    """Validate a decoded segment manifest mapping against ``spec`` and Merkle root."""
    expected_fields = {
        "schema_version": spec.schema_version,
        "provenance_contract_version": spec.provenance_contract_version,
        "generation_id": spec.generation_id,
        "space_id": spec.space_id,
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
        "embedding_dim": spec.space.embedding_dim,
        "dtype": spec.space.dtype,
        "normalization": spec.space.normalization,
    }
    for key, expected in expected_fields.items():
        if payload.get(key) != expected:
            raise ValueError(f"PROVENANCE_SEGMENT_MANIFEST_MISMATCH:{key}")

    base_receipt = payload.get("base_receipt_sha256")
    if base_receipt is not None and not _is_valid_sha256(base_receipt):
        raise ValueError("PROVENANCE_SEGMENT_MANIFEST_INVALID_BASE_RECEIPT")

    raw_segments = payload.get("segments")
    if not isinstance(raw_segments, list):
        raise ValueError("PROVENANCE_SEGMENT_MANIFEST_INVALID_SEGMENTS")

    row_width = spec.space.embedding_dim * 4
    expected_row = 0
    total_bytes = 0
    entries: list[SegmentEntry] = []
    for idx, item in enumerate(raw_segments):
        if not isinstance(item, Mapping):
            raise ValueError("PROVENANCE_SEGMENT_ENTRY_INVALID")
        seg_index = item.get("segment_index")
        seg_sha = item.get("segment_sha256")
        row_start = item.get("row_start")
        row_end = item.get("row_end")
        row_count = item.get("row_count")
        byte_length = item.get("byte_length")
        if (
            type(seg_index) is not int
            or seg_index != idx
            or not _is_valid_sha256(seg_sha)
            or type(row_start) is not int
            or type(row_end) is not int
            or type(row_count) is not int
            or type(byte_length) is not int
            or row_count <= 0
            or row_start != expected_row
            or row_end != expected_row + row_count
            or byte_length != row_count * row_width
        ):
            raise ValueError(f"PROVENANCE_SEGMENT_ENTRY_INVALID:{idx}")
        expected_row = row_end
        total_bytes += byte_length
        entries.append(
            SegmentEntry(
                segment_index=seg_index,
                segment_sha256=str(seg_sha),
                row_start=row_start,
                row_end=row_end,
                row_count=row_count,
                byte_length=byte_length,
            )
        )

    committed_rows = payload.get("committed_rows")
    committed_vector_bytes = payload.get("committed_vector_bytes")
    if (
        type(committed_rows) is not int
        or type(committed_vector_bytes) is not int
        or committed_rows != expected_row
        or committed_vector_bytes != total_bytes
    ):
        raise ValueError("PROVENANCE_SEGMENT_COMMITTED_COUNTS_MISMATCH")

    merkle_root = payload.get("merkle_root")
    computed_root = compute_segments_merkle_root(entries)
    if not _is_valid_sha256(merkle_root) or merkle_root != computed_root:
        raise ValueError("PROVENANCE_MERKLE_ROOT_MISMATCH")

    return SegmentManifest(
        schema_version=spec.schema_version,
        provenance_contract_version=int(spec.provenance_contract_version),
        generation_id=spec.generation_id,
        space_id=spec.space_id,
        sampling_policy_id=spec.sampling_policy_id,
        sampling_policy_version=spec.sampling_policy_version,
        sampling_interval_seconds=spec.sampling_interval_seconds,
        selected_stream_policy=spec.selected_stream_policy,
        embedding_dim=spec.space.embedding_dim,
        dtype=spec.space.dtype,
        normalization=spec.space.normalization,
        base_receipt_sha256=base_receipt,
        committed_rows=committed_rows,
        committed_vector_bytes=committed_vector_bytes,
        merkle_root=computed_root,
        segments=tuple(entries),
    )


def _validate_stage_vectors(
    normalized_vectors: np.ndarray, *, expected_dim: int
) -> np.ndarray:
    array = np.asarray(normalized_vectors)
    if type(expected_dim) is not int or expected_dim <= 0:
        raise ValueError(f"VECTOR_DIM_INVALID:{expected_dim}")
    if array.ndim != 2 or array.shape[1] != expected_dim or array.shape[0] <= 0:
        raise ValueError(f"VECTOR_SHAPE:{array.shape}")
    if array.dtype != np.float32:
        raise ValueError(f"VECTOR_DTYPE:{array.dtype}")
    if not np.isfinite(array).all():
        raise ValueError("VECTOR_NON_FINITE")
    norms = np.linalg.norm(array, axis=1)
    if not np.allclose(norms, 1.0, atol=_UNIT_NORM_TOLERANCE, rtol=0):
        raise ValueError(f"VECTOR_NOT_UNIT_NORM:max_deviation={float(np.abs(norms - 1).max())}")
    return np.ascontiguousarray(array, dtype="<f4")


def stage_vector_segments(
    normalized_vectors: np.ndarray,
    staging_dir: Path,
    *,
    expected_dim: int,
    max_segment_bytes: int = DEFAULT_MAX_SEGMENT_BYTES,
) -> tuple[StagedSegment, ...]:
    """Stream validated vectors into fixed-cap staged segment files, hashing each once."""
    vectors = _validate_stage_vectors(normalized_vectors, expected_dim=expected_dim)
    row_width = expected_dim * 4
    if type(max_segment_bytes) is not int or max_segment_bytes < row_width:
        raise ValueError(f"SEGMENT_MAX_BYTES_INVALID:{max_segment_bytes}:{row_width}")
    rows_per_segment = max_segment_bytes // row_width
    staging_dir = Path(staging_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)

    staged: list[StagedSegment] = []
    total_rows = int(vectors.shape[0])
    stream_chunk_bytes = 1 << 20
    for start in range(0, total_rows, rows_per_segment):
        end = min(start + rows_per_segment, total_rows)
        chunk = np.ascontiguousarray(vectors[start:end], dtype="<f4")
        raw = memoryview(chunk).cast("B")
        fd, tmp_name = tempfile.mkstemp(dir=str(staging_dir), prefix=".seg-", suffix=".f32.tmp")
        hasher = hashlib.sha256()
        try:
            with os.fdopen(fd, "wb") as fh:
                for offset in range(0, len(raw), stream_chunk_bytes):
                    piece = raw[offset : offset + stream_chunk_bytes]
                    hasher.update(piece)
                    fh.write(piece)
                fh.flush()
                os.fsync(fh.fileno())
        except BaseException:
            Path(tmp_name).unlink(missing_ok=True)
            raise
        staged.append(
            StagedSegment(
                stage_path=Path(tmp_name),
                segment_sha256=hasher.hexdigest(),
                row_count=end - start,
                byte_length=len(raw),
            )
        )
    return tuple(staged)


def _assert_sealed_segment_stat(path: Path, expected_bytes: int) -> os.stat_result:
    """Verify a sealed segment is a regular single-link read-only file of exact size."""
    try:
        info = path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"PROVENANCE_SEGMENT_MISSING:{path.name}") from exc
    except OSError as exc:
        raise ValueError(f"PROVENANCE_SEGMENT_UNREADABLE:{path.name}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"PROVENANCE_SEGMENT_SYMLINK_REFUSED:{path.name}")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"PROVENANCE_SEGMENT_NOT_REGULAR:{path.name}")
    if info.st_nlink != 1:
        raise ValueError(f"PROVENANCE_SEGMENT_HARDLINK_REFUSED:{path.name}")
    if (info.st_mode & 0o222) != 0:
        raise ValueError(f"PROVENANCE_SEGMENT_NOT_READONLY:{path.name}")
    if info.st_size != expected_bytes:
        raise ValueError(f"PROVENANCE_SEGMENT_SIZE_MISMATCH:{path.name}:{info.st_size}!={expected_bytes}")
    return info


def publish_staged_segments(
    staged_segments: Sequence[StagedSegment],
    segments_dir: Path,
) -> tuple[Path, ...]:
    """Publish staged segment files into ``segments/<segment_sha256>.f32`` with ``0o444`` mode.

    Sealed segments are never overwritten or appended in place. If an identical
    content-addressed file already exists, it is verified (regular, single-link,
    read-only, exact size) and reused without mutating it.
    """
    segments_dir = Path(segments_dir)
    segments_dir.mkdir(parents=True, exist_ok=True)
    published: list[Path] = []
    for seg in staged_segments:
        if not _is_valid_sha256(seg.segment_sha256):
            raise ValueError(f"SEGMENT_DIGEST_INVALID:{seg.segment_sha256!r}")
        dest = segments_dir / f"{seg.segment_sha256}.f32"
        if dest.exists() or dest.is_symlink():
            _assert_sealed_segment_stat(dest, seg.byte_length)
            seg.stage_path.unlink(missing_ok=True)
            published.append(dest)
            continue
        os.chmod(seg.stage_path, 0o444)
        try:
            os.link(seg.stage_path, dest)
            seg.stage_path.unlink(missing_ok=True)
        except FileExistsError:
            _assert_sealed_segment_stat(dest, seg.byte_length)
            seg.stage_path.unlink(missing_ok=True)
        except OSError:
            # Cross-device fallback: copy into segments_dir temp, chmod 0o444, link/replace.
            fd, local_tmp = tempfile.mkstemp(dir=str(segments_dir), prefix=".pub-", suffix=".f32.tmp")
            try:
                with seg.stage_path.open("rb") as src, os.fdopen(fd, "wb") as dst:
                    for block in iter(lambda: src.read(1 << 20), b""):
                        dst.write(block)
                    dst.flush()
                    os.fsync(dst.fileno())
                os.chmod(local_tmp, 0o444)
                try:
                    os.link(local_tmp, dest)
                except FileExistsError:
                    _assert_sealed_segment_stat(dest, seg.byte_length)
            finally:
                Path(local_tmp).unlink(missing_ok=True)
            seg.stage_path.unlink(missing_ok=True)
        published.append(dest)
    return tuple(published)


def _hash_segment_file(path: Path) -> tuple[str, int]:
    hasher = hashlib.sha256()
    size = 0
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            size += len(block)
            hasher.update(block)
    return hasher.hexdigest(), size


def verify_segment_files(
    segments_dir: Path,
    manifest: SegmentManifest,
    *,
    verify_bytes: bool,
) -> str:
    """Verify all listed segment files against ``manifest`` and return the Merkle root.

    - ``verify_bytes=False``: verifies file presence, regular single-link type,
      read-only permissions (``0o444``), exact byte length, and Merkle root
      consistency over the manifest's segment digests without reading segment bytes.
    - ``verify_bytes=True``: additionally hashes every segment file on disk and
      recomputes the Merkle root from those observed digests, failing closed on
      any single-byte tamper.
    """
    segments_dir = Path(segments_dir)
    if manifest.segments and not segments_dir.is_dir():
        raise ValueError("PROVENANCE_SEGMENTS_DIR_MISSING")
    if segments_dir.is_symlink():
        raise ValueError("PROVENANCE_SEGMENTS_DIR_SYMLINK_REFUSED")

    verified_entries: list[SegmentEntry] = []
    # Deduplicate hashing if two entries reference the same content-addressed segment.
    verified_digests: dict[str, tuple[str, int]] = {}
    for entry in manifest.segments:
        seg_path = segments_dir / f"{entry.segment_sha256}.f32"
        _assert_sealed_segment_stat(seg_path, entry.byte_length)
        if verify_bytes:
            cached = verified_digests.get(entry.segment_sha256)
            if cached is None:
                actual_sha, actual_size = _hash_segment_file(seg_path)
                cached = (actual_sha, actual_size)
                verified_digests[entry.segment_sha256] = cached
            actual_sha, actual_size = cached
            if actual_size != entry.byte_length:
                raise ValueError(
                    f"PROVENANCE_SEGMENT_SIZE_MISMATCH:{seg_path.name}:{actual_size}!={entry.byte_length}"
                )
            if actual_sha != entry.segment_sha256:
                raise ValueError(
                    f"PROVENANCE_SEGMENT_DIGEST_MISMATCH:{seg_path.name}"
                )
        verified_entries.append(entry)

    recomputed = compute_segments_merkle_root(verified_entries)
    if recomputed != manifest.merkle_root:
        raise ValueError("PROVENANCE_MERKLE_ROOT_MISMATCH")
    return recomputed


class SegmentedVectorMatrix:
    """Read-only multi-segment vector reader supporting hot-path and streaming-verified scoring."""

    def __init__(
        self,
        segments_dir: Path,
        manifest: SegmentManifest,
        *,
        open_segment_fn=None,
    ) -> None:
        self._segments_dir = Path(segments_dir)
        self._manifest = manifest
        self._dim = manifest.embedding_dim
        self._committed_rows = manifest.committed_rows
        self._handles: list[object] = []
        self._maps: list[tuple[SegmentEntry, Path, np.memmap]] = []
        self._closed = False
        try:
            for entry in manifest.segments:
                seg_path = self._segments_dir / f"{entry.segment_sha256}.f32"
                _assert_sealed_segment_stat(seg_path, entry.byte_length)
                handle = open_segment_fn(seg_path) if open_segment_fn is not None else seg_path.open("rb")
                try:
                    mm = np.memmap(handle, dtype="<f4", mode="r", shape=(entry.row_count, self._dim))
                except BaseException:
                    handle.close()
                    raise
                self._handles.append(handle)
                self._maps.append((entry, seg_path, mm))
        except BaseException:
            self.close()
            raise

    @property
    def shape(self) -> tuple[int, int]:
        return (self._committed_rows, self._dim)

    @property
    def ndim(self) -> int:
        return 2

    @property
    def dtype(self) -> np.dtype:
        return np.dtype("<f4")

    @property
    def manifest(self) -> SegmentManifest:
        return self._manifest

    def score_query(
        self,
        query_vector: np.ndarray,
        *,
        verify_segments: bool = False,
    ) -> np.ndarray:
        """Compute exact float32->float64 cosine scores across ordered segments.

        When ``verify_segments=True``, streams each segment's bytes through SHA-256
        during scoring and fails closed if any segment's digest does not match its
        attested Merkle leaf digest.
        """
        if self._closed:
            raise ValueError("SEGMENTED_MATRIX_CLOSED")
        q = np.asarray(query_vector, dtype=np.float32).reshape(-1)
        if q.shape[0] != self._dim:
            raise ValueError(f"QUERY_SHAPE:{q.shape[0]}!={self._dim}")
        if self._committed_rows == 0:
            return np.zeros(0, dtype=np.float64)

        scores = np.empty(self._committed_rows, dtype=np.float64)
        for entry, seg_path, mm in self._maps:
            if verify_segments:
                # Single-pass streaming read: hash and score from the exact bytes read.
                hasher = hashlib.sha256()
                raw_bytes = memoryview(mm).cast("B")
                if len(raw_bytes) != entry.byte_length:
                    raise ValueError(
                        f"PROVENANCE_SEGMENT_SIZE_MISMATCH:{seg_path.name}:{len(raw_bytes)}!={entry.byte_length}"
                    )
                for offset in range(0, len(raw_bytes), 1 << 20):
                    hasher.update(raw_bytes[offset : offset + (1 << 20)])
                if hasher.hexdigest() != entry.segment_sha256:
                    raise ValueError(f"PROVENANCE_SEGMENT_DIGEST_MISMATCH:{seg_path.name}")
            scores[entry.row_start : entry.row_end] = (
                mm.astype(np.float32) @ q
            ).astype(np.float64)
        return scores

    def to_numpy(self) -> np.ndarray:
        """Materialize all segments into one contiguous float32 array (for tests/debugging)."""
        if self._closed:
            raise ValueError("SEGMENTED_MATRIX_CLOSED")
        if self._committed_rows == 0:
            return np.zeros((0, self._dim), dtype=np.float32)
        out = np.empty((self._committed_rows, self._dim), dtype=np.float32)
        for entry, _seg_path, mm in self._maps:
            out[entry.row_start : entry.row_end] = mm
        return out

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._maps.clear()
        for handle in self._handles:
            try:
                handle.close()
            except Exception:
                pass
        self._handles.clear()
