"""Read-only multi-source query with exact manifest provenance binding."""
from __future__ import annotations

from collections.abc import Mapping, Sequence as AbcSequence
from dataclasses import dataclass, replace
from fractions import Fraction
import math
from pathlib import Path
import re
import stat
from typing import Any, Literal, Sequence

from gate0.inventory import InventoryPayload
from . import local_semantic
from ._query_v2_contract import validate_thumbnail_status
from ._attestation_dispatch import (
    EngineQueryRequest,
    invoke_engine_query,
    invoke_multi_location_query,
    validate_expected_attestation_sha256,
)
from ._manifest_binding import CallScopedOccurrenceCache, resolve_manifest_lookup
from .multi_source_index import _check_manifest_binding
from .reels_contracts import (
    MULTI_SOURCE_HIT_STREAM_MISMATCH,
    MULTI_SOURCE_LOCATION_SET_MISMATCH,
    MULTI_SOURCE_STREAM_SELECTION_CONFLICT,
    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
)
from .semantic_index import SemanticIndexEngine, SemanticSpace
from .source_adapter import (
    IndexedMultiSourceManifest,
    MultiSourceManifest,
    SourceManifestEntry,
)


def _hit_thumbnail(hit: Any) -> tuple[str, str | None]:
    return validate_thumbnail_status(
        getattr(hit, "thumbnail_status", "NOT_OBSERVED"),
        getattr(hit, "thumbnail_path", None),
    )

_SHA256_RE = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class MultiSourceRetrievalCandidate:
    """A ranked semantic match tied to one exact manifest occurrence.

    PTS and timebase identify a source-native sample locator. They are not an
    interval or an edit boundary, and the candidate is never binding eligible.
    """

    query: str
    rank: int
    score: float
    revision_id: str
    content_id: str
    source_path: str
    source_sha256: str
    generation_id: str
    space_id: str
    source_sample_pts: int
    source_timebase_num: int
    source_timebase_den: int
    timestamp_human: str
    thumbnail_path: str | None
    thumbnail_status: str
    candidate_type: str = "POINT"
    evidence_class: str = "MATCHED"
    binding_eligible: bool = False
    occurrence_id: str | None = None
    occurrence_identity_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"] = "NOT_RECORDED_IN_V1_MANIFEST"
    row_id: int | None = None
    selected_stream_index: int | None = None
    stream_attribution_state: Literal["VERIFIED", "UNESTABLISHED"] = "UNESTABLISHED"
    inventory_digest: str | None = None


@dataclass(frozen=True)
class MultiSourceRetrievalResult:
    """Immutable identity and ordered candidate set for one multi-source query."""

    manifest_digest: str
    generation_id: str
    space_id: str
    candidates: tuple[MultiSourceRetrievalCandidate, ...]


def _bind_hit(
    hit: object,
    entries_by_locator_and_sha256: Mapping[tuple[str, str], tuple[SourceManifestEntry, ...]],
) -> SourceManifestEntry:
    locator = getattr(hit, "source_path", None)
    digest = getattr(hit, "source_sha256", None)
    if not isinstance(locator, (str, Path)) or not isinstance(digest, str):
        raise ValueError("MULTI_SOURCE_HIT_PROVENANCE_REQUIRED")

    # Keep the locator spelling exact: resolving paths would collapse distinct
    # occurrence identities and could bind a hit to a different manifest row.
    matches = entries_by_locator_and_sha256.get((str(locator), digest), ())
    if len(matches) != 1:
        raise ValueError("MULTI_SOURCE_HIT_MANIFEST_BINDING_FAILED")
    return matches[0]


def _resolve_hit_stream_attribution(
    hit: object, manifest_stream: int
) -> tuple[int | None, Literal["VERIFIED", "UNESTABLISHED"]]:
    hit_stream = getattr(hit, "stream_index", None)
    if hit_stream is None:
        # Never default selected_stream_index to 0 when unestablished (Erratum B).
        return None, "UNESTABLISHED"
    if type(hit_stream) is not int or hit_stream < 0 or hit_stream != manifest_stream:
        raise ValueError(MULTI_SOURCE_HIT_STREAM_MISMATCH)
    return manifest_stream, "VERIFIED"


def _extract_hit_locations(hit: object) -> tuple[str, ...]:
    has_reg = hasattr(hit, "registered_locations")
    reg = getattr(hit, "registered_locations", None) if has_reg else None
    if reg is not None:
        if isinstance(reg, (str, bytes)) or not isinstance(reg, AbcSequence):
            raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)
        if len(reg) == 0:
            raise ValueError("SOURCE_LOCATION_MISSING")
        locs: list[str] = []
        for item in reg:
            if not isinstance(item, str) or not item or "\x00" in item:
                raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)
            locs.append(item)
        if len(set(locs)) != len(locs):
            raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)
        legacy_path = getattr(hit, "source_path", None)
        if len(locs) == 1 and legacy_path is not None and str(legacy_path) != locs[0]:
            raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)
        if len(locs) > 1 and legacy_path is not None:
            raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)
        return tuple(locs)

    locator = getattr(hit, "source_path", None)
    if not isinstance(locator, (str, Path)) or not str(locator) or "\x00" in str(locator):
        raise ValueError("MULTI_SOURCE_HIT_PROVENANCE_REQUIRED")
    return (str(locator),)


def _candidate_sort_key(cand: MultiSourceRetrievalCandidate) -> tuple[Any, ...]:
    return (
        -cand.score,
        cand.source_sha256.encode("utf-8"),
        Fraction(cand.source_sample_pts * cand.source_timebase_num, cand.source_timebase_den),
        cand.revision_id.encode("utf-8"),
        cand.source_path.encode("utf-8"),
        cand.row_id if cand.row_id is not None else -1,
    )


@dataclass(frozen=True)
class _ValidatedHitTiming:
    rank: int
    score: float
    pts: int
    tb_num: int
    tb_den: int
    row_id: int | None


@dataclass(frozen=True)
class _RetrievalContext:
    generation_id: str
    space_id: str
    lookup: Any


@dataclass(frozen=True)
class _PreparedHit:
    query: str
    timing: _ValidatedHitTiming
    timestamp_human: str
    thumbnail_status: str
    thumbnail_path: str | None
    selected_stream_index: int | None
    stream_attribution_state: Literal["VERIFIED", "UNESTABLISHED"]


def _is_valid_int(value: Any, *, exact_type: bool) -> bool:
    if exact_type:
        return type(value) is int
    return isinstance(value, int) and not isinstance(value, bool)


def _require_int(value: Any, *, exact_type: bool, minimum: int | None = None) -> int:
    if not _is_valid_int(value, exact_type=exact_type):
        raise ValueError("MULTI_SOURCE_HIT_LOCATOR_INVALID")
    if minimum is not None and value < minimum:
        raise ValueError("MULTI_SOURCE_HIT_LOCATOR_INVALID")
    return value


def _require_non_empty_str(value: Any, error_code: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(error_code)
    return value


def _is_blank_query(text: Any) -> bool:
    return not isinstance(text, str) or not text.strip()


def _validate_runtime_space(runtime: Any, semantic_space: Any) -> None:
    if not isinstance(runtime, local_semantic.CheckedLocalSemanticRuntime):
        raise ValueError("CHECKED_RUNTIME_REQUIRED")
    if not isinstance(semantic_space, SemanticSpace):
        raise ValueError("SEMANTIC_SPACE_REQUIRED")
    if semantic_space != runtime.semantic_space:
        raise ValueError("SEMANTIC_SPACE_RUNTIME_MISMATCH")


def _validate_retrieval_inputs(
    runtime: Any,
    semantic_space: Any,
    allow_multi: Any,
    top_k: Any,
) -> None:
    if not isinstance(allow_multi, bool):
        raise TypeError("allow_verified_multi_occurrence_attribution must be bool")
    _validate_runtime_space(runtime, semantic_space)
    if not _is_valid_int(top_k, exact_type=False) or top_k < 1:
        raise ValueError("INVALID_TOP_K")


def _normalize_query_texts(query: str | Sequence[str]) -> list[str]:
    texts = [query] if isinstance(query, str) else list(query)
    if not texts:
        raise ValueError("NO_QUERIES")
    for text in texts:
        if _is_blank_query(text):
            raise ValueError("NO_QUERIES")
    return texts


def _require_query_engine(engine: Any) -> None:
    if not callable(getattr(engine, "build_generation_spec", None)):
        raise ValueError("ENGINE_QUERY_REQUIRED")
    if not callable(getattr(engine, "query", None)):
        raise ValueError("ENGINE_QUERY_REQUIRED")


def _validate_index_root(index_root: str | Path) -> Path:
    root_path = Path(index_root)
    try:
        root_lstat = root_path.lstat()
    except FileNotFoundError:
        return root_path
    if stat.S_ISLNK(root_lstat.st_mode):
        raise ValueError("INDEX_ROOT_SYMLINK_REFUSED")
    if not stat.S_ISDIR(root_lstat.st_mode):
        raise ValueError("INDEX_ROOT_NOT_DIRECTORY")
    return root_path


def _resolve_generation_spec(
    engine: SemanticIndexEngine,
    semantic_space: SemanticSpace,
) -> tuple[Any, str, str]:
    spec = engine.build_generation_spec(semantic_space)
    if getattr(spec, "space", None) != semantic_space:
        raise ValueError("GENERATION_SEMANTIC_SPACE_MISMATCH")
    generation_id = _require_non_empty_str(
        getattr(spec, "generation_id", None), "ENGINE_GENERATION_ID_MISSING"
    )
    space_id = _require_non_empty_str(
        getattr(spec, "space_id", None), "ENGINE_SPACE_ID_MISSING"
    )
    return spec, generation_id, space_id


def _validate_hit_score(hit: object) -> float:
    score = getattr(hit, "score", None)
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ValueError("MULTI_SOURCE_HIT_SCORE_INVALID")
    if not math.isfinite(score):
        raise ValueError("MULTI_SOURCE_HIT_SCORE_INVALID")
    return float(score)


def _validate_hit_timing(hit: object, *, require_row_id: bool) -> _ValidatedHitTiming:
    score = _validate_hit_score(hit)
    rank = _require_int(getattr(hit, "rank", None), exact_type=require_row_id, minimum=1)
    pts = _require_int(getattr(hit, "pts", None), exact_type=require_row_id)
    tb_num = _require_int(getattr(hit, "timebase_num", None), exact_type=require_row_id, minimum=1)
    tb_den = _require_int(getattr(hit, "timebase_den", None), exact_type=require_row_id, minimum=1)
    raw_row_id = getattr(hit, "row_id", None)
    if raw_row_id is None and not require_row_id:
        row_id = None
    else:
        row_id = _require_int(raw_row_id, exact_type=True, minimum=0)
    return _ValidatedHitTiming(
        rank=rank,
        score=score,
        pts=pts,
        tb_num=tb_num,
        tb_den=tb_den,
        row_id=row_id,
    )


def _prepare_hit(
    text: str,
    hit: object,
    timing: _ValidatedHitTiming,
    manifest_stream: int,
) -> _PreparedHit:
    sel_stream, stream_state = _resolve_hit_stream_attribution(hit, manifest_stream)
    thumb_status, thumb_path = _hit_thumbnail(hit)
    return _PreparedHit(
        query=text,
        timing=timing,
        timestamp_human=str(getattr(hit, "timestamp_human", "")),
        thumbnail_status=thumb_status,
        thumbnail_path=thumb_path,
        selected_stream_index=sel_stream,
        stream_attribution_state=stream_state,
    )


def _build_candidate(
    prepared: _PreparedHit,
    entry: SourceManifestEntry,
    ctx: _RetrievalContext,
    occ_id: str | None,
    occ_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"],
) -> MultiSourceRetrievalCandidate:
    timing = prepared.timing
    return MultiSourceRetrievalCandidate(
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
        candidate_type="POINT",
        evidence_class="MATCHED",
        binding_eligible=False,
        occurrence_id=occ_id,
        occurrence_identity_state=occ_state,
        row_id=timing.row_id,
        selected_stream_index=prepared.selected_stream_index,
        stream_attribution_state=prepared.stream_attribution_state,
        inventory_digest=entry.inventory_digest,
    )


def _single_location_hit_to_candidate(
    text: str,
    hit: object,
    ctx: _RetrievalContext,
) -> MultiSourceRetrievalCandidate:
    entry = _bind_hit(hit, ctx.lookup.entries_by_locator_and_sha256)
    timing = _validate_hit_timing(hit, require_row_id=False)
    prepared = _prepare_hit(text, hit, timing, entry.selected_stream_index)
    occ_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"] = (
        "VERIFIED" if entry.occurrence_id is not None else "NOT_RECORDED_IN_V1_MANIFEST"
    )
    return _build_candidate(prepared, entry, ctx, entry.occurrence_id, occ_state)


def _collect_single_location_candidates(
    texts: Sequence[str],
    by_query: Mapping[str, Any],
    ctx: _RetrievalContext,
) -> tuple[MultiSourceRetrievalCandidate, ...]:
    candidates: list[MultiSourceRetrievalCandidate] = []
    for text in texts:
        if text not in by_query:
            raise ValueError("ENGINE_QUERY_RESULT_MISSING")
        for hit in tuple(by_query[text]):
            candidates.append(_single_location_hit_to_candidate(text, hit, ctx))
    return tuple(candidates)


def _require_hit_sha256(hit: object) -> str:
    digest = getattr(hit, "source_sha256", None)
    if not isinstance(digest, str) or _SHA256_RE.fullmatch(digest) is None:
        raise ValueError("MULTI_SOURCE_HIT_PROVENANCE_REQUIRED")
    return digest


def _match_manifest_entries(
    hit: object,
    digest: str,
    lookup: Any,
) -> tuple[SourceManifestEntry, ...]:
    locations = _extract_hit_locations(hit)
    matched_entries = lookup.entries_by_sha256.get(digest, ())
    if not matched_entries:
        raise ValueError("MULTI_SOURCE_HIT_MANIFEST_BINDING_FAILED")
    entry_paths = {str(entry.source_path) for entry in matched_entries}
    if len(locations) != len(matched_entries) or set(locations) != entry_paths:
        raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)
    return matched_entries


def _resolve_manifest_stream(matched_entries: Sequence[SourceManifestEntry]) -> int:
    entry_streams = {entry.selected_stream_index for entry in matched_entries}
    if len(entry_streams) != 1:
        raise ValueError(MULTI_SOURCE_STREAM_SELECTION_CONFLICT)
    return next(iter(entry_streams))


def _verified_occurrence_ids(
    resolved: Sequence[tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]],
) -> list[str]:
    return [
        occ_id for occ_id, state in resolved if state == "VERIFIED" and occ_id is not None
    ]


def _resolve_verified_occurrences(
    matched_entries: Sequence[SourceManifestEntry],
    occurrence_cache: CallScopedOccurrenceCache,
) -> list[tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]]:
    resolved = [occurrence_cache.resolve_entry(entry) for entry in matched_entries]
    if len(matched_entries) <= 1:
        return resolved
    occ_ids = _verified_occurrence_ids(resolved)
    if len(occ_ids) != len(matched_entries) or len(set(occ_ids)) != len(matched_entries):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return resolved


def _multi_occurrence_hit_to_candidates(
    text: str,
    hit: object,
    ctx: _RetrievalContext,
    occurrence_cache: CallScopedOccurrenceCache,
) -> list[MultiSourceRetrievalCandidate]:
    digest = _require_hit_sha256(hit)
    timing = _validate_hit_timing(hit, require_row_id=True)
    matched_entries = _match_manifest_entries(hit, digest, ctx.lookup)
    manifest_stream = _resolve_manifest_stream(matched_entries)
    sel_stream, stream_state = _resolve_hit_stream_attribution(hit, manifest_stream)
    resolved_occurrences = _resolve_verified_occurrences(matched_entries, occurrence_cache)
    thumb_status, thumb_path = _hit_thumbnail(hit)
    prepared = _PreparedHit(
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


def _collect_multi_occurrence_candidates(
    texts: Sequence[str],
    by_query: Mapping[str, Any],
    ctx: _RetrievalContext,
    occurrence_cache: CallScopedOccurrenceCache,
) -> tuple[MultiSourceRetrievalCandidate, ...]:
    all_candidates: list[MultiSourceRetrievalCandidate] = []
    for text in texts:
        if text not in by_query:
            raise ValueError("ENGINE_QUERY_RESULT_MISSING")
        query_candidates: list[MultiSourceRetrievalCandidate] = []
        for hit in tuple(by_query[text]):
            query_candidates.extend(
                _multi_occurrence_hit_to_candidates(text, hit, ctx, occurrence_cache)
            )
        query_candidates.sort(key=_candidate_sort_key)
        for new_rank, cand in enumerate(query_candidates, start=1):
            all_candidates.append(replace(cand, rank=new_rank))
    return tuple(all_candidates)


def retrieve_multi_source(
    index_root: str | Path,
    manifest: MultiSourceManifest | IndexedMultiSourceManifest,
    query: str | Sequence[str],
    *,
    runtime: local_semantic.CheckedLocalSemanticRuntime,
    semantic_space: SemanticSpace,
    engine: SemanticIndexEngine,
    top_k: int = 5,
    allow_verified_multi_occurrence_attribution: bool = False,
    inventory_payloads: Sequence[InventoryPayload] = (),
    source_manifest_paths: Sequence[str | Path] = (),
    allowed_inventory_root: str | Path | None = None,
    expected_attestation_sha256: str | None = None,
) -> MultiSourceRetrievalResult:
    """Query the current semantic generation and bind every hit to ``manifest``.

    Accepts either a plain ``MultiSourceManifest`` or an immutable
    ``IndexedMultiSourceManifest`` whose ``manifest_digest`` is verified against
    the underlying manifest before use.

    When ``allow_verified_multi_occurrence_attribution`` is False (default),
    calls ``engine.query`` directly, preserving legacy single-location
    ``SOURCE_OCCURRENCE_AMBIGUOUS`` semantics. When True, invokes
    ``engine.query_multi_locations`` (falling back to ``engine.query`` on fake
    3-method engines) and executes 6-way provenance-verified attribution.

    When ``expected_attestation_sha256`` is supplied, it is validated as
    canonical lowercase SHA-256 and forwarded fail-closed without digest-less
    retry. ``PersistentLocalSemanticIndexEngine`` enforces it through
    ``verify_generation_attestation`` before encoding or scoring; an arbitrary
    injected engine that accepts the keyword or ``**kwargs`` may ignore it.
    """
    lookup = resolve_manifest_lookup(manifest)
    resolved_manifest = lookup.manifest
    _validate_retrieval_inputs(
        runtime,
        semantic_space,
        allow_verified_multi_occurrence_attribution,
        top_k,
    )
    validate_expected_attestation_sha256(expected_attestation_sha256)
    texts = _normalize_query_texts(query)
    _require_query_engine(engine)
    root_path = _validate_index_root(index_root)
    spec, generation_id, space_id = _resolve_generation_spec(engine, semantic_space)
    _check_manifest_binding(root_path, resolved_manifest, generation_id, space_id)
    query_request = EngineQueryRequest(
        root_path=root_path,
        spec=spec,
        texts=texts,
        text_embedder=runtime.text_embedder,
        top_k=top_k,
        expected_attestation_sha256=expected_attestation_sha256,
    )
    ctx = _RetrievalContext(
        generation_id=generation_id,
        space_id=space_id,
        lookup=lookup,
    )
    if not allow_verified_multi_occurrence_attribution:
        by_query = invoke_engine_query(engine.query, query_request)
        candidates = _collect_single_location_candidates(texts, by_query, ctx)
    else:
        by_query = invoke_multi_location_query(engine, query_request)
        occurrence_cache = CallScopedOccurrenceCache(
            inventory_payloads=inventory_payloads,
            source_manifest_paths=source_manifest_paths,
            allowed_inventory_root=allowed_inventory_root,
        )
        candidates = _collect_multi_occurrence_candidates(
            texts, by_query, ctx, occurrence_cache
        )
    return MultiSourceRetrievalResult(
        manifest_digest=resolved_manifest.manifest_digest,
        generation_id=generation_id,
        space_id=space_id,
        candidates=candidates,
    )


__all__ = [
    "MultiSourceRetrievalCandidate",
    "MultiSourceRetrievalResult",
    "retrieve_multi_source",
]
