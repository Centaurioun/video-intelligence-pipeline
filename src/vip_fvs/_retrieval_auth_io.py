"""Private nofollow file I/O and raw JSON envelope validation for retrieval authorization."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
from typing import Any, Mapping

from ._retrieval_auth_primitives import (
    RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION,
    RetrievalAuthorizationError,
    _fail,
    compute_retrieval_record_digest,
    sha256_str,
    validate_stages,
)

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
_ALL_FIELDS = _REQUIRED_FIELDS | frozenset({"manifest_digest", "query_digest"})


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")
        result[key] = value
    return result


def _reject_nul_in_path(path: Path) -> None:
    if "\x00" in os.fspath(path):
        raise _fail("RETRIEVAL_AUTHORIZATION_PATH_INVALID")


def _lstat_regular_file(path: Path) -> os.stat_result:
    _reject_nul_in_path(path)
    try:
        return path.lstat()
    except FileNotFoundError as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_REQUIRED") from exc
    except OSError as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_UNREADABLE") from exc


def _require_regular_file_mode(mode: int) -> None:
    if stat.S_ISLNK(mode):
        raise _fail("RETRIEVAL_AUTHORIZATION_SYMLINK_REFUSED")
    if not stat.S_ISREG(mode):
        raise _fail("RETRIEVAL_AUTHORIZATION_NOT_REGULAR_FILE")


def _validate_regular_file_nofollow(path: Path) -> None:
    info = _lstat_regular_file(path)
    _require_regular_file_mode(info.st_mode)
    if info.st_nlink != 1:
        raise _fail("RETRIEVAL_AUTHORIZATION_HARDLINK_REFUSED")


def _load_json_text(candidate: Path) -> Any:
    try:
        return json.loads(candidate.read_text(encoding="utf-8"), object_pairs_hook=_unique_json_object)
    except RetrievalAuthorizationError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_UNREADABLE") from exc


def read_authorization_mapping(candidate: Path) -> Mapping[str, Any]:
    _validate_regular_file_nofollow(candidate)
    raw = _load_json_text(candidate)
    if not isinstance(raw, Mapping):
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")
    return raw


def _reject_legacy_build_payload(raw: Mapping[str, Any]) -> None:
    if "source_path" in raw or "source_sha256" in raw:
        raise _fail("RETRIEVAL_AUTHORIZATION_BUILD_TOKEN_FORBIDDEN")


def _require_schema_keys(raw: Mapping[str, Any]) -> None:
    keys = set(raw)
    if not _REQUIRED_FIELDS.issubset(keys) or not keys.issubset(_ALL_FIELDS):
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")


def validate_raw_envelope(raw: Mapping[str, Any]) -> None:
    _reject_legacy_build_payload(raw)
    if raw.get("schema_version") != RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION:
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")
    _require_schema_keys(raw)


def _validate_raw_bool_flags(raw: Mapping[str, Any]) -> None:
    if type(raw.get("revoked")) is not bool:
        raise _fail("RETRIEVAL_AUTHORIZATION_REVOCATION_FLAG_INVALID")
    if type(raw.get("local_only")) is not bool or raw.get("local_only") is not True:
        raise _fail("RETRIEVAL_AUTHORIZATION_LOCAL_ONLY_REQUIRED")


def validate_raw_flags_and_stages(raw: Mapping[str, Any]) -> tuple[str, ...]:
    _validate_raw_bool_flags(raw)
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


def _require_directory_mode(mode: int) -> None:
    if stat.S_ISLNK(mode):
        raise ValueError("INDEX_ROOT_SYMLINK_REFUSED")
    if not stat.S_ISDIR(mode):
        raise ValueError("INDEX_ROOT_NOT_DIRECTORY")


def check_index_root_directory(root_path: Path) -> None:
    """Refuse symlinks and non-directories for an existing index root path."""
    try:
        root_lstat = root_path.lstat()
    except FileNotFoundError:
        return
    _require_directory_mode(root_lstat.st_mode)
