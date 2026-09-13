"""Deterministic UTF-8 canonical JSON/JSONL serialization for Gate 1.

Adapted from the proven Gate-0 canonicalization idiom. This module is
self-contained and imports no Gate-0 runtime module.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Iterable, Mapping
from typing import Any


def _checked(value: Any, path: str = "$") -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"canonical JSON does not permit non-finite numbers at {path}")
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise ValueError(f"canonical JSON object keys must be strings at {path}")
        return {key: _checked(item, f"{path}.{key}") for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_checked(item, f"{path}[{index}]") for index, item in enumerate(value)]
    return value


def canonical_text(value: Any, *, trailing_lf: bool = True) -> str:
    """Canonical compact JSON text: sorted keys, UTF-8, no non-finite numbers."""
    body = json.dumps(
        _checked(value),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return body + ("\n" if trailing_lf else "")


def canonical_bytes(value: Any) -> bytes:
    """Canonical JSON object bytes, without a record/file terminator."""
    return canonical_text(value, trailing_lf=False).encode("utf-8")


def _record_id(row: Any) -> str:
    """Resolve the JSONL ordering key.

    Operation-result rows wrap a common envelope and an operation payload, so
    the canonical key lives at `envelope.record_id`. Every other JSONL row
    carries a top-level `record_id`.
    """
    if not isinstance(row, Mapping):
        raise ValueError("JSONL records must be JSON objects")
    candidate = row.get("record_id")
    if candidate is None:
        envelope = row.get("envelope")
        if isinstance(envelope, Mapping):
            candidate = envelope.get("record_id")
    if not isinstance(candidate, str) or not candidate:
        raise ValueError("JSONL records require a string record_id")
    return candidate


def canonical_jsonl(records: Iterable[Any]) -> str:
    """Canonical JSONL: one LF-terminated line per record, ordered by record_id."""
    rows = list(records)
    ids = [_record_id(row) for row in rows]
    if ids != sorted(ids):
        raise ValueError("JSONL records must be ordered by record_id")
    if len(set(ids)) != len(ids):
        raise ValueError("JSONL record_id values must be unique")
    return "".join(canonical_text(row) for row in rows)


def canonical_jsonl_bytes(records: Iterable[Any]) -> bytes:
    return canonical_jsonl(records).encode("utf-8")


def sha256_digest(value: Any) -> str:
    """Lowercase 64-hex SHA-256 digest over the canonical JSON bytes of `value`."""
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def sha256_digest_bytes(value: bytes) -> str:
    """Lowercase 64-hex SHA-256 digest over raw bytes."""
    return hashlib.sha256(value).hexdigest()
