"""Offset pagination and serialized byte-budget helpers for Personal MCP tools."""
from __future__ import annotations

import json
from typing import Any

DEFAULT_LIBRARY_LIST_LIMIT = 50
MAX_LIBRARY_LIST_LIMIT = 100
PERSONAL_MCP_MAX_RESPONSE_BYTES = 64 * 1024
_TRIMMABLE_KEYS = ("hits", "libraries")


def encode_json_text(value: object) -> str:
    """Serialize a JSON payload with compact separators and strict finite numbers."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def validate_offset(offset: object, *, error_code: str = "LIBRARY_QUERY_INVALID") -> int:
    """Validate a non-negative integer pagination offset (rejecting booleans)."""
    if type(offset) is not int or offset < 0:
        raise ValueError(error_code)
    return offset


def validate_pagination_args(
    limit: object,
    offset: object,
    *,
    max_limit: int = MAX_LIBRARY_LIST_LIMIT,
    error_code: str = "BRIDGE_ARGUMENTS_INVALID",
) -> tuple[int, int]:
    """Validate integer pagination limit and offset bounds (rejecting booleans)."""
    if type(limit) is not int or not 1 <= limit <= max_limit:
        raise ValueError(error_code)
    validate_offset(offset, error_code=error_code)
    return limit, offset


def paginate_items(items: list[Any], *, limit: int, offset: int) -> tuple[list[Any], int, bool]:
    """Slice a deterministic sequence by offset/limit and compute total and has_more."""
    total = len(items)
    page = list(items[offset:offset + limit])
    has_more = offset + len(page) < total
    return page, total, has_more


def _find_trimmable_key(payload: dict[str, Any]) -> str | None:
    for key in _TRIMMABLE_KEYS:
        if isinstance(payload.get(key), list):
            return key
    return None


def _truncated_candidate(payload: dict[str, Any], key: str, items: list[Any]) -> dict[str, Any]:
    candidate = dict(payload)
    candidate[key] = items
    candidate["truncated"] = True
    if "has_more" in candidate:
        candidate["has_more"] = True
    return candidate


def _utf8_len(text: str) -> int:
    return len(text.encode("utf-8"))


def _trim_to_budget(payload: dict[str, Any], key: str, max_bytes: int) -> str | None:
    items = payload[key]
    empty_text = encode_json_text(_truncated_candidate(payload, key, []))
    if _utf8_len(empty_text) > max_bytes:
        return None
    low = 0
    high = len(items) - 1
    best_text = empty_text
    while low < high:
        mid = (low + high + 1) // 2
        candidate_text = encode_json_text(_truncated_candidate(payload, key, items[:mid]))
        if _utf8_len(candidate_text) <= max_bytes:
            low = mid
            best_text = candidate_text
        else:
            high = mid - 1
    return best_text


def fit_personal_mcp_payload(
    payload: dict[str, Any],
    *,
    max_bytes: int = PERSONAL_MCP_MAX_RESPONSE_BYTES,
) -> tuple[str | None, bool]:
    """Fit a Personal MCP payload within max_bytes, trimming trailing items if needed."""
    if type(max_bytes) is not int or max_bytes <= 0:
        return None, True
    encoded = encode_json_text(payload)
    if _utf8_len(encoded) <= max_bytes:
        return encoded, False
    key = _find_trimmable_key(payload)
    if key is None:
        return None, True
    return _trim_to_budget(payload, key, max_bytes), True
