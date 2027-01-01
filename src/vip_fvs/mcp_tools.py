"""SDK-independent read-only handlers for the shared discovery service."""
from __future__ import annotations

from typing import Any, Callable, Mapping

from persistent_local_index.search import MetadataFilter

from ._mcp_errors import _SAFE_HANDLER_ERROR_CODES, _error_response
from ._mcp_image_reference import build_search_by_image_tool
from ._mcp_personal_search import build_personal_local_search_tool
from ._mcp_candidate_projection import _APPROVED_EVIDENCE_CLASSES, _project_candidate, _thaw_json_value
from ._mcp_retrieval_records import _record_session_retrieval_hits, _store_session_retrieval_history
from ._mcp_video_reference import (
    build_search_by_video_reference_tool,
    build_visual_evidence_tool,
    is_video_reference_context_enabled,
)

try:
    from .discovery_service import (
        DiscoveryRequest,
        DiscoveryResult,
        SimilarityMode,
        SimilarityRequest,
        discover,
        discover_similar,
        resolve_candidate_reference as _resolve_candidate_reference,
    )
except ModuleNotFoundError as _discovery_exc:
    if _discovery_exc.name not in {"vip_fvs.discovery_service", "discovery_service"}:
        raise

    from ._mcp_discovery_fallback import (
        DiscoveryRequest,
        DiscoveryResult,
        SimilarityMode,
        SimilarityRequest,
        discover,
        discover_similar,
        _resolve_candidate_reference,
    )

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


def _register_reference_search(handlers, video_reference_context, video_reference_session_history, resolver_history):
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
    return video_reference_search


def _register_video_search(handlers, video_config, session_history):
    raw_video = build_video_search_tool(
        index_root=video_config["index_root"],
        generation_id=str(video_config["generation_id"]),
        revision_id=str(video_config["revision_id"]),
        admission_receipt_sha256=str(video_config["admission_receipt_sha256"]),
        runtime=video_config["runtime"],
    )
    pending_record: tuple[str, dict[str, object]] | None = None

    def search_video_tracked(query: str, top_k: int = 10) -> dict[str, object]:
        nonlocal pending_record
        pending_record = None
        res = raw_video(query=query, top_k=top_k)
        pending_record = (query, res)
        return res

    def discard_session_history() -> None:
        nonlocal pending_record
        pending_record = None

    def commit_session_history() -> None:
        nonlocal pending_record
        pending, pending_record = pending_record, None
        if pending is not None and session_history is not None:
            query, res = pending
            _record_session_retrieval_hits(session_history, query=query, response=res)

    setattr(search_video_tracked, "discard_session_history", discard_session_history)
    setattr(search_video_tracked, "commit_session_history", commit_session_history)
    handlers["search_video"] = search_video_tracked if session_history is not None else raw_video


def _register_image_search(handlers, image_reference_config, context, session_history):
    from .trusted_discovery_context import load_image_reference_serving_context

    image_context = load_image_reference_serving_context(
        image_reference_config, context,
    )
    if image_context is not None:
        handlers["search_by_image"] = build_search_by_image_tool(
            image_context,
            session_history=session_history,
        )


def _register_hybrid_search(handlers, hybrid_context, session_history):
    raw_hybrid = build_hybrid_point_search_tool(hybrid_context)
    pt_snap = getattr(hybrid_context, "point_metadata_snapshot", None)
    pt_scope = getattr(pt_snap, "scope", None)
    pt_gen_id = getattr(pt_scope, "generation_id", None)
    pt_space_id = getattr(pt_scope, "semantic_space_id", None)
    pending_record: tuple[str, dict[str, object]] | None = None

    def search_hybrid_tracked(query: str, top_k: int = 10, per_query_top_k: int = 10) -> dict[str, object]:
        nonlocal pending_record
        pending_record = None
        res = raw_hybrid(query=query, top_k=top_k, per_query_top_k=per_query_top_k)
        pending_record = (query, res)
        return res

    def discard_session_history() -> None:
        nonlocal pending_record
        pending_record = None

    def commit_session_history() -> None:
        nonlocal pending_record
        pending, pending_record = pending_record, None
        if pending is not None and session_history is not None:
            query, res = pending
            _record_session_retrieval_hits(
                session_history,
                query=query,
                response=res,
                point_generation_id=pt_gen_id,
                point_semantic_space_id=pt_space_id,
            )

    setattr(search_hybrid_tracked, "discard_session_history", discard_session_history)
    setattr(search_hybrid_tracked, "commit_session_history", commit_session_history)
    handlers["search_hybrid"] = search_hybrid_tracked if session_history is not None else raw_hybrid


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
        _register_hybrid_search(handlers, hybrid_context, session_history)
    if local_v2_session is not None:
        handlers["search_video_v2"] = build_local_v2_video_search_tool(local_v2_session)
    if personal_local_search_session is not None:
        handlers["search_personal_local"] = build_personal_local_search_tool(personal_local_search_session)
    if personal_local_library_search_session is not None:
        handlers["search_personal_local_library"] = build_personal_local_library_search_tool(
            personal_local_library_search_session, personal_local_library_search_executor,
        )

    if image_reference_config is not None:
        _register_image_search(handlers, image_reference_config, context, session_history)
    if video_config is not None:
        _register_video_search(handlers, video_config, session_history)

    video_reference_search = None
    if is_video_reference_context_enabled(video_reference_context):
        video_reference_search = _register_reference_search(handlers, video_reference_context, video_reference_session_history, resolver_history)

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
