"""Read-only multi-source query with exact manifest provenance binding."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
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
from ._multi_source_candidates import (
    RetrievalContext,
    candidate_sort_key as _candidate_sort_key,
    collect_multi_occurrence_candidates,
    collect_single_location_candidates,
)
from ._multi_source_hit_binding import (
    resolve_hit_stream_attribution as _resolve_hit_stream_attribution,
)
from ._multi_source_locations import (
    extract_hit_locations as _extract_hit_locations,
)
from ._multi_source_validation import (
    normalize_query_texts,
    require_query_engine,
    resolve_generation_spec,
    validate_index_root,
    validate_retrieval_inputs,
)
from .multi_source_index import _check_manifest_binding
from .semantic_index import SemanticIndexEngine, SemanticSpace
from .source_adapter import (
    IndexedMultiSourceManifest,
    MultiSourceManifest,
    SourceManifestEntry,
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


def _qualified_interval(
    hit: object,
    entry: SourceManifestEntry,
    *,
    generation_id: str,
    space_id: str,
    occurrence_id: str | None,
    occurrence_state: str,
    stream_index: int | None,
    stream_state: str,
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
        or evidence.occurrence_id != occurrence_id
        or occurrence_state != "VERIFIED"
        or not occurrence_id
        or evidence.stream_index != stream_index
        or stream_state != "VERIFIED"
        or evidence.generation_id != generation_id
        or evidence.space_id != space_id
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


def _invoke_filtered_query_multi(
    engine: SemanticIndexEngine,
    query_request: EngineQueryRequest,
    metadata_filter: object,
    filter_coverage: list[Any],
) -> dict[str, Sequence[object]]:
    query_multi = getattr(engine, "query_multi_locations", None)
    if not callable(query_multi):
        raise ValueError("FILTERED_QUERY_PATH_REQUIRED")
    query_options: dict[str, Any] = {
        "top_k": query_request.top_k,
        "metadata_filter": metadata_filter,
        "coverage_out": filter_coverage,
    }
    if query_request.expected_attestation_sha256 is not None:
        if not supports_expected_attestation_kwarg(query_multi):
            raise ValueError("ENGINE_ATTESTATION_UNSUPPORTED")
        query_options["expected_attestation_sha256"] = query_request.expected_attestation_sha256
    return query_multi(
        query_request.root_path,
        query_request.spec,
        query_request.texts,
        query_request.text_embedder,
        **query_options,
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
    metadata_filter: object | None = None,
    generation_spec: object | None = None,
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
    validate_retrieval_inputs(
        runtime,
        semantic_space,
        allow_verified_multi_occurrence_attribution,
        top_k,
    )
    validate_expected_attestation_sha256(expected_attestation_sha256)
    texts = normalize_query_texts(query)
    require_query_engine(engine)
    root_path = validate_index_root(index_root)
    spec, generation_id, space_id = resolve_generation_spec(
        engine,
        semantic_space,
        generation_spec=generation_spec,
        expected_attestation_sha256=expected_attestation_sha256,
    )
    _check_manifest_binding(root_path, resolved_manifest, generation_id, space_id)
    query_request = EngineQueryRequest(
        root_path=root_path,
        spec=spec,
        texts=texts,
        text_embedder=runtime.text_embedder,
        top_k=top_k,
        expected_attestation_sha256=expected_attestation_sha256,
    )
    filter_coverage: list[Any] = []
    ctx = RetrievalContext(
        generation_id=generation_id,
        space_id=space_id,
        lookup=lookup,
        candidate_cls=MultiSourceRetrievalCandidate,
        interval_resolver=_qualified_interval,
    )
    if not allow_verified_multi_occurrence_attribution:
        if metadata_filter is not None:
            by_query = _invoke_filtered_query_multi(
                engine, query_request, metadata_filter, filter_coverage
            )
        else:
            query_fn = getattr(engine, "query", None)
            if not callable(query_fn):
                raise ValueError("ENGINE_QUERY_REQUIRED")
            by_query = invoke_engine_query(query_fn, query_request)
        candidates = collect_single_location_candidates(texts, by_query, ctx)
    else:
        if metadata_filter is not None:
            by_query = _invoke_filtered_query_multi(
                engine, query_request, metadata_filter, filter_coverage
            )
        else:
            if not callable(getattr(engine, "query_multi_locations", None)) and not callable(
                getattr(engine, "query", None)
            ):
                raise ValueError("ENGINE_QUERY_REQUIRED")
            by_query = invoke_multi_location_query(engine, query_request)
        occurrence_cache = CallScopedOccurrenceCache(
            inventory_payloads=inventory_payloads,
            source_manifest_paths=source_manifest_paths,
            allowed_inventory_root=allowed_inventory_root,
        )
        candidates = collect_multi_occurrence_candidates(
            texts, by_query, ctx, occurrence_cache
        )
    return MultiSourceRetrievalResult(
        manifest_digest=resolved_manifest.manifest_digest,
        generation_id=generation_id,
        space_id=space_id,
        candidates=candidates,
        metadata_filter_state=(filter_coverage[0].state if filter_coverage else "NOT_APPLICABLE"),
        metadata_unknown_rows=(filter_coverage[0].unknown_rows if filter_coverage else 0),
    )


__all__ = [
    "MultiSourceRetrievalCandidate",
    "MultiSourceRetrievalResult",
    "NativeTemporalEvidence",
    "retrieve_multi_source",
]
