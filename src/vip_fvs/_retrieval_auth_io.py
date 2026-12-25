"""Private I/O, parsing, and primitive validation helpers for retrieval authorization."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import stat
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

_REQUIRED_FIELDS = frozenset({
    "schema_version",
    "authorization_id",
    "purpose",
    "index_root",
    "index_digest",
    "generation_id",
    "model_root",
    "model_identity",
    "model_revision",
    "weights_sha256",
    "semantic_space_id",
    "allowed_stages",
    "local_only",
    "revoked",
    "expires_at",
    "policy_digest",
    "scope_digest",
    "record_digest",
})
_OPTIONAL_FIELDS = frozenset({"manifest_digest", "query_digest"})
_ALL_FIELDS = _REQUIRED_FIELDS | _OPTIONAL_FIELDS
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


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")
        result[key] = value
    return result


def compute_index_digest(index_root: str | Path) -> str:
    """Compute the canonical SHA-256 digest of a resolved local index root."""
    resolved = str(Path(index_root).resolve())
    return hashlib.sha256(
        json.dumps(resolved, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def compute_query_digest(query: str | Sequence[str]) -> str:
    """Compute the canonical SHA-256 digest of a query string or query batch."""
    if isinstance(query, str):
        payload: Any = query
    else:
        texts = [str(item) for item in query]
        payload = texts[0] if len(texts) == 1 else texts
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def compute_retrieval_record_digest(record: Mapping[str, Any]) -> str:
    """Compute the deterministic SHA-256 record_digest over a canonical body."""
    body = {key: value for key, value in record.items() if key != "record_digest"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _is_valid_stage(stage: Any) -> bool:
    return isinstance(stage, str) and bool(stage.strip())


def _validate_stage_entries(stages: Sequence[Any]) -> None:
    if not stages or not all(_is_valid_stage(stage) for stage in stages):
        raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_INVALID")
    if len(set(stages)) != len(stages):
        raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_DUPLICATED")


def _validate_stage_membership(stages: Sequence[Any]) -> None:
    stage_set = set(stages)
    if stage_set & FORBIDDEN_RETRIEVAL_STAGES:
        raise _fail("RETRIEVAL_AUTHORIZATION_BUILD_STAGE_FORBIDDEN")
    if stage_set != ALLOWED_RETRIEVAL_STAGES:
        raise _fail("RETRIEVAL_AUTHORIZATION_OPERATION_SCOPE_MISMATCH")


def validate_stages(stages: Sequence[Any]) -> tuple[str, ...]:
    _validate_stage_entries(stages)
    _validate_stage_membership(stages)
    return tuple(stages)


def validate_path_attr(value: Any, field: str) -> None:
    if not isinstance(value, Path) or not value.is_absolute():
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_MUST_BE_ABSOLUTE")
    if "\x00" in os.fspath(value):
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")


def _lstat_regular_file(path: Path) -> os.stat_result:
    if "\x00" in os.fspath(path):
        raise _fail("RETRIEVAL_AUTHORIZATION_PATH_INVALID")
    try:
        return path.lstat()
    except FileNotFoundError as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_REQUIRED") from exc
    except OSError as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_UNREADABLE") from exc


def _validate_regular_file_nofollow(path: Path) -> None:
    info = _lstat_regular_file(path)
    if stat.S_ISLNK(info.st_mode):
        raise _fail("RETRIEVAL_AUTHORIZATION_SYMLINK_REFUSED")
    if not stat.S_ISREG(info.st_mode):
        raise _fail("RETRIEVAL_AUTHORIZATION_NOT_REGULAR_FILE")
    if info.st_nlink != 1:
        raise _fail("RETRIEVAL_AUTHORIZATION_HARDLINK_REFUSED")


def read_authorization_mapping(candidate: Path) -> Mapping[str, Any]:
    _validate_regular_file_nofollow(candidate)
    try:
        raw = json.loads(candidate.read_text(encoding="utf-8"), object_pairs_hook=_unique_json_object)
    except RetrievalAuthorizationError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_UNREADABLE") from exc
    if not isinstance(raw, Mapping):
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")
    return raw


def _reject_legacy_build_payload(raw: Mapping[str, Any]) -> None:
    if "source_path" in raw or "source_sha256" in raw:
        raise _fail("RETRIEVAL_AUTHORIZATION_BUILD_TOKEN_FORBIDDEN")


def validate_raw_envelope(raw: Mapping[str, Any]) -> None:
    _reject_legacy_build_payload(raw)
    if raw.get("schema_version") != RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION:
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")
    keys = set(raw)
    if not _REQUIRED_FIELDS.issubset(keys) or not keys.issubset(_ALL_FIELDS):
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")


def validate_raw_flags_and_stages(raw: Mapping[str, Any]) -> tuple[str, ...]:
    if type(raw.get("revoked")) is not bool:
        raise _fail("RETRIEVAL_AUTHORIZATION_REVOCATION_FLAG_INVALID")
    if type(raw.get("local_only")) is not bool or raw.get("local_only") is not True:
        raise _fail("RETRIEVAL_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
    stages = raw.get("allowed_stages")
    if not isinstance(stages, list):
        raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_INVALID")
    return validate_stages(stages)


def verify_raw_record_digest(raw: Mapping[str, Any]) -> str:
    supplied_digest = sha256_str(raw.get("record_digest"), "record_digest")
    if supplied_digest != compute_retrieval_record_digest(raw):
        raise _fail("RETRIEVAL_AUTHORIZATION_RECORD_DIGEST_MISMATCH")
    return supplied_digest


def extract_optional_sha256(raw: Mapping[str, Any], field: str) -> str | None:
    if field not in raw:
        return None
    value = raw.get(field)
    if value is None:
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
    return sha256_str(value, field)


def check_index_root_directory(root_path: Path) -> None:
    """Refuse symlinks and non-directories for an existing index root path."""
    try:
        root_lstat = root_path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(root_lstat.st_mode):
        raise ValueError("INDEX_ROOT_SYMLINK_REFUSED")
    if not stat.S_ISDIR(root_lstat.st_mode):
        raise ValueError("INDEX_ROOT_NOT_DIRECTORY")
