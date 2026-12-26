"""Read-only multi-source query with exact manifest provenance binding."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Sequence

from gate0.inventory import InventoryPayload
from . import local_semantic
from ._attestation_dispatch import (
    EngineQueryRequest,
    invoke_engine_query,
    invoke_multi_location_query,
    validate_expected_attestation_sha256,
)
from ._manifest_binding import CallScopedOccurrenceCache, resolve_manifest_lookup
from ._multi_source_candidates import (
    RetrievalContext,
    collect_multi_occurrence_candidates,
    collect_single_location_candidates,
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
from .source_adapter import IndexedMultiSourceManifest, MultiSourceManifest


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
    spec, generation_id, space_id = resolve_generation_spec(engine, semantic_space)
    _check_manifest_binding(root_path, resolved_manifest, generation_id, space_id)
    query_request = EngineQueryRequest(
        root_path=root_path,
        spec=spec,
        texts=texts,
        text_embedder=runtime.text_embedder,
        top_k=top_k,
        expected_attestation_sha256=expected_attestation_sha256,
    )
    ctx = RetrievalContext(
        generation_id=generation_id,
        space_id=space_id,
        lookup=lookup,
        candidate_cls=MultiSourceRetrievalCandidate,
    )
    if not allow_verified_multi_occurrence_attribution:
        by_query = invoke_engine_query(engine.query, query_request)
        candidates = collect_single_location_candidates(texts, by_query, ctx)
    else:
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
    )


__all__ = [
    "MultiSourceRetrievalCandidate",
    "MultiSourceRetrievalResult",
    "retrieve_multi_source",
]
