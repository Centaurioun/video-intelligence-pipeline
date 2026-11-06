"""Strict adapter for an exact query-only scope in the frozen pilot envelope.

Callers must load grants with ``load_pilot_authorization``. This module checks
scope only; the product's REAL execution mode remains disabled unless separately
authorized and is not enabled by the presence of a parseable record.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from .pilot_authorization import PilotAuthorization, PilotAuthorizationError


_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_QUERY_STAGES = frozenset({"decode", "embed", "index", "probe", "retrieve"})


@dataclass(frozen=True)
class QueryAnalysisScope:
    source_path: Path
    source_revision_id: str
    source_sha256: str
    query_digest: str
    model_root: Path
    model_identity: str
    model_revision: str
    weights_sha256: str
    semantic_space_id: str
    index_root: Path
    output_root: Path
    selected_stream_index: int | None


def _same_path(left: Path, right: Path) -> bool:
    return Path(left).expanduser().resolve(strict=False) == Path(right).expanduser().resolve(strict=False)


def _refuse(code: str) -> PilotAuthorizationError:
    return PilotAuthorizationError(code)


def require_query_analysis_authorization(
    authorization: PilotAuthorization | None,
    scope: QueryAnalysisScope,
    *,
    now: datetime | None = None,
) -> None:
    """Validate an exact, non-refinement query grant without opening source bytes.

    The record must have been created by ``load_pilot_authorization`` so its
    canonical record digest was checked before this boundary. No REAL operation
    is authorized by this helper alone.
    """
    if not isinstance(authorization, PilotAuthorization):
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    exact = ("authorization_id", "source_revision_id", "query_digest", "semantic_space_id", "model_identity",
             "index_digest", "local_only", "expires_at", "policy_digest", "scope_digest", "record_digest")
    if any(getattr(authorization, name, None) is None for name in exact):
        raise _refuse("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")
    if authorization.revoked:
        raise _refuse("QUERY_ANALYSIS_AUTHORIZATION_REVOKED")
    if authorization.local_only is not True:
        raise _refuse("QUERY_ANALYSIS_LOCAL_ONLY_REQUIRED")
    try:
        expiry = datetime.fromisoformat(authorization.expires_at.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise _refuse("QUERY_ANALYSIS_AUTHORIZATION_EXPIRY_INVALID") from exc
    instant = now or datetime.now(timezone.utc)
    if expiry.tzinfo is None or expiry.utcoffset() is None or instant.tzinfo is None or instant.utcoffset() is None:
        raise _refuse("QUERY_ANALYSIS_AUTHORIZATION_EXPIRY_INVALID")
    if expiry <= instant:
        raise _refuse("QUERY_ANALYSIS_AUTHORIZATION_EXPIRED")
    for value in (scope.query_digest, scope.weights_sha256, authorization.policy_digest, authorization.scope_digest):
        if not isinstance(value, str) or not _SHA256.fullmatch(value):
            raise _refuse("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")
    if set(authorization.allowed_stages) != _QUERY_STAGES:
        raise _refuse("QUERY_ANALYSIS_OPERATION_SCOPE_MISMATCH")
    if "refine" in authorization.allowed_stages:
        raise _refuse("QUERY_ANALYSIS_OPERATION_SCOPE_MISMATCH")
    if scope.selected_stream_index is None or type(scope.selected_stream_index) is not int or scope.selected_stream_index < 0:
        raise _refuse("QUERY_ANALYSIS_STREAM_SCOPE_REQUIRED")
    checks = (
        (_same_path(authorization.source_path, scope.source_path), "SOURCE_PATH"),
        (authorization.source_revision_id == scope.source_revision_id, "SOURCE_REVISION"),
        (authorization.source_sha256 == scope.source_sha256, "SOURCE_DIGEST"),
        (authorization.query_digest == scope.query_digest, "QUERY_DIGEST"),
        (_same_path(authorization.model_root, scope.model_root), "MODEL_ROOT"),
        (authorization.model_identity == scope.model_identity, "MODEL_IDENTITY"),
        (authorization.model_revision == scope.model_revision, "MODEL_REVISION"),
        (authorization.weights_sha256 == scope.weights_sha256, "WEIGHTS_DIGEST"),
        (authorization.semantic_space_id == scope.semantic_space_id, "SEMANTIC_SPACE"),
        (_same_path(authorization.index_root, scope.index_root), "INDEX_ROOT"),
        (_same_path(authorization.output_root, scope.output_root), "OUTPUT_ROOT"),
        (authorization.selected_stream_index == scope.selected_stream_index, "STREAM"),
    )
    for matched, name in checks:
        if not matched:
            raise _refuse(f"QUERY_ANALYSIS_{name}_SCOPE_MISMATCH")
    expected_index_digest = hashlib.sha256(
        json.dumps(str(Path(scope.index_root).resolve()), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if authorization.index_digest != expected_index_digest:
        raise _refuse("QUERY_ANALYSIS_INDEX_DIGEST_MISMATCH")


__all__ = ["QueryAnalysisScope", "require_query_analysis_authorization"]
