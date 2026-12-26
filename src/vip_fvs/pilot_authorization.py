"""Fail-closed authorization boundary for a developer-local semantic pilot.

The authorization file is an owner-created control artifact.  Product code
only reads and validates it; it never manufactures one.  This module is kept
independent of the model loader so that an invalid authorization can be
rejected before decode, model construction, or index mutation.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from ._pilot_authorization_validation import (
    PilotAuthorizationError,
    PrepareScope,
    _AUTHORIZATION_V2,
    _CORPUS_REF_FIELD,
    _EXTENDED_OPTIONAL_FIELDS,
    _FIELDS,
    _PREPARE_FIELDS,
    _REQUIRED_STAGES,
    _RFC3339_DATETIME,
    _absolute_path,
    _contract_value,
    _digest,
    _fail,
    _is_extended_authorization,
    _same_path,
    _unique_json_object,
    read_authorization_json,
    validate_extended_raw_authorization,
    validate_pilot_authorization_fields,
    validate_pilot_lifecycle,
    validate_pilot_model_contract,
    validate_pilot_paths,
    validate_prepare_envelope,
    validate_prepare_index_and_output,
    validate_prepare_model,
    validate_prepare_record_integrity,
    validate_prepare_source_and_query,
    validate_prepare_stream_expiry_stages,
    validate_raw_allowed_stages,
    validate_raw_authorization_schema,
    validate_snapshot_lifecycle_fields,
)


def canonical_query_digest(query: str) -> str:
    """Return the canonical UTF-8 SHA-256 digest for a whitespace-trimmed query."""
    canonical = json.dumps(query.strip(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def canonical_index_digest(index_root: Path | str) -> str:
    """Return the v2 path-string SHA-256 digest for a resolved ``index_root``.

    Deferred contract limitation: this helper intentionally preserves the
    ``pilot_authorization.v2`` resolved-path preimage for backward compatibility
    with existing v2 fixtures. It does NOT bind ``index_digest`` to index
    manifest or content bytes (see ``docs/architecture/CANONICAL_CONTRACTS.md``
    Sections 1 and 6); content-bound index digests remain deferred pending a
    Principal Architect ADR and schema migration.
    """
    resolved = str(Path(index_root).resolve())
    return hashlib.sha256(json.dumps(resolved, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def canonical_record_digest(authorization: Any) -> str:
    """Reconstruct the canonical SHA-256 record digest over extended authorization fields."""
    body: dict[str, Any] = {
        "source_path": str(authorization.source_path),
        "source_sha256": authorization.source_sha256,
        "purpose": authorization.purpose,
        "model_root": str(authorization.model_root),
        "model_revision": authorization.model_revision,
        "weights_sha256": authorization.weights_sha256,
        "runtime_root": str(authorization.runtime_root),
        "index_root": str(authorization.index_root),
        "output_root": str(authorization.output_root),
        "allowed_stages": list(authorization.allowed_stages),
        "authorization_id": authorization.authorization_id,
        "source_revision_id": authorization.source_revision_id,
        "query_digest": authorization.query_digest,
        "semantic_space_id": authorization.semantic_space_id,
        "model_identity": authorization.model_identity,
        "index_digest": authorization.index_digest,
        "local_only": authorization.local_only,
        "expires_at": authorization.expires_at,
        "revoked": authorization.revoked,
        "selected_stream_index": authorization.selected_stream_index,
        "policy_digest": authorization.policy_digest,
        "scope_digest": authorization.scope_digest,
    }
    if getattr(authorization, "corpus_separation_ref", None) is not None or getattr(authorization, "schema_version", None) is not None:
        body["corpus_separation_ref"] = authorization.corpus_separation_ref
        body["schema_version"] = authorization.schema_version
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


@dataclass(frozen=True)
class PilotAuthorization:
    """Exact single-file authorization for one developer-local source file."""

    source_path: Path
    source_sha256: str
    purpose: str
    model_root: Path
    model_revision: str
    weights_sha256: str
    runtime_root: Path
    index_root: Path
    output_root: Path
    allowed_stages: tuple[str, ...]
    authorization_id: str | None = None
    source_revision_id: str | None = None
    model_identity: str | None = None
    query_digest: str | None = None
    semantic_space_id: str | None = None
    index_digest: str | None = None
    local_only: bool | None = None
    expires_at: str | None = None
    revoked: bool = False
    selected_stream_index: int | None = None
    record_digest: str | None = None
    policy_digest: str | None = None
    scope_digest: str | None = None
    corpus_separation_ref: Mapping[str, Any] | None = None
    schema_version: str | None = None

    def __post_init__(self) -> None:
        validate_pilot_authorization_fields(self)


def load_pilot_authorization(path: Path) -> PilotAuthorization:
    """Load exactly one JSON object from a regular local authorization file."""
    raw = read_authorization_json(path)
    if validate_raw_authorization_schema(raw):
        validate_extended_raw_authorization(raw)
    stages = validate_raw_allowed_stages(raw)
    return PilotAuthorization(
        source_path=_absolute_path(raw["source_path"], "source_path"),
        source_sha256=_digest(raw["source_sha256"], "source_sha256"),
        purpose=raw["purpose"] if isinstance(raw["purpose"], str) else "",
        model_root=_absolute_path(raw["model_root"], "model_root"),
        model_revision=raw["model_revision"] if isinstance(raw["model_revision"], str) else "",
        weights_sha256=_digest(raw["weights_sha256"], "weights_sha256"),
        runtime_root=_absolute_path(raw["runtime_root"], "runtime_root"),
        index_root=_absolute_path(raw["index_root"], "index_root"),
        output_root=_absolute_path(raw["output_root"], "output_root"),
        allowed_stages=stages,
        authorization_id=raw.get("authorization_id"),
        source_revision_id=raw.get("source_revision_id"),
        model_identity=raw.get("model_identity"),
        query_digest=raw.get("query_digest"),
        semantic_space_id=raw.get("semantic_space_id"),
        index_digest=raw.get("index_digest"),
        local_only=raw.get("local_only"),
        expires_at=raw.get("expires_at"),
        revoked=raw.get("revoked", False),
        selected_stream_index=raw.get("selected_stream_index"),
        record_digest=raw.get("record_digest"),
        policy_digest=raw.get("policy_digest"),
        scope_digest=raw.get("scope_digest"),
        corpus_separation_ref=raw.get(_CORPUS_REF_FIELD),
        schema_version=raw.get("schema_version"),
    )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
    except OSError as exc:
        raise _fail("PILOT_AUTHORIZATION_SOURCE_UNREADABLE") from exc
    return digest.hexdigest()


def require_pilot_authorization(
    authorization: PilotAuthorization | None,
    *,
    source_path: Path,
    model_contract: Any,
    index_root: Path,
    output_root: Path,
    verify_source_digest: bool = True,
) -> None:
    """Validate authorization and current source identity immediately pre-use."""
    validate_pilot_lifecycle(authorization)
    source = Path(source_path)
    # All non-content scope predicates must be checked before the caller opens
    # source bytes. The default retains the historical one-call API, but hashes
    # only after every identity predicate below has passed.
    validate_pilot_paths(authorization, source, index_root, output_root)
    validate_pilot_model_contract(authorization, model_contract)
    if verify_source_digest and _sha256(source) != authorization.source_sha256:
        raise _fail("PILOT_AUTHORIZATION_SOURCE_DIGEST_MISMATCH")


def require_prepare_authorization(
    authorization: PilotAuthorization | None,
    *,
    source_path: Path,
    source_revision_id: str,
    query: str,
    model_root: Path,
    model_identity: str,
    model_revision: str,
    weights_sha256: str,
    semantic_space_id: str | None = None,
    index_root: Path,
    output_root: Path,
    selected_stream_index: int | None = None,
    now: datetime | None = None,
    verify_source_digest: bool = True,
) -> None:
    """Validate the extended REAL prepare envelope before model construction."""
    validate_prepare_envelope(authorization)
    validate_prepare_record_integrity(authorization, canonical_record_digest)
    source = Path(source_path)
    scope = PrepareScope(
        source_path=source,
        source_revision_id=source_revision_id,
        query=query,
        model_root=model_root,
        model_identity=model_identity,
        model_revision=model_revision,
        weights_sha256=weights_sha256,
        semantic_space_id=semantic_space_id,
        index_root=index_root,
        output_root=output_root,
        selected_stream_index=selected_stream_index,
        now=now,
    )
    # Source-content identity is deliberately checked last. Callers that own a
    # verified snapshot pass verify_source_digest=False here, then capture and
    # compare source bytes only after this complete scope validation succeeds.
    validate_prepare_source_and_query(authorization, scope, canonical_query_digest)
    validate_prepare_model(authorization, scope)
    validate_prepare_index_and_output(authorization, scope, canonical_index_digest)
    validate_prepare_stream_expiry_stages(authorization, scope)
    if verify_source_digest and _sha256(source) != authorization.source_sha256:
        raise _fail("PREPARE_AUTHORIZATION_SOURCE_DIGEST_MISMATCH")


def require_snapshot_lifecycle(authorization: PilotAuthorization | None, *, required_stages: set[str]) -> None:
    """Require explicit active local lifecycle/scope fields before snapshot capture."""
    if not isinstance(authorization, PilotAuthorization):
        raise _fail("PILOT_AUTHORIZATION_REQUIRED")
    validate_snapshot_lifecycle_fields(authorization, required_stages)


__all__ = [
    "PilotAuthorization",
    "PilotAuthorizationError",
    "canonical_index_digest",
    "canonical_query_digest",
    "canonical_record_digest",
    "load_pilot_authorization",
    "require_pilot_authorization",
    "require_prepare_authorization",
    "require_snapshot_lifecycle",
]
