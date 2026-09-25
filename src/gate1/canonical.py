"""Canonical JSON, JSONL, and digest helpers."""

import hashlib
import json
import math
from collections.abc import Mapping
from typing import Any

from .errors import ErrorCode, Gate1Error


def canonical_json_bytes(value: object) -> bytes:
    """Serialize JSON-compatible values as sorted, compact UTF-8 bytes."""
    def validate(item: object) -> None:
        if item is None or isinstance(item, (str, bool, int)):
            return
        if isinstance(item, float):
            if not math.isfinite(item):
                raise ValueError("non-finite numbers are not canonical JSON")
            return
        if isinstance(item, Mapping):
            if any(not isinstance(key, str) for key in item):
                raise ValueError("JSON object keys must be strings")
            for child in item.values():
                validate(child)
            return
        if isinstance(item, list):
            for child in item:
                validate(child)
            return
        raise ValueError(f"unsupported JSON value: {type(item).__name__}")

    try:
        validate(value)
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise Gate1Error(ErrorCode.NON_CANONICAL_VALUE, str(exc)) from exc


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate object key: {key}")
        result[key] = value
    return result


def canonical_json_loads(data: bytes | str) -> Any:
    """Parse JSON while rejecting duplicate keys and non-string object keys."""
    try:
        if isinstance(data, bytes):
            data = data.decode("utf-8", errors="strict")
        value = json.loads(
            data,
            object_pairs_hook=_unique_object,
            parse_constant=lambda token: (_ for _ in ()).throw(ValueError(f"invalid constant: {token}")),
        )
        # Round-trip catches noncanonical spacing/order/escapes and unsupported values.
        if canonical_json_bytes(value) != data.encode("utf-8"):
            raise ValueError("JSON bytes are not canonical")
        return value
    except (json.JSONDecodeError, TypeError, ValueError, UnicodeError) as exc:
        raise Gate1Error(ErrorCode.NON_CANONICAL_VALUE, str(exc)) from exc


def canonical_jsonl_bytes(rows: object) -> bytes:
    """Encode an iterable of values as one canonical JSON value per LF row."""
    try:
        return b"".join(canonical_json_bytes(row) + b"\n" for row in rows)  # type: ignore[union-attr]
    except TypeError as exc:
        raise Gate1Error(ErrorCode.NON_CANONICAL_VALUE, str(exc)) from exc


def parse_canonical_jsonl(data: bytes) -> list[Any]:
    """Parse canonical JSONL with exactly one LF-terminated value per row."""
    if not data or b"\r" in data or not data.endswith(b"\n"):
        raise Gate1Error(ErrorCode.NON_CANONICAL_VALUE, "JSONL must contain LF-terminated rows only")
    lines = data[:-1].split(b"\n")
    if any(not line for line in lines):
        raise Gate1Error(ErrorCode.NON_CANONICAL_VALUE, "JSONL contains a blank row")
    return [canonical_json_loads(line) for line in lines]


def sha256_hex(value: object) -> str:
    """Return SHA-256 of the canonical bytes for a JSON-compatible value."""
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()
