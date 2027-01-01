"""Bounded JSON Lines adapter for one retained shared-discovery context."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, BinaryIO
from uuid import uuid4

from ._bridge_dispatch import (
    EncodedTurnContext,
    _DESKTOP_HANDLERS,
    _encoded_response_matches_turn,
    collect_discoverable_operations,
    dispatch_bridge_operation,
    finalize_encoded_turn,
)
from ._bridge_hit_registry import (
    MediaAcceptedHitRegistry,
    _actual_pilot_media_accept_snapshot,
    _verify_staged_response_envelope,
)
from ._bridge_playback import (
    _cached_preview_response,
    _deliver_media_image,
    _find_matching_window,
    _find_personal_playback_matches,
    _format_personal_local_hits,
    _identity_playback_response,
    _identity_preview_response,
    _personal_identity_playback_response,
    _remove_selection,
    _resolve_optional_path,
    _run_guarded_search,
    _source_playback_response,
    _startup_config_fingerprint,
    _video_config_fingerprint,
)
from ._bridge_protocol import (
    MAX_LINE_BYTES,
    PROTOCOL_VERSION,
    _DEFAULT_VISUAL_RAG_MAX_BYTES,
    _MEDIA_OPERATIONS,
    _MEDIA_OPERATION_ELIGIBILITY,
    _OPERATIONS,
    _OPERATION_FIELDS,
    _PERSONAL_LIBRARY_RESULT_KEYS,
    _REQUIRED_OPERATION_FIELDS,
    _STRICT_JSON_OPERATIONS,
    _STATUS_NORMALIZATION,
    _VALID_HANDLER_STATUSES,
    _build_error_envelope,
    _encode_response_line,
    _extract_validated_operation,
    _is_hex64,
    _is_nonempty_str,
    _legacy_json_numbers,
    _normalize_handler_status,
    _page_arguments,
    _parse_request_envelope,
    _structured_error_code,
    _unique_object,
    _validate_query_and_top_k,
    _validate_ref_and_top_k,
    _write_unterminated_line_error,
    run_stdio_loop,
)
from ._bridge_startup import (
    _load_media_presentation_startup,
    _load_playback_policy_resolver,
    _resolve_startup_runtimes,
    _validate_build_paths,
    _validate_product_collection_store,
    build_bridge_cli_parser,
    build_bridge_server,
)
from .mcp_tools import (
    _wire_video_history_listeners,
    build_candidate_detail_tool,
    build_hybrid_point_search_tool,
    build_search_tool,
    build_similarity_tool,
    build_video_search_tool,
)
from ._mcp_retrieval_records import PendingTextHits


def _commit_text_hits(pending: PendingTextHits, turn: EncodedTurnContext) -> None:
    if turn.response_status != "OK":
        return
    try:
        accepted = _encoded_response_matches_turn(turn)
    except (TypeError, ValueError):
        # The encoder already returned an error envelope for a non-JSON result.
        return
    if accepted:
        pending.commit()


def _clear_inspector_cache(inspector: object | None) -> None:
    clear_cache = getattr(inspector, "clear_session_cache", None)
    if callable(clear_cache):
        clear_cache()


def _configure_visual_rag(server: BridgeServer, visual_rag_config: str | Path | None) -> None:
    from .mcp_tools import build_visual_evidence_tool
    from .visual_rag_evidence import load_server_visual_rag_context

    if visual_rag_config is None:
        server._visual_rag_max_serialized_bytes = _DEFAULT_VISUAL_RAG_MAX_BYTES
        server._inspect_visual_evidence = None
        return
    loaded_vis = load_server_visual_rag_context(visual_rag_config)
    server._visual_rag_max_serialized_bytes = (
        loaded_vis.budget.max_serialized_response_bytes
        if loaded_vis.budget is not None
        else _DEFAULT_VISUAL_RAG_MAX_BYTES
    )
    server._inspect_visual_evidence = build_visual_evidence_tool(
        loaded_vis, session_history=server._session_history,
    )


def _configure_reference_tools(
    server: BridgeServer,
    context: object,
    image_reference_config: str | Path | None,
    video_reference_context: object | None,
) -> None:
    server._search = build_search_tool(context)
    server._search_by_image = None
    server._video_reference_session_history = None
    server._search_by_video = None
    if image_reference_config is not None:
        from .mcp_tools import build_search_by_image_tool
        from .trusted_discovery_context import load_image_reference_serving_context

        image_context = load_image_reference_serving_context(image_reference_config, context)
        if image_context is not None:
            server._search_by_image = build_search_by_image_tool(
                image_context, session_history=server._session_history,
            )
    from .mcp_tools import is_video_reference_context_enabled

    if not is_video_reference_context_enabled(video_reference_context):
        return
    from .mcp_tools import build_search_by_video_reference_tool
    from .video_reference_session import VideoReferenceSessionHistory

    history = VideoReferenceSessionHistory()
    server._video_reference_session_history = history
    server._search_by_video = build_search_by_video_reference_tool(
        video_reference_context,
        session_history=history,
        session_key=history.session_key,
    )
    if server._inspect_visual_evidence is not None:
        server._inspect_visual_evidence.set_video_history_projection(
            server._search_by_video.get_resolver_projection
        )
        _wire_video_history_listeners(history, server._inspect_visual_evidence)


def _configure_hybrid_and_video_tools(
    server: BridgeServer, context: object, hybrid_runtime: object | None,
) -> None:
    hybrid_context = replace(context, runtime=hybrid_runtime) if hybrid_runtime is not None else context
    has_hybrid = (
        getattr(context, "point_metadata_snapshot", None) is not None
        and getattr(context, "expected_point_snapshot_sha256", None) is not None
    )
    server._search_hybrid = build_hybrid_point_search_tool(hybrid_context) if has_hybrid else None
    video_cfg = server._video_config
    server._search_video = (
        build_video_search_tool(
            index_root=video_cfg["index_root"],
            generation_id=str(video_cfg["generation_id"]),
            revision_id=str(video_cfg["revision_id"]),
            admission_receipt_sha256=str(video_cfg["admission_receipt_sha256"]),
            runtime=video_cfg["runtime"],
        )
        if video_cfg is not None
        else None
    )


def _configure_candidate_tools(server: BridgeServer, context: object) -> None:
    from .discovery_service import (
        resolve_candidate_cached_preview,
        resolve_candidate_source_playback,
    )

    server._detail = build_candidate_detail_tool(context)
    server._similarity = build_similarity_tool(context)
    server._source_playback = lambda candidate_ref: _source_playback_response(
        resolve_candidate_source_playback, context, candidate_ref
    )
    server._cached_preview = lambda candidate_ref, preview_kind: _cached_preview_response(
        resolve_candidate_cached_preview, context, candidate_ref, preview_kind
    )


def _configure_workspace(
    server: BridgeServer,
    collections_path: str | Path | None,
    recovery_startup: dict[str, Any] | None,
    window_reference_verifier: object | None,
) -> None:
    server._workspace = None
    if server._personal_workspace is not None:
        server._workspace = server._personal_workspace
    elif collections_path is not None and server._library_management is None:
        from .desktop_workspace import DesktopWorkspace

        server._workspace = DesktopWorkspace(
            server._context,
            collections_path,
            recovery_startup,
            window_reference_verifier=window_reference_verifier or server._accepted_media_hits,
        )
    if server._media_presentation is None and server._personal_preview_service is not None:
        server._media_presentation = server._personal_preview_service


class BridgeServer:
    """Serialize allowlisted operations through one live discovery context."""

    def __init__(
        self,
        context: object,
        collections_path: str | Path | None = None,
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
        *,
        library_management: object | None = None,
        personal_workspace: object | None = None,
        personal_preview_service: object | None = None,
    ) -> None:
        self._library_management = library_management
        self._personal_workspace = personal_workspace
        self._personal_preview_service = personal_preview_service
        self._context = context
        self._collections_path = _resolve_optional_path(collections_path)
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
        _configure_visual_rag(self, visual_rag_config)
        self._process_identity = {
            "run_id": uuid4().hex,
            "config_fingerprint": _startup_config_fingerprint(
                context, self._collections_path, recovery_startup, self._video_config
            ),
        }
        _configure_reference_tools(self, context, image_reference_config, video_reference_context)
        _configure_hybrid_and_video_tools(self, context, hybrid_runtime)
        _configure_candidate_tools(self, context)
        _configure_workspace(self, collections_path, recovery_startup, window_reference_verifier)

    def close(self) -> None:
        first_error: Exception | None = None
        self._session_history.clear()
        _clear_inspector_cache(self._inspect_visual_evidence)
        for resource in (
            self._video_reference_session_history,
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
        ops = set(collect_discoverable_operations(self))
        if self._workspace is not None:
            ops.add("media_catalog")
        if self._media_presentation is not None:
            ops |= (_MEDIA_OPERATIONS - {"media_accept_snapshot"})
        return frozenset(ops)

    def set_media_presentation_service(self, service: object | None) -> None:
        if service is not None:
            from .media_presentation import MediaPresentationService, _validate_authority

            if type(service) is not MediaPresentationService:
                raise ValueError("MEDIA_SERVICE_INVALID")
            _validate_authority(service.authority, purpose="MANIFEST")
        self._media_presentation = service

    def handle_line(self, line: bytes) -> bytes:
        request_id: str | None = None
        operation: object = None
        arguments: object = None
        response_status: str | None = None
        result: dict[str, Any] | None = None
        history = self._session_history
        pending = None
        try:
            request_id, raw_request = _parse_request_envelope(line, max_line_bytes=MAX_LINE_BYTES)
            operation, arguments = _extract_validated_operation(
                self.operations, raw_request, protocol_version=PROTOCOL_VERSION,
            )
            if operation == "search_video":
                pending = PendingTextHits(history, self._video_reference_session_history)
                self._session_history = pending
            result = dispatch_bridge_operation(self, operation, arguments)
            response_status = _normalize_handler_status(operation, result)
            response = {
                "protocol_version": PROTOCOL_VERSION,
                "request_id": request_id,
                "status": response_status,
                "result": result,
            }
        except (UnicodeDecodeError, json.JSONDecodeError):
            response = self._error(request_id, "BRIDGE_REQUEST_INVALID")
        except ValueError as exc:
            response = self._error(request_id, _structured_error_code(str(exc), "BRIDGE_REQUEST_INVALID"))
        except Exception:
            response = self._error(request_id, "BRIDGE_INTERNAL_ERROR")
        finally:
            self._session_history = history
        max_out = (
            self._visual_rag_max_serialized_bytes
            if operation == "inspect_visual_evidence"
            else MAX_LINE_BYTES
        )
        encoded = self._encode(response, max_bytes=max_out)
        turn = EncodedTurnContext(
            operation=operation,
            arguments=arguments,
            request_id=request_id,
            response_status=response_status,
            result=result,
            response=response,
            encoded=encoded,
            max_line_bytes=MAX_LINE_BYTES,
        )
        finalize_encoded_turn(self, turn)
        if pending is not None:
            _commit_text_hits(pending, turn)
        return encoded

    @staticmethod
    def _error(request_id: str | None, code: str) -> dict[str, Any]:
        return _build_error_envelope(request_id, code, protocol_version=PROTOCOL_VERSION)

    @staticmethod
    def _encode(response: dict[str, Any], *, max_bytes: int | None = None) -> bytes:
        effective_max = MAX_LINE_BYTES if max_bytes is None else max_bytes
        return _encode_response_line(
            response, max_bytes=effective_max, default_line_limit=MAX_LINE_BYTES,
        )


def run_stdio(
    server: BridgeServer,
    *,
    stdin: BinaryIO | None = None,
    stdout: BinaryIO | None = None,
) -> None:
    """Serve bounded newline-terminated requests without writing diagnostics to stdout."""
    run_stdio_loop(server, stdin=stdin, stdout=stdout, max_line_bytes=MAX_LINE_BYTES)


def _build_server(
    args: argparse.Namespace,
    *,
    media_presentation_authority: object | None = None,
    actual_pilot_retrieval_session: object | None = None,
) -> BridgeServer:
    """Construct an explicitly synthetic bridge without loading any model."""
    return build_bridge_server(
        BridgeServer,
        args,
        media_presentation_authority=media_presentation_authority,
        actual_pilot_retrieval_session=actual_pilot_retrieval_session,
    )


def main(argv: list[str] | None = None) -> int:
    args = build_bridge_cli_parser(__doc__).parse_args(argv)
    server = None
    try:
        server = _build_server(args)
        run_stdio(server)
        return 0
    except ValueError as exc:
        reason = _structured_error_code(str(exc), "INVALID_CONFIGURATION")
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
