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
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from ._retrieval_auth_checks import validate_retrieval_common
from ._retrieval_auth_io import (
    extract_optional_sha256,
    read_authorization_mapping,
    validate_raw_envelope,
    validate_raw_flags_and_stages,
    verify_raw_record_digest,
)
from ._retrieval_auth_primitives import (
    ALLOWED_RETRIEVAL_STAGES,
    FORBIDDEN_RETRIEVAL_STAGES,
    RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION,
    RetrievalAuthorizationError,
    _fail,
    absolute_path,
    compute_index_digest,
    compute_query_digest,
    compute_retrieval_record_digest,
    non_empty_str,
    parse_rfc3339,
    sha256_str,
    validate_path_attr,
    validate_stages,
)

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


def _validate_authorization_fields(auth: RetrievalAuthorization) -> None:
    if auth.schema_version != RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION:
        raise _fail("RETRIEVAL_AUTHORIZATION_SCHEMA_INVALID")
    for field in _REQUIRED_STRING_FIELDS:
        non_empty_str(getattr(auth, field), field)
    for field in ("index_root", "model_root"):
        validate_path_attr(getattr(auth, field), field)
    for field in _REQUIRED_DIGEST_FIELDS:
        sha256_str(getattr(auth, field), field)


def _validate_authorization_flags(auth: RetrievalAuthorization) -> None:
    if not isinstance(auth.allowed_stages, tuple):
        raise _fail("RETRIEVAL_AUTHORIZATION_ALLOWED_STAGES_INVALID")
    validate_stages(auth.allowed_stages)
    if type(auth.local_only) is not bool or auth.local_only is not True:
        raise _fail("RETRIEVAL_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
    if type(auth.revoked) is not bool:
        raise _fail("RETRIEVAL_AUTHORIZATION_REVOCATION_FLAG_INVALID")


def _validate_authorization_optionals(auth: RetrievalAuthorization) -> None:
    parse_rfc3339(auth.expires_at)
    if auth.manifest_digest is not None:
        sha256_str(auth.manifest_digest, "manifest_digest")
    if auth.query_digest is not None:
        sha256_str(auth.query_digest, "query_digest")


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


def load_retrieval_authorization(path: str | Path) -> RetrievalAuthorization:
    """Load and strictly validate one ``vip_fvs.retrieval_authorization.v1`` JSON file."""
    raw = read_authorization_mapping(Path(path))
    validate_raw_envelope(raw)
    validated_stages = validate_raw_flags_and_stages(raw)
    supplied_digest = verify_raw_record_digest(raw)
    return RetrievalAuthorization(
        schema_version=raw["schema_version"],
        authorization_id=non_empty_str(raw["authorization_id"], "authorization_id"),
        purpose=non_empty_str(raw["purpose"], "purpose"),
        index_root=absolute_path(raw["index_root"], "index_root"),
        index_digest=sha256_str(raw["index_digest"], "index_digest"),
        generation_id=non_empty_str(raw["generation_id"], "generation_id"),
        model_root=absolute_path(raw["model_root"], "model_root"),
        model_identity=non_empty_str(raw["model_identity"], "model_identity"),
        model_revision=non_empty_str(raw["model_revision"], "model_revision"),
        weights_sha256=sha256_str(raw["weights_sha256"], "weights_sha256"),
        semantic_space_id=non_empty_str(raw["semantic_space_id"], "semantic_space_id"),
        allowed_stages=validated_stages,
        local_only=raw["local_only"],
        revoked=raw["revoked"],
        expires_at=raw["expires_at"],
        policy_digest=sha256_str(raw["policy_digest"], "policy_digest"),
        scope_digest=sha256_str(raw["scope_digest"], "scope_digest"),
        record_digest=supplied_digest,
        manifest_digest=extract_optional_sha256(raw, "manifest_digest"),
        query_digest=extract_optional_sha256(raw, "query_digest"),
    )


def preflight_retrieval_authorization(
    authorization: Any,
    scope: RetrievalScope,
    *,
    now: datetime | None = None,
) -> RetrievalAuthorization:
    """CLI preflight validation before local model loading or index access."""
    return validate_retrieval_common(authorization, scope, RetrievalAuthorization, now)


def require_retrieval_authorization(
    authorization: Any,
    scope: RetrievalScope,
    *,
    now: datetime | None = None,
) -> RetrievalAuthorization:
    """Full downstream retrieval authorization gate before engine query execution."""
    non_empty_str(scope.generation_id, "generation_id")
    non_empty_str(scope.semantic_space_id, "semantic_space_id")
    return validate_retrieval_common(authorization, scope, RetrievalAuthorization, now)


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


def build_multi_source_scope(
    root_path: Path,
    spec: Any,
    manifest: Any,
    texts: Sequence[str],
) -> RetrievalScope:
    """Build a ``RetrievalScope`` for multi-source retrieval enforcement."""
    space = spec.space
    return RetrievalScope(
        index_root=root_path,
        generation_id=spec.generation_id,
        semantic_space_id=spec.space_id,
        manifest_digest=manifest.manifest_digest,
        require_manifest_digest=True,
        model_identity=space.model_identity,
        model_revision=space.frozen_revision,
        weights_sha256=space.weights_sha256,
        query=texts,
    )


__all__ = [
    "ALLOWED_RETRIEVAL_STAGES",
    "FORBIDDEN_RETRIEVAL_STAGES",
    "RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION",
    "RetrievalAuthorization",
    "RetrievalAuthorizationError",
    "RetrievalScope",
    "build_multi_source_scope",
    "compute_index_digest",
    "compute_query_digest",
    "compute_retrieval_record_digest",
    "enforce_runtime_retrieval_authorization",
    "load_retrieval_authorization",
    "preflight_retrieval_authorization",
    "require_retrieval_authorization",
]
