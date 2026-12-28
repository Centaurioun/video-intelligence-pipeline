"""Validate MCP tool inputs before any handler or source lookup."""
from __future__ import annotations

import re
from typing import Any

from ._mcp_tool_schemas import (
    _FILTER_PROPERTIES,
    _ID_ARGUMENT_KEYS,
    _MAX_CURSOR_BYTES,
    _MAX_ID_BYTES,
    _MAX_QUERY_BYTES,
    _TOOL_SCHEMAS,
    _VISUAL_EVIDENCE_CANDIDATE_PROPERTIES,
    _VISUAL_EVIDENCE_CANDIDATE_REQUIRED,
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


def _valid_utf8_str(
    max_bytes: int,
    *,
    min_len: int = 0,
    require_non_blank: bool = False,
):
    def _check(value: object) -> bool:
        if type(value) is not str or len(value) < min_len:
            return False
        if require_non_blank and not value.strip():
            return False
        return len(value.encode("utf-8")) <= max_bytes

    return _check


def _valid_id_argument(value: object) -> bool:
    return _valid_utf8_str(_MAX_ID_BYTES, require_non_blank=True)(value)


def _valid_type(expected: type):
    return lambda value: type(value) is expected


def _valid_int_range(low: int, high: int | None = None):
    def _check(value: object) -> bool:
        if type(value) is not int or value < low:
            return False
        return high is None or value <= high

    return _check


def _valid_enum(expected: type, allowed: frozenset[Any]):
    return lambda value: type(value) is expected and value in allowed


def _valid_str_len(length: int, *, alnum: bool = False):
    def _check(value: object) -> bool:
        if type(value) is not str or len(value) != length:
            return False
        return not alnum or value.isalnum()

    return _check


def _valid_unique_list(min_len: int, max_len: int, item_validator: Any):
    def _check(value: object) -> bool:
        if type(value) is not list or not min_len <= len(value) <= max_len:
            return False
        return all(map(item_validator, value)) and len(set(value)) == len(value)

    return _check


def _valid_regex(pattern: str):
    compiled = re.compile(pattern)
    return lambda value: type(value) is str and bool(compiled.fullmatch(value))


def _valid_printable_title(max_len: int):
    def _check(value: object) -> bool:
        if type(value) is not str or not value.strip():
            return False
        return len(value) <= max_len and value.isprintable()

    return _check


def _build_argument_validators() -> dict[str, Any]:
    bool_validator = _valid_type(bool)
    return {
        "metadata_filter": _valid_metadata_filter,
        "top_k": _valid_int_range(1, 100),
        "per_query_top_k": _valid_int_range(1, 100),
        "mode": _valid_enum(str, frozenset({"MOMENT", "VIDEO"})),
        "candidates": _valid_candidates_list,
        "include_images": bool_validator,
        "compact": bool_validator,
        "request_source_context_preview": _valid_type(str),
        "timestamp_ms": _valid_int_range(0, None),
        "motion_peak": bool_validator,
        "motion_offset_ms": _valid_int_range(0, 86400000),
        "max_frames": _valid_int_range(1, 4),
        "profile": _valid_enum(str, frozenset({"CARD", "SELECTED"})),
        "query": _valid_utf8_str(_MAX_QUERY_BYTES),
        "title": _valid_printable_title(100),
        "collection_id": _valid_id_argument,
        "folder": _valid_regex(r"[A-Za-z0-9_-]{1,64}"),
        "job_id": _valid_id_argument,
        "english_query": _valid_utf8_str(_MAX_QUERY_BYTES, require_non_blank=True),
        "alternatives": _valid_int_range(1, 15),
        "diverse": bool_validator,
        "similar_to": _valid_str_len(32, alnum=True),
        "reviewed_refs": _valid_unique_list(1, 100, _valid_str_len(32)),
        "seconds": _valid_enum(int, frozenset({30, 45})),
        "library_ids": _valid_unique_list(1, 8, _valid_id_argument),
        "limit": _valid_int_range(1, 100),
        "cursor": _valid_utf8_str(_MAX_CURSOR_BYTES, min_len=1),
    }


_ARGUMENT_VALIDATORS: dict[str, Any] = _build_argument_validators()


def _valid_argument_value(key: str, value: object) -> bool:
    validator = _ARGUMENT_VALIDATORS.get(key)
    if validator is not None:
        return bool(validator(value))
    if key in _ID_ARGUMENT_KEYS:
        return _valid_id_argument(value)
    return type(value) is str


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
