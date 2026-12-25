"""Fail-closed authorization boundary for a developer-local semantic pilot.

The authorization file is an owner-created control artifact.  Product code
only reads and validates it; it never manufactures one.  This module is kept
independent of the model loader so that an invalid authorization can be
rejected before decode, model construction, or index mutation.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping


class PilotAuthorizationError(ValueError):
    """Raised when a pilot authorization cannot be proven valid."""


_FIELDS = frozenset(
    {
        "source_path",
        "source_sha256",
        "purpose",
        "model_root",
        "model_revision",
        "weights_sha256",
        "runtime_root",
        "index_root",
        "output_root",
        "allowed_stages",
    }
)
_PREPARE_FIELDS = frozenset({"authorization_id", "source_revision_id", "query_digest", "semantic_space_id", "model_identity",
                             "index_digest", "local_only", "expires_at", "revoked", "selected_stream_index",
                             "record_digest", "policy_digest", "scope_digest"})
_SHA256 = 64
_REQUIRED_STAGES = frozenset({"decode", "embed", "index"})
_CORPUS_REF_FIELD = "corpus_separation_ref"
AUTHORIZATION_V2 = "vip_fvs.pilot_authorization.v2"
AUTHORIZATION_V3 = "vip_fvs.pilot_authorization.v3"
_AUTHORIZATION_V2 = AUTHORIZATION_V2
_AUTHORIZATION_V3 = AUTHORIZATION_V3
EMPTY_INDEX_SENTINEL: dict[str, str] = {
    "schema_version": "vip_fvs.index_state.empty.v1",
    "state": "EMPTY_PRE_BUILD",
}
EMPTY_INDEX_DIGEST = hashlib.sha256(
    json.dumps(EMPTY_INDEX_SENTINEL, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
).hexdigest()
_EXTENDED_MARKER_FIELDS = (
    "authorization_id",
    "source_revision_id",
    "model_identity",
    "query_digest",
    "semantic_space_id",
    "index_digest",
    "expires_at",
    "selected_stream_index",
    "record_digest",
    "policy_digest",
    "scope_digest",
    "corpus_separation_ref",
    "schema_version",
)
_RFC3339_DATETIME = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})$")


def _fail(reason: str) -> PilotAuthorizationError:
    return PilotAuthorizationError(reason)


def query_digest(query: str) -> str:
    """Canonical SHA-256 digest of a stripped UTF-8 query string."""
    if not isinstance(query, str):
        raise _fail("PILOT_AUTHORIZATION_QUERY_INVALID")
    canonical = json.dumps(query.strip(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def record_digest(authorization: PilotAuthorization | Mapping[str, Any]) -> str:
    """Canonical SHA-256 record digest over non-digest authorization fields."""
    if isinstance(authorization, Mapping):
        body = dict(authorization)
        body.pop("record_digest", None)
    elif isinstance(authorization, PilotAuthorization):
        body = {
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
        if authorization.corpus_separation_ref is not None:
            body["corpus_separation_ref"] = authorization.corpus_separation_ref
        if authorization.schema_version is not None:
            body["schema_version"] = authorization.schema_version
    else:
        raise _fail("PILOT_AUTHORIZATION_RECORD_INVALID")
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def index_digest(index_root: Path, *, generation_id: str | None = None) -> str:
    """Content-bound SHA-256 digest of index manifest/generation state.

    Resolves ``index_root`` so relative and symlinked index roots map to the
    same underlying directory, then hashes the sealed generation manifest
    bytes (matching ``fixture_editorial_cli.py``).  When ``index_root`` is
    uninitialized (does not exist yet or contains no generation directories),
    returns ``EMPTY_INDEX_DIGEST`` (the explicit pre-build sentinel).
    """
    root = Path(index_root).expanduser().resolve(strict=False)
    if root.exists() and not root.is_dir():
        raise _fail("PILOT_AUTHORIZATION_INDEX_ROOT_INVALID")
    generations_dir = root / "generations"
    if generations_dir.is_symlink():
        raise _fail("PILOT_AUTHORIZATION_INDEX_MANIFEST_INVALID")
    if not root.exists() or not generations_dir.exists():
        return EMPTY_INDEX_DIGEST
    if not generations_dir.is_dir():
        raise _fail("PILOT_AUTHORIZATION_INDEX_MANIFEST_INVALID")

    try:
        entries = sorted(
            (entry for entry in generations_dir.iterdir() if not entry.name.startswith(".")),
            key=lambda item: item.name,
        )
    except OSError as exc:
        raise _fail("PILOT_AUTHORIZATION_INDEX_MANIFEST_UNREADABLE") from exc
    if not entries:
        return EMPTY_INDEX_DIGEST

    manifests: list[tuple[str, bytes]] = []
    for entry in entries:
        if entry.is_symlink() or not entry.is_dir():
            raise _fail("PILOT_AUTHORIZATION_INDEX_MANIFEST_INVALID")
        manifest_path = entry / "manifest.json"
        if manifest_path.is_symlink() or not manifest_path.is_file():
            raise _fail("PILOT_AUTHORIZATION_INDEX_MANIFEST_INVALID")
        try:
            raw = manifest_path.read_bytes()
        except OSError as exc:
            raise _fail("PILOT_AUTHORIZATION_INDEX_MANIFEST_UNREADABLE") from exc
        manifests.append((entry.name, raw))

    if generation_id is not None:
        for gen_name, raw in manifests:
            if gen_name == generation_id:
                return hashlib.sha256(raw).hexdigest()
        raise _fail("PILOT_AUTHORIZATION_INDEX_MANIFEST_INVALID")

    if len(manifests) == 1:
        return hashlib.sha256(manifests[0][1]).hexdigest()

    state = {
        "schema_version": "vip_fvs.index_state.v1",
        "generations": [
            {
                "generation_id": gen_name,
                "manifest_sha256": hashlib.sha256(raw).hexdigest(),
            }
            for gen_name, raw in manifests
        ],
    }
    encoded = json.dumps(state, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _has_extended_fields(authorization: PilotAuthorization) -> bool:
    return any(getattr(authorization, field) is not None for field in _EXTENDED_MARKER_FIELDS)


def _absolute_path(value: Any, field: str) -> Path:
    if not isinstance(value, str) or not value:
        raise _fail(f"PILOT_AUTHORIZATION_{field.upper()}_INVALID")
    path = Path(value)
    if not path.is_absolute():
        raise _fail(f"PILOT_AUTHORIZATION_{field.upper()}_MUST_BE_ABSOLUTE")
    return path


def _digest(value: Any, field: str) -> str:
    if not isinstance(value, str) or len(value) != _SHA256:
        raise _fail(f"PILOT_AUTHORIZATION_{field.upper()}_INVALID")
    if any(char not in "0123456789abcdef" for char in value):
        raise _fail(f"PILOT_AUTHORIZATION_{field.upper()}_INVALID")
    return value


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _fail("PILOT_AUTHORIZATION_SCHEMA_INVALID")
        result[key] = value
    return result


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
        if self.schema_version is not None and self.schema_version not in (AUTHORIZATION_V2, AUTHORIZATION_V3):
            raise _fail("PILOT_AUTHORIZATION_SCHEMA_INVALID")
        if type(self.revoked) is not bool:
            raise _fail("PILOT_AUTHORIZATION_REVOCATION_FLAG_INVALID")
        for name in ("source_path", "model_root", "runtime_root", "index_root", "output_root"):
            value = getattr(self, name)
            if not isinstance(value, Path) or not value.is_absolute():
                raise _fail(f"PILOT_AUTHORIZATION_{name.upper()}_MUST_BE_ABSOLUTE")
        if not self.source_path.is_file():
            raise _fail("PILOT_AUTHORIZATION_SOURCE_NOT_REGULAR_FILE")
        if not isinstance(self.purpose, str) or not self.purpose.strip():
            raise _fail("PILOT_AUTHORIZATION_PURPOSE_REQUIRED")
        if not isinstance(self.model_revision, str) or not self.model_revision.strip():
            raise _fail("PILOT_AUTHORIZATION_MODEL_REVISION_REQUIRED")
        _digest(self.source_sha256, "source_sha256")
        _digest(self.weights_sha256, "weights_sha256")
        if not self.allowed_stages or any(not isinstance(stage, str) or not stage for stage in self.allowed_stages):
            raise _fail("PILOT_AUTHORIZATION_ALLOWED_STAGES_REQUIRED")
        if len(set(self.allowed_stages)) != len(self.allowed_stages):
            raise _fail("PILOT_AUTHORIZATION_ALLOWED_STAGES_DUPLICATED")
        if not _REQUIRED_STAGES.issubset(self.allowed_stages):
            raise _fail("PILOT_AUTHORIZATION_REQUIRED_STAGE_ABSENT")
        if self.query_digest is not None: _digest(self.query_digest, "query_digest")
        if self.index_digest is not None: _digest(self.index_digest, "index_digest")
        if self.record_digest is not None: _digest(self.record_digest, "record_digest")
        if self.policy_digest is not None: _digest(self.policy_digest, "policy_digest")
        if self.scope_digest is not None: _digest(self.scope_digest, "scope_digest")
        if self.corpus_separation_ref is not None:
            if self.schema_version not in (AUTHORIZATION_V2, AUTHORIZATION_V3):
                raise _fail("PILOT_AUTHORIZATION_SCHEMA_INVALID")
            from .corpus_separation import parse_reference
            object.__setattr__(self, "corpus_separation_ref", parse_reference(self.corpus_separation_ref))
        for name in ("authorization_id", "source_revision_id", "model_identity", "semantic_space_id"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise _fail(f"PILOT_AUTHORIZATION_{name.upper()}_INVALID")
        if self.expires_at is not None:
            if not isinstance(self.expires_at, str) or not _RFC3339_DATETIME.fullmatch(self.expires_at):
                raise _fail("PILOT_AUTHORIZATION_EXPIRY_INVALID")
            try:
                expiry = datetime.fromisoformat(self.expires_at.replace("Z", "+00:00"))
            except ValueError as exc:
                raise _fail("PILOT_AUTHORIZATION_EXPIRY_INVALID") from exc
            if expiry.tzinfo is None or expiry.utcoffset() is None:
                raise _fail("PILOT_AUTHORIZATION_EXPIRY_INVALID")
        if self.local_only is not None and self.local_only is not True:
            raise _fail("PILOT_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
        if _has_extended_fields(self) and self.local_only is not True:
            raise _fail("PILOT_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
        if self.selected_stream_index is not None and (type(self.selected_stream_index) is not int or self.selected_stream_index < 0):
            raise _fail("PILOT_AUTHORIZATION_STREAM_INVALID")


def load_pilot_authorization(path: Path) -> PilotAuthorization:
    """Load exactly one JSON object from a regular local authorization file."""

    candidate = Path(path)
    if not candidate.is_file():
        raise _fail("REAL_MEDIA_AUTHORIZATION_REQUIRED")
    try:
        raw = json.loads(candidate.read_text(encoding="utf-8"), object_pairs_hook=_unique_json_object)
    except PilotAuthorizationError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise _fail("PILOT_AUTHORIZATION_UNREADABLE") from exc
    base_fields = _FIELDS
    prepare_fields = _FIELDS | _PREPARE_FIELDS
    prepare_v3 = prepare_fields | {"schema_version"}
    prepare_with_ref = prepare_fields | {_CORPUS_REF_FIELD, "schema_version"}
    raw_keys = set(raw) if isinstance(raw, Mapping) else set()
    extended = isinstance(raw, Mapping) and raw_keys in (prepare_fields, prepare_v3, prepare_with_ref)
    if not isinstance(raw, Mapping) or raw_keys not in (base_fields, prepare_fields, prepare_v3, prepare_with_ref):
        raise _fail("PILOT_AUTHORIZATION_SCHEMA_INVALID")
    if extended:
        if raw_keys == prepare_v3 and raw.get("schema_version") != AUTHORIZATION_V3:
            raise _fail("PILOT_AUTHORIZATION_SCHEMA_INVALID")
        if _CORPUS_REF_FIELD in raw and raw.get("schema_version") not in (AUTHORIZATION_V2, AUTHORIZATION_V3):
            raise _fail("PILOT_AUTHORIZATION_SCHEMA_INVALID")
        if type(raw.get("revoked")) is not bool:
            raise _fail("PILOT_AUTHORIZATION_REVOCATION_FLAG_INVALID")
        if raw.get("local_only") is not True:
            raise _fail("PILOT_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
        supplied = raw.get("record_digest")
        expected = record_digest(raw)
        if supplied != expected:
            raise _fail("PILOT_AUTHORIZATION_RECORD_DIGEST_MISMATCH")
    stages = raw["allowed_stages"]
    if not isinstance(stages, list) or any(not isinstance(item, str) for item in stages):
        raise _fail("PILOT_AUTHORIZATION_ALLOWED_STAGES_INVALID")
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
        allowed_stages=tuple(stages),
        authorization_id=raw.get("authorization_id"), source_revision_id=raw.get("source_revision_id"),
        model_identity=raw.get("model_identity"),
        query_digest=raw.get("query_digest"), semantic_space_id=raw.get("semantic_space_id"),
        index_digest=raw.get("index_digest"), local_only=raw.get("local_only"),
        expires_at=raw.get("expires_at"), revoked=raw.get("revoked", False),
        selected_stream_index=raw.get("selected_stream_index"), record_digest=raw.get("record_digest"),
        policy_digest=raw.get("policy_digest"), scope_digest=raw.get("scope_digest"),
        corpus_separation_ref=raw.get(_CORPUS_REF_FIELD),
        schema_version=raw.get("schema_version"),
    )


def _contract_value(contract: Any, *names: str) -> Any:
    for name in names:
        if hasattr(contract, name):
            return getattr(contract, name)
    raise _fail("PILOT_AUTHORIZATION_MODEL_CONTRACT_INVALID")


def _same_path(left: Path, right: Path) -> bool:
    return left.resolve(strict=False) == right.resolve(strict=False)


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
    require_local_only: bool = False,
) -> None:
    """Validate authorization and current source identity immediately pre-use."""

    if authorization is None:
        raise _fail("REAL_MEDIA_AUTHORIZATION_REQUIRED")
    if authorization.revoked:
        raise _fail("PILOT_AUTHORIZATION_REVOKED")
    if authorization.local_only is False or (
        (require_local_only or authorization.local_only is not None or _has_extended_fields(authorization))
        and authorization.local_only is not True
    ):
        raise _fail("PILOT_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
    if authorization.expires_at is not None:
        try:
            expiry = datetime.fromisoformat(str(authorization.expires_at).replace("Z", "+00:00"))
        except (TypeError, ValueError) as exc:
            raise _fail("PILOT_AUTHORIZATION_EXPIRY_INVALID") from exc
        if expiry.tzinfo is None or expiry.utcoffset() is None:
            raise _fail("PILOT_AUTHORIZATION_EXPIRY_INVALID")
        if expiry <= datetime.now(timezone.utc):
            raise _fail("PILOT_AUTHORIZATION_EXPIRED")
    source = Path(source_path)
    if not source.is_file() or not _same_path(authorization.source_path, source):
        raise _fail("PILOT_AUTHORIZATION_SOURCE_PATH_MISMATCH")
    # All non-content scope predicates must be checked before the caller opens
    # source bytes. The default retains the historical one-call API, but hashes
    # only after every identity predicate below has passed.
    if not _same_path(authorization.index_root, Path(index_root)):
        raise _fail("PILOT_AUTHORIZATION_INDEX_ROOT_MISMATCH")
    if not _same_path(authorization.output_root, Path(output_root)):
        raise _fail("PILOT_AUTHORIZATION_OUTPUT_ROOT_MISMATCH")
    try:
        contract_root = Path(_contract_value(model_contract, "model_root"))
        revision = _contract_value(model_contract, "model_revision", "revision")
        weights = _contract_value(model_contract, "weights_sha256")
    except (TypeError, ValueError):
        raise
    if not _same_path(authorization.model_root, contract_root):
        raise _fail("PILOT_AUTHORIZATION_MODEL_ROOT_MISMATCH")
    if revision != authorization.model_revision:
        raise _fail("PILOT_AUTHORIZATION_MODEL_REVISION_MISMATCH")
    if weights != authorization.weights_sha256:
        raise _fail("PILOT_AUTHORIZATION_WEIGHTS_DIGEST_MISMATCH")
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
    verify_index_digest: bool = True,
) -> None:
    """Validate the extended REAL prepare envelope before model construction."""
    if authorization is None or authorization.record_digest is None:
        raise _fail("PREPARE_AUTHORIZATION_RECORD_DIGEST_REQUIRED")
    if type(authorization.revoked) is not bool:
        raise _fail("PREPARE_AUTHORIZATION_EXACT_ENVELOPE_INVALID")
    try:
        _digest(authorization.record_digest, "record_digest")
    except PilotAuthorizationError as exc:
        raise _fail("PREPARE_AUTHORIZATION_RECORD_DIGEST_INVALID") from exc
    if authorization.record_digest != record_digest(authorization):
        raise _fail("PREPARE_AUTHORIZATION_RECORD_DIGEST_MISMATCH")
    required = ("authorization_id", "source_revision_id", "query_digest", "semantic_space_id",
                "model_identity", "index_digest", "local_only", "expires_at", "policy_digest", "scope_digest")
    if any(getattr(authorization, field, None) is None for field in required):
        raise _fail("PREPARE_AUTHORIZATION_EXACT_SCOPE_REQUIRED")
    if authorization.schema_version != AUTHORIZATION_V3:
        raise _fail("PREPARE_AUTHORIZATION_SCHEMA_VERSION_MISMATCH")
    if authorization.local_only is not True or authorization.revoked:
        raise _fail("PREPARE_AUTHORIZATION_REVOKED" if authorization.revoked else "PREPARE_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
    source = Path(source_path)
    if not _same_path(authorization.source_path, source):
        raise _fail("PREPARE_AUTHORIZATION_SOURCE_PATH_MISMATCH")
    # Source-content identity is deliberately checked last. Callers that own a
    # verified snapshot pass verify_source_digest=False here, then capture and
    # compare source bytes only after this complete scope validation succeeds.
    if source_revision_id != authorization.source_revision_id:
        raise _fail("PREPARE_AUTHORIZATION_SOURCE_REVISION_ID_MISMATCH")
    expected_query_digest = query_digest(query)
    if expected_query_digest != authorization.query_digest:
        raise _fail("PREPARE_AUTHORIZATION_QUERY_DIGEST_MISMATCH")
    if not _same_path(authorization.model_root, Path(model_root)):
        raise _fail("PREPARE_AUTHORIZATION_MODEL_ROOT_MISMATCH")
    if model_identity != authorization.model_identity:
        raise _fail("PREPARE_AUTHORIZATION_MODEL_IDENTITY_MISMATCH")
    if model_revision != authorization.model_revision:
        raise _fail("PREPARE_AUTHORIZATION_MODEL_REVISION_MISMATCH")
    if weights_sha256 != authorization.weights_sha256:
        raise _fail("PREPARE_AUTHORIZATION_WEIGHTS_DIGEST_MISMATCH")
    if semantic_space_id is not None and authorization.semantic_space_id != semantic_space_id:
        raise _fail("PREPARE_AUTHORIZATION_SEMANTIC_SPACE_ID_MISMATCH")
    if not _same_path(authorization.index_root, Path(index_root)):
        raise _fail("PREPARE_AUTHORIZATION_INDEX_ROOT_MISMATCH")
    if verify_index_digest and authorization.index_digest != index_digest(Path(index_root)):
        raise _fail("PREPARE_AUTHORIZATION_INDEX_DIGEST_MISMATCH")
    if not _same_path(authorization.output_root, Path(output_root)):
        raise _fail("PREPARE_AUTHORIZATION_OUTPUT_ROOT_MISMATCH")
    if selected_stream_index is not None and authorization.selected_stream_index != selected_stream_index:
        raise _fail("PREPARE_AUTHORIZATION_STREAM_SCOPE_MISMATCH")
    try:
        expiry = datetime.fromisoformat(str(authorization.expires_at).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise _fail("PREPARE_AUTHORIZATION_EXPIRY_INVALID") from exc
    if expiry.tzinfo is None:
        raise _fail("PREPARE_AUTHORIZATION_EXPIRY_INVALID")
    if expiry <= (now or datetime.now(timezone.utc)):
        raise _fail("PREPARE_AUTHORIZATION_EXPIRED")
    stages = set(authorization.allowed_stages)
    required_stages = {"decode", "embed", "index", "probe", "retrieve", "refine"}
    if not required_stages.issubset(stages):
        raise _fail("PREPARE_AUTHORIZATION_OPERATION_SCOPE_MISMATCH")
    if verify_source_digest and _sha256(source) != authorization.source_sha256:
        raise _fail("PREPARE_AUTHORIZATION_SOURCE_DIGEST_MISMATCH")


def require_snapshot_lifecycle(authorization: PilotAuthorization | None, *, required_stages: set[str]) -> None:
    """Require explicit active local lifecycle/scope fields before snapshot capture."""
    if not isinstance(authorization, PilotAuthorization):
        raise _fail("PILOT_AUTHORIZATION_REQUIRED")
    if not authorization.authorization_id or not authorization.source_revision_id:
        raise _fail("PILOT_AUTHORIZATION_SNAPSHOT_BINDING_REQUIRED")
    if authorization.local_only is not True:
        raise _fail("PILOT_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
    if type(authorization.revoked) is not bool or authorization.revoked:
        raise _fail("PILOT_AUTHORIZATION_REVOKED")
    if not isinstance(authorization.expires_at, str) or not authorization.expires_at:
        raise _fail("PILOT_AUTHORIZATION_EXPIRY_REQUIRED")
    try:
        expiry = datetime.fromisoformat(authorization.expires_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise _fail("PILOT_AUTHORIZATION_EXPIRY_INVALID") from exc
    if expiry.tzinfo is None or expiry.utcoffset() is None:
        raise _fail("PILOT_AUTHORIZATION_EXPIRY_INVALID")
    if expiry <= datetime.now(timezone.utc):
        raise _fail("PILOT_AUTHORIZATION_EXPIRED")
    if not required_stages.issubset(set(authorization.allowed_stages)):
        raise _fail("PILOT_AUTHORIZATION_OPERATION_SCOPE_MISMATCH")


__all__ = [
    "AUTHORIZATION_V2",
    "AUTHORIZATION_V3",
    "EMPTY_INDEX_DIGEST",
    "EMPTY_INDEX_SENTINEL",
    "PilotAuthorization",
    "PilotAuthorizationError",
    "index_digest",
    "load_pilot_authorization",
    "query_digest",
    "record_digest",
    "require_pilot_authorization",
    "require_prepare_authorization",
    "require_snapshot_lifecycle",
]
