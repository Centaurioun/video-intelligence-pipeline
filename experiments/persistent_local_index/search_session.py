"""Reusable read-only search session reusing memmap, mask, and SQLite."""
from __future__ import annotations

import sqlite3
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.search_batch import _scores_for_batch
from persistent_local_index.search_session_io import (
    FileIdentity,
    PinnedFileIdentities,
    SessionDbContext,
    _build_located_hit,
    _build_standard_hit,
    _capture_file_identity,
    _close_quietly,
    _fetch_located_sample_metadata_from_conn,
    _fetch_sample_metadata_from_conn,
    _file_identity_checks,
    _load_manifest_located,
    _load_manifest_standard,
    _open_readonly_db,
    _open_readonly_vectors,
)
from persistent_local_index.storage import (
    GenerationPaths,
    WriterLock,
    read_committed_counts,
    read_manifest_committed_rows,
    require_committed_geometry,
)

if TYPE_CHECKING:
    from persistent_local_index.search import LocatedSearchHit, SearchHit

_OPTION_KEYS = frozenset(
    {"located", "expected_attestation_sha256", "reload_on_change", "attestation_verifier"}
)


def _search_mod():
    import persistent_local_index.search as search_mod

    return search_mod


@dataclass(frozen=True)
class SearchSessionOptions:
    """Configuration options for :class:`ReadOnlySearchSession`."""

    located: bool = False
    expected_attestation_sha256: str | None = None
    reload_on_change: bool = False
    attestation_verifier: Callable[[GenerationPaths, str], object] | None = None


@dataclass(frozen=True)
class _QueryBatch:
    queries: list[str]
    query_matrix: np.ndarray
    scores_per_query: list[np.ndarray]
    top_k: int


def _resolve_session_options(
    options: SearchSessionOptions | None, kwargs: dict[str, Any]
) -> SearchSessionOptions:
    if options is not None and kwargs:
        raise TypeError("Pass either 'options' or keyword options, not both")
    if options is not None:
        return options
    unknown = set(kwargs) - _OPTION_KEYS
    if unknown:
        raise TypeError(f"Unexpected keyword argument(s): {sorted(unknown)}")
    return SearchSessionOptions(
        located=bool(kwargs.get("located", False)),
        expected_attestation_sha256=kwargs.get("expected_attestation_sha256"),
        reload_on_change=bool(kwargs.get("reload_on_change", False)),
        attestation_verifier=kwargs.get("attestation_verifier"),
    )


class ReadOnlySearchSession:
    """Context-managed read-only search session reusing memmap, mask, and SQLite."""

    def __init__(
        self,
        index_root: Path,
        live_spec: GenerationSpec,
        options: SearchSessionOptions | None = None,
        **kwargs: Any,
    ) -> None:
        cfg = _resolve_session_options(options, kwargs)
        self._index_root = Path(index_root)
        self._live_spec = live_spec
        self._located = cfg.located
        self._expected_attestation_sha256 = cfg.expected_attestation_sha256
        self._reload_on_change = cfg.reload_on_change
        self._attestation_verifier = cfg.attestation_verifier

        self._generation: GenerationPaths | None = None
        self._conn: sqlite3.Connection | None = None
        self._vector_handle = None
        self._matrix: np.ndarray | None = None
        self._active_mask: np.ndarray | None = None
        self._root_lock: WriterLock | None = None
        self._gen_lock: WriterLock | None = None

        self._committed_rows: int = 0
        self._committed_bytes: int = 0
        self._identities: PinnedFileIdentities | None = None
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

    def _release_locks(self) -> None:
        gen_lock, self._gen_lock = self._gen_lock, None
        root_lock, self._root_lock = self._root_lock, None
        try:
            if gen_lock is not None:
                gen_lock.__exit__(None, None, None)
        finally:
            if root_lock is not None:
                root_lock.__exit__(None, None, None)

    def _release_resources(self) -> None:
        matrix, self._matrix, self._active_mask = self._matrix, None, None
        if isinstance(matrix, np.memmap):
            _close_quietly(getattr(matrix, "_mmap", None))
        handle, self._vector_handle = self._vector_handle, None
        _close_quietly(handle)
        conn, self._conn = self._conn, None
        _close_quietly(conn)
        self._release_locks()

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
        self._verify_attestation(generation)

    def _verify_attestation(self, generation: GenerationPaths) -> None:
        verifier = self._attestation_verifier
        if verifier is None:
            from persistent_local_index.generation_provenance import (
                verify_generation_attestation,
            )

            verifier = verify_generation_attestation
        verifier(generation, self._expected_attestation_sha256)  # type: ignore[arg-type]

    def _open_vectors_and_mask(
        self, generation: GenerationPaths, conn: sqlite3.Connection
    ) -> FileIdentity | None:
        vectors_id = _capture_file_identity(
            generation.vectors,
            guarded=self._located,
            required=self._committed_bytes > 0,
            code="VECTORS",
        )
        physical = vectors_id[2] if vectors_id is not None else 0
        if physical < self._committed_bytes:
            raise ValueError(
                f"VECTOR_FILE_SHORTER_THAN_COMMITTED:{physical}<{self._committed_bytes}"
            )
        columns = self._live_spec.space.embedding_dim
        if self._committed_rows == 0:
            self._matrix = np.zeros((0, columns), dtype=np.float32)
            self._active_mask = np.zeros(0, dtype=bool)
            self._vector_handle = None
            return vectors_id
        self._vector_handle = _open_readonly_vectors(generation, located=self._located)
        self._matrix = np.memmap(
            self._vector_handle, dtype="<f4", mode="r", shape=(self._committed_rows, columns)
        )
        self._active_mask = _search_mod()._load_active_row_mask_from_conn(
            conn, self._committed_rows
        )
        return vectors_id

    def _resolve_generation_paths(self) -> GenerationPaths:
        search_mod = _search_mod()
        if self._located:
            return search_mod._validate_generation_tree_links(
                self._index_root, self._live_spec
            )
        return search_mod._generation_paths(self._index_root, self._live_spec)

    def _attestation_mode(self) -> tuple[bool, bool]:
        immutable = self._live_spec.schema_version == 2
        requires_attestation = immutable or self._expected_attestation_sha256 is not None
        if requires_attestation and self._expected_attestation_sha256 is None:
            raise ValueError("GENERATION_ATTESTATION_REQUIRED")
        return immutable, requires_attestation

    def _read_and_validate_counts(
        self, conn: sqlite3.Connection, manifest: dict[str, Any]
    ) -> None:
        committed_rows, committed_bytes = read_committed_counts(conn)
        require_committed_geometry(
            committed_rows, committed_bytes, self._live_spec.space.embedding_dim * 4
        )
        mirror = read_manifest_committed_rows(manifest)
        if mirror > committed_rows:
            raise ValueError(
                f"MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE:{mirror}>{committed_rows}"
            )
        self._committed_rows = committed_rows
        self._committed_bytes = committed_bytes

    def _open_resources(self, immutable: bool, requires_attestation: bool) -> None:
        generation = self._resolve_generation_paths()
        if requires_attestation:
            self._acquire_attestation_locks(generation, immutable)
        loader = _load_manifest_located if self._located else _load_manifest_standard
        manifest, manifest_id = loader(self._index_root, self._live_spec, generation)
        conn = _open_readonly_db(generation, located=self._located, immutable=immutable)
        self._conn = conn
        self._read_and_validate_counts(conn, manifest)
        vectors_id = self._open_vectors_and_mask(generation, conn)
        self._pin_session_state(generation, manifest_id, vectors_id)

    def _open(self) -> None:
        immutable, requires_attestation = self._attestation_mode()
        try:
            self._open_resources(immutable, requires_attestation)
        except BaseException:
            self._release_resources()
            raise

    def _pin_session_state(
        self,
        generation: GenerationPaths,
        manifest_id: FileIdentity | None,
        vectors_id: FileIdentity | None,
    ) -> None:
        assert self._conn is not None
        immutable = self._live_spec.schema_version == 2
        self._generation = generation
        self._identities = PinnedFileIdentities(
            manifest=manifest_id,
            database=_capture_file_identity(
                generation.database, guarded=self._located, required=True, code="DATABASE"
            ),
            database_wal=_capture_file_identity(
                Path(f"{generation.database}-wal"),
                guarded=self._located,
                required=False,
                code="DATABASE_WAL",
            ),
            vectors=vectors_id,
        )
        self._data_version = (
            None if immutable else int(self._conn.execute("PRAGMA data_version").fetchone()[0])
        )
        self._closed = False

    def _check_file_identities(self, generation: GenerationPaths) -> str | None:
        assert self._identities is not None
        checks = _file_identity_checks(
            generation, self._identities, vectors_required=self._committed_bytes > 0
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

    def _detect_mutable_db_stale_reason(self) -> str | None:
        assert self._conn is not None
        current_version = int(self._conn.execute("PRAGMA data_version").fetchone()[0])
        if current_version != self._data_version:
            return "DATABASE_DATA_VERSION_CHANGED"
        committed_rows, committed_bytes = read_committed_counts(self._conn)
        if (committed_rows, committed_bytes) != (self._committed_rows, self._committed_bytes):
            return "COMMITTED_COUNTS_CHANGED"
        return None

    def _detect_stale_reason(self) -> str | None:
        if self._generation is None or self._conn is None:
            return "SESSION_UNINITIALIZED"
        file_reason = self._check_file_identities(self._generation)
        if file_reason is not None:
            return file_reason
        if self._live_spec.schema_version == 2:
            return None
        return self._detect_mutable_db_stale_reason()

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

    def _validate_top_k(self, top_k: int) -> None:
        if (self._located and type(top_k) is not int) or top_k < 1:
            raise ValueError(f"INVALID_TOP_K:{top_k}")

    def _validate_query_args(self, texts: Sequence[str], top_k: int) -> list[str]:
        self._validate_top_k(top_k)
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

    def _db_context(self) -> SessionDbContext:
        assert self._generation is not None and self._conn is not None
        return SessionDbContext(
            conn=self._conn,
            generation=self._generation,
            committed_rows=self._committed_rows,
            immutable=self._live_spec.schema_version == 2,
        )

    def _query_runners(self, ctx: SessionDbContext):
        search_mod = _search_mod()
        if self._located:
            return (
                lambda ids: _fetch_located_sample_metadata_from_conn(ctx, ids),
                search_mod._exact_top_k_located_indexed,
                _build_located_hit,
            )
        return (
            lambda ids: _fetch_sample_metadata_from_conn(ctx, ids),
            search_mod.exact_top_k_indexed,
            _build_standard_hit,
        )

    def _run_queries(
        self, batch: _QueryBatch, union: set[int]
    ) -> dict[str, tuple[SearchHit, ...]] | dict[str, tuple[LocatedSearchHit, ...]]:
        assert self._matrix is not None and self._active_mask is not None
        fetch_batch, top_k_fn, hit_builder = self._query_runners(self._db_context())
        cached_fetch = self._make_cached_fetcher(fetch_batch, union)
        results: dict[str, tuple[Any, ...]] = {}
        for index, query_text in enumerate(batch.queries):
            hits = top_k_fn(
                self._matrix,
                batch.query_matrix[index],
                self._active_mask,
                cached_fetch,
                batch.top_k,
                scores=batch.scores_per_query[index],
            )
            results[query_text] = tuple(hit_builder(query_text, hit) for hit in hits)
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
        batch = _QueryBatch(queries, query_matrix, scores_per_query, top_k)
        return self._run_queries(batch, union)
