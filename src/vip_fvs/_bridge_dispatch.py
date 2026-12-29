"""Table-driven operation handlers and post-encoding turn finalization for BridgeServer."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable

from ._bridge_hit_registry import _actual_pilot_media_accept_snapshot
from ._bridge_playback import (
    _deliver_media_image,
    _format_personal_local_hits,
    _identity_playback_response,
    _identity_preview_response,
    _personal_identity_playback_response,
    _remove_selection,
    _run_guarded_search,
)
from ._bridge_protocol import (
    MAX_LINE_BYTES,
    _MEDIA_OPERATIONS,
    _MEDIA_OPERATION_ELIGIBILITY,
    _OPERATIONS,
    _are_nonempty_strings,
    _is_nonempty_str,
    _page_arguments,
    _structured_error_code,
    _validate_operation_argument_keys,
    _validate_query_and_top_k,
    _validate_ref_and_top_k,
)

_OPTIONAL_CAPABILITY_OPS: tuple[tuple[str, str], ...] = (
    ("_search_by_video", "search_by_video"),
    ("_personal_local_library_search_session", "search_personal_local_library"),
    ("_personal_local_library_search_session", "media_accept_snapshot"),
    ("_actual_pilot_retrieval_session", "search_actual_pilot_video"),
    ("_actual_pilot_retrieval_session", "media_accept_snapshot"),
)


@dataclass(frozen=True)
class EncodedTurnContext:
    """Immutable record of one processed and serialized JSON-Lines Bridge request."""

    operation: object
    arguments: object
    request_id: str | None
    response_status: str | None
    result: dict[str, Any] | None
    response: dict[str, Any]
    encoded: bytes
    max_line_bytes: int = MAX_LINE_BYTES


def _simple_desktop_handlers() -> dict[str, Callable[[Any, dict[str, Any]], dict[str, Any]]]:
    return {
        "library": lambda ws, args: ws.library(**_page_arguments(args)),
        "collection_list": lambda ws, args: ws.collections_page(**_page_arguments(args)),
        "collection_detail": lambda ws, args: ws.collection_detail(args["collection_id"]),
        "collection_create": lambda ws, args: {"status": "OK", "collection": ws.collections.create(args["title"]).__dict__},
        "collection_rename": lambda ws, args: {
            "status": "OK",
            "collection": ws.collections.rename(args["collection_id"], args["title"]).__dict__,
        },
        "collection_add_candidate": lambda ws, args: ws.add_candidate(args["collection_id"], args["candidate_ref"]),
        "collection_list_references": lambda ws, args: ws.list_window_references(
            args["collection_id"], limit=args.get("limit", 50), offset=args.get("offset", 0),
        ),
        "collection_remove_window": lambda ws, args: ws.remove_window_reference(
            args["collection_id"], args["selection_id"],
        ),
        "collection_remove_selection": lambda ws, args: _remove_selection(ws, args),
        "index_manager_reconcile": lambda ws, _args: ws.reconcile_index(),
    }


_DESKTOP_HANDLERS = _simple_desktop_handlers()


def collect_discoverable_operations(server: Any) -> frozenset[str]:
    ops = set(_OPERATIONS)
    if server._local_v2_session is None:
        ops.discard("search_video_v2")
    if server._library_management is not None:
        ops |= set(server._library_management.operations)
    for attr_name, op_name in _OPTIONAL_CAPABILITY_OPS:
        if getattr(server, attr_name) is not None:
            ops.add(op_name)
    return frozenset(ops)


def _encoded_response_matches_turn(turn: EncodedTurnContext) -> bool:
    serialized = json.loads(turn.encoded)
    serialized_result = json.loads(
        json.dumps(turn.result, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    )
    if serialized.get("request_id") != turn.request_id:
        return False
    return serialized.get("status") == turn.response_status and serialized.get("result") == serialized_result


def commit_or_discard_video_history(server: Any, turn: EncodedTurnContext) -> None:
    handler = server._search_by_video
    if handler is None:
        return
    if turn.response_status is None:
        handler.discard_session_history()
        return
    try:
        if _encoded_response_matches_turn(turn):
            handler.commit_session_history()
        else:
            handler.discard_session_history()
    except Exception:
        handler.discard_session_history()


def finalize_encoded_turn(server: Any, turn: EncodedTurnContext) -> None:
    if turn.operation == "search_by_video" and server._search_by_video is not None:
        commit_or_discard_video_history(server, turn)
    if not isinstance(turn.arguments, dict):
        return
    query = turn.arguments.get("query")
    if turn.operation in ("search_personal_local_library", "library_search"):
        server._accepted_media_hits.stage_response(
            turn.response, turn.encoded, query=query, max_line_bytes=turn.max_line_bytes,
        )
    elif turn.operation == "search_actual_pilot_video":
        server._accepted_media_hits.stage_actual_pilot_response(
            turn.response, turn.encoded, query=query, max_line_bytes=turn.max_line_bytes,
        )


def _record_session_hits(server: Any, query: str, response: dict[str, Any]) -> None:
    from .mcp_tools import _record_session_retrieval_hits

    pt_snap = getattr(server._context, "point_metadata_snapshot", None)
    pt_scope = getattr(pt_snap, "scope", None)
    _record_session_retrieval_hits(
        server._session_history,
        query=query,
        response=response,
        point_generation_id=getattr(pt_scope, "generation_id", None),
        point_semantic_space_id=getattr(pt_scope, "semantic_space_id", None),
    )


def _op_search(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    return server._search(
        arguments["query"], arguments.get("top_k", 5), arguments.get("metadata_filter"),
    )


def _op_search_hybrid(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    query, top_k = _validate_query_and_top_k(arguments)
    per_query_top_k = arguments.get("per_query_top_k", 10)
    if type(per_query_top_k) is not int:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if server._search_hybrid is None:
        return {"status": "UNAVAILABLE", "error_code": "HYBRID_SEARCH_UNCONFIGURED", "candidates": []}
    res = server._search_hybrid(query=query, top_k=top_k, per_query_top_k=per_query_top_k)
    _record_session_hits(server, query, res)
    return res


def _op_search_video(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    query, top_k = _validate_query_and_top_k(arguments)
    if server._search_video is None:
        return {"status": "UNAVAILABLE", "error_code": "VIDEO_SEARCH_UNCONFIGURED", "hits": []}
    res = server._search_video(query=query, top_k=top_k)
    _record_session_hits(server, query, res)
    return res


def _op_search_video_v2(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    query, top_k = _validate_query_and_top_k(arguments)
    if server._local_v2_session is None:
        return {"status": "UNAVAILABLE", "error_code": "LOCAL_V2_SEARCH_UNCONFIGURED", "hits": []}
    return dict(server._local_v2_session.search(query, top_k=top_k))


def _op_search_personal_local(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    query, top_k = _validate_query_and_top_k(arguments, bounded=True)
    session = server._personal_local_session
    if session is None:
        return {"status": "UNAVAILABLE", "error_code": "PERSONAL_LOCAL_SESSION_UNAVAILABLE", "hits": []}
    try:
        result, evidence = session.search(query, top_k=top_k)
    except ValueError as exc:
        code = str(exc).partition(":")[0]
        return {"status": "ERROR", "error_code": code or "PERSONAL_LOCAL_SEARCH_REFUSED", "hits": []}
    except Exception:
        return {"status": "ERROR", "error_code": "PERSONAL_LOCAL_SEARCH_FAILED", "hits": []}
    return _format_personal_local_hits(result, evidence)


def _op_search_personal_local_library(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    query, top_k = _validate_query_and_top_k(arguments, bounded=True)
    session = server._personal_local_library_search_session
    executor = server._personal_local_library_search_executor
    if session is None or executor is None:
        return {"status": "UNAVAILABLE", "error_code": "PERSONAL_LOCAL_LIBRARY_SESSION_UNAVAILABLE", "hits": []}
    from .personal_local_search_transport import search_personal_local_library_b22

    return _run_guarded_search(
        lambda: search_personal_local_library_b22(session, executor, query=query, top_k=top_k),
        "PERSONAL_LOCAL_LIBRARY_SEARCH_FAILED",
    )


def _attach_pilot_media_snapshot(res: Any) -> Any:
    if not isinstance(res, dict) or res.get("status") != "OK":
        return res
    snapshot = _actual_pilot_media_accept_snapshot(res)
    return {**res, "media_accept_snapshot": snapshot} if snapshot is not None else res


def _op_search_actual_pilot_video(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    query, top_k = _validate_query_and_top_k(arguments, bounded=True)
    session = server._actual_pilot_retrieval_session
    if session is None:
        return {"status": "UNAVAILABLE", "error_code": "ACTUAL_PILOT_RETRIEVAL_UNAVAILABLE", "hits": []}
    from .actual_pilot_search_transport import execute_actual_pilot_video_search

    return _run_guarded_search(
        lambda: _attach_pilot_media_snapshot(
            execute_actual_pilot_video_search(session, query=query, top_k=top_k)
        ),
        "ACTUAL_PILOT_RETRIEVAL_FAILED",
    )


def _op_search_by_image(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    reference_id, top_k = _validate_ref_and_top_k(arguments)
    if server._search_by_image is None:
        return {"status": "UNAVAILABLE", "error_code": "IMAGE_REFERENCE_DISABLED", "hits": []}
    return server._search_by_image(reference_id=reference_id, top_k=top_k)


def _op_search_by_video(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    reference_id, top_k = _validate_ref_and_top_k(arguments, require_nonempty=True)
    if server._search_by_video is None:
        raise ValueError("BRIDGE_OPERATION_UNSUPPORTED")
    return server._search_by_video(reference_id=reference_id, top_k=top_k)


def _is_valid_visual_candidates(candidates: object) -> bool:
    if type(candidates) is not list or not (1 <= len(candidates) <= 4):
        return False
    return all(type(item) is dict for item in candidates)


def _op_inspect_visual_evidence(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    cands = arguments.get("candidates")
    include_images = arguments.get("include_images", False)
    preview = arguments.get("request_source_context_preview")
    if not _is_valid_visual_candidates(cands) or type(include_images) is not bool:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if preview is not None and type(preview) is not str:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if server._inspect_visual_evidence is None:
        return {"status": "UNAVAILABLE", "error_code": "VISUAL_RAG_UNCONFIGURED"}
    return server._inspect_visual_evidence(
        candidates=cands,
        include_images=include_images,
        request_source_context_preview=preview,
    )


def _op_candidate_detail(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    return server._detail(arguments["candidate_ref"])


def _op_source_playback(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    return server._source_playback(arguments["candidate_ref"])


def _op_cached_preview(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    return server._cached_preview(arguments["candidate_ref"], arguments["preview_kind"])


def _op_similarity(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    return server._similarity(
        arguments["candidate_ref"], arguments["mode"], arguments.get("top_k", 5),
    )


def _op_source_identity_playback(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    source_revision_id = arguments.get("source_revision_id")
    if source_revision_id is not None and not _is_nonempty_str(source_revision_id):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if getattr(server._context, "manifest", None) is not None:
        return _identity_playback_response(
            server._context, arguments["occurrence_id"], expected_source_revision_id=source_revision_id,
        )
    if server._personal_workspace is not None or server._library_management is not None:
        return _personal_identity_playback_response(
            server._library_management,
            server._personal_workspace,
            arguments["occurrence_id"],
            expected_source_revision_id=source_revision_id,
        )
    return _identity_playback_response(
        server._context, arguments["occurrence_id"], expected_source_revision_id=source_revision_id,
    )


def _op_cached_preview_identity(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    return _identity_preview_response(
        server._context, arguments["occurrence_id"], arguments["preview_kind"],
    )


def run_desktop_action(server: Any, action: Callable[[Any], dict[str, Any]]) -> dict[str, Any]:
    if server._workspace is None:
        return {"status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE"}
    try:
        return action(server._workspace)
    except ValueError as exc:
        return {"status": "ERROR", "error_code": _structured_error_code(str(exc), "BRIDGE_REQUEST_INVALID")}
    except Exception:
        return {"status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE"}


def _op_collection_seek_request(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    if not _are_nonempty_strings((arguments["collection_id"], arguments["selection_id"])):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return run_desktop_action(
        server,
        lambda ws: ws.collection_seek_request(arguments["collection_id"], arguments["selection_id"]),
    )


def _op_collection_add_window(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    if server._personal_workspace is not None:
        return run_desktop_action(
            server,
            lambda ws: ws.add_window_reference(arguments["collection_id"], arguments["hit"]),
        )
    return run_desktop_action(
        server,
        lambda ws: ws.add_window_reference(
            arguments["collection_id"],
            server._accepted_media_hits.resolve_window_reference(arguments["hit"]),
        ),
    )


def _op_index_manager(server: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    result = run_desktop_action(server, lambda ws: ws.index_manager())
    if result.get("status") == "OK":
        result["process_identity"] = dict(server._process_identity)
        result["capabilities"] = {
            "dense": True,
            "hybrid": server._search_hybrid is not None,
            "video": server._search_video is not None,
        }
    return result


def _op_media_catalog(server: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    if server._workspace is None:
        return {"status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE"}
    return server._workspace.media_catalog(
        filter=arguments["filter"], limit=arguments["limit"], offset=arguments["offset"],
    )


def _validate_summary_authority(service: Any) -> dict[str, Any] | None:
    from .media_presentation import _validate_authority

    try:
        _validate_authority(service.authority, purpose="SUMMARY")
    except ValueError as exc:
        return {"status": "ERROR", "error_code": _structured_error_code(str(exc), "BRIDGE_REQUEST_INVALID")}
    return None


def _authority_checked_media_summary(service: Any, workspace: Any) -> dict[str, Any]:
    pre_error = _validate_summary_authority(service)
    if pre_error is not None:
        return pre_error
    try:
        summary = workspace.media_catalog_summary()
    except Exception:
        return {"status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE"}
    post_error = _validate_summary_authority(service)
    if post_error is not None:
        return post_error
    return {"status": "OK", **summary, "operation_eligibility": dict(_MEDIA_OPERATION_ELIGIBILITY)}


def op_media_status(server: Any, _arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    if server._personal_preview_service is not None and server._personal_workspace is not None:
        result = run_desktop_action(server, lambda ws: ws.media_catalog_summary())
        if "declared_count" not in result:
            return result
        return {"status": "OK", **result, "operation_eligibility": dict(_MEDIA_OPERATION_ELIGIBILITY)}
    if server._media_presentation is None:
        return {"status": "UNAVAILABLE", "error_code": "MEDIA_PRESENTATION_UNCONFIGURED"}
    if server._workspace is None:
        return {"status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE"}
    return _authority_checked_media_summary(server._media_presentation, server._workspace)


def _dispatch_personal_media(
    preview_service: Any, operation: str, scope: Any, arguments: dict[str, Any],
) -> dict[str, Any]:
    if operation == "media_manifest":
        return preview_service.personal_manifest(
            scope, limit=arguments.get("limit", 8), offset=arguments.get("offset", 0),
        )
    if operation == "media_image":
        derivative_id = arguments["derivative_id"]
        if not _is_nonempty_str(derivative_id):
            raise ValueError("MEDIA_DERIVATIVE_ID_INVALID")
        return preview_service.personal_image(scope, derivative_id)
    raise ValueError("MEDIA_OPERATION_UNSUPPORTED")


def _dispatch_standard_media_scope(
    server: Any, operation: str, scope: Any, arguments: dict[str, Any],
) -> dict[str, Any]:
    if scope.kind == "WINDOW" and not server._accepted_media_hits.resolve_hit(scope.hit):
        raise ValueError("MEDIA_HIT_UNACKNOWLEDGED")
    if operation == "media_manifest":
        return {
            "status": "OK",
            **server._media_presentation.manifest(
                scope, arguments.get("limit", 8), arguments.get("offset", 0),
            ),
        }
    if operation == "media_image":
        return _deliver_media_image(server._media_presentation, scope, arguments["derivative_id"])
    raise ValueError("MEDIA_OPERATION_UNSUPPORTED")


def _extract_media_exception_message(exc: Exception) -> str:
    if isinstance(exc, KeyError):
        return exc.args[0] if exc.args and isinstance(exc.args[0], str) else ""
    return str(exc)


def dispatch_media_operation(
    server: Any, operation: str, arguments: dict[str, Any],
) -> dict[str, Any]:
    try:
        from .media_presentation_contracts import MediaScope

        if operation == "media_accept_snapshot":
            accepted = server._accepted_media_hits.acknowledge(
                arguments["query_id"],
                arguments["query_sha256"],
                arguments["snapshot_sha256"],
                arguments["compatibility_sha256"],
            )
            return {"status": "OK", **accepted}
        if server._media_presentation is None:
            return {"status": "UNAVAILABLE", "error_code": "MEDIA_PRESENTATION_UNCONFIGURED"}
        scope = MediaScope.from_dict(arguments["scope"])
        if (
            server._personal_preview_service is not None
            and server._media_presentation is server._personal_preview_service
        ):
            return _dispatch_personal_media(server._personal_preview_service, operation, scope, arguments)
        return _dispatch_standard_media_scope(server, operation, scope, arguments)
    except (ValueError, TypeError, KeyError) as exc:
        raw = _extract_media_exception_message(exc)
        return {"status": "ERROR", "error_code": _structured_error_code(raw, "BRIDGE_REQUEST_INVALID")}


_DIRECT_OPERATION_HANDLERS: dict[str, Callable[[Any, dict[str, Any]], dict[str, Any]]] = {
    "media_status": op_media_status,
    "media_catalog": _op_media_catalog,
    "search": _op_search,
    "search_hybrid": _op_search_hybrid,
    "search_video": _op_search_video,
    "search_video_v2": _op_search_video_v2,
    "search_personal_local": _op_search_personal_local,
    "search_personal_local_library": _op_search_personal_local_library,
    "search_actual_pilot_video": _op_search_actual_pilot_video,
    "search_by_image": _op_search_by_image,
    "search_by_video": _op_search_by_video,
    "inspect_visual_evidence": _op_inspect_visual_evidence,
    "candidate_detail": _op_candidate_detail,
    "source_playback": _op_source_playback,
    "cached_preview": _op_cached_preview,
    "similarity": _op_similarity,
    "source_identity_playback": _op_source_identity_playback,
    "cached_preview_identity": _op_cached_preview_identity,
    "collection_seek_request": _op_collection_seek_request,
    "collection_add_window": _op_collection_add_window,
    "index_manager": _op_index_manager,
}


def dispatch_bridge_operation(
    server: Any, operation: str, arguments: dict[str, Any],
) -> dict[str, Any]:
    if server._library_management is not None and operation in server._library_management.operations:
        return server._library_management.desktop(operation, arguments)
    _validate_operation_argument_keys(operation, arguments)
    if operation in _MEDIA_OPERATIONS:
        return dispatch_media_operation(server, operation, arguments)
    direct = _DIRECT_OPERATION_HANDLERS.get(operation)
    if direct is not None:
        return direct(server, arguments)
    simple = _DESKTOP_HANDLERS.get(operation)
    if simple is not None:
        return run_desktop_action(server, lambda ws: simple(ws, arguments))
    raise ValueError("BRIDGE_OPERATION_UNSUPPORTED")
