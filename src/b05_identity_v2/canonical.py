"""Canonical JSON serialization and B05 v2 digest domains."""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence

DOMAINS = {
    "subject": "h3-b05:subject-identity:v2",
    "trust": "h3-b05:trust-root-record:v2",
    "license": "h3-b05:license-disposition-record:v2",
    "final_identity": "h3-b05:admission-candidate-identity:v2",
    "owner_attestation": "h3-b05:owner-attestation-record:v2",
    "gate_result": "h3-b05:admission-gate-result:v2",
    "aggregation": "h3-b05:admission-aggregation:v2",
    "processor_binding": "h3-b05:processor-binding:v1",
}


def _validate_finite(value: object) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("NONFINITE_NUMBER")
    if isinstance(value, Mapping):
        if not all(isinstance(key, str) for key in value):
            raise TypeError("JSON object keys must be strings")
        for nested in value.values():
            _validate_finite(nested)
    elif isinstance(value, (list, tuple)):
        for nested in value:
            _validate_finite(nested)
    elif value is not None and not isinstance(value, (str, int, float, bool)):
        raise TypeError(f"unsupported JSON value: {type(value).__name__}")


def canonical_json_bytes(value: object) -> bytes:
    _validate_finite(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def domain_digest(domain: str, value: object) -> str:
    try:
        domain_bytes = domain.encode("ascii", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError("digest domain must be ASCII") from exc
    if not domain_bytes or b"\x00" in domain_bytes:
        raise ValueError("digest domain must be a nonempty ASCII string without NUL")
    return hashlib.sha256(domain_bytes + b"\x00" + canonical_json_bytes(value)).hexdigest()


def record_digest(record_kind: str, value: object) -> str:
    try:
        domain = DOMAINS[record_kind]
    except KeyError as exc:
        raise ValueError(f"unsupported record kind: {record_kind}") from exc
    return domain_digest(domain, value)
