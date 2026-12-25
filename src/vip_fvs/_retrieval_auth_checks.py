"""Private scope and lifecycle verification checks for retrieval authorization."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ._retrieval_auth_primitives import (
    _fail,
    compute_index_digest,
    compute_query_digest,
    is_sha256_hex,
    is_tz_aware,
    parse_rfc3339,
    same_path,
    validate_stages,
)


def _require_token_instance(authorization: Any, token_cls: type[Any]) -> Any:
    if isinstance(authorization, token_cls):
        return authorization
    if hasattr(authorization, "source_path") or hasattr(authorization, "source_sha256"):
        raise _fail("RETRIEVAL_AUTHORIZATION_BUILD_TOKEN_FORBIDDEN")
    raise _fail("RETRIEVAL_AUTHORIZATION_REQUIRED")


def _check_token_status(authorization: Any) -> None:
    if authorization.record_digest != authorization.computed_record_digest():
        raise _fail("RETRIEVAL_AUTHORIZATION_RECORD_DIGEST_MISMATCH")
    if authorization.revoked:
        raise _fail("RETRIEVAL_AUTHORIZATION_REVOKED")
    if authorization.local_only is not True:
        raise _fail("RETRIEVAL_AUTHORIZATION_LOCAL_ONLY_REQUIRED")


def _check_token_expiry(authorization: Any, now: datetime | None) -> None:
    expiry = parse_rfc3339(authorization.expires_at)
    instant = now or datetime.now(timezone.utc)
    if not is_tz_aware(instant):
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRY_INVALID")
    if expiry <= instant:
        raise _fail("RETRIEVAL_AUTHORIZATION_EXPIRED")


def _check_index_scope(authorization: Any, scope: Any) -> None:
    root = Path(scope.index_root)
    if not same_path(authorization.index_root, root):
        raise _fail("RETRIEVAL_AUTHORIZATION_INDEX_ROOT_MISMATCH")
    if authorization.index_digest != compute_index_digest(root):
        raise _fail("RETRIEVAL_AUTHORIZATION_INDEX_DIGEST_MISMATCH")
    if scope.model_root is not None and not same_path(authorization.model_root, Path(scope.model_root)):
        raise _fail("RETRIEVAL_AUTHORIZATION_MODEL_ROOT_MISMATCH")


def _check_model_and_space_scope(authorization: Any, scope: Any) -> None:
    pairs = (
        (authorization.model_identity, scope.model_identity, "RETRIEVAL_AUTHORIZATION_MODEL_IDENTITY_MISMATCH"),
        (authorization.model_revision, scope.model_revision, "RETRIEVAL_AUTHORIZATION_MODEL_REVISION_MISMATCH"),
        (authorization.weights_sha256, scope.weights_sha256, "RETRIEVAL_AUTHORIZATION_WEIGHTS_DIGEST_MISMATCH"),
        (authorization.generation_id, scope.generation_id, "RETRIEVAL_AUTHORIZATION_GENERATION_ID_MISMATCH"),
        (authorization.semantic_space_id, scope.semantic_space_id, "RETRIEVAL_AUTHORIZATION_SEMANTIC_SPACE_ID_MISMATCH"),
    )
    for actual, expected, code in pairs:
        if expected is not None and actual != expected:
            raise _fail(code)


def _check_required_manifest_digest(authorization: Any, manifest_digest: Any) -> None:
    if not is_sha256_hex(manifest_digest) or authorization.manifest_digest is None:
        raise _fail("RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_REQUIRED")


def _check_manifest_scope(authorization: Any, scope: Any) -> None:
    if scope.require_manifest_digest:
        _check_required_manifest_digest(authorization, scope.manifest_digest)
    if scope.manifest_digest is not None and authorization.manifest_digest != scope.manifest_digest:
        raise _fail("RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_MISMATCH")


def _check_query_scope(authorization: Any, scope: Any) -> None:
    if authorization.query_digest is None:
        return
    if scope.query is None:
        raise _fail("RETRIEVAL_AUTHORIZATION_QUERY_DIGEST_REQUIRED")
    if authorization.query_digest != compute_query_digest(scope.query):
        raise _fail("RETRIEVAL_AUTHORIZATION_QUERY_DIGEST_MISMATCH")


def validate_retrieval_common(
    authorization: Any,
    scope: Any,
    token_cls: type[Any],
    now: datetime | None = None,
) -> Any:
    token = _require_token_instance(authorization, token_cls)
    _check_token_status(token)
    _check_token_expiry(token, now)
    validate_stages(token.allowed_stages)
    _check_index_scope(token, scope)
    _check_model_and_space_scope(token, scope)
    _check_manifest_scope(token, scope)
    _check_query_scope(token, scope)
    return token
