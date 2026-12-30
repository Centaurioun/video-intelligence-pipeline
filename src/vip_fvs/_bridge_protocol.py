"""Protocol constants, allowlisted operation schemas, and JSON-Lines framing for Bridge."""
from __future__ import annotations

import json
import math
import re
import sys
from decimal import Decimal
from typing import Any, BinaryIO

PROTOCOL_VERSION = 1
MAX_LINE_BYTES = 65_536
_DEFAULT_VISUAL_RAG_MAX_BYTES = 4 * 1024 * 1024
_MAX_MEDIA_IMAGE_BYTES = 40 * 1024

_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z", re.ASCII)
_ERROR_CODE_PATTERN = re.compile(r"[A-Z0-9_]{1,64}\Z")
_HEX_LOWER_CHARS = frozenset("0123456789abcdef")
_ENVELOPE_KEYS = frozenset({"protocol_version", "request_id", "operation", "arguments"})
_RESPONSE_KEYS = frozenset({"protocol_version", "request_id", "status", "result"})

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

_OPERATION_FIELDS: dict[str, set[str]] = {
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
}

_REQUIRED_OPERATION_FIELDS: dict[str, set[str]] = {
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
    "source_playback": _DETAIL_FIELDS,
    "cached_preview": _CACHED_PREVIEW_FIELDS,
    "similarity": {"candidate_ref", "mode"},
    "source_identity_playback": {"occurrence_id"},
    "cached_preview_identity": {"occurrence_id", "preview_kind"},
    "collection_detail": {"collection_id"},
    "collection_create": {"title"},
    "collection_seek_request": {"collection_id", "selection_id"},
    "collection_rename": {"collection_id", "title"},
    "collection_add_candidate": {"collection_id", "candidate_ref"},
    "collection_remove_selection": {"collection_id", "selection_id"},
    "collection_add_window": {"collection_id", "hit"},
    "collection_list_references": {"collection_id"},
    "collection_remove_window": {"collection_id", "selection_id"},
    "library": set(),
    "collection_list": set(),
    "index_manager": set(),
    "index_manager_reconcile": set(),
    "media_accept_snapshot": _MEDIA_SNAPSHOT_FIELDS,
    "media_catalog": _MEDIA_CATALOG_FIELDS,
    "media_manifest": _MEDIA_MANIFEST_FIELDS,
    "media_image": _MEDIA_IMAGE_FIELDS,
    "media_status": _MEDIA_STATUS_FIELDS,
}

_VALID_HANDLER_STATUSES = frozenset({
    "OK", "NO_MATCH", "HYBRID", "DENSE_ONLY", "SPARSE_ONLY", "ABSTAIN", "ERROR", "UNAVAILABLE",
})
_STATUS_NORMALIZATION = {
    "HYBRID": "OK",
    "DENSE_ONLY": "OK",
    "SPARSE_ONLY": "OK",
    "ABSTAIN": "NO_MATCH",
}
_PERSONAL_LIBRARY_RESULT_KEYS = frozenset({
    "query_id", "snapshot_sha256", "query_sha256", "compatibility_sha256", "hits",
})
_MEDIA_OPERATION_ELIGIBILITY = {
    "media_status": "AVAILABLE",
    "media_catalog": "AVAILABLE",
    "media_manifest": "CONDITIONAL",
    "media_image": "CONDITIONAL",
    "media_prepare": "UNAVAILABLE",
}


def _is_hex64(value: object) -> bool:
    if type(value) is not str or len(value) != 64:
        return False
    return set(value) <= _HEX_LOWER_CHARS


def _is_nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _are_hex64_digests(values: tuple[object, ...]) -> bool:
    return all(_is_hex64(item) for item in values)


def _are_nonempty_strings(values: tuple[object, ...]) -> bool:
    return all(_is_nonempty_str(item) for item in values)


def _is_positive_int(value: object) -> bool:
    return type(value) is int and value >= 1


def _is_finite_score(value: object) -> bool:
    if type(value) not in (int, float):
        return False
    return math.isfinite(value)


def _structured_error_code(raw: str, fallback: str) -> str:
    code = raw.partition(":")[0]
    return code if _ERROR_CODE_PATTERN.fullmatch(code) is not None else fallback


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("BRIDGE_REQUEST_INVALID")
        value[key] = item
    return value


def _legacy_json_numbers(value: Any) -> Any:
    """Keep historical float decoding for pre-existing Bridge operations."""
    if type(value) is Decimal:
        return float(value)
    if type(value) is list:
        return [_legacy_json_numbers(item) for item in value]
    if type(value) is dict:
        return {key: _legacy_json_numbers(item) for key, item in value.items()}
    return value


def _validate_query_and_top_k(arguments: dict[str, Any], *, bounded: bool = False) -> tuple[str, int]:
    query = arguments.get("query")
    top_k = arguments.get("top_k", 10)
    if type(query) is not str or type(top_k) is not int:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if bounded and not (1 <= top_k <= 100):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return query, top_k


def _validate_ref_and_top_k(arguments: dict[str, Any], *, require_nonempty: bool = False) -> tuple[str, int]:
    reference_id = arguments.get("reference_id")
    top_k = arguments.get("top_k", 10)
    if type(reference_id) is not str or type(top_k) is not int:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if not (1 <= top_k <= 100):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if require_nonempty and not reference_id:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return reference_id, top_k


def _page_arguments(arguments: dict[str, Any]) -> dict[str, int]:
    limit, offset = arguments.get("limit", 50), arguments.get("offset", 0)
    if type(limit) is not int or type(offset) is not int:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return {"limit": limit, "offset": offset}


def _validate_operation_argument_keys(operation: str, arguments: dict[str, Any]) -> None:
    allowed_fields = _OPERATION_FIELDS[operation]
    required_fields = _REQUIRED_OPERATION_FIELDS[operation]
    if set(arguments) - allowed_fields or not (required_fields <= set(arguments)):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")


def _parse_request_envelope(
    line: bytes, *, max_line_bytes: int = MAX_LINE_BYTES,
) -> tuple[str, dict[str, Any]]:
    if not isinstance(line, bytes) or len(line) > max_line_bytes:
        raise ValueError("BRIDGE_REQUEST_TOO_LARGE")
    request = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_object, parse_float=Decimal)
    if type(request) is not dict or set(request) != _ENVELOPE_KEYS:
        raise ValueError("BRIDGE_REQUEST_INVALID")
    raw_id = request["request_id"]
    if type(raw_id) is not str or _REQUEST_ID.fullmatch(raw_id) is None:
        raise ValueError("BRIDGE_REQUEST_ID_INVALID")
    return raw_id, request


def _extract_validated_operation(
    allowed_operations: frozenset[str],
    raw_request: dict[str, Any],
    *,
    protocol_version: int = PROTOCOL_VERSION,
) -> tuple[str, dict[str, Any]]:
    raw_version = raw_request["protocol_version"]
    if type(raw_version) is not int or raw_version != protocol_version:
        raise ValueError("BRIDGE_PROTOCOL_VERSION_UNSUPPORTED")
    operation = raw_request["operation"]
    arguments = raw_request["arguments"]
    if type(operation) is str and operation not in _STRICT_JSON_OPERATIONS:
        arguments = _legacy_json_numbers(arguments)
    if type(operation) is not str or operation not in allowed_operations:
        raise ValueError("BRIDGE_OPERATION_UNSUPPORTED")
    if type(arguments) is not dict:
        raise ValueError("BRIDGE_OPERATION_UNSUPPORTED")
    return operation, arguments


def _normalize_handler_status(operation: str, result: dict[str, Any]) -> str:
    status = result.get("status")
    if status is None and operation == "search_personal_local_library":
        if set(result) == _PERSONAL_LIBRARY_RESULT_KEYS:
            status = "OK"
    if status not in _VALID_HANDLER_STATUSES:
        raise ValueError("BRIDGE_HANDLER_RESPONSE_INVALID")
    return _STATUS_NORMALIZATION.get(status, status)


def _build_error_envelope(
    request_id: str | None, code: str, *, protocol_version: int = PROTOCOL_VERSION,
) -> dict[str, Any]:
    return {
        "protocol_version": protocol_version,
        "request_id": request_id,
        "status": "ERROR",
        "error_code": code,
    }


def _encode_response_line(
    response: dict[str, Any],
    *,
    max_bytes: int = MAX_LINE_BYTES,
    default_line_limit: int = MAX_LINE_BYTES,
) -> bytes:
    try:
        encoded = json.dumps(
            response, ensure_ascii=False, allow_nan=False, separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError):
        encoded = json.dumps(
            _build_error_envelope(response.get("request_id"), "BRIDGE_INTERNAL_ERROR"),
            separators=(",", ":"),
        ).encode("utf-8")
    if len(encoded) + 1 > max_bytes:
        code = (
            "VISUAL_RAG_BUDGET_EXCEEDED"
            if max_bytes != default_line_limit
            else "BRIDGE_RESPONSE_TOO_LARGE"
        )
        encoded = json.dumps(
            _build_error_envelope(response.get("request_id"), code),
            separators=(",", ":"),
        ).encode("utf-8")
    return encoded + b"\n"


from dataclasses import dataclass


@dataclass(frozen=True)
class _StdioEndpoint:
    server: Any
    source: BinaryIO
    sink: BinaryIO
    max_line_bytes: int = MAX_LINE_BYTES


def _drain_unterminated_line(source: BinaryIO, line: bytes, max_line_bytes: int) -> bytes:
    while line and not line.endswith(b"\n"):
        line = source.readline(max_line_bytes + 1)
    return line


def _write_endpoint_unterminated_error(endpoint: _StdioEndpoint, line: bytes) -> bool:
    overlong = len(line) > endpoint.max_line_bytes
    if overlong:
        line = _drain_unterminated_line(endpoint.source, line, endpoint.max_line_bytes)
    code = "BRIDGE_REQUEST_TOO_LARGE" if overlong else "BRIDGE_REQUEST_INVALID"
    endpoint.sink.write(endpoint.server._encode(endpoint.server._error(None, code)))
    endpoint.sink.flush()
    return not line


def _write_unterminated_line_error(
    server: Any, source: BinaryIO, sink: BinaryIO, line: bytes,
) -> bool:
    return _write_endpoint_unterminated_error(
        _StdioEndpoint(server=server, source=source, sink=sink), line,
    )


def _process_stdio_line(endpoint: _StdioEndpoint, line: bytes) -> bool:
    if not line.endswith(b"\n"):
        return not _write_endpoint_unterminated_error(endpoint, line)
    if len(line) > endpoint.max_line_bytes:
        endpoint.sink.write(
            endpoint.server._encode(endpoint.server._error(None, "BRIDGE_REQUEST_TOO_LARGE"))
        )
        endpoint.sink.flush()
        return True
    endpoint.sink.write(endpoint.server.handle_line(line[:-1].removesuffix(b"\r")))
    endpoint.sink.flush()
    return True


def run_stdio_loop(
    server: Any,
    *,
    stdin: BinaryIO | None = None,
    stdout: BinaryIO | None = None,
    max_line_bytes: int = MAX_LINE_BYTES,
) -> None:
    """Serve bounded newline-terminated requests without writing diagnostics to stdout."""
    endpoint = _StdioEndpoint(
        server=server,
        source=stdin or sys.stdin.buffer,
        sink=stdout or sys.stdout.buffer,
        max_line_bytes=max_line_bytes,
    )
    while True:
        line = endpoint.source.readline(max_line_bytes + 1)
        if not line:
            return
        if not _process_stdio_line(endpoint, line):
            return
