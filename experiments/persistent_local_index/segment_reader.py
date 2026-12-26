"""Read-only multi-segment vector reader supporting hot-path and streaming-verified scoring."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from persistent_local_index.segment_io import _assert_sealed_segment_stat
from persistent_local_index.segment_types import SegmentEntry, SegmentManifest

_VERIFY_CHUNK_BYTES = 1 << 20


def _verify_memmap_digest(mm: np.memmap, seg_path: Path, entry: SegmentEntry) -> None:
    hasher = hashlib.sha256()
    raw_bytes = memoryview(mm).cast("B")
    if len(raw_bytes) != entry.byte_length:
        raise ValueError(
            f"PROVENANCE_SEGMENT_SIZE_MISMATCH:{seg_path.name}:{len(raw_bytes)}!={entry.byte_length}"
        )
    for offset in range(0, len(raw_bytes), _VERIFY_CHUNK_BYTES):
        hasher.update(raw_bytes[offset : offset + _VERIFY_CHUNK_BYTES])
    if hasher.hexdigest() != entry.segment_sha256:
        raise ValueError(f"PROVENANCE_SEGMENT_DIGEST_MISMATCH:{seg_path.name}")


def _open_segment_memmap(
    seg_path: Path,
    entry: SegmentEntry,
    dim: int,
    open_segment_fn,
) -> tuple[object, np.memmap]:
    _assert_sealed_segment_stat(seg_path, entry.byte_length)
    handle = open_segment_fn(seg_path) if open_segment_fn is not None else seg_path.open("rb")
    try:
        mm = np.memmap(handle, dtype="<f4", mode="r", shape=(entry.row_count, dim))
    except BaseException:
        handle.close()
        raise
    return handle, mm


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
                handle, mm = _open_segment_memmap(seg_path, entry, self._dim, open_segment_fn)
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
        """Compute exact float32->float64 cosine scores across ordered segments."""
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
                _verify_memmap_digest(mm, seg_path, entry)
            scores[entry.row_start : entry.row_end] = (mm.astype(np.float32) @ q).astype(np.float64)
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
