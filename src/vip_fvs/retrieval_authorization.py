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
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_RFC3339_DATETIME = re.compile(
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})$"
)


def _fail(code: str) -> RetrievalAuthorizationError:
    return RetrievalAuthorizationError(code)


def _same_path(left: Path, right: Path) -> bool:
    return Path(left).expanduser().resolve(strict=False) == Path(right).expanduser().resolve(strict=False)


def _absolute_path(value: Any, field: str) -> Path:
    if not isinstance(value, str) or not value or "\x00" in value:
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


def _parse_rfc3339(value: Any) -> datetime:
    if not isinstance(value, str) or not _RFC3339_DATETIME.fullmatch(value):
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRY_INVALID")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRY_INVALID") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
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


def _validate_stages(stages: Sequence[Any]) -> tuple[str, ...]:
    if not stages or any(not isinstance(stage, str) or not stage.strip() for stage in stages):
        raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_INVALID")
    if len(set(stages)) != len(stages):
        raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_DUPLICATED")
    stage_set = set(stages)
    if stage_set & FORBIDDEN_RETRIEVAL_STAGES:
        raise _fail("RETRIEVAL_AUTHORIZATION_BUILD_STAGE_FORBIDDEN")
    if stage_set != ALLOWED_RETRIEVAL_STAGES:
        raise _fail("RETRIEVAL_AUTHORIZATION_OPERATION_SCOPE_MISMATCH")
    return tuple(stages)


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
        if self.schema_version != RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION:
            raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")
        _non_empty_str(self.authorization_id, "authorization_id")
        _non_empty_str(self.purpose, "purpose")
        for field in ("index_root", "model_root"):
            value = getattr(self, field)
            if not isinstance(value, Path) or not value.is_absolute():
                raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_MUST_BE_ABSOLUTE")
            if "\x00" in os.fspath(value):
                raise _fail(f"RETRIEVAL_AUTHORIZATION_{field.upper()}_INVALID")
        _sha256_str(self.index_digest, "index_digest")
        _non_empty_str(self.generation_id, "generation_id")
        _non_empty_str(self.model_identity, "model_identity")
        _non_empty_str(self.model_revision, "model_revision")
        _sha256_str(self.weights_sha256, "weights_sha256")
        _non_empty_str(self.semantic_space_id, "semantic_space_id")
        if not isinstance(self.allowed_stages, tuple):
            raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_INVALID")
        _validate_stages(self.allowed_stages)
        if type(self.local_only) is not bool or self.local_only is not True:
            raise _fail("RETRIEVAL_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
        if type(self.revoked) is not bool:
            raise _fail("RETRIEVAL_AUTHORIZATION_REVOCATION_FLAG_INVALID")
        _parse_rfc3339(self.expires_at)
        _sha256_str(self.policy_digest, "policy_digest")
        _sha256_str(self.scope_digest, "scope_digest")
        _sha256_str(self.record_digest, "record_digest")
        if self.manifest_digest is not None:
            _sha256_str(self.manifest_digest, "manifest_digest")
        if self.query_digest is not None:
            _sha256_str(self.query_digest, "query_digest")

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


def _validate_regular_file_nofollow(path: Path) -> None:
    if "\x00" in os.fspath(path):
        raise _fail("RETRIEVAL_AUTHORIZATION_PATH_INVALID")
    try:
        info = path.lstat()
    except FileNotFoundError as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_REQUIRED") from exc
    except OSError as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_UNREADABLE") from exc
    if stat.S_ISLNK(info.st_mode):
        raise _fail("RETRIEVAL_AUTHORIZATION_SYMLINK_REFUSED")
    if not stat.S_ISREG(info.st_mode):
        raise _fail("RETRIEVAL_AUTHORIZATION_NOT_REGULAR_FILE")
    if info.st_nlink != 1:
        raise _fail("RETRIEVAL_AUTHORIZATION_HARDLINK_REFUSED")


def load_retrieval_authorization(path: str | Path) -> RetrievalAuthorization:
    """Load and strictly validate one ``vip_fvs.retrieval_authorization.v1`` JSON file."""
    candidate = Path(path)
    _validate_regular_file_nofollow(candidate)
    try:
        raw = json.loads(candidate.read_text(encoding="utf-8"), object_pairs_hook=_unique_json_object)
    except RetrievalAuthorizationError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise _fail("RETRIEVAL_AUTHORIZATION_UNREADABLE") from exc
    if not isinstance(raw, Mapping):
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")

    # Explicitly reject single-source BUILD PilotAuthorization tokens with a clear code.
    if "source_path" in raw or "source_sha256" in raw:
        raise _fail("RETRIEVAL_AUTHORIZATION_BUILD_TOKEN_FORBIDDEN")
    if raw.get("schema_version") != RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION:
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")

    keys = set(raw)
    if not _REQUIRED_FIELDS.issubset(keys) or not keys.issubset(_ALL_FIELDS):
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")

    if type(raw.get("revoked")) is not bool:
        raise _fail("RETRIEVAL_AUTHORIZATION_REVOCATION_FLAG_INVALID")
    if type(raw.get("local_only")) is not bool or raw.get("local_only") is not True:
        raise _fail("RETRIEVAL_AUTHORIZATION_LOCAL_ONLY_REQUIRED")

    stages = raw.get("allowed_stages")
    if not isinstance(stages, list):
        raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_INVALID")
    validated_stages = _validate_stages(stages)

    supplied_digest = _sha256_str(raw.get("record_digest"), "record_digest")
    expected_digest = compute_retrieval_record_digest(raw)
    if supplied_digest != expected_digest:
        raise _fail("RETRIEVAL_AUTHORIZATION_RECORD_DIGEST_MISMATCH")

    manifest_digest = raw.get("manifest_digest")
    if "manifest_digest" in raw and manifest_digest is None:
        raise _fail("RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_INVALID")
    query_digest = raw.get("query_digest")
    if "query_digest" in raw and query_digest is None:
        raise _fail("RETRIEVAL_AUTHORIZATION_QUERY_DIGEST_INVALID")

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
        manifest_digest=_sha256_str(manifest_digest, "manifest_digest") if manifest_digest is not None else None,
        query_digest=_sha256_str(query_digest, "query_digest") if query_digest is not None else None,
    )


def _validate_retrieval_common(
    authorization: Any,
    *,
    index_root: str | Path,
    model_root: str | Path | None = None,
    model_identity: str,
    model_revision: str,
    weights_sha256: str,
    generation_id: str | None = None,
    semantic_space_id: str | None = None,
    manifest_digest: str | None = None,
    require_manifest_digest: bool = False,
    query: str | Sequence[str] | None = None,
    now: datetime | None = None,
) -> RetrievalAuthorization:
    """Enforce record integrity, lifecycle, stage isolation, and scope binding."""
    if authorization is None:
        raise _fail("RETRIEVAL_AUTHORIZATION_REQUIRED")
    if not isinstance(authorization, RetrievalAuthorization):
        # Reject PilotAuthorization or any non-RetrievalAuthorization object.
        if hasattr(authorization, "source_path") or hasattr(authorization, "source_sha256"):
            raise _fail("RETRIEVAL_AUTHORIZATION_BUILD_TOKEN_FORBIDDEN")
        raise _fail("RETRIEVAL_AUTHORIZATION_REQUIRED")

    if authorization.record_digest != authorization.computed_record_digest():
        raise _fail("RETRIEVAL_AUTHORIZATION_RECORD_DIGEST_MISMATCH")
    if authorization.revoked:
        raise _fail("RETRIEVAL_AUTHORIZATION_REVOKED")
    if authorization.local_only is not True:
        raise _fail("RETRIEVAL_AUTHORIZATION_LOCAL_ONLY_REQUIRED")

    expiry = _parse_rfc3339(authorization.expires_at)
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRY_INVALID")
    if expiry <= instant:
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRED")

    _validate_stages(authorization.allowed_stages)

    root = Path(index_root)
    if not _same_path(authorization.index_root, root):
        raise _fail("RETRIEVAL_AUTHORIZATION_INDEX_ROOT_MISMATCH")
    if authorization.index_digest != compute_index_digest(root):
        raise _fail("RETRIEVAL_AUTHORIZATION_INDEX_DIGEST_MISMATCH")

    if model_root is not None and not _same_path(authorization.model_root, Path(model_root)):
        raise _fail("RETRIEVAL_AUTHORIZATION_MODEL_ROOT_MISMATCH")
    if authorization.model_identity != model_identity:
        raise _fail("RETRIEVAL_AUTHORIZATION_MODEL_IDENTITY_MISMATCH")
    if authorization.model_revision != model_revision:
        raise _fail("RETRIEVAL_AUTHORIZATION_MODEL_REVISION_MISMATCH")
    if authorization.weights_sha256 != weights_sha256:
        raise _fail("RETRIEVAL_AUTHORIZATION_WEIGHTS_DIGEST_MISMATCH")

    if generation_id is not None and authorization.generation_id != generation_id:
        raise _fail("RETRIEVAL_AUTHORIZATION_GENERATION_ID_MISMATCH")
    if semantic_space_id is not None and authorization.semantic_space_id != semantic_space_id:
        raise _fail("RETRIEVAL_AUTHORIZATION_SEMANTIC_SPACE_ID_MISMATCH")

    if require_manifest_digest:
        if manifest_digest is None or not _SHA256.fullmatch(str(manifest_digest)):
            raise _fail("RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_REQUIRED")
        if authorization.manifest_digest is None:
            raise _fail("RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_REQUIRED")
        if authorization.manifest_digest != manifest_digest:
            raise _fail("RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_MISMATCH")
    elif manifest_digest is not None:
        if authorization.manifest_digest is None or authorization.manifest_digest != manifest_digest:
            raise _fail("RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_MISMATCH")

    if authorization.query_digest is not None:
        if query is None:
            raise _fail("RETRIEVAL_AUTHORIZATION_QUERY_DIGEST_REQUIRED")
        if authorization.query_digest != compute_query_digest(query):
            raise _fail("RETRIEVAL_AUTHORIZATION_QUERY_DIGEST_MISMATCH")

    return authorization


def preflight_retrieval_authorization(
    authorization: Any,
    *,
    index_root: str | Path,
    model_root: str | Path,
    model_identity: str,
    model_revision: str,
    weights_sha256: str,
    generation_id: str | None = None,
    semantic_space_id: str | None = None,
    manifest_digest: str | None = None,
    require_manifest_digest: bool = False,
    query: str | Sequence[str] | None = None,
    now: datetime | None = None,
) -> RetrievalAuthorization:
    """CLI preflight validation before local model loading or index access."""
    return _validate_retrieval_common(
        authorization,
        index_root=index_root,
        model_root=model_root,
        model_identity=model_identity,
        model_revision=model_revision,
        weights_sha256=weights_sha256,
        generation_id=generation_id,
        semantic_space_id=semantic_space_id,
        manifest_digest=manifest_digest,
        require_manifest_digest=require_manifest_digest,
        query=query,
        now=now,
    )


def require_retrieval_authorization(
    authorization: Any,
    *,
    index_root: str | Path,
    generation_id: str,
    semantic_space_id: str,
    model_identity: str,
    model_revision: str,
    weights_sha256: str,
    model_root: str | Path | None = None,
    manifest_digest: str | None = None,
    require_manifest_digest: bool = False,
    query: str | Sequence[str] | None = None,
    now: datetime | None = None,
) -> RetrievalAuthorization:
    """Full downstream retrieval authorization gate before engine query execution."""
    if not isinstance(generation_id, str) or not generation_id.strip():
        raise _fail("RETRIEVAL_AUTHORIZATION_GENERATION_ID_INVALID")
    if not isinstance(semantic_space_id, str) or not semantic_space_id.strip():
        raise _fail("RETRIEVAL_AUTHORIZATION_SEMANTIC_SPACE_ID_INVALID")
    return _validate_retrieval_common(
        authorization,
        index_root=index_root,
        model_root=model_root,
        model_identity=model_identity,
        model_revision=model_revision,
        weights_sha256=weights_sha256,
        generation_id=generation_id,
        semantic_space_id=semantic_space_id,
        manifest_digest=manifest_digest,
        require_manifest_digest=require_manifest_digest,
        query=query,
        now=now,
    )


__all__ = [
    "ALLOWED_RETRIEVAL_STAGES",
    "FORBIDDEN_RETRIEVAL_STAGES",
    "RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION",
    "RetrievalAuthorization",
    "RetrievalAuthorizationError",
    "compute_index_digest",
    "compute_query_digest",
    "compute_retrieval_record_digest",
    "load_retrieval_authorization",
    "preflight_retrieval_authorization",
    "require_retrieval_authorization",
]
