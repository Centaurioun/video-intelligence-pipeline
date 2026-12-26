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

_SHA256_RE = re.compile(r"[0-9a-f]{64}")
ALLOWED_THUMBNAIL_STATUSES = frozenset({"PRESENT", "MISSING", "NOT_OBSERVED", "NOT_REQUESTED"})


def _is_valid_thumbnail_path(thumbnail_path: Any) -> bool:
    if not isinstance(thumbnail_path, str):
        return False
    if not thumbnail_path.strip():
        return False
    return "\x00" not in thumbnail_path


def validate_thumbnail_state(
    thumbnail_path: Any,
    thumbnail_status: Any,
) -> tuple[str | None, str]:
    """Validate thumbnail_status vocabulary and thumbnail_path consistency fail-closed."""
    if not isinstance(thumbnail_status, str):
        raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_STATUS_INVALID")
    if thumbnail_status not in ALLOWED_THUMBNAIL_STATUSES:
        raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_STATUS_INVALID")
    if thumbnail_status == "PRESENT":
        if not _is_valid_thumbnail_path(thumbnail_path):
            raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_PATH_REQUIRED")
        return thumbnail_path, thumbnail_status
    if thumbnail_path is not None:
        raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_STATE_CONFLICT")
    return None, thumbnail_status


def _validate_hit_score(score: object) -> float:
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ValueError("MULTI_SOURCE_HIT_SCORE_INVALID")
    if not math.isfinite(score):
        raise ValueError("MULTI_SOURCE_HIT_SCORE_INVALID")
    return float(score)


def _validate_hit_thumbnail(hit: object) -> tuple[str | None, str]:
    return validate_thumbnail_state(
        getattr(hit, "thumbnail_path", None),
        getattr(hit, "thumbnail_status", "NOT_OBSERVED"),
    )


@dataclass(frozen=True)
class _ValidatedHit:
    query: str
    rank: int
    score: float
    generation_id: str
    space_id: str
    pts: int
    tb_num: int
    tb_den: int
    timestamp_human: str
    thumb_path: str | None
    thumb_status: str
    row_id: int | None
    sel_stream: int | None
    stream_state: Literal["VERIFIED", "UNPROVEN_STREAM_ATTRIBUTION"]

    def to_candidate(
        self,
        entry: SourceManifestEntry,
        occ_id: str | None,
        occ_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"],
    ) -> MultiSourceRetrievalCandidate:
        return MultiSourceRetrievalCandidate(
            query=self.query,
            rank=self.rank,
            score=self.score,
            revision_id=entry.revision_id,
            content_id=entry.content_id,
            source_path=str(entry.source_path),
            source_sha256=entry.source_sha256,
            generation_id=self.generation_id,
            space_id=self.space_id,
            source_sample_pts=self.pts,
            source_timebase_num=self.tb_num,
            source_timebase_den=self.tb_den,
            timestamp_human=self.timestamp_human,
            thumbnail_path=self.thumb_path,
            thumbnail_status=self.thumb_status,
            occurrence_id=occ_id,
            occurrence_identity_state=occ_state,
            row_id=self.row_id,
            selected_stream_index=self.sel_stream,
            stream_attribution_state=self.stream_state,
            inventory_digest=entry.inventory_digest,
        )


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
    validate_expected_attestation_sha256(expected_attestation_sha256)
    texts = [query] if isinstance(query, str) else list(query)
    if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("NO_QUERIES")
    if not callable(getattr(engine, "build_generation_spec", None)) or not callable(
        getattr(engine, "query", None)
    ):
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

    spec = engine.build_generation_spec(semantic_space)
    if getattr(spec, "space", None) != semantic_space:
        raise ValueError("GENERATION_SEMANTIC_SPACE_MISMATCH")
    generation_id = getattr(spec, "generation_id", None)
    space_id = getattr(spec, "space_id", None)
    if not isinstance(generation_id, str) or not generation_id:
        raise ValueError("ENGINE_GENERATION_ID_MISSING")
    if not isinstance(space_id, str) or not space_id:
        raise ValueError("ENGINE_SPACE_ID_MISSING")
    _check_manifest_binding(root_path, resolved_manifest, generation_id, space_id)
    query_request = EngineQueryRequest(
        root_path=root_path,
        spec=spec,
        texts=texts,
        text_embedder=runtime.text_embedder,
        top_k=top_k,
        expected_attestation_sha256=expected_attestation_sha256,
    )

    if not allow_verified_multi_occurrence_attribution:
        by_query = invoke_engine_query(engine.query, query_request)
        candidates: list[MultiSourceRetrievalCandidate] = []
        for text in texts:
            if text not in by_query:
                raise ValueError("ENGINE_QUERY_RESULT_MISSING")
            hits = tuple(by_query[text])
            for hit in hits:
                entry = _bind_hit(hit, lookup.entries_by_locator_and_sha256)
                rank = getattr(hit, "rank", None)
                score = _validate_hit_score(getattr(hit, "score", None))
                pts = getattr(hit, "pts", None)
                tb_num = getattr(hit, "timebase_num", None)
                tb_den = getattr(hit, "timebase_den", None)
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
                thumb_path, thumb_status = _validate_hit_thumbnail(hit)
                validated = _ValidatedHit(
                    query=text, rank=rank, score=score, generation_id=generation_id,
                    space_id=space_id, pts=pts, tb_num=tb_num, tb_den=tb_den,
                    timestamp_human=str(getattr(hit, "timestamp_human", "")),
                    thumb_path=thumb_path, thumb_status=thumb_status,
                    row_id=hit_row_id, sel_stream=sel_stream, stream_state=stream_state,
                )
                candidates.append(validated.to_candidate(entry, entry.occurrence_id, occ_state))
        return MultiSourceRetrievalResult(
            manifest_digest=resolved_manifest.manifest_digest,
            generation_id=generation_id,
            space_id=space_id,
            candidates=tuple(candidates),
        )

    # Opt-in 6-way provenance-verified attribution
    by_query = invoke_multi_location_query(engine, query_request)
    occurrence_cache = CallScopedOccurrenceCache(
        inventory_payloads=inventory_payloads,
        source_manifest_paths=source_manifest_paths,
        allowed_inventory_root=allowed_inventory_root,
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
            score = _validate_hit_score(getattr(hit, "score", None))
            pts = getattr(hit, "pts", None)
            tb_num = getattr(hit, "timebase_num", None)
            tb_den = getattr(hit, "timebase_den", None)
            row_id = getattr(hit, "row_id", None)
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

            thumb_path, thumb_status = _validate_hit_thumbnail(hit)
            validated = _ValidatedHit(
                query=text, rank=rank, score=score, generation_id=generation_id,
                space_id=space_id, pts=pts, tb_num=tb_num, tb_den=tb_den,
                timestamp_human=str(getattr(hit, "timestamp_human", "")),
                thumb_path=thumb_path, thumb_status=thumb_status,
                row_id=row_id, sel_stream=sel_stream, stream_state=stream_state,
            )

            for entry, (occ_id, occ_state) in zip(matched_entries, resolved_occurrences):
                query_candidates.append(validated.to_candidate(entry, occ_id, occ_state))

        query_candidates.sort(key=_candidate_sort_key)
        for new_rank, cand in enumerate(query_candidates, start=1):
            all_candidates.append(replace(cand, rank=new_rank))

    return MultiSourceRetrievalResult(
        manifest_digest=resolved_manifest.manifest_digest,
        generation_id=generation_id,
        space_id=space_id,
        candidates=tuple(all_candidates),
    )


__all__ = [
    "ALLOWED_THUMBNAIL_STATUSES",
    "MultiSourceRetrievalCandidate",
    "MultiSourceRetrievalResult",
    "retrieve_multi_source",
    "validate_thumbnail_state",
]
