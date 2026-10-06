"""Strict JSON byte parsing before schema validation or canonicalization."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class StrictJSONError(ValueError):
    code: str
    offset: int | None = None


def parse_json_bytes(raw: bytes) -> object:
    if not isinstance(raw, bytes):
        raise TypeError("raw JSON input must be bytes")
    if raw.startswith(b"\xef\xbb\xbf"):
        raise StrictJSONError("UTF8_BOM")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise StrictJSONError("INVALID_UTF8", exc.start) from exc

    def pairs(items: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in items:
            if key in result:
                raise StrictJSONError("DUPLICATE_KEY")
            result[key] = value
        return result

    def constant(_value: str) -> object:
        raise StrictJSONError("NONFINITE_NUMBER")

    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_constant=constant)
    except StrictJSONError:
        raise
    except json.JSONDecodeError as exc:
        raise StrictJSONError("MALFORMED_JSON", exc.pos) from exc
    if _has_nonfinite(value):
        raise StrictJSONError("NONFINITE_NUMBER")
    return value


def _has_nonfinite(value: object) -> bool:
    if isinstance(value, float):
        return not math.isfinite(value)
    if isinstance(value, dict):
        return any(_has_nonfinite(v) for v in value.values())
    if isinstance(value, list):
        return any(_has_nonfinite(v) for v in value)
    return False
