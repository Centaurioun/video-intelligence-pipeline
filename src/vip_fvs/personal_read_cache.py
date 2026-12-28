"""Bounded process-local read caches for Personal MCP delivery and retrieval."""
from __future__ import annotations

import hashlib
import json
import math
import threading
from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

DEFAULT_GENERATION_CACHE_MAX_ENTRIES = 16
DEFAULT_QUERY_VECTOR_CACHE_MAX_ENTRIES = 16


@dataclass(frozen=True)
class SealedGenerationEntry:
    """Verified immutable sealed generation payload with O(1) lookup maps."""

    library_id: str
    record_token: str
    manifest_sha256: str
    manifest: Any
    identity: Any
    snapshot: Any
    window_by_fp_occ: dict[tuple[str, str], tuple[int, dict[str, Any], dict[str, Any]]]
    entry_by_occ_rev: dict[tuple[str, str], Any]
    identity_validated: bool = False


def _validate_positive_cap(max_entries: int) -> int:
    if type(max_entries) is not int or max_entries < 1:
        raise ValueError("CACHE_CAPACITY_INVALID")
    return max_entries


def _is_synthetic(identity: Any) -> bool:
    generation = getattr(identity, "generation", None)
    return (
        isinstance(generation, dict)
        and generation.get("qualification_mode") == "SYNTHETIC"
    )


def _ensure_identity_valid(identity: Any) -> None:
    if _is_synthetic(identity):
        return
    from .personal_production import validate_identity

    validate_identity(identity)


def _index_windows(
    expected_coverage: Sequence[dict[str, Any]],
) -> dict[tuple[str, str], tuple[int, dict[str, Any], dict[str, Any]]]:
    indexed: dict[tuple[str, str], tuple[int, dict[str, Any], dict[str, Any]]] = {}
    for row_idx, window in enumerate(expected_coverage):
        fingerprint = window["window_fingerprint"]
        for binding in window["occurrence_bindings"]:
            key = (fingerprint, binding["occurrence_id"])
            indexed.setdefault(key, (row_idx, window, binding))
    return indexed


def _index_entries(entries: Sequence[Any]) -> dict[tuple[str, str], Any]:
    return {(entry.occurrence_id, entry.source_revision_id): entry for entry in entries}


def build_generation_entry(
    library_id: str,
    record_token: str,
    loaded: tuple[Any, Any, Any],
    *,
    validated: bool = False,
) -> SealedGenerationEntry:
    """Construct a SealedGenerationEntry with pre-built O(1) lookup tables."""
    manifest, identity, snapshot = loaded
    return SealedGenerationEntry(
        library_id=library_id,
        record_token=record_token,
        manifest_sha256=manifest.sha256,
        manifest=manifest,
        identity=identity,
        snapshot=snapshot,
        window_by_fp_occ=_index_windows(identity.expected_coverage),
        entry_by_occ_rev=_index_entries(snapshot.entries),
        identity_validated=validated,
    )


def _load_completed_with_token(
    index: Path,
    library_id: str,
    jobs: Any,
) -> tuple[Any, Any, Any, str | None]:
    from . import personal_library_publication as pub

    previous = getattr(pub._LOAD_CONTEXT, "last", None)
    pub._LOAD_CONTEXT.last = None
    try:
        manifest, identity, snapshot = pub.completed_generation_with_inventory(
            index, library_id, jobs,
        )
        loaded_meta = getattr(pub._LOAD_CONTEXT, "last", None)
        matches = bool(loaded_meta and loaded_meta[0] == manifest.sha256)
        token = loaded_meta[1] if matches else None
        return manifest, identity, snapshot, token
    finally:
        pub._LOAD_CONTEXT.last = previous


class SealedGenerationCache:
    """Bounded LRU cache of verified sealed generations keyed by live current token."""

    def __init__(
        self,
        *,
        max_entries: int = DEFAULT_GENERATION_CACHE_MAX_ENTRIES,
    ) -> None:
        self._max_entries = _validate_positive_cap(max_entries)
        self._lock = threading.RLock()
        self._entries: OrderedDict[
            tuple[str, str, str], SealedGenerationEntry
        ] = OrderedDict()
        self._active_keys: dict[str, tuple[str, str, str]] = {}
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._active_keys.clear()

    def evict_library(self, library_id: str) -> None:
        with self._lock:
            active_key = self._active_keys.pop(library_id, None)
            if active_key is not None:
                self._entries.pop(active_key, None)

    def _lookup_live(self, library_id: str, token: str) -> SealedGenerationEntry | None:
        with self._lock:
            active_key = self._active_keys.get(library_id)
            if active_key is None:
                return None
            if active_key[1] == token and active_key in self._entries:
                self._entries.move_to_end(active_key)
                self.hits += 1
                return self._entries[active_key]
            self._entries.pop(active_key, None)
            self._active_keys.pop(library_id, None)
            return None

    def _store_entry(self, entry: SealedGenerationEntry) -> SealedGenerationEntry:
        key = (entry.library_id, entry.record_token, entry.manifest_sha256)
        with self._lock:
            prior_key = self._active_keys.get(entry.library_id)
            if prior_key is not None and prior_key != key:
                self._entries.pop(prior_key, None)
            self._entries[key] = entry
            self._entries.move_to_end(key)
            self._active_keys[entry.library_id] = key
            self._trim_lru()
            return entry

    def _trim_lru(self) -> None:
        while len(self._entries) > self._max_entries:
            evicted_key, _ = self._entries.popitem(last=False)
            if self._active_keys.get(evicted_key[0]) == evicted_key:
                self._active_keys.pop(evicted_key[0], None)
            self.evictions += 1

    def _live_token(self, index: Path, library_id: str) -> str | None:
        from .personal_library_publication import current_record_token

        try:
            token = current_record_token(index, library_id)
        except Exception:
            self.evict_library(library_id)
            raise
        if token is None:
            self.evict_library(library_id)
        return token

    def _mark_validated(self, entry: SealedGenerationEntry) -> SealedGenerationEntry:
        _ensure_identity_valid(entry.identity)
        validated = replace(entry, identity_validated=True)
        key = (entry.library_id, entry.record_token, entry.manifest_sha256)
        with self._lock:
            if key in self._entries:
                self._entries[key] = validated
        return validated

    def _load_fresh(
        self,
        index: Path,
        library_id: str,
        jobs: Any,
    ) -> tuple[SealedGenerationEntry, str | None]:
        manifest, identity, snapshot, loaded_token = _load_completed_with_token(
            index, library_id, jobs,
        )
        entry = build_generation_entry(
            library_id,
            loaded_token or manifest.sha256,
            (manifest, identity, snapshot),
            validated=False,
        )
        return entry, loaded_token

    def _cache_fresh_entry(
        self,
        entry: SealedGenerationEntry,
        token: str | None,
        loaded_token: str | None,
    ) -> SealedGenerationEntry:
        with self._lock:
            self.misses += 1
        final_token = loaded_token or token
        if final_token is None:
            return entry
        if final_token != entry.record_token:
            entry = replace(entry, record_token=final_token)
        return self._store_entry(entry)

    def get_or_load_for_search(
        self,
        index: Path,
        library_id: str,
        jobs: Any,
    ) -> SealedGenerationEntry:
        """Verify live current token first; return cached O(1) entry for search."""
        token = self._live_token(index, library_id)
        cached = self._lookup_live(library_id, token) if token is not None else None
        if cached is not None:
            return cached
        entry, loaded_token = self._load_fresh(index, library_id, jobs)
        return self._cache_fresh_entry(entry, token, loaded_token)

    def get_or_load(
        self,
        index: Path,
        library_id: str,
        jobs: Any,
    ) -> SealedGenerationEntry:
        """Verify live token and production identity; return cached O(1) entry."""
        entry = self.get_or_load_for_search(index, library_id, jobs)
        if not entry.identity_validated:
            return self._mark_validated(entry)
        return entry


def _parse_finite_floats(vector: Sequence[object]) -> tuple[float, ...] | None:
    floats: list[float] = []
    for item in vector:
        if type(item) not in (int, float) or not math.isfinite(item):
            return None
        floats.append(float(item))
    return tuple(floats)


def _validated_unit_vector(vector: object) -> tuple[float, ...] | None:
    if type(vector) not in (list, tuple) or not vector:
        return None
    floats = _parse_finite_floats(vector)
    if floats is None:
        return None
    norm = math.sqrt(sum(val * val for val in floats))
    if not math.isclose(norm, 1.0, rel_tol=0.0, abs_tol=1e-6):
        return None
    return floats


def _release_identity_key(client: Any) -> str:
    release = getattr(client, "_release", None)
    if release is None:
        return f"client:{type(client).__qualname__}"
    to_wire = getattr(release, "to_wire", None)
    if callable(to_wire):
        raw = json.dumps(
            to_wire(), sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return hashlib.sha256(repr(release).encode("utf-8")).hexdigest()


class QueryVectorCache:
    """Bounded in-memory LRU of validated L2-normalized query vectors."""

    def __init__(
        self,
        *,
        max_entries: int = DEFAULT_QUERY_VECTOR_CACHE_MAX_ENTRIES,
    ) -> None:
        self._max_entries = _validate_positive_cap(max_entries)
        self._lock = threading.RLock()
        self._entries: OrderedDict[tuple[str, str], tuple[float, ...]] = OrderedDict()
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def get(
        self,
        profile_release_id: str,
        query_sha256: str,
    ) -> tuple[float, ...] | None:
        key = (profile_release_id, query_sha256)
        with self._lock:
            vector = self._entries.get(key)
            if vector is None:
                self.misses += 1
                return None
            self._entries.move_to_end(key)
            self.hits += 1
            return vector

    def put(
        self,
        profile_release_id: str,
        query_sha256: str,
        vector: Sequence[float],
    ) -> bool:
        validated = _validated_unit_vector(vector)
        if validated is None:
            return False
        key = (profile_release_id, query_sha256)
        with self._lock:
            self._entries[key] = validated
            self._entries.move_to_end(key)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
                self.evictions += 1
            return True


def _is_single_query(texts: object) -> bool:
    return (
        type(texts) in (list, tuple)
        and len(texts) == 1
        and type(texts[0]) is str
    )


class CachingModelClient:
    """MCP model client wrapper with bounded in-memory query-vector LRU."""

    def __init__(self, client: Any, cache: QueryVectorCache | None = None) -> None:
        self._client = client
        self._cache = cache if cache is not None else QueryVectorCache()

    @property
    def query_cache(self) -> QueryVectorCache:
        return self._cache

    def unwrap_client(self) -> Any:
        return self._client

    def clear_cache(self) -> None:
        self._cache.clear()

    def close(self) -> None:
        self._cache.clear()
        close_fn = getattr(self._client, "close", None)
        if callable(close_fn):
            close_fn()

    def embed_texts(
        self,
        texts: Sequence[str],
        *,
        timeout: float = 10,
    ) -> list[list[float]]:
        if not _is_single_query(texts):
            return self._client.embed_texts(texts, timeout=timeout)
        release_id = _release_identity_key(self._client)
        query_sha256 = hashlib.sha256(texts[0].encode("utf-8")).hexdigest()
        cached = self._cache.get(release_id, query_sha256)
        if cached is not None:
            return [list(cached)]
        vectors = self._client.embed_texts(texts, timeout=timeout)
        if type(vectors) is list and len(vectors) == 1:
            self._cache.put(release_id, query_sha256, vectors[0])
        return vectors

    def __getattr__(self, name: str) -> Any:
        return getattr(self._client, name)
