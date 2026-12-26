"""Schema v3 multi-segment query backing and scoring helpers."""
from __future__ import annotations

from typing import Callable

import numpy as np

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.segment_manifest import load_segment_manifest
from persistent_local_index.segment_reader import SegmentedVectorMatrix
from persistent_local_index.segments import SegmentManifest
from persistent_local_index.storage import GenerationPaths


def _guarded_vectors_size(
    vectors_path,
    committed_bytes: int,
    link_guards: tuple[Callable, Callable],
) -> int:
    assert_regular, assert_optional = link_guards
    if committed_bytes > 0:
        return assert_regular(vectors_path, "VECTORS").st_size
    assert_optional(vectors_path, "VECTORS")
    return vectors_path.lstat().st_size if vectors_path.exists() else 0


def _validate_monolithic_backing(
    generation: GenerationPaths,
    committed_bytes: int,
    link_guards: tuple[Callable, Callable] | None,
) -> None:
    if link_guards is None:
        physical = generation.vectors.stat().st_size if generation.vectors.exists() else 0
    else:
        physical = _guarded_vectors_size(generation.vectors, committed_bytes, link_guards)
    if physical < committed_bytes:
        raise ValueError(f"VECTOR_FILE_SHORTER_THAN_COMMITTED:{physical}<{committed_bytes}")


def _assert_segment_manifest_counts(
    seg_manifest: SegmentManifest,
    committed_counts: tuple[int, int],
) -> None:
    committed_rows, committed_bytes = committed_counts
    if (
        seg_manifest.committed_rows != committed_rows
        or seg_manifest.committed_vector_bytes != committed_bytes
    ):
        raise ValueError("PROVENANCE_SEGMENT_COMMITTED_COUNTS_MISMATCH")


def validate_vector_backing(
    generation: GenerationPaths,
    live_spec: GenerationSpec,
    committed_counts: tuple[int, int],
    *,
    link_guards: tuple[Callable, Callable] | None = None,
) -> SegmentManifest | None:
    """Validate schema v3 segment manifest or v1/v2 monolithic vectors file."""
    if live_spec.schema_version != 3:
        _validate_monolithic_backing(generation, committed_counts[1], link_guards)
        return None
    if link_guards is not None:
        link_guards[0](generation.segment_manifest, "SEGMENT_MANIFEST")
    seg_manifest = load_segment_manifest(generation.segment_manifest, live_spec)
    _assert_segment_manifest_counts(seg_manifest, committed_counts)
    return seg_manifest


def open_vector_matrix(
    generation: GenerationPaths,
    seg_manifest: SegmentManifest | None,
    shape: tuple[int, int],
    *,
    open_binary_fn: Callable | None = None,
) -> tuple[np.memmap | SegmentedVectorMatrix, Callable[[], None]]:
    """Open either a schema v3 SegmentedVectorMatrix or a v1/v2 read-only memmap."""
    if seg_manifest is not None:
        seg_matrix = SegmentedVectorMatrix(
            generation.segments, seg_manifest, open_segment_fn=open_binary_fn
        )
        return seg_matrix, seg_matrix.close
    handle = (
        open_binary_fn(generation.vectors)
        if open_binary_fn is not None
        else generation.vectors.open("rb")
    )
    try:
        matrix = np.memmap(handle, dtype="<f4", mode="r", shape=shape)
    except BaseException:
        handle.close()
        raise
    holder = [matrix]

    def _close() -> None:
        holder.clear()
        handle.close()

    return matrix, _close


def score_query_batch(
    matrix: np.ndarray | SegmentedVectorMatrix,
    query_matrix: np.ndarray,
    score_fn: Callable,
    *,
    verify_segments_on_read: bool = False,
) -> list[np.ndarray]:
    """Score a batch of queries, verifying segment bytes at most once when requested."""
    count = int(query_matrix.shape[0])
    if not count:
        return []
    first = (
        score_fn(matrix, query_matrix[0], verify_segments=True)
        if verify_segments_on_read
        else score_fn(matrix, query_matrix[0])
    )
    return [first, *(score_fn(matrix, query_matrix[i]) for i in range(1, count))]


def verify_attestation_for_spec(
    verify_fn: Callable,
    paths: GenerationPaths,
    spec: GenerationSpec,
    expected_attestation_sha256: str,
) -> object:
    """Verify generation attestation using O(delta) segment checks for schema v3."""
    if spec.schema_version == 3:
        return verify_fn(paths, expected_attestation_sha256, verify_segment_bytes=False)
    return verify_fn(paths, expected_attestation_sha256)
