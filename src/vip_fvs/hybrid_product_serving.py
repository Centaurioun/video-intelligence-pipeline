"""Shared read-only product service for genuine hybrid POINT retrieval."""
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from .discovery_service import (
    DiscoveryCandidate,
    DiscoveryExecutionContext,
    _CandidateReferenceBinding,
    _public_candidate,
    _reference_scope,
    _resolve_candidate_reference,
)
from .hybrid_retrieval import (
    RRF_K,
    DensePointHit,
    HybridCandidate,
    HybridUnavailable,
    fuse_hybrid,
)
from .lexical_sidecar import (
    LexicalHit,
    LexicalScope,
    LexicalSearchResult,
    LexicalSidecar,
    LexicalSourceRecord,
    PointIdentity,
    SidecarState,
)
from .local_semantic import (
    CheckedLocalSemanticRuntime,
    CheckedRealEG2Runtime,
    CheckedSyntheticEG2Runtime,
    is_controlled_real_runtime,
    real_eg2_point_local_runtime,
    semantic_space_for_real_eg2_profile,
)
from .multi_query import discover_with_terminology
from .point_metadata_snapshot import (
    REAL_EG2_QUALIFICATION_V1,
    SYNTHETIC_QUALIFICATION_V1,
    PointMetadataSnapshot,
    _runtime_identity,
    validate_derived_storage_separation,
    verify_canonical_point_evidence,
    verify_point_metadata_snapshot,
)
from .video_serving import _validate_index_root

_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")
_SAFE_PUBLIC_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
_MAX_LEXICAL_VARIANTS = 5


@dataclass(frozen=True)
class _LexicalVariantSearchOptions:
    limit: int
    exact_terms: tuple[str, ...]
    exact_term_provenance: str | None
    expected_records: tuple[LexicalSourceRecord, ...]


def _validate_public_token(value: str) -> str:
    if type(value) is not str or _SAFE_PUBLIC_TOKEN.fullmatch(value) is None:
        raise ValueError("HYBRID_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER")
    return value


def _lexical_query_variants(
    original_query: str,
    exact_terms: tuple[str, ...],
) -> tuple[str, ...]:
    deduped = dict.fromkeys(
        term.strip() for term in (original_query, *exact_terms) if term.strip()
    )
    return tuple(deduped)[:_MAX_LEXICAL_VARIANTS]


def _run_single_lexical_variant(
    sidecar: LexicalSidecar,
    variant: str,
    options: _LexicalVariantSearchOptions,
) -> tuple[LexicalHit, ...]:
    result = sidecar.search(
        variant,
        limit=options.limit,
        exact_terms=options.exact_terms,
        exact_term_provenance=options.exact_term_provenance,
        expected_metadata_snapshot_id=sidecar.metadata_snapshot_id,
        expected_records=options.expected_records,
    )
    if result.state is SidecarState.UNAVAILABLE:
        raise HybridUnavailable(result.error_code or "LEXICAL_SIDECAR_UNAVAILABLE")
    return result.hits if result.state is SidecarState.AVAILABLE else ()


def _collect_lexical_variant_hits(
    sidecar: LexicalSidecar,
    variants: tuple[str, ...],
    options: _LexicalVariantSearchOptions,
) -> list[LexicalHit]:
    hits: list[LexicalHit] = []
    for variant in variants:
        hits.extend(_run_single_lexical_variant(sidecar, variant, options))
    return hits


def _rrf_score(hits: list[LexicalHit]) -> float:
    return sum(1.0 / (RRF_K + hit.rank) for hit in hits)


def _merged_exact_term_matches(hits: list[LexicalHit]) -> tuple[str, ...]:
    merged: list[str] = []
    for hit in hits:
        merged.extend(hit.exact_term_matches)
    return tuple(dict.fromkeys(merged))


def _first_exact_term_provenance(hits: list[LexicalHit]) -> str | None:
    for hit in hits:
        if hit.exact_term_provenance:
            return hit.exact_term_provenance
    return None


def _merge_fused_lexical_hit(hits: list[LexicalHit], rank: int) -> LexicalHit:
    best_hit = min(hits, key=lambda item: item.rank)
    matches = _merged_exact_term_matches(hits)
    provenance = _first_exact_term_provenance(hits) if matches else None
    return LexicalHit(
        point_key=best_hit.point_key,
        identity=best_hit.identity,
        metadata_snapshot_id=best_hit.metadata_snapshot_id,
        text=best_hit.text,
        provenance_ref=best_hit.provenance_ref,
        source_digest=best_hit.source_digest,
        rank=rank,
        query=best_hit.query,
        exact_term_matches=matches,
        exact_term_provenance=provenance,
    )


def _fuse_lexical_variant_hits(
    variant_hits: list[LexicalHit],
    limit: int,
) -> tuple[LexicalHit, ...]:
    grouped: dict[str, list[LexicalHit]] = {}
    for hit in variant_hits:
        grouped.setdefault(hit.point_key, []).append(hit)
    ordered = sorted(
        grouped.items(),
        key=lambda pair: (-_rrf_score(pair[1]), pair[0]),
    )[:limit]
    return tuple(
        _merge_fused_lexical_hit(items, rank)
        for rank, (_, items) in enumerate(ordered, 1)
    )


def _search_lexical_variants(
    sidecar: LexicalSidecar,
    original_query: str,
    options: _LexicalVariantSearchOptions,
) -> LexicalSearchResult:
    variants = _lexical_query_variants(original_query, options.exact_terms)
    variant_hits = _collect_lexical_variant_hits(sidecar, variants, options)
    fused_hits = _fuse_lexical_variant_hits(variant_hits, options.limit)
    state = SidecarState.AVAILABLE if fused_hits else SidecarState.EMPTY
    return LexicalSearchResult(
        state,
        sidecar.scope,
        sidecar.metadata_snapshot_id,
        original_query,
        fused_hits,
    )


def search_admitted_points_hybrid(
    *,
    query: str,
    context: DiscoveryExecutionContext,
    sidecar_path: Path | None = None,
    sidecar_storage_root: Path | None = None,
    expected_snapshot_sha256: str | None = None,
    snapshot: PointMetadataSnapshot | None = None,
    top_k: int = 10,
    per_query_top_k: int = 10,
    metadata_filter: Any = None,
    _allow_test_double_control_flow: bool = False,
) -> Mapping[str, Any]:
    """Run dense terminology-expanded retrieval + FTS5 lexical sidecar + RRF K=60."""
    if type(query) is not str or not query.strip():
        raise ValueError("INVALID_HYBRID_QUERY")
    if type(top_k) is not int or not 1 <= top_k <= 1000:
        raise ValueError("INVALID_HYBRID_TOP_K")
    if type(per_query_top_k) is not int or not 1 <= per_query_top_k <= 1000:
        raise ValueError("INVALID_HYBRID_TOP_K")
    if not isinstance(context, DiscoveryExecutionContext):
        raise TypeError("DISCOVERY_CONTEXT_REQUIRED")
    if metadata_filter is not None:
        raise ValueError("HYBRID_METADATA_FILTER_UNSUPPORTED")
    if context.activation_catalog is not None or context.activation_slot_id is not None:
        raise HybridUnavailable("HYBRID_DYNAMIC_ACTIVATION_CATALOG_UNSUPPORTED")
    effective_context = context
    expected_qualification = SYNTHETIC_QUALIFICATION_V1
    if isinstance(context.runtime, CheckedRealEG2Runtime):
        if not _allow_test_double_control_flow and not is_controlled_real_runtime(context.runtime):
            raise ValueError("REAL_EG2_CONTROLLED_RUNTIME_REQUIRED")
        if context.runtime.profile.representation_kind != "POINT":
            raise ValueError("REAL_EG2_POINT_PROFILE_REQUIRED")
        if context.semantic_space != semantic_space_for_real_eg2_profile(context.runtime.profile):
            raise ValueError("HYBRID_RUNTIME_SEMANTIC_SPACE_MISMATCH")
        expected_qualification = REAL_EG2_QUALIFICATION_V1
        effective_context = replace(context, runtime=real_eg2_point_local_runtime(context.runtime))
    elif isinstance(context.runtime, (CheckedLocalSemanticRuntime, CheckedSyntheticEG2Runtime)):
        if isinstance(context.runtime, CheckedLocalSemanticRuntime) and not context.runtime.fake:
            raise ValueError("HYBRID_SYNTHETIC_RUNTIME_REQUIRED")
        if getattr(context.runtime, "semantic_space", None) != context.semantic_space:
            raise ValueError("HYBRID_RUNTIME_SEMANTIC_SPACE_MISMATCH")
    else:
        raise ValueError("HYBRID_CHECKED_RUNTIME_REQUIRED")
    _validate_index_root(Path(context.index_root))

    trusted_snapshot = snapshot if snapshot is not None else getattr(context, "point_metadata_snapshot", None)
    trusted_digest = expected_snapshot_sha256 or getattr(context, "expected_point_snapshot_sha256", None)
    if type(trusted_digest) is not str or _SHA256_RE.fullmatch(trusted_digest) is None:
        raise ValueError("INVALID_EXPECTED_METADATA_SNAPSHOT")
    if not isinstance(trusted_snapshot, PointMetadataSnapshot):
        raise ValueError("POINT_METADATA_SNAPSHOT_REQUIRED")

    effective_sidecar = sidecar_path if sidecar_path is not None else getattr(context, "point_sidecar_path", None)
    effective_derived_root = (
        sidecar_storage_root if sidecar_storage_root is not None else getattr(context, "derived_storage_root", None)
    )
    if effective_sidecar is not None:
        validate_derived_storage_separation(
            Path(effective_sidecar),
            effective_derived_root,
            index_root=Path(context.index_root),
        )

    entries = tuple(getattr(context.manifest, "entries", ()))
    if len(entries) != 1:
        raise ValueError("HYBRID_SINGLE_SOURCE_REVISION_REQUIRED")
    entry = entries[0]

    spec = (
        getattr(context, "active_generation_spec", None)
        or context.engine.build_generation_spec(context.semantic_space)
    )
    runtime_id = _runtime_identity(context.runtime)
    expected_scope = LexicalScope(
        generation_id=spec.generation_id,
        revision_id=entry.revision_id,
        representation="POINT",
        semantic_space_id=spec.space_id,
        runtime_identity=runtime_id,
    )

    verified_snapshot = verify_point_metadata_snapshot(
        trusted_snapshot,
        expected_snapshot_sha256=trusted_digest,
        expected_scope=expected_scope,
        expected_manifest_digest=context.manifest.manifest_digest,
        expected_attestation_sha256=getattr(context, "expected_attestation_sha256", None),
        expected_synthetic_qualification=expected_qualification,
    )
    for rec in verified_snapshot.records:
        _validate_public_token(rec.source_revision_id)
        _validate_public_token(rec.occurrence_id)

    term_result = discover_with_terminology(
        query,
        context=effective_context,
        top_k=per_query_top_k,
        per_query_top_k=per_query_top_k,
        metadata_filter=None,
    )
    retrieval = term_result.retrieval
    if retrieval.status == "ABSTAIN":
        return {
            "operation": "query-point-hybrid",
            "status": "ABSTAIN",
            "error_code": retrieval.error_code,
            "lexical_state": SidecarState.ABSENT.value,
            "metadata_snapshot_id": trusted_digest,
            "original_query": term_result.original_query,
            "terminology": {
                "lookup_key": term_result.terminology.lookup_key,
                "canonical_terms": list(term_result.terminology.canonical_terms),
                "status": term_result.terminology.status.value,
            },
            "queries": list(retrieval.queries),
            "representation_kind": "POINT",
            "candidates": [],
        }

    dense_hits: list[DensePointHit] = []
    dense_bindings_by_point_key: dict[str, _CandidateReferenceBinding] = {}
    for fused in retrieval.candidates:
        binding = _resolve_candidate_reference(context, fused.candidate.candidate_ref)
        internal = binding.candidate
        if (
            binding.generation_id != spec.generation_id
            or binding.semantic_space_id != spec.space_id
            or binding.source_revision_id != entry.revision_id
        ):
            raise HybridUnavailable("HYBRID_ACTIVE_CONTEXT_MISMATCH")
        if (
            not isinstance(binding.source_occurrence_id, str)
            or getattr(internal, "occurrence_identity_state", None) != "VERIFIED"
            or getattr(internal, "stream_attribution_state", None) != "VERIFIED"
            or type(getattr(internal, "selected_stream_index", None)) is not int
        ):
            raise HybridUnavailable("HYBRID_DENSE_IDENTITY_UNVERIFIED")
        identity = PointIdentity(
            generation_id=binding.generation_id,
            source_revision_id=binding.source_revision_id,
            representation="POINT",
            semantic_space_id=binding.semantic_space_id,
            runtime_identity=runtime_id,
            occurrence_id=binding.source_occurrence_id,
            source_sample_pts=internal.source_sample_pts,
            source_timebase_num=internal.source_timebase_num,
            source_timebase_den=internal.source_timebase_den,
            selected_stream_index=internal.selected_stream_index,
            occurrence_identity_state="VERIFIED",
            stream_attribution_state="VERIFIED",
        )
        matched_query = fused.query_scores[0].query if fused.query_scores else term_result.original_query
        hit = DensePointHit(
            identity=identity,
            rank=fused.rank,
            payload={
                "fused_score": fused.fused_score,
                "dense_rank": fused.candidate.rank,
                "dense_score": fused.candidate.score,
                "evidence_class": fused.candidate.evidence_class,
                "binding_eligible": False,
                "source_availability": fused.candidate.source_availability,
                "preview_availability": fused.candidate.preview_availability,
            },
            query=matched_query,
        )
        dense_bindings_by_point_key[hit.point_key] = binding
        dense_hits.append(hit)

    exact_terms: tuple[str, ...] = ()
    exact_term_provenance: str | None = None
    term_status = term_result.terminology.status.value
    if term_status in {"CANONICAL", "ALIAS"} and term_result.terminology.canonical_terms:
        exact_terms = tuple(term_result.terminology.canonical_terms[:4])
        exact_term_provenance = f"terminology:{term_status}:{term_result.terminology.lookup_key}"

    if effective_sidecar is None or not Path(effective_sidecar).exists():
        lexical_result = LexicalSearchResult(
            SidecarState.ABSENT,
            expected_scope,
            trusted_digest,
            term_result.original_query,
            (),
        )
    else:
        sidecar = LexicalSidecar(
            effective_sidecar,
            expected_scope,
            trusted_digest,
            storage_root=effective_derived_root,
        )
        trusted_lexical_records = tuple(
            record.to_lexical_source_record(expected_scope)
            for record in verified_snapshot.records
        )
        lexical_result = _search_lexical_variants(
            sidecar,
            term_result.original_query,
            _LexicalVariantSearchOptions(
                limit=per_query_top_k,
                exact_terms=exact_terms,
                exact_term_provenance=exact_term_provenance,
                expected_records=trusted_lexical_records,
            ),
        )

    if lexical_result.hits:
        digest_by_key = {
            stable_key: record.source_digest
            for record in verified_snapshot.records
            for stable_key in (record.to_lexical_source_record(expected_scope).point_key,)
        }
        try:
            verify_canonical_point_evidence(
                context.index_root,
                spec.generation_id,
                context.manifest,
                expected_revision_id=entry.revision_id,
                identities=[hit.identity for hit in lexical_result.hits],
                spec=spec,
                engine=context.engine,
                expected_attestation_sha256=getattr(context, "expected_attestation_sha256", None),
                source_digests=[digest_by_key[hit.point_key] for hit in lexical_result.hits],
                inventory_payloads=context.inventory_payloads,
                source_manifest_paths=context.source_manifest_paths,
                allowed_inventory_root=context.allowed_inventory_root,
            )
        except Exception as exc:
            raise HybridUnavailable("LEXICAL_CANONICAL_MATERIALIZATION_FAILED") from exc

    hybrid_result = fuse_hybrid(
        dense_hits,
        lexical_result,
        expected_scope=expected_scope,
        expected_metadata_snapshot_id=trusted_digest,
        top_k=top_k,
    )

    canonical_meta_by_locator: dict[tuple[int, int, int, int], object] = {}
    if any(cand.point_key not in dense_bindings_by_point_key for cand in hybrid_result.candidates):
        from .semantic_index import PersistentLocalSemanticIndexEngine
        resolver = (
            effective_context.engine
            if hasattr(effective_context.engine, "resolve_canonical_points")
            else PersistentLocalSemanticIndexEngine()
        )
        expected_location = str(entry.source_path)
        for meta in resolver.resolve_canonical_points(
            Path(effective_context.index_root),
            spec,
            source_sha256=entry.source_sha256,
            stream_index=entry.selected_stream_index,
            expected_attestation_sha256=getattr(effective_context, "expected_attestation_sha256", None),
        ):
            if (
                getattr(meta, "active", False)
                and getattr(meta, "source_sha256", None) == entry.source_sha256
                and getattr(meta, "stream_index", None) == entry.selected_stream_index
                and expected_location in getattr(meta, "registered_locations", ())
            ):
                key = (
                    int(meta.stream_index),
                    int(meta.pts),
                    int(meta.timebase_num),
                    int(meta.timebase_den),
                )
                canonical_meta_by_locator.setdefault(key, meta)

    from .multi_source_retrieval import MultiSourceRetrievalCandidate
    reference_scope = _reference_scope(effective_context, spec)
    effective_context.reference_store.activate_scope(reference_scope)
    identity_refs: dict[tuple[str, str], str] = {}
    registered_count = 0
    serialized_candidates: list[dict[str, Any]] = []
    for cand in hybrid_result.candidates:
        public_cand: DiscoveryCandidate | None = None
        eligible = (
            cand.identity.occurrence_identity_state == "VERIFIED"
            and cand.identity.stream_attribution_state == "VERIFIED"
            and isinstance(cand.identity.occurrence_id, str)
            and bool(cand.identity.occurrence_id)
            and type(cand.identity.selected_stream_index) is int
            and cand.identity.selected_stream_index >= 0
            and cand.identity.generation_id == spec.generation_id
            and cand.identity.semantic_space_id == spec.space_id
            and cand.identity.source_revision_id == entry.revision_id
            and registered_count < effective_context.reference_store.capacity
        )
        if eligible:
            matched_query = cand.query_provenance[0][1] if cand.query_provenance else term_result.original_query
            base_binding = dense_bindings_by_point_key.get(cand.point_key)
            if base_binding is not None:
                internal = replace(
                    base_binding.candidate,
                    rank=cand.rank,
                    score=cand.score,
                    query=matched_query,
                    binding_eligible=False,
                )
            else:
                meta = canonical_meta_by_locator.get((
                    cand.identity.selected_stream_index,
                    cand.identity.source_sample_pts,
                    cand.identity.source_timebase_num,
                    cand.identity.source_timebase_den,
                ))
                raw_row_id = getattr(meta, "row_id", None) if meta is not None else None
                row_id = raw_row_id if type(raw_row_id) is int and raw_row_id >= 0 else None
                internal = MultiSourceRetrievalCandidate(
                    query=matched_query,
                    rank=cand.rank,
                    score=cand.score,
                    revision_id=entry.revision_id,
                    content_id=entry.content_id,
                    source_path=str(entry.source_path),
                    source_sha256=entry.source_sha256,
                    generation_id=spec.generation_id,
                    space_id=spec.space_id,
                    source_sample_pts=cand.identity.source_sample_pts,
                    source_timebase_num=cand.identity.source_timebase_num,
                    source_timebase_den=cand.identity.source_timebase_den,
                    timestamp_human=getattr(meta, "timestamp_human", "") or "",
                    thumbnail_path=getattr(meta, "thumbnail_path", None),
                    thumbnail_status=getattr(meta, "thumbnail_status", None) or "NOT_OBSERVED",
                    candidate_type="POINT",
                    evidence_class="MATCHED",
                    binding_eligible=False,
                    occurrence_id=cand.identity.occurrence_id,
                    occurrence_identity_state="VERIFIED",
                    row_id=row_id,
                    selected_stream_index=cand.identity.selected_stream_index,
                    stream_attribution_state="VERIFIED",
                    inventory_digest=entry.inventory_digest,
                )
            public_cand = _public_candidate(
                internal,
                rank=cand.rank,
                context=effective_context,
                identity_refs=identity_refs,
                expected_generation_id=spec.generation_id,
                expected_space_id=spec.space_id,
            )
            registered = effective_context.reference_store.register(
                public_cand.candidate_ref,
                _CandidateReferenceBinding(
                    candidate=internal,
                    public_candidate=public_cand,
                    generation_id=spec.generation_id,
                    semantic_space_id=spec.space_id,
                    source_revision_id=entry.revision_id,
                    source_occurrence_id=cand.identity.occurrence_id,
                ),
                scope=reference_scope,
            )
            if not registered:
                raise HybridUnavailable("DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")
            registered_count += 1
        serialized_candidates.append(_serialize_candidate(cand, public_candidate=public_cand))

    return {
        "operation": "query-point-hybrid",
        "status": hybrid_result.status.value,
        "error_code": None,
        "lexical_state": hybrid_result.lexical_state.value,
        "metadata_snapshot_id": hybrid_result.metadata_snapshot_id,
        "original_query": term_result.original_query,
        "terminology": {
            "lookup_key": term_result.terminology.lookup_key,
            "canonical_terms": list(term_result.terminology.canonical_terms),
            "status": term_result.terminology.status.value,
        },
        "queries": list(retrieval.queries),
        "representation_kind": "POINT",
        "candidates": serialized_candidates,
    }


def _serialize_candidate(
    cand: HybridCandidate,
    *,
    public_candidate: DiscoveryCandidate | None = None,
) -> dict[str, Any]:
    channels = dict(cand.channel_ranks)
    dense_payload = cand.dense_payload if isinstance(cand.dense_payload, Mapping) else None
    return {
        "candidate_ref": public_candidate.candidate_ref if public_candidate is not None else None,
        "generation_ref": public_candidate.generation_ref if public_candidate is not None else None,
        "semantic_space_ref": public_candidate.semantic_space_ref if public_candidate is not None else None,
        "source_revision_ref": public_candidate.source_revision_ref if public_candidate is not None else None,
        "source_occurrence_ref": public_candidate.source_occurrence_ref if public_candidate is not None else None,
        "rank": cand.rank,
        "score": cand.score,
        "point_key": cand.point_key,
        "candidate_type": "POINT",
        "channel_ranks": [[channel, rank] for channel, rank in cand.channel_ranks],
        "query_provenance": [[channel, q] for channel, q in cand.query_provenance],
        "has_dense_evidence": "DENSE" in channels,
        "has_lexical_evidence": "LEXICAL_FTS5" in channels,
        "dense_score": dense_payload.get("dense_score") if dense_payload is not None else None,
        "exact_term_matches": list(cand.exact_term_matches),
        "exact_term_provenance": [[term, prov] for term, prov in cand.exact_term_provenance],
        "source_revision_id": _validate_public_token(cand.identity.source_revision_id),
        "occurrence_id": _validate_public_token(cand.identity.occurrence_id),
        "source_sample_pts": cand.identity.source_sample_pts,
        "source_timebase_num": cand.identity.source_timebase_num,
        "source_timebase_den": cand.identity.source_timebase_den,
        "selected_stream_index": cand.identity.selected_stream_index,
        "occurrence_identity_state": cand.identity.occurrence_identity_state,
        "stream_attribution_state": cand.identity.stream_attribution_state,
        "source_availability": public_candidate.source_availability if public_candidate is not None else "NOT_OBSERVED",
        "preview_availability": public_candidate.preview_availability if public_candidate is not None else "NOT_OBSERVED",
        "evidence_class": "MATCHED",
        "binding_eligible": False,
        "location_kind": "POINT",
    }


__all__ = ["search_admitted_points_hybrid"]
