"""Ephemeral, strictly request-scoped execution context for Personal MCP workflows."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import math
from typing import Any


@dataclass
class CachedGeneration:
    """Request-scoped verified generation plus O(1) lookup maps."""

    manifest: Any
    identity: Any
    snapshot: Any
    entries_by_key: dict[tuple[str, str], Any]
    coverage_by_key: dict[tuple[str, str], tuple[tuple[int, dict[str, Any], dict[str, Any]], ...]]
    record_token: str | None = None
    identity_validated: bool = False


def _is_synthetic(identity: object) -> bool:
    generation = getattr(identity, "generation", None)
    return isinstance(generation, dict) and generation.get("qualification_mode") == "SYNTHETIC"


def _validate_non_synthetic(identity: object) -> None:
    if not _is_synthetic(identity):
        from .personal_production import validate_identity
        validate_identity(identity)


def _add_window_coverage(
    buckets: dict[tuple[str, str], list[tuple[int, dict[str, Any], dict[str, Any]]]],
    row_idx: int,
    window: dict[str, Any],
) -> None:
    wf = window["window_fingerprint"]
    for binding in window["occurrence_bindings"]:
        buckets.setdefault((wf, binding["occurrence_id"]), []).append((row_idx, window, binding))


def _build_coverage_index(
    expected_coverage: Any,
) -> dict[tuple[str, str], tuple[tuple[int, dict[str, Any], dict[str, Any]], ...]]:
    buckets: dict[tuple[str, str], list[tuple[int, dict[str, Any], dict[str, Any]]]] = {}
    for row_idx, window in enumerate(expected_coverage):
        _add_window_coverage(buckets, row_idx, window)
    return {key: tuple(items) for key, items in buckets.items()}


def build_cached_generation(
    manifest: Any,
    identity: Any,
    snapshot: Any,
    record_token: str | None = None,
) -> CachedGeneration:
    """Build O(1) lookup maps for snapshot.entries and identity.expected_coverage."""
    entries_by_key = {
        (e.occurrence_id, e.source_revision_id): e for e in snapshot.entries
    }
    return CachedGeneration(
        manifest=manifest,
        identity=identity,
        snapshot=snapshot,
        entries_by_key=entries_by_key,
        coverage_by_key=_build_coverage_index(identity.expected_coverage),
        record_token=record_token,
    )


@dataclass
class PersonalRequestContext:
    """Ephemeral per-request cache discarded immediately when the MCP call exits."""

    generations: dict[str, CachedGeneration] = field(default_factory=dict)
    restored: dict[str, bool] = field(default_factory=dict)
    query_vectors: dict[tuple[Any, ...], Any] = field(default_factory=dict)

    def restore(self, service: Any, item: Any) -> bool:
        """Call service.restore(item) at most once per library_id in this request."""
        cached = self.restored.get(item.library_id)
        if cached is not None:
            return cached
        ok = bool(service.restore(item))
        self.restored[item.library_id] = ok
        return ok

    def load_generation(
        self,
        index: Any,
        library_id: str,
        jobs: Any,
        *,
        validate_non_synthetic: bool = False,
    ) -> CachedGeneration:
        """Load and cache a library's sealed generation at most once per request."""
        cached = self.generations.get(library_id)
        if cached is None:
            from . import personal_library_publication as pub
            manifest, identity, snapshot, token = (
                pub._completed_generation_with_inventory_and_token(index, library_id, jobs)
            )
            cached = build_cached_generation(manifest, identity, snapshot, token)
            self.generations[library_id] = cached
        if validate_non_synthetic and not cached.identity_validated:
            _validate_non_synthetic(cached.identity)
            cached.identity_validated = True
        return cached


def _require_nonempty_str(value: object) -> str:
    if type(value) is not str or not value:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return value


def _require_int_field(hit: dict[str, Any], key: str) -> int:
    value = hit[key]
    if type(value) is not int:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return value


def _validate_hit_identity_fields(hit: dict[str, Any]) -> tuple[str, str, str, str]:
    required = {
        "library_id", "generation", "occurrence_id", "window_fingerprint",
        "score", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    }
    if not required.issubset(hit):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return (
        _require_nonempty_str(hit["library_id"]),
        _require_nonempty_str(hit["generation"]),
        _require_nonempty_str(hit["occurrence_id"]),
        _require_nonempty_str(hit["window_fingerprint"]),
    )


def _validate_timebase(num: int, den: int) -> None:
    if num <= 0 or den <= 0:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    if math.gcd(num, den) != 1:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")


def _validate_hit_timing(hit: dict[str, Any]) -> None:
    start_pts = _require_int_field(hit, "start_pts")
    end_pts = _require_int_field(hit, "end_pts_exclusive")
    tb_num = _require_int_field(hit, "timebase_num")
    tb_den = _require_int_field(hit, "timebase_den")
    _validate_timebase(tb_num, tb_den)
    if end_pts <= start_pts:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")


def _validate_hit_timing_and_score(hit: dict[str, Any]) -> float:
    _validate_hit_timing(hit)
    score_raw = hit["score"]
    if type(score_raw) not in (int, float) or not math.isfinite(score_raw):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return float(score_raw)


def _validate_query_text(raw_query: object, max_chars: int) -> str:
    text = _require_nonempty_str(raw_query)
    if "\x00" in text:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    original_query = text.strip()
    if not 1 <= len(original_query) <= max_chars:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return original_query


def _validate_rank(rank_raw: object) -> int:
    if type(rank_raw) is not int or not 1 <= rank_raw <= (1 << 63) - 1:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return rank_raw


def _validate_evidence_class(evidence_class: object) -> str:
    from .collections import _EVIDENCE_CLASSES

    if type(evidence_class) is not str or evidence_class not in _EVIDENCE_CLASSES:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return evidence_class


def _validate_hit_query_metadata(hit: dict[str, Any]) -> tuple[str, int, str]:
    from .collections import MAX_WINDOW_QUERY_CHARS

    original_query = _validate_query_text(hit.get("query"), MAX_WINDOW_QUERY_CHARS)
    rank_raw = _validate_rank(hit.get("rank"))
    evidence_class = _validate_evidence_class(hit.get("evidence_class"))
    return original_query, rank_raw, evidence_class


def _load_library_for_save(
    service: Any,
    library_id: str,
    request_context: PersonalRequestContext,
) -> CachedGeneration:
    try:
        item = service.registry.get(library_id)
    except KeyError as exc:
        raise ValueError("LIBRARY_NOT_FOUND") from exc
    if not request_context.restore(service, item):
        raise ValueError("LIBRARY_OFFLINE")
    return request_context.load_generation(
        service.index, library_id, service.jobs, validate_non_synthetic=True,
    )


def _match_window_timing(hit: dict[str, Any], window: dict[str, Any]) -> None:
    keys = ("start_pts", "end_pts_exclusive", "timebase_num", "timebase_den")
    if any(int(hit[k]) != int(window[k]) for k in keys):
        raise ValueError("WINDOW_TIMING_MISMATCH")


def _check_source_revision(hit: dict[str, Any], binding: dict[str, Any]) -> None:
    target_rev = hit.get("source_revision_id")
    if target_rev is not None and binding["source_revision_id"] != target_rev:
        raise ValueError("SOURCE_REVISION_DRIFT")


def _resolve_verified_hit_entry(
    cached: CachedGeneration,
    hit: dict[str, Any],
    lookup_key: tuple[str, str],
) -> tuple[int, dict[str, Any], dict[str, Any], Any]:
    matches = cached.coverage_by_key.get(lookup_key)
    if not matches:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    row_idx, window, binding = matches[0]
    _check_source_revision(hit, binding)
    _match_window_timing(hit, window)
    entry = cached.entries_by_key.get((binding["occurrence_id"], binding["source_revision_id"]))
    if entry is None:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    return row_idx, window, binding, entry


def verify_hit_dict(
    service: Any,
    hit: dict[str, Any],
    request_context: PersonalRequestContext,
) -> Any:
    """Verify a hit dict against the library's sealed generation using O(1) maps."""
    from .collections import VerifiedWindowReference
    from .media_presentation_contracts import HitKey

    library_id, generation, occurrence_id, window_fingerprint = _validate_hit_identity_fields(hit)
    score = _validate_hit_timing_and_score(hit)
    cached = _load_library_for_save(service, library_id, request_context)
    if cached.manifest.sha256 != generation:
        raise ValueError("STALE_GENERATION")
    row_idx, window, binding, entry = _resolve_verified_hit_entry(
        cached, hit, (window_fingerprint, occurrence_id),
    )
    original_query, rank_raw, evidence_class = _validate_hit_query_metadata(hit)
    query_sha256 = hashlib.sha256(original_query.encode("utf-8")).hexdigest()
    hit_key = HitKey(
        query_id=f"personal:{library_id}",
        query_sha256=query_sha256,
        snapshot_sha256=cached.manifest.sha256,
        compatibility_sha256=cached.identity.video_generation_id,
        generation_id=cached.manifest.sha256,
        revision_id=cached.identity.video_revision_id,
        row_id=int(row_idx),
        expected_ordinal=int(window.get("expected_ordinal", row_idx)),
        window_fingerprint=window["window_fingerprint"],
        occurrence_id=binding["occurrence_id"],
        source_revision_id=binding["source_revision_id"],
        source_sha256=entry.sha256,
        stream_index=int(window["stream_index"]),
        start_pts=int(window["start_pts"]),
        end_pts_exclusive=int(window["end_pts_exclusive"]),
        timebase_num=int(window["timebase_num"]),
        timebase_den=int(window["timebase_den"]),
    )
    return VerifiedWindowReference(
        hit_key=hit_key,
        original_query=original_query,
        original_rank=rank_raw,
        score=score,
        evidence_class=evidence_class,
    )
