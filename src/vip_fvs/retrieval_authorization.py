"""Fail-closed RETRIEVAL authorization contract for local and multi-source queries.

The VIP operational trust architecture separates ``BUILD``, ``OUTPUT_ATTESTATION``,
and ``RETRIEVAL`` authority.  Single-source build tokens (``PilotAuthorization``)
bind one ``source_path`` and ``source_sha256`` and carry build stages such as
``decode``, ``embed``, and ``index``; they must never confer real-mode retrieval
authority.

This module defines the versioned ``RetrievalAuthorization`` artifact
(``vip_fvs.retrieval_authorization.v1``), its strict JSON loader, and its
fail-closed preflight and runtime enforcement gates.  Product code only reads and
validates owner-created retrieval authorizations; it never manufactures one.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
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
_REQUIRED_STRING_FIELDS = (
    "authorization_id",
    "purpose",
    "generation_id",
    "model_identity",
    "model_revision",
    "semantic_space_id",
)
_REQUIRED_DIGEST_FIELDS = (
    "index_digest",
    "weights_sha256",
    "policy_digest",
    "scope_digest",
    "record_digest",
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_RFC3339_DATETIME = re.compile(
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})$"
)


def _fail(code: str) -> RetrievalAuthorizationError:
    return RetrievalAuthorizationError(code)


def _same_path(left: Path, right: Path) -> bool:
    return Path(left).expanduser().resolve(strict=False) == Path(right).expanduser().resolve(strict=False)


def _absolute_path(value: Any, field: str) -> Path:
    if not isinstance(value, str) or not value:
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
    if "\x00" in value:
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
    path = Path(value)
    if not path.is_absolute():
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_MUST_BE_ABSOLUTE")
    return path


def _non_empty_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
    return value


def _sha256_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
    return value


def _is_tz_aware(instant: datetime) -> bool:
    return instant.tzinfo is not None and instant.utcoffset() is not None


def _parse_rfc3339(value: Any) -> datetime:
    if not isinstance(value, str) or not _RFC3339_DATETIME.fullmatch(value):
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRY_INVALID")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRY_INVALID") from exc
    if not _is_tz_aware(parsed):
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


def _validate_stages(stages: Sequence[Any]) -> tuple[str, ...]:
    _validate_stage_entries(stages)
    _validate_stage_membership(stages)
    return tuple(stages)


def _validate_path_attr(value: Any, field: str) -> None:
    if not isinstance(value, Path) or not value.is_absolute():
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_MUST_BE_ABSOLUTE")
    if "\x00" in os.fspath(value):
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")


def _validate_authorization_fields(auth: RetrievalAuthorization) -> None:
    if auth.schema_version != RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION:
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")
    for field in _REQUIRED_STRING_FIELDS:
        _non_empty_str(getattr(auth, field), field)
    for field in ("index_root", "model_root"):
        _validate_path_attr(getattr(auth, field), field)
    for field in _REQUIRED_DIGEST_FIELDS:
        _sha256_str(getattr(auth, field), field)


def _validate_authorization_flags(auth: RetrievalAuthorization) -> None:
    if not isinstance(auth.allowed_stages, tuple):
        raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_INVALID")
    _validate_stages(auth.allowed_stages)
    if type(auth.local_only) is not bool or auth.local_only is not True:
        raise _fail("RETRIEVAL_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
    if type(auth.revoked) is not bool:
        raise _fail("RETRIEVAL_AUTHORIZATION_REVOCATION_FLAG_INVALID")


def _validate_authorization_optionals(auth: RetrievalAuthorization) -> None:
    _parse_rfc3339(auth.expires_at)
    if auth.manifest_digest is not None:
        _sha256_str(auth.manifest_digest, "manifest_digest")
    if auth.query_digest is not None:
        _sha256_str(auth.query_digest, "query_digest")


@dataclass(frozen=True)
class RetrievalScope:
    """Execution scope verified against a ``RetrievalAuthorization``."""

    index_root: str | Path
    model_identity: str
    model_revision: str
    weights_sha256: str
    model_root: str | Path | None = None
    generation_id: str | None = None
    semantic_space_id: str | None = None
    manifest_digest: str | None = None
    require_manifest_digest: bool = False
    query: str | Sequence[str] | None = None


@dataclass(frozen=True)
class RetrievalAuthorization:
    """Versioned, generation-bound RETRIEVAL authorization for real-mode queries."""

    schema_version: str
    authorization_id: str
    purpose: str
    index_root: Path
    index_digest: str
    generation_id: str
    model_root: Path
    model_identity: str
    model_revision: str
    weights_sha256: str
    semantic_space_id: str
    allowed_stages: tuple[str, ...]
    local_only: bool
    revoked: bool
    expires_at: str
    policy_digest: str
    scope_digest: str
    record_digest: str
    manifest_digest: str | None = None
    query_digest: str | None = None

    def __post_init__(self) -> None:
        _validate_authorization_fields(self)
        _validate_authorization_flags(self)
        _validate_authorization_optionals(self)

    def canonical_body(self) -> dict[str, Any]:
        """Reconstruct the canonical JSON body without ``record_digest``."""
        body: dict[str, Any] = {
            "schema_version": self.schema_version,
            "authorization_id": self.authorization_id,
            "purpose": self.purpose,
            "index_root": str(self.index_root),
            "index_digest": self.index_digest,
            "generation_id": self.generation_id,
            "model_root": str(self.model_root),
            "model_identity": self.model_identity,
            "model_revision": self.model_revision,
            "weights_sha256": self.weights_sha256,
            "semantic_space_id": self.semantic_space_id,
            "allowed_stages": list(self.allowed_stages),
            "local_only": self.local_only,
            "revoked": self.revoked,
            "expires_at": self.expires_at,
            "policy_digest": self.policy_digest,
            "scope_digest": self.scope_digest,
        }
        if self.manifest_digest is not None:
            body["manifest_digest"] = self.manifest_digest
        if self.query_digest is not None:
            body["query_digest"] = self.query_digest
        return body

    def computed_record_digest(self) -> str:
        """Compute the expected deterministic ``record_digest`` for this token."""
        return compute_retrieval_record_digest(self.canonical_body())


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


def _read_authorization_mapping(candidate: Path) -> Mapping[str, Any]:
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


def _validate_raw_envelope(raw: Mapping[str, Any]) -> None:
    _reject_legacy_build_payload(raw)
    if raw.get("schema_version") != RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION:
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")
    keys = set(raw)
    if not _REQUIRED_FIELDS.issubset(keys) or not keys.issubset(_ALL_FIELDS):
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")


def _validate_raw_flags_and_stages(raw: Mapping[str, Any]) -> tuple[str, ...]:
    if type(raw.get("revoked")) is not bool:
        raise _fail("RETRIEVAL_AUTHORIZATION_REVOCATION_FLAG_INVALID")
    if type(raw.get("local_only")) is not bool or raw.get("local_only") is not True:
        raise _fail("RETRIEVAL_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
    stages = raw.get("allowed_stages")
    if not isinstance(stages, list):
        raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_INVALID")
    return _validate_stages(stages)


def _verify_raw_record_digest(raw: Mapping[str, Any]) -> str:
    supplied_digest = _sha256_str(raw.get("record_digest"), "record_digest")
    if supplied_digest != compute_retrieval_record_digest(raw):
        raise _fail("RETRIEVAL_AUTHORIZATION_RECORD_DIGEST_MISMATCH")
    return supplied_digest


def _extract_optional_sha256(raw: Mapping[str, Any], field: str) -> str | None:
    if field not in raw:
        return None
    value = raw.get(field)
    if value is None:
        raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
    return _sha256_str(value, field)


def load_retrieval_authorization(path: str | Path) -> RetrievalAuthorization:
    """Load and strictly validate one ``vip_fvs.retrieval_authorization.v1`` JSON file."""
    raw = _read_authorization_mapping(Path(path))
    _validate_raw_envelope(raw)
    validated_stages = _validate_raw_flags_and_stages(raw)
    supplied_digest = _verify_raw_record_digest(raw)
    return RetrievalAuthorization(
        schema_version=raw["schema_version"],
        authorization_id=_non_empty_str(raw["authorization_id"], "authorization_id"),
        purpose=_non_empty_str(raw["purpose"], "purpose"),
        index_root=_absolute_path(raw["index_root"], "index_root"),
        index_digest=_sha256_str(raw["index_digest"], "index_digest"),
        generation_id=_non_empty_str(raw["generation_id"], "generation_id"),
        model_root=_absolute_path(raw["model_root"], "model_root"),
        model_identity=_non_empty_str(raw["model_identity"], "model_identity"),
        model_revision=_non_empty_str(raw["model_revision"], "model_revision"),
        weights_sha256=_sha256_str(raw["weights_sha256"], "weights_sha256"),
        semantic_space_id=_non_empty_str(raw["semantic_space_id"], "semantic_space_id"),
        allowed_stages=validated_stages,
        local_only=raw["local_only"],
        revoked=raw["revoked"],
        expires_at=raw["expires_at"],
        policy_digest=_sha256_str(raw["policy_digest"], "policy_digest"),
        scope_digest=_sha256_str(raw["scope_digest"], "scope_digest"),
        record_digest=supplied_digest,
        manifest_digest=_extract_optional_sha256(raw, "manifest_digest"),
        query_digest=_extract_optional_sha256(raw, "query_digest"),
    )


def _require_token_instance(authorization: Any) -> RetrievalAuthorization:
    if authorization is None:
        raise _fail("RETRIEVAL_AUTHORIZATION_REQUIRED")
    if isinstance(authorization, RetrievalAuthorization):
        return authorization
    if hasattr(authorization, "source_path") or hasattr(authorization, "source_sha256"):
        raise _fail("RETRIEVAL_AUTHORIZATION_BUILD_TOKEN_FORBIDDEN")
    raise _fail("RETRIEVAL_AUTHORIZATION_REQUIRED")


def _check_token_status(authorization: RetrievalAuthorization) -> None:
    if authorization.record_digest != authorization.computed_record_digest():
        raise _fail("RETRIEVAL_AUTHORIZATION_RECORD_DIGEST_MISMATCH")
    if authorization.revoked:
        raise _fail("RETRIEVAL_AUTHORIZATION_REVOKED")
    if authorization.local_only is not True:
        raise _fail("RETRIEVAL_AUTHORIZATION_LOCAL_ONLY_REQUIRED")


def _check_token_expiry(authorization: RetrievalAuthorization, now: datetime | None) -> None:
    expiry = _parse_rfc3339(authorization.expires_at)
    instant = now or datetime.now(timezone.utc)
    if not _is_tz_aware(instant):
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRY_INVALID")
    if expiry <= instant:
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRED")


def _check_index_scope(authorization: RetrievalAuthorization, scope: RetrievalScope) -> None:
    root = Path(scope.index_root)
    if not _same_path(authorization.index_root, root):
        raise _fail("RETRIEVAL_AUTHORIZATION_INDEX_ROOT_MISMATCH")
    if authorization.index_digest != compute_index_digest(root):
        raise _fail("RETRIEVAL_AUTHORIZATION_INDEX_DIGEST_MISMATCH")


def _check_model_scope(authorization: RetrievalAuthorization, scope: RetrievalScope) -> None:
    if scope.model_root is not None and not _same_path(authorization.model_root, Path(scope.model_root)):
        raise _fail("RETRIEVAL_AUTHORIZATION_MODEL_ROOT_MISMATCH")
    checks = (
        (authorization.model_identity, scope.model_identity, "RETRIEVAL_AUTHORIZATION_MODEL_IDENTITY_MISMATCH"),
        (authorization.model_revision, scope.model_revision, "RETRIEVAL_AUTHORIZATION_MODEL_REVISION_MISMATCH"),
        (authorization.weights_sha256, scope.weights_sha256, "RETRIEVAL_AUTHORIZATION_WEIGHTS_DIGEST_MISMATCH"),
    )
    for actual, expected, code in checks:
        if actual != expected:
            raise _fail(code)


def _check_generation_and_space_scope(authorization: RetrievalAuthorization, scope: RetrievalScope) -> None:
    if scope.generation_id is not None and authorization.generation_id != scope.generation_id:
        raise _fail("RETRIEVAL_AUTHORIZATION_GENERATION_ID_MISMATCH")
    if scope.semantic_space_id is not None and authorization.semantic_space_id != scope.semantic_space_id:
        raise _fail("RETRIEVAL_AUTHORIZATION_SEMANTIC_SPACE_ID_MISMATCH")


def _check_required_manifest_scope(authorization: RetrievalAuthorization, manifest_digest: str | None) -> None:
    if manifest_digest is None or not _SHA256.fullmatch(str(manifest_digest)):
        raise _fail("RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_REQUIRED")
    if authorization.manifest_digest is None:
        raise _fail("RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_REQUIRED")
    if authorization.manifest_digest != manifest_digest:
        raise _fail("RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_MISMATCH")


def _check_manifest_scope(authorization: RetrievalAuthorization, scope: RetrievalScope) -> None:
    if scope.require_manifest_digest:
        _check_required_manifest_scope(authorization, scope.manifest_digest)
        return
    if scope.manifest_digest is not None and authorization.manifest_digest != scope.manifest_digest:
        raise _fail("RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_MISMATCH")


def _check_query_scope(authorization: RetrievalAuthorization, scope: RetrievalScope) -> None:
    if authorization.query_digest is None:
        return
    if scope.query is None:
        raise _fail("RETRIEVAL_AUTHORIZATION_QUERY_DIGEST_REQUIRED")
    if authorization.query_digest != compute_query_digest(scope.query):
        raise _fail("RETRIEVAL_AUTHORIZATION_QUERY_DIGEST_MISMATCH")


def _validate_retrieval_common(
    authorization: Any,
    scope: RetrievalScope,
    *,
    now: datetime | None = None,
) -> RetrievalAuthorization:
    token = _require_token_instance(authorization)
    _check_token_status(token)
    _check_token_expiry(token, now)
    _validate_stages(token.allowed_stages)
    _check_index_scope(token, scope)
    _check_model_scope(token, scope)
    _check_generation_and_space_scope(token, scope)
    _check_manifest_scope(token, scope)
    _check_query_scope(token, scope)
    return token


def preflight_retrieval_authorization(
    authorization: Any,
    scope: RetrievalScope,
    *,
    now: datetime | None = None,
) -> RetrievalAuthorization:
    """CLI preflight validation before local model loading or index access."""
    return _validate_retrieval_common(authorization, scope, now=now)


def require_retrieval_authorization(
    authorization: Any,
    scope: RetrievalScope,
    *,
    now: datetime | None = None,
) -> RetrievalAuthorization:
    """Full downstream retrieval authorization gate before engine query execution."""
    _non_empty_str(scope.generation_id, "generation_id")
    _non_empty_str(scope.semantic_space_id, "semantic_space_id")
    return _validate_retrieval_common(authorization, scope, now=now)


def enforce_runtime_retrieval_authorization(
    runtime: Any,
    retrieval_authorization: Any,
    scope: RetrievalScope,
) -> None:
    """Enforce fake-mode isolation or real-mode ``RetrievalAuthorization`` gate."""
    if runtime.fake:
        if retrieval_authorization is not None:
            raise ValueError("FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS")
        return
    require_retrieval_authorization(retrieval_authorization, scope)


__all__ = [
    "ALLOWED_RETRIEVAL_STAGES",
    "FORBIDDEN_RETRIEVAL_STAGES",
    "RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION",
    "RetrievalAuthorization",
    "RetrievalAuthorizationError",
    "RetrievalScope",
    "compute_index_digest",
    "compute_query_digest",
    "compute_retrieval_record_digest",
    "enforce_runtime_retrieval_authorization",
    "load_retrieval_authorization",
    "preflight_retrieval_authorization",
    "require_retrieval_authorization",
]
