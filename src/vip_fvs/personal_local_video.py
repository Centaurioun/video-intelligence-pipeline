"""Closed, digest-pinned contracts for the bounded Personal Local workflow.

These records describe local application observations.  They are deliberately
separate from Strict Authority proof, grant, capability and trust contracts.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
import fcntl
import hashlib
import json
import math
import os
import re
import stat
import threading
import time
from pathlib import Path, PurePath
from types import MappingProxyType
from typing import Any, Callable, ClassVar, Mapping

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

PERSONAL_LOCAL_APPLICATION_IDENTITY = "video-intelligence-pipeline"
PERSONAL_LOCAL_APPLICATION_VERSION = "1"
_PERSONAL_LOCAL_IMPLEMENTATION_PATHS = (
    "src/vip_fvs/personal_local_video.py",
    "src/vip_fvs/cli.py",
    "src/vip_fvs/eg2_model_loader.py",
    "src/vip_fvs/eg2_candidate_identity.py",
    "src/vip_fvs/ordinary_v2_build_authority.py",
    "src/vip_fvs/local_semantic.py",
    "src/vip_fvs/ordinary_v2_admission.py",
    "src/vip_fvs/source_authority/contracts.py",
    "src/vip_fvs/local_v2_authority.py",
    "src/vip_fvs/eg2_qualification.py",
    "src/vip_fvs/ordinary_v2_build.py",
    "src/vip_fvs/ordinary_v2_output_evidence.py",
    "src/vip_fvs/pilot_runtime.py",
    "src/vip_fvs/eg2_runtime.py",
    "src/vip_fvs/video_retrieval.py",
    "src/vip_fvs/video_serving.py",
    "src/gate0/canonical_json.py",
    "experiments/persistent_local_index/storage.py",
    "experiments/persistent_local_index/video_persistence.py",
)


class PersonalLocalContractError(ValueError):
    """A Personal Local record is malformed, stale, or not independently pinned."""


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
    if type(record) is not dict or set(record) != expected_keys:
        raise PersonalLocalContractError(f"PERSONAL_LOCAL_TECHNICAL_{section.upper()}_FIELD_SET_INVALID")
    digest_keys = _TECHNICAL_DIGEST_KEYS[section]
    for key, item in record.items():
        valid = _is_sha256_str(item) if key in digest_keys else _is_nonempty_str(item)
        if not valid:
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_TECHNICAL_{section.upper()}_VALUE_INVALID")


def _validate_technical_commitments(value: Any) -> None:
    if type(value) is not dict or set(value) != set(_TECHNICAL_KEYS):
        raise PersonalLocalContractError("PERSONAL_LOCAL_TECHNICAL_COMMITMENTS_FIELD_SET_INVALID")
    for section, expected_keys in _TECHNICAL_KEYS.items():
        _validate_technical_section(section, value[section], expected_keys)


def _validate_resource_ceilings(value: Any) -> None:
    if type(value) is not dict or set(value) != _RESOURCE_KEYS:
        raise PersonalLocalContractError("PERSONAL_LOCAL_RESOURCE_CEILINGS_FIELD_SET_INVALID")
    for key, item in value.items():
        if not _is_positive_strict_int(item):
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_RESOURCE_CEILING_{key.upper()}_INVALID")


def _validate_retention_policy(value: Any) -> None:
    if type(value) is not dict or set(value) != _RETENTION_KEYS:
        raise PersonalLocalContractError("PERSONAL_LOCAL_RETENTION_POLICY_FIELD_SET_INVALID")
    for key in _RETENTION_KEYS - {"expires_after_days"}:
        if type(value[key]) is not bool:
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_RETENTION_{key.upper()}_INVALID")
    if not _is_positive_strict_int(value["expires_after_days"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_RETENTION_EXPIRY_INVALID")


def _validate_preview_scalars_and_paths(
    d: dict[str, Any],
    string_fields: frozenset[str],
    hash_fields: frozenset[str],
) -> None:
    if not all(_is_nonempty_str(d[key]) for key in string_fields):
        raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_STRING")
    if any(_SHA256.fullmatch(d[key]) is None for key in hash_fields):
        raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_DIGEST")
    if type(d["operations"]) is not list or d["operations"] != ["build", "query"]:
        raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_OPERATIONS")
    _validate_preview_budgets_and_paths(d)


def _validate_preview_budgets_and_paths(d: dict[str, Any]) -> None:
    for key in ("top_k", "constructor_budget", "encoding_budget"):
        if not _is_positive_strict_int(d[key]):
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_TYPE_PREVIEW_{key.upper()}")
    if not _is_positive_finite_number(d["max_wall_clock_seconds"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_WALL_CLOCK")
    if not all(_is_safe_absolute_pure_path(d[k]) for k in ("model_root", "output_root")):
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_PATH_INVALID")
    if not _is_attempt_id_str(d["attempt_namespace"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_ATTEMPT_NAMESPACE_INVALID")


def _validate_preview_cross_bindings(d: dict[str, Any]) -> None:
    tech = d["technical_commitments"]
    if d["application_identity"] != tech["application"]["identity"]:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_APPLICATION_IDENTITY_MISMATCH")
    identity_pairs = (
        ("model_identity", "model"),
        ("processor_identity", "processor"),
        ("runtime_identity", "runtime"),
    )
    for public_key, section in identity_pairs:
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
    for key in required_strs:
        if not _is_nonempty_str(d[key]):
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_STARTUP_{key.upper()}_INVALID")
    if not _is_attempt_id_str(d["attempt_namespace"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_ATTEMPT_NAMESPACE_INVALID")
    if not all(_is_safe_absolute_pure_path(d[k]) for k in ("model_root", "output_root")):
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
    if not _is_nonempty_str(d["authorization_id"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_INVALID")
    if d["authorization_mode"] != "DELEGATED_OWNER_AUTHORIZED":
        raise PersonalLocalContractError("PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_INVALID")
    if not _is_valid_delegated_reference(d["authorization_reference"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_INVALID")
    if not _is_attempt_id_str(d["attempt_id"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_INVALID")
    return "authorized_at"


def _validate_direct_consent_fields(d: dict[str, Any]) -> str:
    for key in ("consent_id", "accepted_at", "active_session_id"):
        if not _is_nonempty_str(d[key]):
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_CONSENT_{key.upper()}_INVALID")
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
    if not all(_is_nonempty_str(member[k]) for k in ("source_identity", "source_revision_id")):
        return False
    if not all(_is_sha256_str(member[k]) for k in ("source_sha256", "preview_sha256")):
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
        for key in ("grant_id", "active_session_id", "accepted_at"):
            if not _is_nonempty_stripped_str(d[key]):
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_BATCH_{key.upper()}_INVALID")
        for key in ("proposal_sha256", "profile_sha256", "limits_sha256"):
            if not _is_sha256_str(d[key]):
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_BATCH_{key.upper()}_INVALID")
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
        for key in ("attempt_id", "output_namespace", "created_at"):
            if not _is_nonempty_str(d[key]):
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_ATTEMPT_{key.upper()}_INVALID")
        for key in ("preview_sha256", "consent_sha256"):
            if not _is_sha256_str(d[key]):
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_ATTEMPT_{key.upper()}_INVALID")
        if type(d["state"]) is not str or d["state"] not in _ATTEMPT_STATES:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_STATE_INVALID")


def _is_nonnegative_accounting_mapping(accounting: object) -> bool:
    if not isinstance(accounting, Mapping) or set(accounting) != _ACCOUNTING_KEYS:
        return False
    return all(_is_nonnegative_strict_int(accounting[key]) for key in _ACCOUNTING_KEYS)


def _is_valid_completion_accounting(accounting: object, encoded_input_count: int) -> bool:
    if type(accounting) is not dict or not _is_nonnegative_accounting_mapping(accounting):
        return False
    if accounting["physical_constructor_entries"] != 1:
        return False
    if accounting["build_encoding_successes"] > accounting["build_encoding_attempts"]:
        return False
    if (accounting["query_encoding_attempts"], accounting["query_encoding_successes"]) != (1, 1):
        return False
    if accounting["build_encoding_successes"] != accounting["persisted_window_count"]:
        return False
    total_successes = accounting["build_encoding_successes"] + accounting["query_encoding_successes"]
    return encoded_input_count == total_successes


def _validate_completion_resource_observations(observations: object) -> None:
    if type(observations) is not dict or set(observations) != _RESOURCE_OBSERVATION_ALL_KEYS:
        raise PersonalLocalContractError(
            "PERSONAL_LOCAL_COMPLETION_RESOURCE_OBSERVATIONS_FIELD_SET_INVALID"
        )
    classification = observations["classification"]
    if classification not in ("SAMPLED", "UNAVAILABLE"):
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_RESOURCE_CLASSIFICATION_INVALID")
    _validate_resource_observation_metrics(observations, classification)


def _validate_resource_observation_metrics(
    observations: Mapping[str, Any],
    classification: str,
) -> None:
    for key in _RESOURCE_OBSERVATION_METRIC_KEYS:
        value = observations[key]
        if value is not None and not _is_nonnegative_strict_int(value):
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_COMPLETION_RESOURCE_{key.upper()}_INVALID")
    if classification == "UNAVAILABLE":
        if any(observations[key] is not None for key in _RESOURCE_OBSERVATION_METRIC_KEYS):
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
        for key in cls._STR_KEYS:
            if not _is_nonempty_str(d[key]):
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_COMPLETION_{key.upper()}_INVALID")
        for key in cls._HASH_KEYS:
            if not _is_sha256_str(d[key]):
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_COMPLETION_{key.upper()}_INVALID")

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
    if any(getattr(startup, key) != getattr(preview, key) for key in _SHARED_STARTUP_PREVIEW_FIELDS):
        raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_PREVIEW_MISMATCH")


def _read_regular_source_sha256(path: Path, error_message: str) -> str:
    if path.is_symlink() or not path.is_file():
        raise OSError(error_message)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def current_personal_local_application_implementation_sha256(
    repository_root: Path | None = None,
) -> str:
    """Digest the source modules that implement the consented Personal Local app."""
    root = repository_root or Path(__file__).resolve().parents[2]
    try:
        observed = {
            relative: _read_regular_source_sha256(
                root / relative, "Personal Local implementation source is unavailable"
            )
            for relative in _PERSONAL_LOCAL_IMPLEMENTATION_PATHS
        }
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_APPLICATION_IDENTITY_UNAVAILABLE") from exc
    return hashlib.sha256(canonical_bytes(observed)).hexdigest()


def _verify_application_commitment_section(
    app_section: Mapping[str, Any],
    application_identity: str,
    repository_root: Path | None,
) -> None:
    expected_pairs = (
        (application_identity, PERSONAL_LOCAL_APPLICATION_IDENTITY),
        (app_section["identity"], application_identity),
        (app_section["version"], PERSONAL_LOCAL_APPLICATION_VERSION),
        (
            app_section["implementation_sha256"],
            current_personal_local_application_implementation_sha256(repository_root),
        ),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise PersonalLocalContractError("PERSONAL_LOCAL_APPLICATION_IDENTITY_MISMATCH")


def _technical_commitments_match_direct_identity(
    technical: Mapping[str, Any],
    direct_identity: Any,
    python_version: str,
    loader_sha256: str,
) -> bool:
    runtime = technical["runtime"]
    model = technical["model"]
    processor = technical["processor"]
    expected_pairs = (
        (runtime["version"], python_version),
        (runtime["identity"], direct_identity.runtime_identity),
        (runtime["runtime_lock_sha256"], direct_identity.runtime_lock_sha256),
        (runtime["package_set_sha256"], direct_identity.package_set_sha256),
        (runtime["implementation_sha256"], loader_sha256),
        (model["identity"], direct_identity.representation_id),
        (model["revision"], direct_identity.model_revision),
        (model["weights_sha256"], direct_identity.weights_sha256),
        (model["artifact_inventory_sha256"], direct_identity.model_inventory_sha256),
        (processor["identity"], direct_identity.processor_identity),
        (processor["artifact_inventory_sha256"], direct_identity.processor_digest),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _current_host_runtime_record(sys_mod: Any, platform_mod: Any) -> dict[str, str]:
    return {
        "lexical_interpreter": str(Path(sys_mod.executable).absolute()),
        "environment_prefix": str(Path(sys_mod.prefix).resolve()),
        "python_version": sys_mod.version.split()[0],
        "platform": f"{platform_mod.system().lower()}-{platform_mod.machine().lower()}",
    }


def verify_personal_local_technical_identity(
    *,
    technical_commitments: object,
    direct_modality_identity: object,
    application_identity: str,
    model_root: str | Path,
    repository_root: Path | None = None,
) -> None:
    """Independently verify the consented app, runtime, model, and processor pins.

    This composes only profile-neutral technical checks. It does not load model
    weights, resolve helpers, inspect Strict trust, or consume authority proofs.
    """
    import platform
    import sys

    from .local_semantic import DirectModalityEG2Identity
    from .ordinary_v2_build import (
        OrdinaryV2BuildDenied,
        _require_build_implementation_identities,
        _verify_build_model_inventory,
        _verify_current_build_runtime_identity,
    )

    if type(direct_modality_identity) is not DirectModalityEG2Identity or not isinstance(
        technical_commitments, Mapping
    ):
        raise PersonalLocalContractError("PERSONAL_LOCAL_TECHNICAL_IDENTITY_INVALID")
    try:
        _verify_application_commitment_section(
            technical_commitments["application"], application_identity, repository_root,
        )
        root = repository_root or Path(__file__).resolve().parents[2]
        implementation_digests = {
            relative: hashlib.sha256((root / relative).read_bytes()).hexdigest()
            for relative in _PERSONAL_LOCAL_IMPLEMENTATION_PATHS
        }
        _require_build_implementation_identities(implementation_digests)
        loader_sha256 = _read_regular_source_sha256(
            root / "src/vip_fvs/eg2_model_loader.py",
            "controlled loader implementation source is unavailable",
        )
        host_record = _current_host_runtime_record(sys, platform)
        if not _technical_commitments_match_direct_identity(
            technical_commitments, direct_modality_identity, host_record["python_version"], loader_sha256,
        ):
            raise PersonalLocalContractError("PERSONAL_LOCAL_TECHNICAL_COMMITMENT_MISMATCH")
        _verify_current_build_runtime_identity(host_record, direct_modality_identity, root)
        _verify_build_model_inventory(model_root, technical_commitments["model"]["artifact_inventory_sha256"])
    except PersonalLocalContractError:
        raise
    except (KeyError, TypeError, ValueError, OSError, OrdinaryV2BuildDenied) as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_TECHNICAL_IDENTITY_MISMATCH") from exc


def _directory_open_flags() -> int:
    return os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)


def _step_directory_component(dir_fd: int, component: str, flags: int, create: bool) -> int:
    try:
        return os.open(component, flags, dir_fd=dir_fd)
    except FileNotFoundError:
        if not create:
            raise
        try:
            os.mkdir(component, mode=0o700, dir_fd=dir_fd)
            os.fsync(dir_fd)
        except FileExistsError:
            pass
        return os.open(component, flags, dir_fd=dir_fd)


def _walk_directory_components(
    start_fd: int,
    components: tuple[str, ...],
    flags: int,
    create: bool,
) -> int:
    fd = start_fd
    try:
        for part in components:
            next_fd = _step_directory_component(fd, part, flags, create)
            os.close(fd)
            fd = next_fd
        return fd
    except BaseException:
        os.close(fd)
        raise


def _open_directory_darwin_fallback(
    parts: tuple[str, ...],
    flags: int,
    create: bool,
) -> int:
    from ._sandbox_fs import open_directory_sandbox_fallback_darwin

    try:
        start_fd, remaining = open_directory_sandbox_fallback_darwin(
            parts, flags=flags, allow_missing_suffix=create,
        )
        return _walk_directory_components(start_fd, tuple(remaining), flags, create)
    except FileNotFoundError:
        raise
    except OSError as fb_exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID") from fb_exc


def _traverse_directory_with_platform_fallback(path: Path, flags: int, create: bool) -> int:
    import errno
    import sys

    try:
        root_fd = os.open(os.sep, flags)
        return _walk_directory_components(root_fd, tuple(path.parts[1:]), flags, create)
    except FileNotFoundError:
        raise
    except OSError as exc:
        if sys.platform == "darwin" and exc.errno in (errno.EPERM, errno.EACCES):
            return _open_directory_darwin_fallback(path.parts, flags, create)
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID") from exc


def _open_personal_local_directory(path: Path, *, create: bool) -> int:
    if not path.is_absolute() or ".." in path.parts:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID")
    flags = _directory_open_flags()
    fd = -1
    try:
        fd = _traverse_directory_with_platform_fallback(path, flags, create)
        if not stat.S_ISDIR(os.fstat(fd).st_mode):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID")
        opened, fd = fd, -1
        return opened
    finally:
        if fd >= 0:
            os.close(fd)


def _attempt_directory(startup: PersonalLocalStartupConfig, attempt_id: str) -> Path:
    if not _is_attempt_id_str(attempt_id):
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_ID_INVALID")
    namespace = startup.attempt_namespace
    if _ATTEMPT_ID.fullmatch(namespace) is None:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_NAMESPACE_INVALID")
    return Path(startup.output_root) / namespace / attempt_id


@contextmanager
def _locked_attempt_directory(startup: PersonalLocalStartupConfig, attempt_id: str):
    """Serialize constructor-claim and terminal journal transitions across processes."""
    directory_fd = _open_personal_local_directory(_attempt_directory(startup, attempt_id), create=False)
    lock_fd = -1
    try:
        flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
        lock_fd = os.open(".state.lock", flags, 0o600, dir_fd=directory_fd)
        info = os.fstat(lock_fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_LOCK_INVALID")
        os.fsync(directory_fd)
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        yield directory_fd
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_LOCK_FAILED") from exc
    finally:
        if lock_fd >= 0:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)
        os.close(directory_fd)


def _write_once(path: Path, raw: bytes, *, duplicate_code: str) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except FileExistsError as exc:
        raise PersonalLocalContractError(duplicate_code) from exc
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_WRITE_FAILED") from exc
    try:
        with os.fdopen(fd, "wb", closefd=True) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        dir_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DURABILITY_FAILED") from exc


def _write_once_at(directory_fd: int, name: str, raw: bytes, *, duplicate_code: str) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(name, flags, 0o600, dir_fd=directory_fd)
    except FileExistsError as exc:
        raise PersonalLocalContractError(duplicate_code) from exc
    try:
        with os.fdopen(fd, "wb", closefd=True) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(directory_fd)
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DURABILITY_FAILED") from exc


def _stat_file_identity_tuple(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _require_bounded_regular_single_link(info: os.stat_result, max_bytes: int) -> None:
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_INVALID")
    if info.st_size > max_bytes:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_INVALID")


def _read_bounded_fd_bytes(fd: int, max_bytes: int) -> bytes:
    chunks = bytearray()
    while len(chunks) <= max_bytes:
        part = os.read(fd, min(65536, max_bytes + 1 - len(chunks)))
        if not part:
            break
        chunks.extend(part)
    return bytes(chunks)


def _read_regular_file_at(directory_fd: int, name: str, *, max_bytes: int = _MAX_CANONICAL_RECORD_BYTES) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(name, flags, dir_fd=directory_fd)
    except FileNotFoundError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_UNAVAILABLE") from exc
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_INVALID") from exc
    try:
        initial = os.fstat(fd)
        _require_bounded_regular_single_link(initial, max_bytes)
        payload = _read_bounded_fd_bytes(fd, max_bytes)
        final = os.fstat(fd)
        if len(payload) > max_bytes or _stat_file_identity_tuple(initial) != _stat_file_identity_tuple(final):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_UNSTABLE")
        return payload
    finally:
        os.close(fd)


@dataclass(frozen=True)
class _PinnedConsentContext:
    startup: PersonalLocalStartupConfig
    preview: PersonalLocalWorkloadPreview
    consent: PersonalLocalConsentRecord
    expected_startup_sha256: str
    expected_preview_sha256: str
    expected_consent_sha256: str


@dataclass(frozen=True)
class _AttemptPinRef:
    startup: PersonalLocalStartupConfig
    attempt_id: str
    expected_startup_sha256: str
    expected_attempt_sha256: str


def _validate_pinned_consent_context(ctx: _PinnedConsentContext) -> None:
    ctx.startup.validate_independently(expected_sha256=ctx.expected_startup_sha256)
    ctx.preview.validate_independently(expected_sha256=ctx.expected_preview_sha256)
    ctx.consent.validate_independently(expected_sha256=ctx.expected_consent_sha256)
    require_personal_local_startup_matches_preview(
        ctx.startup,
        ctx.preview,
        expected_startup_sha256=ctx.expected_startup_sha256,
        expected_preview_sha256=ctx.expected_preview_sha256,
    )
    ctx.consent.require_preview(ctx.preview)


def _build_consent_consumption_marker(
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
) -> bytes:
    if consent.schema_id == PersonalLocalConsentRecord.DELEGATED_SCHEMA_ID:
        payload: dict[str, Any] = {
            "schema_id": "vip.personal-local.delegated-authorization-use.v1",
            "consent_sha256": expected_consent_sha256,
            "attempt_id": attempt_id,
            "preview_sha256": expected_preview_sha256,
            "authorization_mode": consent.authorization_mode,
            "authorization_id": consent.authorization_id,
            "authorization_reference": consent.authorization_reference,
        }
    else:
        payload = {
            "schema_id": "vip.personal-local.consent-use.v1",
            "consent_sha256": expected_consent_sha256,
            "attempt_id": attempt_id,
            "preview_sha256": expected_preview_sha256,
        }
    return canonical_bytes(payload)


def _consume_consent_and_create_attempt_dir(
    namespace_fd: int,
    attempt_id: str,
    consent_sha256: str,
    marker_bytes: bytes,
) -> int:
    dir_flags = _directory_open_flags()
    try:
        os.mkdir("consumed-consents", mode=0o700, dir_fd=namespace_fd)
        os.fsync(namespace_fd)
    except FileExistsError:
        pass
    consent_dir_fd = os.open("consumed-consents", dir_flags, dir_fd=namespace_fd)
    try:
        _write_once_at(
            consent_dir_fd,
            consent_sha256 + ".json",
            marker_bytes,
            duplicate_code="PERSONAL_LOCAL_CONSENT_ALREADY_CONSUMED",
        )
    finally:
        os.close(consent_dir_fd)
    try:
        os.mkdir(attempt_id, mode=0o700, dir_fd=namespace_fd)
    except FileExistsError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_ALREADY_RESERVED") from exc
    os.fsync(namespace_fd)
    return os.open(attempt_id, dir_flags, dir_fd=namespace_fd)


def _persist_initial_attempt_files(attempt_fd: int, reservation_raw: bytes) -> None:
    _write_once_at(
        attempt_fd,
        "reservation.json",
        reservation_raw,
        duplicate_code="PERSONAL_LOCAL_ATTEMPT_ALREADY_RESERVED",
    )
    lock_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    lock_fd = os.open(".state.lock", lock_flags, 0o600, dir_fd=attempt_fd)
    try:
        os.fsync(lock_fd)
        os.fsync(attempt_fd)
    finally:
        os.close(lock_fd)


def reserve_personal_local_attempt(
    *,
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    created_at: str,
    expected_startup_sha256: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
) -> PersonalLocalAttemptRecord:
    """Durably reserve a single attempt before any constructor can be entered."""
    if type(startup) is not PersonalLocalStartupConfig or type(preview) is not PersonalLocalWorkloadPreview:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_INPUT_TYPE_INVALID")
    if type(consent) is not PersonalLocalConsentRecord:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_CONSENT_TYPE_INVALID")
    ctx = _PinnedConsentContext(
        startup=startup,
        preview=preview,
        consent=consent,
        expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256,
    )
    _validate_pinned_consent_context(ctx)
    consent.require_attempt(attempt_id)
    _parse_timestamp(created_at, "PERSONAL_LOCAL_ATTEMPT_TIME_INVALID")
    directory = _attempt_directory(startup, attempt_id)
    marker = _build_consent_consumption_marker(
        consent, attempt_id, expected_preview_sha256, expected_consent_sha256,
    )
    namespace_fd = _open_personal_local_directory(directory.parent, create=True)
    try:
        attempt_fd = _consume_consent_and_create_attempt_dir(
            namespace_fd, attempt_id, expected_consent_sha256, marker,
        )
    finally:
        os.close(namespace_fd)
    raw = canonical_bytes({
        "schema_id": PersonalLocalAttemptRecord.SCHEMA_ID,
        "attempt_id": attempt_id,
        "preview_sha256": expected_preview_sha256,
        "consent_sha256": expected_consent_sha256,
        "output_namespace": f"{startup.attempt_namespace}/{attempt_id}",
        "state": "RESERVED",
        "created_at": created_at,
    })
    record = PersonalLocalAttemptRecord.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    try:
        _persist_initial_attempt_files(attempt_fd, raw)
    finally:
        os.close(attempt_fd)
    return record


def _load_verified_reservation_at(
    directory_fd: int,
    attempt_id: str,
    expected_attempt_sha256: str,
    *,
    missing_as_not_reserved: bool,
) -> PersonalLocalAttemptRecord:
    try:
        raw = _read_regular_file_at(directory_fd, "reservation.json")
    except PersonalLocalContractError as exc:
        if missing_as_not_reserved:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_NOT_RESERVED") from exc
        raise
    digest = hashlib.sha256(raw).hexdigest() if missing_as_not_reserved else expected_attempt_sha256
    record = PersonalLocalAttemptRecord.from_canonical_bytes(raw, expected_sha256=digest)
    if record.sha256 != expected_attempt_sha256 or record.attempt_id != attempt_id:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_IDENTITY_MISMATCH")
    return record


def _is_valid_terminal_document(
    terminal: object,
    terminal_raw: bytes,
    attempt_id: str,
    expected_attempt_sha256: str,
) -> bool:
    if type(terminal) is not dict:
        return False
    disposition = terminal.get("disposition")
    expected_fields = {"schema_id", "attempt_id", "disposition", "reservation_sha256", "finished_at"}
    if disposition == "SUCCEEDED":
        expected_fields.add("completion_sha256")
    if set(terminal) != expected_fields or canonical_bytes(terminal) != terminal_raw:
        return False
    if terminal["schema_id"] != "vip.personal-local.attempt-terminal.v1":
        return False
    if terminal["attempt_id"] != attempt_id or terminal["reservation_sha256"] != expected_attempt_sha256:
        return False
    return disposition in _TERMINAL_DISPOSITIONS


def _verify_succeeded_completion_at(
    directory_fd: int,
    record: PersonalLocalAttemptRecord,
    attempt_id: str,
    expected_completion_sha256: str,
) -> None:
    completion_raw = _read_regular_file_at(directory_fd, "completion.json")
    completion = PersonalLocalCompletionReceipt.from_canonical_bytes(
        completion_raw, expected_sha256=expected_completion_sha256,
    )
    if completion.attempt_id != attempt_id or completion.consent_sha256 != record.consent_sha256:
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_ATTEMPT_MISMATCH")


def _parse_and_verify_terminal_state(
    directory_fd: int,
    record: PersonalLocalAttemptRecord,
    attempt_id: str,
    expected_attempt_sha256: str,
) -> str:
    try:
        terminal_raw = _read_regular_file_at(directory_fd, "terminal.json")
    except PersonalLocalContractError as exc:
        if "UNAVAILABLE" in str(exc):
            return "RESERVED"
        raise
    try:
        terminal = json.loads(
            terminal_raw.decode("utf-8"), object_pairs_hook=_object_without_duplicate_keys,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_INVALID") from exc
    if not _is_valid_terminal_document(terminal, terminal_raw, attempt_id, expected_attempt_sha256):
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_INVALID")
    _parse_timestamp(terminal["finished_at"], "PERSONAL_LOCAL_ATTEMPT_TERMINAL_TIME_INVALID")
    if terminal["disposition"] == "SUCCEEDED":
        _verify_succeeded_completion_at(
            directory_fd, record, attempt_id, terminal["completion_sha256"],
        )
    return terminal["disposition"]


def get_personal_local_attempt_state(
    *,
    startup: PersonalLocalStartupConfig,
    attempt_id: str,
    expected_startup_sha256: str,
    expected_attempt_sha256: str,
) -> str:
    if type(startup) is not PersonalLocalStartupConfig:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_STARTUP_TYPE_INVALID")
    startup.validate_independently(expected_sha256=expected_startup_sha256)
    directory = _attempt_directory(startup, attempt_id)
    try:
        directory_fd = _open_personal_local_directory(directory, create=False)
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_NOT_RESERVED") from exc
    try:
        record = _load_verified_reservation_at(
            directory_fd, attempt_id, expected_attempt_sha256, missing_as_not_reserved=True,
        )
        return _parse_and_verify_terminal_state(
            directory_fd, record, attempt_id, expected_attempt_sha256,
        )
    finally:
        os.close(directory_fd)


def _require_reserved_attempt_state(ref: _AttemptPinRef, not_reserved_code: str) -> None:
    state = get_personal_local_attempt_state(
        startup=ref.startup,
        attempt_id=ref.attempt_id,
        expected_startup_sha256=ref.expected_startup_sha256,
        expected_attempt_sha256=ref.expected_attempt_sha256,
    )
    if state != "RESERVED":
        raise PersonalLocalContractError(not_reserved_code)


def finish_personal_local_attempt(
    *,
    startup: PersonalLocalStartupConfig,
    attempt_id: str,
    disposition: str,
    finished_at: str,
    expected_startup_sha256: str,
    expected_attempt_sha256: str,
) -> None:
    if disposition not in ("FAILED", "INTERRUPTED"):
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_DISPOSITION_INVALID")
    _parse_timestamp(finished_at, "PERSONAL_LOCAL_ATTEMPT_TERMINAL_TIME_INVALID")
    ref = _AttemptPinRef(startup, attempt_id, expected_startup_sha256, expected_attempt_sha256)
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        _require_reserved_attempt_state(ref, "PERSONAL_LOCAL_ATTEMPT_TERMINAL")
        _load_verified_reservation_at(
            directory_fd, attempt_id, expected_attempt_sha256, missing_as_not_reserved=False,
        )
        terminal = {
            "schema_id": "vip.personal-local.attempt-terminal.v1",
            "attempt_id": attempt_id,
            "disposition": disposition,
            "reservation_sha256": expected_attempt_sha256,
            "finished_at": finished_at,
        }
        _write_once_at(
            directory_fd,
            "terminal.json",
            canonical_bytes(terminal),
            duplicate_code="PERSONAL_LOCAL_ATTEMPT_TERMINAL",
        )


def publish_personal_local_failure_evidence(
    *,
    startup: PersonalLocalStartupConfig,
    attempt_id: str,
    failure_phase: str,
    failure_code: str,
    execution_accounting: Mapping[str, int],
    expected_startup_sha256: str,
    expected_attempt_sha256: str,
) -> None:
    """Persist bounded failure context and consumed counters before FAILED terminal state."""
    if (failure_phase, failure_code) not in _ALLOWED_FAILURE_CLASSIFICATIONS:
        raise PersonalLocalContractError("PERSONAL_LOCAL_FAILURE_EVIDENCE_CLASSIFICATION_INVALID")
    if not _is_nonnegative_accounting_mapping(execution_accounting):
        raise PersonalLocalContractError("PERSONAL_LOCAL_FAILURE_ACCOUNTING_INVALID")
    record = {
        "schema_id": "vip.personal-local.failure.v1",
        "attempt_id": attempt_id,
        "reservation_sha256": expected_attempt_sha256,
        "failure_phase": failure_phase,
        "failure_code": failure_code,
        "execution_accounting": dict(execution_accounting),
    }
    ref = _AttemptPinRef(startup, attempt_id, expected_startup_sha256, expected_attempt_sha256)
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        _require_reserved_attempt_state(ref, "PERSONAL_LOCAL_FAILURE_ATTEMPT_NOT_RESERVED")
        _write_once_at(
            directory_fd,
            "failure.json",
            canonical_bytes(record),
            duplicate_code="PERSONAL_LOCAL_FAILURE_ALREADY_PUBLISHED",
        )


@dataclass(frozen=True)
class _CompletionPublicationRequest:
    consent_ctx: _PinnedConsentContext
    attempt_ref: _AttemptPinRef
    completion: PersonalLocalCompletionReceipt
    observed_output: Any
    paths: Any
    independently_pinned_identity: Any
    prepared_windows: Any
    execution_session: Any
    query_evidence: Any
    finished_at: str


def _require_verified_observed_output(observed_output: object) -> None:
    from .ordinary_v2_output_evidence import (
        ObservedPersonalLocalOutput,
        _PERSONAL_LOCAL_OBSERVATION_SEAL,
    )

    if type(observed_output) is not ObservedPersonalLocalOutput:
        raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_NOT_INDEPENDENTLY_VERIFIED")
    if observed_output._seal is not _PERSONAL_LOCAL_OBSERVATION_SEAL:
        raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_NOT_INDEPENDENTLY_VERIFIED")


def _require_completion_input_types(req: _CompletionPublicationRequest) -> None:
    if type(req.consent_ctx.preview) is not PersonalLocalWorkloadPreview:
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_INPUT_TYPE_INVALID")
    if type(req.consent_ctx.consent) is not PersonalLocalConsentRecord:
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_INPUT_TYPE_INVALID")
    if type(req.completion) is not PersonalLocalCompletionReceipt:
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_INPUT_TYPE_INVALID")


def _completion_matches_preview_and_output(req: _CompletionPublicationRequest) -> bool:
    comp = req.completion
    obs = req.observed_output
    prev = req.consent_ctx.preview
    attempt_id = req.attempt_ref.attempt_id
    expected_pairs = (
        (comp.attempt_id, attempt_id),
        (obs.attempt_id, attempt_id),
        (comp.consent_sha256, req.consent_ctx.consent.sha256),
        (comp.source_identity, prev.source_identity),
        (obs.source_identity, prev.source_identity),
        (comp.source_revision_id, prev.source_revision_id),
        (obs.source_revision_id, prev.source_revision_id),
        (comp.source_sha256, prev.source_sha256),
        (obs.source_sha256, prev.source_sha256),
        (comp.workload_manifest_sha256, prev.workload_manifest_sha256),
        (obs.workload_manifest_sha256, prev.workload_manifest_sha256),
        (comp.artifact_inventory_sha256, obs.artifact_inventory_sha256),
        (comp.temporal_binding_sha256, prev.temporal_binding_sha256),
        (comp.execution_accounting["persisted_window_count"], obs.persisted_window_count),
        (comp.technical_commitments, prev.technical_commitments),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        return False
    acc = comp.execution_accounting
    total_attempts = acc["build_encoding_attempts"] + acc["query_encoding_attempts"]
    return total_attempts <= prev.encoding_budget and comp.encoded_input_count <= prev.encoding_budget


def _validate_completion_resource_and_wall_limits(req: _CompletionPublicationRequest) -> None:
    prev = req.consent_ctx.preview
    ceilings = prev.resource_ceilings
    observations = req.completion.resource_observations
    if observations["classification"] == "SAMPLED":
        exceeded = any(
            observations[name] is not None and observations[name] > ceilings[f"max_{name}"]
            for name in _RESOURCE_OBSERVATION_METRIC_KEYS
        )
        if exceeded:
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_RESOURCE_CEILING_EXCEEDED")
    if req.completion.execution_accounting["elapsed_wall_clock_ms"] > prev.max_wall_clock_seconds * 1000:
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_EXECUTION_ACCOUNTING_INVALID")


def _validate_completion_publication_preconditions(req: _CompletionPublicationRequest) -> None:
    _require_verified_observed_output(req.observed_output)
    _require_completion_input_types(req)
    _validate_pinned_consent_context(req.consent_ctx)
    req.completion.validate_independently(expected_sha256=req.completion.sha256)
    req.consent_ctx.consent.require_preview(req.consent_ctx.preview)
    _parse_timestamp(req.finished_at, "PERSONAL_LOCAL_ATTEMPT_TERMINAL_TIME_INVALID")
    if not _completion_matches_preview_and_output(req):
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_OUTPUT_MISMATCH")
    _validate_completion_resource_and_wall_limits(req)


def _reopen_and_verify_output_unchanged(req: _CompletionPublicationRequest) -> Any:
    from .ordinary_v2_output_evidence import inspect_sealed_personal_local_output

    ctx = req.consent_ctx
    ref = req.attempt_ref
    fresh_output = inspect_sealed_personal_local_output(
        req.paths,
        independently_pinned_identity=req.independently_pinned_identity,
        prepared_windows=req.prepared_windows,
        startup=ctx.startup,
        preview=ctx.preview,
        consent=ctx.consent,
        attempt_id=ref.attempt_id,
        expected_startup_sha256=ctx.expected_startup_sha256,
        expected_preview_sha256=ctx.expected_preview_sha256,
        expected_consent_sha256=ctx.expected_consent_sha256,
        expected_attempt_sha256=ref.expected_attempt_sha256,
        output_lock_held=True,
    )
    if fresh_output._payload_sha256 != req.observed_output._payload_sha256:
        raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_CHANGED_AFTER_INSPECTION")
    return fresh_output


def _query_evidence_matches_output(
    req: _CompletionPublicationRequest,
    fresh_output: Any,
) -> bool:
    ev = req.query_evidence
    if type(ev) is not PersonalLocalQueryEvidence:
        return False
    ident = req.independently_pinned_identity
    expected_pairs = (
        (ev.attempt_id, req.attempt_ref.attempt_id),
        (ev.reservation_sha256, req.attempt_ref.expected_attempt_sha256),
        (ev.generation_id, ident.video_generation_id),
        (ev.revision_id, ident.video_revision_id),
        (ev.artifact_inventory_sha256, fresh_output.artifact_inventory_sha256),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _verify_attempt_journal_for_completion(
    directory_fd: int,
    req: _CompletionPublicationRequest,
) -> None:
    ref = req.attempt_ref
    reservation_raw = _read_regular_file_at(directory_fd, "reservation.json")
    reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
        reservation_raw, expected_sha256=ref.expected_attempt_sha256,
    )
    if (
        reservation.consent_sha256 != req.consent_ctx.consent.sha256
        or reservation.preview_sha256 != req.consent_ctx.preview.sha256
    ):
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_ATTEMPT_MISMATCH")
    claim_raw = _read_regular_file_at(directory_fd, "constructor-claim.json")
    claim = json.loads(claim_raw.decode("utf-8"))
    expected_claim = {
        "schema_id": "vip.personal-local.constructor-claim.v1",
        "attempt_id": ref.attempt_id,
        "reservation_sha256": ref.expected_attempt_sha256,
    }
    if claim != expected_claim or canonical_bytes(claim) != claim_raw:
        raise PersonalLocalContractError("PERSONAL_LOCAL_CONSTRUCTOR_CLAIM_INVALID")


def _write_completion_and_succeeded_terminal(
    directory_fd: int,
    req: _CompletionPublicationRequest,
) -> None:
    req.execution_session._require_before_deadline()
    _write_once_at(
        directory_fd,
        "completion.json",
        req.completion.to_canonical_bytes(),
        duplicate_code="PERSONAL_LOCAL_COMPLETION_ALREADY_PUBLISHED",
    )
    req.execution_session._require_before_deadline()
    terminal = {
        "schema_id": "vip.personal-local.attempt-terminal.v1",
        "attempt_id": req.attempt_ref.attempt_id,
        "disposition": "SUCCEEDED",
        "reservation_sha256": req.attempt_ref.expected_attempt_sha256,
        "finished_at": req.finished_at,
        "completion_sha256": req.completion.sha256,
    }
    _write_once_at(
        directory_fd,
        "terminal.json",
        canonical_bytes(terminal),
        duplicate_code="PERSONAL_LOCAL_ATTEMPT_TERMINAL",
    )


def _publish_verified_completion_locked(
    directory_fd: int,
    req: _CompletionPublicationRequest,
) -> None:
    _require_reserved_attempt_state(req.attempt_ref, "PERSONAL_LOCAL_ATTEMPT_TERMINAL")
    fresh_output = _reopen_and_verify_output_unchanged(req)
    if type(req.execution_session) is not PersonalLocalSession:
        raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_NOT_ACCEPTED")
    if not _query_evidence_matches_output(req, fresh_output):
        raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_OUTPUT_BINDING_MISMATCH")
    req.execution_session.require_publication_evidence(
        query_evidence=req.query_evidence,
        execution_accounting=req.completion.execution_accounting,
    )
    _verify_attempt_journal_for_completion(directory_fd, req)
    _write_completion_and_succeeded_terminal(directory_fd, req)


def publish_personal_local_completion(
    *,
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    completion: PersonalLocalCompletionReceipt,
    observed_output: object,
    paths: object = None,
    independently_pinned_identity: object = None,
    prepared_windows: object = None,
    execution_session: object = None,
    query_evidence: object = None,
    finished_at: str,
    expected_startup_sha256: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
    expected_attempt_sha256: str,
) -> None:
    """Publish success only after the independent sealed-output verifier has reopened artifacts."""
    from persistent_local_index.storage import WriterLock

    req = _CompletionPublicationRequest(
        consent_ctx=_PinnedConsentContext(
            startup=startup,
            preview=preview,
            consent=consent,
            expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256,
            expected_consent_sha256=expected_consent_sha256,
        ),
        attempt_ref=_AttemptPinRef(
            startup=startup,
            attempt_id=attempt_id,
            expected_startup_sha256=expected_startup_sha256,
            expected_attempt_sha256=expected_attempt_sha256,
        ),
        completion=completion,
        observed_output=observed_output,
        paths=paths,
        independently_pinned_identity=independently_pinned_identity,
        prepared_windows=prepared_windows,
        execution_session=execution_session,
        query_evidence=query_evidence,
        finished_at=finished_at,
    )
    _validate_completion_publication_preconditions(req)
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        with WriterLock.existing_shared(paths.lock):  # type: ignore[union-attr]
            _publish_verified_completion_locked(directory_fd, req)


def claim_personal_local_attempt_constructor(
    *,
    startup: PersonalLocalStartupConfig,
    attempt_id: str,
    expected_startup_sha256: str,
    expected_attempt_sha256: str,
) -> None:
    """Durably and exclusively claim the only physical constructor entry."""
    ref = _AttemptPinRef(startup, attempt_id, expected_startup_sha256, expected_attempt_sha256)
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        _require_reserved_attempt_state(ref, "PERSONAL_LOCAL_ATTEMPT_NOT_CONSTRUCTIBLE")
        _load_verified_reservation_at(
            directory_fd, attempt_id, expected_attempt_sha256, missing_as_not_reserved=False,
        )
        claim = canonical_bytes({
            "schema_id": "vip.personal-local.constructor-claim.v1",
            "attempt_id": attempt_id,
            "reservation_sha256": expected_attempt_sha256,
        })
        _write_once_at(
            directory_fd,
            "constructor-claim.json",
            claim,
            duplicate_code="PERSONAL_LOCAL_CONSTRUCTOR_ALREADY_CLAIMED",
        )


_PERSONAL_LOCAL_GATE_SEAL = object()


def _require_positive_accounting_delta(count: int, code: str) -> None:
    if not _is_positive_strict_int(count):
        raise PersonalLocalContractError(code)


class PersonalLocalExecutionAccounting:
    """Thread-safe run-local counters for constructor and successful/attempted encodings."""

    __slots__ = (
        "_lock", "_started", "_constructor_entries", "_build_attempts", "_build_successes",
        "_query_attempts", "_query_successes",
    )

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started = time.monotonic()
        self._constructor_entries = 0
        self._build_attempts = 0
        self._build_successes = 0
        self._query_attempts = 0
        self._query_successes = 0

    def physical_constructor_entry(self) -> None:
        with self._lock:
            self._constructor_entries += 1
            if self._constructor_entries > 1:
                raise PersonalLocalContractError("PERSONAL_LOCAL_CONSTRUCTOR_BUDGET_EXCEEDED")

    def build_attempt(self, count: int = 1) -> None:
        _require_positive_accounting_delta(count, "PERSONAL_LOCAL_BUILD_ACCOUNTING_INVALID")
        with self._lock:
            self._build_attempts += count

    def build_success(self, count: int = 1) -> None:
        _require_positive_accounting_delta(count, "PERSONAL_LOCAL_BUILD_ACCOUNTING_INVALID")
        with self._lock:
            self._build_successes += count
            if self._build_successes > self._build_attempts:
                raise PersonalLocalContractError("PERSONAL_LOCAL_BUILD_ACCOUNTING_INVALID")

    def query_attempt(self, count: int = 1) -> None:
        _require_positive_accounting_delta(count, "PERSONAL_LOCAL_QUERY_ACCOUNTING_INVALID")
        with self._lock:
            self._query_attempts += count

    def _check_budget_available_unlocked(self, additional: int, budget: int) -> None:
        if not _is_positive_strict_int(budget):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_INVALID")
        if self._build_attempts + self._query_attempts + additional > budget:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_EXCEEDED")

    def reserve_build_encoding(self, *, budget: int) -> None:
        """Atomically debit one combined BUILD/query encoding slot before encoder entry."""
        with self._lock:
            self._check_budget_available_unlocked(1, budget)
            self._build_attempts += 1

    def reserve_query_encoding(self, *, budget: int) -> None:
        """Reserve the one bounded query atomically before retrieval can invoke its encoder."""
        with self._lock:
            self._check_budget_available_unlocked(1, budget)
            self._query_attempts += 1

    def query_success(self, count: int = 1) -> None:
        _require_positive_accounting_delta(count, "PERSONAL_LOCAL_QUERY_ACCOUNTING_INVALID")
        with self._lock:
            self._query_successes += count
            if self._query_successes > self._query_attempts:
                raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_ACCOUNTING_INVALID")

    def completion_snapshot(self, *, persisted_window_count: int) -> dict[str, int]:
        if not _is_nonnegative_strict_int(persisted_window_count):
            raise PersonalLocalContractError("PERSONAL_LOCAL_PERSISTED_WINDOW_COUNT_INVALID")
        with self._lock:
            return {
                "physical_constructor_entries": self._constructor_entries,
                "build_encoding_attempts": self._build_attempts,
                "build_encoding_successes": self._build_successes,
                "query_encoding_attempts": self._query_attempts,
                "query_encoding_successes": self._query_successes,
                "persisted_window_count": persisted_window_count,
                "elapsed_wall_clock_ms": max(0, math.ceil((time.monotonic() - self._started) * 1000)),
            }

    def require_encoding_budget(self, *, additional_encodings: int, budget: int) -> None:
        if not _is_positive_strict_int(additional_encodings) or not _is_positive_strict_int(budget):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_INVALID")
        with self._lock:
            self._check_budget_available_unlocked(additional_encodings, budget)

    @property
    def started_monotonic(self) -> float:
        with self._lock:
            return self._started


@dataclass(frozen=True)
class _LoaderValidationRequest:
    model_root: str | Path
    model_revision: str
    weights_sha256: str
    processor_digest: str
    artifact_inventory_sha256: str | None
    direct_modality_identity: object
    expected_profile_fingerprints: tuple[str, str] | None
    application_identity: str | None
    application_version: str | None
    application_implementation_sha256: str | None
    runtime_implementation_sha256: str
    precall_binding: object | None


def _loader_request_matches_startup_commitments(
    gate: PersonalLocalConstructionGate,
    req: _LoaderValidationRequest,
) -> bool:
    from .local_semantic import DirectModalityEG2Identity

    if type(req.direct_modality_identity) is not DirectModalityEG2Identity:
        return False
    if req.expected_profile_fingerprints is None or len(req.expected_profile_fingerprints) != 2:
        return False
    tech = gate._startup.technical_commitments
    profiles = tech["modality_profile"]
    expected_pairs = (
        (str(Path(req.model_root)), gate._startup.model_root),
        (req.model_revision, tech["model"]["revision"]),
        (req.weights_sha256, tech["model"]["weights_sha256"]),
        (req.artifact_inventory_sha256, tech["model"]["artifact_inventory_sha256"]),
        (req.processor_digest, tech["processor"]["artifact_inventory_sha256"]),
        (req.expected_profile_fingerprints, (profiles["point_fingerprint"], profiles["video_fingerprint"])),
        (req.application_identity, tech["application"]["identity"]),
        (req.application_version, tech["application"]["version"]),
        (req.application_implementation_sha256, tech["application"]["implementation_sha256"]),
        (req.runtime_implementation_sha256, tech["runtime"]["implementation_sha256"]),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        return False
    state = get_personal_local_attempt_state(
        startup=gate._startup,
        attempt_id=gate._reservation.attempt_id,
        expected_startup_sha256=gate._pins[0],
        expected_attempt_sha256=gate._reservation.sha256,
    )
    return state == "RESERVED"


def _direct_identity_matches_loader_commitments(
    tech: Mapping[str, Any],
    direct_identity: Any,
    processor_digest: str,
) -> bool:
    model = tech["model"]
    processor = tech["processor"]
    runtime = tech["runtime"]
    expected_pairs = (
        (direct_identity.model_revision, model["revision"]),
        (direct_identity.weights_sha256, model["weights_sha256"]),
        (direct_identity.model_inventory_sha256, model["artifact_inventory_sha256"]),
        (direct_identity.processor_identity, processor["identity"]),
        (direct_identity.processor_digest, processor_digest),
        (direct_identity.runtime_identity, runtime["identity"]),
        (direct_identity.runtime_lock_sha256, runtime["runtime_lock_sha256"]),
        (direct_identity.package_set_sha256, runtime["package_set_sha256"]),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _validate_gate_loader_request(
    gate: PersonalLocalConstructionGate,
    req: _LoaderValidationRequest,
) -> None:
    startup_pin, preview_pin, consent_pin = gate._pins
    _validate_pinned_consent_context(
        _PinnedConsentContext(
            startup=gate._startup,
            preview=gate._preview,
            consent=gate._consent,
            expected_startup_sha256=startup_pin,
            expected_preview_sha256=preview_pin,
            expected_consent_sha256=consent_pin,
        )
    )
    if not _loader_request_matches_startup_commitments(gate, req):
        raise PersonalLocalContractError("PERSONAL_LOCAL_LOADER_COMMITMENT_MISMATCH")
    if not _direct_identity_matches_loader_commitments(
        gate._startup.technical_commitments, req.direct_modality_identity, req.processor_digest,
    ):
        raise PersonalLocalContractError("PERSONAL_LOCAL_LOADER_IDENTITY_MISMATCH")


class PersonalLocalConstructionGate:
    """Internal one-shot loader gate issued only after local consent and reservation."""

    __slots__ = (
        "_seal", "_startup", "_preview", "_consent", "_reservation", "_pins", "_accounting",
        "_claimed", "_claim_lock",
    )

    def __init__(
        self,
        seal: object,
        startup: PersonalLocalStartupConfig,
        preview: PersonalLocalWorkloadPreview,
        consent: PersonalLocalConsentRecord,
        reservation: PersonalLocalAttemptRecord,
        pins: tuple[str, str, str],
        accounting: PersonalLocalExecutionAccounting | None = None,
    ) -> None:
        if seal is not _PERSONAL_LOCAL_GATE_SEAL:
            raise TypeError("Personal Local construction gates are issued by the consent workflow")
        object.__setattr__(self, "_seal", seal)
        object.__setattr__(self, "_startup", startup)
        object.__setattr__(self, "_preview", preview)
        object.__setattr__(self, "_consent", consent)
        object.__setattr__(self, "_reservation", reservation)
        object.__setattr__(self, "_pins", pins)
        object.__setattr__(self, "_accounting", accounting)
        object.__setattr__(self, "_claimed", False)
        object.__setattr__(self, "_claim_lock", threading.Lock())

    def __setattr__(self, name: str, value: object) -> None:
        del name, value
        raise AttributeError("Personal Local construction gates are immutable")

    def validate_loader_request(
        self,
        *,
        model_root: str | Path,
        model_revision: str,
        weights_sha256: str,
        processor_digest: str,
        artifact_inventory_sha256: str | None,
        direct_modality_identity: object,
        expected_profile_fingerprints: tuple[str, str] | None,
        application_identity: str | None,
        application_version: str | None,
        application_implementation_sha256: str | None,
        runtime_implementation_sha256: str,
        precall_binding: object | None,
    ) -> None:
        if self._seal is not _PERSONAL_LOCAL_GATE_SEAL or precall_binding is not None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_LOADER_GATE_INVALID")
        _validate_gate_loader_request(
            self,
            _LoaderValidationRequest(
                model_root=model_root,
                model_revision=model_revision,
                weights_sha256=weights_sha256,
                processor_digest=processor_digest,
                artifact_inventory_sha256=artifact_inventory_sha256,
                direct_modality_identity=direct_modality_identity,
                expected_profile_fingerprints=expected_profile_fingerprints,
                application_identity=application_identity,
                application_version=application_version,
                application_implementation_sha256=application_implementation_sha256,
                runtime_implementation_sha256=runtime_implementation_sha256,
                precall_binding=precall_binding,
            ),
        )

    def claim_constructor(self) -> None:
        with self._claim_lock:
            if self._seal is not _PERSONAL_LOCAL_GATE_SEAL or self._claimed:
                raise PersonalLocalContractError("PERSONAL_LOCAL_CONSTRUCTOR_ALREADY_CLAIMED")
            claim_personal_local_attempt_constructor(
                startup=self._startup,
                attempt_id=self._reservation.attempt_id,
                expected_startup_sha256=self._pins[0],
                expected_attempt_sha256=self._reservation.sha256,
            )
            object.__setattr__(self, "_claimed", True)
            if self._accounting is not None:
                self._accounting.physical_constructor_entry()


def open_personal_local_construction_gate(
    *,
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    created_at: str,
    expected_startup_sha256: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
    accounting: PersonalLocalExecutionAccounting | None = None,
) -> tuple[PersonalLocalConstructionGate, PersonalLocalAttemptRecord]:
    """Validate consent and durably reserve before issuing the one-constructor gate."""
    if accounting is not None and type(accounting) is not PersonalLocalExecutionAccounting:
        raise PersonalLocalContractError("PERSONAL_LOCAL_EXECUTION_ACCOUNTING_INVALID")
    reservation = reserve_personal_local_attempt(
        startup=startup,
        preview=preview,
        consent=consent,
        attempt_id=attempt_id,
        created_at=created_at,
        expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256,
    )
    pins = (expected_startup_sha256, expected_preview_sha256, expected_consent_sha256)
    return (
        PersonalLocalConstructionGate(
            _PERSONAL_LOCAL_GATE_SEAL, startup, preview, consent, reservation, pins, accounting,
        ),
        reservation,
    )


_PERSONAL_LOCAL_QUERY_SEAL = object()


@dataclass(frozen=True)
class PersonalLocalQueryEvidence:
    query_sha256: str
    runtime_identity: str
    runtime_object_id: int
    top_k: int
    hit_count: int
    attempt_id: str
    reservation_sha256: str
    generation_id: str
    revision_id: str
    artifact_inventory_sha256: str
    _payload_sha256: str = field(default="", repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        raw = canonical_bytes({
            "query_sha256": self.query_sha256,
            "runtime_identity": self.runtime_identity,
            "runtime_object_id": self.runtime_object_id,
            "top_k": self.top_k,
            "hit_count": self.hit_count,
            "attempt_id": self.attempt_id,
            "reservation_sha256": self.reservation_sha256,
            "generation_id": self.generation_id,
            "revision_id": self.revision_id,
            "artifact_inventory_sha256": self.artifact_inventory_sha256,
        })
        if self._seal is not _PERSONAL_LOCAL_QUERY_SEAL:
            raise TypeError("Personal Local query evidence is session-issued")
        if hashlib.sha256(raw).hexdigest() != self._payload_sha256:
            raise TypeError("Personal Local query evidence is session-issued")


@dataclass(frozen=True)
class _SessionInitSpec:
    startup: PersonalLocalStartupConfig
    preview: PersonalLocalWorkloadPreview
    consent: PersonalLocalConsentRecord
    runtime: Any
    accounting: PersonalLocalExecutionAccounting
    construction_gate: PersonalLocalConstructionGate
    expected_startup_sha256: str
    expected_preview_sha256: str
    snapshot: object
    output_revalidator: object
    verified_output: object


def _is_claimed_gate_for_accounting(
    gate: object,
    accounting: object,
) -> bool:
    if type(accounting) is not PersonalLocalExecutionAccounting:
        return False
    if type(gate) is not PersonalLocalConstructionGate or gate._seal is not _PERSONAL_LOCAL_GATE_SEAL:
        return False
    return gate._claimed is True and gate._accounting is accounting


def _gate_and_runtime_match_session_spec(spec: _SessionInitSpec) -> bool:
    gate = spec.construction_gate
    if not _is_claimed_gate_for_accounting(gate, spec.accounting):
        return False
    expected_digests = (
        (gate._preview.sha256, spec.preview.sha256),
        (gate._consent.sha256, spec.consent.sha256),
        (gate._startup.sha256, spec.startup.sha256),
    )
    if any(actual != expected for actual, expected in expected_digests):
        return False
    if getattr(spec.runtime.profile, "representation_kind", "VIDEO_WINDOW") != "VIDEO_WINDOW":
        return False
    expected_fp = spec.preview.technical_commitments["modality_profile"]["video_fingerprint"]
    return spec.runtime.profile.profile_fingerprint == expected_fp


def _validate_session_init_spec(spec: _SessionInitSpec) -> None:
    from .local_semantic import CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime

    if spec.verified_output is not None:
        _require_verified_observed_output(spec.verified_output)
    _validate_pinned_consent_context(
        _PinnedConsentContext(
            startup=spec.startup,
            preview=spec.preview,
            consent=spec.consent,
            expected_startup_sha256=spec.expected_startup_sha256,
            expected_preview_sha256=spec.expected_preview_sha256,
            expected_consent_sha256=spec.consent.sha256,
        )
    )
    if type(spec.runtime) not in (CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime):
        raise PersonalLocalContractError("PERSONAL_LOCAL_CHECKED_RUNTIME_REQUIRED")
    if not _gate_and_runtime_match_session_spec(spec):
        raise PersonalLocalContractError("PERSONAL_LOCAL_RUNTIME_PREVIEW_MISMATCH")
    if spec.output_revalidator is not None and not callable(spec.output_revalidator):
        raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_REVALIDATOR_INVALID")


def _resolve_session_query_snapshot(bound_snapshot: object, supplied_snapshot: object) -> Any:
    if bound_snapshot is not None:
        if supplied_snapshot is not None and supplied_snapshot is not bound_snapshot:
            raise PersonalLocalContractError("PERSONAL_LOCAL_SESSION_SNAPSHOT_MISMATCH")
        return bound_snapshot
    if supplied_snapshot is None:
        raise PersonalLocalContractError("PERSONAL_LOCAL_SESSION_SNAPSHOT_REQUIRED")
    return supplied_snapshot


def _resolve_session_query_parameters(
    preview: PersonalLocalWorkloadPreview,
    query: str | None,
    top_k: int | None,
) -> tuple[str, int]:
    value = preview.query if query is None else query
    limit = preview.top_k if top_k is None else top_k
    if type(value) is not str or value != preview.query:
        raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_PREVIEW_MISMATCH")
    if not _is_positive_strict_int(limit) or limit > preview.top_k:
        raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_PREVIEW_MISMATCH")
    return value, limit


def _build_session_query_evidence_payload(
    session: PersonalLocalSession,
    query_and_counts: tuple[str, int, int],
    snapshot: Any,
) -> dict[str, Any]:
    query_text, top_k, hit_count = query_and_counts
    reservation = session._construction_gate._reservation
    return {
        "query_sha256": hashlib.sha256(query_text.encode("utf-8")).hexdigest(),
        "runtime_identity": session._runtime.profile.profile_fingerprint,
        "runtime_object_id": id(session._runtime),
        "top_k": top_k,
        "hit_count": hit_count,
        "attempt_id": reservation.attempt_id,
        "reservation_sha256": reservation.sha256,
        "generation_id": snapshot.generation_id if snapshot is not None else "",
        "revision_id": snapshot.revision_id if snapshot is not None else "",
        "artifact_inventory_sha256": getattr(session._verified_output, "artifact_inventory_sha256", ""),
    }


def _session_query_evidence_is_consistent(
    session: PersonalLocalSession,
    query_evidence: PersonalLocalQueryEvidence,
    execution_accounting: object,
) -> bool:
    if not isinstance(execution_accounting, Mapping):
        return False
    if session._verified_output is None or session._snapshot is None:
        return False
    expected_record = _build_session_query_evidence_payload(
        session,
        (session._preview.query, query_evidence.top_k, query_evidence.hit_count),
        session._snapshot,
    )
    expected_digest = hashlib.sha256(canonical_bytes(expected_record)).hexdigest()
    expected_pairs = (
        (query_evidence._payload_sha256, expected_digest),
        (query_evidence.runtime_identity, session._runtime.profile.profile_fingerprint),
        (query_evidence.runtime_object_id, id(session._runtime)),
        (session._verified_output.attempt_id, session._construction_gate._reservation.attempt_id),
        (query_evidence.artifact_inventory_sha256, session._verified_output.artifact_inventory_sha256),
        (query_evidence.generation_id, session._snapshot.generation_id),
        (query_evidence.revision_id, session._snapshot.revision_id),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _publication_accounting_matches_live_counters(
    execution_accounting: Mapping[str, Any],
    issued: Mapping[str, int] | None,
    current: Mapping[str, int],
    persisted: object,
) -> bool:
    if issued is None or set(execution_accounting) != set(current):
        return False
    if dict(execution_accounting) != dict(issued):
        return False
    non_time_keys = (k for k in current if k != "elapsed_wall_clock_ms")
    if any(execution_accounting[key] != current[key] for key in non_time_keys):
        return False
    elapsed = execution_accounting.get("elapsed_wall_clock_ms")
    if not _is_nonnegative_strict_int(elapsed) or elapsed > current["elapsed_wall_clock_ms"]:
        return False
    return _live_publication_counters_valid(current, persisted)


def _live_publication_counters_valid(current: Mapping[str, int], persisted: object) -> bool:
    if current["physical_constructor_entries"] != 1:
        return False
    if (current["query_encoding_attempts"], current["query_encoding_successes"]) != (1, 1):
        return False
    return current["build_encoding_successes"] == persisted


class PersonalLocalSession:
    """One-runtime BUILD/query facade over shared technical and ranking operations."""

    __slots__ = (
        "_preview", "_startup", "_runtime", "_accounting", "_deadline", "_query_issued",
        "_query_evidence", "_snapshot", "_output_revalidator", "_completion_accounting",
        "_construction_gate", "_verified_output",
    )

    def __init__(
        self,
        *,
        startup: PersonalLocalStartupConfig,
        preview: PersonalLocalWorkloadPreview,
        consent: PersonalLocalConsentRecord,
        runtime: object,
        accounting: PersonalLocalExecutionAccounting,
        construction_gate: PersonalLocalConstructionGate,
        expected_startup_sha256: str,
        expected_preview_sha256: str,
        snapshot: object = None,
        output_revalidator: object = None,
        verified_output: object = None,
    ) -> None:
        spec = _SessionInitSpec(
            startup=startup,
            preview=preview,
            consent=consent,
            runtime=runtime,
            accounting=accounting,
            construction_gate=construction_gate,
            expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256,
            snapshot=snapshot,
            output_revalidator=output_revalidator,
            verified_output=verified_output,
        )
        _validate_session_init_spec(spec)
        object.__setattr__(self, "_preview", preview)
        object.__setattr__(self, "_startup", startup)
        object.__setattr__(self, "_runtime", runtime)
        object.__setattr__(self, "_accounting", accounting)
        object.__setattr__(self, "_deadline", accounting.started_monotonic + preview.max_wall_clock_seconds)
        object.__setattr__(self, "_query_issued", False)
        object.__setattr__(self, "_query_evidence", None)
        object.__setattr__(self, "_snapshot", snapshot)
        object.__setattr__(self, "_output_revalidator", output_revalidator)
        object.__setattr__(self, "_completion_accounting", None)
        object.__setattr__(self, "_construction_gate", construction_gate)
        object.__setattr__(self, "_verified_output", verified_output)

    def __setattr__(self, name: str, value: object) -> None:
        del name, value
        raise AttributeError("Personal Local sessions are immutable")

    def encode_build_window(self, window: object) -> object:
        self._require_before_deadline()
        self._accounting.reserve_build_encoding(budget=self._preview.encoding_budget)
        self._require_before_deadline()
        batch = self._runtime.encode_video_windows((window,))
        self._require_before_deadline()
        if len(batch.receipts) != 1 or batch.vectors.shape[0] != 1:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BUILD_ENCODING_RESULT_INVALID")
        self._accounting.build_success()
        return batch

    def query(
        self,
        snapshot: object = None,
        *,
        query: str | None = None,
        top_k: int | None = None,
    ) -> tuple[object, PersonalLocalQueryEvidence]:
        from .video_retrieval import search_video_window_snapshot

        if self._query_issued:
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_ALREADY_EXECUTED")
        active_snapshot = _resolve_session_query_snapshot(self._snapshot, snapshot)
        value, limit = _resolve_session_query_parameters(self._preview, query, top_k)
        self._require_before_deadline()
        self._accounting.reserve_query_encoding(budget=self._preview.encoding_budget)
        self._require_before_deadline()
        result = search_video_window_snapshot(
            snapshot=active_snapshot,
            runtime=self._runtime,
            query=value,
            top_k=limit,
            revalidate=self._revalidate,
            on_query_success=self._query_success_before_deadline,
        )
        self._require_before_deadline()
        object.__setattr__(self, "_query_issued", True)
        record = _build_session_query_evidence_payload(
            self, (value, limit, len(result.hits)), active_snapshot,
        )
        evidence = PersonalLocalQueryEvidence(
            **record,
            _payload_sha256=hashlib.sha256(canonical_bytes(record)).hexdigest(),
            _seal=_PERSONAL_LOCAL_QUERY_SEAL,
        )
        object.__setattr__(self, "_query_evidence", evidence)
        return result, evidence

    def execution_accounting(self, *, persisted_window_count: int) -> Mapping[str, int]:
        """Issue one immutable completion snapshot after the bounded query."""
        if not self._query_issued:
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_NOT_ACCEPTED")
        previous = self._completion_accounting
        if previous is not None:
            if previous["persisted_window_count"] != persisted_window_count:
                raise PersonalLocalContractError("PERSONAL_LOCAL_EXECUTION_ACCOUNTING_MISMATCH")
            return previous
        current = self._accounting.completion_snapshot(persisted_window_count=persisted_window_count)
        self._require_before_deadline()
        immutable = MappingProxyType(current)
        object.__setattr__(self, "_completion_accounting", immutable)
        return immutable

    def require_publication_evidence(
        self,
        *,
        query_evidence: object,
        execution_accounting: object,
    ) -> None:
        """Bind successful publication to this session's completed query and live counters."""
        if type(query_evidence) is not PersonalLocalQueryEvidence or not self._query_issued:
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_NOT_ACCEPTED")
        if query_evidence is not self._query_evidence or query_evidence._seal is not _PERSONAL_LOCAL_QUERY_SEAL:
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_NOT_ACCEPTED")
        if not _session_query_evidence_is_consistent(self, query_evidence, execution_accounting):
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_EVIDENCE_INVALID")
        assert isinstance(execution_accounting, Mapping)
        persisted = execution_accounting.get("persisted_window_count")
        current = self._accounting.completion_snapshot(persisted_window_count=persisted)  # type: ignore[arg-type]
        if not _publication_accounting_matches_live_counters(
            execution_accounting, self._completion_accounting, current, persisted,
        ):
            raise PersonalLocalContractError("PERSONAL_LOCAL_EXECUTION_ACCOUNTING_MISMATCH")

    def _query_success_before_deadline(self, count: int) -> None:
        self._require_before_deadline()
        self._accounting.query_success(count)

    def _require_before_deadline(self) -> None:
        if time.monotonic() > self._deadline:
            raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_DEADLINE_EXCEEDED")

    def _revalidate(self) -> None:
        self._require_before_deadline()
        if self._output_revalidator is not None:
            self._output_revalidator()


def open_personal_local_video_session(
    *,
    paths: object,
    independently_pinned_identity: object,
    prepared_windows: object,
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    runtime: object,
    accounting: PersonalLocalExecutionAccounting,
    construction_gate: PersonalLocalConstructionGate,
    expected_startup_sha256: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
    expected_attempt_sha256: str,
) -> PersonalLocalSession:
    """Open a query-scoped session only after freshly reopening its reserved Personal Local artifacts."""
    from .ordinary_v2_output_evidence import (
        inspect_sealed_personal_local_output,
        read_personal_local_video_snapshot,
    )

    snapshot, observed = read_personal_local_video_snapshot(
        paths,
        independently_pinned_identity=independently_pinned_identity,
        prepared_windows=prepared_windows,
        startup=startup,
        preview=preview,
        consent=consent,
        attempt_id=attempt_id,
        expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256,
        expected_attempt_sha256=expected_attempt_sha256,
    )

    def revalidate_output() -> None:
        current = inspect_sealed_personal_local_output(
            paths, independently_pinned_identity=independently_pinned_identity,
            prepared_windows=prepared_windows, startup=startup, preview=preview, consent=consent,
            attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256, expected_consent_sha256=expected_consent_sha256,
            expected_attempt_sha256=expected_attempt_sha256,
        )
        if current._payload_sha256 != observed._payload_sha256:
            raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_CHANGED_AFTER_SESSION_OPEN")

    return PersonalLocalSession(
        startup=startup,
        preview=preview,
        consent=consent,
        runtime=runtime,
        accounting=accounting,
        construction_gate=construction_gate,
        expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        snapshot=snapshot,
        output_revalidator=revalidate_output,
        verified_output=observed,
    )


def _build_preview_payload_dict(
    startup: PersonalLocalStartupConfig,
    source: Mapping[str, Any],
    commitments: tuple[str, str, str],
    query_params: tuple[str, str, int],
) -> dict[str, Any]:
    prepared_sha, coverage_sha, temporal_sha = commitments
    preview_id, query, top_k = query_params
    tech = startup.technical_commitments
    return {
        "schema_id": PersonalLocalWorkloadPreview.SCHEMA_ID,
        "preview_id": preview_id,
        "source_identity": source["occurrence_id"],
        "source_revision_id": source["source_revision_id"],
        "source_sha256": source["source_sha256"],
        "workload_manifest_sha256": startup.workload_manifest_sha256,
        "prepared_input_sha256": prepared_sha,
        "ordered_coverage_sha256": coverage_sha,
        "temporal_binding_sha256": temporal_sha,
        "application_identity": startup.application_identity,
        "model_identity": tech["model"]["identity"],
        "processor_identity": tech["processor"]["identity"],
        "runtime_identity": startup.runtime_identity,
        "operations": ["build", "query"],
        "model_root": startup.model_root,
        "output_root": startup.output_root,
        "attempt_namespace": startup.attempt_namespace,
        "query": query,
        "top_k": top_k,
        "constructor_budget": 1,
        "encoding_budget": startup.resource_ceilings["max_encoded_inputs"],
        "max_wall_clock_seconds": startup.max_wall_clock_seconds,
        "technical_commitments": tech,
        "resource_ceilings": startup.resource_ceilings,
        "retention_policy": startup.retention_policy,
    }


def preview_personal_local_video_workload(
    *,
    workload: object,
    artifact_root: Path,
    startup: PersonalLocalStartupConfig,
    expected_workload_sha256: str,
    expected_pts_timebase_evidence_sha256: str,
    query: str,
    top_k: int,
    preview_id: str,
    expected_startup_sha256: str,
) -> PersonalLocalWorkloadPreview:
    """Create a closed preview from independently validated workload inputs and startup pins."""
    from dataclasses import replace
    from persistent_local_index.video_persistence import build_video_identity
    from .ordinary_v2_build import prepare_personal_local_video_inputs
    from .ordinary_v2_output_evidence import personal_local_prepared_input_commitments

    startup.validate_independently(expected_sha256=expected_startup_sha256)
    if startup.workload_manifest_sha256 != expected_workload_sha256:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_WORKLOAD_PIN_MISMATCH")
    if not _is_nonempty_stripped_str(query) or not _is_positive_strict_int(top_k):
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_QUERY_INVALID")
    if not _is_nonempty_str(preview_id):
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_ID_INVALID")
    spec, windows = prepare_personal_local_video_inputs(
        workload,
        expected_workload_sha256=expected_workload_sha256,
        expected_pts_timebase_evidence_sha256=expected_pts_timebase_evidence_sha256,
        artifact_root=artifact_root,
    )
    if not windows:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_PREPARED_INPUTS_EMPTY")
    modality = startup.technical_commitments["modality_profile"]
    personal_spec = replace(
        spec, qualification_mode="PERSONAL_LOCAL", runtime_identity=modality["video_fingerprint"],
    )
    identity = build_video_identity(personal_spec)
    commitments = personal_local_prepared_input_commitments(identity, windows)
    payload = _build_preview_payload_dict(
        startup, identity.declared_inventory[0], commitments, (preview_id, query, top_k),
    )
    raw = canonical_bytes(payload)
    return PersonalLocalWorkloadPreview.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )


@dataclass(frozen=True)
class _WorkflowRunRequest:
    consent_ctx: _PinnedConsentContext
    workload: object
    artifact_root: Path
    attempt_id: str
    created_at: str
    direct_modality_identity: object
    expected_workload_sha256: str
    expected_pts_timebase_evidence_sha256: str
    on_event: object
    synthetic_test_runtime: object


@dataclass
class _WorkflowMutableProgress:
    persisted_window_count: int = 0
    failure_evidence_published: bool = False


def _utc_now_iso_z() -> str:
    from datetime import timezone

    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _emit_workflow_event(
    req: _WorkflowRunRequest,
    event: str,
    completed_windows: int | None = None,
    total_windows: int | None = None,
) -> None:
    if req.on_event is None:
        return
    assert callable(req.on_event)
    prev = req.consent_ctx.preview
    req.on_event({
        "event": event,
        "source_identity": prev.source_identity,
        "source_revision_id": prev.source_revision_id,
        "attempt_id": req.attempt_id,
        "phase": "BUILD",
        "completed_windows": completed_windows,
        "total_windows": total_windows,
    })


def _validate_workflow_record_types(ctx: _PinnedConsentContext) -> None:
    if type(ctx.startup) is not PersonalLocalStartupConfig:
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_INPUT_TYPE_INVALID")
    if type(ctx.preview) is not PersonalLocalWorkloadPreview:
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_INPUT_TYPE_INVALID")
    if type(ctx.consent) is not PersonalLocalConsentRecord:
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_INPUT_TYPE_INVALID")


def _validate_workflow_preconditions(req: _WorkflowRunRequest) -> None:
    ctx = req.consent_ctx
    _validate_workflow_record_types(ctx)
    if req.on_event is not None and not callable(req.on_event):
        raise PersonalLocalContractError("PERSONAL_LOCAL_EVENT_OBSERVER_INVALID")
    _validate_pinned_consent_context(ctx)
    if (
        req.expected_workload_sha256 != ctx.preview.workload_manifest_sha256
        or req.expected_workload_sha256 != ctx.startup.workload_manifest_sha256
    ):
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKLOAD_EXPECTATION_MISMATCH")
    verify_personal_local_technical_identity(
        technical_commitments=ctx.preview.technical_commitments,
        direct_modality_identity=req.direct_modality_identity,
        application_identity=ctx.startup.application_identity,
        model_root=ctx.preview.model_root,
    )


def _prepare_verified_workflow_identity_and_windows(
    req: _WorkflowRunRequest,
) -> tuple[Any, Any]:
    from dataclasses import replace
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity
    from .ordinary_v2_build import prepare_personal_local_video_inputs
    from .ordinary_v2_output_evidence import (
        personal_local_prepared_input_commitments,
        require_personal_local_preview_identity,
    )

    spec, windows = prepare_personal_local_video_inputs(
        req.workload,
        expected_workload_sha256=req.expected_workload_sha256,
        expected_pts_timebase_evidence_sha256=req.expected_pts_timebase_evidence_sha256,
        artifact_root=req.artifact_root,
    )
    if type(spec) is not VideoBuildSpec or not windows:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")
    prev = req.consent_ctx.preview
    modality = prev.technical_commitments["modality_profile"]
    personal_spec = replace(
        spec, qualification_mode="PERSONAL_LOCAL", runtime_identity=modality["video_fingerprint"],
    )
    identity = build_video_identity(personal_spec)
    require_personal_local_preview_identity(prev, identity, windows)
    actual_commitments = personal_local_prepared_input_commitments(identity, windows)
    expected_commitments = (
        prev.prepared_input_sha256,
        prev.ordered_coverage_sha256,
        prev.temporal_binding_sha256,
    )
    if actual_commitments != expected_commitments:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_COMMITMENT_MISMATCH")
    return identity, windows


def _acquire_controlled_workflow_runtime(
    req: _WorkflowRunRequest,
    gate: PersonalLocalConstructionGate,
) -> Any:
    from .eg2_model_loader import load_controlled_local_eg2_runtime, verify_eg2_model_bundle
    from .local_semantic import CheckedSyntheticEG2Runtime

    prev = req.consent_ctx.preview
    tech = prev.technical_commitments
    modality = tech["modality_profile"]
    if req.synthetic_test_runtime is not None:
        if type(req.synthetic_test_runtime) is not CheckedSyntheticEG2Runtime:
            raise PersonalLocalContractError("PERSONAL_LOCAL_TEST_RUNTIME_INVALID")
        gate.claim_constructor()
        runtime = req.synthetic_test_runtime
    else:
        verified_bundle = verify_eg2_model_bundle(prev.model_root)
        _, runtime = load_controlled_local_eg2_runtime(
            model_root=prev.model_root,
            model_revision=tech["model"]["revision"],
            weights_sha256=tech["model"]["weights_sha256"],
            processor_digest=tech["processor"]["artifact_inventory_sha256"],
            verified_model_bundle=verified_bundle,
            artifact_inventory_sha256=tech["model"]["artifact_inventory_sha256"],
            representation_version="direct-modality-v2",
            direct_modality_identity=req.direct_modality_identity,
            expected_profile_fingerprints=(modality["point_fingerprint"], modality["video_fingerprint"]),
            personal_local_gate=gate,
            personal_local_application_identity=tech["application"]["identity"],
            personal_local_application_version=tech["application"]["version"],
            personal_local_application_implementation_sha256=tech["application"]["implementation_sha256"],
            processor_observations_out=[],
            model_entry_observations_out=[],
        )
    if req.synthetic_test_runtime is None and type(runtime.profile).__name__ != "RealEG2Profile":
        raise PersonalLocalContractError("PERSONAL_LOCAL_CONTROLLED_RUNTIME_MISMATCH")
    if runtime.profile.profile_fingerprint != modality["video_fingerprint"]:
        raise PersonalLocalContractError("PERSONAL_LOCAL_CONTROLLED_RUNTIME_MISMATCH")
    return runtime


def _require_workflow_within_wall_clock(
    accounting: PersonalLocalExecutionAccounting,
    max_wall_clock_seconds: float,
) -> None:
    if time.monotonic() - accounting.started_monotonic > max_wall_clock_seconds:
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_DEADLINE_EXCEEDED")


def _encode_single_workflow_window(
    runtime: Any,
    window: Any,
    accounting: PersonalLocalExecutionAccounting,
    preview: PersonalLocalWorkloadPreview,
) -> Any:
    _require_workflow_within_wall_clock(accounting, preview.max_wall_clock_seconds)
    accounting.reserve_build_encoding(budget=preview.encoding_budget)
    _require_workflow_within_wall_clock(accounting, preview.max_wall_clock_seconds)
    batch = runtime.encode_video_windows((window,))
    _require_workflow_within_wall_clock(accounting, preview.max_wall_clock_seconds)
    if len(batch.receipts) != 1 or batch.vectors.shape[0] != 1:
        raise PersonalLocalContractError("PERSONAL_LOCAL_BUILD_ENCODING_RESULT_INVALID")
    accounting.build_success()
    return batch


def _encode_and_finalize_workflow_revision(
    req: _WorkflowRunRequest,
    identity: Any,
    windows: Any,
    runtime_and_accounting: tuple[Any, PersonalLocalExecutionAccounting, _WorkflowMutableProgress],
) -> tuple[Path, Any]:
    from persistent_local_index.video_persistence import (
        append_video_window,
        begin_video_finalization,
        open_video_revision,
        resume_video_finalization,
        video_revision_paths,
    )

    runtime, accounting, progress = runtime_and_accounting
    ctx = req.consent_ctx
    root = _attempt_directory(ctx.startup, req.attempt_id)
    paths = video_revision_paths(root, identity.video_generation_id, identity.video_revision_id)
    total = len(windows)
    with open_video_revision(paths, identity, create=True) as store:
        for window_index, window in enumerate(windows, 1):
            batch = _encode_single_workflow_window(runtime, window, accounting, ctx.preview)
            expected = next(
                item for item in identity.expected_coverage
                if item["window_fingerprint"] == batch.receipts[0].window_fingerprint
            )
            append_video_window(
                store, window, batch.receipts[0], expected["occurrence_bindings"], batch.vectors[0],
            )
            progress.persisted_window_count += 1
            _emit_workflow_event(req, "WINDOW_COMPLETED", window_index, total)
        begin_video_finalization(store)
    resume_video_finalization(paths, identity)
    return root, paths


def _verify_public_result_projection(
    req: _WorkflowRunRequest,
    session: PersonalLocalSession,
    progress: _WorkflowMutableProgress,
    result: Any,
) -> None:
    reservation_sha256 = session._construction_gate._reservation.sha256
    from .video_serving import project_personal_local_video_window_search_result

    try:
        projected_result = project_personal_local_video_window_search_result(result)
        json.dumps(projected_result, allow_nan=False, sort_keys=True, separators=(",", ":"))
    except Exception:
        execution = session._accounting.completion_snapshot(
            persisted_window_count=session._verified_output.persisted_window_count,
        )
        publish_personal_local_failure_evidence(
            startup=req.consent_ctx.startup,
            attempt_id=req.attempt_id,
            failure_phase="PUBLIC_RESULT_PROJECTION",
            failure_code="PUBLIC_RESULT_PROJECTION_REJECTED",
            execution_accounting=execution,
            expected_startup_sha256=req.consent_ctx.expected_startup_sha256,
            expected_attempt_sha256=reservation_sha256,
        )
        progress.failure_evidence_published = True
        raise


def _build_sampled_completion_receipt(
    req: _WorkflowRunRequest,
    session: PersonalLocalSession,
    attempt_root: Path,
) -> PersonalLocalCompletionReceipt:
    import uuid
    from .eg2_model_loader import sample_local_mps_resources

    observed = session._verified_output
    resource_sample = sample_local_mps_resources(session._accounting.started_monotonic, attempt_root)
    session._require_before_deadline()
    execution = session.execution_accounting(persisted_window_count=observed.persisted_window_count)
    prev = req.consent_ctx.preview
    completion_record = {
        "schema_id": PersonalLocalCompletionReceipt.SCHEMA_ID,
        "completion_id": str(uuid.uuid4()),
        "consent_sha256": req.consent_ctx.consent.sha256,
        "attempt_id": req.attempt_id,
        "terminal_disposition": "SUCCEEDED",
        "source_identity": prev.source_identity,
        "source_revision_id": prev.source_revision_id,
        "source_sha256": prev.source_sha256,
        "workload_manifest_sha256": prev.workload_manifest_sha256,
        "artifact_inventory_sha256": observed.artifact_inventory_sha256,
        "encoded_input_count": execution["build_encoding_successes"] + execution["query_encoding_successes"],
        "temporal_binding_sha256": prev.temporal_binding_sha256,
        "technical_commitments": prev.technical_commitments,
        "resource_observations": {
            "rss_bytes": resource_sample.peak_rss_bytes,
            "mps_driver_bytes": resource_sample.mps_driver_bytes,
            "temp_bytes": resource_sample.temp_bytes,
            "classification": "SAMPLED",
        },
        "execution_accounting": dict(execution),
    }
    completion_raw = canonical_bytes(completion_record)
    return PersonalLocalCompletionReceipt.from_canonical_bytes(
        completion_raw, expected_sha256=hashlib.sha256(completion_raw).hexdigest(),
    )


def _publish_and_verify_workflow_success(
    req: _WorkflowRunRequest,
    session: PersonalLocalSession,
    completion: PersonalLocalCompletionReceipt,
    artifacts: tuple[Any, Any, Any, str],
) -> None:
    paths, identity, windows, reservation_sha256 = artifacts
    ctx = req.consent_ctx
    publish_personal_local_completion(
        startup=ctx.startup,
        preview=ctx.preview,
        consent=ctx.consent,
        attempt_id=req.attempt_id,
        completion=completion,
        observed_output=session._verified_output,
        paths=paths,
        independently_pinned_identity=identity,
        prepared_windows=windows,
        execution_session=session,
        query_evidence=session._query_evidence,
        finished_at=_utc_now_iso_z(),
        expected_startup_sha256=ctx.expected_startup_sha256,
        expected_preview_sha256=ctx.expected_preview_sha256,
        expected_consent_sha256=ctx.expected_consent_sha256,
        expected_attempt_sha256=reservation_sha256,
    )
    final_state = get_personal_local_attempt_state(
        startup=ctx.startup,
        attempt_id=req.attempt_id,
        expected_startup_sha256=ctx.expected_startup_sha256,
        expected_attempt_sha256=reservation_sha256,
    )
    if final_state != "SUCCEEDED":
        raise PersonalLocalContractError("PERSONAL_LOCAL_SUCCESS_TERMINAL_READBACK_FAILED")


def _record_workflow_abort_best_effort(
    req: _WorkflowRunRequest,
    abort_info: tuple[str, str],
    accounting: PersonalLocalExecutionAccounting,
    progress: _WorkflowMutableProgress,
) -> None:
    reservation_sha256, disposition = abort_info
    ctx = req.consent_ctx
    try:
        state = get_personal_local_attempt_state(
            startup=ctx.startup,
            attempt_id=req.attempt_id,
            expected_startup_sha256=ctx.expected_startup_sha256,
            expected_attempt_sha256=reservation_sha256,
        )
        if state != "RESERVED":
            return
        if not progress.failure_evidence_published:
            snapshot = accounting.completion_snapshot(
                persisted_window_count=progress.persisted_window_count,
            )
            publish_personal_local_failure_evidence(
                startup=ctx.startup,
                attempt_id=req.attempt_id,
                failure_phase="PRODUCER",
                failure_code=disposition,
                execution_accounting=snapshot,
                expected_startup_sha256=ctx.expected_startup_sha256,
                expected_attempt_sha256=reservation_sha256,
            )
        finish_personal_local_attempt(
            startup=ctx.startup,
            attempt_id=req.attempt_id,
            disposition=disposition,
            finished_at=_utc_now_iso_z(),
            expected_startup_sha256=ctx.expected_startup_sha256,
            expected_attempt_sha256=reservation_sha256,
        )
    except Exception:
        pass


def _execute_reserved_workflow(
    req: _WorkflowRunRequest,
    gate_and_reservation: tuple[PersonalLocalConstructionGate, PersonalLocalAttemptRecord],
    accounting: PersonalLocalExecutionAccounting,
    progress: _WorkflowMutableProgress,
) -> tuple[object, PersonalLocalCompletionReceipt]:
    gate, reservation = gate_and_reservation
    _emit_workflow_event(req, "STARTED")
    identity, windows = _prepare_verified_workflow_identity_and_windows(req)
    runtime = _acquire_controlled_workflow_runtime(req, gate)
    root, paths = _encode_and_finalize_workflow_revision(
        req, identity, windows, (runtime, accounting, progress),
    )
    ctx = req.consent_ctx
    session = open_personal_local_video_session(
        paths=paths,
        independently_pinned_identity=identity,
        prepared_windows=windows,
        startup=ctx.startup,
        preview=ctx.preview,
        consent=ctx.consent,
        attempt_id=req.attempt_id,
        runtime=runtime,
        accounting=accounting,
        construction_gate=gate,
        expected_startup_sha256=ctx.expected_startup_sha256,
        expected_preview_sha256=ctx.expected_preview_sha256,
        expected_consent_sha256=ctx.expected_consent_sha256,
        expected_attempt_sha256=reservation.sha256,
    )
    result, _ = session.query()
    _verify_public_result_projection(req, session, progress, result)
    completion = _build_sampled_completion_receipt(req, session, root)
    _publish_and_verify_workflow_success(
        req, session, completion, (paths, identity, windows, reservation.sha256),
    )
    _emit_workflow_event(req, "SUCCEEDED", len(windows), len(windows))
    return result, completion


def run_personal_local_video_workflow(
    *,
    workload: object,
    artifact_root: Path,
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    created_at: str,
    direct_modality_identity: object,
    expected_workload_sha256: str,
    expected_pts_timebase_evidence_sha256: str,
    expected_startup_sha256: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
    on_event: object = None,
    _synthetic_test_runtime: object = None,
) -> tuple[object, PersonalLocalCompletionReceipt]:
    """Run one consented local BUILD, persist, reopen, query and publish workflow.

    Ordinary execution uses the controlled EG2 loader. A type-checked
    ``CheckedSyntheticEG2Runtime`` may substitute only in generated tests and
    still consumes the one-constructor gate. Callers provide pinned records
    and verified prepared-input provenance, never a model factory.
    """
    req = _WorkflowRunRequest(
        consent_ctx=_PinnedConsentContext(
            startup=startup,
            preview=preview,
            consent=consent,
            expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256,
            expected_consent_sha256=expected_consent_sha256,
        ),
        workload=workload,
        artifact_root=artifact_root,
        attempt_id=attempt_id,
        created_at=created_at,
        direct_modality_identity=direct_modality_identity,
        expected_workload_sha256=expected_workload_sha256,
        expected_pts_timebase_evidence_sha256=expected_pts_timebase_evidence_sha256,
        on_event=on_event,
        synthetic_test_runtime=_synthetic_test_runtime,
    )
    _validate_workflow_preconditions(req)
    accounting = PersonalLocalExecutionAccounting()
    progress = _WorkflowMutableProgress()
    gate, reservation = open_personal_local_construction_gate(
        startup=startup,
        preview=preview,
        consent=consent,
        attempt_id=attempt_id,
        created_at=created_at,
        expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256,
        accounting=accounting,
    )
    try:
        return _execute_reserved_workflow(req, (gate, reservation), accounting, progress)
    except BaseException as exc:
        disposition = "INTERRUPTED" if isinstance(exc, KeyboardInterrupt) else "FAILED"
        _emit_workflow_event(req, disposition)
        _record_workflow_abort_best_effort(req, (reservation.sha256, disposition), accounting, progress)
        raise


_PLAYBACK_COORD_KEYS = (
    "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
)


def _extract_single_occurrence_binding(projected_hit: dict[str, Any]) -> dict[str, Any]:
    bindings = projected_hit.get("occurrence_bindings")
    if type(bindings) is not list or len(bindings) != 1:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PLAYBACK_SOURCE_BINDING_INVALID")
    if type(bindings[0]) is not dict:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PLAYBACK_SOURCE_BINDING_INVALID")
    return bindings[0]


def _are_valid_i64_playback_coords(coords: Mapping[str, Any]) -> bool:
    if any(type(value) is not int for value in coords.values()):
        return False
    if not (0 <= coords["stream_index"] <= _I64_MAX):
        return False
    if not (_I64_MIN <= coords["start_pts"] <= _I64_MAX):
        return False
    if not (_I64_MIN <= coords["end_pts_exclusive"] <= _I64_MAX):
        return False
    if coords["end_pts_exclusive"] <= coords["start_pts"]:
        return False
    return 1 <= coords["timebase_num"] <= _I64_MAX and 1 <= coords["timebase_den"] <= _I64_MAX


def _is_valid_playback_source_identity(
    source: Mapping[str, Any],
    binding: Mapping[str, Any],
) -> bool:
    if not all(_is_nonempty_str(source[key]) for key in source):
        return False
    return binding.get("source_sha256") == source["source_sha256"]


def _player_mapping_matches_base_identity(
    player_mapping: object,
    expected_identity_and_coords: dict[str, object],
) -> bool:
    expected_fields = set(expected_identity_and_coords) | {
        "player_seek_start_seconds", "player_seek_end_seconds",
    }
    if type(player_mapping) is not dict or set(player_mapping) != expected_fields:
        return False
    return all(player_mapping[k] == v for k, v in expected_identity_and_coords.items())


def _try_extract_verified_player_seek_bounds(
    player_mapping: object,
    expected_identity_and_coords: dict[str, object],
) -> tuple[float, float] | None:
    if not _player_mapping_matches_base_identity(player_mapping, expected_identity_and_coords):
        return None
    assert isinstance(player_mapping, dict)
    start = player_mapping["player_seek_start_seconds"]
    end = player_mapping["player_seek_end_seconds"]
    if not _is_finite_strict_number(start) or not _is_finite_strict_number(end):
        return None
    assert isinstance(start, (int, float)) and isinstance(end, (int, float))
    return (float(start), float(end)) if 0 <= start < end else None


def build_personal_local_playback_link(
    projected_hit: object,
    *,
    player_mapping: object = None,
) -> dict[str, object]:
    """Preserve source-native coordinates; accept player seek coordinates only from exact mapping."""
    if type(projected_hit) is not dict or projected_hit.get("representation_kind") != "VIDEO_WINDOW":
        raise PersonalLocalContractError("PERSONAL_LOCAL_PLAYBACK_HIT_INVALID")
    binding = _extract_single_occurrence_binding(projected_hit)
    source: dict[str, object] = {
        "source_identity": binding.get("occurrence_id"),
        "source_revision_id": binding.get("source_revision_id"),
        "source_sha256": projected_hit.get("source_sha256"),
    }
    coords: dict[str, object] = {key: projected_hit.get(key) for key in _PLAYBACK_COORD_KEYS}
    if not _are_valid_i64_playback_coords(coords) or not _is_valid_playback_source_identity(source, binding):
        raise PersonalLocalContractError("PERSONAL_LOCAL_PLAYBACK_TEMPORAL_IDENTITY_INVALID")
    base_identity = {**source, **coords}
    link: dict[str, object] = {
        **base_identity,
        "seek_available": False,
        "player_seek_start_seconds": None,
        "player_seek_end_seconds": None,
    }
    seek_bounds = _try_extract_verified_player_seek_bounds(player_mapping, base_identity)
    if seek_bounds is not None:
        link.update({
            "seek_available": True,
            "player_seek_start_seconds": seek_bounds[0],
            "player_seek_end_seconds": seek_bounds[1],
        })
    return link
