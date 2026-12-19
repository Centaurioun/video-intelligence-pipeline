"""Read-only multi-source query with exact manifest provenance binding."""
from __future__ import annotations

from collections.abc import Sequence as AbcSequence
from dataclasses import dataclass, replace
from fractions import Fraction
import math
from pathlib import Path
import re
import stat
from typing import Literal, Sequence

from gate0.inventory import InventoryPayload
from . import local_semantic
from .multi_source_index import _check_manifest_binding
from .reels_contracts import (
    MULTI_SOURCE_HIT_STREAM_MISMATCH,
    MULTI_SOURCE_LOCATION_SET_MISMATCH,
    MULTI_SOURCE_STREAM_SELECTION_CONFLICT,
    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
)
from .semantic_index import SemanticIndexEngine, SemanticSpace
from .source_adapter import (
    MultiSourceManifest,
    SourceManifestEntry,
    _entry_matches_inventory_payload,
    _entry_matches_source_manifest,
    _validate_occurrence_id,
    recover_occurrence_id_from_inventory_payload,
    recover_occurrence_id_from_source_manifest,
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


def _qualified_interval(hit: object, entry: SourceManifestEntry, *,
                        generation_id: str, space_id: str,
                        occurrence_id: str | None, occurrence_state: str,
                        stream_index: int | None, stream_state: str) -> NativeTemporalEvidence | None:
    evidence = getattr(hit, "temporal_interval_evidence", None)
    if type(evidence) is not NativeTemporalEvidence:
        return None
    integer_fields = (evidence.start_pts, evidence.end_pts_exclusive,
                      evidence.timebase_num, evidence.timebase_den, evidence.stream_index)
    if any(type(value) is not int for value in integer_fields):
        return None
    if any(type(value) is not str for value in (
        evidence.source_revision_id, evidence.source_sha256,
        evidence.occurrence_id, evidence.generation_id, evidence.space_id,
        evidence.provenance,
    )):
        return None
    if (evidence.start_pts >= evidence.end_pts_exclusive
            or evidence.timebase_num <= 0 or evidence.timebase_den <= 0
            or evidence.source_revision_id != entry.revision_id
            or evidence.source_sha256 != entry.source_sha256
            or evidence.occurrence_id != occurrence_id
            or occurrence_state != "VERIFIED" or not occurrence_id
            or evidence.stream_index != stream_index or stream_state != "VERIFIED"
            or evidence.generation_id != generation_id or evidence.space_id != space_id
            or evidence.provenance not in {"RETRIEVAL_WINDOW", "EDITORIAL_BOUNDARY"}):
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


def _bind_hit(hit: object, manifest: MultiSourceManifest) -> SourceManifestEntry:
    locator = getattr(hit, "source_path", None)
    digest = getattr(hit, "source_sha256", None)
    if not isinstance(locator, (str, Path)) or not isinstance(digest, str):
        raise ValueError("MULTI_SOURCE_HIT_PROVENANCE_REQUIRED")

    # Keep the locator spelling exact: resolving paths would collapse distinct
    # occurrence identities and could bind a hit to a different manifest row.
    matches = tuple(
        entry for entry in manifest.entries
        if str(entry.source_path) == str(locator) and entry.source_sha256 == digest
    )
    if len(matches) != 1:
        raise ValueError("MULTI_SOURCE_HIT_MANIFEST_BINDING_FAILED")
    return matches[0]


def _bind_hit_at_location(
    hit: object, manifest: MultiSourceManifest, locator: str
) -> SourceManifestEntry:
    digest = getattr(hit, "source_sha256", None)
    if not isinstance(digest, str) or _SHA256_RE.fullmatch(digest) is None:
        raise ValueError("MULTI_SOURCE_HIT_PROVENANCE_REQUIRED")
    matches = tuple(
        entry for entry in manifest.entries
        if str(entry.source_path) == locator and entry.source_sha256 == digest
    )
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


def _resolve_entry_occurrence(
    entry: SourceManifestEntry,
    *,
    inventory_payloads: Sequence[InventoryPayload],
    source_manifest_paths: Sequence[str | Path],
    allowed_inventory_root: str | Path | None,
) -> tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]:
    if entry.occurrence_id is not None:
        occ_id = _validate_occurrence_id(
            entry.occurrence_id,
            revision_id=entry.revision_id,
            source_sha256=entry.source_sha256,
        )
        return occ_id, "VERIFIED"

    recovered: list[str] = []
    for payload in inventory_payloads:
        if type(payload) is InventoryPayload and _entry_matches_inventory_payload(entry, payload):
            recovered.append(recover_occurrence_id_from_inventory_payload(entry, payload))
    for sm_path in source_manifest_paths:
        if _entry_matches_source_manifest(entry, sm_path, allowed_root=allowed_inventory_root):
            recovered.append(
                recover_occurrence_id_from_source_manifest(
                    entry, sm_path, allowed_root=allowed_inventory_root
                )
            )
    if not recovered:
        return None, "NOT_RECORDED_IN_V1_MANIFEST"
    unique = set(recovered)
    if len(unique) != 1:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return next(iter(unique)), "VERIFIED"


def _candidate_sort_key(cand: MultiSourceRetrievalCandidate) -> tuple[Any, ...]:
    return (
        -cand.score,
        cand.source_sha256.encode("utf-8"),
        Fraction(cand.source_sample_pts * cand.source_timebase_num, cand.source_timebase_den),
        cand.revision_id.encode("utf-8"),
        cand.source_path.encode("utf-8"),
        cand.row_id if cand.row_id is not None else -1,
    )


def retrieve_multi_source(
    index_root: str | Path,
    manifest: MultiSourceManifest,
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
    metadata_filter: object | None = None,
    generation_spec: object | None = None,
) -> MultiSourceRetrievalResult:
    """Query the current semantic generation and bind every hit to ``manifest``.

    Schema-v2 generations and calls with an expected attestation require the
    attested ``query_multi_locations`` path. Occurrence expansion remains
    opt-in; otherwise a located result must identify exactly one manifest
    location. Legacy schema-v1 calls keep their existing query path.
    """
    if not isinstance(manifest, MultiSourceManifest):
        raise TypeError("manifest must be MultiSourceManifest")
    if not isinstance(allow_verified_multi_occurrence_attribution, bool):
        raise TypeError("allow_verified_multi_occurrence_attribution must be bool")
    if not isinstance(runtime, local_semantic.CheckedLocalSemanticRuntime):
        raise ValueError("CHECKED_RUNTIME_REQUIRED")
    if not isinstance(semantic_space, SemanticSpace):
        raise ValueError("SEMANTIC_SPACE_REQUIRED")
    if semantic_space != runtime.semantic_space:
        raise ValueError("SEMANTIC_SPACE_RUNTIME_MISMATCH")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("INVALID_TOP_K")
    texts = [query] if isinstance(query, str) else list(query)
    if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("NO_QUERIES")
    if not callable(getattr(engine, "build_generation_spec", None)):
        raise ValueError("ENGINE_QUERY_REQUIRED")

    root_path = Path(index_root)
    try:
        root_lstat = root_path.lstat()
    except FileNotFoundError:
        root_lstat = None
    if root_lstat is not None:
        if stat.S_ISLNK(root_lstat.st_mode):
            raise ValueError("INDEX_ROOT_SYMLINK_REFUSED")
        if not stat.S_ISDIR(root_lstat.st_mode):
            raise ValueError("INDEX_ROOT_NOT_DIRECTORY")

    spec = generation_spec or engine.build_generation_spec(semantic_space)
    if getattr(spec, "space", None) != semantic_space:
        raise ValueError("GENERATION_SEMANTIC_SPACE_MISMATCH")
    generation_id = getattr(spec, "generation_id", None)
    space_id = getattr(spec, "space_id", None)
    if not isinstance(generation_id, str) or not generation_id:
        raise ValueError("ENGINE_GENERATION_ID_MISSING")
    if not isinstance(space_id, str) or not space_id:
        raise ValueError("ENGINE_SPACE_ID_MISSING")
    _check_manifest_binding(root_path, manifest, generation_id, space_id)

    schema_version = getattr(spec, "schema_version", 1)
    if schema_version not in (1, 2):
        raise ValueError("GENERATION_SCHEMA_UNSUPPORTED")
    attested_query_required = schema_version == 2 or expected_attestation_sha256 is not None
    by_query = None
    filter_coverage = []
    if attested_query_required:
        if expected_attestation_sha256 is None:
            raise ValueError("GENERATION_ATTESTATION_REQUIRED")
        if (
            not isinstance(expected_attestation_sha256, str)
            or _SHA256_RE.fullmatch(expected_attestation_sha256) is None
        ):
            raise ValueError("GENERATION_ATTESTATION_DIGEST_INVALID")
        query_multi = getattr(engine, "query_multi_locations", None)
        if not callable(query_multi):
            raise ValueError("ATTESTED_QUERY_PATH_REQUIRED")
        query_options = dict(
            top_k=top_k,
            expected_attestation_sha256=expected_attestation_sha256,
        )
        if metadata_filter is not None:
            query_options["metadata_filter"] = metadata_filter
            query_options["coverage_out"] = filter_coverage
        by_query = query_multi(
            root_path,
            spec,
            texts,
            runtime.text_embedder,
            **query_options,
        )
        if by_query is None:
            raise ValueError("ATTESTED_QUERY_RESULT_REQUIRED")
    elif not allow_verified_multi_occurrence_attribution:
        if metadata_filter is not None:
            query_multi = getattr(engine, "query_multi_locations", None)
            if not callable(query_multi):
                raise ValueError("FILTERED_QUERY_PATH_REQUIRED")
            by_query = query_multi(root_path, spec, texts, runtime.text_embedder,
                                   top_k=top_k, metadata_filter=metadata_filter,
                                   coverage_out=filter_coverage)
        else:
            by_query = None
        if by_query is not None:
            pass
        elif not callable(getattr(engine, "query", None)):
            raise ValueError("ENGINE_QUERY_REQUIRED")
        else:
            by_query = engine.query(
                root_path, spec, texts, runtime.text_embedder, top_k=top_k
            )

    if not allow_verified_multi_occurrence_attribution:
        candidates: list[MultiSourceRetrievalCandidate] = []
        for text in texts:
            if text not in by_query:
                raise ValueError("ENGINE_QUERY_RESULT_MISSING")
            hits = tuple(by_query[text])
            for hit in hits:
                if attested_query_required:
                    locations = _extract_hit_locations(hit)
                    if len(locations) != 1:
                        raise ValueError("SOURCE_OCCURRENCE_AMBIGUOUS")
                    entry = _bind_hit_at_location(hit, manifest, locations[0])
                else:
                    entry = _bind_hit(hit, manifest)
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
                    hit, entry, generation_id=generation_id, space_id=space_id,
                    occurrence_id=entry.occurrence_id, occurrence_state=occ_state,
                    stream_index=sel_stream, stream_state=stream_state,
                )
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
                    thumbnail_path=getattr(hit, "thumbnail_path", None),
                    thumbnail_status=str(getattr(hit, "thumbnail_status", "NOT_OBSERVED")),
                    occurrence_id=entry.occurrence_id,
                    occurrence_identity_state=occ_state,
                    row_id=hit_row_id,
                    selected_stream_index=sel_stream,
                    stream_attribution_state=stream_state,
                    inventory_digest=entry.inventory_digest,
                    candidate_type="INTERVAL" if interval else "POINT",
                    interval_availability="AVAILABLE" if interval else "UNAVAILABLE",
                    interval_start_pts=interval.start_pts if interval else None,
                    interval_end_pts_exclusive=interval.end_pts_exclusive if interval else None,
                    interval_timebase_num=interval.timebase_num if interval else None,
                    interval_timebase_den=interval.timebase_den if interval else None,
                    interval_provenance=interval.provenance if interval else None,
                ))
        return MultiSourceRetrievalResult(
            manifest_digest=manifest.manifest_digest,
            generation_id=generation_id,
            space_id=space_id,
            candidates=tuple(candidates),
            metadata_filter_state=(filter_coverage[0].state if filter_coverage else "NOT_APPLICABLE"),
            metadata_unknown_rows=(filter_coverage[0].unknown_rows if filter_coverage else 0),
        )

    # Opt-in 6-way provenance-verified attribution
    if by_query is None:
        query_multi = getattr(engine, "query_multi_locations", None)
        if callable(query_multi):
            query_options = {"top_k": top_k}
            if metadata_filter is not None:
                query_options["metadata_filter"] = metadata_filter
            by_query = query_multi(root_path, spec, texts, runtime.text_embedder, **query_options)
        else:
            if not callable(getattr(engine, "query", None)):
                raise ValueError("ENGINE_QUERY_REQUIRED")
            by_query = engine.query(
                root_path, spec, texts, runtime.text_embedder, top_k=top_k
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
            matched_entries = tuple(
                entry for entry in manifest.entries if entry.source_sha256 == digest
            )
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
                _resolve_entry_occurrence(
                    entry,
                    inventory_payloads=inventory_payloads,
                    source_manifest_paths=source_manifest_paths,
                    allowed_inventory_root=allowed_inventory_root,
                )
                for entry in matched_entries
            ]
            if len(matched_entries) > 1:
                occ_ids = [occ_id for occ_id, state in resolved_occurrences if state == "VERIFIED" and occ_id is not None]
                if len(occ_ids) != len(matched_entries) or len(set(occ_ids)) != len(matched_entries):
                    raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)

            for entry, (occ_id, occ_state) in zip(matched_entries, resolved_occurrences):
                interval = _qualified_interval(
                    hit, entry, generation_id=generation_id, space_id=space_id,
                    occurrence_id=occ_id, occurrence_state=occ_state,
                    stream_index=sel_stream, stream_state=stream_state,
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
                    thumbnail_path=getattr(hit, "thumbnail_path", None),
                    thumbnail_status=str(getattr(hit, "thumbnail_status", "NOT_OBSERVED")),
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
        manifest_digest=manifest.manifest_digest,
        generation_id=generation_id,
        space_id=space_id,
        candidates=tuple(all_candidates),
        metadata_filter_state=(filter_coverage[0].state if filter_coverage else "NOT_APPLICABLE"),
        metadata_unknown_rows=(filter_coverage[0].unknown_rows if filter_coverage else 0),
    )


__all__ = [
    "MultiSourceRetrievalCandidate",
    "MultiSourceRetrievalResult",
    "NativeTemporalEvidence",
    "retrieve_multi_source",
]
