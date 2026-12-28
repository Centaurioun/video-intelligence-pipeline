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


def _valid_bool(value: object) -> bool:
    return type(value) is bool


def _valid_str(value: object) -> bool:
    return type(value) is str


def _valid_non_negative_int(value: object) -> bool:
    return type(value) is int and value >= 0


def _valid_title(value: object) -> bool:
    if type(value) is not str:
        return False
    if not value.strip():
        return False
    return len(value) <= 100 and value.isprintable()


def _valid_folder(value: object) -> bool:
    return type(value) is str and bool(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value))


def _valid_english_query(value: object) -> bool:
    return _valid_query_argument(value) and bool(value.strip())


def _valid_similar_to(value: object) -> bool:
    if type(value) is not str:
        return False
    return len(value) == 32 and value.isalnum()


def _valid_reviewed_ref(item: object) -> bool:
    return type(item) is str and len(item) == 32


def _valid_reviewed_refs(value: object) -> bool:
    if type(value) is not list or not 1 <= len(value) <= 100:
        return False
    return all(map(_valid_reviewed_ref, value)) and len(set(value)) == len(value)


def _valid_seconds(value: object) -> bool:
    return type(value) is int and value in (30, 45)


def _valid_library_ids(value: object) -> bool:
    if type(value) is not list or not 1 <= len(value) <= 8:
        return False
    return all(map(_valid_id_argument, value)) and len(set(value)) == len(value)


def _valid_cursor(value: object) -> bool:
    if type(value) is not str or not value:
        return False
    return len(value.encode("utf-8")) <= _MAX_CURSOR_BYTES


_ARGUMENT_VALIDATORS: dict[str, Any] = {
    "metadata_filter": _valid_metadata_filter,
    "top_k": _valid_int_range(1, 100),
    "per_query_top_k": _valid_int_range(1, 100),
    "mode": _valid_enum_str(frozenset({"MOMENT", "VIDEO"})),
    "candidates": _valid_candidates_list,
    "include_images": _valid_bool,
    "compact": _valid_bool,
    "request_source_context_preview": _valid_str,
    "timestamp_ms": _valid_non_negative_int,
    "motion_peak": _valid_bool,
    "motion_offset_ms": _valid_int_range(0, 86400000),
    "max_frames": _valid_int_range(1, 4),
    "profile": _valid_enum_str(frozenset({"CARD", "SELECTED"})),
    "query": _valid_query_argument,
    "title": _valid_title,
    "collection_id": _valid_id_argument,
    "folder": _valid_folder,
    "job_id": _valid_id_argument,
    "english_query": _valid_english_query,
    "alternatives": _valid_int_range(1, 15),
    "diverse": _valid_bool,
    "similar_to": _valid_similar_to,
    "reviewed_refs": _valid_reviewed_refs,
    "seconds": _valid_seconds,
    "library_ids": _valid_library_ids,
    "limit": _valid_int_range(1, 100),
    "cursor": _valid_cursor,
}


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
