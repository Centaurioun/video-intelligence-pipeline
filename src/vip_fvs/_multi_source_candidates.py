"""Candidate assembly and collection helpers for multi-source retrieval."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from typing import Any, Literal

from ._manifest_binding import CallScopedOccurrenceCache
from ._multi_source_hit_binding import (
    bind_hit,
    bind_hit_at_location,
    match_manifest_entries,
    require_hit_sha256,
    resolve_hit_stream_attribution,
    resolve_manifest_stream,
    resolve_verified_occurrences,
)
from ._multi_source_locations import extract_hit_locations
from ._multi_source_validation import (
    ValidatedHitTiming,
    hit_thumbnail,
    validate_hit_timing,
)
from .source_adapter import SourceManifestEntry


@dataclass(frozen=True)
class RetrievalContext:
    """Shared generation, lookup, and candidate constructor context."""

    generation_id: str
    space_id: str
    lookup: Any
    candidate_cls: type[Any]
    interval_resolver: Any = None


@dataclass(frozen=True)
class PreparedHit:
    """Validated per-hit fields ready to bind onto manifest entries."""

    hit: object
    query: str
    timing: ValidatedHitTiming
    timestamp_human: str
    thumbnail_status: str
    thumbnail_path: str | None
    selected_stream_index: int | None
    stream_attribution_state: Literal["VERIFIED", "UNESTABLISHED"]


def candidate_sort_key(cand: Any) -> tuple[Any, ...]:
    return (
        -cand.score,
        cand.source_sha256.encode("utf-8"),
        Fraction(cand.source_sample_pts * cand.source_timebase_num, cand.source_timebase_den),
        cand.revision_id.encode("utf-8"),
        cand.source_path.encode("utf-8"),
        cand.row_id if cand.row_id is not None else -1,
    )


def _prepare_hit(
    text: str,
    hit: object,
    timing: ValidatedHitTiming,
    manifest_stream: int,
) -> PreparedHit:
    sel_stream, stream_state = resolve_hit_stream_attribution(hit, manifest_stream)
    thumb_status, thumb_path = hit_thumbnail(hit)
    return PreparedHit(
        hit=hit,
        query=text,
        timing=timing,
        timestamp_human=str(getattr(hit, "timestamp_human", "")),
        thumbnail_status=thumb_status,
        thumbnail_path=thumb_path,
        selected_stream_index=sel_stream,
        stream_attribution_state=stream_state,
    )


def _resolve_interval(
    prepared: PreparedHit,
    entry: SourceManifestEntry,
    ctx: RetrievalContext,
    occ_id: str | None,
    occ_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"],
) -> Any:
    if ctx.interval_resolver is None:
        return None
    return ctx.interval_resolver(
        prepared.hit,
        entry,
        generation_id=ctx.generation_id,
        space_id=ctx.space_id,
        occurrence_id=occ_id,
        occurrence_state=occ_state,
        stream_index=prepared.selected_stream_index,
        stream_state=prepared.stream_attribution_state,
    )


def _build_candidate(
    prepared: PreparedHit,
    entry: SourceManifestEntry,
    ctx: RetrievalContext,
    occ_id: str | None,
    occ_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"],
) -> Any:
    timing = prepared.timing
    interval = _resolve_interval(prepared, entry, ctx, occ_id, occ_state)
    return ctx.candidate_cls(
        query=prepared.query,
        rank=timing.rank,
        score=timing.score,
        revision_id=entry.revision_id,
        content_id=entry.content_id,
        source_path=str(entry.source_path),
        source_sha256=entry.source_sha256,
        generation_id=ctx.generation_id,
        space_id=ctx.space_id,
        source_sample_pts=timing.pts,
        source_timebase_num=timing.tb_num,
        source_timebase_den=timing.tb_den,
        timestamp_human=prepared.timestamp_human,
        thumbnail_path=prepared.thumbnail_path,
        thumbnail_status=prepared.thumbnail_status,
        candidate_type="INTERVAL" if interval else "POINT",
        evidence_class="MATCHED",
        binding_eligible=False,
        occurrence_id=occ_id,
        occurrence_identity_state=occ_state,
        row_id=timing.row_id,
        selected_stream_index=prepared.selected_stream_index,
        stream_attribution_state=prepared.stream_attribution_state,
        inventory_digest=entry.inventory_digest,
        interval_availability="AVAILABLE" if interval else "UNAVAILABLE",
        interval_start_pts=interval.start_pts if interval else None,
        interval_end_pts_exclusive=interval.end_pts_exclusive if interval else None,
        interval_timebase_num=interval.timebase_num if interval else None,
        interval_timebase_den=interval.timebase_den if interval else None,
        interval_provenance=interval.provenance if interval else None,
    )


def _bind_single_location_hit(hit: object, ctx: RetrievalContext) -> SourceManifestEntry:
    if getattr(hit, "registered_locations", None) is not None:
        locations = extract_hit_locations(hit)
        if len(locations) != 1:
            raise ValueError("SOURCE_OCCURRENCE_AMBIGUOUS")
        return bind_hit_at_location(hit, ctx.lookup.entries_by_locator_and_sha256, locations[0])
    return bind_hit(hit, ctx.lookup.entries_by_locator_and_sha256)


def _single_location_hit_to_candidate(
    text: str,
    hit: object,
    ctx: RetrievalContext,
) -> Any:
    entry = _bind_single_location_hit(hit, ctx)
    timing = validate_hit_timing(hit, require_row_id=False)
    prepared = _prepare_hit(text, hit, timing, entry.selected_stream_index)
    occ_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"] = (
        "VERIFIED" if entry.occurrence_id is not None else "NOT_RECORDED_IN_V1_MANIFEST"
    )
    return _build_candidate(prepared, entry, ctx, entry.occurrence_id, occ_state)


def collect_single_location_candidates(
    texts: Sequence[str],
    by_query: Mapping[str, Any],
    ctx: RetrievalContext,
) -> tuple[Any, ...]:
    candidates: list[Any] = []
    for text in texts:
        if text not in by_query:
            raise ValueError("ENGINE_QUERY_RESULT_MISSING")
        for hit in tuple(by_query[text]):
            candidates.append(_single_location_hit_to_candidate(text, hit, ctx))
    return tuple(candidates)


def _multi_occurrence_hit_to_candidates(
    text: str,
    hit: object,
    ctx: RetrievalContext,
    occurrence_cache: CallScopedOccurrenceCache,
) -> list[Any]:
    digest = require_hit_sha256(hit)
    timing = validate_hit_timing(hit, require_row_id=True)
    matched_entries = match_manifest_entries(hit, digest, ctx.lookup)
    manifest_stream = resolve_manifest_stream(matched_entries)
    sel_stream, stream_state = resolve_hit_stream_attribution(hit, manifest_stream)
    resolved_occurrences = resolve_verified_occurrences(matched_entries, occurrence_cache)
    thumb_status, thumb_path = hit_thumbnail(hit)
    prepared = PreparedHit(
        hit=hit,
        query=text,
        timing=timing,
        timestamp_human=str(getattr(hit, "timestamp_human", "")),
        thumbnail_status=thumb_status,
        thumbnail_path=thumb_path,
        selected_stream_index=sel_stream,
        stream_attribution_state=stream_state,
    )
    return [
        _build_candidate(prepared, entry, ctx, occ_id, occ_state)
        for entry, (occ_id, occ_state) in zip(matched_entries, resolved_occurrences)
    ]


def collect_multi_occurrence_candidates(
    texts: Sequence[str],
    by_query: Mapping[str, Any],
    ctx: RetrievalContext,
    occurrence_cache: CallScopedOccurrenceCache,
) -> tuple[Any, ...]:
    all_candidates: list[Any] = []
    for text in texts:
        if text not in by_query:
            raise ValueError("ENGINE_QUERY_RESULT_MISSING")
        query_candidates: list[Any] = []
        for hit in tuple(by_query[text]):
            query_candidates.extend(
                _multi_occurrence_hit_to_candidates(text, hit, ctx, occurrence_cache)
            )
        query_candidates.sort(key=candidate_sort_key)
        for new_rank, cand in enumerate(query_candidates, start=1):
            all_candidates.append(replace(cand, rank=new_rank))
    return tuple(all_candidates)
