"""Schema-driven structural validation for strict MCP tool input schemas."""
from __future__ import annotations

import json
import re
from typing import Any


def _matches_enum(spec: dict[str, Any], value: object) -> bool:
    allowed = spec.get("enum")
    if allowed is None:
        return True
    return any(type(value) is type(item) and value == item for item in allowed)


def _matches_pattern(pattern: str, value: str) -> bool:
    if pattern.startswith("^") and pattern.endswith("$"):
        return re.fullmatch(pattern[1:-1], value) is not None
    return re.search(pattern, value) is not None


def _valid_string_bounds(spec: dict[str, Any], value: str) -> bool:
    min_len = spec.get("minLength")
    max_len = spec.get("maxLength")
    if min_len is not None and len(value) < min_len:
        return False
    return max_len is None or len(value) <= max_len


def _valid_string(spec: dict[str, Any], value: object) -> bool:
    if type(value) is not str or not _valid_string_bounds(spec, value):
        return False
    pattern = spec.get("pattern")
    if pattern is not None and not _matches_pattern(pattern, value):
        return False
    return _matches_enum(spec, value)


def _valid_integer_bounds(spec: dict[str, Any], value: int) -> bool:
    minimum = spec.get("minimum")
    maximum = spec.get("maximum")
    if minimum is not None and value < minimum:
        return False
    return maximum is None or value <= maximum


def _valid_integer(spec: dict[str, Any], value: object) -> bool:
    if type(value) is not int or not _valid_integer_bounds(spec, value):
        return False
    return _matches_enum(spec, value)


def _valid_boolean(spec: dict[str, Any], value: object) -> bool:
    return type(value) is bool and _matches_enum(spec, value)


def _unique_item_key(item: object) -> str:
    return f"{type(item).__name__}:{json.dumps(item, sort_keys=True, separators=(',', ':'))}"


def _has_unique_items(items: list[object]) -> bool:
    keys = [_unique_item_key(item) for item in items]
    return len(set(keys)) == len(keys)


def _valid_array_bounds(spec: dict[str, Any], value: list[object]) -> bool:
    min_items = spec.get("minItems")
    max_items = spec.get("maxItems")
    if min_items is not None and len(value) < min_items:
        return False
    return max_items is None or len(value) <= max_items


def _valid_array(spec: dict[str, Any], value: object) -> bool:
    if type(value) is not list or not _valid_array_bounds(spec, value):
        return False
    if spec.get("uniqueItems") is True and not _has_unique_items(value):
        return False
    item_spec = spec.get("items")
    return item_spec is None or all(validate_schema_value(item_spec, item) for item in value)


def _valid_object_keys(spec: dict[str, Any], value: dict[str, Any]) -> bool:
    props = spec.get("properties", {})
    if spec.get("additionalProperties") is False and (set(value) - set(props)):
        return False
    return set(spec.get("required", ())).issubset(value)


def _valid_object(spec: dict[str, Any], value: object) -> bool:
    if type(value) is not dict or not _valid_object_keys(spec, value):
        return False
    props = spec.get("properties", {})
    return all(validate_schema_value(props[key], item) for key, item in value.items() if key in props)


_TYPE_VALIDATORS = {
    "string": _valid_string,
    "integer": _valid_integer,
    "boolean": _valid_boolean,
    "array": _valid_array,
    "object": _valid_object,
}


def validate_schema_value(spec: dict[str, Any], value: object) -> bool:
    """Validate a JSON value structurally against a strict JSON Schema node."""
    validator = _TYPE_VALIDATORS.get(spec.get("type"))
    return validator is not None and validator(spec, value)
