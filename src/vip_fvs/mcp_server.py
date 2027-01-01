"""Official MCP stdio adapter for bounded VIP discovery."""
from __future__ import annotations

import argparse
import asyncio
from collections.abc import MutableMapping
from contextlib import asynccontextmanager
import json
import logging
import sys
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
import mcp.types as types

from ._mcp_arguments import _ARGUMENT_VALIDATORS, _is_positive_int, _valid_arguments
from ._retrieval_history import SessionHistoryTransactionStore
from .mcp_tools import build_product_handlers
from ._mcp_startup import (
    StartupSessions,
    build_core_handler_kwargs,
    build_mcp_arg_parser,
    build_runtime_bundle,
    open_personal_local_library_search_from_transport_args as _open_personal_local_library_search,
    resolve_runtime_mode,
    resolve_video_reference_context,
    validate_build_server_paths,
)
from ._mcp_tool_schemas import (
    DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES,
    _CURSOR_SCHEMA,
    _FILTER_PROPERTIES,
    _FILTER_SCHEMA,
    _FOLDER_SCHEMA,
    _ID_ARGUMENT_KEYS,
    _IMAGE_REFERENCE_EXTRA_VALUE_CODES,
    _IMAGE_REFERENCE_PERMISSION_CODES,
    _LIBRARY_IDS_SCHEMA,
    _MAX_CURSOR_BYTES,
    _MAX_ID_BYTES,
    _MAX_QUERY_BYTES,
    _PERSONAL_LIBRARY_TOOLS,
    _READ_ONLY,
    _REVIEWED_REFS_SCHEMA,
    _TOOL_SCHEMAS,
    _TOOLS,
    _TOP_K,
    _VISUAL_EVIDENCE_CANDIDATE_PROPERTIES,
    _VISUAL_EVIDENCE_CANDIDATE_REQUIRED,
    _VISUAL_EVIDENCE_CANDIDATE_SCHEMA,
)
from ._personal_mcp_session import (
    PersonalMcpSessionPolicy,
    policy_error_payload,
    validate_personal_mcp_policy,
)

_LOGGER = logging.getLogger(__name__)


def _enabled_tool_specs(handlers: dict[str, Any]) -> tuple[types.Tool, ...]:
    """Return only tools whose trusted startup handlers were constructed."""
    return tuple(tool for tool in _TOOLS if tool.name in handlers)


_SUPPORTED_HISTORY_TRANSPORT = "single_peer_stdio"


def _inspect_images_denied(policy: PersonalMcpSessionPolicy, args_dict: dict[str, Any]) -> bool:
    return args_dict.get("include_images") is True and not policy.allow_frame_bytes


def _enforce_server_session_policy(
    policy: PersonalMcpSessionPolicy | None,
    name: str,
    args_dict: dict[str, Any],
) -> dict[str, object] | None:
    if policy is None:
        return None
    if name in _PERSONAL_LIBRARY_TOOLS:
        return validate_personal_mcp_policy(policy, name, args_dict)
    if name == "inspect_visual_evidence" and _inspect_images_denied(policy, args_dict):
        return policy_error_payload(name, "LIBRARY_UNAUTHORIZED")
    return None


def _validate_server_session_policy(session_policy: object | None) -> None:
    if session_policy is not None and not isinstance(session_policy, PersonalMcpSessionPolicy):
        raise TypeError("PERSONAL_MCP_SESSION_POLICY_INVALID")


def _validate_tool_call_request(
    active_handlers: dict[str, Any],
    session_policy: PersonalMcpSessionPolicy | None,
    name: str,
    args_dict: dict[str, Any],
) -> types.CallToolResult | None:
    if name not in active_handlers:
        return types.CallToolResult(
            content=_json_result({"status": "ERROR", "error_code": "MCP_TOOL_UNKNOWN"}),
            isError=True,
        )
    if not _valid_arguments(name, args_dict):
        return types.CallToolResult(
            content=_json_result({"status": "ERROR", "error_code": "MCP_ARGUMENTS_INVALID"}),
            isError=True,
        )
    denied = _enforce_server_session_policy(session_policy, name, args_dict)
    if denied is not None:
        return types.CallToolResult(content=_json_result(denied), isError=True)
    return None


def _close_optional_sessions(sessions: tuple[object | None, ...]) -> None:
    for session in sessions:
        close = getattr(session, "close", None)
        if callable(close):
            close()


def _reset_video_reference_history(video_reference_session_history: object | None) -> None:
    close_video = getattr(video_reference_session_history, "close", None)
    if callable(close_video):
        close_video()
        return
    clear_video = getattr(video_reference_session_history, "clear", None)
    if callable(clear_video):
        clear_video()


def _clear_handler_session_state(handler: Any) -> None:
    discard = getattr(handler, "discard_session_history", None)
    if callable(discard):
        discard()
    clear_cache = getattr(handler, "clear_session_cache", None)
    if callable(clear_cache):
        clear_cache()


def _begin_session_history_transaction(
    session_history: MutableMapping[str, dict[str, object]] | None,
) -> None:
    begin = getattr(session_history, "begin", None)
    if callable(begin):
        begin()


def _finish_session_history_transaction(
    session_history: MutableMapping[str, dict[str, object]] | None,
    *,
    commit: bool,
) -> None:
    action = getattr(session_history, "commit" if commit else "rollback", None)
    if callable(action):
        action()


def _clear_server_session_state(
    active_handlers: dict[str, Any],
    session_history: MutableMapping[str, dict[str, object]] | None,
    video_reference_session_history: object | None,
) -> None:
    for handler in active_handlers.values():
        _clear_handler_session_state(handler)
    rollback = getattr(session_history, "rollback", None)
    if callable(rollback):
        rollback()
    clear = getattr(session_history, "clear", None)
    if callable(clear):
        clear()
    _reset_video_reference_history(video_reference_session_history)


def _prepare_active_handlers(
    handlers: dict[str, Any],
    session_transport: str | None,
) -> dict[str, Any]:
    active_handlers = dict(handlers)
    if session_transport != _SUPPORTED_HISTORY_TRANSPORT:
        active_handlers.pop("search_by_video", None)
        inspector = active_handlers.get("inspect_visual_evidence")
        disable_refresh = getattr(inspector, "set_video_history_refresh", None)
        if callable(disable_refresh):
            disable_refresh(None)
    return active_handlers


def _execute_tool_call(
    handler: Any,
    args_dict: dict[str, Any],
    name: str,
    max_serialized_response_bytes: int,
    *,
    session_history: MutableMapping[str, dict[str, object]] | None = None,
) -> types.CallToolResult:
    discard = getattr(handler, "discard_session_history", None)
    if callable(discard):
        discard()
    _begin_session_history_transaction(session_history)
    try:
        content, is_err = _invoke_handler(
            handler,
            args_dict,
            tool_name=name,
            max_serialized_response_bytes=max_serialized_response_bytes,
        )
    except BaseException:
        _finish_session_history_transaction(session_history, commit=False)
        raise
    _finish_session_history_transaction(session_history, commit=not is_err)
    commit = getattr(handler, "commit_session_history", None)
    if not is_err and callable(commit):
        try:
            commit()
        except Exception:
            _LOGGER.warning("commit_session_history failed for tool %s", name, exc_info=True)
    return types.CallToolResult(content=content, isError=is_err)


def _make_server(
    handlers: dict[str, Any],
    *,
    session_transport: str | None = None,
    personal_local_search_session: object | None = None,
    personal_local_library_search_session: object | None = None,
    actual_pilot_retrieval_session: object | None = None,
    session_policy: PersonalMcpSessionPolicy | None = None,
    session_history: MutableMapping[str, dict[str, object]] | None = None,
    video_reference_session_history: object | None = None,
    max_serialized_response_bytes: int = DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES,
) -> Server:
    """Construct MCP dispatch, disabling shared history outside one-peer stdio."""
    if not _is_positive_int(max_serialized_response_bytes):
        raise ValueError("INVALID_MAX_SERIALIZED_RESPONSE_BYTES")
    _validate_server_session_policy(session_policy)
    active_handlers = _prepare_active_handlers(handlers, session_transport)
    enabled_tools = list(_enabled_tool_specs(active_handlers))
    discovery_lock = asyncio.Lock()
    closable_sessions = (
        personal_local_search_session,
        personal_local_library_search_session,
        actual_pilot_retrieval_session,
    )

    async def list_tools(_request_context: Any, _params: types.PaginatedRequestParams | None) -> types.ListToolsResult:
        return types.ListToolsResult(tools=list(enabled_tools))

    async def call_tool(_request_context: Any, params: types.CallToolRequestParams) -> types.CallToolResult:
        name = params.name
        args_dict = params.arguments if params.arguments is not None else {}
        error_result = _validate_tool_call_request(active_handlers, session_policy, name, args_dict)
        if error_result is not None:
            return error_result
        async with discovery_lock:
            return _execute_tool_call(
                active_handlers[name],
                args_dict,
                name,
                max_serialized_response_bytes,
                session_history=session_history,
            )

    @asynccontextmanager
    async def lifespan(_server: Server):
        try:
            yield None
        finally:
            _clear_server_session_state(
                active_handlers, session_history, video_reference_session_history,
            )
            _close_optional_sessions(closable_sessions)

    return Server(
        "vip-fvs", version="1", on_list_tools=list_tools, on_call_tool=call_tool,
        lifespan=lifespan,
        get_tool_input_schema=lambda name: next(
            (tool.inputSchema for tool in enabled_tools if tool.name == name), None
        ),
    )


def _json_result(value: object, *, is_error: bool = False) -> list[types.TextContent]:
    return [types.TextContent(
        type="text",
        text=json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
    )]


def _unexpected_error_payload(tool_name: str | None = None) -> dict[str, object]:
    payload: dict[str, object] = {"status": "ERROR", "error_code": "DISCOVERY_FAILED"}
    if tool_name == "library_search":
        payload["hits"] = []
    elif tool_name == "library_list":
        payload["libraries"] = []
    elif tool_name not in _PERSONAL_LIBRARY_TOOLS:
        payload["candidates"] = []
    return payload


def _unexpected_error_result(
    tool_name: str | None = None,
) -> tuple[list[types.TextContent], bool]:
    return _json_result(_unexpected_error_payload(tool_name)), True


_PERSONAL_MCP_ERROR_CODES_FALLBACK = frozenset({
    "LIBRARY_SCOPE_DENIED",
    "LIBRARY_UNAUTHORIZED",
    "LIBRARY_NOT_FOUND",
    "LIBRARY_QUERY_INVALID",
    "LIBRARY_QUERY_TOO_LONG",
    "LIBRARY_CLIENT_PROFILE_MISMATCH",
    "LIBRARY_INDEX_PROFILE_MISMATCH",
    "LIBRARY_CURSOR_INVALID",
    "LIBRARY_CURSOR_MISMATCH",
    "LIBRARY_CURSOR_STALE",
    "BRIDGE_ARGUMENTS_INVALID",
    "VISUAL_DISCLOSURE_UNAUTHORIZED",
    "RESPONSE_BUDGET_EXCEEDED",
    "FRAME_EVIDENCE_NOT_FOUND",
    "FRAME_EVIDENCE_UNAVAILABLE",
    "COLLECTION_ACCESS_DENIED",
    "COLLECTION_NOT_FOUND",
    "COLLECTION_NAME_IN_USE",
    "LIBRARY_BUSY",
    "LIBRARY_OFFLINE",
})


def _personal_library_refusal_code(exc_type: type[BaseException], code: str) -> str | None:
    try:
        from .personal_delivery import _PERSONAL_MCP_ERROR_CODES as personal_codes
    except ModuleNotFoundError as exc:
        if exc.name not in {"vip_fvs.personal_delivery", "personal_delivery"}:
            raise
        personal_codes = _PERSONAL_MCP_ERROR_CODES_FALLBACK

    if exc_type is KeyError:
        return code if code == "LIBRARY_NOT_FOUND" else None
    if exc_type is ValueError and code != "LIBRARY_NOT_FOUND":
        return code if code in personal_codes else None
    return None


def _image_reference_refusal_code(exc_type: type[BaseException], code: str) -> str | None:
    if exc_type is PermissionError:
        return code if code in _IMAGE_REFERENCE_PERMISSION_CODES else None
    if exc_type is ValueError:
        from .reference_admission import _ALLOWED_PUBLIC_ERROR_CODES

        allowed = _ALLOWED_PUBLIC_ERROR_CODES | _IMAGE_REFERENCE_EXTRA_VALUE_CODES
        return code if code in allowed else None
    return None


def _project_public_refusal_code(exc: Exception, *, tool_name: str | None) -> str | None:
    """Project intentional public refusal exceptions using governed domain contracts."""
    if len(exc.args) != 1 or type(exc.args[0]) is not str:
        return None
    code = exc.args[0]
    if tool_name in _PERSONAL_LIBRARY_TOOLS:
        return _personal_library_refusal_code(type(exc), code)
    if tool_name == "search_by_image":
        return _image_reference_refusal_code(type(exc), code)
    return None


def _extract_bundle_budget(bundle: object) -> int | None:
    if not isinstance(bundle, dict):
        return None
    budget = bundle.get("budget")
    max_resp = budget.get("max_serialized_response_bytes") if isinstance(budget, dict) else None
    return max_resp if type(max_resp) is int and max_resp > 0 else None


def _build_image_contents(images: object) -> list[types.ImageContent] | None:
    if not isinstance(images, (list, tuple)):
        return None
    result: list[types.ImageContent] = []
    for img in images:
        if not isinstance(img, dict):
            return None
        data_b64 = img.get("data_base64")
        mime_type = img.get("mime_type")
        if type(data_b64) is not str or type(mime_type) is not str:
            return None
        result.append(types.ImageContent(type="image", data=data_b64, mimeType=mime_type))
    return result


def _serialized_envelope_bytes(
    content: list[types.TextContent | types.ImageContent],
) -> int:
    return len(
        json.dumps(
            [item.model_dump(mode="json") for item in content],
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    )


def _response_budget_exceeded_result() -> tuple[list[types.TextContent], bool]:
    return _json_result(
        {"status": "ERROR", "error_code": "MCP_RESPONSE_BUDGET_EXCEEDED"},
    ), True


def _format_visual_bundle(
    payload: dict[str, Any],
    *,
    tool_name: str | None = None,
    max_serialized_response_bytes: int = DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES,
) -> tuple[list[types.TextContent | types.ImageContent], bool]:
    max_resp = _extract_bundle_budget(payload["bundle"])
    image_items = _build_image_contents(payload["images"])
    if max_resp is None or image_items is None:
        return _unexpected_error_result()
    effective_cap = min(max_resp, max_serialized_response_bytes)
    bundle_text = json.dumps(payload["bundle"], ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    content: list[types.TextContent | types.ImageContent] = [
        types.TextContent(type="text", text=bundle_text),
        *image_items,
    ]
    if _serialized_envelope_bytes(content) > effective_cap:
        if tool_name in _PERSONAL_LIBRARY_TOOLS:
            return _json_result(
                {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"},
            ), True
        return _json_result(
            {"status": "ERROR", "error_code": "VISUAL_RAG_BUDGET_EXCEEDED", "candidates": []},
        ), True
    return content, False


def _enforce_response_budget(
    content: list[types.TextContent | types.ImageContent],
    is_error: bool,
    max_serialized_response_bytes: int,
) -> tuple[list[types.TextContent | types.ImageContent], bool]:
    if _serialized_envelope_bytes(content) > max_serialized_response_bytes:
        return _response_budget_exceeded_result()
    return content, is_error


def _serialize_error_payload(
    payload: dict[str, Any],
    tool_name: str | None,
    max_serialized_response_bytes: int,
) -> tuple[list[types.TextContent | types.ImageContent], bool]:
    error_code = payload.get("error_code")
    if type(error_code) is not str or not error_code.strip():
        return _unexpected_error_result(tool_name)
    return _enforce_response_budget(_json_result(payload), True, max_serialized_response_bytes)


def _serialize_handler_payload(
    payload: object,
    *,
    tool_name: str | None = None,
    max_serialized_response_bytes: int = DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES,
) -> tuple[list[types.TextContent | types.ImageContent], bool]:
    if not _is_positive_int(max_serialized_response_bytes) or not isinstance(payload, dict):
        return _unexpected_error_result(tool_name)
    if payload.get("status") == "ERROR":
        return _serialize_error_payload(payload, tool_name, max_serialized_response_bytes)
    if "bundle" in payload and "images" in payload:
        return _format_visual_bundle(
            payload, tool_name=tool_name, max_serialized_response_bytes=max_serialized_response_bytes,
        )
    return _enforce_response_budget(_json_result(payload), False, max_serialized_response_bytes)


def _invoke_handler(
    handler: Any,
    arguments: dict[str, Any],
    *,
    tool_name: str | None = None,
    max_serialized_response_bytes: int = DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES,
) -> tuple[list[types.TextContent | types.ImageContent], bool]:
    try:
        payload = handler(**arguments)
    except Exception as exc:
        code = _project_public_refusal_code(exc, tool_name=tool_name)
        if code is not None:
            return _json_result({"status": "ERROR", "error_code": code}), True
        return _unexpected_error_result(tool_name)
    try:
        return _serialize_handler_payload(
            payload, tool_name=tool_name, max_serialized_response_bytes=max_serialized_response_bytes,
        )
    except Exception:
        return _unexpected_error_result(tool_name)


def _build_server(
    args: argparse.Namespace,
    *,
    video_reference_context: object | None = None,
    local_v2_session: object | None = None,
    personal_local_search_session: object | None = None,
    personal_local_library_search_session: object | None = None,
    personal_local_library_search_executor: object | None = None,
    actual_pilot_retrieval_session: object | None = None,
) -> Server:
    from .actual_pilot_search_transport import (
        build_actual_pilot_video_search_handler,
        validate_actual_pilot_retrieval_ambiguity,
    )
    from .cli import _validate_cli_dir_nofollow, _validate_cli_input_file_nofollow
    from .video_reference_session import VideoReferenceSessionHistory

    paths = validate_build_server_paths(
        args, _validate_cli_input_file_nofollow, _validate_cli_dir_nofollow,
    )
    actual_pilot_selected = validate_actual_pilot_retrieval_ambiguity(args)
    real_eg2_cfg, legacy_fake_embedder = resolve_runtime_mode(
        args, paths.profile_path, actual_pilot_selected,
    )
    bundle = build_runtime_bundle(real_eg2_cfg, legacy_fake_embedder, paths.profile_path)
    resolved_video_reference_context = resolve_video_reference_context(
        args, video_reference_context, bundle,
    )
    video_session_history = VideoReferenceSessionHistory()
    session_history = SessionHistoryTransactionStore()
    handlers = build_product_handlers(
        **build_core_handler_kwargs(args, paths, bundle),
        session_history=session_history,
        video_reference_context=resolved_video_reference_context,
        video_reference_session_history=video_session_history,
        local_v2_session=local_v2_session,
        personal_local_search_session=personal_local_search_session,
        personal_local_library_search_session=personal_local_library_search_session,
        personal_local_library_search_executor=personal_local_library_search_executor,
    )
    if actual_pilot_retrieval_session is not None:
        handlers["search_actual_pilot_video"] = build_actual_pilot_video_search_handler(
            actual_pilot_retrieval_session,
        )
    return _make_server(
        handlers,
        session_transport=_SUPPORTED_HISTORY_TRANSPORT,
        personal_local_search_session=personal_local_search_session,
        personal_local_library_search_session=personal_local_library_search_session,
        actual_pilot_retrieval_session=actual_pilot_retrieval_session,
        session_history=session_history,
        video_reference_session_history=video_session_history,
    )


def _open_personal_local_library_search_from_transport_args(args: object):
    """Compatibility wrapper for the shared reopen-only transport opener."""
    return _open_personal_local_library_search(args)


async def _serve(server: Server) -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def main(argv: list[str] | None = None) -> int:
    parser, hooks = build_mcp_arg_parser(__doc__)
    args = parser.parse_args(argv)
    sessions = StartupSessions()
    try:
        sessions.local_v2 = hooks.open_local_v2(args)
        sessions.personal_local_search = hooks.open_personal_local_search(args)
        (
            sessions.personal_local_library_search,
            sessions.personal_local_library_executor,
        ) = _open_personal_local_library_search_from_transport_args(args)
        sessions.actual_pilot_retrieval = hooks.open_actual_pilot_retrieval(args)
        server = _build_server(
            args,
            local_v2_session=sessions.local_v2,
            personal_local_search_session=sessions.personal_local_search,
            personal_local_library_search_session=sessions.personal_local_library_search,
            personal_local_library_search_executor=sessions.personal_local_library_executor,
            actual_pilot_retrieval_session=sessions.actual_pilot_retrieval,
        )
        asyncio.run(_serve(server))
        return 0
    except Exception:
        sys.stderr.write("MCP_SERVER_STARTUP_FAILED\n")
        sys.stderr.flush()
        return 2
    finally:
        sessions.close_all()


if __name__ == "__main__":
    raise SystemExit(main())
