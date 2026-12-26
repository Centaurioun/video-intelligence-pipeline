"""Bounded JSON Lines adapter for one retained shared-discovery context."""
from __future__ import annotations

import json
import argparse
import base64
import hashlib
import math
import os
import re
import sys
from dataclasses import asdict, is_dataclass
from typing import Any, BinaryIO
from pathlib import Path
from uuid import uuid4

from .mcp_tools import (
    build_candidate_detail_tool,
    build_hybrid_point_search_tool,
    build_search_tool,
    build_similarity_tool,
    build_video_search_tool,
)

PROTOCOL_VERSION = 1
MAX_LINE_BYTES = 65_536
_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z", re.ASCII)
_OPERATIONS = {
    "search", "search_hybrid", "search_video", "search_video_v2", "inspect_visual_evidence",
    "search_by_image",
    "candidate_detail", "source_playback", "cached_preview", "similarity",
    "library", "source_identity_playback", "cached_preview_identity", "collection_list", "collection_detail",
    "collection_create", "collection_rename", "collection_add_candidate", "collection_seek_request",
    "collection_remove_selection", "collection_add_window", "collection_list_references",
    "collection_remove_window", "index_manager",
    "index_manager_reconcile",
    "media_status",
    "search_personal_local",
    "search_personal_local_library",
}
_SEARCH_FIELDS = {"query", "top_k", "metadata_filter"}
_HYBRID_SEARCH_FIELDS = {"query", "top_k", "per_query_top_k"}
_VIDEO_SEARCH_FIELDS = {"query", "top_k"}
_LOCAL_V2_VIDEO_SEARCH_FIELDS = {"query", "top_k"}
_PERSONAL_LOCAL_SEARCH_FIELDS = {"query", "top_k"}
_ACTUAL_PILOT_VIDEO_SEARCH_FIELDS = {"query", "top_k"}
_SEARCH_BY_IMAGE_FIELDS = {"reference_id", "top_k"}
_SEARCH_BY_VIDEO_FIELDS = {"reference_id", "top_k"}
_VISUAL_EVIDENCE_FIELDS = {"candidates", "include_images", "request_source_context_preview"}
_DETAIL_FIELDS = {"candidate_ref"}
_CACHED_PREVIEW_FIELDS = {"candidate_ref", "preview_kind"}
_SIMILARITY_FIELDS = {"candidate_ref", "mode", "top_k"}
_PAGED_FIELDS = {"limit", "offset"}
_MEDIA_SNAPSHOT_FIELDS = {"query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256"}
_MEDIA_CATALOG_FIELDS = {"filter", "limit", "offset"}
_MEDIA_MANIFEST_FIELDS = {"scope", "limit", "offset"}
_MEDIA_IMAGE_FIELDS = {"scope", "derivative_id"}
_MEDIA_STATUS_FIELDS: set[str] = set()
_MEDIA_OPERATIONS = {"media_accept_snapshot", "media_manifest", "media_image"}
_STRICT_JSON_OPERATIONS = _MEDIA_OPERATIONS | {"media_catalog"}


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("BRIDGE_REQUEST_INVALID")
        value[key] = item
    return value


def _legacy_json_numbers(value: Any) -> Any:
    """Keep historical float decoding for pre-existing Bridge operations."""
    from decimal import Decimal
    if type(value) is Decimal:
        return float(value)
    if type(value) is list:
        return [_legacy_json_numbers(item) for item in value]
    if type(value) is dict:
        return {key: _legacy_json_numbers(item) for key, item in value.items()}
    return value


class BridgeServer:
    """Serialize allowlisted operations through one live discovery context."""

    def __init__(self, context: object, collections_path: str | Path | None = None,
                 recovery_startup: dict[str, Any] | None = None,
                 video_config: dict[str, Any] | None = None,
                 hybrid_runtime: object | None = None,
                 visual_rag_config: str | Path | None = None,
                 image_reference_config: str | Path | None = None,
                 video_reference_context: object | None = None,
                 local_v2_session: object | None = None,
                 personal_local_session: object | None = None,
                 personal_local_library_search_session: object | None = None,
                 personal_local_library_search_executor: object | None = None,
                 actual_pilot_retrieval_session: object | None = None,
                 media_presentation_service: object | None = None,
                 window_reference_verifier: object | None = None,
                 *, library_management: object | None = None,
                 personal_workspace: object | None = None,
                 personal_preview_service: object | None = None) -> None:
        from dataclasses import replace
        from .mcp_tools import build_visual_evidence_tool
        from .visual_rag_evidence import load_server_visual_rag_context

        self._library_management = library_management
        self._personal_workspace = personal_workspace
        self._personal_preview_service = personal_preview_service
        self._context = context
        self._collections_path = str(Path(collections_path).resolve()) if collections_path is not None else None
        self._video_config = dict(video_config) if video_config is not None else None
        self._session_history: dict[str, dict[str, Any]] = {}
        self._video_reference_context = video_reference_context
        self._local_v2_session = local_v2_session
        # This capability is injected only by an already-authorized S1 owner.
        # Request JSON cannot construct, select, or replace the session.
        self._personal_local_session = personal_local_session
        self._personal_local_library_search_session = personal_local_library_search_session
        self._personal_local_library_search_executor = personal_local_library_search_executor
        self._actual_pilot_retrieval_session = actual_pilot_retrieval_session
        self._media_presentation = None
        self._accepted_media_hits = MediaAcceptedHitRegistry()
        self.set_media_presentation_service(media_presentation_service)
        self._video_reference_session_history = None
        self._search_by_video = None
        if visual_rag_config is not None:
            loaded_vis = load_server_visual_rag_context(visual_rag_config)
            self._visual_rag_max_serialized_bytes = (
                loaded_vis.budget.max_serialized_response_bytes
                if loaded_vis.budget is not None
                else 4 * 1024 * 1024
            )
            self._inspect_visual_evidence = build_visual_evidence_tool(
                loaded_vis,
                session_history=self._session_history,
            )
        else:
            self._visual_rag_max_serialized_bytes = 4 * 1024 * 1024
            self._inspect_visual_evidence = None
        self._process_identity = {
            "run_id": uuid4().hex,
            "config_fingerprint": _startup_config_fingerprint(
                context, self._collections_path, recovery_startup, self._video_config
            ),
        }
        self._search = build_search_tool(context)
        self._search_by_image = None
        if image_reference_config is not None:
            from .mcp_tools import build_search_by_image_tool
            from .trusted_discovery_context import load_image_reference_serving_context

            image_context = load_image_reference_serving_context(image_reference_config, context)
            if image_context is not None:
                self._search_by_image = build_search_by_image_tool(
                    image_context, session_history=self._session_history,
                )
        from .mcp_tools import is_video_reference_context_enabled
        if is_video_reference_context_enabled(video_reference_context):
            from .mcp_tools import build_search_by_video_reference_tool
            from .video_reference_session import VideoReferenceSessionHistory

            history = VideoReferenceSessionHistory()
            self._video_reference_session_history = history
            self._search_by_video = build_search_by_video_reference_tool(
                video_reference_context,
                session_history=history,
                session_key=history.session_key,
                resolver_history=self._session_history,
            )
            if self._inspect_visual_evidence is not None:
                self._inspect_visual_evidence.set_video_history_refresh(
                    self._search_by_video.refresh_resolver_projection
                )
        hybrid_context = replace(context, runtime=hybrid_runtime) if hybrid_runtime is not None else context
        self._search_hybrid = (
            build_hybrid_point_search_tool(hybrid_context)
            if (getattr(context, "point_metadata_snapshot", None) is not None
                and getattr(context, "expected_point_snapshot_sha256", None) is not None)
            else None
        )
        self._search_video = (
            build_video_search_tool(
                index_root=self._video_config["index_root"],
                generation_id=str(self._video_config["generation_id"]),
                revision_id=str(self._video_config["revision_id"]),
                admission_receipt_sha256=str(self._video_config["admission_receipt_sha256"]),
                runtime=self._video_config["runtime"],
            )
            if self._video_config is not None
            else None
        )
        self._detail = build_candidate_detail_tool(context)
        self._similarity = build_similarity_tool(context)
        from .discovery_service import resolve_candidate_source_playback
        self._source_playback = lambda candidate_ref: _source_playback_response(
            resolve_candidate_source_playback, context, candidate_ref
        )
        from .discovery_service import resolve_candidate_cached_preview
        self._cached_preview = lambda candidate_ref, preview_kind: _cached_preview_response(
            resolve_candidate_cached_preview, context, candidate_ref, preview_kind
        )
        self._workspace = None
        if personal_workspace is not None:
            self._workspace = personal_workspace
        elif collections_path is not None and library_management is None:
            from .desktop_workspace import DesktopWorkspace
            self._workspace = DesktopWorkspace(
                context, collections_path, recovery_startup,
                window_reference_verifier=window_reference_verifier or self._accepted_media_hits,
            )
        if self._media_presentation is None and personal_preview_service is not None:
            self._media_presentation = personal_preview_service

    def close(self) -> None:
        first_error: Exception | None = None
        for resource in (
            self._workspace,
            self._local_v2_session,
            self._personal_local_session,
            self._personal_local_library_search_session,
            self._actual_pilot_retrieval_session,
        ):
            if resource is None:
                continue
            try:
                resource.close()
            except Exception as error:
                if first_error is None:
                    first_error = error
        if first_error is not None:
            raise first_error

    @property
    def operations(self) -> frozenset[str]:
        """Operations discoverable for this startup capability snapshot."""
        return frozenset(
            (_OPERATIONS - ({"search_video_v2"} if self._local_v2_session is None else set()))
            | (self._library_management.operations if self._library_management is not None else set())
            | ({"search_by_video"} if self._search_by_video is not None else set())
            | ({"search_personal_local_library"} if self._personal_local_library_search_session is not None else set())
            | ({"search_actual_pilot_video"} if self._actual_pilot_retrieval_session is not None else set())
            | ({"media_accept_snapshot"}
               if (self._personal_local_library_search_session is not None
                   or self._actual_pilot_retrieval_session is not None) else set())
            | ({"media_catalog"} if self._workspace is not None else set())
            | ((_MEDIA_OPERATIONS - {"media_accept_snapshot"})
               if self._media_presentation is not None else set())
        )

    def set_media_presentation_service(self, service: object | None) -> None:
        if service is not None:
            from .media_presentation import MediaPresentationService, _validate_authority
            if type(service) is not MediaPresentationService:
                raise ValueError("MEDIA_SERVICE_INVALID")
            _validate_authority(service.authority, purpose="MANIFEST")
        self._media_presentation = service

    def handle_line(self, line: bytes) -> bytes:
        request_id: str | None = None
        try:
            if not isinstance(line, bytes) or len(line) > MAX_LINE_BYTES:
                raise ValueError("BRIDGE_REQUEST_TOO_LARGE")
            from decimal import Decimal
            request = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_object, parse_float=Decimal)
            if type(request) is not dict or set(request) != {
                "protocol_version", "request_id", "operation", "arguments"
            }:
                raise ValueError("BRIDGE_REQUEST_INVALID")
            raw_id = request["request_id"]
            if type(raw_id) is not str or _REQUEST_ID.fullmatch(raw_id) is None:
                raise ValueError("BRIDGE_REQUEST_ID_INVALID")
            request_id = raw_id
            if type(request["protocol_version"]) is not int or request["protocol_version"] != PROTOCOL_VERSION:
                raise ValueError("BRIDGE_PROTOCOL_VERSION_UNSUPPORTED")
            operation, arguments = request["operation"], request["arguments"]
            if type(operation) is str and operation not in _STRICT_JSON_OPERATIONS:
                arguments = _legacy_json_numbers(arguments)
            if type(operation) is not str or operation not in self.operations or type(arguments) is not dict:
                raise ValueError("BRIDGE_OPERATION_UNSUPPORTED")
            result = self._dispatch(operation, arguments)
            status = result.get("status")
            if (operation == "search_personal_local_library" and status is None
                    and set(result) == {"query_id", "snapshot_sha256", "query_sha256",
                                        "compatibility_sha256", "hits"}):
                status = "OK"
            if status not in {"OK", "NO_MATCH", "HYBRID", "DENSE_ONLY", "SPARSE_ONLY", "ABSTAIN", "ERROR", "UNAVAILABLE"}:
                raise ValueError("BRIDGE_HANDLER_RESPONSE_INVALID")
            response_status = (
                "OK"
                if status in {"HYBRID", "DENSE_ONLY", "SPARSE_ONLY"}
                else "NO_MATCH"
                if status == "ABSTAIN"
                else status
            )
            response = {
                "protocol_version": PROTOCOL_VERSION,
                "request_id": request_id,
                "status": response_status,
                "result": result,
            }
        except (UnicodeDecodeError, json.JSONDecodeError):
            response = self._error(request_id, "BRIDGE_REQUEST_INVALID")
        except ValueError as exc:
            code = str(exc).partition(":")[0]
            if re.fullmatch(r"[A-Z0-9_]{1,64}", code) is None:
                code = "BRIDGE_REQUEST_INVALID"
            response = self._error(request_id, code)
        except Exception:
            response = self._error(request_id, "BRIDGE_INTERNAL_ERROR")
        max_out = (
            self._visual_rag_max_serialized_bytes
            if isinstance(locals().get("request"), dict) and locals()["request"].get("operation") == "inspect_visual_evidence"
            else MAX_LINE_BYTES
        )
        encoded = self._encode(response, max_bytes=max_out)
        if isinstance(locals().get("request"), dict) and locals()["request"].get("operation") == "search_by_video":
            handler = self._search_by_video
            if handler is not None:
                try:
                    serialized = json.loads(encoded)
                    result = locals().get("result")
                    serialized_result = json.loads(json.dumps(
                        result, ensure_ascii=False, allow_nan=False,
                        separators=(",", ":"),
                    ))
                    if (
                        serialized.get("request_id") == request_id
                        and serialized.get("status") == response_status
                        and serialized.get("result") == serialized_result
                    ):
                        handler.commit_session_history()
                    else:
                        handler.discard_session_history()
                except Exception:
                    handler.discard_session_history()
        if isinstance(locals().get("request"), dict):
            req_op = locals()["request"].get("operation")
            if req_op == "search_personal_local_library":
                self._accepted_media_hits.stage_response(
                    response, encoded, query=locals()["request"].get("arguments", {}).get("query"))
            elif req_op == "library_search":
                self._accepted_media_hits.stage_response(
                    response, encoded, query=locals()["request"].get("arguments", {}).get("query"))
            elif req_op == "search_actual_pilot_video":
                self._accepted_media_hits.stage_actual_pilot_response(
                    response, encoded, query=locals()["request"].get("arguments", {}).get("query"))
        return encoded


    def _dispatch(self, operation: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if self._library_management is not None and operation in self._library_management.operations:
            return self._library_management.desktop(operation, arguments)
        fields = {
            "search": _SEARCH_FIELDS,
            "search_hybrid": _HYBRID_SEARCH_FIELDS,
            "search_video": _VIDEO_SEARCH_FIELDS,
            "search_video_v2": _LOCAL_V2_VIDEO_SEARCH_FIELDS,
            "search_personal_local": _PERSONAL_LOCAL_SEARCH_FIELDS,
            "search_personal_local_library": _PERSONAL_LOCAL_SEARCH_FIELDS,
            "search_actual_pilot_video": _ACTUAL_PILOT_VIDEO_SEARCH_FIELDS,
            "search_by_image": _SEARCH_BY_IMAGE_FIELDS,
            "search_by_video": _SEARCH_BY_VIDEO_FIELDS,
            "inspect_visual_evidence": _VISUAL_EVIDENCE_FIELDS,
            "candidate_detail": _DETAIL_FIELDS,
            "source_playback": _DETAIL_FIELDS,
            "cached_preview": _CACHED_PREVIEW_FIELDS,
            "similarity": _SIMILARITY_FIELDS,
            "library": _PAGED_FIELDS,
            "source_identity_playback": {"occurrence_id", "source_revision_id"},
            "cached_preview_identity": {"occurrence_id", "preview_kind"},
            "collection_list": _PAGED_FIELDS,
            "collection_detail": {"collection_id"},
            "collection_seek_request": {"collection_id", "selection_id"},
            "collection_create": {"title"},
            "collection_rename": {"collection_id", "title"},
            "collection_add_candidate": {"collection_id", "candidate_ref"},
            "collection_remove_selection": {"collection_id", "selection_id"},
            "collection_add_window": {"collection_id", "hit"},
            "collection_list_references": {"collection_id", "limit", "offset"},
            "collection_remove_window": {"collection_id", "selection_id"},
            "index_manager": set(),
            "index_manager_reconcile": set(),
            "media_accept_snapshot": _MEDIA_SNAPSHOT_FIELDS,
            "media_catalog": _MEDIA_CATALOG_FIELDS,
            "media_manifest": _MEDIA_MANIFEST_FIELDS,
            "media_image": _MEDIA_IMAGE_FIELDS,
            "media_status": _MEDIA_STATUS_FIELDS,
        }[operation]
        if set(arguments) - fields:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        required_fields = {
            "search": {"query"},
            "search_hybrid": {"query"},
            "search_video": {"query"},
            "search_video_v2": {"query"},
            "search_personal_local": {"query"},
            "search_personal_local_library": {"query"},
            "search_actual_pilot_video": {"query"},
            "search_by_image": {"reference_id"},
            "search_by_video": {"reference_id"},
            "inspect_visual_evidence": {"candidates"},
            "candidate_detail": _DETAIL_FIELDS,
            "source_playback": _DETAIL_FIELDS, "cached_preview": _CACHED_PREVIEW_FIELDS,
            "similarity": {"candidate_ref", "mode"},
            "source_identity_playback": {"occurrence_id"},
            "cached_preview_identity": {"occurrence_id", "preview_kind"},
            "collection_detail": {"collection_id"}, "collection_create": {"title"},
            "collection_seek_request": {"collection_id", "selection_id"},
            "collection_rename": {"collection_id", "title"},
            "collection_add_candidate": {"collection_id", "candidate_ref"},
            "collection_remove_selection": {"collection_id", "selection_id"},
            "collection_add_window": {"collection_id", "hit"},
            "collection_list_references": {"collection_id"},
            "collection_remove_window": {"collection_id", "selection_id"},
            "library": set(), "collection_list": set(), "index_manager": set(),
            "index_manager_reconcile": set(),
            "media_accept_snapshot": _MEDIA_SNAPSHOT_FIELDS,
            "media_catalog": _MEDIA_CATALOG_FIELDS,
            "media_manifest": _MEDIA_MANIFEST_FIELDS,
            "media_image": _MEDIA_IMAGE_FIELDS,
            "media_status": _MEDIA_STATUS_FIELDS,
        }[operation]
        if not required_fields <= set(arguments):
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        if operation == "media_status":
            return self._media_status()
        if operation == "media_catalog":
            if self._workspace is None:
                return {"status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE"}
            return self._workspace.media_catalog(
                filter=arguments["filter"], limit=arguments["limit"], offset=arguments["offset"])
        if operation in _MEDIA_OPERATIONS:
            return self._media_dispatch(operation, arguments)
        if operation == "search":
            if not {"query"} <= set(arguments):
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            return self._search(
                arguments["query"], arguments.get("top_k", 5),
                arguments.get("metadata_filter"),
            )
        if operation == "search_hybrid":
            if type(arguments.get("query")) is not str:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            top_k = arguments.get("top_k", 10)
            per_query_top_k = arguments.get("per_query_top_k", 10)
            if type(top_k) is not int or type(per_query_top_k) is not int:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            if self._search_hybrid is None:
                return {"status": "UNAVAILABLE", "error_code": "HYBRID_SEARCH_UNCONFIGURED", "candidates": []}
            res = self._search_hybrid(
                query=arguments["query"],
                top_k=top_k,
                per_query_top_k=per_query_top_k,
            )
            from .mcp_tools import _record_session_retrieval_hits
            pt_snap = getattr(self._context, "point_metadata_snapshot", None)
            pt_scope = getattr(pt_snap, "scope", None)
            _record_session_retrieval_hits(
                self._session_history,
                query=arguments["query"],
                response=res,
                point_generation_id=getattr(pt_scope, "generation_id", None),
                point_semantic_space_id=getattr(pt_scope, "semantic_space_id", None),
            )
            return res
        if operation == "search_video":
            if type(arguments.get("query")) is not str:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            top_k = arguments.get("top_k", 10)
            if type(top_k) is not int:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            if self._search_video is None:
                return {"status": "UNAVAILABLE", "error_code": "VIDEO_SEARCH_UNCONFIGURED", "hits": []}
            res = self._search_video(
                query=arguments["query"],
                top_k=top_k,
            )
            from .mcp_tools import _record_session_retrieval_hits
            pt_snap = getattr(self._context, "point_metadata_snapshot", None)
            pt_scope = getattr(pt_snap, "scope", None)
            _record_session_retrieval_hits(
                self._session_history,
                query=arguments["query"],
                response=res,
                point_generation_id=getattr(pt_scope, "generation_id", None),
                point_semantic_space_id=getattr(pt_scope, "semantic_space_id", None),
            )
            return res
        if operation == "search_video_v2":
            if type(arguments.get("query")) is not str:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            top_k = arguments.get("top_k", 10)
            if type(top_k) is not int:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            if self._local_v2_session is None:
                return {"status": "UNAVAILABLE", "error_code": "LOCAL_V2_SEARCH_UNCONFIGURED", "hits": []}
            return dict(self._local_v2_session.search(arguments["query"], top_k=top_k))
        if operation == "search_personal_local":
            query = arguments.get("query")
            top_k = arguments.get("top_k", 10)
            if type(query) is not str or type(top_k) is not int or not 1 <= top_k <= 100:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            session = self._personal_local_session
            if session is None:
                return {"status": "UNAVAILABLE", "error_code": "PERSONAL_LOCAL_SESSION_UNAVAILABLE", "hits": []}
            try:
                result, evidence = session.search(query, top_k=top_k)
            except ValueError as exc:
                # Session refusal codes are designed for user-visible diagnosis.
                code = str(exc).partition(":")[0]
                return {"status": "ERROR", "error_code": code or "PERSONAL_LOCAL_SEARCH_REFUSED", "hits": []}
            except Exception:
                return {"status": "ERROR", "error_code": "PERSONAL_LOCAL_SEARCH_FAILED", "hits": []}
            hits = []
            for hit in result.hits:
                hits.append({
                    "rank": hit.rank, "score": hit.score, "generation_id": hit.generation_id,
                    "revision_id": hit.revision_id, "video_space_id": hit.video_space_id,
                    "vector_row_id": hit.vector_row_id, "expected_ordinal": hit.expected_ordinal,
                    "window_fingerprint": hit.window_fingerprint, "source_sha256": hit.source_sha256,
                    "stream_index": hit.stream_index, "start_pts": hit.start_pts,
                    "end_pts_exclusive": hit.end_pts_exclusive, "timebase_num": hit.timebase_num,
                    "timebase_den": hit.timebase_den,
                    "occurrences": [{
                        "occurrence_id": binding.occurrence_id,
                        "source_revision_id": binding.source_revision_id,
                    } for binding in hit.occurrence_bindings],
                    "evidence_class": hit.evidence_class,
                    "binding_eligible": hit.binding_eligible,
                    "playback_state": "NOT_REQUESTED",
                })
            return {"status": "OK" if hits else "NO_MATCH", "query": result.query,
                    "hits": hits, "evidence": {"query_attempt_id": evidence.query_attempt_id,
                    "generation_id": evidence.generation_id, "revision_id": evidence.revision_id,
                    "hit_count": evidence.hit_count}}
        if operation == "search_personal_local_library":
            query = arguments.get("query")
            top_k = arguments.get("top_k", 10)
            if type(query) is not str or type(top_k) is not int or not 1 <= top_k <= 100:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            session = self._personal_local_library_search_session
            executor = self._personal_local_library_search_executor
            if session is None or executor is None:
                return {"status": "UNAVAILABLE", "error_code": "PERSONAL_LOCAL_LIBRARY_SESSION_UNAVAILABLE", "hits": []}
            from .personal_local_search_transport import search_personal_local_library_b22
            try:
                return search_personal_local_library_b22(session, executor, query=query, top_k=top_k)
            except ValueError as exc:
                code = str(exc).partition(":")[0]
                if re.fullmatch(r"[A-Z0-9_]{1,64}", code) is None:
                    code = "PERSONAL_LOCAL_LIBRARY_SEARCH_FAILED"
                return {"status": "ERROR", "error_code": code, "hits": []}
            except Exception:
                return {"status": "ERROR", "error_code": "PERSONAL_LOCAL_LIBRARY_SEARCH_FAILED", "hits": []}
        if operation == "search_actual_pilot_video":
            query = arguments.get("query")
            top_k = arguments.get("top_k", 10)
            if type(query) is not str or type(top_k) is not int or not 1 <= top_k <= 100:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            session = self._actual_pilot_retrieval_session
            if session is None:
                return {"status": "UNAVAILABLE", "error_code": "ACTUAL_PILOT_RETRIEVAL_UNAVAILABLE", "hits": []}
            from .actual_pilot_search_transport import execute_actual_pilot_video_search
            try:
                res = execute_actual_pilot_video_search(session, query=query, top_k=top_k)
            except ValueError as exc:
                code = str(exc).partition(":")[0]
                if re.fullmatch(r"[A-Z0-9_]{1,64}", code) is None:
                    code = "ACTUAL_PILOT_RETRIEVAL_FAILED"
                return {"status": "ERROR", "error_code": code, "hits": []}
            except Exception:
                return {"status": "ERROR", "error_code": "ACTUAL_PILOT_RETRIEVAL_FAILED", "hits": []}
            if isinstance(res, dict) and res.get("status") == "OK":
                snapshot = _actual_pilot_media_accept_snapshot(res)
                if snapshot is not None:
                    res = {**res, "media_accept_snapshot": snapshot}
            return res
        if operation == "search_by_image":
            reference_id = arguments.get("reference_id")
            top_k = arguments.get("top_k", 10)
            if type(reference_id) is not str or type(top_k) is not int or not 1 <= top_k <= 100:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            if self._search_by_image is None:
                return {"status": "UNAVAILABLE", "error_code": "IMAGE_REFERENCE_DISABLED", "hits": []}
            return self._search_by_image(reference_id=reference_id, top_k=top_k)
        if operation == "search_by_video":
            reference_id = arguments.get("reference_id")
            top_k = arguments.get("top_k", 10)
            if type(reference_id) is not str or not reference_id or type(top_k) is not int or not 1 <= top_k <= 100:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            if self._search_by_video is None:
                raise ValueError("BRIDGE_OPERATION_UNSUPPORTED")
            return self._search_by_video(reference_id=reference_id, top_k=top_k)
        if operation == "inspect_visual_evidence":
            cands = arguments.get("candidates")
            include_images = arguments.get("include_images", False)
            preview = arguments.get("request_source_context_preview")
            if (
                type(cands) is not list
                or not (1 <= len(cands) <= 4)
                or any(type(item) is not dict for item in cands)
                or type(include_images) is not bool
                or (preview is not None and type(preview) is not str)
            ):
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            if self._inspect_visual_evidence is None:
                return {"status": "UNAVAILABLE", "error_code": "VISUAL_RAG_UNCONFIGURED"}
            return self._inspect_visual_evidence(
                candidates=cands,
                include_images=include_images,
                request_source_context_preview=preview,
            )
        if operation == "candidate_detail":
            if set(arguments) != _DETAIL_FIELDS:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            return self._detail(arguments["candidate_ref"])
        if operation == "source_playback":
            if set(arguments) != _DETAIL_FIELDS:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            return self._source_playback(arguments["candidate_ref"])
        if operation == "cached_preview":
            if set(arguments) != _CACHED_PREVIEW_FIELDS:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            return self._cached_preview(arguments["candidate_ref"], arguments["preview_kind"])
        if operation == "library":
            return self._desktop(lambda ws: ws.library(**_page_arguments(arguments)))
        if operation == "source_identity_playback":
            if set(arguments) not in ({"occurrence_id"}, {"occurrence_id", "source_revision_id"}):
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            source_revision_id = arguments.get("source_revision_id")
            if source_revision_id is not None and (type(source_revision_id) is not str or not source_revision_id):
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            if getattr(self._context, "manifest", None) is not None:
                return _identity_playback_response(
                    self._context, arguments["occurrence_id"], expected_source_revision_id=source_revision_id,
                )
            if self._personal_workspace is not None or self._library_management is not None:
                return _personal_identity_playback_response(
                    self._library_management,
                    self._personal_workspace,
                    arguments["occurrence_id"],
                    expected_source_revision_id=source_revision_id,
                )
            return _identity_playback_response(
                self._context, arguments["occurrence_id"], expected_source_revision_id=source_revision_id,
            )
        if operation == "cached_preview_identity":
            return _identity_preview_response(self._context, arguments["occurrence_id"], arguments["preview_kind"])
        if operation == "collection_list":
            return self._desktop(lambda ws: ws.collections_page(**_page_arguments(arguments)))
        if operation == "collection_detail":
            return self._desktop(lambda ws: ws.collection_detail(arguments["collection_id"]))
        if operation == "collection_seek_request":
            if (type(arguments["collection_id"]) is not str or not arguments["collection_id"]
                    or type(arguments["selection_id"]) is not str or not arguments["selection_id"]):
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            return self._desktop(lambda ws: ws.collection_seek_request(
                arguments["collection_id"], arguments["selection_id"]))
        if operation == "collection_create":
            return self._desktop(lambda ws: {"status": "OK", "collection": ws.collections.create(arguments["title"]).__dict__})
        if operation == "collection_rename":
            return self._desktop(lambda ws: {"status": "OK", "collection": ws.collections.rename(arguments["collection_id"], arguments["title"]).__dict__})
        if operation == "collection_add_candidate":
            return self._desktop(lambda ws: ws.add_candidate(arguments["collection_id"], arguments["candidate_ref"]))
        if operation == "collection_add_window":
            if self._personal_workspace is not None:
                return self._desktop(lambda ws: ws.add_window_reference(
                    arguments["collection_id"], arguments["hit"]))
            return self._desktop(lambda ws: ws.add_window_reference(
                arguments["collection_id"], self._accepted_media_hits.resolve_window_reference(arguments["hit"])))
        if operation == "collection_list_references":
            return self._desktop(lambda ws: ws.list_window_references(
                arguments["collection_id"], limit=arguments.get("limit", 50),
                offset=arguments.get("offset", 0)))
        if operation == "collection_remove_window":
            return self._desktop(lambda ws: ws.remove_window_reference(
                arguments["collection_id"], arguments["selection_id"]))
        if operation == "collection_remove_selection":
            return self._desktop(lambda ws: _remove_selection(ws, arguments))
        if operation == "index_manager":
            result = self._desktop(lambda ws: ws.index_manager())
            if result.get("status") == "OK":
                result["process_identity"] = dict(self._process_identity)
                result["capabilities"] = {
                    "dense": True,
                    "hybrid": self._search_hybrid is not None,
                    "video": self._search_video is not None,
                }
            return result
        if operation == "index_manager_reconcile":
            return self._desktop(lambda ws: ws.reconcile_index())
        if set(arguments) - _SIMILARITY_FIELDS or not {"candidate_ref", "mode"} <= set(arguments):
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        return self._similarity(
            arguments["candidate_ref"], arguments["mode"], arguments.get("top_k", 5)
        )

    def _desktop(self, operation: Any) -> dict[str, Any]:
        if self._workspace is None:
            return {"status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE"}
        try:
            return operation(self._workspace)
        except ValueError as exc:
            code = str(exc).partition(":")[0]
            if re.fullmatch(r"[A-Z0-9_]{1,64}", code) is None:
                code = "BRIDGE_REQUEST_INVALID"
            return {"status": "ERROR", "error_code": code}
        except Exception:
            return {"status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE"}

    def _media_status(self) -> dict[str, Any]:
        if self._personal_preview_service is not None and self._personal_workspace is not None:
            result = self._desktop(lambda ws: ws.media_catalog_summary())
            if "declared_count" not in result:
                return result
            return {
                "status": "OK", **result,
                "operation_eligibility": {
                    "media_status": "AVAILABLE", "media_catalog": "AVAILABLE",
                    "media_manifest": "CONDITIONAL", "media_image": "CONDITIONAL",
                    "media_prepare": "UNAVAILABLE",
                },
            }
        service = self._media_presentation
        if service is None:
            return {"status": "UNAVAILABLE", "error_code": "MEDIA_PRESENTATION_UNCONFIGURED"}
        if self._workspace is None:
            return {"status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE"}

        from .media_presentation import _validate_authority

        try:
            _validate_authority(service.authority, purpose="SUMMARY")
        except ValueError as exc:
            code = str(exc).partition(":")[0]
            if re.fullmatch(r"[A-Z0-9_]{1,64}", code) is None:
                code = "BRIDGE_REQUEST_INVALID"
            return {"status": "ERROR", "error_code": code}
        try:
            summary = self._workspace.media_catalog_summary()
        except Exception:
            return {"status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE"}
        try:
            _validate_authority(service.authority, purpose="SUMMARY")
        except ValueError as exc:
            code = str(exc).partition(":")[0]
            if re.fullmatch(r"[A-Z0-9_]{1,64}", code) is None:
                code = "BRIDGE_REQUEST_INVALID"
            return {"status": "ERROR", "error_code": code}

        return {
            "status": "OK",
            **summary,
            "operation_eligibility": {
                "media_status": "AVAILABLE",
                "media_catalog": "AVAILABLE",
                "media_manifest": "CONDITIONAL",
                "media_image": "CONDITIONAL",
                "media_prepare": "UNAVAILABLE",
            },
        }

    def _media_dispatch(self, operation: str, arguments: dict[str, Any]) -> dict[str, Any]:
        try:
            from .media_presentation_contracts import HitKey, MediaScope
            if operation == "media_accept_snapshot":
                accepted = self._accepted_media_hits.acknowledge(
                    arguments["query_id"], arguments["query_sha256"], arguments["snapshot_sha256"],
                    arguments["compatibility_sha256"])
                return {"status": "OK", **accepted}
            if self._media_presentation is None:
                return {"status": "UNAVAILABLE", "error_code": "MEDIA_PRESENTATION_UNCONFIGURED"}
            scope = MediaScope.from_dict(arguments["scope"])
            if (self._personal_preview_service is not None
                    and self._media_presentation is self._personal_preview_service):
                if operation == "media_manifest":
                    return self._personal_preview_service.personal_manifest(
                        scope,
                        limit=arguments.get("limit", 8),
                        offset=arguments.get("offset", 0),
                    )
                if operation == "media_image":
                    derivative_id = arguments["derivative_id"]
                    if type(derivative_id) is not str or not derivative_id:
                        raise ValueError("MEDIA_DERIVATIVE_ID_INVALID")
                    return self._personal_preview_service.personal_image(scope, derivative_id)
                raise ValueError("MEDIA_OPERATION_UNSUPPORTED")
            if scope.kind == "WINDOW" and not self._accepted_media_hits.resolve_hit(scope.hit):
                raise ValueError("MEDIA_HIT_UNACKNOWLEDGED")
            if operation == "media_manifest":
                return {"status": "OK", **self._media_presentation.manifest(
                    scope, arguments.get("limit", 8), arguments.get("offset", 0))}
            if operation == "media_image":
                derivative_id = arguments["derivative_id"]
                if type(derivative_id) is not str or not derivative_id:
                    raise ValueError("MEDIA_DERIVATIVE_ID_INVALID")
                offset, matches, commitment = 0, [], None
                while True:
                    page = self._media_presentation.manifest(scope, 8, offset)
                    if commitment is not None and commitment != page["manifest_commitment_sha256"]:
                        raise ValueError("MEDIA_MANIFEST_CHANGED")
                    commitment = page["manifest_commitment_sha256"]
                    matches.extend(row for row in page["samples"] if row["derivative_id"] == derivative_id)
                    if page["next_offset"] is None:
                        break
                    offset = page["next_offset"]
                if len(matches) != 1 or matches[0]["media_state"] != "READY":
                    raise ValueError("MEDIA_RENDITION_UNAVAILABLE")
                match = matches[0]
                delivered = self._media_presentation.image(scope, match["sample_id"], match["profile"], commitment)
                raw = delivered["image_bytes"]
                if type(raw) is not bytes or len(raw) > 40 * 1024:
                    raise ValueError("MEDIA_IMAGE_TOO_LARGE")
                return {"status": "OK", "scope": scope.to_dict(), "sample": match,
                        "manifest_commitment_sha256": commitment,
                        "image_bytes_base64": base64.b64encode(raw).decode("ascii"),
                        "image_byte_length": len(raw)}
            raise ValueError("MEDIA_OPERATION_UNSUPPORTED")
        except (ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, KeyError):
                raw = exc.args[0] if exc.args and isinstance(exc.args[0], str) else ""
            else:
                raw = str(exc)
            code = raw.partition(":")[0]
            if re.fullmatch(r"[A-Z0-9_]{1,64}", code) is None:
                code = "BRIDGE_REQUEST_INVALID"
            return {"status": "ERROR", "error_code": code}

    @staticmethod
    def _error(request_id: str | None, code: str) -> dict[str, Any]:
        return {"protocol_version": PROTOCOL_VERSION, "request_id": request_id,
                "status": "ERROR", "error_code": code}

    @staticmethod
    def _encode(response: dict[str, Any], *, max_bytes: int = MAX_LINE_BYTES) -> bytes:
        try:
            encoded = json.dumps(response, ensure_ascii=False, allow_nan=False,
                                 separators=(",", ":")).encode("utf-8")
        except (TypeError, ValueError):
            encoded = json.dumps(BridgeServer._error(response.get("request_id"), "BRIDGE_INTERNAL_ERROR"),
                                 separators=(",", ":")).encode("utf-8")
        if len(encoded) + 1 > max_bytes:
            code = "VISUAL_RAG_BUDGET_EXCEEDED" if max_bytes != MAX_LINE_BYTES else "BRIDGE_RESPONSE_TOO_LARGE"
            encoded = json.dumps(BridgeServer._error(response.get("request_id"), code),
                                 separators=(",", ":")).encode("utf-8")
        return encoded + b"\n"


def _actual_pilot_media_accept_snapshot(result: dict[str, Any]) -> dict[str, str] | None:
    """Derive the canonical 4-field media_accept_snapshot envelope for an actual-pilot result."""
    if result.get("status") != "OK" or result.get("runtime_mode") != "REAL_EG2":
        return None
    receipt = result.get("authority_receipt")
    if type(receipt) is not dict:
        return None
    query_id = receipt.get("authority_id")
    query_sha = receipt.get("query_sha256")
    snapshot_sha = receipt.get("admission_receipt_sha256")
    compatibility_sha = result.get("profile_fingerprint")
    if (type(query_id) is not str or not query_id
            or any(type(item) is not str or len(item) != 64
                   or any(ch not in "0123456789abcdef" for ch in item)
                   for item in (query_sha, snapshot_sha, compatibility_sha))):
        return None
    return {
        "query_id": query_id,
        "query_sha256": query_sha,
        "snapshot_sha256": snapshot_sha,
        "compatibility_sha256": compatibility_sha,
    }


class MediaAcceptedHitRegistry:
    """One staged and one acknowledged aggregate result, with exact media identities."""
    def __init__(self) -> None:
        self._acknowledged: dict[tuple[str, str], dict[str, Any]] = {}
        self._staged: dict[tuple[str, str], dict[str, Any]] = {}

    def stage_response(self, response: dict[str, Any], encoded: bytes, *, query: object) -> None:
        try:
            if (type(encoded) is not bytes or len(encoded) > MAX_LINE_BYTES or not encoded.endswith(b"\n")
                    or type(query) is not str or type(response) is not dict
                    or response.get("status") != "OK"):
                return
            if json.loads(encoded[:-1].decode("utf-8")) != response:
                return
            if (set(response) != {"protocol_version", "request_id", "status", "result"}
                    or response["protocol_version"] != PROTOCOL_VERSION
                    or type(response["request_id"]) is not str or not response["request_id"]):
                return
            result = response.get("result")
            if (type(result) is not dict or set(result) != {
                    "query_id", "snapshot_sha256", "query_sha256", "compatibility_sha256", "hits"}):
                return
            query_id, query_sha, snapshot, compatibility = (
                result.get("query_id"), result.get("query_sha256"), result.get("snapshot_sha256"),
                result.get("compatibility_sha256"))
            hits = result.get("hits")
            if (type(query_id) is not str or not query_id or any(type(item) is not str or
                    len(item) != 64 or any(ch not in "0123456789abcdef" for ch in item)
                    for item in (query_sha, snapshot, compatibility)) or type(hits) is not list or len(hits) > 100):
                return
            if hashlib.sha256(query.encode("utf-8")).hexdigest() != query_sha:
                return
            from .media_presentation_contracts import HitKey
            staged_hits: dict[str, dict[str, Any]] = {}
            for hit in hits:
                if type(hit) is not dict:
                    return
                expected_fields = (HitKey.FIELDS - {"query_id", "query_sha256", "snapshot_sha256",
                    "compatibility_sha256"}) | {"rank", "score", "processor_receipt", "policy",
                    "evidence_class", "binding_eligible"}
                if set(hit) != expected_fields:
                    return
                envelope = {"query_id": query_id, "query_sha256": query_sha,
                            "snapshot_sha256": snapshot, "compatibility_sha256": compatibility}
                if any(name not in hit for name in HitKey.FIELDS - envelope.keys()):
                    return
                identity = HitKey.from_dict({**envelope, **{
                    name: hit[name] for name in HitKey.FIELDS - envelope.keys()
                }})
                canonical_identity = json.dumps(identity.to_dict(), sort_keys=True, separators=(",", ":"))
                if canonical_identity in staged_hits:
                    return
                if (type(hit.get("rank")) is not int or hit["rank"] < 1
                        or type(hit.get("score")) not in (int, float)
                        or not math.isfinite(hit["score"])
                        or type(hit.get("processor_receipt")) is not dict
                        or type(hit.get("policy")) is not dict
                        or type(hit.get("evidence_class")) is not str
                        or type(hit.get("binding_eligible")) is not bool):
                    return
                staged_hits[canonical_identity] = {"identity": identity.to_dict(), "provenance": dict(hit)}
            key = (query_id, query_sha)
            self._staged = {key: {"query_id": query_id, "query_sha256": query_sha,
                "snapshot_sha256": snapshot, "compatibility_sha256": compatibility,
                "query": query, "status": response["status"], "hits": staged_hits}}
        except (ValueError, TypeError, KeyError):
            return

    def stage_actual_pilot_response(self, response: dict[str, Any], encoded: bytes, *, query: object) -> None:
        try:
            if (type(encoded) is not bytes or len(encoded) > MAX_LINE_BYTES or not encoded.endswith(b"\n")
                    or type(query) is not str or type(response) is not dict
                    or response.get("status") != "OK"):
                return
            if json.loads(encoded[:-1].decode("utf-8")) != response:
                return
            if (set(response) != {"protocol_version", "request_id", "status", "result"}
                    or response["protocol_version"] != PROTOCOL_VERSION
                    or type(response["request_id"]) is not str or not response["request_id"]):
                return
            result = response.get("result")
            if (type(result) is not dict or result.get("status") != "OK"
                    or result.get("runtime_mode") != "REAL_EG2"):
                return
            receipt = result.get("authority_receipt")
            if type(receipt) is not dict:
                return
            query_id = receipt.get("authority_id")
            query_sha = receipt.get("query_sha256")
            snapshot = receipt.get("admission_receipt_sha256")
            compatibility = result.get("profile_fingerprint")
            generation_id = result.get("generation_id")
            revision_id = result.get("revision_id")
            hits = result.get("hits")
            if (any(type(item) is not str or not item for item in (query_id, generation_id, revision_id))
                    or any(type(item) is not str or len(item) != 64
                           or any(ch not in "0123456789abcdef" for ch in item)
                           for item in (query_sha, snapshot, compatibility))
                    or type(hits) is not list or len(hits) > 100):
                return
            if hashlib.sha256(query.encode("utf-8")).hexdigest() != query_sha:
                return
            from .media_presentation_contracts import HitKey
            staged_hits: dict[str, dict[str, Any]] = {}
            for hit in hits:
                if type(hit) is not dict:
                    return
                if (type(hit.get("rank")) is not int or hit["rank"] < 1
                        or type(hit.get("score")) not in (int, float)
                        or not math.isfinite(hit["score"])
                        or type(hit.get("evidence_class")) is not str
                        or not hit["evidence_class"]):
                    return
                bindings = hit.get("occurrence_bindings")
                if type(bindings) is not list:
                    return
                for binding in bindings:
                    if type(binding) is not dict:
                        return
                    occ_id = binding.get("occurrence_id")
                    src_rev_id = binding.get("source_revision_id")
                    auth_ref = binding.get("authorization_ref")
                    temp_sha = binding.get("temporal_binding_sha256")
                    if (any(type(item) is not str or not item for item in (occ_id, src_rev_id, auth_ref))
                            or type(temp_sha) is not str or len(temp_sha) != 64
                            or any(ch not in "0123456789abcdef" for ch in temp_sha)):
                        return
                    identity = HitKey.from_dict({
                        "query_id": query_id,
                        "query_sha256": query_sha,
                        "snapshot_sha256": snapshot,
                        "compatibility_sha256": compatibility,
                        "generation_id": generation_id,
                        "revision_id": revision_id,
                        "row_id": 0,
                        "expected_ordinal": 0,
                        "window_fingerprint": hit["window_fingerprint"],
                        "occurrence_id": occ_id,
                        "source_revision_id": src_rev_id,
                        "source_sha256": hit["source_sha256"],
                        "stream_index": hit["stream_index"],
                        "start_pts": hit["start_pts"],
                        "end_pts_exclusive": hit["end_pts_exclusive"],
                        "timebase_num": hit["timebase_num"],
                        "timebase_den": hit["timebase_den"],
                    })
                    canonical_identity = json.dumps(identity.to_dict(), sort_keys=True, separators=(",", ":"))
                    if canonical_identity in staged_hits:
                        return
                    staged_hits[canonical_identity] = {"identity": identity.to_dict(), "provenance": dict(hit)}
            key = (query_id, query_sha)
            self._staged = {key: {"query_id": query_id, "query_sha256": query_sha,
                "snapshot_sha256": snapshot, "compatibility_sha256": compatibility,
                "query": query, "status": response["status"], "hits": staged_hits}}
        except (ValueError, TypeError, KeyError):
            return

    def acknowledge(self, query_id: object, query_sha: object, snapshot: object,
                    compatibility: object) -> dict[str, Any]:
        if (type(query_id) is not str or not query_id or any(type(item) is not str or len(item) != 64 or
                any(ch not in "0123456789abcdef" for ch in item)
                for item in (query_sha, snapshot, compatibility))):
            raise ValueError("MEDIA_ACK_INVALID")
        key = (query_id, query_sha)
        staged = self._staged.get(key)
        if (staged is None or staged["snapshot_sha256"] != snapshot
                or staged["compatibility_sha256"] != compatibility):
            raise ValueError("MEDIA_ACK_NOT_STAGED")
        self._acknowledged = {key: staged}
        self._staged = {}
        return {"query_id": query_id, "accepted_hit_count": len(staged["hits"])}

    def resolve_hit(self, identity: object) -> bool:
        try:
            value = identity.to_dict()
            key = (value["query_id"], value["query_sha256"])
            canonical_identity = json.dumps(value, sort_keys=True, separators=(",", ":"))
            record = self._acknowledged.get(key)
            hit = record["hits"].get(canonical_identity) if record is not None else None
            return hit is not None and hit["identity"] == value
        except (AttributeError, KeyError, TypeError):
            return False

    def resolve_window_reference(self, identity: object) -> object:
        """Project an exact current acknowledged hit into a typed storage candidate."""
        from .collections import WindowReferenceCandidate
        from .media_presentation_contracts import HitKey

        try:
            hit_key = identity if type(identity) is HitKey else HitKey.from_dict(identity)
            value = hit_key.to_dict()
            key = (value["query_id"], value["query_sha256"])
            canonical_identity = json.dumps(value, sort_keys=True, separators=(",", ":"))
            record = self._acknowledged.get(key)
            hit = record["hits"].get(canonical_identity) if record is not None else None
            if hit is None or hit["identity"] != value:
                raise ValueError("COLLECTION_WINDOW_HIT_UNACKNOWLEDGED")
            provenance = hit["provenance"]
            return WindowReferenceCandidate(
                hit_key, record["query"], provenance["rank"], provenance["score"],
                provenance["evidence_class"],
            )
        except (ValueError, TypeError, KeyError, AttributeError):
            raise ValueError("COLLECTION_WINDOW_HIT_UNACKNOWLEDGED") from None

    def verify(self, candidate: object) -> object:
        """Verify retention against the exact current acknowledged B22 hit."""
        from .collections import VerifiedWindowReference, WindowReferenceCandidate

        if type(candidate) is not WindowReferenceCandidate:
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
        accepted = self.resolve_window_reference(candidate.hit_key)
        if candidate != accepted:
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
        return VerifiedWindowReference(
            accepted.hit_key, accepted.original_query, accepted.original_rank,
            accepted.score, accepted.evidence_class,
        )


def _startup_config_fingerprint(context: object, collections_path: str | None,
                                recovery_startup: dict[str, Any] | None,
                                video_config: dict[str, Any] | None = None) -> str:
    """Fingerprint effective startup bindings without including ephemeral run identity."""
    semantic_space = getattr(context, "semantic_space", None)
    if is_dataclass(semantic_space):
        semantic_space = asdict(semantic_space)
    index_root = getattr(context, "index_root", None)
    manifest = getattr(context, "manifest", None)
    preview_cache_root = getattr(context, "preview_cache_root", None)
    runtime = getattr(context, "runtime", None)
    source_manifest_paths = getattr(context, "source_manifest_paths", ())
    allowed_inventory_root = getattr(context, "allowed_inventory_root", None)
    recovery_manifest = (getattr(recovery_startup.get("previous_manifest"), "manifest_digest", None)
                         if recovery_startup is not None else None)
    payload = {
        "index_root": str(Path(index_root).resolve()) if index_root is not None else None,
        "manifest_digest": getattr(manifest, "manifest_digest", None),
        "semantic_space": semantic_space if isinstance(semantic_space, dict) else {
            "type": f"{type(semantic_space).__module__}.{type(semantic_space).__qualname__}"
        },
        "collections_path": collections_path,
        "preview_cache_root": (str(Path(preview_cache_root).resolve())
                                if preview_cache_root is not None else None),
        "source_manifest_paths": sorted(str(Path(path).resolve()) for path in source_manifest_paths),
        "allowed_inventory_root": (str(Path(allowed_inventory_root).resolve())
                                    if allowed_inventory_root is not None else None),
        "expected_attestation_sha256": getattr(context, "expected_attestation_sha256", None),
        "allow_verified_multi_occurrence_attribution": bool(
            getattr(context, "allow_verified_multi_occurrence_attribution", False)
        ),
        "source_playback_egress_manifest_digest": getattr(
            context, "source_playback_egress_manifest_digest", None
        ),
        "recovery_enabled": recovery_startup is not None,
        "recovery_journal_path": (str(Path(recovery_startup["journal_path"]).resolve())
                                  if recovery_startup is not None else None),
        "recovery_previous_manifest_digest": recovery_manifest,
        "runtime_type": f"{type(getattr(context, 'runtime', None)).__module__}.{type(getattr(context, 'runtime', None)).__qualname__}",
        "runtime_identity": getattr(runtime, "runtime_identity", None),
        "runtime_fake": getattr(runtime, "fake", None),
        "engine_type": f"{type(getattr(context, 'engine', None)).__module__}.{type(getattr(context, 'engine', None)).__qualname__}",
        "expected_point_snapshot_sha256": getattr(context, "expected_point_snapshot_sha256", None),
        "derived_storage_root": (
            str(Path(getattr(context, "derived_storage_root")).resolve())
            if getattr(context, "derived_storage_root", None) is not None
            else None
        ),
        "point_sidecar_path": (
            str(Path(getattr(context, "point_sidecar_path")).resolve())
            if getattr(context, "point_sidecar_path", None) is not None
            else None
        ),
        "video_config": (
            {
                "index_root": str(Path(video_config["index_root"]).resolve()),
                "generation_id": video_config.get("generation_id"),
                "revision_id": video_config.get("revision_id"),
                "admission_receipt_sha256": video_config.get("admission_receipt_sha256"),
                "runtime_type": (
                    f"{type(video_config.get('runtime')).__module__}.{type(video_config.get('runtime')).__qualname__}"
                    if video_config.get("runtime") is not None
                    else None
                ),
                "runtime_identity": getattr(video_config.get("runtime"), "runtime_identity", None),
                "runtime_fake": getattr(video_config.get("runtime"), "fake", None),
                "profile_id": (
                    getattr(getattr(video_config.get("runtime"), "profile", None), "profile_id", None)
                    or getattr(video_config.get("runtime"), "profile_id", None)
                    or getattr(getattr(video_config.get("runtime"), "video_space", None), "profile_id", None)
                ),
                "profile_fingerprint": getattr(
                    getattr(video_config.get("runtime"), "profile", None),
                    "profile_fingerprint",
                    None,
                ),
                "video_space_id": getattr(
                    getattr(video_config.get("runtime"), "video_space", None),
                    "video_space_id",
                    None,
                ),
            }
            if video_config is not None
            else None
        ),
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _source_playback_response(resolver: Any, context: object, candidate_ref: str) -> dict[str, Any]:
    try:
        path = resolver(context, candidate_ref)
        return {"status": "OK", "availability": "AVAILABLE", "source_verification_state": "VERIFIED_AT_ADMISSION",
                "playback_identity_continuity": "NOT_ESTABLISHED", "error_code": None,
                "source_locator": str(path)}
    except ValueError as exc:
        code = str(exc).partition(":")[0]
        if code not in {"DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED",
                        "DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION",
                        "SOURCE_PLAYBACK_UNAVAILABLE"}:
            code = "SOURCE_PLAYBACK_UNAVAILABLE"
        return {"status": "ERROR" if code.startswith("DISCOVERY_") else "UNAVAILABLE",
                "availability": "UNAVAILABLE", "source_verification_state": "UNAVAILABLE",
                "playback_identity_continuity": "NOT_ESTABLISHED", "error_code": code,
                "source_locator": None}
    except Exception:
        return {"status": "UNAVAILABLE", "availability": "UNAVAILABLE",
                "source_verification_state": "UNAVAILABLE",
                "playback_identity_continuity": "NOT_ESTABLISHED",
                "error_code": "SOURCE_PLAYBACK_UNAVAILABLE", "source_locator": None}


def _cached_preview_response(resolver: Any, context: object, candidate_ref: str,
                             preview_kind: str) -> dict[str, Any]:
    try:
        metadata, artifact = resolver(context, candidate_ref, preview_kind)
        encoded = base64.b64encode(artifact).decode("ascii")
        return {"status": "OK", "availability": "AVAILABLE", **metadata,
                "preview_bytes_base64": encoded, "error_code": None}
    except Exception:
        return {"status": "UNAVAILABLE", "availability": "UNAVAILABLE",
                "preview_bytes_base64": None, "preview_kind": preview_kind,
                "error_code": "CACHED_PREVIEW_UNAVAILABLE"}


def _page_arguments(arguments: dict[str, Any]) -> dict[str, int]:
    limit, offset = arguments.get("limit", 50), arguments.get("offset", 0)
    if type(limit) is not int or type(offset) is not int:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return {"limit": limit, "offset": offset}


def _remove_selection(workspace: object, arguments: dict[str, Any]) -> dict[str, Any]:
    workspace.collections.remove_selection(arguments["collection_id"], arguments["selection_id"])
    return {"status": "OK"}


def _identity_playback_response(
    context: object, occurrence_id: str, *, expected_source_revision_id: str | None = None,
) -> dict[str, Any]:
    try:
        from .discovery_service import resolve_source_identity_playback
        path = resolve_source_identity_playback(context, occurrence_id)
        manifest = getattr(context, "manifest", None)
        entries = getattr(manifest, "entries", ())
        matches = tuple(
            entry for entry in entries
            if entry.occurrence_id == occurrence_id
            and entry.occurrence_identity_state == "VERIFIED"
            and entry.custody_state == "PRESERVED"
        )
        if (len(matches) != 1 or (expected_source_revision_id is not None
                                  and matches[0].revision_id != expected_source_revision_id)):
            raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
        return {"status": "OK", "availability": "AVAILABLE", "source_locator": str(path),
                "occurrence_id": occurrence_id, "occurrence_identity_state": "VERIFIED",
                "custody_state": "PRESERVED", "source_revision_id": matches[0].revision_id,
                "playback_identity_continuity": "NOT_ESTABLISHED"}
    except Exception:
        return {"status": "UNAVAILABLE", "availability": "UNAVAILABLE", "source_locator": None,
                "playback_identity_continuity": "NOT_ESTABLISHED", "error_code": "SOURCE_PLAYBACK_UNAVAILABLE"}


def _personal_identity_playback_response(
    library_management: object | None,
    personal_workspace: object | None,
    occurrence_id: str,
    *,
    expected_source_revision_id: str | None = None,
) -> dict[str, Any]:
    unavailable = {
        "status": "UNAVAILABLE",
        "availability": "UNAVAILABLE",
        "source_locator": None,
        "playback_identity_continuity": "NOT_ESTABLISHED",
        "error_code": "SOURCE_PLAYBACK_UNAVAILABLE",
    }
    try:
        from .personal_delivery import _is_synthetic_identity, resolve_playback
        from .personal_library_inventory import InventoryRoot
        from .personal_library_publication import completed_generation_with_inventory
        from .personal_production import validate_identity

        service = library_management or getattr(personal_workspace, "_service", None)
        if service is None or type(occurrence_id) is not str or not occurrence_id:
            return unavailable
        allowed = getattr(service, "allowed", None)
        matches = []
        for item in service.registry.libraries():
            if allowed is not None and Path(item.root_path) != allowed:
                continue
            try:
                _manifest, identity, snapshot = completed_generation_with_inventory(
                    service.index, item.library_id, service.jobs
                )
            except FileNotFoundError:
                continue
            if not _is_synthetic_identity(identity):
                validate_identity(identity)
            for entry in snapshot.entries:
                if entry.occurrence_id != occurrence_id:
                    continue
                if expected_source_revision_id is not None and entry.source_revision_id != expected_source_revision_id:
                    continue
                matched_window = None
                for window in identity.expected_coverage:
                    if any(
                        b["occurrence_id"] == entry.occurrence_id
                        and b["source_revision_id"] == entry.source_revision_id
                        for b in window["occurrence_bindings"]
                    ):
                        matched_window = window
                        break
                if matched_window is not None:
                    matches.append((item, entry, matched_window))
        if len(matches) != 1:
            return unavailable
        item, entry, window = matches[0]
        if not service.restore(item):
            return unavailable
        root = InventoryRoot.create(Path(item.root_path), item.library_id)
        if root.path not in service._roots or not os.path.samestat(root._selected, service._roots[root.path]):
            return unavailable
        enriched = dict(window)
        if enriched.get("relative_path") and enriched["relative_path"] != entry.relative_path:
            return unavailable
        enriched["relative_path"] = entry.relative_path
        if enriched.get("source_sha256") and enriched["source_sha256"] != entry.sha256:
            return unavailable
        enriched["source_sha256"] = entry.sha256
        stage_dir = service.state / "stage"
        stage_dir.mkdir(exist_ok=True, mode=0o700)
        playback = resolve_playback(
            root,
            entry.occurrence_id,
            entry.source_revision_id,
            enriched,
            stage=stage_dir,
        )
        return {
            "status": "OK",
            "availability": "AVAILABLE",
            "source_locator": playback["source_path"],
            "source_path": playback["source_path"],
            "source_pts": playback["source_pts"],
            "stream_start_pts": playback["stream_start_pts"],
            "relative_pts": playback["relative_pts"],
            "stream_index": int(window["stream_index"]),
            "timebase_num": playback["timebase_num"],
            "timebase_den": playback["timebase_den"],
            "occurrence_id": entry.occurrence_id,
            "occurrence_identity_state": "VERIFIED",
            "custody_state": "PRESERVED",
            "source_revision_id": entry.source_revision_id,
            "playback_identity_continuity": "NOT_ESTABLISHED",
            "error_code": None,
        }
    except Exception:
        return unavailable


def _identity_preview_response(context: object, occurrence_id: str, preview_kind: str) -> dict[str, Any]:
    try:
        from .discovery_service import resolve_source_identity_cached_preview
        metadata, artifact = resolve_source_identity_cached_preview(context, occurrence_id, preview_kind)
        return {"status": "OK", "availability": "AVAILABLE", **metadata,
                "preview_bytes_base64": base64.b64encode(artifact).decode("ascii"), "error_code": None}
    except Exception:
        return {"status": "UNAVAILABLE", "availability": "UNAVAILABLE", "preview_kind": preview_kind,
                "preview_bytes_base64": None, "error_code": "CACHED_PREVIEW_UNAVAILABLE"}



def run_stdio(server: BridgeServer, *, stdin: BinaryIO | None = None,
              stdout: BinaryIO | None = None) -> None:
    """Serve bounded newline-terminated requests without writing diagnostics to stdout."""
    source, sink = stdin or sys.stdin.buffer, stdout or sys.stdout.buffer
    while True:
        line = source.readline(MAX_LINE_BYTES + 1)
        if not line:
            return
        if not line.endswith(b"\n"):
            overlong = len(line) > MAX_LINE_BYTES
            if overlong:
                while line and not line.endswith(b"\n"):
                    line = source.readline(MAX_LINE_BYTES + 1)
            response = server._error(None, "BRIDGE_REQUEST_TOO_LARGE" if overlong
                                     else "BRIDGE_REQUEST_INVALID")
            sink.write(server._encode(response))
            sink.flush()
            if not line:
                return
            continue
        if len(line) > MAX_LINE_BYTES:
            sink.write(server._encode(server._error(None, "BRIDGE_REQUEST_TOO_LARGE")))
            sink.flush()
            continue
        request = line[:-1]
        if request.endswith(b"\r"):
            request = request[:-1]
        sink.write(server.handle_line(request))
        sink.flush()


def _validate_product_collection_store(path: str | Path, index_root: Path) -> Path:
    from .cli import _validate_cli_input_file_nofollow

    value = os.fspath(path)
    store = Path(value)
    if not store.is_absolute() or ".." in store.parts or "\x00" in value:
        raise ValueError("COLLECTION_STORE_PATH_INVALID")
    root = index_root.resolve(strict=True)
    parent = store.parent.resolve(strict=True)
    if parent != root and root not in parent.parents:
        raise ValueError("COLLECTION_STORE_OUTSIDE_INDEX_ROOT")
    _validate_cli_input_file_nofollow(store, "COLLECTION_STORE")
    return store


def _load_media_presentation_startup(config_path: str | Path | None,
                                     expected_sha256: str | None,
                                     authority: object | None) -> object | None:
    """Load the optional paired config only against independently issued authority."""
    if config_path is None and expected_sha256 is None:
        return None
    if config_path is None or expected_sha256 is None:
        raise ValueError("MEDIA_CONFIG_FLAGS_INCOMPLETE")
    if authority is None:
        raise ValueError("MEDIA_AUTHORITY_UNVERIFIED")
    from .cli import _validate_cli_input_file_nofollow
    from .source_adapter import _read_regular_file_bytes
    _validate_cli_input_file_nofollow(Path(config_path), "MEDIA_PRESENTATION_CONFIG")
    raw = _read_regular_file_bytes(Path(config_path), code_prefix="MEDIA_PRESENTATION_CONFIG")
    from .media_presentation import load_media_presentation
    return load_media_presentation(raw, expected_sha256=expected_sha256, authority=authority)


def _build_server(
    args: argparse.Namespace,
    *,
    media_presentation_authority: object | None = None,
    actual_pilot_retrieval_session: object | None = None,
) -> BridgeServer:
    """Construct an explicitly synthetic bridge without loading any model."""
    from .cli import (
        _product_runtime,
        _validate_cli_dir_nofollow,
        _validate_cli_input_file_nofollow,
    )
    from .trusted_discovery_context import (
        build_trusted_discovery_context,
        load_trusted_video_config,
        resolve_process_local_real_eg2_bundle,
        validate_real_eg2_startup_flags,
    )
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .source_adapter import _read_regular_file_bytes, load_multi_source_manifest
    if not getattr(args, "collections_db", None):
        raise ValueError("COLLECTION_STORE_REQUIRED")
    manifest_path = Path(args.manifest)
    index_root = Path(args.index_root)
    collection_path = _validate_product_collection_store(args.collections_db, index_root)
    profile_path = Path(args.model_profile_json) if args.model_profile_json else None
    _validate_cli_input_file_nofollow(manifest_path, "MANIFEST")
    _validate_cli_dir_nofollow(index_root, "INDEX_ROOT")
    if profile_path is not None:
        _validate_cli_input_file_nofollow(profile_path, "MODEL_PROFILE")
    source_paths = tuple(Path(path) for path in args.source_manifest_json)
    for path in source_paths:
        _validate_cli_input_file_nofollow(path, "SOURCE_MANIFEST")
    if args.allowed_inventory_root:
        _validate_cli_dir_nofollow(Path(args.allowed_inventory_root), "INVENTORY_ROOT")
    policy_resolver = None
    policy_egress_digest = None
    if args.source_playback_policy:
        policy_path = Path(args.source_playback_policy)
        if policy_path.exists() or policy_path.is_symlink():
            _validate_cli_input_file_nofollow(policy_path, "SOURCE_PLAYBACK_POLICY")
            policy_document = json.loads(
                _read_regular_file_bytes(policy_path, code_prefix="SOURCE_PLAYBACK_POLICY").decode("utf-8"),
                object_pairs_hook=_unique_object,
            )
            if (type(policy_document) is not dict
                    or set(policy_document) != {"expected_egress_manifest_digest", "decisions"}
                    or type(policy_document["expected_egress_manifest_digest"]) is not str
                    or type(policy_document["decisions"]) is not list):
                raise ValueError("SOURCE_PLAYBACK_POLICY_INVALID")
            policy_egress_digest = policy_document["expected_egress_manifest_digest"]

            def resolve_playback_policy(revision_id: str):
                from .source_playback_policy import SourcePlaybackAuthorization
                from .source_adapter import _read_regular_file_bytes
                raw = json.loads(
                    _read_regular_file_bytes(policy_path, code_prefix="SOURCE_PLAYBACK_POLICY").decode("utf-8"),
                    object_pairs_hook=_unique_object,
                )
                if type(raw) is not dict or type(raw.get("decisions")) is not list:
                    return None
                matches = [row for row in raw["decisions"]
                           if type(row) is dict and type(row.get("revision_scope")) is list
                           and revision_id in row["revision_scope"]]
                if len(matches) != 1:
                    return None
                row = dict(matches[0])
                row["revision_scope"] = tuple(row.get("revision_scope", ()))
                row["allowed_artifact_types"] = tuple(row.get("allowed_artifact_types", ()))
                try:
                    return SourcePlaybackAuthorization(**row)
                except (TypeError, ValueError):
                    return None

            policy_resolver = resolve_playback_policy
    from .actual_pilot_search_transport import (
        open_actual_pilot_retrieval_from_transport_args,
        validate_actual_pilot_retrieval_ambiguity,
    )
    actual_pilot_selected = validate_actual_pilot_retrieval_ambiguity(args)
    local_v2_selected = bool(getattr(args, "local_v2_selected", False))
    if local_v2_selected and any(getattr(args, name, None) is not None for name in (
        "real_eg2_model_root", "real_eg2_receipt_json", "expected_real_eg2_receipt_sha256",
    )):
        raise ValueError("LOCAL_V2_AND_LEGACY_REAL_EG2_ARE_AMBIGUOUS")
    real_eg2_cfg = validate_real_eg2_startup_flags(
        model_root=getattr(args, "real_eg2_model_root", None),
        receipt_path=getattr(args, "real_eg2_receipt_json", None),
        expected_receipt_sha256=getattr(args, "expected_real_eg2_receipt_sha256", None),
    )
    legacy_fake_embedder = (
        (bool(args.fake_embedder) or local_v2_selected or actual_pilot_selected)
        if hasattr(args, "fake_embedder")
        else (real_eg2_cfg is None)
    )
    if legacy_fake_embedder and real_eg2_cfg is not None:
        raise ValueError("FAKE_AND_REAL_EG2_MODE_AMBIGUOUS")
    if not legacy_fake_embedder and real_eg2_cfg is None:
        raise ValueError("RUNTIME_MODE_REQUIRED")
    if real_eg2_cfg is not None and profile_path is not None:
        raise ValueError("FAKE_AND_REAL_EG2_MODE_AMBIGUOUS")

    hybrid_runtime = None
    real_video_runtime = None
    if real_eg2_cfg is not None:
        bundle = resolve_process_local_real_eg2_bundle(real_eg2_cfg)
        runtime = bundle.point_local_runtime()
        hybrid_runtime = bundle.point_runtime
        real_video_runtime = bundle.video_runtime
    else:
        runtime, _ = _product_runtime(
            argparse.Namespace(
                fake_embedder=True,
                model_profile_json=profile_path,
                model_root=None,
                model_identity=None,
                model_revision=None,
                weights_sha256=None,
                pilot_authorization=None,
                output_root=None,
                image_reference_mode=False,
            ),
            index_operation=False,
        )
    active_generation_spec = None
    semantic_space = runtime.semantic_space
    hybrid_cfg_path = getattr(args, "hybrid_config_json", None)
    if hybrid_cfg_path:
        _validate_cli_input_file_nofollow(Path(hybrid_cfg_path), "HYBRID_CONFIG")
    video_cfg_path = getattr(args, "video_config_json", None)
    video_config = None
    if video_cfg_path:
        _validate_cli_input_file_nofollow(Path(video_cfg_path), "VIDEO_CONFIG")
        video_config = load_trusted_video_config(video_cfg_path, real_eg2_runtime=real_video_runtime)
    context = build_trusted_discovery_context(
        index_root=index_root,
        manifest=load_multi_source_manifest(manifest_path),
        runtime=runtime,
        semantic_space=semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
        expected_attestation_sha256=args.expected_attestation_sha256,
        allow_verified_multi_occurrence_attribution=args.attribute_verified_occurrences,
        source_manifest_paths=source_paths,
        allowed_inventory_root=(Path(args.allowed_inventory_root)
                                if args.allowed_inventory_root else None),
        source_playback_policy_resolver=policy_resolver,
        source_playback_egress_manifest_digest=policy_egress_digest,
        preview_cache_root=(Path(args.preview_cache_root) if args.preview_cache_root else None),
        hybrid_config_path=hybrid_cfg_path,
        active_generation_spec=active_generation_spec,
    )
    from .desktop_workspace import load_synthetic_recovery_startup
    recovery_startup = load_synthetic_recovery_startup(
        context, args.synthetic_recovery_config
    )
    if args.synthetic_recovery_config is not None and recovery_startup is None:
        raise ValueError("SYNTHETIC_RECOVERY_CONFIG_REJECTED")
    media_presentation_service = _load_media_presentation_startup(
        getattr(args, "media_presentation_config", None),
        getattr(args, "expected_media_presentation_config_sha256", None),
        media_presentation_authority,
    )
    from .local_v2_session import open_local_v2_from_transport_args
    local_v2_session = open_local_v2_from_transport_args(args)
    personal_local_session = None
    personal_local_library_search_session = None
    opened_actual_pilot_session = actual_pilot_retrieval_session
    try:
        from .personal_local_search_transport import (
            open_personal_local_library_search_from_transport_args,
            open_personal_local_search_from_transport_args,
        )
        personal_local_session = open_personal_local_search_from_transport_args(args)
        personal_local_library_search_session, personal_local_library_search_executor = (
            open_personal_local_library_search_from_transport_args(args)
        )
        if opened_actual_pilot_session is None and actual_pilot_selected:
            opened_actual_pilot_session = open_actual_pilot_retrieval_from_transport_args(args)
        return BridgeServer(
            context,
            collection_path,
            recovery_startup,
            video_config=video_config,
            hybrid_runtime=hybrid_runtime,
            visual_rag_config=getattr(args, "visual_rag_config_json", None),
            image_reference_config=getattr(args, "image_reference_config_json", None),
            local_v2_session=local_v2_session,
            personal_local_session=personal_local_session,
            personal_local_library_search_session=personal_local_library_search_session,
            personal_local_library_search_executor=personal_local_library_search_executor,
            actual_pilot_retrieval_session=opened_actual_pilot_session,
            media_presentation_service=media_presentation_service,
        )
    except Exception:
        for session in (
            personal_local_session,
            local_v2_session,
            personal_local_library_search_session,
            opened_actual_pilot_session if actual_pilot_retrieval_session is None else None,
        ):
            if session is not None:
                try:
                    session.close()
                except Exception:
                    pass
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--index-root", required=True)
    parser.add_argument("--fake-embedder", action="store_true", default=False,
                        help="require the deterministic synthetic runtime; models are never loaded")
    parser.add_argument("--real-eg2-model-root", default=None)
    parser.add_argument("--real-eg2-receipt-json", default=None)
    parser.add_argument("--expected-real-eg2-receipt-sha256", default=None)
    parser.add_argument("--source-manifest-json", action="append", default=[])
    parser.add_argument("--source-playback-policy",
                        help="current local source-use decision artifact; re-read for each playback request")
    parser.add_argument("--preview-cache-root", help="local cache of revision-bound visual artifacts")
    parser.add_argument("--allowed-inventory-root")
    parser.add_argument("--expected-attestation-sha256")
    parser.add_argument("--attribute-verified-occurrences", action="store_true")
    parser.add_argument("--collections-db", required=True,
                        help="explicit synthetic collection database path under the index root")
    parser.add_argument("--synthetic-recovery-config",
                        help="explicit synthetic-only startup recovery configuration")
    parser.add_argument("--media-presentation-config", default=None,
                        help="paired local media presentation configuration")
    parser.add_argument("--expected-media-presentation-config-sha256", default=None,
                        help="independently pinned media presentation configuration digest")
    parser.add_argument("--model-profile-json", help="trusted local synthetic profile used to bind the index")
    parser.add_argument("--hybrid-config-json", help="explicit trusted hybrid point metadata snapshot config")
    parser.add_argument("--video-config-json", help="explicit trusted synthetic ordered-video config")
    parser.add_argument("--visual-rag-config-json", help="explicit trusted visual RAG evidence config")
    parser.add_argument("--image-reference-config-json", help="explicit trusted synthetic image-reference registry config")
    from .local_v2_session import add_local_v2_startup_arguments
    add_local_v2_startup_arguments(parser)
    from .personal_local_search_transport import (
        add_personal_local_library_search_startup_arguments,
        add_personal_local_search_startup_arguments,
    )
    add_personal_local_search_startup_arguments(parser)
    add_personal_local_library_search_startup_arguments(parser)
    from .actual_pilot_search_transport import add_actual_pilot_retrieval_startup_arguments
    add_actual_pilot_retrieval_startup_arguments(parser)
    args = parser.parse_args(argv)
    server = None
    try:
        server = _build_server(args)
        run_stdio(server)
        return 0
    except ValueError as exc:
        reason = str(exc).partition(":")[0]
        if re.fullmatch(r"[A-Z0-9_]{1,64}", reason) is None:
            reason = "INVALID_CONFIGURATION"
        sys.stderr.write(f"BRIDGE_STARTUP_FAILED:{reason}\n")
        sys.stderr.flush()
        return 2
    except Exception:
        sys.stderr.write("BRIDGE_STARTUP_FAILED:INVALID_CONFIGURATION\n")
        sys.stderr.flush()
        return 2
    finally:
        if server is not None:
            server.close()


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["BridgeServer", "MAX_LINE_BYTES", "PROTOCOL_VERSION", "main", "run_stdio"]
