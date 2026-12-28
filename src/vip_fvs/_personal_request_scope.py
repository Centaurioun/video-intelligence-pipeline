"""Request-scoped O(1) generation cache and session-bound review-ref registry."""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import threading
from typing import Any

DEFAULT_REVIEW_REF_CAPACITY = 2048


@dataclass(frozen=True)
class WindowLookupKey:
    """Composite locator for one window occurrence within a sealed generation."""

    library_id: str
    generation_id: str
    occurrence_id: str
    window_fingerprint: str


@dataclass(frozen=True)
class GenerationIndex:
    """Single-load sealed generation snapshot with O(1) window lookup maps."""

    library_id: str
    item: Any
    manifest: Any
    identity: Any
    snapshot: Any
    record_token: str | None
    entries_by_key: dict[tuple[str, str], Any]
    window_map: dict[tuple[str, str], tuple[int, dict[str, Any], dict[str, Any], Any]]


@dataclass(frozen=True)
class ReviewRefRecord:
    """Session-scoped metadata binding an opaque review_ref to a sealed window."""

    review_ref: str
    session_id: str
    library_id: str
    generation: str
    occurrence_id: str
    window_fingerprint: str
    english_query: str
    hit: dict[str, Any]


def compute_review_ref(key: WindowLookupKey, english_query: str) -> str:
    """Compute the deterministic 32-hex review_ref for a shortlist hit."""
    payload = [
        key.library_id,
        key.generation_id,
        key.occurrence_id,
        key.window_fingerprint,
        english_query,
    ]
    return hashlib.sha256(json.dumps(payload).encode()).hexdigest()[:32]


def _build_window_map(
    identity: Any,
    entries_by_key: dict[tuple[str, str], Any],
) -> dict[tuple[str, str], tuple[int, dict[str, Any], dict[str, Any], Any]]:
    mapping: dict[tuple[str, str], tuple[int, dict[str, Any], dict[str, Any], Any]] = {}
    for row_idx, window in enumerate(identity.expected_coverage):
        wfp = window["window_fingerprint"]
        for binding in window["occurrence_bindings"]:
            occ = binding["occurrence_id"]
            entry = entries_by_key.get((occ, binding["source_revision_id"]))
            mapping.setdefault((wfp, occ), (row_idx, window, binding, entry))
    return mapping


def _validate_generation_identity(identity: Any) -> None:
    generation = getattr(identity, "generation", None)
    if isinstance(generation, dict) and generation.get("qualification_mode") == "SYNTHETIC":
        return
    from .personal_production import validate_identity

    validate_identity(identity)


def _load_generation_with_token(service: Any, library_id: str) -> tuple[Any, Any, Any, str | None]:
    from .personal_library_publication import _LOAD_CONTEXT, completed_generation_with_inventory

    previous = getattr(_LOAD_CONTEXT, "last", None)
    _LOAD_CONTEXT.last = None
    try:
        manifest, identity, snapshot = completed_generation_with_inventory(
            service.index, library_id, service.jobs,
        )
        loaded = getattr(_LOAD_CONTEXT, "last", None)
        token = loaded[1] if loaded is not None and loaded[0] == manifest.sha256 else None
        return manifest, identity, snapshot, token
    finally:
        _LOAD_CONTEXT.last = previous


class RequestGenerationScope:
    """Request-local cache ensuring <=1 restore and <=1 generation load per library."""

    def __init__(self, service: Any) -> None:
        self.service = service
        self._items: dict[str, Any] = {}
        self._restored: dict[str, bool] = {}
        self._generations: dict[str, GenerationIndex] = {}
        self._roots: dict[str, Any] = {}
        self.query_vector_cache: dict[tuple[Any, ...], tuple[Any, float]] = {}

    def get_item(self, library_id: str) -> Any:
        item = self._items.get(library_id)
        if item is None:
            try:
                item = self.service.registry.get(library_id)
            except KeyError as exc:
                raise ValueError("LIBRARY_NOT_FOUND") from exc
            self._items[library_id] = item
        return item

    def ensure_restored(self, library_id: str) -> tuple[Any, bool]:
        item = self.get_item(library_id)
        restored = self._restored.get(library_id)
        if restored is None:
            restored = bool(self.service.restore(item))
            self._restored[library_id] = restored
        return item, restored

    def _resolve_item(self, library_id: str, require_online: bool) -> Any:
        if not require_online:
            return self.get_item(library_id)
        item, restored = self.ensure_restored(library_id)
        if not restored:
            raise ValueError("LIBRARY_OFFLINE")
        return item

    def load_generation(self, library_id: str, *, require_online: bool = False) -> GenerationIndex:
        item = self._resolve_item(library_id, require_online)
        cached = self._generations.get(library_id)
        if cached is not None:
            return cached
        manifest, identity, snapshot, token = _load_generation_with_token(self.service, library_id)
        _validate_generation_identity(identity)
        entries_by_key = {(e.occurrence_id, e.source_revision_id): e for e in snapshot.entries}
        window_map = _build_window_map(identity, entries_by_key)
        gen = GenerationIndex(
            library_id=library_id,
            item=item,
            manifest=manifest,
            identity=identity,
            snapshot=snapshot,
            record_token=token,
            entries_by_key=entries_by_key,
            window_map=window_map,
        )
        self._generations[library_id] = gen
        return gen

    def pinned_root(self, library_id: str) -> Any:
        cached = self._roots.get(library_id)
        if cached is not None:
            return cached
        from .personal_library_inventory import InventoryRoot

        item, restored = self.ensure_restored(library_id)
        if not restored:
            raise ValueError("LIBRARY_OFFLINE")
        root = InventoryRoot.create(Path(item.root_path), item.library_id)
        if not os.path.samestat(root._selected, self.service._roots[root.path]):
            raise ValueError("LIBRARY_OFFLINE")
        self._roots[library_id] = root
        return root

    def lookup_window(
        self,
        key: WindowLookupKey,
        *,
        stale_code: str = "STALE_GENERATION",
        missing_code: str = "WINDOW_REFERENCE_NOT_FOUND",
    ) -> tuple[GenerationIndex, int, dict[str, Any], dict[str, Any], Any]:
        gen = self.load_generation(key.library_id, require_online=True)
        if gen.manifest.sha256 != key.generation_id:
            raise ValueError(stale_code)
        found = gen.window_map.get((key.window_fingerprint, key.occurrence_id))
        if found is None:
            raise ValueError(missing_code)
        row_idx, window, binding, entry = found
        return gen, row_idx, window, binding, entry

    def resolve_preview_window(self, key: WindowLookupKey) -> tuple[Any, Any, Any, dict[str, Any], dict[str, Any], Any]:
        gen, _row_idx, window, binding, entry = self.lookup_window(
            key,
            stale_code="STALE_PREVIEW_GENERATION",
            missing_code="PREVIEW_WINDOW_NOT_FOUND",
        )
        root = self.pinned_root(key.library_id)
        if entry is None:
            raise ValueError("PREVIEW_SOURCE_UNAVAILABLE")
        return root, gen.manifest, gen.identity, window, binding, entry


class ReviewRefRegistry:
    """Thread-safe bounded registry mapping (session_id, review_ref) to sealed hits."""

    def __init__(self, max_entries: int = DEFAULT_REVIEW_REF_CAPACITY) -> None:
        self._max_entries = max_entries
        self._lock = threading.Lock()
        self._records: OrderedDict[tuple[str, str], ReviewRefRecord] = OrderedDict()

    def record_hits(self, session_id: str, english_query: str, hits: list[dict[str, Any]]) -> None:
        with self._lock:
            for hit in hits:
                self._insert_locked(session_id, english_query, hit)

    def _insert_locked(self, session_id: str, english_query: str, hit: dict[str, Any]) -> None:
        ref = hit.get("review_ref")
        if type(ref) is not str or len(ref) != 32:
            return
        key = (session_id, ref)
        record = ReviewRefRecord(
            review_ref=ref,
            session_id=session_id,
            library_id=str(hit["library_id"]),
            generation=str(hit["generation"]),
            occurrence_id=str(hit["occurrence_id"]),
            window_fingerprint=str(hit["window_fingerprint"]),
            english_query=english_query,
            hit=dict(hit),
        )
        self._records[key] = record
        self._records.move_to_end(key)
        while len(self._records) > self._max_entries:
            self._records.popitem(last=False)

    def _lookup_all_locked(self, session_id: str, reviewed_refs: list[str]) -> list[ReviewRefRecord] | None:
        found: list[ReviewRefRecord] = []
        for ref in reviewed_refs:
            record = self._records.get((session_id, ref))
            if record is None:
                return None
            found.append(record)
        return found

    def lookup_all(self, session_id: str, reviewed_refs: list[str]) -> list[ReviewRefRecord] | None:
        with self._lock:
            return self._lookup_all_locked(session_id, reviewed_refs)


def build_query_cache_ctx(
    query_vector_cache: dict | None,
    client: Any,
    identity: Any,
    dim: int,
) -> tuple[dict, tuple[Any, ...]] | None:
    """Build a profile-bound cache context for query text embeddings."""
    if query_vector_cache is None:
        return None
    profile_key = (
        id(client),
        identity.generation["qualification_mode"],
        identity.video_space_id,
        identity.video_policy_id,
        identity.runtime_identity,
        int(dim),
    )
    return query_vector_cache, profile_key


def _validate_query_vector(text: Any, norm: float, dim: int) -> None:
    import numpy as np

    if text.shape != (1, dim) or not np.isfinite(text).all():
        raise ValueError("QUERY_VECTOR_INVALID")
    if not np.isclose(norm, 1.0, atol=1e-6):
        raise ValueError("QUERY_VECTOR_INVALID")


def cached_query_embedding(
    client: Any,
    query: str,
    dim: int,
    cache_ctx: tuple[dict, tuple[Any, ...]] | None = None,
) -> tuple[Any, float]:
    """Compute or reuse an L2-normalized query vector bound to the model profile."""
    import numpy as np

    if cache_ctx is not None:
        cached = cache_ctx[0].get((cache_ctx[1], query))
        if cached is not None:
            return cached
    text = np.asarray(client.embed_texts([query], timeout=10), dtype=np.float64)
    norm = float(np.linalg.norm(text))
    _validate_query_vector(text, norm, dim)
    text.setflags(write=False)
    entry = (text, norm)
    if cache_ctx is not None:
        cache_ctx[0][(cache_ctx[1], query)] = entry
    return entry
