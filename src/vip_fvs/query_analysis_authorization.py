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
_SYNTHETIC_FIXTURE_FIELDS = frozenset({
    "schema_version", "grant_kind", "source_kind", "generator", "operation", "occurrence_id", "authorization_id",
    "source_locator", "source_revision_id", "source_sha256", "source_byte_count",
    "selected_stream_index", "timebase_num", "timebase_den", "query_digest",
    "model_identity", "model_revision", "weights_sha256", "semantic_space_id",
    "output_root", "expires_at", "revoked",
})


@dataclass(frozen=True)
class QueryAnalysisPreflightScope:
    """Pre-model, pre-source-content scope checked at Gate 1 before model or source IO."""

    source_path: Path
    source_revision_id: str
    query_digest: str
    model_root: Path
    model_identity: str
    model_revision: str
    weights_sha256: str
    index_root: Path
    output_root: Path
    selected_stream_index: int | None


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


@dataclass(frozen=True)
class SyntheticFixtureGrant:
    """Explicit test-fixture scope; this type is never REAL authorization."""

    occurrence_id: str
    authorization_id: str
    generator: str
    source_locator: str
    source_revision_id: str
    source_sha256: str
    source_byte_count: int
    selected_stream_index: int
    timebase_num: int
    timebase_den: int
    query_digest: str
    model_identity: str
    model_revision: str
    weights_sha256: str
    semantic_space_id: str
    output_root: str
    expires_at: str
    record_digest: str


def load_synthetic_fixture_grant(path: str | Path) -> SyntheticFixtureGrant:
    """Load a canonical, explicit synthetic-only fixture grant record."""
    try:
        raw = Path(path).read_bytes()
        payload = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_INVALID") from exc
    if (not isinstance(payload, dict) or set(payload) != _SYNTHETIC_FIXTURE_FIELDS
            or raw not in (json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8"),
                           json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n")):
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_INVALID")
    for key in ("occurrence_id", "authorization_id", "generator", "source_locator", "source_revision_id", "model_identity", "model_revision", "semantic_space_id", "output_root", "expires_at"):
        if not isinstance(payload[key], str) or not payload[key].strip():
            raise _refuse("SYNTHETIC_FIXTURE_GRANT_INVALID")
    for key in ("source_sha256", "query_digest", "weights_sha256"):
        if not isinstance(payload[key], str) or not _SHA256.fullmatch(payload[key]):
            raise _refuse("SYNTHETIC_FIXTURE_GRANT_INVALID")
    for key in ("source_byte_count", "selected_stream_index", "timebase_num", "timebase_den"):
        if type(payload[key]) is not int or payload[key] < 0:
            raise _refuse("SYNTHETIC_FIXTURE_GRANT_INVALID")
    if payload["revoked"] is True:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_REVOKED")
    if (type(payload["schema_version"]) is not int or payload["schema_version"] != 1
            or payload["grant_kind"] != "SYNTHETIC_FIXTURE_ONLY"
            or payload["source_kind"] != "synthetic"
            or payload["operation"] != "analyze-local" or type(payload["revoked"]) is not bool
            or payload["revoked"] is not False
            or payload["timebase_num"] <= 0 or payload["timebase_den"] <= 0
            or not Path(payload["source_locator"]).is_absolute() or not Path(payload["output_root"]).is_absolute()):
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_INVALID")
    try:
        expiry = datetime.fromisoformat(payload["expires_at"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_INVALID") from exc
    if expiry.tzinfo is None or expiry.utcoffset() is None:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_INVALID")
    if expiry <= datetime.now(timezone.utc):
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_EXPIRED")
    return SyntheticFixtureGrant(
        occurrence_id=payload["occurrence_id"], authorization_id=payload["authorization_id"], generator=payload["generator"],
        source_locator=payload["source_locator"], source_revision_id=payload["source_revision_id"],
        source_sha256=payload["source_sha256"], source_byte_count=payload["source_byte_count"],
        selected_stream_index=payload["selected_stream_index"], timebase_num=payload["timebase_num"],
        timebase_den=payload["timebase_den"], query_digest=payload["query_digest"],
        model_identity=payload["model_identity"], model_revision=payload["model_revision"],
        weights_sha256=payload["weights_sha256"],
        semantic_space_id=payload["semantic_space_id"], output_root=payload["output_root"],
        expires_at=payload["expires_at"], record_digest=hashlib.sha256(raw.rstrip(b"\n")).hexdigest(),
    )


def require_synthetic_fixture_grant(
    grant: SyntheticFixtureGrant | None,
    scope: Mapping[str, Any],
    *,
    now: datetime | None = None,
    real_mode: bool = False,
) -> None:
    """Rebind an explicit fixture grant; it can never authorize REAL mode."""
    if real_mode or not isinstance(grant, SyntheticFixtureGrant):
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    if grant.expires_at is None:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_INVALID")
    try:
        expiry = datetime.fromisoformat(grant.expires_at.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_INVALID") from exc
    instant = now or datetime.now(timezone.utc)
    if expiry.tzinfo is None or expiry.utcoffset() is None or expiry <= instant:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_EXPIRED")
    expected = {
        "occurrence_id": grant.occurrence_id, "authorization_id": grant.authorization_id,
        "source_locator": grant.source_locator, "source_revision_id": grant.source_revision_id,
        "source_sha256": grant.source_sha256, "source_byte_count": grant.source_byte_count,
        "selected_stream_index": grant.selected_stream_index, "timebase_num": grant.timebase_num,
        "timebase_den": grant.timebase_den, "query_digest": grant.query_digest,
        "model_identity": grant.model_identity, "model_revision": grant.model_revision,
        "weights_sha256": grant.weights_sha256,
        "semantic_space_id": grant.semantic_space_id, "output_root": grant.output_root,
        "operation": "analyze-local",
    }
    if any(scope.get(key) != value for key, value in expected.items()):
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_SCOPE_MISMATCH")


def _same_path(left: Path, right: Path) -> bool:
    return Path(left).expanduser().resolve(strict=False) == Path(right).expanduser().resolve(strict=False)


def _refuse(code: str) -> PilotAuthorizationError:
    return PilotAuthorizationError(code)


def _loaded_authorization_record_digest(authorization: PilotAuthorization) -> str:
    """Reconstruct the canonical extended record before trusting its loader claim."""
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
    if authorization.corpus_separation_ref is not None or authorization.schema_version is not None:
        body["corpus_separation_ref"] = authorization.corpus_separation_ref
        body["schema_version"] = authorization.schema_version
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def _valid_stream_index(value: Any) -> bool:
    return type(value) is int and value >= 0


def _validate_authorization_common(
    authorization: PilotAuthorization | None,
    scope: QueryAnalysisPreflightScope | QueryAnalysisScope,
    *,
    now: datetime | None = None,
    full_scope: bool,
) -> PilotAuthorization:
    """Validate envelope integrity, lifecycle state, stages, streams, and scope."""
    if not isinstance(authorization, PilotAuthorization):
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    exact = ("authorization_id", "source_revision_id", "query_digest", "semantic_space_id", "model_identity",
             "index_digest", "local_only", "expires_at", "policy_digest", "scope_digest", "record_digest")
    if any(getattr(authorization, name, None) is None for name in exact):
        raise _refuse("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")
    if not isinstance(authorization.semantic_space_id, str) or not authorization.semantic_space_id.strip():
        raise _refuse("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")
    if authorization.record_digest != _loaded_authorization_record_digest(authorization):
        raise _refuse("QUERY_ANALYSIS_RECORD_DIGEST_MISMATCH")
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
    if full_scope:
        assert isinstance(scope, QueryAnalysisScope)
        if not isinstance(scope.source_sha256, str) or not _SHA256.fullmatch(scope.source_sha256):
            raise _refuse("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")
        if not isinstance(scope.semantic_space_id, str) or not scope.semantic_space_id.strip():
            raise _refuse("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")
    if set(authorization.allowed_stages) != _QUERY_STAGES:
        raise _refuse("QUERY_ANALYSIS_OPERATION_SCOPE_MISMATCH")
    if "refine" in authorization.allowed_stages:
        raise _refuse("QUERY_ANALYSIS_OPERATION_SCOPE_MISMATCH")
    if not _valid_stream_index(scope.selected_stream_index) or not _valid_stream_index(authorization.selected_stream_index):
        raise _refuse("QUERY_ANALYSIS_STREAM_SCOPE_REQUIRED")
    checks: list[tuple[bool, str]] = [
        (_same_path(authorization.source_path, scope.source_path), "SOURCE_PATH"),
        (authorization.source_revision_id == scope.source_revision_id, "SOURCE_REVISION"),
    ]
    if full_scope:
        assert isinstance(scope, QueryAnalysisScope)
        checks.append((authorization.source_sha256 == scope.source_sha256, "SOURCE_DIGEST"))
    checks.extend([
        (authorization.query_digest == scope.query_digest, "QUERY_DIGEST"),
        (_same_path(authorization.model_root, scope.model_root), "MODEL_ROOT"),
        (authorization.model_identity == scope.model_identity, "MODEL_IDENTITY"),
        (authorization.model_revision == scope.model_revision, "MODEL_REVISION"),
        (authorization.weights_sha256 == scope.weights_sha256, "WEIGHTS_DIGEST"),
    ])
    if full_scope:
        assert isinstance(scope, QueryAnalysisScope)
        checks.append((authorization.semantic_space_id == scope.semantic_space_id, "SEMANTIC_SPACE"))
    checks.extend([
        (_same_path(authorization.index_root, scope.index_root), "INDEX_ROOT"),
        (_same_path(authorization.output_root, scope.output_root), "OUTPUT_ROOT"),
        (authorization.selected_stream_index == scope.selected_stream_index, "STREAM"),
    ])
    for matched, name in checks:
        if not matched:
            raise _refuse(f"QUERY_ANALYSIS_{name}_SCOPE_MISMATCH")
    expected_index_digest = hashlib.sha256(
        json.dumps(str(Path(scope.index_root).resolve()), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if authorization.index_digest != expected_index_digest:
        raise _refuse("QUERY_ANALYSIS_INDEX_DIGEST_MISMATCH")
    return authorization


def preflight_query_analysis_authorization(
    authorization: PilotAuthorization | None,
    scope: QueryAnalysisPreflightScope,
    *,
    now: datetime | None = None,
) -> None:
    """Gate-1 preflight check before local model asset hashing or source IO.

    Passing preflight checks only confirms the CLI request aligns with the
    declared envelope; it neither verifies on-disk model assets nor proves
    cryptographic Owner identity. Full ``require_query_analysis_authorization``
    remains mandatory once model assets and source bytes are verified.
    """
    if not isinstance(scope, QueryAnalysisPreflightScope):
        raise _refuse("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")
    _validate_authorization_common(authorization, scope, now=now, full_scope=False)


def require_query_analysis_authorization(
    authorization: PilotAuthorization | None,
    scope: QueryAnalysisScope,
    *,
    now: datetime | None = None,
) -> None:
    """Verify full query-analysis scope including semantic space and source SHA-256."""
    if not isinstance(scope, QueryAnalysisScope):
        raise _refuse("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")
    _validate_authorization_common(authorization, scope, now=now, full_scope=True)


__all__ = [
    "QueryAnalysisPreflightScope", "QueryAnalysisScope", "SyntheticFixtureGrant",
    "load_synthetic_fixture_grant", "preflight_query_analysis_authorization",
    "require_query_analysis_authorization", "require_synthetic_fixture_grant",
]
