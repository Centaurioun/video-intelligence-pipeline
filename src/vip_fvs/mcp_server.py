"""Official MCP stdio adapter for bounded VIP discovery."""
from __future__ import annotations

import argparse
import asyncio
from contextlib import asynccontextmanager
import json
import logging
import re
import os
import sys
from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
import mcp.types as types

from .mcp_tools import build_product_handlers
from ._personal_mcp_session import (
    PersonalMcpSessionPolicy,
    policy_error_payload,
    validate_personal_mcp_policy,
)

# The pinned MCP SDK serializes the aliased JSON field as ``inputSchema`` but
# exposes it as ``input_schema`` in Python. Keep the existing adapter's public
# camelCase access compatible with the SDK model without changing wire output.
if not hasattr(types.Tool, "inputSchema"):
    types.Tool.inputSchema = property(lambda self: self.input_schema)


_FILTER_PROPERTIES = {
    "codec": {"type": "string"},
    "min_width": {"type": "integer", "minimum": 1},
    "max_width": {"type": "integer", "minimum": 1},
    "min_height": {"type": "integer", "minimum": 1},
    "max_height": {"type": "integer", "minimum": 1},
    "stream_index": {"type": "integer", "minimum": 0},
}
_FILTER_SCHEMA = {"type": "object", "properties": _FILTER_PROPERTIES,
                  "additionalProperties": False}
_TOP_K = {"type": "integer", "minimum": 1, "maximum": 100}
_READ_ONLY = types.ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
_LOGGER = logging.getLogger(__name__)
_MAX_QUERY_BYTES = 1024
_MAX_ID_BYTES = 256
_MAX_CURSOR_BYTES = 512
DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES = 256 * 1024
_CURSOR_SCHEMA = {"type": "string", "minLength": 1, "maxLength": _MAX_CURSOR_BYTES}
_FOLDER_SCHEMA = {
    "type": "string",
    "minLength": 1,
    "maxLength": 64,
    "pattern": "^[A-Za-z0-9_-]{1,64}$",
}
_LIBRARY_IDS_SCHEMA = {
    "type": "array",
    "items": {"type": "string", "minLength": 1, "maxLength": _MAX_ID_BYTES},
    "minItems": 1,
    "maxItems": 8,
    "uniqueItems": True,
}
_REVIEWED_REFS_SCHEMA = {
    "type": "array",
    "items": {"type": "string", "minLength": 32, "maxLength": 32},
    "minItems": 1,
    "maxItems": 100,
    "uniqueItems": True,
}
_ID_ARGUMENT_KEYS = frozenset({
    "library_id", "candidate_ref", "reference_id",
    "source_ref", "source_sha256", "window_fingerprint", "generation", "occurrence_id", "context_generation",
})
_PERSONAL_LIBRARY_TOOLS = frozenset({
    "library_list",
    "library_status",
    "library_search",
    "library_inspect_frame",
    "library_open_moment",
    "library_shortlist",
    "library_folders",
    "library_register",
    "library_index",
    "library_cancel",
    "library_retry",
    "collection_list",
    "collection_detail",
    "collection_save",
})
_VISUAL_EVIDENCE_CANDIDATE_PROPERTIES = {
    "candidate_type": {"type": "string", "enum": ["POINT", "VIDEO_WINDOW"]},
    "generation_id": {"type": "string"},
    "source_sha256": {"type": "string"},
    "occurrence_id": {"type": "string"},
    "selected_stream_index": {"type": "integer", "minimum": 0},
    "coordinate_domain": {"type": "string"},
    "timebase_num": {"type": "integer", "minimum": 1},
    "timebase_den": {"type": "integer", "minimum": 1},
    "semantic_space_id": {"type": "string"},
    "point_key": {"type": "string"},
    "source_revision_id": {"type": "string"},
    "source_sample_pts": {"type": "integer"},
    "revision_id": {"type": "string"},
    "video_space_id": {"type": "string"},
    "profile_fingerprint": {"type": "string"},
    "window_fingerprint": {"type": "string"},
    "start_pts": {"type": "integer"},
    "end_pts_exclusive": {"type": "integer"},
}
_VISUAL_EVIDENCE_CANDIDATE_REQUIRED = [
    "candidate_type",
    "generation_id",
    "source_sha256",
    "occurrence_id",
    "selected_stream_index",
    "coordinate_domain",
    "timebase_num",
    "timebase_den",
]
_VISUAL_EVIDENCE_CANDIDATE_SCHEMA = {
    "type": "object",
    "properties": _VISUAL_EVIDENCE_CANDIDATE_PROPERTIES,
    "required": _VISUAL_EVIDENCE_CANDIDATE_REQUIRED,
    "additionalProperties": False,
}
_IMAGE_REFERENCE_PERMISSION_CODES = frozenset({
    "IMAGE_REFERENCE_DISABLED",
    "REFERENCE_UNKNOWN_OR_EXPIRED",
    "REFERENCE_MODALITY_MISMATCH",
})
_IMAGE_REFERENCE_EXTRA_VALUE_CODES = frozenset({"REFERENCE_ADMISSION_FAILED", "INVALID_TOP_K"})
_TOOLS = (
    types.Tool(name="library_list", description="List authorized personal libraries.", inputSchema={
        "type": "object", "properties": {"limit": _TOP_K, "cursor": _CURSOR_SCHEMA},
        "required": [], "additionalProperties": False},
        annotations=_READ_ONLY),
    types.Tool(name="library_status", description="Check job progress and verified coverage.", inputSchema={
        "type": "object", "properties": {"library_id": {"type": "string"}},
        "required": ["library_id"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="library_search", description=(
        "Translate the visual intent from any language into concise English before searching. "
        "Preserve names and visual constraints. Reply in the user language. "
        "Use occurrence_id as source_ref for inspection. Search an authorized library. Use VIDEO for distinct source occurrences or MOMENT "
        "for ranked time windows. Matches are candidates, not verified frames."), inputSchema={
        "type": "object", "properties": {"library_id": {"type": "string"},
        "query": {"type": "string"}, "top_k": _TOP_K,
        "cursor": _CURSOR_SCHEMA,
        "compact": {"type": "boolean", "default": False,
                    "description": "Omit paths, hashes and repeated index metadata from hits. "
                                   "Keep native PTS, evidence and opaque source references."},
        "mode": {"type": "string", "enum": ["MOMENT", "VIDEO"], "default": "MOMENT"}},
        "required": ["library_id", "query"], "additionalProperties": False},
        annotations=_READ_ONLY),
    types.Tool(name="library_folders", description="List pre-approved local folder aliases only.",
        inputSchema={"type": "object", "properties": {"limit": _TOP_K, "cursor": _CURSOR_SCHEMA},
                     "required": [], "additionalProperties": False},
        annotations=_READ_ONLY),
    types.Tool(name="library_register", description="Register one approved folder alias without starting indexing.",
        inputSchema={"type": "object", "properties": {"folder": _FOLDER_SCHEMA},
                     "required": ["folder"], "additionalProperties": False},
        annotations=types.ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)),
    *(types.Tool(name=name, description=description, inputSchema={
        "type": "object", "properties": {k: {"type": "string"} for k in keys},
        "required": list(keys), "additionalProperties": False},
        annotations=types.ToolAnnotations(readOnlyHint=False, destructiveHint=name=="library_cancel",
                                          openWorldHint=False))
      for name, keys, description in (
        ("library_index", ("library_id",), "Start or reuse an authorized local index. Poll library_status."),
        ("library_cancel", ("library_id","job_id"), "Request cancellation of the matching current index job."),
        ("library_retry", ("library_id","job_id"), "Retry the latest failed or cancelled local job."))),
    types.Tool(name="collection_list", description="List shared desktop collections with 1-100 authorized windows.",
        inputSchema={"type": "object", "properties": {"limit": _TOP_K, "cursor": _CURSOR_SCHEMA},
                     "required": [], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="collection_detail", description="Read ordered authorized desktop collection hits.",
        inputSchema={"type": "object", "properties": {"collection_id": {"type": "string"}},
                     "required": ["collection_id"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="collection_save", description="Create a desktop collection from reviewed shortlist refs in order. Repeat the original English query and library IDs. Never overwrite.",
        inputSchema={"type": "object", "properties": {
            "title": {"type": "string", "minLength": 1, "maxLength": 100},
            "english_query": {"type": "string"},
            "library_ids": _LIBRARY_IDS_SCHEMA,
            "reviewed_refs": _REVIEWED_REFS_SCHEMA},
            "required": ["title","english_query","library_ids","reviewed_refs"], "additionalProperties": False},
        annotations=types.ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)),
    types.Tool(name="library_shortlist", description=(
        "Translate any brief into concise visual English. Search 1-8 authorized library IDs by local "
        "rank for distinct source pools. Selections contain zero-based hits indices, not edits. "
        "Up to 100 candidates. Inspect context_generation for each candidate before recommending. "
        "Available seconds are indexed coverage, not verified action duration. "
        "For variety set diverse=true to space out lookalikes in batches of eight (up to 24 sources across alternatives). "
        "Do not combine with reviewed_refs or similar_to. Use similar_to with one review_ref to "
        "compare up to 24 other hits across alternatives by thumbnail color and layout distance "
        "(lower is closer) while keeping remaining semantic hits for grouping. "
        "This does not identify people or actions. To curate, "
        "repeat the same query with reviewed_refs in preferred order to keep only reviewed candidates."
    ), inputSchema={"type": "object", "properties": {
        "library_ids": _LIBRARY_IDS_SCHEMA,
        "english_query": {"type": "string"},
        "diverse": {"type": "boolean", "default": False},
        "similar_to": {"type": "string", "minLength": 32, "maxLength": 32},
        "reviewed_refs": _REVIEWED_REFS_SCHEMA,
        "alternatives": {"type": "integer", "minimum": 1, "maximum": 15, "default": 1},
        "seconds": {"type": "integer", "enum": [30, 45], "default": 30}},
        "required": ["library_ids", "english_query"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="library_open_moment", description=(
        "Open a paused, muted local player ONLY on an explicit request to show a specific hit. "
        "Never invoke for search, visual analysis, recommendations or Reels preparation. "
        "Use generation from the search response and occurrence_id and window_fingerprint from the hit."
    ), inputSchema={
        "type": "object",
        "properties": {key: {"type": "string", "minLength": 1}
                       for key in ("library_id", "generation", "occurrence_id", "window_fingerprint")},
        "required": ["library_id", "generation", "occurrence_id", "window_fingerprint"],
        "additionalProperties": False,
    }, annotations=types.ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)),
    types.Tool(name="library_inspect_frame", description=(
        "Inspect bounded JPEG frame evidence (<= 40,960 B per frame) for an authorized "
        "personal library using opaque source references. Requires explicit session visual "
        "disclosure authorization. For before/hit/after, pass context_generation from search generation, "
        "source_ref, window_fingerprint and max_frames=3 without timestamp_ms. These are indexed "
        "window samples. For fine motion use the same IDs, max_frames=4 and motion_offset_ms. "
        "Optionally set motion_peak=true to scan up to 8 seconds and prefer localized change after shift compensation. "
        "motion_hint is a pixel estimate, never a confirmed action. Offset is relative to the window start. Four 500ms slots. Pixel change includes camera movement. Check missing_positions and PTS gaps before inferring motion."), inputSchema={
        "type": "object",
        "properties": {
            "library_id": {"type": "string"},
            "source_ref": {"type": "string"},
            "source_sha256": {"type": "string"},
            "window_fingerprint": {"type": "string"},
            "motion_peak": {"type": "boolean", "default": False},
            "motion_offset_ms": {"type": "integer", "minimum": 0, "maximum": 86400000},
            "context_generation": {"type": "string", "minLength": 1},
            "timestamp_ms": {"type": "integer", "minimum": 0},
            "max_frames": {"type": "integer", "minimum": 1, "maximum": 4, "default": 1},
            "profile": {"type": "string", "enum": ["CARD", "SELECTED"], "default": "CARD"},
        },
        "required": ["library_id"],
        "additionalProperties": False,
    }, annotations=_READ_ONLY),
    types.Tool(name="search", description="Search the trusted local VIP index.", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K,
        "metadata_filter": _FILTER_SCHEMA}, "required": ["query"], "additionalProperties": False},
        annotations=_READ_ONLY),
    types.Tool(name="search_intelligence", description="Expand terminology and search the trusted local VIP index.", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K,
        "per_query_top_k": _TOP_K, "metadata_filter": _FILTER_SCHEMA},
        "required": ["query"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="similarity", description="Find similar moments or videos in the trusted local VIP index.", inputSchema={
        "type": "object", "properties": {"candidate_ref": {"type": "string"},
        "mode": {"type": "string", "enum": ["MOMENT", "VIDEO"]}, "top_k": _TOP_K},
        "required": ["candidate_ref", "mode"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="candidate_detail", description="Resolve a candidate reference from this server session.", inputSchema={
        "type": "object", "properties": {"candidate_ref": {"type": "string"}},
        "required": ["candidate_ref"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="search_hybrid", description="Run trusted hybrid dense and FTS5 lexical POINT search.", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K,
        "per_query_top_k": _TOP_K}, "required": ["query"], "additionalProperties": False},
        annotations=_READ_ONLY),
    types.Tool(name="search_video", description="Search admitted ordered-video windows.", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K},
        "required": ["query"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="search_video_v2", description="Search through the selected supervised local V2 session.", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K},
        "required": ["query"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="search_personal_local", description="Search the already authorized Personal Local generation.", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K},
        "required": ["query"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="search_personal_local_library", description="Search the already authorized Personal Local library snapshot.", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K},
        "required": ["query"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="search_actual_pilot_video", description="Search the explicitly configured local video index (personal or historical pilot mode).", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K},
        "required": ["query"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="search_by_image", description="Find POINT candidates for a registered image reference.", inputSchema={
        "type": "object", "properties": {"reference_id": {"type": "string"}, "top_k": _TOP_K},
        "required": ["reference_id"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="search_by_video", description="Find VIDEO_WINDOW candidates for a registered video reference.", inputSchema={
        "type": "object", "properties": {"reference_id": {"type": "string"}, "top_k": _TOP_K},
        "required": ["reference_id"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="inspect_visual_evidence", description="Inspect bounded candidate-bound native-PTS visual evidence.", inputSchema={
        "type": "object",
        "properties": {
            "candidates": {
                "type": "array",
                "items": _VISUAL_EVIDENCE_CANDIDATE_SCHEMA,
                "minItems": 1,
                "maxItems": 4,
            },
            "include_images": {"type": "boolean"},
            "request_source_context_preview": {"type": "string"},
        },
        "required": ["candidates"],
        "additionalProperties": False,
    }, annotations=_READ_ONLY),
)


def _is_positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _valid_str_field(spec: dict[str, Any], value: object) -> bool:
    if type(value) is not str:
        return False
    enum_values = spec.get("enum")
    return enum_values is None or value in enum_values


def _valid_int_field(spec: dict[str, Any], value: object) -> bool:
    if type(value) is not int:
        return False
    minimum = spec.get("minimum")
    return minimum is None or value >= minimum


def _valid_visual_candidate_field(spec: dict[str, Any], value: object) -> bool:
    field_type = spec["type"]
    if field_type == "string":
        return _valid_str_field(spec, value)
    if field_type == "integer":
        return _valid_int_field(spec, value)
    return False


def _valid_visual_candidate(item: object) -> bool:
    if type(item) is not dict:
        return False
    if set(item) - set(_VISUAL_EVIDENCE_CANDIDATE_PROPERTIES):
        return False
    if not set(_VISUAL_EVIDENCE_CANDIDATE_REQUIRED).issubset(item):
        return False
    return all(
        _valid_visual_candidate_field(_VISUAL_EVIDENCE_CANDIDATE_PROPERTIES[field], value)
        for field, value in item.items()
    )


def _valid_metadata_filter_item(field: str, item: object) -> bool:
    if field == "codec":
        return type(item) is str
    return type(item) is int and item >= _FILTER_PROPERTIES[field].get("minimum", 0)


def _valid_metadata_filter(value: object) -> bool:
    if type(value) is not dict:
        return False
    if set(value) - set(_FILTER_PROPERTIES):
        return False
    return all(_valid_metadata_filter_item(field, item) for field, item in value.items())


def _valid_candidates_list(value: object) -> bool:
    if type(value) is not list:
        return False
    if not 1 <= len(value) <= 4:
        return False
    return all(_valid_visual_candidate(item) for item in value)


def _valid_id_argument(value: object) -> bool:
    if type(value) is not str:
        return False
    if not value.strip():
        return False
    return len(value.encode("utf-8")) <= _MAX_ID_BYTES


def _valid_query_argument(value: object) -> bool:
    return type(value) is str and len(value.encode("utf-8")) <= _MAX_QUERY_BYTES


def _valid_int_range(low: int, high: int):
    return lambda value: type(value) is int and low <= value <= high


def _valid_enum_str(allowed: frozenset[str]):
    return lambda value: type(value) is str and value in allowed


_ARGUMENT_VALIDATORS: dict[str, Any] = {
    "metadata_filter": _valid_metadata_filter,
    "top_k": _valid_int_range(1, 100),
    "per_query_top_k": _valid_int_range(1, 100),
    "mode": _valid_enum_str(frozenset({"MOMENT", "VIDEO"})),
    "candidates": _valid_candidates_list,
    "include_images": lambda value: type(value) is bool,
    "compact": lambda value: type(value) is bool,
    "request_source_context_preview": lambda value: type(value) is str,
    "timestamp_ms": lambda value: type(value) is int and value >= 0,
    "motion_peak": lambda v: type(v) is bool,
    "motion_offset_ms": _valid_int_range(0, 86400000),
    "max_frames": _valid_int_range(1, 4),
    "profile": _valid_enum_str(frozenset({"CARD", "SELECTED"})),
    "query": _valid_query_argument,
    "title": lambda v: type(v) is str and bool(v.strip()) and len(v) <= 100 and v.isprintable(),
    "collection_id": _valid_id_argument,
    "folder": lambda v: type(v) is str and bool(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", v)),
    "job_id": _valid_id_argument,
    "english_query": lambda v: _valid_query_argument(v) and bool(v.strip()),
    "alternatives": _valid_int_range(1, 15),
    "diverse": lambda v: type(v) is bool,
    "similar_to": lambda v: type(v) is str and len(v) == 32 and v.isalnum(),
    "reviewed_refs": lambda v: (type(v) is list and 1 <= len(v) <= 100
                                and all(type(x) is str and len(x) == 32 for x in v)
                                and len(set(v)) == len(v)),
    "seconds": lambda v: type(v) is int and v in (30, 45),
    "library_ids": lambda v: (type(v) is list and 1 <= len(v) <= 8
                              and all(_valid_id_argument(x) for x in v) and len(set(v)) == len(v)),
    "limit": _valid_int_range(1, 100),
    "cursor": lambda value: (
        type(value) is str and bool(value) and len(value.encode("utf-8")) <= _MAX_CURSOR_BYTES
    ),
}


def _valid_argument_value(key: str, value: object) -> bool:
    validator = _ARGUMENT_VALIDATORS.get(key)
    if validator is not None:
        return bool(validator(value))
    if key in _ID_ARGUMENT_KEYS:
        return _valid_id_argument(value)
    return type(value) is str


_TOOL_SCHEMAS: dict[str, dict[str, Any]] = {tool.name: tool.inputSchema for tool in _TOOLS}


def _has_required_tool_locator(name: str, args: dict[str, Any]) -> bool:
    if name != "library_inspect_frame":
        return True
    return bool({"source_ref", "source_sha256"} & set(args))


def _valid_arguments(name: str, args: object) -> bool:
    if type(args) is not dict:
        return False
    schema = _TOOL_SCHEMAS.get(name)
    if schema is None:
        return False
    if set(args) - set(schema["properties"]):
        return False
    if not set(schema["required"]).issubset(args):
        return False
    if not _has_required_tool_locator(name, args):
        return False
    return all(_valid_argument_value(key, value) for key, value in args.items())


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


def _clear_server_session_state(
    active_handlers: dict[str, Any],
    session_history: dict[str, dict[str, object]] | None,
    video_reference_session_history: object | None,
) -> None:
    for handler in active_handlers.values():
        _clear_handler_session_state(handler)
    if isinstance(session_history, dict):
        session_history.clear()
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
) -> types.CallToolResult:
    discard = getattr(handler, "discard_session_history", None)
    if callable(discard):
        discard()
    content, is_err = _invoke_handler(
        handler,
        args_dict,
        tool_name=name,
        max_serialized_response_bytes=max_serialized_response_bytes,
    )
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
    session_history: dict[str, dict[str, object]] | None = None,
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
                active_handlers[name], args_dict, name, max_serialized_response_bytes,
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


def _validate_optional_config_files(args: argparse.Namespace, validate_file: Any) -> str | None:
    video_cfg_path = getattr(args, "video_config_json", None) or os.environ.get("VIP_FVS_VIDEO_CONFIG")
    optional_files = (
        (video_cfg_path, "VIDEO_CONFIG"),
        (getattr(args, "hybrid_config_json", None), "HYBRID_CONFIG"),
        (getattr(args, "visual_rag_config_json", None), "VISUAL_RAG_CONFIG"),
        (getattr(args, "image_reference_config_json", None), "IMAGE_REFERENCE_CONFIG"),
    )
    for raw_path, label in optional_files:
        if raw_path:
            validate_file(Path(raw_path), label)
    return video_cfg_path


def _validate_source_manifests(source_manifests: tuple[Path, ...], validate_file: Any) -> None:
    for sm_path in source_manifests:
        validate_file(sm_path, "SOURCE_MANIFEST")


def _validate_build_server_paths(
    args: argparse.Namespace,
    validate_file: Any,
    validate_dir: Any,
) -> tuple[Path, Path, Path | None, tuple[Path, ...], str | None]:
    manifest_path = Path(args.manifest)
    index_root = Path(args.index_root)
    profile_path = Path(args.model_profile_json) if args.model_profile_json else None
    source_manifests = tuple(Path(p) for p in (getattr(args, "source_manifest_json", ()) or ()))
    validate_file(manifest_path, "MANIFEST")
    validate_dir(index_root, "INDEX_ROOT")
    if profile_path is not None:
        validate_file(profile_path, "MODEL_PROFILE")
    _validate_source_manifests(source_manifests, validate_file)
    video_cfg_path = _validate_optional_config_files(args, validate_file)
    return manifest_path, index_root, profile_path, source_manifests, video_cfg_path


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
    from .cli import (
        _load_cli_video_reference_context,
        _product_runtime,
        _validate_cli_dir_nofollow,
        _validate_cli_input_file_nofollow,
    )
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .source_adapter import load_multi_source_manifest

    manifest_path, index_root, profile_path, source_manifests, video_cfg_path = (
        _validate_build_server_paths(
            args, _validate_cli_input_file_nofollow, _validate_cli_dir_nofollow,
        )
    )

    from .trusted_discovery_context import (
        load_trusted_video_config,
        resolve_process_local_real_eg2_bundle,
        validate_real_eg2_startup_flags,
    )

    from .actual_pilot_search_transport import (
        build_actual_pilot_video_search_handler,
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
        runtime, _ = _product_runtime(argparse.Namespace(
            fake_embedder=True, model_profile_json=profile_path, model_root=None,
            model_identity=None, model_revision=None, weights_sha256=None,
            pilot_authorization=None, output_root=None,
            image_reference_mode=False,
        ), index_operation=False)
    resolved_video_reference_context = (
        video_reference_context
        if video_reference_context is not None
        else getattr(args, "video_reference_context", None)
    )
    if (resolved_video_reference_context is None and real_eg2_cfg is None
            and legacy_fake_embedder and getattr(runtime, "fake", False)):
        resolved_video_reference_context = _load_cli_video_reference_context()
    active_generation_spec = None
    semantic_space = runtime.semantic_space
    video_config = (
        load_trusted_video_config(video_cfg_path, real_eg2_runtime=real_video_runtime)
        if video_cfg_path
        else None
    )
    from .video_reference_session import VideoReferenceSessionHistory

    video_session_history = VideoReferenceSessionHistory()
    session_history: dict[str, dict[str, object]] = {}
    handlers = build_product_handlers(
        video_config=video_config,
        hybrid_runtime=hybrid_runtime,
        index_root=index_root,
        manifest=load_multi_source_manifest(manifest_path),
        runtime=runtime,
        semantic_space=semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
        expected_attestation_sha256=getattr(args, "expected_attestation_sha256", None),
        allow_verified_multi_occurrence_attribution=bool(
            getattr(args, "attribute_verified_occurrences", False)
        ),
        source_manifest_paths=source_manifests,
        hybrid_config_path=getattr(args, "hybrid_config_json", None),
        visual_rag_config=getattr(args, "visual_rag_config_json", None),
        image_reference_config=getattr(args, "image_reference_config_json", None),
        active_generation_spec=active_generation_spec,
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
        handlers, session_transport=_SUPPORTED_HISTORY_TRANSPORT,
        personal_local_search_session=personal_local_search_session,
        personal_local_library_search_session=personal_local_library_search_session,
        actual_pilot_retrieval_session=actual_pilot_retrieval_session,
        session_history=session_history,
        video_reference_session_history=video_session_history,
    )


def _open_personal_local_library_search_from_transport_args(args: object):
    """Compatibility wrapper for the shared reopen-only transport opener."""
    try:
        from .personal_local_search_transport import (
            open_personal_local_library_search_from_transport_args,
        )
    except ModuleNotFoundError as exc:
        if exc.name not in {
            "vip_fvs.personal_local_search_transport",
            "personal_local_search_transport",
        }:
            raise
        lib_fields = (
            "personal_local_library_search_authorization_record",
            "expected_personal_local_library_search_authorization_sha256",
            "personal_local_library_model_root",
            "personal_local_library_model_revision",
            "personal_local_library_weights_sha256",
            "personal_local_library_processor_digest",
            "personal_local_model_owner_socket",
            "personal_local_model_owner_release_json",
        )
        if all(getattr(args, name, None) is None for name in lib_fields):
            return None, None
        raise

    return open_personal_local_library_search_from_transport_args(args)


async def _serve(server: Server) -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--index-root", required=True)
    parser.add_argument("--fake-embedder", action="store_true", default=False,
                        help="require deterministic synthetic runtime; models are never loaded")
    parser.add_argument("--real-eg2-model-root", default=None)
    parser.add_argument("--real-eg2-receipt-json", default=None)
    parser.add_argument("--expected-real-eg2-receipt-sha256", default=None)
    parser.add_argument("--model-profile-json",
                        help="trusted local synthetic profile used to bind the index")
    parser.add_argument("--source-manifest-json", action="append", default=[])
    parser.add_argument("--attribute-verified-occurrences", action="store_true", default=False)
    parser.add_argument("--expected-attestation-sha256", default=None)
    parser.add_argument("--hybrid-config-json", default=None)
    parser.add_argument("--image-reference-config-json", default=None)
    parser.add_argument("--video-config-json", default=None)
    parser.add_argument("--visual-rag-config-json", default=None)
    try:
        from .local_v2_session import add_local_v2_startup_arguments, open_local_v2_from_transport_args
    except ModuleNotFoundError as exc:
        if exc.name not in {"vip_fvs.local_v2_session", "local_v2_session"}:
            raise

        def add_local_v2_startup_arguments(p: object) -> None:
            p.add_argument("--local-v2-selected", action="store_true", default=False)
            p.add_argument("--local-v2-config", default=None)
            p.add_argument("--expected-local-v2-config-sha256", default=None)

        def open_local_v2_from_transport_args(parsed: object):
            if (
                not getattr(parsed, "local_v2_selected", False)
                and getattr(parsed, "local_v2_config", None) is None
                and getattr(parsed, "expected_local_v2_config_sha256", None) is None
            ):
                return None
            raise ModuleNotFoundError("No module named 'vip_fvs.local_v2_session'", name="vip_fvs.local_v2_session")

    try:
        from .personal_local_search_transport import (
            add_personal_local_library_search_startup_arguments,
            add_personal_local_search_startup_arguments,
            open_personal_local_search_from_transport_args,
        )
    except ModuleNotFoundError as exc:
        if exc.name not in {
            "vip_fvs.personal_local_search_transport",
            "personal_local_search_transport",
        }:
            raise

        def add_personal_local_search_startup_arguments(p: object) -> None:
            p.add_argument("--personal-local-search-session-authorization", default=None)
            p.add_argument("--expected-personal-local-search-session-authorization-sha256", default=None)
            p.add_argument("--personal-local-search-startup", default=None)
            p.add_argument("--personal-local-search-completion", default=None)

        def add_personal_local_library_search_startup_arguments(p: object) -> None:
            p.add_argument("--personal-local-library-search-authorization-record", default=None)
            p.add_argument("--expected-personal-local-library-search-authorization-sha256", default=None)
            p.add_argument("--personal-local-library-model-root", default=None)
            p.add_argument("--personal-local-library-model-revision", default=None)
            p.add_argument("--personal-local-library-weights-sha256", default=None)
            p.add_argument("--personal-local-library-processor-digest", default=None)
            p.add_argument("--personal-local-model-owner-socket", default=None)
            p.add_argument("--personal-local-model-owner-release-json", default=None)

        def open_personal_local_search_from_transport_args(parsed: object):
            fields = (
                "personal_local_search_session_authorization",
                "expected_personal_local_search_session_authorization_sha256",
                "personal_local_search_startup",
                "personal_local_search_completion",
            )
            if all(getattr(parsed, name, None) is None for name in fields):
                return None
            raise ModuleNotFoundError(
                "No module named 'vip_fvs.personal_local_search_transport'",
                name="vip_fvs.personal_local_search_transport",
            )

    from .actual_pilot_search_transport import (
        add_actual_pilot_retrieval_startup_arguments,
        open_actual_pilot_retrieval_from_transport_args,
    )
    add_local_v2_startup_arguments(parser)
    add_personal_local_search_startup_arguments(parser)
    add_personal_local_library_search_startup_arguments(parser)
    add_actual_pilot_retrieval_startup_arguments(parser)
    args = parser.parse_args(argv)
    local_v2_session = None
    personal_local_search_session = None
    personal_local_library_search_session = None
    actual_pilot_retrieval_session = None
    try:
        local_v2_session = open_local_v2_from_transport_args(args)
        personal_local_search_session = open_personal_local_search_from_transport_args(args)
        (personal_local_library_search_session,
         personal_local_library_search_executor) = _open_personal_local_library_search_from_transport_args(args)
        actual_pilot_retrieval_session = open_actual_pilot_retrieval_from_transport_args(args)
        asyncio.run(_serve(_build_server(
            args, local_v2_session=local_v2_session,
            personal_local_search_session=personal_local_search_session,
            personal_local_library_search_session=personal_local_library_search_session,
            personal_local_library_search_executor=personal_local_library_search_executor,
            actual_pilot_retrieval_session=actual_pilot_retrieval_session,
        )))
        return 0
    except Exception:
        sys.stderr.write("MCP_SERVER_STARTUP_FAILED\n")
        sys.stderr.flush()
        return 2
    finally:
        if local_v2_session is not None:
            local_v2_session.close()
        if personal_local_search_session is not None:
            personal_local_search_session.close()
        if personal_local_library_search_session is not None:
            personal_local_library_search_session.close()
        if actual_pilot_retrieval_session is not None:
            actual_pilot_retrieval_session.close()


if __name__ == "__main__":
    raise SystemExit(main())
