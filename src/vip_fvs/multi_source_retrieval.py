"""Read-only multi-source query with exact manifest provenance binding."""
from __future__ import annotations

from collections.abc import Mapping, Sequence as AbcSequence
from dataclasses import dataclass, fields, replace
from fractions import Fraction
import math
from pathlib import Path
import re
from typing import Any, Literal, Sequence

from gate0.inventory import InventoryPayload
from . import local_semantic
from ._attestation_dispatch import (
    EngineQueryRequest,
    invoke_engine_query,
    invoke_multi_location_query,
    supports_expected_attestation_kwarg,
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

_SHA256_RE = re.compile(r"[0-9a-f]{64}")
_VALID_THUMBNAIL_STATUSES = frozenset({"PRESENT", "MISSING", "NOT_OBSERVED", "NOT_REQUESTED"})


def _validate_hit_thumbnail(hit: object) -> tuple[str | None, str]:
    """Validate hit thumbnail_status vocabulary and consistency with thumbnail_path."""
    raw_status = getattr(hit, "thumbnail_status", "NOT_OBSERVED")
    if not isinstance(raw_status, str) or raw_status not in _VALID_THUMBNAIL_STATUSES:
        raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_STATUS_INVALID")
    raw_path = getattr(hit, "thumbnail_path", None)
    if raw_status == "PRESENT":
        if not isinstance(raw_path, str) or not raw_path.strip():
            raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_PATH_REQUIRED")
        return raw_path, raw_status
    if raw_path is not None:
        raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_STATE_CONFLICT")
    return None, raw_status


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
    interval_availability: str = "UNAVAILABLE"
    interval_start_pts: int | None = None
    interval_end_pts_exclusive: int | None = None
    interval_timebase_num: int | None = None
    interval_timebase_den: int | None = None
    interval_provenance: str | None = None


@dataclass(frozen=True)
class NativeTemporalEvidence:
    """Source-bound native interval evidence supplied by a retrieval backend."""

    start_pts: int
    end_pts_exclusive: int
    timebase_num: int
    timebase_den: int
    source_revision_id: str
    source_sha256: str
    occurrence_id: str
    stream_index: int
    generation_id: str
    space_id: str
    provenance: Literal["RETRIEVAL_WINDOW", "EDITORIAL_BOUNDARY"]


@dataclass(frozen=True)
class _IntervalContext:
    """Binding context required to qualify source-native interval evidence."""

    generation_id: str
    space_id: str
    occurrence_id: str | None
    occurrence_state: str
    stream_index: int | None
    stream_state: str


def _qualified_interval(
    hit: object,
    entry: SourceManifestEntry,
    context: _IntervalContext,
) -> NativeTemporalEvidence | None:
    evidence = getattr(hit, "temporal_interval_evidence", None)
    if type(evidence) is not NativeTemporalEvidence:
        return None
    integer_fields = (
        evidence.start_pts,
        evidence.end_pts_exclusive,
        evidence.timebase_num,
        evidence.timebase_den,
        evidence.stream_index,
    )
    if any(type(value) is not int for value in integer_fields):
        return None
    if any(
        type(value) is not str
        for value in (
            evidence.source_revision_id,
            evidence.source_sha256,
            evidence.occurrence_id,
            evidence.generation_id,
            evidence.space_id,
            evidence.provenance,
        )
    ):
        return None
    if (
        evidence.start_pts >= evidence.end_pts_exclusive
        or evidence.timebase_num <= 0
        or evidence.timebase_den <= 0
        or evidence.source_revision_id != entry.revision_id
        or evidence.source_sha256 != entry.source_sha256
        or evidence.occurrence_id != context.occurrence_id
        or context.occurrence_state != "VERIFIED"
        or not context.occurrence_id
        or evidence.stream_index != context.stream_index
        or context.stream_state != "VERIFIED"
        or evidence.generation_id != context.generation_id
        or evidence.space_id != context.space_id
        or evidence.provenance not in {"RETRIEVAL_WINDOW", "EDITORIAL_BOUNDARY"}
    ):
        return None
    return evidence


@dataclass(frozen=True)
class MultiSourceRetrievalResult:
    """Immutable identity and ordered candidate set for one multi-source query."""

    manifest_digest: str
    generation_id: str
    space_id: str
    candidates: tuple[MultiSourceRetrievalCandidate, ...]
    metadata_filter_state: str = "NOT_APPLICABLE"
    metadata_unknown_rows: int = 0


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


def _bind_hit_at_location(
    hit: object,
    entries_by_locator_and_sha256: Mapping[tuple[str, str], tuple[SourceManifestEntry, ...]],
    locator: str,
) -> SourceManifestEntry:
    digest = getattr(hit, "source_sha256", None)
    if not isinstance(digest, str) or _SHA256_RE.fullmatch(digest) is None:
        raise ValueError("MULTI_SOURCE_HIT_PROVENANCE_REQUIRED")
    matches = entries_by_locator_and_sha256.get((locator, digest), ())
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
class MultiSourceRetrievalOptions:
    """Optional retrieval execution, attribution, filter, and authorization parameters."""

    top_k: int = 5
    allow_verified_multi_occurrence_attribution: bool = False
    inventory_payloads: Sequence[InventoryPayload] = ()
    source_manifest_paths: Sequence[str | Path] = ()
    allowed_inventory_root: str | Path | None = None
    expected_attestation_sha256: str | None = None
    retrieval_authorization: object = None
    metadata_filter: object | None = None
    generation_spec: object | None = None


_REQUIRED_RETRIEVAL_KWARGS = ("runtime", "semantic_space", "engine")
_OPTION_FIELD_NAMES = frozenset(field.name for field in fields(MultiSourceRetrievalOptions))
_ALLOWED_RETRIEVAL_KWARGS = frozenset(_REQUIRED_RETRIEVAL_KWARGS) | _OPTION_FIELD_NAMES


def _resolve_retrieval_options(
    options: MultiSourceRetrievalOptions | None,
    option_kwargs: Mapping[str, Any],
) -> MultiSourceRetrievalOptions:
    if options is None:
        return MultiSourceRetrievalOptions(**option_kwargs)
    if not isinstance(options, MultiSourceRetrievalOptions):
        raise TypeError("options must be MultiSourceRetrievalOptions")
    if option_kwargs:
        raise TypeError("Cannot pass both 'options' and individual retrieval option kwargs")
    return options


def _resolve_retrieval_call(
    options: MultiSourceRetrievalOptions | None,
    kwargs: Mapping[str, Any],
) -> tuple[Any, Any, Any, MultiSourceRetrievalOptions]:
    unknown = set(kwargs) - _ALLOWED_RETRIEVAL_KWARGS
    if unknown:
        raise TypeError(
            f"retrieve_multi_source() got an unexpected keyword argument {sorted(unknown)[0]!r}"
        )
    missing = set(_REQUIRED_RETRIEVAL_KWARGS) - set(kwargs)
    if missing:
        raise TypeError(
            f"retrieve_multi_source() missing required keyword-only argument: {sorted(missing)[0]!r}"
        )
    option_kwargs = {k: kwargs[k] for k in _OPTION_FIELD_NAMES & set(kwargs)}
    resolved = _resolve_retrieval_options(options, option_kwargs)
    return kwargs["runtime"], kwargs["semantic_space"], kwargs["engine"], resolved


def retrieve_multi_source(
    index_root: str | Path,
    manifest: MultiSourceManifest | IndexedMultiSourceManifest,
    query: str | Sequence[str],
    *,
    options: MultiSourceRetrievalOptions | None = None,
    **kwargs: Any,
) -> MultiSourceRetrievalResult:
    """Query the current semantic generation and bind every hit to ``manifest``.

    Accepts either a plain ``MultiSourceManifest`` or an immutable
    ``IndexedMultiSourceManifest`` whose ``manifest_digest`` is verified against
    the underlying manifest before use.

    Required keyword-only arguments: ``runtime``, ``semantic_space``, ``engine``.
    Optional execution/attribution/authorization settings may be passed via
    ``options=MultiSourceRetrievalOptions(...)`` or as individual keyword arguments.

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
    runtime, semantic_space, engine, opts = _resolve_retrieval_call(options, kwargs)
    lookup = resolve_manifest_lookup(manifest)
    resolved_manifest = lookup.manifest
    if not isinstance(opts.allow_verified_multi_occurrence_attribution, bool):
        raise TypeError("allow_verified_multi_occurrence_attribution must be bool")
    if not isinstance(runtime, local_semantic.CheckedLocalSemanticRuntime):
        raise ValueError("CHECKED_RUNTIME_REQUIRED")
    if not isinstance(semantic_space, SemanticSpace):
        raise ValueError("SEMANTIC_SPACE_REQUIRED")
    if semantic_space != runtime.semantic_space:
        raise ValueError("SEMANTIC_SPACE_RUNTIME_MISMATCH")
    if isinstance(opts.top_k, bool) or not isinstance(opts.top_k, int) or opts.top_k < 1:
        raise ValueError("INVALID_TOP_K")
    validate_expected_attestation_sha256(opts.expected_attestation_sha256)
    texts = [query] if isinstance(query, str) else list(query)
    if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("NO_QUERIES")
    if not callable(getattr(engine, "build_generation_spec", None)):
        raise ValueError("ENGINE_QUERY_REQUIRED")

    from ._retrieval_auth_io import check_index_root_directory
    from .retrieval_authorization import build_multi_source_scope, enforce_runtime_retrieval_authorization

    root_path = Path(index_root)
    check_index_root_directory(root_path)

    spec = opts.generation_spec or engine.build_generation_spec(semantic_space)
    if getattr(spec, "space", None) != semantic_space:
        raise ValueError("GENERATION_SEMANTIC_SPACE_MISMATCH")
    generation_id = getattr(spec, "generation_id", None)
    space_id = getattr(spec, "space_id", None)
    if not isinstance(generation_id, str) or not generation_id:
        raise ValueError("ENGINE_GENERATION_ID_MISSING")
    if not isinstance(space_id, str) or not space_id:
        raise ValueError("ENGINE_SPACE_ID_MISSING")
    enforce_runtime_retrieval_authorization(
        runtime,
        opts.retrieval_authorization,
        build_multi_source_scope(root_path, spec, resolved_manifest, texts),
    )
    schema_version = getattr(spec, "schema_version", 1)
    if schema_version not in (1, 2):
        raise ValueError("GENERATION_SCHEMA_UNSUPPORTED")
    if schema_version == 2 and opts.expected_attestation_sha256 is None:
        raise ValueError("GENERATION_ATTESTATION_REQUIRED")
    _check_manifest_binding(root_path, resolved_manifest, generation_id, space_id)
    query_request = EngineQueryRequest(
        root_path=root_path,
        spec=spec,
        texts=texts,
        text_embedder=runtime.text_embedder,
        top_k=opts.top_k,
        expected_attestation_sha256=opts.expected_attestation_sha256,
    )

    filter_coverage: list[Any] = []

    def _invoke_filtered_query_multi() -> dict[str, Sequence[object]]:
        query_multi = getattr(engine, "query_multi_locations", None)
        if not callable(query_multi):
            raise ValueError("FILTERED_QUERY_PATH_REQUIRED")
        query_options: dict[str, Any] = {
            "top_k": opts.top_k,
            "metadata_filter": opts.metadata_filter,
            "coverage_out": filter_coverage,
        }
        if opts.expected_attestation_sha256 is not None:
            if not supports_expected_attestation_kwarg(query_multi):
                raise ValueError("ENGINE_ATTESTATION_UNSUPPORTED")
            query_options["expected_attestation_sha256"] = opts.expected_attestation_sha256
        return query_multi(
            root_path,
            spec,
            texts,
            runtime.text_embedder,
            **query_options,
        )

    if not opts.allow_verified_multi_occurrence_attribution:
        if opts.metadata_filter is not None:
            by_query = _invoke_filtered_query_multi()
        else:
            query_fn = getattr(engine, "query", None)
            if not callable(query_fn):
                raise ValueError("ENGINE_QUERY_REQUIRED")
            by_query = invoke_engine_query(query_fn, query_request)
        candidates: list[MultiSourceRetrievalCandidate] = []
        for text in texts:
            if text not in by_query:
                raise ValueError("ENGINE_QUERY_RESULT_MISSING")
            hits = tuple(by_query[text])
            for hit in hits:
                if getattr(hit, "registered_locations", None) is not None:
                    locations = _extract_hit_locations(hit)
                    if len(locations) != 1:
                        raise ValueError("SOURCE_OCCURRENCE_AMBIGUOUS")
                    entry = _bind_hit_at_location(
                        hit, lookup.entries_by_locator_and_sha256, locations[0]
                    )
                else:
                    entry = _bind_hit(hit, lookup.entries_by_locator_and_sha256)
                rank = getattr(hit, "rank", None)
                score = getattr(hit, "score", None)
                pts = getattr(hit, "pts", None)
                tb_num = getattr(hit, "timebase_num", None)
                tb_den = getattr(hit, "timebase_den", None)
                if (isinstance(score, bool) or not isinstance(score, (int, float))
                        or not math.isfinite(score)):
                    raise ValueError("MULTI_SOURCE_HIT_SCORE_INVALID")
                if (isinstance(rank, bool) or not isinstance(rank, int) or rank < 1
                        or isinstance(pts, bool) or not isinstance(pts, int)
                        or isinstance(tb_num, bool) or not isinstance(tb_num, int)
                        or isinstance(tb_den, bool) or not isinstance(tb_den, int)
                        or tb_num <= 0 or tb_den <= 0):
                    raise ValueError("MULTI_SOURCE_HIT_LOCATOR_INVALID")
                hit_row_id = getattr(hit, "row_id", None)
                if hit_row_id is not None and (type(hit_row_id) is not int or hit_row_id < 0):
                    raise ValueError("MULTI_SOURCE_HIT_LOCATOR_INVALID")
                sel_stream, stream_state = _resolve_hit_stream_attribution(
                    hit, entry.selected_stream_index
                )
                occ_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"] = (
                    "VERIFIED" if entry.occurrence_id is not None else "NOT_RECORDED_IN_V1_MANIFEST"
                )
                interval = _qualified_interval(
                    hit,
                    entry,
                    _IntervalContext(
                        generation_id=generation_id,
                        space_id=space_id,
                        occurrence_id=entry.occurrence_id,
                        occurrence_state=occ_state,
                        stream_index=sel_stream,
                        stream_state=stream_state,
                    ),
                )
                thumbnail_path, thumbnail_status = _validate_hit_thumbnail(hit)
                candidates.append(MultiSourceRetrievalCandidate(
                    query=text,
                    rank=rank,
                    score=float(score),
                    revision_id=entry.revision_id,
                    content_id=entry.content_id,
                    source_path=str(entry.source_path),
                    source_sha256=entry.source_sha256,
                    generation_id=generation_id,
                    space_id=space_id,
                    source_sample_pts=pts,
                    source_timebase_num=tb_num,
                    source_timebase_den=tb_den,
                    timestamp_human=str(getattr(hit, "timestamp_human", "")),
                    thumbnail_path=thumbnail_path,
                    thumbnail_status=thumbnail_status,
                    candidate_type="INTERVAL" if interval else "POINT",
                    occurrence_id=entry.occurrence_id,
                    occurrence_identity_state=occ_state,
                    row_id=hit_row_id,
                    selected_stream_index=sel_stream,
                    stream_attribution_state=stream_state,
                    inventory_digest=entry.inventory_digest,
                    interval_availability="AVAILABLE" if interval else "UNAVAILABLE",
                    interval_start_pts=interval.start_pts if interval else None,
                    interval_end_pts_exclusive=interval.end_pts_exclusive if interval else None,
                    interval_timebase_num=interval.timebase_num if interval else None,
                    interval_timebase_den=interval.timebase_den if interval else None,
                    interval_provenance=interval.provenance if interval else None,
                ))
        return MultiSourceRetrievalResult(
            manifest_digest=resolved_manifest.manifest_digest,
            generation_id=generation_id,
            space_id=space_id,
            candidates=tuple(candidates),
            metadata_filter_state=(filter_coverage[0].state if filter_coverage else "NOT_APPLICABLE"),
            metadata_unknown_rows=(filter_coverage[0].unknown_rows if filter_coverage else 0),
        )

    # Opt-in 6-way provenance-verified attribution
    if opts.metadata_filter is not None:
        by_query = _invoke_filtered_query_multi()
    else:
        if not callable(getattr(engine, "query_multi_locations", None)) and not callable(
            getattr(engine, "query", None)
        ):
            raise ValueError("ENGINE_QUERY_REQUIRED")
        by_query = invoke_multi_location_query(engine, query_request)
    occurrence_cache = CallScopedOccurrenceCache(
        inventory_payloads=opts.inventory_payloads,
        source_manifest_paths=opts.source_manifest_paths,
        allowed_inventory_root=opts.allowed_inventory_root,
    )

    all_candidates: list[MultiSourceRetrievalCandidate] = []
    for text in texts:
        if text not in by_query:
            raise ValueError("ENGINE_QUERY_RESULT_MISSING")
        hits = tuple(by_query[text])
        query_candidates: list[MultiSourceRetrievalCandidate] = []
        for hit in hits:
            digest = getattr(hit, "source_sha256", None)
            if not isinstance(digest, str) or _SHA256_RE.fullmatch(digest) is None:
                raise ValueError("MULTI_SOURCE_HIT_PROVENANCE_REQUIRED")

            rank = getattr(hit, "rank", None)
            score = getattr(hit, "score", None)
            pts = getattr(hit, "pts", None)
            tb_num = getattr(hit, "timebase_num", None)
            tb_den = getattr(hit, "timebase_den", None)
            row_id = getattr(hit, "row_id", None)
            if (isinstance(score, bool) or not isinstance(score, (int, float))
                    or not math.isfinite(score)):
                raise ValueError("MULTI_SOURCE_HIT_SCORE_INVALID")
            if (type(rank) is not int or rank < 1
                    or type(row_id) is not int or row_id < 0
                    or type(pts) is not int
                    or type(tb_num) is not int or tb_num <= 0
                    or type(tb_den) is not int or tb_den <= 0):
                raise ValueError("MULTI_SOURCE_HIT_LOCATOR_INVALID")

            locations = _extract_hit_locations(hit)
            matched_entries = lookup.entries_by_sha256.get(digest, ())
            if not matched_entries:
                raise ValueError("MULTI_SOURCE_HIT_MANIFEST_BINDING_FAILED")
            if len(locations) != len(matched_entries) or set(locations) != {
                str(entry.source_path) for entry in matched_entries
            }:
                raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)

            entry_streams = {entry.selected_stream_index for entry in matched_entries}
            if len(entry_streams) != 1:
                raise ValueError(MULTI_SOURCE_STREAM_SELECTION_CONFLICT)
            manifest_stream = next(iter(entry_streams))
            sel_stream, stream_state = _resolve_hit_stream_attribution(hit, manifest_stream)

            resolved_occurrences = [
                occurrence_cache.resolve_entry(entry) for entry in matched_entries
            ]
            if len(matched_entries) > 1:
                occ_ids = [occ_id for occ_id, state in resolved_occurrences if state == "VERIFIED" and occ_id is not None]
                if len(occ_ids) != len(matched_entries) or len(set(occ_ids)) != len(matched_entries):
                    raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)

            thumbnail_path, thumbnail_status = _validate_hit_thumbnail(hit)
            for entry, (occ_id, occ_state) in zip(matched_entries, resolved_occurrences):
                interval = _qualified_interval(
                    hit,
                    entry,
                    _IntervalContext(
                        generation_id=generation_id,
                        space_id=space_id,
                        occurrence_id=occ_id,
                        occurrence_state=occ_state,
                        stream_index=sel_stream,
                        stream_state=stream_state,
                    ),
                )
                query_candidates.append(MultiSourceRetrievalCandidate(
                    query=text,
                    rank=rank,
                    score=float(score),
                    revision_id=entry.revision_id,
                    content_id=entry.content_id,
                    source_path=str(entry.source_path),
                    source_sha256=entry.source_sha256,
                    generation_id=generation_id,
                    space_id=space_id,
                    source_sample_pts=pts,
                    source_timebase_num=tb_num,
                    source_timebase_den=tb_den,
                    timestamp_human=str(getattr(hit, "timestamp_human", "")),
                    thumbnail_path=thumbnail_path,
                    thumbnail_status=thumbnail_status,
                    candidate_type="INTERVAL" if interval else "POINT",
                    evidence_class="MATCHED",
                    binding_eligible=False,
                    occurrence_id=occ_id,
                    occurrence_identity_state=occ_state,
                    row_id=row_id,
                    selected_stream_index=sel_stream,
                    stream_attribution_state=stream_state,
                    inventory_digest=entry.inventory_digest,
                    interval_availability="AVAILABLE" if interval else "UNAVAILABLE",
                    interval_start_pts=interval.start_pts if interval else None,
                    interval_end_pts_exclusive=interval.end_pts_exclusive if interval else None,
                    interval_timebase_num=interval.timebase_num if interval else None,
                    interval_timebase_den=interval.timebase_den if interval else None,
                    interval_provenance=interval.provenance if interval else None,
                ))

        query_candidates.sort(key=_candidate_sort_key)
        for new_rank, cand in enumerate(query_candidates, start=1):
            all_candidates.append(replace(cand, rank=new_rank))

    return MultiSourceRetrievalResult(
        manifest_digest=resolved_manifest.manifest_digest,
        generation_id=generation_id,
        space_id=space_id,
        candidates=tuple(all_candidates),
        metadata_filter_state=(filter_coverage[0].state if filter_coverage else "NOT_APPLICABLE"),
        metadata_unknown_rows=(filter_coverage[0].unknown_rows if filter_coverage else 0),
    )


__all__ = [
    "MultiSourceRetrievalCandidate",
    "MultiSourceRetrievalOptions",
    "MultiSourceRetrievalResult",
    "NativeTemporalEvidence",
    "retrieve_multi_source",
]
