"""Primitive validators, constants, and digest helpers for retrieval authorization."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Mapping, Sequence


class RetrievalAuthorizationError(ValueError):
    """Raised when a retrieval authorization cannot be proven valid."""


RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION = "vip_fvs.retrieval_authorization.v1"
ALLOWED_RETRIEVAL_STAGES = frozenset({"query"})
FORBIDDEN_RETRIEVAL_STAGES = frozenset({
    "BUILD",
    "build",
    "decode",
    "embed",
    "index",
    "probe",
    "refine",
    "render",
    "export",
})

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_RFC3339_DATETIME = re.compile(
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})$"
)


def _fail(code: str) -> RetrievalAuthorizationError:
    return RetrievalAuthorizationError(code)


def same_path(left: Path, right: Path) -> bool:
    return Path(left).expanduser().resolve(strict=False) == Path(right).expanduser().resolve(strict=False)


def absolute_path(value: Any, field: str) -> Path:
    if not isinstance(value, str) or not value:
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
    if "\x00" in value:
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
    path = Path(value)
    if not path.is_absolute():
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_MUST_BE_ABSOLUTE")
    return path


def non_empty_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
    return value


def sha256_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
    return value


def is_sha256_hex(value: Any) -> bool:
    return isinstance(value, str) and bool(_SHA256.fullmatch(value))


def is_tz_aware(instant: datetime) -> bool:
    return instant.tzinfo is not None and instant.utcoffset() is not None


def parse_rfc3339(value: Any) -> datetime:
    if not isinstance(value, str) or not _RFC3339_DATETIME.fullmatch(value):
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRY_INVALID")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRY_INVALID") from exc
    if not is_tz_aware(parsed):
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRY_INVALID")
    return parsed


def _canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def compute_index_digest(index_root: str | Path) -> str:
    """Compute the canonical SHA-256 digest of a resolved local index root."""
    return _canonical_sha256(str(Path(index_root).resolve()))


def compute_query_digest(query: str | Sequence[str]) -> str:
    """Compute the canonical SHA-256 digest of a query string or query batch."""
    if isinstance(query, str):
        return _canonical_sha256(query)
    texts = [str(item) for item in query]
    return _canonical_sha256(texts[0] if len(texts) == 1 else texts)


def compute_retrieval_record_digest(record: Mapping[str, Any]) -> str:
    """Compute the deterministic SHA-256 record_digest over a canonical body."""
    return _canonical_sha256({key: value for key, value in record.items() if key != "record_digest"})


def _is_valid_stage(stage: Any) -> bool:
    return isinstance(stage, str) and bool(stage.strip())


def _validate_stage_entries(stages: Sequence[Any]) -> None:
    if not stages or not all(_is_valid_stage(s) for s in stages):
        raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_INVALID")
    if len(set(stages)) != len(stages):
        raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_DUPLICATED")


def validate_stages(stages: Sequence[Any]) -> tuple[str, ...]:
    _validate_stage_entries(stages)
    stage_set = set(stages)
    if stage_set & FORBIDDEN_RETRIEVAL_STAGES:
        raise _fail("RETRIEVAL_AUTHORIZATION_BUILD_STAGE_FORBIDDEN")
    if stage_set != ALLOWED_RETRIEVAL_STAGES:
        raise _fail("RETRIEVAL_AUTHORIZATION_OPERATION_SCOPE_MISMATCH")
    return tuple(stages)


def validate_path_attr(value: Any, field: str) -> None:
    if not isinstance(value, Path) or not value.is_absolute():
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_MUST_BE_ABSOLUTE")
    if "\x00" in os.fspath(value):
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
