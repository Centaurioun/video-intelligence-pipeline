"""Internal validation helpers for ``vip_fvs.pilot_authorization``."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Callable, Mapping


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
_PREPARE_FIELDS = frozenset(
    {
        "authorization_id",
        "source_revision_id",
        "query_digest",
        "semantic_space_id",
        "model_identity",
        "index_digest",
        "local_only",
        "expires_at",
        "revoked",
        "selected_stream_index",
        "record_digest",
        "policy_digest",
        "scope_digest",
    }
)
_EXTENDED_OPTIONAL_FIELDS = (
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
_PATH_FIELDS = ("source_path", "model_root", "runtime_root", "index_root", "output_root")
_OPTIONAL_DIGEST_FIELDS = ("query_digest", "index_digest", "record_digest", "policy_digest", "scope_digest")
_OPTIONAL_TEXT_FIELDS = ("authorization_id", "source_revision_id", "model_identity", "semantic_space_id")
_PREPARE_REQUIRED_FIELDS = (
    "authorization_id",
    "source_revision_id",
    "query_digest",
    "semantic_space_id",
    "model_identity",
    "index_digest",
    "local_only",
    "expires_at",
    "policy_digest",
    "scope_digest",
)
_REQUIRED_STAGES = frozenset({"decode", "embed", "index"})
_PREPARE_REQUIRED_STAGES = frozenset({"decode", "embed", "index", "probe", "retrieve", "refine"})
_CORPUS_REF_FIELD = "corpus_separation_ref"
_AUTHORIZATION_V2 = "vip_fvs.pilot_authorization.v2"
_HEX_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_RFC3339_DATETIME = re.compile(
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})$"
)


@dataclass(frozen=True)
class PrepareScope:
    """Bundled prepare-authorization scope arguments."""

    source_path: Path
    source_revision_id: str
    query: str
    model_root: Path
    model_identity: str
    model_revision: str
    weights_sha256: str
    semantic_space_id: str | None
    index_root: Path
    output_root: Path
    selected_stream_index: int | None
    now: datetime | None


def _fail(reason: str) -> PilotAuthorizationError:
    return PilotAuthorizationError(reason)


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise _fail(reason)


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value)


def _all_nonempty_str(values: tuple[str, ...]) -> bool:
    return all(_is_nonempty_str(item) for item in values)


def _absolute_path(value: Any, field: str) -> Path:
    _require(_is_nonempty_str(value), f"PILOT_AUTHORIZATION_{field.upper()}_INVALID")
    path = Path(value)
    _require(path.is_absolute(), f"PILOT_AUTHORIZATION_{field.upper()}_MUST_BE_ABSOLUTE")
    return path


def _digest(value: Any, field: str) -> str:
    is_valid = isinstance(value, str) and bool(_HEX_SHA256.fullmatch(value))
    _require(is_valid, f"PILOT_AUTHORIZATION_{field.upper()}_INVALID")
    return value


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        _require(key not in result, "PILOT_AUTHORIZATION_SCHEMA_INVALID")
        result[key] = value
    return result


def _is_extended_authorization(authorization: Any) -> bool:
    return any(getattr(authorization, name, None) is not None for name in _EXTENDED_OPTIONAL_FIELDS)


def _same_path(left: Path, right: Path) -> bool:
    return left.resolve(strict=False) == right.resolve(strict=False)


def _contract_value(contract: Any, *names: str) -> Any:
    for name in names:
        if hasattr(contract, name):
            return getattr(contract, name)
    raise _fail("PILOT_AUTHORIZATION_MODEL_CONTRACT_INVALID")


def _validate_required_text(value: Any, reason: str) -> None:
    is_valid = isinstance(value, str) and bool(value.strip())
    _require(is_valid, reason)


def _validate_local_only(authorization: Any) -> None:
    if authorization.local_only is True:
        return
    needs_true = _is_extended_authorization(authorization) or authorization.local_only is not None
    _require(not needs_true, "PILOT_AUTHORIZATION_LOCAL_ONLY_REQUIRED")


def _validate_required_paths(authorization: Any) -> None:
    for name in _PATH_FIELDS:
        value = getattr(authorization, name)
        is_abs = isinstance(value, Path) and value.is_absolute()
        _require(is_abs, f"PILOT_AUTHORIZATION_{name.upper()}_MUST_BE_ABSOLUTE")
    _require(authorization.source_path.is_file(), "PILOT_AUTHORIZATION_SOURCE_NOT_REGULAR_FILE")


def _validate_allowed_stages(stages: tuple[str, ...]) -> None:
    _require(bool(stages) and _all_nonempty_str(stages), "PILOT_AUTHORIZATION_ALLOWED_STAGES_REQUIRED")
    _require(len(set(stages)) == len(stages), "PILOT_AUTHORIZATION_ALLOWED_STAGES_DUPLICATED")
    _require(_REQUIRED_STAGES.issubset(stages), "PILOT_AUTHORIZATION_REQUIRED_STAGE_ABSENT")


def _validate_optional_digests(authorization: Any) -> None:
    for name in _OPTIONAL_DIGEST_FIELDS:
        value = getattr(authorization, name)
        if value is not None:
            _digest(value, name)


def _validate_corpus_ref(authorization: Any) -> None:
    if authorization.corpus_separation_ref is None:
        return
    _require(authorization.schema_version == _AUTHORIZATION_V2, "PILOT_AUTHORIZATION_SCHEMA_INVALID")
    from .corpus_separation import parse_reference

    object.__setattr__(
        authorization,
        "corpus_separation_ref",
        parse_reference(authorization.corpus_separation_ref),
    )


def _validate_optional_strings(authorization: Any) -> None:
    for name in _OPTIONAL_TEXT_FIELDS:
        value = getattr(authorization, name)
        if value is not None:
            _validate_required_text(value, f"PILOT_AUTHORIZATION_{name.upper()}_INVALID")


def _parse_iso_expiry(raw_expiry: Any, invalid_reason: str) -> datetime:
    try:
        expiry = datetime.fromisoformat(str(raw_expiry).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise _fail(invalid_reason) from exc
    has_tz = expiry.tzinfo is not None and expiry.utcoffset() is not None
    _require(has_tz, invalid_reason)
    return expiry


def _validate_post_init_expiry(expires_at: Any) -> None:
    if expires_at is None:
        return
    is_rfc = isinstance(expires_at, str) and bool(_RFC3339_DATETIME.fullmatch(expires_at))
    _require(is_rfc, "PILOT_AUTHORIZATION_EXPIRY_INVALID")
    _parse_iso_expiry(expires_at, "PILOT_AUTHORIZATION_EXPIRY_INVALID")


def _validate_stream_index(selected_stream_index: Any) -> None:
    if selected_stream_index is None:
        return
    is_valid = type(selected_stream_index) is int and selected_stream_index >= 0
    _require(is_valid, "PILOT_AUTHORIZATION_STREAM_INVALID")


def validate_pilot_authorization_fields(authorization: Any) -> None:
    """Validate all invariants enforced by ``PilotAuthorization.__post_init__``."""
    valid_schema = authorization.schema_version is None or authorization.schema_version == _AUTHORIZATION_V2
    _require(valid_schema, "PILOT_AUTHORIZATION_SCHEMA_INVALID")
    _require(type(authorization.revoked) is bool, "PILOT_AUTHORIZATION_REVOCATION_FLAG_INVALID")
    _validate_required_paths(authorization)
    _validate_required_text(authorization.purpose, "PILOT_AUTHORIZATION_PURPOSE_REQUIRED")
    _validate_required_text(authorization.model_revision, "PILOT_AUTHORIZATION_MODEL_REVISION_REQUIRED")
    _digest(authorization.source_sha256, "source_sha256")
    _digest(authorization.weights_sha256, "weights_sha256")
    _validate_allowed_stages(authorization.allowed_stages)
    _validate_optional_digests(authorization)
    _validate_corpus_ref(authorization)
    _validate_optional_strings(authorization)
    _validate_post_init_expiry(authorization.expires_at)
    _validate_local_only(authorization)
    _validate_stream_index(authorization.selected_stream_index)


def read_authorization_json(path: Path) -> Any:
    """Read and parse a regular JSON authorization file with unique keys."""
    candidate = Path(path)
    _require(candidate.is_file(), "REAL_MEDIA_AUTHORIZATION_REQUIRED")
    try:
        return json.loads(candidate.read_text(encoding="utf-8"), object_pairs_hook=_unique_json_object)
    except PilotAuthorizationError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise _fail("PILOT_AUTHORIZATION_UNREADABLE") from exc


def validate_raw_authorization_schema(raw: Any) -> bool:
    """Verify top-level key set and return whether the payload is extended."""
    prepare_fields = _FIELDS | _PREPARE_FIELDS
    prepare_with_ref = prepare_fields | {_CORPUS_REF_FIELD, "schema_version"}
    is_valid = isinstance(raw, Mapping) and set(raw) in (_FIELDS, prepare_fields, prepare_with_ref)
    _require(is_valid, "PILOT_AUTHORIZATION_SCHEMA_INVALID")
    return set(raw) in (prepare_fields, prepare_with_ref)


def _verify_raw_record_digest(raw: Mapping[str, Any]) -> None:
    body = dict(raw)
    supplied = body.pop("record_digest", None)
    expected = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    _require(supplied == expected, "PILOT_AUTHORIZATION_RECORD_DIGEST_MISMATCH")


def validate_extended_raw_authorization(raw: Mapping[str, Any]) -> None:
    """Validate extended/v2 raw JSON payload fields before dataclass construction."""
    _require(type(raw.get("revoked")) is bool, "PILOT_AUTHORIZATION_REVOCATION_FLAG_INVALID")
    _require(raw.get("local_only") is True, "PILOT_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
    _verify_raw_record_digest(raw)
    valid_v2 = _CORPUS_REF_FIELD not in raw or raw.get("schema_version") == _AUTHORIZATION_V2
    _require(valid_v2, "PILOT_AUTHORIZATION_SCHEMA_INVALID")


def validate_raw_allowed_stages(raw: Mapping[str, Any]) -> tuple[str, ...]:
    """Validate raw ``allowed_stages`` list and return it as a tuple."""
    stages = raw["allowed_stages"]
    is_str_list = isinstance(stages, list) and all(isinstance(item, str) for item in stages)
    _require(is_str_list, "PILOT_AUTHORIZATION_ALLOWED_STAGES_INVALID")
    return tuple(stages)


def validate_pilot_lifecycle(authorization: Any) -> None:
    """Validate active local lifecycle fields for ``require_pilot_authorization``."""
    _require(authorization is not None, "REAL_MEDIA_AUTHORIZATION_REQUIRED")
    _require(not authorization.revoked, "PILOT_AUTHORIZATION_REVOKED")
    _validate_local_only(authorization)
    if authorization.expires_at is None:
        return
    expiry = _parse_iso_expiry(authorization.expires_at, "PILOT_AUTHORIZATION_EXPIRY_INVALID")
    _require(expiry > datetime.now(timezone.utc), "PILOT_AUTHORIZATION_EXPIRED")


def validate_pilot_paths(authorization: Any, source: Path, index_root: Path, output_root: Path) -> None:
    """Validate source, index, and output path bindings for pilot authorization."""
    valid_source = source.is_file() and _same_path(authorization.source_path, source)
    _require(valid_source, "PILOT_AUTHORIZATION_SOURCE_PATH_MISMATCH")
    _require(_same_path(authorization.index_root, Path(index_root)), "PILOT_AUTHORIZATION_INDEX_ROOT_MISMATCH")
    _require(_same_path(authorization.output_root, Path(output_root)), "PILOT_AUTHORIZATION_OUTPUT_ROOT_MISMATCH")


def validate_pilot_model_contract(authorization: Any, model_contract: Any) -> None:
    """Validate model contract root, revision, and weights against authorization."""
    contract_root = Path(_contract_value(model_contract, "model_root"))
    revision = _contract_value(model_contract, "model_revision", "revision")
    weights = _contract_value(model_contract, "weights_sha256")
    _require(_same_path(authorization.model_root, contract_root), "PILOT_AUTHORIZATION_MODEL_ROOT_MISMATCH")
    _require(revision == authorization.model_revision, "PILOT_AUTHORIZATION_MODEL_REVISION_MISMATCH")
    _require(weights == authorization.weights_sha256, "PILOT_AUTHORIZATION_WEIGHTS_DIGEST_MISMATCH")


def _validate_prepare_record_digest_format(record_digest: Any) -> None:
    try:
        _digest(record_digest, "record_digest")
    except PilotAuthorizationError as exc:
        raise _fail("PREPARE_AUTHORIZATION_RECORD_DIGEST_INVALID") from exc


def _has_required_prepare_fields(authorization: Any) -> bool:
    return all(getattr(authorization, field, None) is not None for field in _PREPARE_REQUIRED_FIELDS)


def validate_prepare_envelope(authorization: Any) -> None:
    """Validate required envelope fields before record digest recomputation."""
    has_digest = authorization is not None and getattr(authorization, "record_digest", None) is not None
    _require(has_digest, "PREPARE_AUTHORIZATION_RECORD_DIGEST_REQUIRED")
    _validate_prepare_record_digest_format(authorization.record_digest)
    _require(getattr(authorization, "local_only", None) is True, "PREPARE_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
    _require(_has_required_prepare_fields(authorization), "PREPARE_AUTHORIZATION_EXACT_SCOPE_REQUIRED")


def validate_prepare_record_integrity(authorization: Any, record_digest_fn: Callable[[Any], str]) -> None:
    """Verify canonical record digest and active revocation flag."""
    try:
        expected_record_digest = record_digest_fn(authorization)
    except (AttributeError, TypeError, ValueError) as exc:
        raise _fail("PREPARE_AUTHORIZATION_RECORD_DIGEST_MISMATCH") from exc
    _require(authorization.record_digest == expected_record_digest, "PREPARE_AUTHORIZATION_RECORD_DIGEST_MISMATCH")
    _require(not authorization.revoked, "PREPARE_AUTHORIZATION_REVOKED")


def validate_prepare_source_and_query(
    authorization: Any,
    scope: PrepareScope,
    query_digest_fn: Callable[[str], str],
) -> None:
    """Verify source path, source revision, and canonical query digest."""
    _require(_same_path(authorization.source_path, scope.source_path), "PREPARE_AUTHORIZATION_SOURCE_PATH_MISMATCH")
    _require(scope.source_revision_id == authorization.source_revision_id, "PREPARE_AUTHORIZATION_SOURCE_REVISION_ID_MISMATCH")
    _require(query_digest_fn(scope.query) == authorization.query_digest, "PREPARE_AUTHORIZATION_QUERY_DIGEST_MISMATCH")


def validate_prepare_model(authorization: Any, scope: PrepareScope) -> None:
    """Verify model root, identity, revision, and weights digest."""
    _require(_same_path(authorization.model_root, Path(scope.model_root)), "PREPARE_AUTHORIZATION_MODEL_ROOT_MISMATCH")
    _require(scope.model_identity == authorization.model_identity, "PREPARE_AUTHORIZATION_MODEL_IDENTITY_MISMATCH")
    _require(scope.model_revision == authorization.model_revision, "PREPARE_AUTHORIZATION_MODEL_REVISION_MISMATCH")
    _require(scope.weights_sha256 == authorization.weights_sha256, "PREPARE_AUTHORIZATION_WEIGHTS_DIGEST_MISMATCH")


def validate_prepare_index_and_output(
    authorization: Any,
    scope: PrepareScope,
    index_digest_fn: Callable[[Path], str],
) -> None:
    """Verify semantic space, index root/digest, and output root."""
    space_ok = scope.semantic_space_id is None or authorization.semantic_space_id == scope.semantic_space_id
    _require(space_ok, "PREPARE_AUTHORIZATION_SEMANTIC_SPACE_ID_MISMATCH")
    _require(_same_path(authorization.index_root, Path(scope.index_root)), "PREPARE_AUTHORIZATION_INDEX_ROOT_MISMATCH")
    _require(authorization.index_digest == index_digest_fn(scope.index_root), "PREPARE_AUTHORIZATION_INDEX_DIGEST_MISMATCH")
    _require(_same_path(authorization.output_root, Path(scope.output_root)), "PREPARE_AUTHORIZATION_OUTPUT_ROOT_MISMATCH")


def validate_prepare_stream_expiry_stages(authorization: Any, scope: PrepareScope) -> None:
    """Verify stream binding, expiry timestamp, and allowed operation stages."""
    stream_ok = scope.selected_stream_index is None or authorization.selected_stream_index == scope.selected_stream_index
    _require(stream_ok, "PREPARE_AUTHORIZATION_STREAM_SCOPE_MISMATCH")
    expiry = _parse_iso_expiry(authorization.expires_at, "PREPARE_AUTHORIZATION_EXPIRY_INVALID")
    _require(expiry > (scope.now or datetime.now(timezone.utc)), "PREPARE_AUTHORIZATION_EXPIRED")
    stages_ok = _PREPARE_REQUIRED_STAGES.issubset(set(authorization.allowed_stages))
    _require(stages_ok, "PREPARE_AUTHORIZATION_OPERATION_SCOPE_MISMATCH")


def validate_snapshot_lifecycle_fields(authorization: Any, required_stages: set[str]) -> None:
    """Validate active local lifecycle fields required before snapshot capture."""
    has_binding = bool(authorization.authorization_id) and bool(authorization.source_revision_id)
    _require(has_binding, "PILOT_AUTHORIZATION_SNAPSHOT_BINDING_REQUIRED")
    _require(authorization.local_only is True, "PILOT_AUTHORIZATION_LOCAL_ONLY_REQUIRED")
    not_revoked = type(authorization.revoked) is bool and not authorization.revoked
    _require(not_revoked, "PILOT_AUTHORIZATION_REVOKED")
    _require(_is_nonempty_str(authorization.expires_at), "PILOT_AUTHORIZATION_EXPIRY_REQUIRED")
    expiry = _parse_iso_expiry(authorization.expires_at, "PILOT_AUTHORIZATION_EXPIRY_INVALID")
    _require(expiry > datetime.now(timezone.utc), "PILOT_AUTHORIZATION_EXPIRED")
    _require(required_stages.issubset(set(authorization.allowed_stages)), "PILOT_AUTHORIZATION_OPERATION_SCOPE_MISMATCH")
