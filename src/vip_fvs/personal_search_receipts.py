"""Server-owned search hit receipt attribution and collection provenance helpers."""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import hashlib
import math
import secrets
import threading


@dataclass(frozen=True)
class _StagedSearchAttribution:
    """Immutable server-owned attribution bound to one returned search hit."""

    receipt_id: str
    library_id: str
    generation: str
    generation_id: str
    compatibility_sha256: str
    original_query: str
    query_id: str
    query_sha256: str
    occurrence_id: str
    source_revision_id: str
    window_fingerprint: str
    start_pts: int
    end_pts_exclusive: int
    timebase_num: int
    timebase_den: int
    rank: int
    score: float


def _nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _valid_finite_score(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _valid_hit_timing(hit: dict) -> bool:
    return all(
        type(hit.get(key)) is int
        for key in ("start_pts", "end_pts_exclusive", "timebase_num", "timebase_den")
    )


@dataclass(frozen=True)
class _SearchResultHeader:
    library_id: str
    generation: str
    generation_id: str
    compatibility_sha256: str
    original_query: str
    query_id: str
    query_sha256: str


def _parse_search_result_header(query: str, result: dict) -> _SearchResultHeader | None:
    if type(query) is not str or not query.strip():
        return None
    fields = tuple(
        result.get(k)
        for k in ("library_id", "generation", "query_id", "query_sha256", "generation_id", "compatibility_sha256")
    )
    if not all(_nonempty_str(v) for v in fields) or not isinstance(result.get("hits"), list):
        return None
    library_id, generation, query_id, query_sha256, generation_id, compatibility_sha256 = fields
    expected_q_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
    if (query_sha256, query_id) != (expected_q_sha, f"q-{expected_q_sha[:16]}"):
        return None
    return _SearchResultHeader(
        library_id=library_id,
        generation=generation,
        generation_id=generation_id,
        compatibility_sha256=compatibility_sha256,
        original_query=query,
        query_id=query_id,
        query_sha256=query_sha256,
    )


def _valid_staged_hit(hit: object) -> bool:
    if not isinstance(hit, dict):
        return False
    id_fields = (hit.get("occurrence_id"), hit.get("source_revision_id"), hit.get("window_fingerprint"))
    rank = hit.get("rank")
    return (
        all(_nonempty_str(v) for v in id_fields)
        and _valid_hit_timing(hit)
        and type(rank) is int
        and rank >= 1
        and _valid_finite_score(hit.get("score"))
    )


def _build_hit_attribution(hit: dict, header: _SearchResultHeader) -> _StagedSearchAttribution | None:
    if not _valid_staged_hit(hit):
        return None
    return _StagedSearchAttribution(
        receipt_id=f"sr-{secrets.token_hex(24)}",
        library_id=header.library_id,
        generation=header.generation,
        generation_id=header.generation_id,
        compatibility_sha256=header.compatibility_sha256,
        original_query=header.original_query,
        query_id=header.query_id,
        query_sha256=header.query_sha256,
        occurrence_id=hit["occurrence_id"],
        source_revision_id=hit["source_revision_id"],
        window_fingerprint=hit["window_fingerprint"],
        start_pts=hit["start_pts"],
        end_pts_exclusive=hit["end_pts_exclusive"],
        timebase_num=hit["timebase_num"],
        timebase_den=hit["timebase_den"],
        rank=hit["rank"],
        score=float(hit["score"]),
    )


class _SearchHitReceiptStore:
    """Thread-safe bounded store of opaque server-minted search hit receipts."""

    def __init__(self, *, max_entries: int = 2048) -> None:
        self._max_entries = max_entries
        self._lock = threading.Lock()
        self._receipts: OrderedDict[str, _StagedSearchAttribution] = OrderedDict()

    def stage_search_result(self, query: str, result: dict) -> None:
        header = _parse_search_result_header(query, result)
        if header is None:
            return
        with self._lock:
            self._evict_library_locked(header.library_id)
            for hit in result["hits"]:
                self._record_hit_locked(hit, header)

    def _record_hit_locked(self, hit: dict, header: _SearchResultHeader) -> None:
        attribution = _build_hit_attribution(hit, header)
        if attribution is None:
            return
        self._receipts[attribution.receipt_id] = attribution
        self._receipts.move_to_end(attribution.receipt_id)
        hit["search_receipt"] = attribution.receipt_id
        while len(self._receipts) > self._max_entries:
            self._receipts.popitem(last=False)

    def resolve_receipt(self, receipt_id: str) -> _StagedSearchAttribution | None:
        if not _nonempty_str(receipt_id):
            return None
        with self._lock:
            return self._receipts.get(receipt_id)

    def clear_library(self, library_id: str) -> None:
        with self._lock:
            self._evict_library_locked(library_id)

    def _evict_library_locked(self, library_id: str) -> None:
        stale = [rid for rid, entry in self._receipts.items() if entry.library_id == library_id]
        for rid in stale:
            self._receipts.pop(rid, None)


def _binding_matches_hit_key(binding: dict, hit_key: object) -> bool:
    return (
        binding.get("occurrence_id") == hit_key.occurrence_id
        and binding.get("source_revision_id") == hit_key.source_revision_id
    )


def _window_has_hit_binding(window: dict, hit_key: object) -> bool:
    if window.get("window_fingerprint") != hit_key.window_fingerprint:
        return False
    return any(_binding_matches_hit_key(b, hit_key) for b in window.get("occurrence_bindings", ()))


def _identity_has_window_binding(identity: object, hit_key: object) -> bool:
    coverage = getattr(identity, "expected_coverage", ()) or ()
    return any(_window_has_hit_binding(window, hit_key) for window in coverage)


def _single_match(matches: list[str]) -> str | None:
    return matches[0] if len(matches) == 1 else None


def _legacy_personal_library_id(hit_key: object) -> str | None:
    if isinstance(hit_key, dict):
        library_id = hit_key.get("library_id")
        return library_id if _nonempty_str(library_id) else None
    query_id = getattr(hit_key, "query_id", "")
    if isinstance(query_id, str) and query_id.startswith("personal:"):
        return query_id[len("personal:"):] or None
    return None


def _classify_library_for_hit_key(service: object, library_id: str, hit_key: object) -> str | None:
    from .personal_library_publication import completed_generation

    try:
        manifest, identity = completed_generation(service.index, library_id, service.jobs)
    except Exception:
        return None
    if manifest.sha256 == hit_key.snapshot_sha256 or getattr(identity, "video_generation_id", None) == hit_key.generation_id:
        return "direct"
    return "fallback" if _identity_has_window_binding(identity, hit_key) else None


def _scan_registry_matches(service: object, list_fn, hit_key: object) -> str | None:
    direct_matches: list[str] = []
    fallback_matches: list[str] = []
    for item in list_fn():
        kind = _classify_library_for_hit_key(service, item.library_id, hit_key)
        if kind == "direct":
            direct_matches.append(item.library_id)
        elif kind == "fallback":
            fallback_matches.append(item.library_id)
    return _single_match(direct_matches) if direct_matches else _single_match(fallback_matches)


def _resolve_personal_library_id(service: object, hit_key: object) -> str | None:
    """Resolve library_id from a canonical HitKey or legacy dict hit_key."""
    from .media_presentation_contracts import HitKey

    if isinstance(hit_key, dict):
        return _legacy_personal_library_id(hit_key)
    if not isinstance(hit_key, HitKey):
        return None
    legacy = _legacy_personal_library_id(hit_key)
    if legacy is not None:
        return legacy
    list_fn = getattr(service.registry, "libraries", None) or getattr(service.registry, "list", None)
    return _scan_registry_matches(service, list_fn, hit_key) if callable(list_fn) else None


_REQUIRED_HIT_FIELDS = frozenset({
    "library_id", "generation", "occurrence_id", "window_fingerprint",
    "score", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
})


def _validate_hit_dict_fields(hit: dict) -> tuple[str, str, str, str]:
    if not _REQUIRED_HIT_FIELDS.issubset(hit):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    ids = (hit["library_id"], hit["generation"], hit["occurrence_id"], hit["window_fingerprint"])
    valid = all(_nonempty_str(v) for v in ids) and _valid_hit_timing(hit) and _valid_finite_score(hit["score"])
    if not valid:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return ids


def _window_timing_tuple(mapping: dict) -> tuple[int, int, int, int]:
    return (
        int(mapping["start_pts"]),
        int(mapping["end_pts_exclusive"]),
        int(mapping["timebase_num"]),
        int(mapping["timebase_den"]),
    )


def _find_window_binding(identity: object, window_fingerprint: str, occurrence_id: str):
    for row_idx, window in enumerate(identity.expected_coverage):
        if window["window_fingerprint"] != window_fingerprint:
            continue
        binding = next(
            (b for b in window["occurrence_bindings"] if b["occurrence_id"] == occurrence_id),
            None,
        )
        if binding is not None:
            return row_idx, window, binding
    raise ValueError("WINDOW_REFERENCE_NOT_FOUND")


def _match_sealed_window(identity: object, snapshot: object, hit: dict):
    row_idx, window, binding = _find_window_binding(identity, hit["window_fingerprint"], hit["occurrence_id"])
    if _window_timing_tuple(hit) != _window_timing_tuple(window):
        raise ValueError("WINDOW_TIMING_MISMATCH")
    entries_by_key = {(e.occurrence_id, e.source_revision_id): e for e in snapshot.entries}
    entry = entries_by_key.get((binding["occurrence_id"], binding["source_revision_id"]))
    if entry is None:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    return row_idx, window, binding, entry


def _verify_optional_hit_provenance(hit: dict, attribution: _StagedSearchAttribution) -> None:
    checks = (
        ("query", attribution.original_query),
        ("query_id", attribution.query_id),
        ("query_sha256", attribution.query_sha256),
        ("generation_id", attribution.generation_id),
        ("compatibility_sha256", attribution.compatibility_sha256),
    )
    for field_name, expected in checks:
        value = hit.get(field_name)
        if value is None:
            continue
        if (type(value), value) != (str, expected):
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")


@dataclass(frozen=True)
class _LiveReceiptContext:
    library_id: str
    generation: str
    generation_id: str
    compatibility_sha256: str
    window: dict
    binding: dict


def _attribution_matches_context(attribution: _StagedSearchAttribution, ctx: _LiveReceiptContext) -> bool:
    expected_q_sha = hashlib.sha256(attribution.original_query.encode("utf-8")).hexdigest()
    actual = (
        attribution.library_id,
        attribution.generation,
        attribution.generation_id,
        attribution.compatibility_sha256,
        attribution.occurrence_id,
        attribution.source_revision_id,
        attribution.window_fingerprint,
        attribution.start_pts,
        attribution.end_pts_exclusive,
        attribution.timebase_num,
        attribution.timebase_den,
        attribution.query_sha256,
        attribution.query_id,
    )
    expected = (
        ctx.library_id,
        ctx.generation,
        ctx.generation_id,
        ctx.compatibility_sha256,
        ctx.binding["occurrence_id"],
        ctx.binding["source_revision_id"],
        ctx.window["window_fingerprint"],
        *_window_timing_tuple(ctx.window),
        expected_q_sha,
        f"q-{expected_q_sha[:16]}",
    )
    return actual == expected


def _verify_search_receipt(service: object, hit: dict, ctx: _LiveReceiptContext) -> _StagedSearchAttribution:
    receipt_id = hit.get("search_receipt")
    resolver = getattr(service, "resolve_search_receipt", None)
    attribution = resolver(receipt_id) if callable(resolver) and _nonempty_str(receipt_id) else None
    if type(attribution) is not _StagedSearchAttribution or not _attribution_matches_context(attribution, ctx):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
    _verify_optional_hit_provenance(hit, attribution)
    return attribution
