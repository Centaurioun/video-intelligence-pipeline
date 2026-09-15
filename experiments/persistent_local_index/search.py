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
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Callable, Mapping, Sequence

import numpy as np

from persistent_local_index.model_space import (
    GenerationSpec,
    load_manifest,
    read_manifest_committed_rows,
    validate_manifest_compatibility,
)
from persistent_local_index.storage import (
    GenerationPaths,
    connect_db,
    open_or_create_generation,
    read_committed_counts,
)

THUMBNAIL_PRESENT = "PRESENT"
THUMBNAIL_MISSING = "MISSING"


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
    """Exact brute-force cosine top-K over a committed vector prefix.

    Inactive or unknown rows are masked to ``-inf`` and can never be returned.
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
    scores = (matrix.astype(np.float32) @ query_vector.astype(np.float32)).astype(np.float64)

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
            )
        )

    candidates.sort(key=_sort_key)
    ordered = candidates[:top_k]
    return tuple(
        SearchHit(
            query=hit.query,
            rank=index,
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
        )
        for index, hit in enumerate(ordered, start=1)
    )


# --------------------------------------------------------------------------
# generation loading
# --------------------------------------------------------------------------


def _load_committed_metadata(
    generation: GenerationPaths, vector: np.ndarray, committed_rows: int
) -> dict[int, SampleMeta]:
    conn = connect_db(generation, readonly=True)
    try:
        rows = conn.execute(
            "SELECT s.row_id, s.source_sha256, s.pts, s.timebase_num, s.timebase_den,"
            " s.timestamp_human, s.thumbnail_relpath, s.active,"
            " (SELECT path FROM source_locations WHERE source_sha256=s.source_sha256"
            "  ORDER BY path LIMIT 1) AS source_path"
            " FROM samples s WHERE s.row_id < ? ORDER BY s.row_id",
            (committed_rows,),
        ).fetchall()
    finally:
        conn.close()

    metadata: dict[int, SampleMeta] = {}
    for row in rows:
        relpath = row["thumbnail_relpath"]
        thumbnail = generation.root / relpath if relpath else None
        status = (
            THUMBNAIL_PRESENT
            if thumbnail is not None and thumbnail.is_file()
            else THUMBNAIL_MISSING
        )
        metadata[int(row["row_id"])] = SampleMeta(
            row_id=int(row["row_id"]),
            source_sha256=str(row["source_sha256"]),
            source_path=row["source_path"],
            pts=int(row["pts"]),
            timebase_num=int(row["timebase_num"]),
            timebase_den=int(row["timebase_den"]),
            timestamp_human=str(row["timestamp_human"]),
            thumbnail_path=relpath if status == THUMBNAIL_PRESENT else None,
            active=bool(row["active"]),
            thumbnail_status=status,
        )
    return metadata


def open_generation_for_query(
    index_root: Path, live_spec: GenerationSpec
) -> tuple[GenerationPaths, np.ndarray, dict[int, SampleMeta], Callable[[], None]]:
    """Validate and open a generation read-only, returning the committed prefix.

    Fails closed on semantic-space mismatch, unaligned committed bytes, a vector
    file shorter than the committed length, and a manifest mirror *ahead* of
    SQLite.  A stale-lower manifest mirror is tolerated read-only (SQLite is the
    authority) and is never repaired here.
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

    conn = connect_db(generation, readonly=True)
    try:
        committed_rows, committed_bytes = read_committed_counts(conn)
        if committed_bytes % (live_spec.space.embedding_dim * 4) != 0:
            raise ValueError(
                f"COMMITTED_BYTES_NOT_ROW_ALIGNED:{committed_bytes}"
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
        return generation, np.zeros((0, columns), dtype=np.float32), {}, lambda: None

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

    metadata = _load_committed_metadata(generation, matrix, committed_rows)
    return generation, matrix, metadata, _close


# --------------------------------------------------------------------------
# query
# --------------------------------------------------------------------------


def _raise_if_sibling_space_conflicts(
    index_root: Path, live_spec: GenerationSpec
) -> None:
    """If another generation in this index root pins a different space, say so."""
    from persistent_local_index.model_space import _SPACE_FIELDS

    generations = index_root / "generations"
    if not generations.is_dir():
        return
    for candidate in sorted(generations.iterdir()):
        manifest_path = candidate / "manifest.json"
        if not manifest_path.is_file():
            continue
        existing = load_manifest(manifest_path)
        if existing.get("generation_id") == live_spec.generation_id:
            continue
        existing_space = existing.get("space")
        if not isinstance(existing_space, Mapping):
            continue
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


def query_generation(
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

    generation, matrix, metadata, close = open_generation_for_query(index_root, live_spec)
    try:
        # One embedding batch for all queries: model cold-load is amortized
        # without introducing a daemon.
        query_matrix = np.asarray(text_embedder(queries))
        if query_matrix.ndim == 1:
            query_matrix = query_matrix.reshape(1, -1)
        if query_matrix.shape[0] != len(queries):
            raise ValueError(
                f"QUERY_EMBED_COUNT_MISMATCH:{query_matrix.shape[0]}!={len(queries)}"
            )

        results: dict[str, tuple[SearchHit, ...]] = {}
        for index, query_text in enumerate(queries):
            hits = exact_top_k(matrix, query_matrix[index], metadata, top_k)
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
                )
                for hit in hits
            )
        return results
    finally:
        close()
