"""Reusable read-only search session and batch scoring helpers."""
from __future__ import annotations

import json
import os
import sqlite3
import stat
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.storage import (
    GenerationPaths,
    WriterLock,
    connect_db,
    load_manifest,
    read_committed_counts,
    read_manifest_committed_rows,
    require_committed_geometry,
    validate_manifest_compatibility,
)

if TYPE_CHECKING:
    from persistent_local_index.search import (
        LocatedSampleMeta,
        LocatedSearchHit,
        SampleMeta,
        SearchHit,
    )

_NATIVE_FLOAT32 = np.dtype(np.float32)
_FileIdentity = tuple[int, int, int, int]


def _search_mod():
    import persistent_local_index.search as search_mod

    return search_mod


# --------------------------------------------------------------------------
# Equivalence-gated batch scoring
# --------------------------------------------------------------------------


def _validate_batch_inputs(
    matrix: np.ndarray, queries: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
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
    return matrix, queries_f32


def _sgemm_batch_scores(matrix: np.ndarray, queries_f32: np.ndarray) -> np.ndarray:
    row_count = int(matrix.shape[0])
    query_count = int(queries_f32.shape[0])
    if matrix.dtype == _NATIVE_FLOAT32:
        batch = matrix @ queries_f32.T
    else:
        tile_rows = _search_mod()._SCORE_TILE_ROWS
        batch = np.empty((row_count, query_count), dtype=np.float32)
        for start in range(0, row_count, tile_rows):
            end = min(start + tile_rows, row_count)
            tile = np.asarray(matrix[start:end], dtype=np.float32)
            batch[start:end, :] = tile @ queries_f32.T
            del tile
    if not np.isfinite(batch).all():
        raise ValueError("SCORES_NONFINITE")
    return batch.astype(np.float64)


def _scores_for_batch_sgemm(matrix: np.ndarray, queries: np.ndarray) -> list[np.ndarray]:
    with np.errstate(over="ignore", invalid="ignore"):
        matrix, queries_f32 = _validate_batch_inputs(matrix, queries)
        if int(matrix.shape[0]) == 0:
            return [np.empty(0, dtype=np.float64) for _ in range(int(queries.shape[0]))]
        batch_f64 = _sgemm_batch_scores(matrix, queries_f32)
    return [np.ascontiguousarray(batch_f64[:, index]) for index in range(int(queries.shape[0]))]


def _scores_for_batch(
    matrix: np.ndarray,
    query_matrix: np.ndarray,
    *,
    allow_sgemm: bool = False,
) -> list[np.ndarray]:
    """Compute per-query exact cosine score arrays for a batch of queries.

    Defaults to iterating zero-copy ``_scores_for`` (``sgemv``) so scores and
    boundary tie-breaking remain bit-for-bit identical to ``exact_top_k`` even
    when host BLAS ``sgemm`` introduces 1-ULP blocking differences. Callers
    that explicitly opt into ``allow_sgemm=True`` use zero-copy (or row-tiled)
    matrix-matrix multiplication ``matrix_f32 @ query_matrix_f32.T``.
    """
    queries = np.asarray(query_matrix)
    if queries.ndim == 1:
        queries = queries.reshape(1, -1)
    query_count = int(queries.shape[0])
    if query_count == 0:
        return []
    if query_count == 1 or not allow_sgemm:
        scores_for = _search_mod()._scores_for
        return [scores_for(matrix, queries[index]) for index in range(query_count)]
    return _scores_for_batch_sgemm(matrix, queries)


# --------------------------------------------------------------------------
# Connection-scoped SQLite helpers
# --------------------------------------------------------------------------


def _execute_in_readonly_tx(
    conn: sqlite3.Connection, immutable: bool, callback: Callable[[], Any]
) -> Any:
    in_tx = False
    try:
        if not immutable:
            conn.execute("BEGIN")
            in_tx = True
        return callback()
    finally:
        if in_tx:
            try:
                conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass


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
    search_mod = _search_mod()

    def _read_rows() -> list[sqlite3.Row]:
        rows: list[sqlite3.Row] = []
        for offset in range(0, len(wanted), 500):
            batch = wanted[offset : offset + 500]
            placeholders = ",".join("?" * len(batch))
            rows.extend(
                conn.execute(
                    search_mod._ROW_METADATA_SQL.format(placeholders=placeholders),
                    (committed_rows, *batch),
                ).fetchall()
            )
        return rows

    rows = _execute_in_readonly_tx(conn, immutable, _read_rows)
    return {
        int(row["row_id"]): search_mod._sample_meta_from_row(generation, row)
        for row in rows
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
    search_mod = _search_mod()

    def _read_located() -> dict[int, LocatedSampleMeta]:
        rows = search_mod._read_located_rows(conn, wanted, committed_rows)
        locations_by_sha = search_mod._locations_by_digest(conn, rows)
        return {
            int(row["row_id"]): search_mod._located_sample_meta_from_row(
                generation, row, committed_rows, locations_by_sha
            )
            for row in rows
        }

    return _execute_in_readonly_tx(conn, immutable, _read_located)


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


# --------------------------------------------------------------------------
# File identity and resource cleanup helpers
# --------------------------------------------------------------------------


def _stat_optional_regular_single_link(path: Path, code: str) -> os.stat_result | None:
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
    return info


def _stat_unguarded(path: Path, *, required: bool, code: str):
    try:
        return path.stat()
    except FileNotFoundError as exc:
        if required:
            raise ValueError(f"INDEX_FILE_MISSING:{code}:{path}") from exc
        return None
    except OSError as exc:
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc


def _capture_file_identity(
    path: Path, *, guarded: bool, required: bool, code: str
) -> _FileIdentity | None:
    if guarded:
        if required:
            info = _search_mod()._assert_regular_single_link(path, code)
        else:
            info = _stat_optional_regular_single_link(path, code)
    else:
        info = _stat_unguarded(path, required=required, code=code)
    if info is None:
        return None
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def _close_quietly(resource: Any) -> None:
    if resource is None:
        return
    try:
        resource.close()
    except Exception:
        pass


def _is_valid_regular_single_link(info) -> bool:
    return (
        not stat.S_ISLNK(info.st_mode)
        and stat.S_ISREG(info.st_mode)
        and info.st_nlink == 1
    )


# --------------------------------------------------------------------------
# Reusable read-only search session
# --------------------------------------------------------------------------


class ReadOnlySearchSession:
    """Context-managed read-only search session reusing memmap, mask, and SQLite.

    Supports both standard (``located=False`` -> :class:`SearchHit`) and located
    (``located=True`` -> :class:`LocatedSearchHit`) query modes.

    At open time, pins ``generation_id``, ``space_id`` compatibility,
    ``committed_rows``, ``committed_bytes``, and file identities
    ``(st_dev, st_ino, st_size, st_mtime_ns)`` for ``manifest.json``,
    ``index.sqlite``, optional ``index.sqlite-wal``, and ``vectors.f32`` (plus
    ``PRAGMA data_version`` for non-immutable ``schema_version != 2``
    databases). Before every query, freshness is re-verified; on any change or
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
        matrix, self._matrix, self._active_mask = self._matrix, None, None
        if isinstance(matrix, np.memmap):
            _close_quietly(getattr(matrix, "_mmap", None))

        handle, self._vector_handle = self._vector_handle, None
        _close_quietly(handle)

        conn, self._conn = self._conn, None
        _close_quietly(conn)

        gen_lock, self._gen_lock = self._gen_lock, None
        root_lock, self._root_lock = self._root_lock, None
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

    def _acquire_attestation_locks(
        self, generation: GenerationPaths, immutable: bool
    ) -> None:
        creation_lock = self._index_root / "generations" / ".creation.lock"
        if self._located:
            search_mod = _search_mod()
            search_mod._assert_optional_regular_single_link(creation_lock, "CREATION_LOCK")
            search_mod._assert_optional_regular_single_link(generation.lock, "WRITER_LOCK")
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

    def _load_and_pin_manifest(
        self, generation: GenerationPaths
    ) -> tuple[dict[str, Any], _FileIdentity | None]:
        search_mod = _search_mod()
        if not self._located:
            if not generation.manifest.is_file():
                search_mod._raise_if_sibling_space_conflicts(self._index_root, self._live_spec)
                raise ValueError(f"MANIFEST_MISSING:{generation.manifest}")
            manifest = load_manifest(generation.manifest)
            manifest_id = _capture_file_identity(
                generation.manifest, guarded=False, required=True, code="MANIFEST"
            )
            validate_manifest_compatibility(manifest, self._live_spec)
            return manifest, manifest_id

        try:
            manifest_lstat = generation.manifest.lstat()
        except FileNotFoundError as exc:
            search_mod._raise_if_sibling_space_conflicts_guarded(
                self._index_root, self._live_spec
            )
            raise ValueError(f"MANIFEST_MISSING:{generation.manifest}") from exc
        if not _is_valid_regular_single_link(manifest_lstat):
            raise ValueError(f"INDEX_LINK_REFUSED:MANIFEST:{generation.manifest}")
        with search_mod._open_readonly_binary_nofollow(generation.manifest, "MANIFEST") as fh:
            manifest = json.loads(fh.read().decode("utf-8"))
        manifest_id = (
            manifest_lstat.st_dev,
            manifest_lstat.st_ino,
            manifest_lstat.st_size,
            manifest_lstat.st_mtime_ns,
        )
        validate_manifest_compatibility(manifest, self._live_spec)
        return manifest, manifest_id

    def _open_db_connection(
        self, generation: GenerationPaths, immutable: bool
    ) -> sqlite3.Connection:
        if self._located:
            return _search_mod()._connect_db_ro_guarded(generation, immutable=immutable)
        conn = connect_db(generation, readonly=True, immutable=immutable)
        conn.execute("PRAGMA query_only=ON")
        return conn

    def _open_vectors_and_mask(
        self,
        generation: GenerationPaths,
        conn: sqlite3.Connection,
        committed_rows: int,
        committed_bytes: int,
    ) -> _FileIdentity | None:
        vectors_id = _capture_file_identity(
            generation.vectors,
            guarded=self._located,
            required=committed_bytes > 0,
            code="VECTORS",
        )
        physical = vectors_id[2] if vectors_id is not None else 0
        if physical < committed_bytes:
            raise ValueError(
                f"VECTOR_FILE_SHORTER_THAN_COMMITTED:{physical}<{committed_bytes}"
            )

        columns = self._live_spec.space.embedding_dim
        if committed_rows == 0:
            self._matrix = np.zeros((0, columns), dtype=np.float32)
            self._active_mask = np.zeros(0, dtype=bool)
            self._vector_handle = None
            return vectors_id

        search_mod = _search_mod()
        if self._located:
            handle = search_mod._open_readonly_binary_nofollow(generation.vectors, "VECTORS")
        else:
            handle = generation.vectors.open("rb")
        self._vector_handle = handle
        self._matrix = np.memmap(
            handle, dtype="<f4", mode="r", shape=(committed_rows, columns)
        )
        self._active_mask = search_mod._load_active_row_mask_from_conn(conn, committed_rows)
        return vectors_id

    def _resolve_generation_paths(self) -> GenerationPaths:
        search_mod = _search_mod()
        if self._located:
            return search_mod._validate_generation_tree_links(
                self._index_root, self._live_spec
            )
        return search_mod._generation_paths(self._index_root, self._live_spec)

    def _open(self) -> None:
        immutable = self._live_spec.schema_version == 2
        requires_attestation = immutable or self._expected_attestation_sha256 is not None
        if requires_attestation and self._expected_attestation_sha256 is None:
            raise ValueError("GENERATION_ATTESTATION_REQUIRED")

        try:
            generation = self._resolve_generation_paths()
            if requires_attestation:
                self._acquire_attestation_locks(generation, immutable)

            manifest, manifest_id = self._load_and_pin_manifest(generation)
            conn = self._open_db_connection(generation, immutable)
            self._conn = conn

            committed_rows, committed_bytes = read_committed_counts(conn)
            require_committed_geometry(
                committed_rows, committed_bytes, self._live_spec.space.embedding_dim * 4
            )
            mirror = read_manifest_committed_rows(manifest)
            if mirror > committed_rows:
                raise ValueError(
                    f"MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE:{mirror}>{committed_rows}"
                )

            vectors_id = self._open_vectors_and_mask(
                generation, conn, committed_rows, committed_bytes
            )
            self._pin_session_state(
                generation, conn, immutable, committed_rows, committed_bytes,
                manifest_id, vectors_id,
            )
        except BaseException:
            self._release_resources()
            raise

    def _pin_session_state(
        self,
        generation: GenerationPaths,
        conn: sqlite3.Connection,
        immutable: bool,
        committed_rows: int,
        committed_bytes: int,
        manifest_id: _FileIdentity | None,
        vectors_id: _FileIdentity | None,
    ) -> None:
        self._generation = generation
        self._committed_rows = committed_rows
        self._committed_bytes = committed_bytes
        self._manifest_identity = manifest_id
        self._database_identity = _capture_file_identity(
            generation.database, guarded=self._located, required=True, code="DATABASE"
        )
        self._database_wal_identity = _capture_file_identity(
            Path(f"{generation.database}-wal"),
            guarded=self._located,
            required=False,
            code="DATABASE_WAL",
        )
        self._vectors_identity = vectors_id
        self._data_version = (
            None if immutable else int(conn.execute("PRAGMA data_version").fetchone()[0])
        )
        self._closed = False

    def _check_file_identities(self, generation: GenerationPaths) -> str | None:
        checks = (
            (generation.manifest, True, "MANIFEST", self._manifest_identity, "MANIFEST_CHANGED"),
            (generation.database, True, "DATABASE", self._database_identity, "DATABASE_CHANGED"),
            (
                Path(f"{generation.database}-wal"),
                False,
                "DATABASE_WAL",
                self._database_wal_identity,
                "DATABASE_WAL_CHANGED",
            ),
            (
                generation.vectors,
                self._committed_bytes > 0,
                "VECTORS",
                self._vectors_identity,
                "VECTORS_CHANGED",
            ),
        )
        try:
            if self._located:
                _search_mod()._validate_generation_tree_links(
                    self._index_root, self._live_spec
                )
            for path, required, code, expected, reason in checks:
                actual = _capture_file_identity(
                    path, guarded=self._located, required=required, code=code
                )
                if actual != expected:
                    return reason
        except ValueError as exc:
            return f"FILE_CHECK_FAILED:{exc}"
        return None

    def _detect_stale_reason(self) -> str | None:
        generation = self._generation
        if generation is None or self._conn is None:
            return "SESSION_UNINITIALIZED"

        file_reason = self._check_file_identities(generation)
        if file_reason is not None:
            return file_reason

        if self._live_spec.schema_version == 2:
            return None

        current_version = int(self._conn.execute("PRAGMA data_version").fetchone()[0])
        if current_version != self._data_version:
            return "DATABASE_DATA_VERSION_CHANGED"
        committed_rows, committed_bytes = read_committed_counts(self._conn)
        if (committed_rows, committed_bytes) != (self._committed_rows, self._committed_bytes):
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

    def _validate_query_args(
        self, texts: Sequence[str], top_k: int
    ) -> list[str]:
        invalid_located = self._located and type(top_k) is not int
        if invalid_located or top_k < 1:
            raise ValueError(f"INVALID_TOP_K:{top_k}")
        queries = [str(text) for text in texts]
        if not queries:
            raise ValueError("NO_QUERIES")
        return queries

    def _embed_queries(
        self,
        queries: list[str],
        text_embedder: Callable[[Sequence[str]], np.ndarray],
    ) -> np.ndarray:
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
        return query_matrix

    def _make_cached_fetcher(
        self,
        fetch_batch: Callable[[Sequence[int]], Mapping[int, Any]],
        initial_union: set[int],
    ) -> Callable[[Sequence[int]], Mapping[int, Any]]:
        cache: dict[int, Any] = dict(fetch_batch(sorted(initial_union)))
        fetched = set(initial_union)

        def _fetch(row_ids: Sequence[int]) -> Mapping[int, Any]:
            missing = sorted(set(row_ids) - fetched)
            if missing:
                cache.update(fetch_batch(missing))
                fetched.update(missing)
            return {row_id: cache[row_id] for row_id in row_ids if row_id in cache}

        return _fetch

    def _run_located_queries(
        self,
        queries: list[str],
        query_matrix: np.ndarray,
        scores_per_query: list[np.ndarray],
        union: set[int],
        top_k: int,
    ) -> dict[str, tuple[LocatedSearchHit, ...]]:
        assert self._generation is not None and self._conn is not None
        assert self._matrix is not None and self._active_mask is not None
        search_mod = _search_mod()
        immutable = self._live_spec.schema_version == 2
        cached_fetch = self._make_cached_fetcher(
            lambda ids: _fetch_located_sample_metadata_from_conn(
                self._conn, self._generation, self._committed_rows, ids, immutable=immutable
            ),
            union,
        )
        results: dict[str, tuple[LocatedSearchHit, ...]] = {}
        for index, query_text in enumerate(queries):
            hits = search_mod._exact_top_k_located_indexed(
                self._matrix,
                query_matrix[index],
                self._active_mask,
                cached_fetch,
                top_k,
                scores=scores_per_query[index],
            )
            results[query_text] = tuple(
                search_mod.LocatedSearchHit(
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
        return results

    def _run_standard_queries(
        self,
        queries: list[str],
        query_matrix: np.ndarray,
        scores_per_query: list[np.ndarray],
        union: set[int],
        top_k: int,
    ) -> dict[str, tuple[SearchHit, ...]]:
        assert self._generation is not None and self._conn is not None
        assert self._matrix is not None and self._active_mask is not None
        search_mod = _search_mod()
        immutable = self._live_spec.schema_version == 2
        cached_fetch = self._make_cached_fetcher(
            lambda ids: _fetch_sample_metadata_from_conn(
                self._conn, self._generation, self._committed_rows, ids, immutable=immutable
            ),
            union,
        )
        results: dict[str, tuple[SearchHit, ...]] = {}
        for index, query_text in enumerate(queries):
            hits = search_mod.exact_top_k_indexed(
                self._matrix,
                query_matrix[index],
                self._active_mask,
                cached_fetch,
                top_k,
                scores=scores_per_query[index],
            )
            results[query_text] = tuple(
                search_mod.SearchHit(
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

    def _collect_candidate_union(
        self, scores_per_query: list[np.ndarray], top_k: int
    ) -> set[int]:
        assert self._active_mask is not None
        select_rows = _search_mod()._select_candidate_rows
        union: set[int] = set()
        for scores in scores_per_query:
            union.update(select_rows(scores, self._active_mask, top_k))
        return union

    def query(
        self,
        texts: Sequence[str],
        text_embedder: Callable[[Sequence[str]], np.ndarray],
        *,
        top_k: int,
        allow_sgemm: bool = False,
    ) -> dict[str, tuple[SearchHit, ...]] | dict[str, tuple[LocatedSearchHit, ...]]:
        """Execute one or more text queries against the open read-only session."""
        queries = self._validate_query_args(texts, top_k)
        self._ensure_fresh()
        assert self._matrix is not None and self._active_mask is not None

        if self._located and self._committed_rows == 0:
            return dict.fromkeys(queries, ())

        query_matrix = self._embed_queries(queries, text_embedder)
        if self._committed_rows == 0:
            return dict.fromkeys(queries, ())

        scores_per_query = _scores_for_batch(
            self._matrix, query_matrix, allow_sgemm=allow_sgemm
        )
        union = self._collect_candidate_union(scores_per_query, top_k)
        if self._located:
            return self._run_located_queries(
                queries, query_matrix, scores_per_query, union, top_k
            )
        return self._run_standard_queries(
            queries, query_matrix, scores_per_query, union, top_k
        )
