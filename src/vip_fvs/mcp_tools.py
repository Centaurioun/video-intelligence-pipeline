"""SDK-independent read-only handlers for the shared discovery service."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re
from typing import Any, Callable, Mapping

from persistent_local_index.search import MetadataFilter

_FALLBACK_SAFE_ERROR_CODES = frozenset({
    "INDEX_DIR_MISSING",
    "INDEX_DIR_UNREADABLE",
    "INDEX_FILE_MISSING",
    "INDEX_FILE_UNREADABLE",
    "INDEX_NOT_DIRECTORY",
    "MANIFEST_MISSING",
    "GENERATION_NOT_FOUND",
    "ACTIVATION_CATALOG_CONTEXT_INCOMPLETE",
    "ACTIVATION_CATALOG_UNAVAILABLE",
    "ACTIVATION_RUNTIME_SPACE_MISMATCH",
    "ACTIVATION_SOURCE_MANIFEST_MISMATCH",
    "ACTIVE_CANDIDATE_UNAVAILABLE",
    "ATTESTED_QUERY_PATH_REQUIRED",
    "CHECKED_RUNTIME_REQUIRED",
    "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH",
    "DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION",
    "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED",
    "DISCOVERY_CANDIDATE_IDENTITY_REQUIRED",
    "DISCOVERY_CANDIDATE_REVISION_REQUIRED",
    "DISCOVERY_CANDIDATE_GENERATION_REQUIRED",
    "DISCOVERY_CANDIDATE_SPACE_REQUIRED",
    "DISCOVERY_CANDIDATE_GENERATION_MISMATCH",
    "DISCOVERY_CANDIDATE_SPACE_MISMATCH",
    "DISCOVERY_CANDIDATE_OCCURRENCE_INVALID",
    "ENGINE_GENERATION_ID_MISSING",
    "ENGINE_QUERY_REQUIRED",
    "ENGINE_QUERY_RESULT_MISSING",
    "ENGINE_SPACE_ID_MISSING",
    "GENERATION_ATTESTATION_DIGEST_INVALID",
    "GENERATION_ATTESTATION_REQUIRED",
    "GENERATION_SCHEMA_UNSUPPORTED",
    "GENERATION_SEMANTIC_SPACE_MISMATCH",
    "SOURCE_PLAYBACK_UNAVAILABLE",
    "INDEX_ROOT_NOT_DIRECTORY",
    "INDEX_ROOT_SYMLINK_REFUSED",
    "INVALID_TOP_K",
    "INVALID_METADATA_FILTER",
    "INVALID_METADATA_FILTER_CODEC",
    "INVALID_METADATA_FILTER_MIN_WIDTH",
    "INVALID_METADATA_FILTER_MAX_WIDTH",
    "INVALID_METADATA_FILTER_MIN_HEIGHT",
    "INVALID_METADATA_FILTER_MAX_HEIGHT",
    "INVALID_METADATA_FILTER_STREAM_INDEX",
    "INVALID_METADATA_FILTER_WIDTH_RANGE",
    "INVALID_METADATA_FILTER_HEIGHT_RANGE",
    "MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH",
    "NO_QUERIES",
    "OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST",
    "SEMANTIC_SPACE_REQUIRED",
    "SEMANTIC_SPACE_RUNTIME_MISMATCH",
    "SOURCE_OCCURRENCE_AMBIGUOUS",
    "SIMILARITY_SEED_UNAVAILABLE",
    "SIMILARITY_SEED_IDENTITY_MISMATCH",
    "SIMILARITY_MODE_INVALID",
    "SIMILARITY_OCCURRENCE_IDENTITY_UNAVAILABLE",
    "SIMILARITY_VIDEO_OCCURRENCE_AGGREGATION_UNAVAILABLE",
    "SIMILARITY_UNAVAILABLE",
})

try:
    from .discovery_service import (
        DiscoveryRequest,
        DiscoveryResult,
        SimilarityMode,
        SimilarityRequest,
        _SAFE_ERROR_CODES,
        discover,
        discover_similar,
        resolve_candidate_reference as _resolve_candidate_reference,
    )
except ModuleNotFoundError as _discovery_exc:
    if _discovery_exc.name not in {"vip_fvs.discovery_service", "discovery_service"}:
        raise

    _SAFE_ERROR_CODES = _FALLBACK_SAFE_ERROR_CODES

    @dataclass(frozen=True)
    class DiscoveryRequest:
        """Fallback request mirror when discovery_service is not mounted."""

        query: str
        top_k: int = 5
        metadata_filter: MetadataFilter | None = None

        def __post_init__(self) -> None:
            if not isinstance(self.query, str) or not self.query.strip():
                raise ValueError("DISCOVERY_QUERY_REQUIRED")
            if len(self.query) > 4096:
                raise ValueError("DISCOVERY_QUERY_TOO_LONG")
            if isinstance(self.top_k, bool) or not isinstance(self.top_k, int):
                raise ValueError("INVALID_TOP_K")
            if not 1 <= self.top_k <= 100:
                raise ValueError("INVALID_TOP_K")
            if self.metadata_filter is not None and not isinstance(self.metadata_filter, MetadataFilter):
                raise ValueError("INVALID_METADATA_FILTER")

    @dataclass(frozen=True)
    class DiscoveryResult:
        """Fallback result mirror when discovery_service is not mounted."""

        status: str
        index_availability: str
        candidates: tuple[Any, ...] = ()
        error_code: str | None = None

    class SimilarityMode(str, Enum):
        MOMENT = "MOMENT"
        VIDEO = "VIDEO"

    @dataclass(frozen=True)
    class SimilarityRequest:
        """Fallback similarity request mirror when discovery_service is not mounted."""

        candidate_ref: str
        mode: SimilarityMode
        top_k: int = 5

        def __post_init__(self) -> None:
            if not isinstance(self.candidate_ref, str) or not self.candidate_ref.strip():
                raise ValueError("DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED")
            if not isinstance(self.mode, SimilarityMode):
                raise ValueError("SIMILARITY_MODE_INVALID")
            if isinstance(self.top_k, bool) or not isinstance(self.top_k, int) or not 1 <= self.top_k <= 100:
                raise ValueError("INVALID_TOP_K")

    def discover(*args: Any, **kwargs: Any) -> Any:
        from .discovery_service import discover as _discover_impl

        return _discover_impl(*args, **kwargs)

    def discover_similar(*args: Any, **kwargs: Any) -> Any:
        from .discovery_service import discover_similar as _discover_similar_impl

        return _discover_similar_impl(*args, **kwargs)

    def _resolve_candidate_reference(*args: Any, **kwargs: Any) -> Any:
        from .discovery_service import resolve_candidate_reference as _resolve_impl

        return _resolve_impl(*args, **kwargs)

try:
    from .personal_local_search_transport import execute_personal_local_library_search
except ModuleNotFoundError as _transport_exc:
    if _transport_exc.name not in {
        "vip_fvs.personal_local_search_transport",
        "personal_local_search_transport",
    }:
        raise

    def execute_personal_local_library_search(*args: Any, **kwargs: Any) -> Any:
        from .personal_local_search_transport import (
            execute_personal_local_library_search as _execute_impl,
        )

        return _execute_impl(*args, **kwargs)

_SAFE_HANDLER_ERROR_CODES = _SAFE_ERROR_CODES | frozenset({
    "INVALID_MULTI_QUERY_SET",
    "INVALID_MULTI_QUERY_TOP_K",
    "DISCOVERY_QUERY_REQUIRED",
    "DISCOVERY_QUERY_TOO_LONG",
    "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED",
    "DISCOVERY_STORAGE_UNAVAILABLE",
    "INVALID_HYBRID_QUERY",
    "INVALID_HYBRID_TOP_K",
    "HYBRID_METADATA_FILTER_UNSUPPORTED",
    "POINT_METADATA_SNAPSHOT_REQUIRED",
    "INVALID_EXPECTED_METADATA_SNAPSHOT",
    "HYBRID_SINGLE_SOURCE_REVISION_REQUIRED",
    "HYBRID_ACTIVE_CONTEXT_MISMATCH",
    "HYBRID_DENSE_IDENTITY_UNVERIFIED",
    "LEXICAL_CANONICAL_MATERIALIZATION_FAILED",
    "LEXICAL_PAYLOAD_EQUIVALENCE_MISMATCH",
    "LEXICAL_METADATA_SNAPSHOT_MISMATCH",
    "LEXICAL_SIDECAR_UNAVAILABLE",
    "LEXICAL_SIDECAR_CORRUPT_OR_UNREADABLE",
    "DERIVED_STORAGE_CANNOT_ALIAS_CANONICAL_INDEX",
    "VIDEO_QUERY_CHECKED_SYNTHETIC_RUNTIME_REQUIRED",
    "VIDEO_QUERY_ADMISSION_IDENTITY_INVALID",
    "VIDEO_QUERY_STORAGE_UNAVAILABLE",
    "VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER",
    "INDEX_ROOT_PATH_NUL_REFUSED",
    "INDEX_ROOT_UNREADABLE",
    "INDEX_ROOT_SYMLINK_REFUSED",
    "INDEX_ROOT_NOT_DIRECTORY",
    "VISUAL_RAG_BUDGET_EXCEEDED",
    "DISCLOSURE_NOT_AUTHORIZED",
    "CANDIDATE_IDENTITY_UNVERIFIED",
    "VISUAL_EVIDENCE_OUT_OF_WINDOW",
    "VISUAL_EVIDENCE_STREAM_MISMATCH",
    "VISUAL_EVIDENCE_DIGEST_MISMATCH",
    "VISUAL_EVIDENCE_COORDINATE_DOMAIN_MISMATCH",
    "VISUAL_EVIDENCE_TIMEBASE_MISMATCH",
    "VISUAL_EVIDENCE_POINT_PTS_MISMATCH",
    "VISUAL_EVIDENCE_IMAGE_MISMATCH",
    "VISUAL_EVIDENCE_MULTIFRAME_REFUSED",
    "VISUAL_EVIDENCE_SYMLINK_REFUSED",
    "POINT_METADATA_SNAPSHOT_DIGEST_MISMATCH",
    "CACHED_PREVIEW_UNAVAILABLE",
    "INVALID_TOP_K",
    "REFERENCE_IDENTITY_INVALID",
    "VIDEO_REFERENCE_DISABLED",
    "VIDEO_REFERENCE_SERVING_CONTEXT_REQUIRED",
    "REFERENCE_REGISTRY_REQUIRED",
    "REFERENCE_TRUSTED_CONTEXT_REQUIRED",
    "VIDEO_WINDOW_REQUIRES_CHECKED_SYNTHETIC_EG2_RUNTIME",
    "REFERENCE_NOT_REGISTERED",
    "REFERENCE_MODALITY_MISMATCH",
    "REFERENCE_NOT_ACTIVE",
    "REFERENCE_SCOPE_NOT_AUTHORIZED",
    "REFERENCE_VIDEO_BUILD_SPEC_REQUIRED",
    "REFERENCE_VIDEO_BUILD_SPEC_MISMATCH",
    "REFERENCE_RUNTIME_IDENTITY_MISMATCH",
    "REFERENCE_PROFILE_FINGERPRINT_MISMATCH",
    "REFERENCE_ADMISSION_FAILED",
})


_CANDIDATE_FIELDS = (
    "candidate_ref",
    "generation_ref",
    "semantic_space_ref",
    "source_revision_ref",
    "source_occurrence_ref",
    "query",
    "rank",
    "score",
    "candidate_type",
    "interval_availability",
    "interval_start_pts",
    "interval_end_pts_exclusive",
    "interval_timebase_num",
    "interval_timebase_den",
    "interval_provenance",
    "evidence_class",
    "binding_eligible",
    "source_sample_pts",
    "source_timebase_num",
    "source_timebase_den",
    "selected_stream_index",
    "stream_attribution_state",
    "occurrence_identity_state",
    "source_availability",
    "source_availability_evidence",
    "preview_availability",
)


_APPROVED_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})
_INT_COORDINATE_FIELDS = (
    "source_sample_pts",
    "interval_start_pts",
    "interval_end_pts_exclusive",
)
_POS_INT_COORDINATE_FIELDS = (
    "source_timebase_num",
    "source_timebase_den",
    "interval_timebase_num",
    "interval_timebase_den",
)


def _thaw_json_value(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _thaw_json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_thaw_json_value(item) for item in value]
    return value


def _validate_temporal_and_evidence(
    *,
    evidence_class: object,
    coords: Mapping[str, object],
    stream_index: object,
) -> None:
    if evidence_class is not None and (
        type(evidence_class) is not str or evidence_class not in _APPROVED_EVIDENCE_CLASSES
    ):
        raise ValueError("INVALID_EVIDENCE_CLASS")
    for field in _INT_COORDINATE_FIELDS:
        val = coords.get(field)
        if val is not None and type(val) is not int:
            raise ValueError("INVALID_TEMPORAL_COORDINATES")
    for field in _POS_INT_COORDINATE_FIELDS:
        val = coords.get(field)
        if val is not None and (type(val) is not int or val <= 0):
            raise ValueError("INVALID_TEMPORAL_COORDINATES")
    if stream_index is not None and (type(stream_index) is not int or stream_index < 0):
        raise ValueError("INVALID_TEMPORAL_COORDINATES")


def _project_candidate(candidate: object) -> dict[str, object]:
    projected = {
        field: getattr(candidate, field, "UNAVAILABLE" if field == "interval_availability" else None)
        for field in _CANDIDATE_FIELDS
        if field not in {"source_availability", "source_availability_evidence"}
    }
    _validate_temporal_and_evidence(
        evidence_class=projected.get("evidence_class"),
        coords=projected,
        stream_index=projected.get("selected_stream_index"),
    )
    evidence = getattr(candidate, "source_availability", None)
    if evidence is None:
        evidence = "NOT_OBSERVED"
    if evidence not in {"AVAILABLE", "UNAVAILABLE", "NOT_OBSERVED"}:
        raise ValueError("INVALID_DISCOVERY_AVAILABILITY")
    projected["source_availability_evidence"] = evidence
    projected["source_availability"] = "UNKNOWN" if evidence == "NOT_OBSERVED" else evidence
    return projected


def _error_response(exc: Exception) -> dict[str, object]:
    raw = str(exc).partition(":")[0]
    code = raw if raw in _SAFE_HANDLER_ERROR_CODES else "DISCOVERY_FAILED"
    return {
        "status": "ERROR",
        "index_availability": "NOT_OBSERVED",
        "error_code": code,
        "candidates": [],
    }


def build_search_tool(
    context: object,
    *,
    discover_candidates: Callable[..., DiscoveryResult] | None = None,
) -> Callable[..., dict[str, object]]:
    """Bind trusted process context to a bounded, locator-free search handler."""
    def search(query: str, top_k: int = 5, metadata_filter: Mapping[str, object] | None = None) -> dict[str, object]:
        try:
            if metadata_filter is not None:
                allowed = {"codec", "min_width", "max_width", "min_height", "max_height", "stream_index"}
                if not isinstance(metadata_filter, Mapping) or set(metadata_filter) - allowed:
                    raise ValueError("INVALID_METADATA_FILTER")
                metadata_filter = MetadataFilter(**metadata_filter)
            request = DiscoveryRequest(query=query, top_k=top_k, metadata_filter=metadata_filter)
            target_discover = discover if discover_candidates is None else discover_candidates
            result = target_discover(request, context=context)
            return {
                "status": result.status,
                "index_availability": result.index_availability,
                "error_code": (
                    result.error_code
                    if result.error_code in _SAFE_HANDLER_ERROR_CODES
                    else "DISCOVERY_FAILED" if result.error_code is not None else None
                ),
                "metadata_filter_state": getattr(result, "metadata_filter_state", "NOT_APPLICABLE"),
                "metadata_unknown_rows": getattr(result, "metadata_unknown_rows", 0),
                "candidates": [
                    _project_candidate(candidate)
                    for candidate in result.candidates[:request.top_k]
                ],
            }
        except Exception as exc:
            return _error_response(exc)

    return search


def build_candidate_detail_tool(context: object) -> Callable[..., dict[str, object]]:
    """Resolve a transient search ref while it remains in the context store."""
    def candidate_detail(candidate_ref: str) -> dict[str, object]:
        try:
            binding = _resolve_candidate_reference(context, candidate_ref)
            return {
                "status": "OK",
                "error_code": None,
                "candidate": _project_candidate(binding.public_candidate),
            }
        except Exception as exc:
            result = _error_response(exc)
            return {
                "status": result["status"],
                "error_code": result["error_code"],
                "candidate": None,
            }

    return candidate_detail


def build_similarity_tool(context: object) -> Callable[..., dict[str, object]]:
    def similar(candidate_ref: str, mode: str, top_k: int = 5) -> dict[str, object]:
        try:
            try:
                similarity_mode = SimilarityMode(mode.upper())
            except (AttributeError, ValueError) as exc:
                raise ValueError("SIMILARITY_MODE_INVALID") from exc
            result = discover_similar(
                SimilarityRequest(candidate_ref, similarity_mode, top_k),
                context=context,
            )
            return {
                "status": result.status,
                "index_availability": result.index_availability,
                "operation": result.operation,
                "similarity_mode": result.similarity_mode,
                "similarity_description": getattr(result, "similarity_description", None),
                "seed_candidate_ref": result.seed_candidate_ref,
                "error_code": result.error_code,
                "candidates": [_project_candidate(candidate) for candidate in result.candidates[:top_k]],
            }
        except Exception as exc:
            return _error_response(exc)
    return similar


def build_search_intelligence_tool(context: object) -> Callable[..., dict[str, object]]:
    """Expose bounded deterministic terminology expansion through shared discovery."""
    def search_intelligence(query: str, top_k: int = 5,
                            per_query_top_k: int = 5,
                            metadata_filter: Mapping[str, object] | None = None) -> dict[str, object]:
        try:
            from .multi_query import discover_with_terminology

            if metadata_filter is not None:
                allowed = {"codec", "min_width", "max_width", "min_height", "max_height", "stream_index"}
                if not isinstance(metadata_filter, Mapping) or set(metadata_filter) - allowed:
                    raise ValueError("INVALID_METADATA_FILTER")
                metadata_filter = MetadataFilter(**metadata_filter)
            result = discover_with_terminology(
                query, context=context, top_k=top_k, per_query_top_k=per_query_top_k,
                metadata_filter=metadata_filter,
            )
            retrieval = result.retrieval
            return {
                "status": retrieval.status,
                "error_code": retrieval.error_code,
                "metadata_filter_state": retrieval.metadata_filter_state,
                "metadata_unknown_rows": retrieval.metadata_unknown_rows,
                "original_query": result.original_query,
                "terminology": {
                    "lookup_key": result.terminology.lookup_key,
                    "canonical_terms": list(result.terminology.canonical_terms),
                    "status": result.terminology.status.value,
                },
                "queries": list(retrieval.queries),
                "candidates": [
                    {
                        **_project_candidate(fused.candidate),
                        "fused_rank": fused.rank,
                        "fused_score": fused.fused_score,
                        "query_scores": [
                            {"query": item.query, "rank": item.rank, "raw_score": item.raw_score}
                            for item in fused.query_scores
                        ],
                    }
                    for fused in retrieval.candidates
                ],
            }
        except Exception as exc:
            return _error_response(exc)

    return search_intelligence


def build_hybrid_point_search_tool(context: object) -> Callable[..., dict[str, object]]:
    """Expose shared hybrid dense+FTS5 point retrieval from startup-bound trust."""
    def search_hybrid(query: str, top_k: int = 10, per_query_top_k: int = 10) -> dict[str, object]:
        try:
            if type(query) is not str or not query.strip():
                raise ValueError("INVALID_HYBRID_QUERY")
            if type(top_k) is not int or not 1 <= top_k <= 1000:
                raise ValueError("INVALID_HYBRID_TOP_K")
            if type(per_query_top_k) is not int or not 1 <= per_query_top_k <= 1000:
                raise ValueError("INVALID_HYBRID_TOP_K")
            if (
                getattr(context, "point_metadata_snapshot", None) is None
                and getattr(context, "expected_point_snapshot_sha256", None) is None
            ):
                return {
                    "status": "UNAVAILABLE",
                    "error_code": "HYBRID_SEARCH_UNCONFIGURED",
                    "candidates": [],
                }
            from .hybrid_product_serving import search_admitted_points_hybrid

            return dict(search_admitted_points_hybrid(
                query=query,
                context=context,
                top_k=top_k,
                per_query_top_k=per_query_top_k,
            ))
        except Exception as exc:
            return _error_response(exc)

    return search_hybrid


def build_search_by_image_tool(
    context: object,
    *,
    session_history: dict[str, dict[str, object]] | None = None,
) -> Callable[..., dict[str, object]]:
    """Bind an operator-owned IMAGE_REFERENCE capability to the accepted P2 operation."""
    from .query_modality import (
        QueryEnvelope,
        QueryModality,
        ReferenceCapabilityGate,
        ReferenceQuery,
    )
    from .reference_admission import project_public_reference_error
    from .lexical_sidecar import PointIdentity, stable_point_key

    if session_history is None:
        session_history = getattr(context, "session_history", None)

    def search_by_image(reference_id: str, top_k: int = 10) -> dict[str, object]:
        if type(reference_id) is not str or not reference_id:
            raise ValueError("REFERENCE_IDENTITY_INVALID")
        if type(top_k) is not int or not 1 <= top_k <= 100:
            raise ValueError("INVALID_TOP_K")
        if getattr(context, "enabled", False) is not True:
            raise PermissionError("IMAGE_REFERENCE_DISABLED")

        registry = getattr(context, "registry", None)
        startup = getattr(context, "startup_context", None)
        entry = getattr(registry, "entries", {}).get(reference_id)
        if entry is None:
            raise PermissionError("REFERENCE_UNKNOWN_OR_EXPIRED")
        if entry.modality is not QueryModality.IMAGE_REFERENCE:
            raise PermissionError("REFERENCE_MODALITY_MISMATCH")

        gate = ReferenceCapabilityGate(
            allow_image_reference=bool(getattr(startup, "allow_image_reference", False)),
            allow_video_reference=False,
            runtime_identity=getattr(startup, "expected_profile_fingerprint", ""),
        )
        reference = ReferenceQuery(
            reference_id=entry.reference_id,
            provenance_ref=entry.provenance_ref,
            source_revision_ref=entry.source_revision_id,
        )
        request = QueryEnvelope.activate_reference(
            QueryModality.IMAGE_REFERENCE, reference, gate=gate,
        )
        try:
            result = context.engine.query_image_reference(
                context.index_root,
                context.generation_spec,
                request,
                registry=registry,
                startup_context=startup,
                runtime=context.runtime,
                expected_attestation_sha256=context.expected_attestation_sha256,
                metadata_snapshot=context.metadata_snapshot,
                expected_metadata_snapshot_sha256=context.expected_metadata_snapshot_sha256,
                expected_metadata_scope=context.expected_metadata_scope,
                expected_manifest_digest=context.expected_manifest_digest,
                top_k=top_k,
            )
        except Exception as exc:
            public = project_public_reference_error(exc)
            raise ValueError(public["error_code"]) from None

        hits: list[dict[str, object]] = []
        for item in result.candidates:
            identity = None
            point_key = None
            if (item.occurrence_identity_state == "VERIFIED"
                    and item.stream_attribution_state == "VERIFIED"
                    and item.source_revision_id and item.occurrence_id
                    and item.stream_index is not None and item.provenance_ref):
                point_identity = PointIdentity(
                    generation_id=result.target_generation_id,
                    source_revision_id=item.source_revision_id,
                    representation="POINT",
                    semantic_space_id=result.semantic_space_id,
                    runtime_identity=context.expected_metadata_scope.runtime_identity,
                    occurrence_id=item.occurrence_id,
                    source_sample_pts=item.source_sample_pts,
                    source_timebase_num=item.source_timebase_num,
                    source_timebase_den=item.source_timebase_den,
                    selected_stream_index=item.stream_index,
                    occurrence_identity_state=item.occurrence_identity_state,
                    stream_attribution_state=item.stream_attribution_state,
                )
                point_key = stable_point_key(point_identity)
                identity = {
                    "candidate_type": "POINT",
                    "generation_id": result.target_generation_id,
                    "semantic_space_id": result.semantic_space_id,
                    "point_key": point_key,
                    "source_revision_id": item.source_revision_id,
                    "source_sha256": item.candidate_source_sha256,
                    "occurrence_id": item.occurrence_id,
                    "selected_stream_index": item.stream_index,
                    "source_sample_pts": item.source_sample_pts,
                    "timebase_num": item.source_timebase_num,
                    "timebase_den": item.source_timebase_den,
                    "coordinate_domain": "SYNTHETIC_PTS",
                }
                if session_history is not None:
                    _store_session_retrieval_history(session_history, point_key, {
                        "query_modality": "IMAGE_REFERENCE",
                        "reference_id": result.reference_id,
                        "query_media_sha256": result.reference_media_sha256,
                        "reference_source_revision_id": result.reference_source_revision_id,
                        "reference_provenance_ref": result.reference_provenance_ref,
                        "generation_id": result.target_generation_id,
                        "semantic_space_id": result.semantic_space_id,
                        "point_key": point_key,
                        "source_revision_id": item.source_revision_id,
                        "occurrence_id": item.occurrence_id,
                        "candidate_source_sha256": item.candidate_source_sha256,
                        "selected_stream_index": item.stream_index,
                        "source_sample_pts": item.source_sample_pts,
                        "source_timebase_num": item.source_timebase_num,
                        "source_timebase_den": item.source_timebase_den,
                        # The shared visual-evidence matcher consumes the
                        # unprefixed rational timebase names used by POINT
                        # retrieval history. Preserve source-prefixed fields
                        # above for explicit image-query provenance.
                        "timebase_num": item.source_timebase_num,
                        "timebase_den": item.source_timebase_den,
                        "rank": item.rank,
                        "rrf_score": None,
                        "dense_score": float(item.similarity_score),
                        "original_query": None,
                    })
            hits.append({
                "rank": item.rank,
                "row_id": item.row_id,
                "dense_score": float(item.similarity_score),
                "candidate_source_sha256": item.candidate_source_sha256,
                "source_revision_id": item.source_revision_id,
                "occurrence_id": item.occurrence_id,
                "occurrence_identity_state": item.occurrence_identity_state,
                "stream_index": item.stream_index,
                "stream_attribution_state": item.stream_attribution_state,
                "source_sample_pts": item.source_sample_pts,
                "source_timebase": {
                    "num": item.source_timebase_num,
                    "den": item.source_timebase_den,
                },
                "provenance_ref": item.provenance_ref,
                "candidate_identity": identity,
            })
        return {
            "status": "OK" if hits else "NO_MATCH",
            "operation": "search-by-image",
            "query_modality": "IMAGE_REFERENCE",
            "reference": {
                "reference_id": result.reference_id,
                "media_sha256": result.reference_media_sha256,
                "source_revision_id": result.reference_source_revision_id,
                "provenance_ref": result.reference_provenance_ref,
            },
            "target": {
                "representation": result.target_representation,
                "generation_id": result.target_generation_id,
                "semantic_space_id": result.semantic_space_id,
                "generation_attestation_sha256": result.generation_attestation_sha256,
                "metadata_snapshot_sha256": result.metadata_snapshot_sha256,
            },
            "hits": hits,
        }

    return search_by_image


def build_video_search_tool(
    *,
    index_root: object,
    generation_id: str,
    revision_id: str,
    admission_receipt_sha256: str,
    runtime: object,
) -> Callable[..., dict[str, object]]:
    """Expose shared ordered-video serving from startup-bound trust."""
    from pathlib import Path

    bound_root = Path(index_root)

    def search_video(query: str, top_k: int = 10) -> dict[str, object]:
        try:
            from .video_serving import search_admitted_video

            return dict(search_admitted_video(
                index_root=bound_root,
                generation_id=generation_id,
                revision_id=revision_id,
                admission_receipt_sha256=admission_receipt_sha256,
                runtime=runtime,
                query=query,
                top_k=top_k,
            ))
        except Exception as exc:
            return _error_response(exc)

    return search_video


def build_local_v2_video_search_tool(session: object) -> Callable[..., dict[str, object]]:
    """Bind the explicit local V2 session to a read-only query handler."""
    from .local_v2_session import LocalV2ServingSession

    if type(session) is not LocalV2ServingSession:
        raise TypeError("LOCAL_V2_SERVING_SESSION_REQUIRED")

    def search_video_v2(query: str, top_k: int = 10) -> dict[str, object]:
        try:
            return dict(session.search(query, top_k=top_k))
        except Exception as exc:
            return _error_response(exc)

    return search_video_v2


def build_personal_local_search_tool(session: object) -> Callable[..., dict[str, object]]:
    """Bind an already-open trusted Personal Local session to query-only MCP search."""
    from .personal_local_search_session import PersonalLocalSearchSession
    from .video_serving import project_personal_local_video_window_search_result

    if type(session) is not PersonalLocalSearchSession:
        raise TypeError("PERSONAL_LOCAL_SEARCH_SESSION_REQUIRED")

    def search_personal_local(query: str, top_k: int = 5) -> dict[str, object]:
        try:
            result, evidence = session.search(query, top_k=top_k)
            projected = project_personal_local_video_window_search_result(result)
            hits = [
                {
                    "rank": hit.rank,
                    "score": float(hit.score),
                    "source_sha256": hit.source_sha256,
                    "stream_index": hit.stream_index,
                    "start_pts": hit.start_pts,
                    "end_pts_exclusive": hit.end_pts_exclusive,
                    "timebase_num": hit.timebase_num,
                    "timebase_den": hit.timebase_den,
                    "occurrence_bindings": [
                        {
                            field: binding[field]
                            for field in (
                                "occurrence_id", "source_revision_id", "temporal_binding_sha256",
                            )
                        }
                        for binding in public_hit["occurrence_bindings"]
                    ],
                    "evidence_class": hit.evidence_class,
                    "binding_eligible": hit.binding_eligible,
                }
                for hit, public_hit in zip(
                    result.hits[:top_k], projected["hits"][:top_k], strict=True,
                )
            ]
            return {
                "status": "OK" if hits else "NO_MATCH",
                "operation": "personal-local-search",
                "target": {
                    "generation_id": result.generation_id,
                    "revision_id": result.revision_id,
                    "video_space_id": result.video_space_id,
                    "profile_fingerprint": result.profile_fingerprint,
                },
                "hits": hits,
                "evidence": {
                    "query_sha256": evidence.query_sha256,
                    "top_k": evidence.top_k,
                    "hit_count": evidence.hit_count,
                },
            }
        except Exception as exc:
            raw = str(exc).partition(":")[0]
            code = (
                raw if re.fullmatch(r"(?:SESSION|PERSONAL_LOCAL_SEARCH)_[A-Z0-9_]+", raw)
                or raw == "VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"
                else "DISCOVERY_FAILED"
            )
            return {"status": "ERROR", "error_code": code, "hits": []}

    return search_personal_local


_PERSONAL_LOCAL_LIBRARY_VALUE_ERROR_CODES = frozenset({
    "LIBRARY_QUERY_INVALID",
    "LIBRARY_TOP_K_INVALID",
    "INVALID_TOP_K",
    "LIBRARY_SEARCH_RESULT_BINDING_INVALID",
    "INVALID_EVIDENCE_CLASS",
    "INVALID_TEMPORAL_COORDINATES",
    "EG2_QUERY_TEXT_INVALID",
    "LIBRARY_SEARCH_GATE_INVALID",
    "LIBRARY_SEARCH_REQUIRES_DIRECT_MODALITY_V2",
    "EG2_DIRECT_MODALITY_IDENTITY_REQUIRED",
    "EG2_DIRECT_MODALITY_PROFILE_BINDING_MISMATCH",
    "LIBRARY_MODEL_INVENTORY_COMMITMENT_MISMATCH",
    "EG2_LIBRARY_SEARCH_RUNTIME_BINDING_MISMATCH",
    "EG2_LIBRARY_SEARCH_IMPLEMENTATION_MISMATCH",
})


def build_personal_local_library_search_tool(
    session: object, executor: object,
) -> Callable[..., dict[str, object]]:
    """Bind an already-open aggregate session to query-only MCP search."""
    from .personal_local_library_session import (
        PersonalLocalLibrarySearchDenied,
        PersonalLocalLibrarySearchSession,
    )

    if type(session) is not PersonalLocalLibrarySearchSession:
        raise TypeError("LIBRARY_SEARCH_SESSION_REQUIRED")
    if not callable(getattr(executor, "execute", None)):
        raise TypeError("LIBRARY_SEARCH_EXECUTOR_REQUIRED")

    def search_personal_local_library(query: str, top_k: int = 5) -> dict[str, object]:
        try:
            if type(query) is not str or not query.strip():
                raise ValueError("LIBRARY_QUERY_INVALID")
            if type(top_k) is not int or top_k < 1:
                raise ValueError("LIBRARY_TOP_K_INVALID")
            result = execute_personal_local_library_search(
                session, executor, query=query, top_k=top_k,
            )
            hits = []
            for hit in result.hits:
                if type(hit.evidence_class) is not str or hit.evidence_class not in _APPROVED_EVIDENCE_CLASSES:
                    raise ValueError("INVALID_EVIDENCE_CLASS")
                if (
                    type(hit.stream_index) is not int or hit.stream_index < 0
                    or type(hit.start_pts) is not int or type(hit.end_pts_exclusive) is not int
                    or type(hit.timebase_num) is not int or hit.timebase_num <= 0
                    or type(hit.timebase_den) is not int or hit.timebase_den <= 0
                ):
                    raise ValueError("INVALID_TEMPORAL_COORDINATES")
                hits.append({
                    "rank": hit.rank,
                    "score": float(hit.score),
                    "generation_id": hit.generation_id,
                    "revision_id": hit.revision_id,
                    "row_id": hit.row_id,
                    "expected_ordinal": hit.expected_ordinal,
                    "window_fingerprint": hit.window_fingerprint,
                    "occurrence_id": hit.occurrence_id,
                    "source_revision_id": hit.source_revision_id,
                    "source_sha256": hit.source_sha256,
                    "stream_index": hit.stream_index,
                    "start_pts": hit.start_pts,
                    "end_pts_exclusive": hit.end_pts_exclusive,
                    "timebase_num": hit.timebase_num,
                    "timebase_den": hit.timebase_den,
                    "processor_receipt": _thaw_json_value(hit.processor_receipt),
                    "policy": _thaw_json_value(hit.policy),
                    "evidence_class": hit.evidence_class,
                    "binding_eligible": hit.binding_eligible,
                    "source_availability": "UNKNOWN",
                    "source_availability_evidence": "NOT_OBSERVED",
                })
            return {
                "status": "OK" if hits else "NO_MATCH",
                "operation": "personal-local-library-search",
                "query_id": result.query_id,
                "snapshot_sha256": result.snapshot_sha256,
                "query_sha256": result.query_sha256,
                "compatibility_sha256": result.compatibility_sha256,
                "hits": hits,
            }
        except PersonalLocalLibrarySearchDenied:
            return {"status": "ERROR", "error_code": "PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED", "hits": []}
        except ValueError as exc:
            raw = str(exc).partition(":")[0]
            code = raw if raw in _PERSONAL_LOCAL_LIBRARY_VALUE_ERROR_CODES else "DISCOVERY_FAILED"
            return {"status": "ERROR", "error_code": code, "hits": []}
        except Exception:
            return {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "hits": []}

    return search_personal_local_library


def build_search_by_video_reference_tool(
    context: object,
    *,
    session_history: object,
    session_key: str,
    resolver_history: dict[str, dict[str, object]],
) -> Callable[..., dict[str, object]]:
    """Bind the MCP route to trusted P3 context and one server-owned history."""
    from .video_reference_session import VideoReferenceSessionHistory

    if not isinstance(session_history, VideoReferenceSessionHistory):
        raise TypeError("VIDEO_REFERENCE_SESSION_HISTORY_REQUIRED")
    if session_key != session_history.session_key:
        raise ValueError("VIDEO_REFERENCE_SESSION_KEY_MISMATCH")

    projected_keys: set[str] = set()
    pending_result: dict[str, object] | None = None

    def refresh_projection() -> None:
        projection = session_history.resolver_projection(session_key)
        for fingerprint, row in projection.items():
            if row.get("retrieval_history_status") != "MATCHED":
                continue
            lookup = session_history.resolve(session_key, row)
            if lookup.status != "MATCHED" or lookup.record is None:
                continue
            for field in ("reference_id", "processor_receipt", "processor_receipt_sha256"):
                if field in lookup.record:
                    row[field] = lookup.record[field]
        current_video_keys = {
            key for key, value in resolver_history.items()
            if isinstance(value, Mapping) and value.get("query_modality") == "VIDEO_REFERENCE"
        }
        for key in current_video_keys | projected_keys:
            resolver_history.pop(key, None)
        resolver_history.update(projection)
        projected_keys.clear()
        projected_keys.update(projection)

    def search_by_video(reference_id: str, top_k: int = 10) -> dict[str, object]:
        nonlocal pending_result
        pending_result = None
        try:
            if type(reference_id) is not str or not reference_id:
                raise ValueError("REFERENCE_IDENTITY_INVALID")
            if type(top_k) is not int or not 1 <= top_k <= 100:
                raise ValueError("INVALID_TOP_K")
            from .video_serving import search_by_video_reference

            result = dict(search_by_video_reference(context, reference_id, top_k))
            if result.get("status") not in {"ERROR", "UNAVAILABLE", "NO_MATCH", "ABSTAIN"}:
                # Commit only after MCP has successfully serialized this exact response.
                pending_result = result
            return result
        except Exception as exc:
            return _error_response(exc)

    def discard_session_history() -> None:
        nonlocal pending_result
        pending_result = None

    def commit_session_history() -> None:
        nonlocal pending_result
        result, pending_result = pending_result, None
        if result is not None:
            session_history.record_search(session_key, "VIDEO_REFERENCE", result)
            refresh_projection()

    # The inspection builder calls this immediately before resolver invocation;
    # the canonical store, rather than a retained parallel copy, is authoritative.
    setattr(search_by_video, "refresh_resolver_projection", refresh_projection)
    setattr(search_by_video, "discard_session_history", discard_session_history)
    setattr(search_by_video, "commit_session_history", commit_session_history)
    return search_by_video


def build_visual_evidence_tool(
    loaded_context: object,
    *,
    session_history: dict[str, dict[str, object]] | None = None,
    refresh_session_history: Callable[[], None] | None = None,
) -> Callable[..., dict[str, object]]:
    """Expose bounded candidate-bound native-PTS visual evidence inspection."""
    import base64
    import hashlib
    import json
    from .visual_rag_contracts import LoadedServerVisualRagContext, VisualEvidenceRequest, VisualRagBudget
    from .visual_rag_evidence import inspect_visual_evidence, parse_candidate_lookup_requests

    if not isinstance(loaded_context, LoadedServerVisualRagContext):
        raise TypeError("LOADED_VISUAL_RAG_CONTEXT_REQUIRED")

    active_history_refresh = [refresh_session_history]

    def inspect_visual_evidence_tool(
        candidates: list[dict[str, object]] | tuple[dict[str, object], ...],
        include_images: bool = False,
        request_source_context_preview: str | None = None,
    ) -> dict[str, object]:
        try:
            if active_history_refresh[0] is not None:
                active_history_refresh[0]()
            parsed = parse_candidate_lookup_requests(candidates)
            bundle, image_bytes = inspect_visual_evidence(
                VisualEvidenceRequest(
                    candidates=parsed,
                    include_images=bool(include_images),
                    request_source_context_preview=request_source_context_preview,
                ),
                index_context=loaded_context.index_context,
                artifact_root=loaded_context.artifact_root,
                binding_manifest=loaded_context.binding_manifests,
                disclosure=loaded_context.disclosure,
                budget=loaded_context.budget,
                session_retrieval_history=session_history,
            )
            images_out: list[dict[str, object]] = []
            img_meta_by_ref: dict[str, dict[str, object]] = {}
            for item in bundle.get("items", ()):
                for art in item.get("visual_artifacts", ()):
                    ref = art.get("image_ref")
                    if isinstance(ref, str):
                        img_meta_by_ref[ref] = art
            for idx, raw in enumerate(image_bytes):
                ref = f"image_content[{idx}]"
                art_meta = img_meta_by_ref.get(ref, {})
                images_out.append(
                    {
                        "image_ref": ref,
                        "artifact_sha256": art_meta.get("artifact_sha256") or hashlib.sha256(raw).hexdigest(),
                        "mime_type": art_meta.get("mime_type", "image/png"),
                        "data_base64": base64.b64encode(raw).decode("ascii"),
                    }
                )
            max_resp = (
                loaded_context.budget.max_serialized_response_bytes
                if loaded_context.budget is not None
                else VisualRagBudget.max_serialized_response_bytes
            )
            meta_bytes = len(json.dumps(bundle, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
            b64_bytes = sum(len(str(img["data_base64"]).encode("ascii")) for img in images_out)
            if meta_bytes + b64_bytes > max_resp:
                raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
            return {
                "status": "OK",
                "bundle": bundle,
                "images": images_out,
            }
        except Exception as exc:
            return _error_response(exc)

    setattr(
        inspect_visual_evidence_tool,
        "set_video_history_refresh",
        lambda callback: active_history_refresh.__setitem__(0, callback),
    )
    return inspect_visual_evidence_tool


def _resolve_response_query_id(response: Mapping[str, object]) -> str:
    import uuid

    raw_query_id = response.get("query_id")
    if isinstance(raw_query_id, str) and raw_query_id:
        return raw_query_id
    return f"q-{uuid.uuid4().hex[:16]}"


def _first_non_none(mapping: Mapping[str, object], primary: str, fallback: str) -> object:
    value = mapping.get(primary)
    return value if value is not None else mapping.get(fallback)


def _first_mapping(items: object) -> Mapping[str, object]:
    if isinstance(items, (list, tuple)) and items:
        first = items[0]
        if isinstance(first, Mapping):
            return first
    return {}


def _build_candidate_history_record(
    cand: Mapping[str, object],
    query_ctx: tuple[str, str, int],
    point_ctx: tuple[str | None, str | None],
) -> tuple[str, dict[str, object]] | None:
    key = cand.get("point_key")
    if not isinstance(key, str) or not key:
        return None
    query, query_id, idx = query_ctx
    point_generation_id, point_semantic_space_id = point_ctx
    return key, {
        "query_id": query_id,
        "generation_id": cand.get("generation_id") or point_generation_id,
        "semantic_space_id": cand.get("semantic_space_id") or point_semantic_space_id,
        "point_key": key,
        "source_revision_id": cand.get("source_revision_id"),
        "occurrence_id": cand.get("occurrence_id"),
        "selected_stream_index": cand.get("selected_stream_index"),
        "source_sample_pts": cand.get("source_sample_pts"),
        "timebase_num": _first_non_none(cand, "timebase_num", "source_timebase_num"),
        "timebase_den": _first_non_none(cand, "timebase_den", "source_timebase_den"),
        "original_query": query,
        "rank": cand.get("rank", idx),
        "rrf_score": _first_non_none(cand, "rrf_score", "score"),
        "dense_score": cand.get("dense_score"),
        "channel_ranks": cand.get("channel_ranks", ()),
        "exact_term_matches": cand.get("exact_term_matches", ()),
        "exact_term_provenance": cand.get("exact_term_provenance", ()),
    }


def _build_video_hit_history_record(
    hit: Mapping[str, object],
    query_ctx: tuple[str, str, int],
) -> tuple[str, dict[str, object]] | None:
    key = hit.get("window_fingerprint")
    if not isinstance(key, str) or not key:
        return None
    query, query_id, idx = query_ctx
    occ_bindings = hit.get("occurrence_bindings", ())
    first_occ = _first_mapping(occ_bindings)
    return key, {
        "query_id": query_id,
        "generation_id": hit.get("generation_id"),
        "index_revision_id": hit.get("revision_id"),
        "video_space_id": hit.get("video_space_id"),
        "profile_fingerprint": hit.get("profile_fingerprint"),
        "window_fingerprint": key,
        "source_sha256": hit.get("source_sha256"),
        "source_revision_id": hit.get("source_revision_id") or first_occ.get("source_revision_id"),
        "occurrence_id": hit.get("occurrence_id") or first_occ.get("occurrence_id"),
        "occurrence_bindings": occ_bindings,
        "original_query": query,
        "rank": hit.get("rank", idx),
        "rrf_score": None,
        "dense_score": hit.get("score"),
        "channel_ranks": (("VIDEO_DENSE", hit.get("rank", idx)),),
        "exact_term_matches": (),
        "exact_term_provenance": (),
    }


def _store_if_present(
    session_history: dict[str, dict[str, object]],
    entry: tuple[str, dict[str, object]] | None,
) -> None:
    if entry is not None:
        _store_session_retrieval_history(session_history, entry[0], entry[1])


def _record_session_retrieval_hits(
    session_history: dict[str, dict[str, object]],
    *,
    query: str,
    response: Mapping[str, object],
    point_generation_id: str | None = None,
    point_semantic_space_id: str | None = None,
) -> None:
    if response.get("status") in {"ERROR", "UNAVAILABLE", "NO_MATCH", "ABSTAIN"}:
        return
    query_id = _resolve_response_query_id(response)
    point_ctx = (point_generation_id, point_semantic_space_id)
    for idx, cand in enumerate(response.get("candidates", ()), start=1):
        entry = _build_candidate_history_record(cand, (query, query_id, idx), point_ctx) if isinstance(cand, Mapping) else None
        _store_if_present(session_history, entry)
    for idx, hit in enumerate(response.get("hits", ()), start=1):
        entry = _build_video_hit_history_record(hit, (query, query_id, idx)) if isinstance(hit, Mapping) else None
        _store_if_present(session_history, entry)


def _store_session_retrieval_history(
    session_history: dict[str, dict[str, object]],
    key: str,
    record: dict[str, object],
) -> None:
    """Preserve benign repeat retrievals; abstain permanently on canonical identity conflict."""
    from ._retrieval_history import merge_session_history_record

    session_history[key] = merge_session_history_record(session_history.get(key), record)


__all__ = [
    "build_search_tool",
    "build_candidate_detail_tool",
    "build_similarity_tool",
    "build_search_intelligence_tool",
    "build_hybrid_point_search_tool",
    "build_search_by_image_tool",
    "build_video_search_tool",
    "build_visual_evidence_tool",
    "build_product_handlers",
]


def build_product_handlers(
    *,
    video_config: Mapping[str, object] | None = None,
    hybrid_runtime: object | None = None,
    visual_rag_config: object | None = None,
    image_reference_config: str | Path | None = None,
    session_history: dict[str, dict[str, object]] | None = None,
    video_reference_context: object | None = None,
    video_reference_session_history: object | None = None,
    local_v2_session: object | None = None,
    personal_local_search_session: object | None = None,
    personal_local_library_search_session: object | None = None,
    personal_local_library_search_executor: object | None = None,
    **context_options: object,
) -> dict[str, Callable[..., dict[str, object]]]:
    """Construct the existing read-only handlers from trusted process startup."""
    from dataclasses import replace
    from pathlib import Path
    from .trusted_discovery_context import build_trusted_discovery_context
    from .visual_rag_contracts import LoadedServerVisualRagContext
    from .visual_rag_evidence import load_server_visual_rag_context

    context = build_trusted_discovery_context(**context_options)
    resolver_history = session_history if session_history is not None else {}
    hybrid_context = replace(context, runtime=hybrid_runtime) if hybrid_runtime is not None else context
    hybrid_configured = (
        getattr(hybrid_context, "point_metadata_snapshot", None) is not None
        and getattr(hybrid_context, "expected_point_snapshot_sha256", None) is not None
    )

    handlers: dict[str, Callable[..., dict[str, object]]] = {
        "search": build_search_tool(context),
        "candidate_detail": build_candidate_detail_tool(context),
        "similarity": build_similarity_tool(context),
        "search_intelligence": build_search_intelligence_tool(context),
    }
    if hybrid_configured:
        raw_hybrid = build_hybrid_point_search_tool(hybrid_context)
        pt_snap = getattr(hybrid_context, "point_metadata_snapshot", None)
        pt_scope = getattr(pt_snap, "scope", None)
        pt_gen_id = getattr(pt_scope, "generation_id", None)
        pt_space_id = getattr(pt_scope, "semantic_space_id", None)

        def search_hybrid_tracked(query: str, top_k: int = 10, per_query_top_k: int = 10) -> dict[str, object]:
            res = raw_hybrid(query=query, top_k=top_k, per_query_top_k=per_query_top_k)
            if session_history is not None:
                _record_session_retrieval_hits(
                    session_history,
                    query=query,
                    response=res,
                    point_generation_id=pt_gen_id,
                    point_semantic_space_id=pt_space_id,
                )
            return res

        handlers["search_hybrid"] = search_hybrid_tracked if session_history is not None else raw_hybrid
    if local_v2_session is not None:
        handlers["search_video_v2"] = build_local_v2_video_search_tool(local_v2_session)
    if personal_local_search_session is not None:
        handlers["search_personal_local"] = build_personal_local_search_tool(personal_local_search_session)
    if personal_local_library_search_session is not None:
        handlers["search_personal_local_library"] = build_personal_local_library_search_tool(
            personal_local_library_search_session, personal_local_library_search_executor,
        )

    if image_reference_config is not None:
        from .trusted_discovery_context import load_image_reference_serving_context

        image_context = load_image_reference_serving_context(
            image_reference_config, context,
        )
        if image_context is not None:
            handlers["search_by_image"] = build_search_by_image_tool(
                image_context,
                session_history=session_history,
            )
    if video_config is not None:
        raw_video = build_video_search_tool(
            index_root=video_config["index_root"],
            generation_id=str(video_config["generation_id"]),
            revision_id=str(video_config["revision_id"]),
            admission_receipt_sha256=str(video_config["admission_receipt_sha256"]),
            runtime=video_config["runtime"],
        )

        def search_video_tracked(query: str, top_k: int = 10) -> dict[str, object]:
            res = raw_video(query=query, top_k=top_k)
            if session_history is not None:
                _record_session_retrieval_hits(session_history, query=query, response=res)
            return res

        handlers["search_video"] = search_video_tracked if session_history is not None else raw_video

    video_reference_search = None
    if is_video_reference_context_enabled(video_reference_context):
        from .video_reference_session import VideoReferenceSessionHistory

        if not isinstance(video_reference_session_history, VideoReferenceSessionHistory):
            raise TypeError("VIDEO_REFERENCE_SESSION_HISTORY_REQUIRED")
        video_reference_search = build_search_by_video_reference_tool(
            video_reference_context,
            session_history=video_reference_session_history,
            session_key=video_reference_session_history.session_key,
            resolver_history=resolver_history,
        )
        handlers["search_by_video"] = video_reference_search

    if visual_rag_config is not None:
        loaded_vis = (
            visual_rag_config
            if isinstance(visual_rag_config, LoadedServerVisualRagContext)
            else load_server_visual_rag_context(Path(str(visual_rag_config)))
        )
        handlers["inspect_visual_evidence"] = build_visual_evidence_tool(
            loaded_vis,
            session_history=resolver_history,
            refresh_session_history=(
                getattr(video_reference_search, "refresh_resolver_projection", None)
            ),
        )
    return handlers


def is_video_reference_context_enabled(context: object | None) -> bool:
    """Check the accepted Task1 capability's shape and internal startup bindings.

    The loader remains the sole registry-authority verifier. This adapter guard
    rejects absent, disabled, incomplete, or internally inconsistent contexts
    before registering a route; P3 retains its serving-time trust checks.
    """
    if context is None:
        return False
    try:
        import re
        from dataclasses import replace
        from pathlib import Path
        from .local_semantic import CheckedSyntheticEG2Runtime
        from .query_modality import QueryModality
        from .reference_admission import (
            ServerReferenceRegistry,
            TrustedServerStartupContext,
            verify_registry_snapshot,
        )
        from .video_serving import VideoReferenceServingContext
        from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity

        if type(context) is not VideoReferenceServingContext:
            return False
        startup = context.startup_context
        registry = context.registry
        runtime = context.runtime
        spec = context.video_build_spec
        if (type(startup) is not TrustedServerStartupContext
                or type(registry) is not ServerReferenceRegistry
                or type(runtime) is not CheckedSyntheticEG2Runtime
                or type(spec) is not VideoBuildSpec):
            return False
        if (startup.allow_video_reference is not True
                or startup.operational_domain != "SYNTHETIC_ONLY"
                or startup.video_build_spec != spec
                or not isinstance(context.index_root, Path)
                or not context.expected_admission_receipt_sha256
                or re.fullmatch(r"[0-9a-f]{64}", context.expected_admission_receipt_sha256) is None):
            return False
        def thaw(value: object) -> object:
            if isinstance(value, Mapping):
                return {key: thaw(item) for key, item in value.items()}
            if isinstance(value, (tuple, list)):
                return tuple(thaw(item) for item in value)
            return value

        profile = runtime.profile
        mutable_spec = replace(
            spec,
            space=thaw(spec.space),
            policy=thaw(spec.policy),
            declared_inventory=thaw(spec.declared_inventory),
            expected_coverage=thaw(spec.expected_coverage),
        )
        identity = build_video_identity(runtime.bind_video_build_spec(mutable_spec))
        if (startup.expected_runtime_implementation_id != profile.profile_id
                or startup.expected_profile_fingerprint != profile.profile_fingerprint
                or startup.expected_generation_id != identity.video_generation_id
                or startup.expected_video_revision_id != identity.video_revision_id
                or startup.expected_space_id != identity.video_space_id
                or type(startup.expected_registry_snapshot_sha256) is not str
                or re.fullmatch(r"[0-9a-f]{64}", startup.expected_registry_snapshot_sha256) is None):
            return False
        entries = registry.entries
        if not isinstance(entries, Mapping) or not entries:
            return False
        verify_registry_snapshot(
            registry,
            expected_snapshot_sha256=startup.expected_registry_snapshot_sha256,
        )
        for entry in entries.values():
            if (getattr(entry, "modality", None) is not QueryModality.VIDEO_REFERENCE
                    or getattr(entry, "lifecycle_state", None) != "ACTIVE"
                    or getattr(entry, "synthetic_only", None) is not True
                    or getattr(entry, "authorization_scope", None) != "SYNTHETIC_LOCAL_TEST_CLIENT"):
                return False
        return True
    except Exception:
        return False
