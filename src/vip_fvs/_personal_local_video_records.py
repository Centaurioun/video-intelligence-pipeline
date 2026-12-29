"""Immutable digest-pinned Personal Local contract records and validators."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import math
import re
from pathlib import PurePath
from types import MappingProxyType
from typing import Any, Callable, ClassVar, Iterable, Mapping

from gate0.canonical_json import canonical_bytes

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_ATTEMPT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
_I64_MIN = -(1 << 63)
_I64_MAX = (1 << 63) - 1
_MAX_CANONICAL_RECORD_BYTES = 1_048_576

_TECHNICAL_KEYS = {
    "model": {"identity", "revision", "weights_sha256", "artifact_inventory_sha256"},
    "processor": {"identity", "revision", "artifact_inventory_sha256"},
    "runtime": {"identity", "version", "runtime_lock_sha256", "implementation_sha256", "package_set_sha256"},
    "application": {"identity", "version", "implementation_sha256"},
    "modality_profile": {"identity", "point_fingerprint", "video_fingerprint"},
}
_TECHNICAL_DIGEST_KEYS = {
    "model": frozenset({"weights_sha256", "artifact_inventory_sha256"}),
    "processor": frozenset({"artifact_inventory_sha256"}),
    "runtime": frozenset({"runtime_lock_sha256", "implementation_sha256", "package_set_sha256"}),
    "application": frozenset({"implementation_sha256"}),
    "modality_profile": frozenset({"point_fingerprint", "video_fingerprint"}),
}
_RESOURCE_KEYS = {
    "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
    "max_encoded_inputs", "max_constructors",
}
_RETENTION_KEYS = {
    "retain_source_media", "retain_prepared_inputs", "retain_vectors",
    "retain_debug_artifacts", "expires_after_days",
}
_RETENTION_BOOL_KEYS = frozenset(_RETENTION_KEYS - {"expires_after_days"})
_PREVIEW_IDENTITY_PAIRS = (
    ("application_identity", "application"),
    ("model_identity", "model"),
    ("processor_identity", "processor"),
    ("runtime_identity", "runtime"),
)
_ACCOUNTING_KEYS = frozenset({
    "physical_constructor_entries",
    "build_encoding_attempts",
    "build_encoding_successes",
    "query_encoding_attempts",
    "query_encoding_successes",
    "persisted_window_count",
    "elapsed_wall_clock_ms",
})
_RESOURCE_OBSERVATION_METRIC_KEYS = ("rss_bytes", "mps_driver_bytes", "temp_bytes")
_RESOURCE_OBSERVATION_ALL_KEYS = frozenset((*_RESOURCE_OBSERVATION_METRIC_KEYS, "classification"))
_BATCH_MEMBER_FIELDS = frozenset({
    "source_identity", "source_revision_id", "source_sha256", "preview_sha256", "attempt_ids",
})
_ATTEMPT_STATES = frozenset({"RESERVED", "SUCCEEDED", "FAILED", "INTERRUPTED"})
_TERMINAL_DISPOSITIONS = frozenset({"FAILED", "INTERRUPTED", "SUCCEEDED"})
_ALLOWED_FAILURE_CLASSIFICATIONS = frozenset({
    ("PUBLIC_RESULT_PROJECTION", "PUBLIC_RESULT_PROJECTION_REJECTED"),
    ("PRODUCER", "FAILED"),
    ("PRODUCER", "INTERRUPTED"),
})


class PersonalLocalContractError(ValueError):
    """A Personal Local record is malformed, stale, or not independently pinned."""


def _is_bool(value: object) -> bool:
    return type(value) is bool


def _is_nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _is_nonempty_stripped_str(value: object) -> bool:
    return type(value) is str and bool(value.strip())


def _is_sha256_str(value: object) -> bool:
    return type(value) is str and _SHA256.fullmatch(value) is not None


def _is_attempt_id_str(value: object) -> bool:
    return type(value) is str and _ATTEMPT_ID.fullmatch(value) is not None


def _is_positive_strict_int(value: object) -> bool:
    return type(value) is int and value > 0


def _is_nonnegative_strict_int(value: object) -> bool:
    return type(value) is int and value >= 0


def _is_optional_nonnegative_strict_int(value: object) -> bool:
    return value is None or _is_nonnegative_strict_int(value)


def _is_positive_finite_number(value: object) -> bool:
    if type(value) not in (int, float):
        return False
    return math.isfinite(value) and value > 0


def _is_finite_strict_number(value: object) -> bool:
    if type(value) not in (int, float):
        return False
    return math.isfinite(value)


def _is_safe_absolute_pure_path(raw_path: str) -> bool:
    if "\x00" in raw_path:
        return False
    parsed = PurePath(raw_path)
    return parsed.is_absolute() and ".." not in parsed.parts


def _all_fields_match(
    document: Mapping[str, Any],
    keys: Iterable[str],
    predicate: Callable[[Any], bool],
) -> bool:
    return all(predicate(document[key]) for key in keys)


def _require_mapping_keys(
    value: Any,
    expected_keys: set[str] | frozenset[str],
    error_code: str,
) -> None:
    if type(value) is not dict or set(value) != expected_keys:
        raise PersonalLocalContractError(error_code)


def _require_fields(
    document: Mapping[str, Any],
    keys: Iterable[str],
    predicate: Callable[[Any], bool],
    error_template: str,
) -> None:
    for key in keys:
        if not predicate(document[key]):
            raise PersonalLocalContractError(error_template.format(key=key.upper()))


def _parse_timestamp(value: object, code: str) -> None:
    if type(value) is not str:
        raise PersonalLocalContractError(code)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise PersonalLocalContractError(code) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise PersonalLocalContractError(code)


def _object_without_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CANONICAL_DUPLICATE_KEY")
        result[key] = value
    return result


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    return value


def _verify_raw_canonical_envelope_digest(raw: bytes, expected_sha256: str) -> None:
    if type(raw) is not bytes or len(raw) > _MAX_CANONICAL_RECORD_BYTES:
        raise PersonalLocalContractError("PERSONAL_LOCAL_CANONICAL_BYTES_INVALID")
    if not _is_sha256_str(expected_sha256):
        raise PersonalLocalContractError("PERSONAL_LOCAL_EXTERNAL_DIGEST_INVALID")
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise PersonalLocalContractError("PERSONAL_LOCAL_EXTERNAL_DIGEST_MISMATCH")


def _decode_verified_canonical_dict(raw: bytes, expected_sha256: str) -> dict[str, Any]:
    _verify_raw_canonical_envelope_digest(raw, expected_sha256)
    try:
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=_object_without_duplicate_keys)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_CANONICAL_JSON_INVALID") from exc
    try:
        canonical = canonical_bytes(document)
    except (TypeError, ValueError) as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_CANONICAL_VALUE_INVALID") from exc
    if type(document) is not dict or canonical != raw:
        raise PersonalLocalContractError("PERSONAL_LOCAL_CANONICAL_BYTES_NONCANONICAL")
    return document


class _RecordMeta(type):
    def __new__(mcls, name, bases, namespace):
        if any(getattr(base, "_sealed_record_type", False) for base in bases):
            raise TypeError("Personal Local record types are sealed")
        cls = super().__new__(mcls, name, bases, namespace)
        cls._sealed_record_type = name != "_PinnedRecord"
        return cls

    def __call__(cls, *args, **kwargs):
        raise TypeError("use from_canonical_bytes with an independent digest")


class _PinnedRecord(metaclass=_RecordMeta):
    __slots__ = ("_raw",)
    SCHEMA_ID: ClassVar[str]
    FIELDS: ClassVar[frozenset[str]]

    def __setattr__(self, name: str, value: Any) -> None:
        del name, value
        raise AttributeError("Personal Local records are immutable")

    def __delattr__(self, name: str) -> None:
        del name
        raise AttributeError("Personal Local records are immutable")

    @classmethod
    def _construct_validated(cls, raw: bytes):
        instance = object.__new__(cls)
        object.__setattr__(instance, "_raw", raw)
        return instance

    @classmethod
    def from_canonical_bytes(cls, raw: bytes, *, expected_sha256: str):
        document = _decode_verified_canonical_dict(raw, expected_sha256)
        expected_fields = cls._fields_for_schema(document.get("schema_id"))
        if expected_fields is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_SCHEMA_ID_INVALID")
        if set(document) != expected_fields:
            raise PersonalLocalContractError("PERSONAL_LOCAL_FIELD_SET_INVALID")
        cls._validate(document)
        return cls._construct_validated(raw)

    @classmethod
    def _fields_for_schema(cls, schema_id: object) -> frozenset[str] | None:
        return cls.FIELDS if schema_id == cls.SCHEMA_ID else None

    def validate_independently(self, *, expected_sha256: str):
        return type(self).from_canonical_bytes(self._raw, expected_sha256=expected_sha256)

    @classmethod
    def _validate(cls, document: dict[str, Any]) -> None:
        del document

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self._raw).hexdigest()

    def to_canonical_bytes(self) -> bytes:
        return self._raw

    def to_mapping(self) -> Any:
        return _freeze(json.loads(self._raw))

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        document = json.loads(self._raw)
        try:
            return _freeze(document[name])
        except KeyError as exc:
            raise AttributeError(name) from exc


def _validate_technical_section(section: str, record: Any, expected_keys: set[str]) -> None:
    _require_mapping_keys(
        record,
        expected_keys,
        f"PERSONAL_LOCAL_TECHNICAL_{section.upper()}_FIELD_SET_INVALID",
    )
    digest_keys = _TECHNICAL_DIGEST_KEYS[section]
    for key, item in record.items():
        valid = _is_sha256_str(item) if key in digest_keys else _is_nonempty_str(item)
        if not valid:
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_TECHNICAL_{section.upper()}_VALUE_INVALID")


def _validate_technical_commitments(value: Any) -> None:
    _require_mapping_keys(
        value,
        set(_TECHNICAL_KEYS),
        "PERSONAL_LOCAL_TECHNICAL_COMMITMENTS_FIELD_SET_INVALID",
    )
    for section, expected_keys in _TECHNICAL_KEYS.items():
        _validate_technical_section(section, value[section], expected_keys)


def _validate_resource_ceilings(value: Any) -> None:
    _require_mapping_keys(value, _RESOURCE_KEYS, "PERSONAL_LOCAL_RESOURCE_CEILINGS_FIELD_SET_INVALID")
    _require_fields(
        value,
        _RESOURCE_KEYS,
        _is_positive_strict_int,
        "PERSONAL_LOCAL_RESOURCE_CEILING_{key}_INVALID",
    )


def _validate_retention_policy(value: Any) -> None:
    _require_mapping_keys(value, _RETENTION_KEYS, "PERSONAL_LOCAL_RETENTION_POLICY_FIELD_SET_INVALID")
    _require_fields(
        value,
        _RETENTION_BOOL_KEYS,
        _is_bool,
        "PERSONAL_LOCAL_RETENTION_{key}_INVALID",
    )
    if not _is_positive_strict_int(value["expires_after_days"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_RETENTION_EXPIRY_INVALID")


def _validate_preview_scalars_and_paths(
    d: dict[str, Any],
    string_fields: frozenset[str],
    hash_fields: frozenset[str],
) -> None:
    if not _all_fields_match(d, string_fields, _is_nonempty_str):
        raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_STRING")
    if not _all_fields_match(d, hash_fields, _is_sha256_str):
        raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_DIGEST")
    if type(d["operations"]) is not list or d["operations"] != ["build", "query"]:
        raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_OPERATIONS")
    _validate_preview_budgets_and_paths(d)


def _validate_preview_budgets_and_paths(d: dict[str, Any]) -> None:
    _require_fields(
        d,
        ("top_k", "constructor_budget", "encoding_budget"),
        _is_positive_strict_int,
        "PERSONAL_LOCAL_TYPE_PREVIEW_{key}",
    )
    if not _is_positive_finite_number(d["max_wall_clock_seconds"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_WALL_CLOCK")
    if not _all_fields_match(d, ("model_root", "output_root"), _is_safe_absolute_pure_path):
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_PATH_INVALID")
    if not _is_attempt_id_str(d["attempt_namespace"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_ATTEMPT_NAMESPACE_INVALID")


def _validate_preview_cross_bindings(d: dict[str, Any]) -> None:
    tech = d["technical_commitments"]
    for public_key, section in _PREVIEW_IDENTITY_PAIRS:
        if d[public_key] != tech[section]["identity"]:
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_PREVIEW_{public_key.upper()}_MISMATCH")
    ceilings = d["resource_ceilings"]
    if d["constructor_budget"] != 1 or ceilings["max_constructors"] != 1:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_CONSTRUCTOR_BUDGET_MISMATCH")
    if d["encoding_budget"] != ceilings["max_encoded_inputs"]:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_ENCODING_BUDGET_MISMATCH")


class PersonalLocalWorkloadPreview(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.preview.v1"
    FIELDS = frozenset({
        "schema_id", "preview_id", "source_identity", "source_revision_id", "source_sha256",
        "workload_manifest_sha256", "prepared_input_sha256", "ordered_coverage_sha256",
        "temporal_binding_sha256", "application_identity", "model_identity", "processor_identity",
        "runtime_identity", "operations", "model_root", "output_root", "attempt_namespace",
        "query", "top_k", "constructor_budget", "encoding_budget", "max_wall_clock_seconds",
        "technical_commitments", "resource_ceilings", "retention_policy",
    })
    HASH_FIELDS = frozenset({
        "source_sha256", "workload_manifest_sha256", "prepared_input_sha256",
        "ordered_coverage_sha256", "temporal_binding_sha256",
    })
    _NON_STRING_FIELDS = frozenset({
        "operations", "top_k", "constructor_budget", "encoding_budget",
        "max_wall_clock_seconds", "technical_commitments", "resource_ceilings", "retention_policy",
    })

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        _validate_preview_scalars_and_paths(d, cls.FIELDS - cls._NON_STRING_FIELDS, cls.HASH_FIELDS)
        _validate_technical_commitments(d["technical_commitments"])
        _validate_resource_ceilings(d["resource_ceilings"])
        _validate_retention_policy(d["retention_policy"])
        _validate_preview_cross_bindings(d)


def _validate_startup_scalars_and_paths(d: dict[str, Any]) -> None:
    if not _is_sha256_str(d["workload_manifest_sha256"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_DIGEST_INVALID")
    required_strs = (
        "application_identity", "runtime_identity", "model_root", "output_root", "attempt_namespace",
    )
    _require_fields(d, required_strs, _is_nonempty_str, "PERSONAL_LOCAL_STARTUP_{key}_INVALID")
    if not _is_attempt_id_str(d["attempt_namespace"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_ATTEMPT_NAMESPACE_INVALID")
    if not _all_fields_match(d, ("model_root", "output_root"), _is_safe_absolute_pure_path):
        raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_PATH_INVALID")
    if not _is_positive_finite_number(d["max_wall_clock_seconds"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_WALL_CLOCK_INVALID")


class PersonalLocalStartupConfig(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.startup.v1"
    FIELDS = frozenset({
        "schema_id", "workload_manifest_sha256", "application_identity",
        "runtime_identity", "technical_commitments", "model_root", "output_root",
        "attempt_namespace", "max_wall_clock_seconds", "resource_ceilings", "retention_policy",
    })

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        _validate_startup_scalars_and_paths(d)
        _validate_technical_commitments(d["technical_commitments"])
        _validate_resource_ceilings(d["resource_ceilings"])
        _validate_retention_policy(d["retention_policy"])
        if d["application_identity"] != d["technical_commitments"]["application"]["identity"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_APPLICATION_IDENTITY_MISMATCH")
        if d["runtime_identity"] != d["technical_commitments"]["runtime"]["identity"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_RUNTIME_IDENTITY_MISMATCH")


def _is_valid_delegated_reference(value: object) -> bool:
    if not _is_nonempty_stripped_str(value):
        return False
    assert isinstance(value, str)
    return value == value.strip() and len(value) <= 256


def _validate_delegated_consent_fields(d: dict[str, Any]) -> str:
    checks = (
        _is_nonempty_str(d["authorization_id"]),
        d["authorization_mode"] == "DELEGATED_OWNER_AUTHORIZED",
        _is_valid_delegated_reference(d["authorization_reference"]),
        _is_attempt_id_str(d["attempt_id"]),
    )
    if not all(checks):
        raise PersonalLocalContractError("PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_INVALID")
    return "authorized_at"


def _validate_direct_consent_fields(d: dict[str, Any]) -> str:
    _require_fields(
        d,
        ("consent_id", "accepted_at", "active_session_id"),
        _is_nonempty_str,
        "PERSONAL_LOCAL_CONSENT_{key}_INVALID",
    )
    if d["accepted"] is not True:
        raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_NOT_ACCEPTED")
    return "accepted_at"


class PersonalLocalConsentRecord(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.consent.v1"
    FIELDS = frozenset({
        "schema_id", "consent_id", "preview_sha256", "accepted_at", "active_session_id", "accepted",
    })
    DELEGATED_SCHEMA_ID = "vip.personal-local.delegated-authorization.v1"
    DELEGATED_FIELDS = frozenset({
        "schema_id", "authorization_id", "authorization_mode",
        "authorization_reference", "preview_sha256", "attempt_id", "authorized_at",
    })

    @classmethod
    def _fields_for_schema(cls, schema_id: object) -> frozenset[str] | None:
        if schema_id == cls.DELEGATED_SCHEMA_ID:
            return cls.DELEGATED_FIELDS
        return super()._fields_for_schema(schema_id)

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        timestamp_field = (
            _validate_delegated_consent_fields(d)
            if d["schema_id"] == cls.DELEGATED_SCHEMA_ID
            else _validate_direct_consent_fields(d)
        )
        if not _is_sha256_str(d["preview_sha256"]):
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_PREVIEW_DIGEST_INVALID")
        _parse_timestamp(d[timestamp_field], "PERSONAL_LOCAL_CONSENT_TIME_INVALID")

    @classmethod
    def create_delegated(
        cls,
        *,
        authorization_id: str,
        authorization_reference: str,
        preview_sha256: str,
        attempt_id: str,
        authorized_at: str,
    ) -> "PersonalLocalConsentRecord":
        payload = {
            "schema_id": cls.DELEGATED_SCHEMA_ID,
            "authorization_id": authorization_id,
            "authorization_mode": "DELEGATED_OWNER_AUTHORIZED",
            "authorization_reference": authorization_reference,
            "preview_sha256": preview_sha256,
            "attempt_id": attempt_id,
            "authorized_at": authorized_at,
        }
        raw = canonical_bytes(payload)
        return cls.from_canonical_bytes(raw, expected_sha256=hashlib.sha256(raw).hexdigest())

    def require_preview(self, preview: PersonalLocalWorkloadPreview) -> None:
        if type(preview) is not PersonalLocalWorkloadPreview:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_STALE")
        if preview.sha256 != self.preview_sha256:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_STALE")
        preview.validate_independently(expected_sha256=self.preview_sha256)

    def require_attempt(self, attempt_id: str) -> None:
        if self.schema_id == self.DELEGATED_SCHEMA_ID and self.attempt_id != attempt_id:
            raise PersonalLocalContractError("PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_ATTEMPT_MISMATCH")


def _is_valid_batch_attempt_id_list(attempt_ids: object, seen_attempts: set[str]) -> bool:
    if type(attempt_ids) is not list or not attempt_ids:
        return False
    if not all(_is_attempt_id_str(item) for item in attempt_ids):
        return False
    if len(attempt_ids) != len(set(attempt_ids)):
        return False
    return not bool(set(attempt_ids) & seen_attempts)


def _is_valid_batch_member_entry(
    member: object,
    seen_sources: set[str],
    seen_attempts: set[str],
) -> bool:
    if type(member) is not dict or set(member) != _BATCH_MEMBER_FIELDS:
        return False
    if not _all_fields_match(member, ("source_identity", "source_revision_id"), _is_nonempty_str):
        return False
    if not _all_fields_match(member, ("source_sha256", "preview_sha256"), _is_sha256_str):
        return False
    if member["source_identity"] in seen_sources:
        return False
    return _is_valid_batch_attempt_id_list(member["attempt_ids"], seen_attempts)


def _batch_member_matches_request(
    member: Mapping[str, Any],
    preview: PersonalLocalWorkloadPreview,
    attempt_id: str,
) -> bool:
    expected_pairs = (
        (member["source_identity"], preview.source_identity),
        (member["source_revision_id"], preview.source_revision_id),
        (member["source_sha256"], preview.source_sha256),
        (member["preview_sha256"], preview.sha256),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        return False
    return attempt_id in member["attempt_ids"]


class PersonalLocalBatchGrant(_PinnedRecord):
    """One immutable batch approval from which bounded existing consents derive."""

    SCHEMA_ID = "vip.personal-local.batch-grant.v1"
    FIELDS = frozenset({
        "schema_id", "grant_id", "proposal_sha256", "profile_sha256",
        "limits_sha256", "accepted_at", "active_session_id", "accepted", "members",
    })

    @classmethod
    def _validate_header(cls, d: dict[str, Any]) -> None:
        _require_fields(
            d,
            ("grant_id", "active_session_id", "accepted_at"),
            _is_nonempty_stripped_str,
            "PERSONAL_LOCAL_BATCH_{key}_INVALID",
        )
        _require_fields(
            d,
            ("proposal_sha256", "profile_sha256", "limits_sha256"),
            _is_sha256_str,
            "PERSONAL_LOCAL_BATCH_{key}_INVALID",
        )
        if d["accepted"] is not True:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BATCH_NOT_ACCEPTED")
        _parse_timestamp(d["accepted_at"], "PERSONAL_LOCAL_BATCH_TIME_INVALID")

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        cls._validate_header(d)
        members = d["members"]
        if type(members) is not list or not members:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BATCH_MEMBERS_INVALID")
        seen_sources: set[str] = set()
        seen_attempts: set[str] = set()
        for member in members:
            if not _is_valid_batch_member_entry(member, seen_sources, seen_attempts):
                raise PersonalLocalContractError("PERSONAL_LOCAL_BATCH_MEMBER_INVALID")
            seen_sources.add(member["source_identity"])
            seen_attempts.update(member["attempt_ids"])

    def derive_member_consent(
        self,
        *,
        preview: PersonalLocalWorkloadPreview,
        attempt_id: str,
        authorized_at: str,
    ) -> "PersonalLocalConsentRecord":
        self.validate_independently(expected_sha256=self.sha256)
        match = next(
            (m for m in self.members if _batch_member_matches_request(m, preview, attempt_id)),
            None,
        )
        if match is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BATCH_MEMBER_NOT_AUTHORIZED")
        consent = PersonalLocalConsentRecord.create_delegated(
            authorization_id=f"{self.grant_id}:{attempt_id}",
            authorization_reference=f"personal-local-batch-sha256:{self.sha256}",
            preview_sha256=preview.sha256,
            attempt_id=attempt_id,
            authorized_at=authorized_at,
        )
        consent.validate_independently(expected_sha256=consent.sha256)
        consent.require_preview(preview)
        consent.require_attempt(attempt_id)
        return consent


class PersonalLocalAttemptRecord(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.attempt.v1"
    FIELDS = frozenset({
        "schema_id", "attempt_id", "preview_sha256", "consent_sha256",
        "output_namespace", "state", "created_at",
    })

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        _require_fields(
            d,
            ("attempt_id", "output_namespace", "created_at"),
            _is_nonempty_str,
            "PERSONAL_LOCAL_ATTEMPT_{key}_INVALID",
        )
        _require_fields(
            d,
            ("preview_sha256", "consent_sha256"),
            _is_sha256_str,
            "PERSONAL_LOCAL_ATTEMPT_{key}_INVALID",
        )
        if type(d["state"]) is not str or d["state"] not in _ATTEMPT_STATES:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_STATE_INVALID")


def _is_nonnegative_accounting_mapping(accounting: object) -> bool:
    if not isinstance(accounting, Mapping) or set(accounting) != _ACCOUNTING_KEYS:
        return False
    return _all_fields_match(accounting, _ACCOUNTING_KEYS, _is_nonnegative_strict_int)


def _is_valid_completion_accounting(accounting: object, encoded_input_count: int) -> bool:
    if type(accounting) is not dict or not _is_nonnegative_accounting_mapping(accounting):
        return False
    checks = (
        accounting["physical_constructor_entries"] == 1,
        accounting["build_encoding_successes"] <= accounting["build_encoding_attempts"],
        (accounting["query_encoding_attempts"], accounting["query_encoding_successes"]) == (1, 1),
        accounting["build_encoding_successes"] == accounting["persisted_window_count"],
        encoded_input_count == accounting["build_encoding_successes"] + accounting["query_encoding_successes"],
    )
    return all(checks)


def _validate_completion_resource_observations(observations: object) -> None:
    _require_mapping_keys(
        observations,
        _RESOURCE_OBSERVATION_ALL_KEYS,
        "PERSONAL_LOCAL_COMPLETION_RESOURCE_OBSERVATIONS_FIELD_SET_INVALID",
    )
    classification = observations["classification"]
    if classification not in ("SAMPLED", "UNAVAILABLE"):
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_RESOURCE_CLASSIFICATION_INVALID")
    _validate_resource_observation_metrics(observations, classification)


def _has_any_metric_present(observations: Mapping[str, Any]) -> bool:
    return any(observations[key] is not None for key in _RESOURCE_OBSERVATION_METRIC_KEYS)


def _validate_resource_observation_metrics(
    observations: Mapping[str, Any],
    classification: str,
) -> None:
    _require_fields(
        observations,
        _RESOURCE_OBSERVATION_METRIC_KEYS,
        _is_optional_nonnegative_strict_int,
        "PERSONAL_LOCAL_COMPLETION_RESOURCE_{key}_INVALID",
    )
    if classification == "UNAVAILABLE" and _has_any_metric_present(observations):
        raise PersonalLocalContractError(
            "PERSONAL_LOCAL_COMPLETION_RESOURCE_CLASSIFICATION_MISMATCH"
        )


class PersonalLocalCompletionReceipt(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.completion.v1"
    FIELDS = frozenset({
        "schema_id", "completion_id", "consent_sha256", "attempt_id",
        "terminal_disposition", "source_identity", "source_revision_id", "source_sha256",
        "workload_manifest_sha256", "artifact_inventory_sha256", "encoded_input_count",
        "temporal_binding_sha256", "technical_commitments", "resource_observations",
        "execution_accounting",
    })
    _STR_KEYS = ("completion_id", "attempt_id", "source_identity", "source_revision_id")
    _HASH_KEYS = (
        "consent_sha256", "source_sha256", "workload_manifest_sha256",
        "artifact_inventory_sha256", "temporal_binding_sha256",
    )

    @classmethod
    def _validate_identifiers(cls, d: dict[str, Any]) -> None:
        _require_fields(d, cls._STR_KEYS, _is_nonempty_str, "PERSONAL_LOCAL_COMPLETION_{key}_INVALID")
        _require_fields(d, cls._HASH_KEYS, _is_sha256_str, "PERSONAL_LOCAL_COMPLETION_{key}_INVALID")

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        cls._validate_identifiers(d)
        if d["terminal_disposition"] != "SUCCEEDED":
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_NOT_SUCCESSFUL")
        if not _is_nonnegative_strict_int(d["encoded_input_count"]):
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_ENCODING_COUNT_INVALID")
        if not _is_valid_completion_accounting(d["execution_accounting"], d["encoded_input_count"]):
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_EXECUTION_ACCOUNTING_INVALID")
        _validate_technical_commitments(d["technical_commitments"])
        _validate_completion_resource_observations(d["resource_observations"])


_SHARED_STARTUP_PREVIEW_FIELDS = (
    "workload_manifest_sha256",
    "application_identity",
    "runtime_identity",
    "technical_commitments",
    "output_root",
    "attempt_namespace",
    "model_root",
    "max_wall_clock_seconds",
    "resource_ceilings",
    "retention_policy",
)


def _shared_startup_preview_mismatch(
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
) -> bool:
    return any(getattr(startup, key) != getattr(preview, key) for key in _SHARED_STARTUP_PREVIEW_FIELDS)


def require_personal_local_startup_matches_preview(
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
    *,
    expected_startup_sha256: str | None = None,
    expected_preview_sha256: str | None = None,
) -> None:
    if type(startup) is not PersonalLocalStartupConfig or type(preview) is not PersonalLocalWorkloadPreview:
        raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_PREVIEW_TYPE_INVALID")
    startup.validate_independently(expected_sha256=expected_startup_sha256 or startup.sha256)
    preview.validate_independently(expected_sha256=expected_preview_sha256 or preview.sha256)
    if _shared_startup_preview_mismatch(startup, preview):
        raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_PREVIEW_MISMATCH")
