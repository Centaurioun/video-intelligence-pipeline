"""Read-only generation validation, memmap exact cosine, deterministic top-K.

Authority: approved design sections 2.2, 11, 12, 14 and plan Task 6.

This module is deliberately *read-only* and deliberately incapable of decoding
video or image-embedding indexed media: it takes a ``text_embedder`` and never an
image embedder.  There is no code path here that can invoke FFmpeg.

Ordering is a deterministic total order:

1. descending cosine score;
2. ``source_sha256`` UTF-8 bytes;
3. the measured rational PTS instant, compared exactly (gcd-normalized
   ``Fraction``), never as a lossy float;
4. ``row_id``.

Rational comparison is exact so that ``1/3 s`` and ``2/6 s`` order as the same
instant rather than by accumulated float error.

Two entry points exist by design:

* :func:`exact_top_k` is the *reference* semantics.  It takes a complete
  ``row_id -> SampleMeta`` map and is kept as the frozen oracle for equivalence
  testing; it materializes one ``SearchHit`` per active row.
* :func:`exact_top_k_indexed` is the *production* query path.  It keeps only a
  compact boolean activity mask, scores all committed vectors, selects the
  winning row ids first, and materializes ``SampleMeta``/``SearchHit`` objects
  only for rows that can actually be returned.  Ordering, scores, masking, and
  the returned provenance are required to be identical to the reference.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from contextlib import nullcontext
import errno
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
from typing import Callable, Literal, Mapping, Sequence

import numpy as np

from persistent_local_index.embedding import is_deferred_encoder

from persistent_local_index.model_space import (
    GenerationSpec,
    load_manifest,
    read_manifest_committed_rows,
    validate_manifest_compatibility,
)
from persistent_local_index.storage import (
    GenerationPaths,
    WriterLock,
    connect_db,
    open_or_create_generation,
    read_committed_counts,
    require_committed_geometry,
)

THUMBNAIL_PRESENT = "PRESENT"
THUMBNAIL_MISSING = "MISSING"
_SCORE_TILE_ROWS = 16_384


@dataclass(frozen=True)
class MetadataFilter:
    codec: str | None = None
    min_width: int | None = None
    max_width: int | None = None
    min_height: int | None = None
    max_height: int | None = None
    stream_index: int | None = None

    def __post_init__(self) -> None:
        if self.codec is not None and not _valid_codec(self.codec):
            raise ValueError("INVALID_METADATA_FILTER_CODEC")
        for name in ("min_width", "max_width", "min_height", "max_height", "stream_index"):
            _validate_filter_number(name, getattr(self, name), 0 if name == "stream_index" else 1)
        _validate_bounds(self.min_width, self.max_width, "WIDTH")
        _validate_bounds(self.min_height, self.max_height, "HEIGHT")


def _valid_codec(codec: object) -> bool:
    return isinstance(codec, str) and bool(codec.strip())


def _validate_filter_number(name: str, value: int | None, minimum: int) -> None:
    if value is None:
        return
    if type(value) is not int or value < minimum:
        raise ValueError(f"INVALID_METADATA_FILTER_{name.upper()}")


def _validate_bounds(low: int | None, high: int | None, axis: str) -> None:
    if low is None or high is None:
        return
    if low > high:
        raise ValueError(f"INVALID_METADATA_FILTER_{axis}_RANGE")


@dataclass(frozen=True)
class MetadataFilterCoverage:
    state: Literal["COMPLETE", "PARTIAL"]
    evaluated_rows: int
    unknown_rows: int


@dataclass(frozen=True)
class SampleMeta:
    row_id: int
    source_sha256: str
    source_path: str | None
    pts: int
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    thumbnail_path: str | None
    active: bool
    thumbnail_status: str = THUMBNAIL_PRESENT
    stream_index: int | None = None


@dataclass(frozen=True)
class SearchHit:
    query: str
    rank: int
    score: float
    row_id: int
    source_path: str | None
    source_sha256: str
    pts: int
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    thumbnail_path: str | None
    thumbnail_status: str
    stream_index: int | None = None


@dataclass(frozen=True)
class LocatedSampleMeta:
    row_id: int
    source_sha256: str
    registered_locations: tuple[str, ...]
    pts: int
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    thumbnail_path: str | None
    active: bool
    thumbnail_status: str = THUMBNAIL_PRESENT
    stream_index: int | None = None

    @property
    def source_path(self) -> str | None:
        return self.registered_locations[0] if len(self.registered_locations) == 1 else None


@dataclass(frozen=True)
class LocatedSearchHit:
    query: str | None
    rank: int
    score: float
    row_id: int
    source_path: str | None
    registered_locations: tuple[str, ...]
    source_sha256: str
    pts: int
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    thumbnail_path: str | None
    thumbnail_status: str
    stream_index: int | None = None


def pts_instant(pts: int, timebase_num: int, timebase_den: int) -> Fraction:
    """Exact rational presentation instant for a measured PTS.

    Never ``pts / fps``: the source-native timebase is the only authority.
    """
    if timebase_den == 0:
        raise ValueError("ZERO_TIMEBASE_DENOMINATOR")
    return Fraction(pts * timebase_num, timebase_den)


def _sort_key(hit: SearchHit) -> tuple:
    """Deterministic total order.  Exact rational instant, never float seconds."""
    return (
        -hit.score,
        hit.source_sha256.encode("utf-8"),
        pts_instant(hit.pts, hit.timebase_num, hit.timebase_den),
        hit.row_id,
    )


def exact_top_k(
    vectors: np.ndarray,
    query: np.ndarray,
    metadata: Mapping[int, SampleMeta],
    top_k: int,
) -> tuple[SearchHit, ...]:
    """Frozen reference exact top-K over a committed vector prefix.

    Inactive or unknown rows are masked to ``-inf`` and can never be returned.
    Kept as the equivalence oracle for the production indexed path; it is not
    used by ``query_generation``.
    """
    if top_k < 1:
        raise ValueError(f"INVALID_TOP_K:{top_k}")
    matrix = np.asarray(vectors)
    query_vector = np.asarray(query).reshape(-1)
    if matrix.ndim != 2:
        raise ValueError(f"VECTOR_SHAPE:{matrix.shape}")
    if query_vector.shape[0] != matrix.shape[1]:
        raise ValueError(
            f"QUERY_SHAPE:{query_vector.shape[0]}!={matrix.shape[1]}"
        )
    row_count = matrix.shape[0]
    if row_count == 0:
        return ()

    # Vectors and query are already L2-normalized, so cosine is one matvec.
    scores = _scores_for(matrix, query_vector)

    candidates: list[SearchHit] = []
    for row_id in range(row_count):
        meta = metadata.get(row_id)
        if meta is None or not meta.active:
            # inactive / unknown rows are unsearchable
            continue
        candidates.append(
            SearchHit(
                query="",
                rank=0,
                score=float(scores[row_id]),
                row_id=row_id,
                source_path=meta.source_path,
                source_sha256=meta.source_sha256,
                pts=meta.pts,
                timebase_num=meta.timebase_num,
                timebase_den=meta.timebase_den,
                timestamp_human=meta.timestamp_human,
                thumbnail_path=meta.thumbnail_path,
                thumbnail_status=meta.thumbnail_status,
                stream_index=meta.stream_index,
            )
        )

    candidates.sort(key=_sort_key)
    ordered = candidates[:top_k]
    return tuple(
        replace(hit, rank=index)
        for index, hit in enumerate(ordered, start=1)
    )


def _validate_query_arguments(
    vectors: np.ndarray, query: np.ndarray, top_k: int
) -> tuple[np.ndarray, np.ndarray]:
    """Shared validation for both exact-search entry points."""
    if top_k < 1:
        raise ValueError(f"INVALID_TOP_K:{top_k}")
    matrix = np.asarray(vectors)
    query_vector = np.asarray(query).reshape(-1)
    if matrix.ndim != 2:
        raise ValueError(f"VECTOR_SHAPE:{matrix.shape}")
    if query_vector.shape[0] != matrix.shape[1]:
        raise ValueError(
            f"QUERY_SHAPE:{query_vector.shape[0]}!={matrix.shape[1]}"
        )
    return matrix, query_vector


_NATIVE_FLOAT32 = np.dtype(np.float32)


def _score_inputs(matrix: np.ndarray, query_vector: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Validate score geometry and convert the query to float32."""
    matrix = np.asarray(matrix)
    query_vector = np.asarray(query_vector)
    if matrix.ndim != 2:
        raise ValueError(f"VECTOR_SHAPE:{matrix.shape}")
    if query_vector.ndim != 1 or query_vector.shape[0] != matrix.shape[1]:
        raise ValueError(f"QUERY_SHAPE:{query_vector.shape}!={matrix.shape[1]}")
    if matrix.dtype.kind not in "fiu" or query_vector.dtype.kind not in "fiu":
        raise ValueError("VECTOR_DTYPE_INVALID")
    query_f32 = np.asarray(query_vector, dtype=np.float32)
    if not np.isfinite(query_f32).all():
        raise ValueError("QUERY_NONFINITE")
    return matrix, query_f32


def _native_float32_scores(matrix: np.ndarray, query_f32: np.ndarray) -> np.ndarray:
    """Score the native float32 view without copying the committed matrix."""
    return matrix @ query_f32


def _converted_tile_scores(matrix: np.ndarray, query_f32: np.ndarray) -> np.ndarray:
    """Convert other byte orders and dtypes one bounded row range at a time."""
    scores = np.empty(matrix.shape[0], dtype=np.float32)
    for start in range(0, matrix.shape[0], _SCORE_TILE_ROWS):
        end = min(start + _SCORE_TILE_ROWS, matrix.shape[0])
        tile = np.asarray(matrix[start:end], dtype=np.float32)
        scores[start:end] = tile @ query_f32
        del tile
    return scores


def _scores_for(matrix: np.ndarray, query_vector: np.ndarray) -> np.ndarray:
    """Compute exact float32 cosine scores and promote them to float64."""
    with np.errstate(over="ignore", invalid="ignore"):
        matrix, query_f32 = _score_inputs(matrix, query_vector)
        if matrix.dtype == _NATIVE_FLOAT32:
            scores = _native_float32_scores(matrix, query_f32)
        else:
            scores = _converted_tile_scores(matrix, query_f32)
        if not np.isfinite(scores).all():
            raise ValueError("SCORES_NONFINITE")
    return scores.astype(np.float64)


def _scores_for_batch(
    matrix: np.ndarray,
    query_matrix: np.ndarray,
    *,
    allow_sgemm: bool = False,
) -> list[np.ndarray]:
    """Compute per-query exact cosine score arrays for a batch of queries.

    Defaults to iterating zero-copy :func:`_scores_for` (``sgemv``) so scores
    and boundary tie-breaking remain bit-for-bit identical to :func:`exact_top_k`
    even when host BLAS ``sgemm`` introduces 1-ULP blocking differences.
    Callers that explicitly opt into ``allow_sgemm=True`` use zero-copy (or
    row-tiled) matrix-matrix multiplication ``matrix_f32 @ query_matrix_f32.T``.
    """
    queries = np.asarray(query_matrix)
    if queries.ndim == 1:
        queries = queries.reshape(1, -1)
    query_count = int(queries.shape[0])
    if query_count == 0:
        return []
    if query_count == 1 or not allow_sgemm:
        return [_scores_for(matrix, queries[index]) for index in range(query_count)]

    with np.errstate(over="ignore", invalid="ignore"):
        matrix = np.asarray(matrix)
        if matrix.ndim != 2:
            raise ValueError(f"VECTOR_SHAPE:{matrix.shape}")
        if queries.ndim != 2 or queries.shape[1] != matrix.shape[1]:
            raise ValueError(f"QUERY_SHAPE:{queries.shape}!={matrix.shape[1]}")
        if matrix.dtype.kind not in "fiu" or queries.dtype.kind not in "fiu":
            raise ValueError("VECTOR_DTYPE_INVALID")
        queries_f32 = np.asarray(queries, dtype=np.float32)
        if not np.isfinite(queries_f32).all():
            raise ValueError("QUERY_NONFINITE")

        row_count = int(matrix.shape[0])
        if row_count == 0:
            return [np.empty(0, dtype=np.float64) for _ in range(query_count)]

        if matrix.dtype == _NATIVE_FLOAT32:
            batch = matrix @ queries_f32.T
        else:
            batch = np.empty((row_count, query_count), dtype=np.float32)
            for start in range(0, row_count, _SCORE_TILE_ROWS):
                end = min(start + _SCORE_TILE_ROWS, row_count)
                tile = np.asarray(matrix[start:end], dtype=np.float32)
                batch[start:end, :] = tile @ queries_f32.T
                del tile
        if not np.isfinite(batch).all():
            raise ValueError("SCORES_NONFINITE")
    batch_f64 = batch.astype(np.float64)
    return [np.ascontiguousarray(batch_f64[:, index]) for index in range(query_count)]


def _active_candidates(scores, active, top_k, fetch_metadata):
    """Backfill missing records and finish the entire cutoff tie before ranking."""
    remaining = np.asarray(active, dtype=bool).copy()
    needed = top_k
    while needed > 0 and np.any(remaining):
        rows = _select_candidate_rows(scores, remaining, needed)
        if not rows:
            return
        for candidate in _available_rows(rows, remaining, fetch_metadata(rows)):
            needed -= 1
            yield candidate


def _available_rows(rows, remaining, metadata):
    for row_id in rows:
        remaining[row_id] = False
        meta = metadata.get(row_id)
        if meta is not None and meta.active:
            yield row_id, meta


def _rank_candidates(candidates, top_k):
    candidates.sort(key=_sort_key)
    return tuple(
        replace(hit, rank=index)
        for index, hit in enumerate(candidates[:top_k], start=1)
    )


def exact_top_k_indexed(
    vectors: np.ndarray,
    query: np.ndarray,
    active_mask: np.ndarray,
    fetch_metadata: Callable[[Sequence[int]], Mapping[int, SampleMeta]],
    top_k: int,
    *,
    scores: np.ndarray | None = None,
) -> tuple[SearchHit, ...]:
    """Exact top-K that materializes metadata/hits only for returnable rows.

    Behavioural contract (must equal :func:`exact_top_k`):

    * identical scores and identical deterministic ordering;
    * inactive rows can never be returned and are not even considered;
    * rows whose metadata the fetcher does not return are treated as unsearchable,
      exactly like unknown rows in the reference implementation;
    * row ids outside the committed prefix never participate.

    Materialization contract: candidate row ids are selected from scores alone
    in descending cohorts that include every tie at each cohort boundary.
    Metadata is fetched only for those candidates, expanding to lower cohorts
    only when missing/inactive metadata leaves fewer than ``top_k`` hits.
    ``SearchHit`` objects are built only for returned hits.

    ``scores`` may be supplied by a caller that already computed them (the
    multi-query path scores once and reuses), and must then be the exact output
    of :func:`_scores_for` for the same matrix and query.
    """
    matrix, query_vector = _validate_query_arguments(vectors, query, top_k)
    row_count = matrix.shape[0]
    active = np.asarray(active_mask)
    if active.shape[0] != row_count:
        raise ValueError(f"ACTIVE_MASK_SHAPE:{active.shape[0]}!={row_count}")
    if row_count == 0:
        return ()

    if scores is None:
        scores = _scores_for(matrix, query_vector)
    candidates = [
        SearchHit(
            query="",
            rank=0,
            score=float(scores[row_id]),
            row_id=row_id,
            source_path=meta.source_path,
            source_sha256=meta.source_sha256,
            pts=meta.pts,
            timebase_num=meta.timebase_num,
            timebase_den=meta.timebase_den,
            timestamp_human=meta.timestamp_human,
            thumbnail_path=meta.thumbnail_path,
            thumbnail_status=meta.thumbnail_status,
            stream_index=meta.stream_index,
        )
        for row_id, meta in _active_candidates(scores, active, top_k, fetch_metadata)
    ]
    return _rank_candidates(candidates, top_k)


def _select_candidate_rows(
    scores: np.ndarray, active: np.ndarray, top_k: int
) -> list[int]:
    """Winning (and boundary-tied) row ids, from scores and the activity mask alone.

    Raises nothing and materializes no metadata.  When fewer than ``top_k``
    active rows carry a finite score the full active set is returned, because
    non-finite/non-returnable scores must be filtered with their metadata in
    hand to reproduce the reference ordering exactly.
    """
    active_rows = np.flatnonzero(active)
    if active_rows.size == 0:
        return []
    if active_rows.size <= top_k:
        return [int(row) for row in active_rows]

    active_scores = scores[active_rows]
    # Select the k-th largest value.  ``np.argpartition`` accepts a *non-negative*
    # kth index, so the k-th largest lives at ``size - top_k`` (``top_k - 1`` is a
    # valid kth only from the front, and a negative value means "from the end").
    kth = active_scores.size - top_k
    if kth < 0:
        return [int(row) for row in active_rows]
    order = np.argpartition(active_scores, kth)
    threshold = active_scores[order[kth]]
    if not np.isfinite(threshold):
        return [int(row) for row in active_rows]
    selected = active_rows[active_scores >= threshold]
    return sorted(int(row) for row in selected)


# --------------------------------------------------------------------------
# generation loading
# --------------------------------------------------------------------------


_ROW_METADATA_SQL = (
    "SELECT s.row_id, s.source_sha256, s.stream_index, o.stream_index AS source_stream_index,"
    " s.pts, s.timebase_num, s.timebase_den,"
    " s.timestamp_human, s.thumbnail_relpath, s.active,"
    " (SELECT path FROM source_locations WHERE source_sha256=s.source_sha256"
    "  ORDER BY path LIMIT 1) AS source_path,"
    " (SELECT COUNT(*) FROM source_locations WHERE source_sha256=s.source_sha256)"
    "  AS source_location_count"
    " FROM samples s LEFT JOIN source_objects o ON o.source_sha256=s.source_sha256"
    " WHERE s.row_id < ? AND s.row_id IN ({placeholders})"
)


def _single_source_path(row: sqlite3.Row) -> str:
    source_location_count = row["source_location_count"]
    if type(source_location_count) is not int:
        raise ValueError("SOURCE_LOCATION_COUNT_INVALID")
    if source_location_count == 0:
        raise ValueError("SOURCE_LOCATION_MISSING")
    if source_location_count != 1:
        raise ValueError("SOURCE_OCCURRENCE_AMBIGUOUS")
    source_path = row["source_path"]
    if not isinstance(source_path, str) or not source_path:
        raise ValueError("SOURCE_LOCATION_MISSING")
    return source_path


def _sample_meta_from_row(generation: GenerationPaths, row) -> SampleMeta:
    """Build one SampleMeta, including the on-disk thumbnail presence check."""
    stream_index = _source_stream_index(row)
    source_path = _single_source_path(row)
    relpath = row["thumbnail_relpath"]
    thumbnail = generation.root / relpath if relpath else None
    status = (
        THUMBNAIL_PRESENT
        if thumbnail is not None and thumbnail.is_file()
        else THUMBNAIL_MISSING
    )
    return SampleMeta(
        row_id=int(row["row_id"]),
        source_sha256=str(row["source_sha256"]),
        source_path=source_path,
        pts=int(row["pts"]),
        timebase_num=int(row["timebase_num"]),
        timebase_den=int(row["timebase_den"]),
        timestamp_human=str(row["timestamp_human"]),
        thumbnail_path=relpath if status == THUMBNAIL_PRESENT else None,
        active=bool(row["active"]),
        thumbnail_status=status,
        stream_index=stream_index,
    )


def _fetch_sample_metadata_from_conn(
    conn: sqlite3.Connection,
    generation: GenerationPaths,
    committed_rows: int,
    row_ids: Sequence[int],
    *,
    immutable: bool = False,
) -> dict[int, SampleMeta]:
    wanted = sorted(
        {int(row_id) for row_id in row_ids if 0 <= int(row_id) < committed_rows}
    )
    if not wanted:
        return {}
    in_tx = False
    try:
        if not immutable:
            conn.execute("BEGIN")
            in_tx = True
        rows: list[sqlite3.Row] = []
        chunk_size = 500
        for offset in range(0, len(wanted), chunk_size):
            batch = wanted[offset : offset + chunk_size]
            placeholders = ",".join("?" * len(batch))
            rows.extend(
                conn.execute(
                    _ROW_METADATA_SQL.format(placeholders=placeholders),
                    (committed_rows, *batch),
                ).fetchall()
            )
    finally:
        if in_tx:
            try:
                conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
    return {int(row["row_id"]): _sample_meta_from_row(generation, row) for row in rows}


def fetch_sample_metadata(
    generation: GenerationPaths, committed_rows: int, row_ids: Sequence[int], *, immutable: bool = False
) -> dict[int, SampleMeta]:
    """Fetch full metadata for an explicit, bounded set of committed row ids.

    This is the only metadata reader on the query path.  Rows that are not
    requested are never selected, never deserialized, and never turned into
    Python objects.  Row ids outside the committed prefix are ignored, matching
    the reference path's "unknown rows are unsearchable" rule.
    """
    wanted = sorted(
        {int(row_id) for row_id in row_ids if 0 <= int(row_id) < committed_rows}
    )
    if not wanted:
        return {}
    conn = connect_db(generation, readonly=True, immutable=immutable)
    try:
        return _fetch_sample_metadata_from_conn(
            conn, generation, committed_rows, wanted, immutable=immutable
        )
    finally:
        conn.close()


def _load_active_row_mask_from_conn(
    conn: sqlite3.Connection, committed_rows: int
) -> np.ndarray:
    mask = np.zeros(committed_rows, dtype=bool)
    if committed_rows == 0:
        return mask
    rows = conn.execute(
        "SELECT row_id FROM samples WHERE row_id < ? AND active=1",
        (committed_rows,),
    ).fetchall()
    if rows:
        mask[np.fromiter((int(row[0]) for row in rows), dtype=np.int64, count=len(rows))] = True
    return mask


def load_active_row_mask(
    generation: GenerationPaths, committed_rows: int, *, immutable: bool = False
) -> np.ndarray:
    """Compact boolean activity mask for the committed prefix.

    One integer column and no joins: this is the only per-row state the exact
    scan needs, so the query path never has to build a full metadata map to know
    which vectors may win.
    """
    if committed_rows == 0:
        return np.zeros(0, dtype=bool)
    conn = connect_db(generation, readonly=True, immutable=immutable)
    try:
        return _load_active_row_mask_from_conn(conn, committed_rows)
    finally:
        conn.close()


def open_generation_for_query(
    index_root: Path, live_spec: GenerationSpec
) -> tuple[GenerationPaths, np.ndarray, np.ndarray, Callable[[], None]]:
    """Validate and open a generation read-only, returning the committed prefix.

    Returns ``(paths, matrix, active_mask, close)``.  The third element is the
    compact activity mask rather than a full metadata map, so opening an index
    does not materialize one object per committed row.

    Fails closed on semantic-space mismatch, committed rows/bytes that disagree
    with one row width, a vector file shorter than the committed length, and a
    manifest mirror *ahead* of SQLite.  A stale-lower manifest mirror is
    tolerated read-only (SQLite is the authority) and is never repaired here.
    """
    index_root = Path(index_root)
    generation_root = index_root / "generations" / live_spec.generation_id
    generation = GenerationPaths(
        root=generation_root,
        manifest=generation_root / "manifest.json",
        database=generation_root / "index.sqlite",
        vectors=generation_root / "vectors.f32",
        thumbs=generation_root / "thumbs",
        staging=generation_root / "staging",
        lock=generation_root / "writer.lock",
    )
    if not generation.manifest.is_file():
        # A query for a semantic space with no generation here is a space
        # mismatch, not merely a missing file: name the conflicting space.
        _raise_if_sibling_space_conflicts(index_root, live_spec)
        raise ValueError(f"MANIFEST_MISSING:{generation.manifest}")
    manifest = load_manifest(generation.manifest)
    validate_manifest_compatibility(manifest, live_spec)

    conn = connect_db(generation, readonly=True, immutable=live_spec.schema_version == 2)
    try:
        committed_rows, committed_bytes = read_committed_counts(conn)
        require_committed_geometry(
            committed_rows, committed_bytes, live_spec.space.embedding_dim * 4
        )
        mirror = read_manifest_committed_rows(manifest)
        if mirror > committed_rows:
            raise ValueError(
                f"MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE:{mirror}>{committed_rows}"
            )
        physical = generation.vectors.stat().st_size if generation.vectors.exists() else 0
        if physical < committed_bytes:
            raise ValueError(
                f"VECTOR_FILE_SHORTER_THAN_COMMITTED:{physical}<{committed_bytes}"
            )
    finally:
        conn.close()

    row_width = live_spec.space.embedding_dim * 4
    columns = live_spec.space.embedding_dim
    if committed_rows == 0:
        return (
            generation,
            np.zeros((0, columns), dtype=np.float32),
            np.zeros(0, dtype=bool),
            lambda: None,
        )

    handle = generation.vectors.open("rb")
    try:
        matrix = np.memmap(handle, dtype="<f4", mode="r", shape=(committed_rows, columns))
    except BaseException:
        handle.close()
        raise

    holder = [matrix]

    def _close() -> None:
        holder.clear()
        handle.close()

    active_mask = load_active_row_mask(
        generation, committed_rows, immutable=live_spec.schema_version == 2
    )
    return generation, matrix, active_mask, _close


# --------------------------------------------------------------------------
# query
# --------------------------------------------------------------------------


def _metadata_lookup(
    metadata: Mapping[int, SampleMeta],
) -> Callable[[Sequence[int]], Mapping[int, SampleMeta]]:
    """Adapt a pre-fetched metadata map to the ``fetch_metadata`` contract.

    Used by the multi-query path so provenance is fetched once for the union of
    candidate rows while each query still selects its own Top-K.
    """

    def lookup(row_ids: Sequence[int]) -> Mapping[int, SampleMeta]:
        return {
            row_id: metadata[row_id] for row_id in row_ids if row_id in metadata
        }

    return lookup


def _check_sibling_space(existing: Mapping, live_spec: GenerationSpec) -> None:
    from persistent_local_index.model_space import _SPACE_FIELDS

    if existing.get("generation_id") == live_spec.generation_id:
        return
    existing_space = existing.get("space")
    if not isinstance(existing_space, Mapping):
        return
    for field in _SPACE_FIELDS:
        if existing_space.get(field) != getattr(live_spec.space, field):
            raise ValueError(
                f"SEMANTIC_SPACE_MISMATCH:{field}:"
                f"expected={getattr(live_spec.space, field)!r}:"
                f"existing={existing_space.get(field)!r}"
            )
    raise ValueError(
        f"GENERATION_MISMATCH:generation_id:expected={live_spec.generation_id!r}:"
        f"existing={existing.get('generation_id')!r}"
    )


def _raise_if_sibling_space_conflicts(
    index_root: Path, live_spec: GenerationSpec
) -> None:
    """If another generation in this index root pins a different space, say so."""
    generations = index_root / "generations"
    if not generations.is_dir():
        return
    for candidate in sorted(generations.iterdir()):
        manifest_path = candidate / "manifest.json"
        if not manifest_path.is_file():
            continue
        existing = load_manifest(manifest_path)
        _check_sibling_space(existing, live_spec)


def _score_and_select_candidates(matrix, query_matrix, active_mask, top_k):
    """Score once per query and include all ties at the metadata fetch boundary."""
    scores = _scores_for_batch(matrix, query_matrix)
    union: set[int] = set()
    for values in scores:
        union.update(_select_candidate_rows(values, active_mask, top_k))
    return scores, union


def _query_generation_locked(
    index_root: Path,
    live_spec: GenerationSpec,
    texts: Sequence[str],
    text_embedder: Callable[[Sequence[str]], np.ndarray],
    *,
    top_k: int,
) -> dict[str, tuple[SearchHit, ...]]:
    """Answer repeated text queries against persisted vectors read-only.

    Image re-embedding is impossible here by construction: this function has no
    image input and never opens source media.
    """
    queries = [str(text) for text in texts]
    if not queries:
        raise ValueError("NO_QUERIES")

    generation, matrix, active_mask, close = open_generation_for_query(index_root, live_spec)
    try:
        if matrix.shape[0] == 0:
            return {query_text: () for query_text in queries}
        # One embedding batch for all queries: model cold-load is amortized
        # without introducing a daemon.
        encoder = _resolve_verified_encoder(text_embedder)
        query_matrix = np.asarray(encoder(queries))
        if query_matrix.ndim == 1:
            query_matrix = query_matrix.reshape(1, -1)
        if query_matrix.shape[0] != len(queries):
            raise ValueError(
                f"QUERY_EMBED_COUNT_MISMATCH:{query_matrix.shape[0]}!={len(queries)}"
            )
        expected_dim = live_spec.space.embedding_dim
        if query_matrix.shape[1] != expected_dim:
            raise ValueError(
                f"QUERY_DIMENSION_MISMATCH:{query_matrix.shape[1]}!={expected_dim}"
            )

        committed_rows = int(matrix.shape[0])
        # Pass 1: score each query ONCE and keep only the row ids that could be
        # returned (winning rows plus any tie straddling the Top-K cut).
        scores_per_query, union = _score_and_select_candidates(
            matrix, query_matrix, active_mask, top_k
        )

        # Fetch the first winner union together. If missing rows require a
        # lower score cohort, cache every requested id (including missing
        # metadata) and fetch only newly needed ids as the exact scan expands.
        metadata = fetch_sample_metadata(
            generation, committed_rows, sorted(union),
            immutable=live_spec.schema_version == 2,
        )
        fetched = set(union)

        def cached_fetch(row_ids: Sequence[int]) -> Mapping[int, SampleMeta]:
            missing = sorted(set(row_ids) - fetched)
            if missing:
                metadata.update(
                    fetch_sample_metadata(
                        generation, committed_rows, missing,
                        immutable=live_spec.schema_version == 2,
                    )
                )
                fetched.update(missing)
            return _metadata_lookup(metadata)(row_ids)

        results: dict[str, tuple[SearchHit, ...]] = {}
        for index, query_text in enumerate(queries):
            hits = exact_top_k_indexed(
                matrix,
                query_matrix[index],
                active_mask,
                cached_fetch,
                top_k,
                scores=scores_per_query[index],
            )
            results[query_text] = tuple(
                replace(hit, query=query_text)
                for hit in hits
            )
        return results
    finally:
        close()


def _query_generation_with_verifier(
    index_root: Path,
    live_spec: GenerationSpec,
    texts: Sequence[str],
    text_embedder: Callable[[Sequence[str]], np.ndarray] | Callable[[], Callable[[Sequence[str]], np.ndarray]],
    *,
    top_k: int,
    expected_attestation_sha256: str | None = None,
    attestation_verifier: Callable[[GenerationPaths, str], object],
) -> dict[str, tuple[SearchHit, ...]]:
    """Verify v2 trust under a shared lock before constructing the text encoder."""
    if live_spec.schema_version != 2 and expected_attestation_sha256 is None:
        return _query_generation_locked(index_root, live_spec, texts, text_embedder, top_k=top_k)
    if expected_attestation_sha256 is None:
        raise ValueError("GENERATION_ATTESTATION_REQUIRED")
    generation_root = Path(index_root) / "generations" / live_spec.generation_id
    paths = GenerationPaths(
        generation_root, generation_root / "manifest.json", generation_root / "index.sqlite",
        generation_root / "vectors.f32", generation_root / "thumbs", generation_root / "staging",
        generation_root / "writer.lock",
    )
    root_context = (
        WriterLock.existing_shared(Path(index_root) / "generations" / ".creation.lock")
        if live_spec.schema_version == 2 else nullcontext()
    )
    with root_context:
        with WriterLock.existing_shared(paths.lock):
            attestation_verifier(paths, expected_attestation_sha256)
            return _query_generation_locked(index_root, live_spec, texts, text_embedder, top_k=top_k)


def query_generation(
    index_root: Path,
    live_spec: GenerationSpec,
    texts: Sequence[str],
    text_embedder: Callable[[Sequence[str]], np.ndarray] | Callable[[], Callable[[Sequence[str]], np.ndarray]],
    *,
    top_k: int,
    expected_attestation_sha256: str | None = None,
) -> dict[str, tuple[SearchHit, ...]]:
    if live_spec.schema_version != 2 and expected_attestation_sha256 is None:
        return _query_generation_locked(index_root, live_spec, texts, text_embedder, top_k=top_k)
    if expected_attestation_sha256 is None:
        raise ValueError("GENERATION_ATTESTATION_REQUIRED")
    from persistent_local_index.generation_provenance import verify_generation_attestation
    return _query_generation_with_verifier(
        index_root, live_spec, texts, text_embedder, top_k=top_k,
        expected_attestation_sha256=expected_attestation_sha256,
        attestation_verifier=verify_generation_attestation,
    )


# --------------------------------------------------------------------------
# Read-only multi-location metadata & query seam (W1 / M1)
# --------------------------------------------------------------------------

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_SHA256_HEX_RE = re.compile(r"[0-9a-f]{64}")

_ROW_METADATA_WITH_LOCATIONS_SQL = (
    "SELECT s.row_id, s.source_sha256, s.stream_index, s.pts, s.timebase_num, s.timebase_den,"
    " s.timestamp_human, s.thumbnail_relpath, s.active AS sample_active,"
    " o.source_sha256 AS obj_source_sha256, o.stream_index AS source_stream_index,"
    " o.timebase_num AS source_timebase_num, o.timebase_den AS source_timebase_den,"
    " o.state AS source_state, o.row_start AS source_row_start,"
    " o.row_end AS source_row_end, o.active AS source_active"
    " FROM samples s LEFT JOIN source_objects o ON o.source_sha256=s.source_sha256"
    " WHERE s.row_id < ? AND s.row_id IN ({placeholders})"
)


def _assert_no_symlink_dir(path: Path, code: str) -> None:
    text = os.fspath(path)
    if "\x00" in text:
        raise ValueError(f"INDEX_PATH_NUL_REFUSED:{code}")
    try:
        info = path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"INDEX_DIR_MISSING:{code}:{path}") from exc
    except OSError as exc:
        raise ValueError(f"INDEX_DIR_UNREADABLE:{code}:{path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"INDEX_NOT_DIRECTORY:{code}:{path}")


def _assert_optional_no_symlink_dir(path: Path, code: str) -> None:
    text = os.fspath(path)
    if "\x00" in text:
        raise ValueError(f"INDEX_PATH_NUL_REFUSED:{code}")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError(f"INDEX_DIR_UNREADABLE:{code}:{path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"INDEX_NOT_DIRECTORY:{code}:{path}")


def _assert_regular_single_link(path: Path, code: str) -> os.stat_result:
    text = os.fspath(path)
    if "\x00" in text:
        raise ValueError(f"INDEX_PATH_NUL_REFUSED:{code}")
    try:
        info = path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"INDEX_FILE_MISSING:{code}:{path}") from exc
    except OSError as exc:
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"INDEX_NOT_REGULAR:{code}:{path}")
    if info.st_nlink != 1:
        raise ValueError(f"INDEX_HARDLINK_REFUSED:{code}:{path}")
    return info


def _assert_optional_regular_single_link(path: Path, code: str) -> None:
    text = os.fspath(path)
    if "\x00" in text:
        raise ValueError(f"INDEX_PATH_NUL_REFUSED:{code}")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"INDEX_NOT_REGULAR:{code}:{path}")
    if info.st_nlink != 1:
        raise ValueError(f"INDEX_HARDLINK_REFUSED:{code}:{path}")


def _open_readonly_binary_nofollow(path: Path, code: str):
    expected_lstat = _assert_regular_single_link(path, code)
    _assert_no_symlink_dir(path.parent, f"{code}_PARENT")
    try:
        resolved_parent = path.parent.resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"INDEX_PARENT_UNREADABLE:{code}:{path}") from exc
    parent_fd = os.open(
        os.fspath(resolved_parent),
        os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
    )
    try:
        try:
            fd = os.open(
                path.name,
                os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC,
                dir_fd=parent_fd,
            )
        except OSError as exc:
            if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
                raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}") from exc
            raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    finally:
        os.close(parent_fd)
    try:
        finfo = os.fstat(fd)
        if not stat.S_ISREG(finfo.st_mode):
            raise ValueError(f"INDEX_NOT_REGULAR:{code}:{path}")
        if finfo.st_nlink != 1:
            raise ValueError(f"INDEX_HARDLINK_REFUSED:{code}:{path}")
        if (finfo.st_dev, finfo.st_ino) != (expected_lstat.st_dev, expected_lstat.st_ino):
            raise ValueError(f"INDEX_FILE_IDENTITY_CHANGED:{code}:{path}")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def _generation_paths(index_root: Path, live_spec: GenerationSpec) -> GenerationPaths:
    generation_root = index_root / "generations" / live_spec.generation_id
    return GenerationPaths(
        root=generation_root,
        manifest=generation_root / "manifest.json",
        database=generation_root / "index.sqlite",
        vectors=generation_root / "vectors.f32",
        thumbs=generation_root / "thumbs",
        staging=generation_root / "staging",
        lock=generation_root / "writer.lock",
    )


def _validate_generation_tree_links(index_root: Path, live_spec: GenerationSpec) -> GenerationPaths:
    _assert_no_symlink_dir(index_root, "INDEX_ROOT")
    generations_dir = index_root / "generations"
    _assert_optional_no_symlink_dir(generations_dir, "GENERATIONS_DIR")
    _assert_optional_regular_single_link(generations_dir / ".creation.lock", "CREATION_LOCK")
    generation = _generation_paths(index_root, live_spec)
    try:
        gen_info = generation.root.lstat()
    except FileNotFoundError:
        return generation
    except OSError as exc:
        raise ValueError(f"INDEX_DIR_UNREADABLE:GENERATION_ROOT:{generation.root}") from exc
    if stat.S_ISLNK(gen_info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:GENERATION_ROOT:{generation.root}")
    if not stat.S_ISDIR(gen_info.st_mode):
        raise ValueError(f"INDEX_NOT_DIRECTORY:GENERATION_ROOT:{generation.root}")
    _assert_optional_regular_single_link(generation.manifest, "MANIFEST")
    _assert_optional_regular_single_link(generation.database, "DATABASE")
    _assert_optional_regular_single_link(Path(f"{generation.database}-wal"), "DATABASE_WAL")
    _assert_optional_regular_single_link(Path(f"{generation.database}-shm"), "DATABASE_SHM")
    _assert_optional_regular_single_link(generation.vectors, "VECTORS")
    _assert_optional_regular_single_link(generation.lock, "WRITER_LOCK")
    _assert_optional_no_symlink_dir(generation.thumbs, "THUMBS_DIR")
    return generation


def _connect_db_ro_guarded(generation: GenerationPaths, *, immutable: bool = False) -> sqlite3.Connection:
    _assert_no_symlink_dir(generation.root, "GENERATION_ROOT")
    _assert_regular_single_link(generation.database, "DATABASE")
    _assert_optional_regular_single_link(Path(f"{generation.database}-wal"), "DATABASE_WAL")
    _assert_optional_regular_single_link(Path(f"{generation.database}-shm"), "DATABASE_SHM")
    resolved_db = generation.database.resolve(strict=True)
    uri = f"{resolved_db.as_uri()}?mode=ro" + ("&immutable=1" if immutable else "")
    conn = sqlite3.connect(uri, uri=True, isolation_level=None)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA query_only=ON")
        return conn
    except BaseException:
        conn.close()
        raise


def _thumbnail_relative_path(relpath: object) -> Path:
    if not isinstance(relpath, str) or "\x00" in relpath:
        raise ValueError("THUMBNAIL_PATH_UNSAFE")
    rel = Path(relpath)
    if rel.is_absolute() or not rel.parts:
        raise ValueError("THUMBNAIL_PATH_UNSAFE")
    if any(part in ("", ".", "..") for part in rel.parts):
        raise ValueError("THUMBNAIL_PATH_UNSAFE")
    return rel


def _thumbnail_stat(path: Path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError("THUMBNAIL_PATH_UNSAFE") from exc


def _validate_thumbnail_relpath(generation: GenerationPaths, relpath: object) -> tuple[str | None, str]:
    if not relpath:
        return None, THUMBNAIL_MISSING
    rel = _thumbnail_relative_path(relpath)
    cursor = generation.root
    for part in rel.parts[:-1]:
        cursor = cursor / part
        info = _thumbnail_stat(cursor)
        if info is None:
            return None, THUMBNAIL_MISSING
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("THUMBNAIL_PATH_UNSAFE")
    leaf = cursor / rel.parts[-1]
    info = _thumbnail_stat(leaf)
    if info is None:
        return None, THUMBNAIL_MISSING
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("THUMBNAIL_PATH_UNSAFE")
    return relpath, THUMBNAIL_PRESENT


def _require_active(value: object, reason: str) -> None:
    if type(value) is not int or value != 1:
        raise ValueError(reason)


def _active_source_digest(row: sqlite3.Row) -> str:
    _require_active(row["sample_active"], "SAMPLE_NOT_ACTIVE")
    obj_sha = row["obj_source_sha256"]
    source_state = row["source_state"]
    if not isinstance(obj_sha, str) or source_state != "COMPLETE":
        raise ValueError("SOURCE_OBJECT_NOT_COMPLETE")

    _require_active(row["source_active"], "SOURCE_OBJECT_NOT_ACTIVE")
    return obj_sha


def _source_row_id(row: sqlite3.Row, committed_rows: int) -> int:
    row_id = row["row_id"]
    row_start = row["source_row_start"]
    row_end = row["source_row_end"]
    if any(type(value) is not int for value in (row_id, row_start, row_end)):
        raise ValueError("SAMPLE_ROW_OUTSIDE_SOURCE_OBJECT_RANGE")
    if not 0 <= row_start <= row_id < row_end <= committed_rows:
        raise ValueError("SAMPLE_ROW_OUTSIDE_SOURCE_OBJECT_RANGE")
    return row_id


def _source_stream_index(row: sqlite3.Row) -> int:
    stream_index = row["stream_index"]
    source_stream_index = row["source_stream_index"]
    if type(stream_index) is not int or type(source_stream_index) is not int:
        raise ValueError("SAMPLE_SOURCE_STREAM_MISMATCH")
    if stream_index < 0 or source_stream_index != stream_index:
        raise ValueError("SAMPLE_SOURCE_STREAM_MISMATCH")
    return stream_index


def _source_timebase(row: sqlite3.Row) -> tuple[int, int]:
    tb_num = row["timebase_num"]
    tb_den = row["timebase_den"]
    src_tb_num = row["source_timebase_num"]
    src_tb_den = row["source_timebase_den"]
    sample = (tb_num, tb_den)
    source = (src_tb_num, src_tb_den)
    _validate_timebase_components(sample, source)
    if sample != source:
        raise ValueError("SAMPLE_SOURCE_TIMEBASE_MISMATCH")
    return sample


def _validate_timebase_components(sample, source):
    values = sample + source
    if any(type(value) is not int for value in values):
        raise ValueError("SAMPLE_SOURCE_TIMEBASE_MISMATCH")
    if 0 in (sample[1], source[1]):
        raise ValueError("ZERO_TIMEBASE_DENOMINATOR")
    if min(values) <= 0:
        raise ValueError("SAMPLE_SOURCE_TIMEBASE_MISMATCH")


def _valid_location(location: object) -> bool:
    return isinstance(location, str) and bool(location) and "\x00" not in location


def _located_sample_meta_from_row(
    generation: GenerationPaths,
    row: sqlite3.Row,
    committed_rows: int,
    locations_by_sha: Mapping[str, tuple[str, ...]],
) -> LocatedSampleMeta:
    obj_sha = _active_source_digest(row)
    row_id = _source_row_id(row, committed_rows)
    stream_index = _source_stream_index(row)
    tb_num, tb_den = _source_timebase(row)
    pts = row["pts"]
    if type(pts) is not int:
        raise ValueError("SAMPLE_PTS_INVALID")

    source_sha256 = row["source_sha256"]
    if not isinstance(source_sha256, str) or _SHA256_HEX_RE.fullmatch(source_sha256) is None:
        raise ValueError("SAMPLE_SOURCE_SHA256_INVALID")
    if source_sha256 != obj_sha:
        raise ValueError("SAMPLE_SOURCE_OBJECT_MISMATCH")

    registered_locations = locations_by_sha.get(source_sha256, ())
    if not registered_locations or not all(map(_valid_location, registered_locations)):
        raise ValueError("SOURCE_LOCATION_MISSING")

    thumbnail_path, thumbnail_status = _validate_thumbnail_relpath(
        generation, row["thumbnail_relpath"]
    )
    return LocatedSampleMeta(
        row_id=row_id,
        source_sha256=source_sha256,
        registered_locations=registered_locations,
        pts=pts,
        timebase_num=tb_num,
        timebase_den=tb_den,
        timestamp_human=str(row["timestamp_human"]),
        thumbnail_path=thumbnail_path,
        active=True,
        thumbnail_status=thumbnail_status,
        stream_index=stream_index,
    )


def _read_located_rows(conn, wanted, committed_rows):
    rows: list[sqlite3.Row] = []
    chunk_size = 500
    for offset in range(0, len(wanted), chunk_size):
        batch = wanted[offset : offset + chunk_size]
        placeholders = ",".join("?" * len(batch))
        rows.extend(
            conn.execute(
                _ROW_METADATA_WITH_LOCATIONS_SQL.format(placeholders=placeholders),
                (committed_rows, *batch),
            ).fetchall()
        )
    return rows


def _locations_by_digest(conn, rows):
    chunk_size = 500
    shas = sorted({str(row["source_sha256"]) for row in rows if isinstance(row["source_sha256"], str)})
    grouped: dict[str, list[str]] = {sha: [] for sha in shas}
    for offset in range(0, len(shas), chunk_size):
        sha_batch = shas[offset : offset + chunk_size]
        placeholders = ",".join("?" * len(sha_batch))
        loc_rows = conn.execute(
            f"SELECT source_sha256, path FROM source_locations "
            f"WHERE source_sha256 IN ({placeholders}) "
            f"ORDER BY source_sha256, path COLLATE BINARY",
            tuple(sha_batch),
        ).fetchall()
        for loc_row in loc_rows:
            sha = str(loc_row["source_sha256"])
            path_val = loc_row["path"]
            if isinstance(path_val, str):
                grouped.setdefault(sha, []).append(path_val)

    return {
        sha: tuple(sorted(paths, key=lambda p: p.encode("utf-8")))
        for sha, paths in grouped.items()
    }


def _fetch_located_sample_metadata_from_conn(
    conn: sqlite3.Connection,
    generation: GenerationPaths,
    committed_rows: int,
    row_ids: Sequence[int],
    *,
    immutable: bool = False,
) -> dict[int, LocatedSampleMeta]:
    if type(committed_rows) is not int or committed_rows < 0:
        raise ValueError(f"INVALID_COMMITTED_ROWS:{committed_rows}")
    wanted = sorted(
        {
            int(row_id)
            for row_id in row_ids
            if type(row_id) is int and 0 <= row_id < committed_rows
        }
    )
    if not wanted:
        return {}

    in_tx = False
    try:
        if not immutable:
            conn.execute("BEGIN")
            in_tx = True

        rows = _read_located_rows(conn, wanted, committed_rows)
        locations_by_sha = _locations_by_digest(conn, rows)
        return {
            int(row["row_id"]): _located_sample_meta_from_row(
                generation, row, committed_rows, locations_by_sha
            )
            for row in rows
        }
    finally:
        if in_tx:
            try:
                conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass


def fetch_located_sample_metadata(
    generation: GenerationPaths,
    committed_rows: int,
    row_ids: Sequence[int],
    *,
    immutable: bool = False,
) -> dict[int, LocatedSampleMeta]:
    """Fetch read-only located metadata with full source_objects and location verification."""
    if type(committed_rows) is not int or committed_rows < 0:
        raise ValueError(f"INVALID_COMMITTED_ROWS:{committed_rows}")
    wanted = sorted(
        {
            int(row_id)
            for row_id in row_ids
            if type(row_id) is int and 0 <= row_id < committed_rows
        }
    )
    if not wanted:
        return {}

    conn = _connect_db_ro_guarded(generation, immutable=immutable)
    try:
        return _fetch_located_sample_metadata_from_conn(
            conn, generation, committed_rows, wanted, immutable=immutable
        )
    finally:
        conn.close()


def _load_active_row_mask_guarded(
    generation: GenerationPaths, committed_rows: int, *, immutable: bool = False
) -> np.ndarray:
    if committed_rows == 0:
        return np.zeros(0, dtype=bool)
    conn = _connect_db_ro_guarded(generation, immutable=immutable)
    try:
        return _load_active_row_mask_from_conn(conn, committed_rows)
    finally:
        conn.close()


def _metadata_filter_mask(
    generation: GenerationPaths, committed_rows: int, active: np.ndarray,
    metadata_filter: MetadataFilter, *, immutable: bool = False,
) -> tuple[np.ndarray, MetadataFilterCoverage]:
    mask = np.zeros(committed_rows, dtype=bool)
    conn = _connect_db_ro_guarded(generation, immutable=immutable)
    try:
        rows = conn.execute(
            "SELECT s.row_id, o.codec, o.width, o.height, o.stream_index, "
            "o.active AS object_active, o.state AS object_state "
            "FROM samples s LEFT JOIN source_objects o ON o.source_sha256=s.source_sha256 "
            "WHERE s.row_id < ? AND s.active=1",
            (committed_rows,),
        ).fetchall()
    finally:
        conn.close()
    unknown = 0
    evaluated = 0
    fields = (metadata_filter.codec, metadata_filter.min_width, metadata_filter.max_width,
              metadata_filter.min_height, metadata_filter.max_height, metadata_filter.stream_index)
    for row in rows:
        row_id = row["row_id"]
        if type(row_id) is not int or not active[row_id]:
            continue
        if row["object_active"] == 0 or row["object_state"] in ("FAILED", "SUPERSEDED", "IN_PROGRESS"):
            continue
        if row["object_active"] is None or row["object_state"] is None:
            unknown += 1
            continue
        values = (row["codec"], row["width"], row["width"], row["height"], row["height"], row["stream_index"])
        if any(requested is not None and value is None for requested, value in zip(fields, values)):
            unknown += 1
            continue
        evaluated += 1
        match = all(
            requested is None or (value == requested if index in (0, 5) else
                                  value >= requested if index in (1, 3) else value <= requested)
            for index, (requested, value) in enumerate(zip(fields, values))
        )
        if match:
            mask[row_id] = True
    return mask, MetadataFilterCoverage("PARTIAL" if unknown else "COMPLETE", evaluated, unknown)


def _read_sibling_manifest(candidate: Path):
    cand_info = candidate.lstat()
    if stat.S_ISLNK(cand_info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:GENERATION_DIR:{candidate}")
    if not stat.S_ISDIR(cand_info.st_mode):
        return None
    manifest_path = candidate / "manifest.json"
    try:
        m_info = manifest_path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(m_info.st_mode) or m_info.st_nlink != 1:
        raise ValueError(f"INDEX_LINK_REFUSED:MANIFEST:{manifest_path}")
    with _open_readonly_binary_nofollow(manifest_path, "SIBLING_MANIFEST") as fh:
        existing = json.loads(fh.read().decode("utf-8"))
    return existing


def _raise_if_sibling_space_conflicts_guarded(
    index_root: Path, live_spec: GenerationSpec
) -> None:
    generations = index_root / "generations"
    try:
        info = generations.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:GENERATIONS_DIR:{generations}")
    for candidate in sorted(generations.iterdir()):
        existing = _read_sibling_manifest(candidate)
        if existing is None:
            continue
        _check_sibling_space(existing, live_spec)


def _open_generation_for_located_query(
    index_root: Path, live_spec: GenerationSpec
) -> tuple[GenerationPaths, np.ndarray, np.ndarray, Callable[[], None]]:
    index_root = Path(index_root)
    generation = _validate_generation_tree_links(index_root, live_spec)
    try:
        manifest_lstat = generation.manifest.lstat()
    except FileNotFoundError as exc:
        _raise_if_sibling_space_conflicts_guarded(index_root, live_spec)
        raise ValueError(f"MANIFEST_MISSING:{generation.manifest}") from exc
    if stat.S_ISLNK(manifest_lstat.st_mode) or not stat.S_ISREG(manifest_lstat.st_mode) or manifest_lstat.st_nlink != 1:
        raise ValueError(f"INDEX_LINK_REFUSED:MANIFEST:{generation.manifest}")
    with _open_readonly_binary_nofollow(generation.manifest, "MANIFEST") as fh:
        raw_manifest = fh.read()
    manifest = json.loads(raw_manifest.decode("utf-8"))
    validate_manifest_compatibility(manifest, live_spec)

    immutable = live_spec.schema_version == 2
    conn = _connect_db_ro_guarded(generation, immutable=immutable)
    try:
        committed_rows, committed_bytes = read_committed_counts(conn)
        require_committed_geometry(
            committed_rows, committed_bytes, live_spec.space.embedding_dim * 4
        )
        mirror = read_manifest_committed_rows(manifest)
        if mirror > committed_rows:
            raise ValueError(
                f"MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE:{mirror}>{committed_rows}"
            )
        if committed_bytes > 0:
            vec_info = _assert_regular_single_link(generation.vectors, "VECTORS")
            physical = vec_info.st_size
        else:
            _assert_optional_regular_single_link(generation.vectors, "VECTORS")
            physical = generation.vectors.lstat().st_size if generation.vectors.exists() else 0
        if physical < committed_bytes:
            raise ValueError(
                f"VECTOR_FILE_SHORTER_THAN_COMMITTED:{physical}<{committed_bytes}"
            )
    finally:
        conn.close()

    columns = live_spec.space.embedding_dim
    if committed_rows == 0:
        return (
            generation,
            np.zeros((0, columns), dtype=np.float32),
            np.zeros(0, dtype=bool),
            lambda: None,
        )

    handle = _open_readonly_binary_nofollow(generation.vectors, "VECTORS")
    try:
        matrix = np.memmap(handle, dtype="<f4", mode="r", shape=(committed_rows, columns))
    except BaseException:
        handle.close()
        raise

    holder = [matrix]

    def _close() -> None:
        holder.clear()
        handle.close()

    active_mask = _load_active_row_mask_guarded(
        generation, committed_rows, immutable=immutable
    )
    return generation, matrix, active_mask, _close


def _exact_top_k_located_indexed(
    vectors: np.ndarray,
    query: np.ndarray,
    active_mask: np.ndarray,
    fetch_metadata: Callable[[Sequence[int]], Mapping[int, LocatedSampleMeta]],
    top_k: int,
    *,
    scores: np.ndarray | None = None,
) -> tuple[LocatedSearchHit, ...]:
    matrix, query_vector = _validate_query_arguments(vectors, query, top_k)
    row_count = matrix.shape[0]
    active = np.asarray(active_mask)
    if active.shape[0] != row_count:
        raise ValueError(f"ACTIVE_MASK_SHAPE:{active.shape[0]}!={row_count}")
    if row_count == 0:
        return ()

    if scores is None:
        scores = _scores_for(matrix, query_vector)
    candidates = [
        LocatedSearchHit(
            query="",
            rank=0,
            score=float(scores[row_id]),
            row_id=row_id,
            source_path=meta.source_path,
            registered_locations=meta.registered_locations,
            source_sha256=meta.source_sha256,
            pts=meta.pts,
            timebase_num=meta.timebase_num,
            timebase_den=meta.timebase_den,
            timestamp_human=meta.timestamp_human,
            thumbnail_path=meta.thumbnail_path,
            thumbnail_status=meta.thumbnail_status,
            stream_index=meta.stream_index,
        )
        for row_id, meta in _active_candidates(scores, active, top_k, fetch_metadata)
    ]
    return _rank_candidates(candidates, top_k)


def _prepare_located_queries(texts: Sequence[str], direct_query_vectors: np.ndarray | None, live_spec: GenerationSpec):
    queries = [str(text) for text in texts]
    if direct_query_vectors is None:
        if not queries:
            raise ValueError("NO_QUERIES")
        return queries, tuple(queries), None
    if queries:
        raise ValueError("DIRECT_QUERY_TEXT_MIX_FORBIDDEN")
    matrix = np.asarray(direct_query_vectors)
    if matrix.dtype != np.float32 or matrix.shape != (1, live_spec.space.embedding_dim):
        raise ValueError("DIRECT_QUERY_VECTOR_INVALID")
    return queries, (None,), matrix


def _encode_located_queries(query_matrix, queries, query_labels, text_embedder, live_spec):
    if query_matrix is None:
        encoder = _resolve_verified_encoder(text_embedder)
        query_matrix = np.asarray(encoder(queries))
        if query_matrix.ndim == 1:
            query_matrix = query_matrix.reshape(1, -1)
    if query_matrix.shape[0] != len(query_labels):
        raise ValueError(
            f"QUERY_EMBED_COUNT_MISMATCH:{query_matrix.shape[0]}!={len(query_labels)}"
        )
    expected_dim = live_spec.space.embedding_dim
    if query_matrix.shape[1] != expected_dim:
        raise ValueError(
            f"QUERY_DIMENSION_MISMATCH:{query_matrix.shape[1]}!={expected_dim}"
        )
    return query_matrix


def _located_metadata_cache(generation: GenerationPaths, committed_rows: int, union: set[int], immutable: bool):
    metadata = fetch_located_sample_metadata(
        generation,
        committed_rows,
        sorted(union),
        immutable=immutable,
    )
    fetched = set(union)

    def cached_fetch(row_ids: Sequence[int]) -> Mapping[int, LocatedSampleMeta]:
        missing = sorted(set(row_ids) - fetched)
        if missing:
            metadata.update(
                fetch_located_sample_metadata(
                    generation,
                    committed_rows,
                    missing,
                    immutable=immutable,
                )
            )
            fetched.update(missing)
        return {row_id: metadata[row_id] for row_id in row_ids if row_id in metadata}
    return cached_fetch


def _query_generation_with_locations_locked(
    index_root: Path,
    live_spec: GenerationSpec,
    texts: Sequence[str],
    text_embedder: Callable[[Sequence[str]], np.ndarray],
    *,
    top_k: int,
    metadata_filter: MetadataFilter | None = None,
    coverage_out: list[MetadataFilterCoverage] | None = None,
    direct_query_vectors: np.ndarray | None = None,
) -> dict[str | None, tuple[LocatedSearchHit, ...]]:
    if type(top_k) is not int or top_k < 1:
        raise ValueError(f"INVALID_TOP_K:{top_k}")
    queries, query_labels, query_matrix = _prepare_located_queries(texts, direct_query_vectors, live_spec)
    generation, matrix, active_mask, close = _open_generation_for_located_query(
        index_root, live_spec
    )
    try:
        committed_rows = int(matrix.shape[0])
        if metadata_filter is not None:
            eligible, coverage = _metadata_filter_mask(
                generation, committed_rows, active_mask, metadata_filter,
                immutable=live_spec.schema_version == 2,
            )
            if coverage_out is not None:
                coverage_out.append(coverage)
            active_mask = active_mask & eligible
        if committed_rows == 0:
            return {query_text: () for query_text in query_labels}

        query_matrix = _encode_located_queries(query_matrix, queries, query_labels, text_embedder, live_spec)
        immutable = live_spec.schema_version == 2
        scores_per_query, union = _score_and_select_candidates(
            matrix, query_matrix, active_mask, top_k
        )

        cached_fetch = _located_metadata_cache(generation, committed_rows, union, immutable)
        results: dict[str | None, tuple[LocatedSearchHit, ...]] = {}
        for index, query_text in enumerate(query_labels):
            hits = _exact_top_k_located_indexed(
                matrix,
                query_matrix[index],
                active_mask,
                cached_fetch,
                top_k,
                scores=scores_per_query[index],
            )
            results[query_text] = tuple(
                replace(hit, query=query_text)
                for hit in hits
            )
        return results
    finally:
        close()


def _resolve_verified_encoder(
    text_embedder: Callable[[Sequence[str]], np.ndarray] | Callable[[], Callable[[Sequence[str]], np.ndarray]],
) -> Callable[[Sequence[str]], np.ndarray]:
    if is_deferred_encoder(text_embedder):
        return text_embedder()  # type: ignore[call-arg,return-value]
    return text_embedder  # type: ignore[return-value]


def query_generation_with_locations(
    index_root: Path,
    live_spec: GenerationSpec,
    texts: Sequence[str],
    text_embedder: Callable[[Sequence[str]], np.ndarray] | Callable[[], Callable[[Sequence[str]], np.ndarray]],
    *,
    top_k: int,
    expected_attestation_sha256: str | None = None,
    metadata_filter: MetadataFilter | None = None,
    coverage_out: list[MetadataFilterCoverage] | None = None,
) -> dict[str, tuple[LocatedSearchHit, ...]]:
    """Read-only generation query returning all UTF-8 sorted registered locations per hit."""
    if type(top_k) is not int or top_k < 1:
        raise ValueError(f"INVALID_TOP_K:{top_k}")
    if live_spec.schema_version != 2 and expected_attestation_sha256 is None:
        return _query_generation_with_locations_locked(
            index_root, live_spec, texts, text_embedder, top_k=top_k,
            metadata_filter=metadata_filter,  # type: ignore[arg-type]
            coverage_out=coverage_out,
        )
    if expected_attestation_sha256 is None:
        raise ValueError("GENERATION_ATTESTATION_REQUIRED")
    paths = _validate_generation_tree_links(Path(index_root), live_spec)
    from persistent_local_index.generation_provenance import verify_generation_attestation

    creation_lock = Path(index_root) / "generations" / ".creation.lock"
    _assert_optional_regular_single_link(creation_lock, "CREATION_LOCK")
    _assert_optional_regular_single_link(paths.lock, "WRITER_LOCK")
    root_context = (
        WriterLock.existing_shared(creation_lock)
        if live_spec.schema_version == 2
        else nullcontext()
    )
    with root_context:
        with WriterLock.existing_shared(paths.lock):
            verify_generation_attestation(paths, expected_attestation_sha256)
            return _query_generation_with_locations_locked(
                index_root, live_spec, texts, text_embedder, top_k=top_k,  # type: ignore[arg-type]
                metadata_filter=metadata_filter,
                coverage_out=coverage_out,
            )


def _validate_similarity_request(seed_row_id: int, mode: str, top_k: int) -> None:
    if type(seed_row_id) is not int or seed_row_id < 0:
        raise ValueError("SIMILARITY_SEED_ID_INVALID")
    if mode not in ("MOMENT", "VIDEO"):
        raise ValueError("SIMILARITY_MODE_INVALID")
    if type(top_k) is not int or top_k < 1:
        raise ValueError("INVALID_TOP_K")


def _verify_similarity_identity(seed_meta: LocatedSampleMeta, expected: Mapping) -> None:
    if any(getattr(seed_meta, key) != value for key, value in expected.items() if value is not None):
        raise ValueError("SIMILARITY_SEED_IDENTITY_MISMATCH")


def _query_generation_similar_locked(
    index_root: str | Path, live_spec: GenerationSpec, seed_row_id: int, *,
    mode: Literal["MOMENT", "VIDEO"], top_k: int,
    expected_source_sha256: str | None = None,
    expected_pts: int | None = None,
    expected_timebase_num: int | None = None,
    expected_timebase_den: int | None = None,
    expected_stream_index: int | None = None,
    expected_attestation_sha256: str | None = None,
) -> tuple[LocatedSearchHit, ...]:
    """Rank committed stored vectors against one exact seed row, without embedding."""
    _validate_similarity_request(seed_row_id, mode, top_k)
    generation, matrix, active_mask, close = _open_generation_for_located_query(
        index_root, live_spec
    )
    try:
        if seed_row_id >= len(active_mask) or not active_mask[seed_row_id]:
            raise ValueError("SIMILARITY_SEED_UNAVAILABLE")
        scores = _scores_for(matrix, np.asarray(matrix[seed_row_id]))
        seed_meta = fetch_located_sample_metadata(
            generation, len(matrix), [seed_row_id], immutable=live_spec.schema_version == 2
        ).get(seed_row_id)
        if seed_meta is None:
            raise ValueError("SIMILARITY_SEED_UNAVAILABLE")
        expected = {
            "source_sha256": expected_source_sha256,
            "pts": expected_pts,
            "timebase_num": expected_timebase_num,
            "timebase_den": expected_timebase_den,
            "stream_index": expected_stream_index,
        }
        _verify_similarity_identity(seed_meta, expected)
        if mode == "VIDEO":
            return _best_sample_per_content(generation, live_spec, scores, active_mask)
        hits = _exact_top_k_located_indexed(
            matrix, np.asarray(matrix[seed_row_id]), active_mask,
            lambda ids: fetch_located_sample_metadata(
                generation, len(matrix), ids, immutable=live_spec.schema_version == 2
            ), max(1, int(np.count_nonzero(active_mask))), scores=scores,
        )
        return hits
    finally:
        close()


def _sample_coordinates(row: sqlite3.Row) -> tuple[int, int, int]:
    pts, num, den = row["pts"], row["timebase_num"], row["timebase_den"]
    if any(type(value) is not int for value in (pts, num, den)) or min(num, den) <= 0:
        raise ValueError("SAMPLE_SOURCE_TIMEBASE_MISMATCH")
    return pts, num, den


def _best_content_rows(rows, scores: np.ndarray, active_mask: np.ndarray):
    committed_rows = len(active_mask)
    best: dict[str, tuple[int, float, Fraction, int]] = {}
    for row in rows:
        row_id, sha = row["row_id"], row["source_sha256"]
        if type(row_id) is not int or not 0 <= row_id < committed_rows:
            continue
        if not active_mask[row_id] or not isinstance(sha, str):
            continue
        pts, num, den = _sample_coordinates(row)
        score = float(scores[row_id])
        order = (-score, pts_instant(pts, num, den), row_id)
        prior = best.get(sha)
        if prior is None or order < ( -prior[1], prior[2], prior[0]):
            best[sha] = (row_id, score, order[1], pts)
    return best


def _best_sample_per_content(
    generation: GenerationPaths, live_spec: GenerationSpec, scores: np.ndarray,
    active_mask: np.ndarray,
) -> tuple[LocatedSearchHit, ...]:
    """Return each content object's best active sample for later occurrence expansion."""
    committed_rows = len(active_mask)
    conn = _connect_db_ro_guarded(generation, immutable=live_spec.schema_version == 2)
    try:
        rows = conn.execute(
            "SELECT s.row_id, s.source_sha256, s.pts, s.timebase_num, s.timebase_den "
            "FROM samples s JOIN source_objects o ON o.source_sha256=s.source_sha256 "
            "WHERE s.row_id < ? AND s.active=1 AND o.active=1 AND o.state='COMPLETE'",
            (committed_rows,),
        ).fetchall()
    finally:
        conn.close()
    best = _best_content_rows(rows, scores, active_mask)
    ids = sorted(value[0] for value in best.values())
    metadata = fetch_located_sample_metadata(
        generation, committed_rows, ids, immutable=live_spec.schema_version == 2
    )
    hits = []
    for row_id, score, _, _ in best.values():
        meta = metadata.get(row_id)
        if meta is None:
            continue
        hits.append(LocatedSearchHit(
            query="", rank=0, score=score, row_id=row_id, source_path=meta.source_path,
            registered_locations=meta.registered_locations, source_sha256=meta.source_sha256,
            pts=meta.pts, timebase_num=meta.timebase_num, timebase_den=meta.timebase_den,
            timestamp_human=meta.timestamp_human, thumbnail_path=meta.thumbnail_path,
            thumbnail_status=meta.thumbnail_status, stream_index=meta.stream_index,
        ))
    hits.sort(key=_sort_key)
    return tuple(replace(hit, rank=rank) for rank, hit in enumerate(hits, 1))


def query_generation_similar(
    index_root: str | Path, live_spec: GenerationSpec, seed_row_id: int, *,
    mode: Literal["MOMENT", "VIDEO"], top_k: int,
    expected_source_sha256: str | None = None,
    expected_pts: int | None = None,
    expected_timebase_num: int | None = None,
    expected_timebase_den: int | None = None,
    expected_stream_index: int | None = None,
    expected_attestation_sha256: str | None = None,
) -> tuple[LocatedSearchHit, ...]:
    if live_spec.schema_version != 2 and expected_attestation_sha256 is None:
        return _query_generation_similar_locked(index_root, live_spec, seed_row_id,
            mode=mode, top_k=top_k, expected_source_sha256=expected_source_sha256,
            expected_pts=expected_pts, expected_timebase_num=expected_timebase_num,
            expected_timebase_den=expected_timebase_den,
            expected_stream_index=expected_stream_index)
    if expected_attestation_sha256 is None:
        raise ValueError("GENERATION_ATTESTATION_REQUIRED")
    paths = _validate_generation_tree_links(Path(index_root), live_spec)
    from persistent_local_index.generation_provenance import verify_generation_attestation
    creation_lock = Path(index_root) / "generations" / ".creation.lock"
    _assert_optional_regular_single_link(creation_lock, "CREATION_LOCK")
    _assert_optional_regular_single_link(paths.lock, "WRITER_LOCK")
    root_context = WriterLock.existing_shared(creation_lock) if live_spec.schema_version == 2 else nullcontext()
    with root_context:
        with WriterLock.existing_shared(paths.lock):
            verify_generation_attestation(paths, expected_attestation_sha256)
            return _query_generation_similar_locked(
                index_root, live_spec, seed_row_id, mode=mode, top_k=top_k,
                expected_source_sha256=expected_source_sha256, expected_pts=expected_pts,
                expected_timebase_num=expected_timebase_num,
                expected_timebase_den=expected_timebase_den,
                expected_stream_index=expected_stream_index,
                expected_attestation_sha256=expected_attestation_sha256,
            )


def _resolve_located_canonical_points_locked(
    index_root: Path,
    live_spec: GenerationSpec,
    *,
    source_sha256: str,
    stream_index: int,
) -> tuple[LocatedSampleMeta, ...]:
    generation, vectors, _active_mask, close_vectors = _open_generation_for_located_query(
        index_root, live_spec
    )
    try:
        committed_rows = int(vectors.shape[0])
        if committed_rows == 0:
            return ()
        immutable = live_spec.schema_version == 2
        conn = _connect_db_ro_guarded(generation, immutable=immutable)
        try:
            if not immutable:
                conn.execute("BEGIN")
            row_ids = [
                int(row[0])
                for row in conn.execute(
                    "SELECT row_id FROM samples "
                    "WHERE row_id >= 0 AND row_id < ? "
                    "AND source_sha256 = ? AND stream_index = ? AND active = 1 "
                    "ORDER BY row_id",
                    (committed_rows, source_sha256, stream_index),
                ).fetchall()
            ]
            if not immutable:
                conn.rollback()
        finally:
            conn.close()
        if not row_ids:
            return ()
        metadata = fetch_located_sample_metadata(
            generation, committed_rows, row_ids, immutable=immutable,
        )
        return tuple(
            metadata[row_id]
            for row_id in row_ids
            if row_id in metadata and metadata[row_id].active
        )
    finally:
        close_vectors()


def resolve_located_canonical_points(
    index_root: Path,
    live_spec: GenerationSpec,
    *,
    source_sha256: str,
    stream_index: int,
    expected_attestation_sha256: str | None = None,
) -> tuple[LocatedSampleMeta, ...]:
    """Resolve committed active canonical point metadata under generation/attestation locks."""
    if live_spec.schema_version == 2 and expected_attestation_sha256 is None:
        raise ValueError("GENERATION_ATTESTATION_REQUIRED")
    paths = _validate_generation_tree_links(Path(index_root), live_spec)
    creation_lock = Path(index_root) / "generations" / ".creation.lock"
    _assert_optional_regular_single_link(creation_lock, "CREATION_LOCK")
    _assert_optional_regular_single_link(paths.lock, "WRITER_LOCK")
    root_context = (
        WriterLock.existing_shared(creation_lock)
        if live_spec.schema_version == 2
        else nullcontext()
    )
    with root_context:
        with WriterLock.existing_shared(paths.lock):
            if live_spec.schema_version == 2 or expected_attestation_sha256 is not None:
                from persistent_local_index.generation_provenance import verify_generation_attestation
                verify_generation_attestation(paths, expected_attestation_sha256)
            return _resolve_located_canonical_points_locked(
                Path(index_root),
                live_spec,
                source_sha256=source_sha256,
                stream_index=stream_index,
            )


# --------------------------------------------------------------------------
# Reusable read-only search session
# --------------------------------------------------------------------------

_FileIdentity = tuple[int, int, int, int]


def _capture_file_identity(
    path: Path, *, guarded: bool, required: bool, code: str
) -> _FileIdentity | None:
    if guarded:
        if required:
            info = _assert_regular_single_link(path, code)
        else:
            try:
                info = path.lstat()
            except FileNotFoundError:
                return None
            except OSError as exc:
                raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
            if stat.S_ISLNK(info.st_mode):
                raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
            if not stat.S_ISREG(info.st_mode):
                raise ValueError(f"INDEX_NOT_REGULAR:{code}:{path}")
            if info.st_nlink != 1:
                raise ValueError(f"INDEX_HARDLINK_REFUSED:{code}:{path}")
    else:
        try:
            info = path.stat()
        except FileNotFoundError as exc:
            if required:
                raise ValueError(f"INDEX_FILE_MISSING:{code}:{path}") from exc
            return None
        except OSError as exc:
            raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


class ReadOnlySearchSession:
    """Context-managed read-only search session reusing memmap, mask, and SQLite.

    Supports both standard (``located=False`` -> :class:`SearchHit`) and located
    (``located=True`` -> :class:`LocatedSearchHit`) query modes.

    At open time, pins ``generation_id``, ``space_id`` compatibility,
    ``committed_rows``, ``committed_bytes``, and file identities
    ``(st_dev, st_ino, st_size, st_mtime_ns)`` for ``manifest.json``,
    ``index.sqlite``, optional ``index.sqlite-wal``, and ``vectors.f32`` (plus
    ``PRAGMA data_version`` for non-immutable ``schema_version != 2``
    databases).  Before every query, freshness is re-verified; on any change or
    generation rotation the session fails closed (raising
    ``ValueError("SEARCH_SESSION_STALE:...")``) unless ``reload_on_change=True``
    is requested, in which case handles are cleanly closed and reopened.
    """

    def __init__(
        self,
        index_root: Path,
        live_spec: GenerationSpec,
        *,
        located: bool = False,
        expected_attestation_sha256: str | None = None,
        reload_on_change: bool = False,
        attestation_verifier: Callable[[GenerationPaths, str], object] | None = None,
    ) -> None:
        self._index_root = Path(index_root)
        self._live_spec = live_spec
        self._located = bool(located)
        self._expected_attestation_sha256 = expected_attestation_sha256
        self._reload_on_change = bool(reload_on_change)
        self._attestation_verifier = attestation_verifier

        self._generation: GenerationPaths | None = None
        self._conn: sqlite3.Connection | None = None
        self._vector_handle = None
        self._matrix: np.ndarray | None = None
        self._active_mask: np.ndarray | None = None
        self._root_lock: WriterLock | None = None
        self._gen_lock: WriterLock | None = None

        self._committed_rows: int = 0
        self._committed_bytes: int = 0
        self._manifest_identity: _FileIdentity | None = None
        self._database_identity: _FileIdentity | None = None
        self._database_wal_identity: _FileIdentity | None = None
        self._vectors_identity: _FileIdentity | None = None
        self._data_version: int | None = None
        self._closed: bool = False

        self._open()

    @property
    def generation(self) -> GenerationPaths:
        if self._generation is None:
            raise ValueError("SEARCH_SESSION_CLOSED")
        return self._generation

    @property
    def generation_id(self) -> str:
        return self._live_spec.generation_id

    @property
    def space_id(self) -> str:
        return self._live_spec.space_id

    @property
    def committed_rows(self) -> int:
        return self._committed_rows

    @property
    def committed_bytes(self) -> int:
        return self._committed_bytes

    @property
    def located(self) -> bool:
        return self._located

    @property
    def closed(self) -> bool:
        return self._closed

    def __enter__(self) -> "ReadOnlySearchSession":
        if self._closed:
            raise ValueError("SEARCH_SESSION_CLOSED")
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

    def _release_resources(self) -> None:
        matrix = self._matrix
        self._matrix = None
        self._active_mask = None
        if isinstance(matrix, np.memmap):
            mm = getattr(matrix, "_mmap", None)
            if mm is not None:
                try:
                    mm.close()
                except Exception:
                    pass
        handle = self._vector_handle
        self._vector_handle = None
        if handle is not None:
            try:
                handle.close()
            except Exception:
                pass
        conn = self._conn
        self._conn = None
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        gen_lock = self._gen_lock
        self._gen_lock = None
        root_lock = self._root_lock
        self._root_lock = None
        try:
            if gen_lock is not None:
                gen_lock.__exit__(None, None, None)
        finally:
            if root_lock is not None:
                root_lock.__exit__(None, None, None)

    def close(self) -> None:
        if not self._closed:
            try:
                self._release_resources()
            finally:
                self._closed = True

    def _open(self) -> None:
        index_root = self._index_root
        live_spec = self._live_spec
        immutable = live_spec.schema_version == 2
        requires_attestation = immutable or self._expected_attestation_sha256 is not None

        if requires_attestation and self._expected_attestation_sha256 is None:
            raise ValueError("GENERATION_ATTESTATION_REQUIRED")

        try:
            if self._located:
                generation = _validate_generation_tree_links(index_root, live_spec)
            else:
                generation = _generation_paths(index_root, live_spec)

            if requires_attestation:
                creation_lock = index_root / "generations" / ".creation.lock"
                if self._located:
                    _assert_optional_regular_single_link(creation_lock, "CREATION_LOCK")
                    _assert_optional_regular_single_link(generation.lock, "WRITER_LOCK")
                if immutable:
                    root_lock = WriterLock.existing_shared(creation_lock)
                    root_lock.__enter__()
                    self._root_lock = root_lock
                gen_lock = WriterLock.existing_shared(generation.lock)
                gen_lock.__enter__()
                self._gen_lock = gen_lock

                verifier = self._attestation_verifier
                if verifier is None:
                    from persistent_local_index.generation_provenance import (
                        verify_generation_attestation,
                    )
                    verifier = verify_generation_attestation
                verifier(generation, self._expected_attestation_sha256)  # type: ignore[arg-type]

            if self._located:
                try:
                    manifest_lstat = generation.manifest.lstat()
                except FileNotFoundError as exc:
                    _raise_if_sibling_space_conflicts_guarded(index_root, live_spec)
                    raise ValueError(f"MANIFEST_MISSING:{generation.manifest}") from exc
                if (
                    stat.S_ISLNK(manifest_lstat.st_mode)
                    or not stat.S_ISREG(manifest_lstat.st_mode)
                    or manifest_lstat.st_nlink != 1
                ):
                    raise ValueError(f"INDEX_LINK_REFUSED:MANIFEST:{generation.manifest}")
                with _open_readonly_binary_nofollow(generation.manifest, "MANIFEST") as fh:
                    manifest = json.loads(fh.read().decode("utf-8"))
                manifest_id = (
                    manifest_lstat.st_dev,
                    manifest_lstat.st_ino,
                    manifest_lstat.st_size,
                    manifest_lstat.st_mtime_ns,
                )
            else:
                if not generation.manifest.is_file():
                    _raise_if_sibling_space_conflicts(index_root, live_spec)
                    raise ValueError(f"MANIFEST_MISSING:{generation.manifest}")
                manifest = load_manifest(generation.manifest)
                manifest_id = _capture_file_identity(
                    generation.manifest, guarded=False, required=True, code="MANIFEST"
                )

            validate_manifest_compatibility(manifest, live_spec)

            if self._located:
                conn = _connect_db_ro_guarded(generation, immutable=immutable)
            else:
                conn = connect_db(generation, readonly=True, immutable=immutable)
                conn.execute("PRAGMA query_only=ON")
            self._conn = conn

            committed_rows, committed_bytes = read_committed_counts(conn)
            require_committed_geometry(
                committed_rows, committed_bytes, live_spec.space.embedding_dim * 4
            )
            mirror = read_manifest_committed_rows(manifest)
            if mirror > committed_rows:
                raise ValueError(
                    f"MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE:{mirror}>{committed_rows}"
                )

            if committed_bytes > 0:
                vectors_id = _capture_file_identity(
                    generation.vectors, guarded=self._located, required=True, code="VECTORS"
                )
                physical = vectors_id[2] if vectors_id is not None else 0
            else:
                vectors_id = _capture_file_identity(
                    generation.vectors, guarded=self._located, required=False, code="VECTORS"
                )
                physical = vectors_id[2] if vectors_id is not None else 0
            if physical < committed_bytes:
                raise ValueError(
                    f"VECTOR_FILE_SHORTER_THAN_COMMITTED:{physical}<{committed_bytes}"
                )

            columns = live_spec.space.embedding_dim
            if committed_rows == 0:
                self._matrix = np.zeros((0, columns), dtype=np.float32)
                self._active_mask = np.zeros(0, dtype=bool)
                self._vector_handle = None
            else:
                if self._located:
                    handle = _open_readonly_binary_nofollow(generation.vectors, "VECTORS")
                else:
                    handle = generation.vectors.open("rb")
                self._vector_handle = handle
                self._matrix = np.memmap(
                    handle, dtype="<f4", mode="r", shape=(committed_rows, columns)
                )
                self._active_mask = _load_active_row_mask_from_conn(conn, committed_rows)

            database_id = _capture_file_identity(
                generation.database, guarded=self._located, required=True, code="DATABASE"
            )
            database_wal_id = _capture_file_identity(
                Path(f"{generation.database}-wal"),
                guarded=self._located,
                required=False,
                code="DATABASE_WAL",
            )
            self._generation = generation
            self._committed_rows = committed_rows
            self._committed_bytes = committed_bytes
            self._manifest_identity = manifest_id
            self._database_identity = database_id
            self._database_wal_identity = database_wal_id
            self._vectors_identity = vectors_id
            self._data_version = (
                None if immutable else int(conn.execute("PRAGMA data_version").fetchone()[0])
            )
            self._closed = False
        except BaseException:
            self._release_resources()
            raise

    def _detect_stale_reason(self) -> str | None:
        generation = self._generation
        if generation is None or self._conn is None:
            return "SESSION_UNINITIALIZED"

        try:
            if self._located:
                _validate_generation_tree_links(self._index_root, self._live_spec)
            manifest_id = _capture_file_identity(
                generation.manifest, guarded=self._located, required=True, code="MANIFEST"
            )
            if manifest_id != self._manifest_identity:
                return "MANIFEST_CHANGED"
            database_id = _capture_file_identity(
                generation.database, guarded=self._located, required=True, code="DATABASE"
            )
            if database_id != self._database_identity:
                return "DATABASE_CHANGED"
            database_wal_id = _capture_file_identity(
                Path(f"{generation.database}-wal"),
                guarded=self._located,
                required=False,
                code="DATABASE_WAL",
            )
            if database_wal_id != self._database_wal_identity:
                return "DATABASE_WAL_CHANGED"
            vectors_id = _capture_file_identity(
                generation.vectors,
                guarded=self._located,
                required=self._committed_bytes > 0,
                code="VECTORS",
            )
            if vectors_id != self._vectors_identity:
                return "VECTORS_CHANGED"
        except ValueError as exc:
            return f"FILE_CHECK_FAILED:{exc}"

        if self._live_spec.schema_version != 2:
            current_version = int(self._conn.execute("PRAGMA data_version").fetchone()[0])
            if current_version != self._data_version:
                return "DATABASE_DATA_VERSION_CHANGED"
            committed_rows, committed_bytes = read_committed_counts(self._conn)
            if (committed_rows, committed_bytes) != (
                self._committed_rows,
                self._committed_bytes,
            ):
                return "COMMITTED_COUNTS_CHANGED"
        return None

    def _ensure_fresh(self) -> None:
        if self._closed:
            raise ValueError("SEARCH_SESSION_CLOSED")
        stale_reason = self._detect_stale_reason()
        if stale_reason is None:
            return
        if not self._reload_on_change:
            raise ValueError(f"SEARCH_SESSION_STALE:{stale_reason}")
        self._release_resources()
        self._open()

    def query(
        self,
        texts: Sequence[str],
        text_embedder: Callable[[Sequence[str]], np.ndarray],
        *,
        top_k: int,
        allow_sgemm: bool = False,
    ) -> dict[str, tuple[SearchHit, ...]] | dict[str, tuple[LocatedSearchHit, ...]]:
        """Execute one or more text queries against the open read-only session."""
        if self._located:
            if type(top_k) is not int or top_k < 1:
                raise ValueError(f"INVALID_TOP_K:{top_k}")
        elif top_k < 1:
            raise ValueError(f"INVALID_TOP_K:{top_k}")

        queries = [str(text) for text in texts]
        if not queries:
            raise ValueError("NO_QUERIES")

        self._ensure_fresh()
        assert self._generation is not None
        assert self._conn is not None
        assert self._matrix is not None
        assert self._active_mask is not None

        generation = self._generation
        conn = self._conn
        matrix = self._matrix
        active_mask = self._active_mask
        committed_rows = self._committed_rows
        immutable = self._live_spec.schema_version == 2

        if self._located and committed_rows == 0:
            return {query_text: () for query_text in queries}

        query_matrix = np.asarray(text_embedder(queries))
        if query_matrix.ndim == 1:
            query_matrix = query_matrix.reshape(1, -1)
        if query_matrix.shape[0] != len(queries):
            raise ValueError(
                f"QUERY_EMBED_COUNT_MISMATCH:{query_matrix.shape[0]}!={len(queries)}"
            )
        expected_dim = self._live_spec.space.embedding_dim
        if query_matrix.shape[1] != expected_dim:
            raise ValueError(
                f"QUERY_DIMENSION_MISMATCH:{query_matrix.shape[1]}!={expected_dim}"
            )

        if committed_rows == 0:
            return {query_text: () for query_text in queries}

        scores_per_query = _scores_for_batch(matrix, query_matrix, allow_sgemm=allow_sgemm)
        selected_per_query = [
            _select_candidate_rows(scores_per_query[index], active_mask, top_k)
            for index in range(len(queries))
        ]
        union: set[int] = set()
        for row_ids in selected_per_query:
            union.update(row_ids)

        if self._located:
            located_metadata = _fetch_located_sample_metadata_from_conn(
                conn, generation, committed_rows, sorted(union), immutable=immutable
            )
            fetched = set(union)

            def cached_located_fetch(row_ids: Sequence[int]) -> Mapping[int, LocatedSampleMeta]:
                missing = sorted(set(row_ids) - fetched)
                if missing:
                    located_metadata.update(
                        _fetch_located_sample_metadata_from_conn(
                            conn, generation, committed_rows, missing, immutable=immutable
                        )
                    )
                    fetched.update(missing)
                return {
                    row_id: located_metadata[row_id]
                    for row_id in row_ids
                    if row_id in located_metadata
                }

            located_results: dict[str, tuple[LocatedSearchHit, ...]] = {}
            for index, query_text in enumerate(queries):
                hits = _exact_top_k_located_indexed(
                    matrix,
                    query_matrix[index],
                    active_mask,
                    cached_located_fetch,
                    top_k,
                    scores=scores_per_query[index],
                )
                located_results[query_text] = tuple(
                    LocatedSearchHit(
                        query=query_text,
                        rank=hit.rank,
                        score=hit.score,
                        row_id=hit.row_id,
                        source_path=hit.source_path,
                        registered_locations=hit.registered_locations,
                        source_sha256=hit.source_sha256,
                        pts=hit.pts,
                        timebase_num=hit.timebase_num,
                        timebase_den=hit.timebase_den,
                        timestamp_human=hit.timestamp_human,
                        thumbnail_path=hit.thumbnail_path,
                        thumbnail_status=hit.thumbnail_status,
                        stream_index=hit.stream_index,
                    )
                    for hit in hits
                )
            return located_results

        metadata = _fetch_sample_metadata_from_conn(
            conn, generation, committed_rows, sorted(union), immutable=immutable
        )
        fetched = set(union)

        def cached_fetch(row_ids: Sequence[int]) -> Mapping[int, SampleMeta]:
            missing = sorted(set(row_ids) - fetched)
            if missing:
                metadata.update(
                    _fetch_sample_metadata_from_conn(
                        conn, generation, committed_rows, missing, immutable=immutable
                    )
                )
                fetched.update(missing)
            return _metadata_lookup(metadata)(row_ids)

        results: dict[str, tuple[SearchHit, ...]] = {}
        for index, query_text in enumerate(queries):
            hits = exact_top_k_indexed(
                matrix,
                query_matrix[index],
                active_mask,
                cached_fetch,
                top_k,
                scores=scores_per_query[index],
            )
            results[query_text] = tuple(
                SearchHit(
                    query=query_text,
                    rank=hit.rank,
                    score=hit.score,
                    row_id=hit.row_id,
                    source_path=hit.source_path,
                    source_sha256=hit.source_sha256,
                    pts=hit.pts,
                    timebase_num=hit.timebase_num,
                    timebase_den=hit.timebase_den,
                    timestamp_human=hit.timestamp_human,
                    thumbnail_path=hit.thumbnail_path,
                    thumbnail_status=hit.thumbnail_status,
                    stream_index=hit.stream_index,
                )
                for hit in hits
            )
        return results
