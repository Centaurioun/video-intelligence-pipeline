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
from pathlib import PurePath
from pathlib import Path
from types import MappingProxyType
from typing import Any, ClassVar, Mapping

from gate0.canonical_json import canonical_bytes


_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_ATTEMPT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
_TECHNICAL_KEYS = {
    "model": {"identity", "revision", "weights_sha256", "artifact_inventory_sha256"},
    "processor": {"identity", "revision", "artifact_inventory_sha256"},
    "runtime": {"identity", "version", "runtime_lock_sha256", "implementation_sha256", "package_set_sha256"},
    "application": {"identity", "version", "implementation_sha256"},
    "modality_profile": {"identity", "point_fingerprint", "video_fingerprint"},
}
_RESOURCE_KEYS = {"max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
                  "max_encoded_inputs", "max_constructors"}
_RETENTION_KEYS = {"retain_source_media", "retain_prepared_inputs", "retain_vectors",
                   "retain_debug_artifacts", "expires_after_days"}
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
        if type(raw) is not bytes or len(raw) > 1_048_576:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CANONICAL_BYTES_INVALID")
        if type(expected_sha256) is not str or _SHA256.fullmatch(expected_sha256) is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_EXTERNAL_DIGEST_INVALID")
        if hashlib.sha256(raw).hexdigest() != expected_sha256:
            raise PersonalLocalContractError("PERSONAL_LOCAL_EXTERNAL_DIGEST_MISMATCH")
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


def _validate_technical_commitments(value: Any) -> None:
    if type(value) is not dict or set(value) != set(_TECHNICAL_KEYS):
        raise PersonalLocalContractError("PERSONAL_LOCAL_TECHNICAL_COMMITMENTS_FIELD_SET_INVALID")
    digest_fields = {
        "model": {"weights_sha256", "artifact_inventory_sha256"},
        "processor": {"artifact_inventory_sha256"},
        "runtime": {"runtime_lock_sha256", "implementation_sha256", "package_set_sha256"},
        "application": {"implementation_sha256"},
        "modality_profile": {"point_fingerprint", "video_fingerprint"},
    }
    for section, keys in _TECHNICAL_KEYS.items():
        record = value[section]
        if type(record) is not dict or set(record) != keys:
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_TECHNICAL_{section.upper()}_FIELD_SET_INVALID")
        for key, item in record.items():
            if key in digest_fields[section]:
                valid = type(item) is str and _SHA256.fullmatch(item) is not None
            else:
                valid = type(item) is str and bool(item)
            if not valid:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_TECHNICAL_{section.upper()}_VALUE_INVALID")


def _validate_resource_ceilings(value: Any) -> None:
    if type(value) is not dict or set(value) != _RESOURCE_KEYS:
        raise PersonalLocalContractError("PERSONAL_LOCAL_RESOURCE_CEILINGS_FIELD_SET_INVALID")
    for key, item in value.items():
        if type(item) is not int or item <= 0:
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_RESOURCE_CEILING_{key.upper()}_INVALID")


def _validate_retention_policy(value: Any) -> None:
    if type(value) is not dict or set(value) != _RETENTION_KEYS:
        raise PersonalLocalContractError("PERSONAL_LOCAL_RETENTION_POLICY_FIELD_SET_INVALID")
    for key in _RETENTION_KEYS - {"expires_after_days"}:
        if type(value[key]) is not bool:
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_RETENTION_{key.upper()}_INVALID")
    if type(value["expires_after_days"]) is not int or value["expires_after_days"] <= 0:
        raise PersonalLocalContractError("PERSONAL_LOCAL_RETENTION_EXPIRY_INVALID")


class PersonalLocalWorkloadPreview(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.preview.v1"
    FIELDS = frozenset({
        "schema_id", "preview_id", "source_identity", "source_revision_id", "source_sha256",
        "workload_manifest_sha256", "prepared_input_sha256", "ordered_coverage_sha256",
        "temporal_binding_sha256", "application_identity", "model_identity", "processor_identity", "runtime_identity",
        "operations", "model_root", "output_root", "attempt_namespace", "query", "top_k", "constructor_budget", "encoding_budget",
        "max_wall_clock_seconds", "technical_commitments", "resource_ceilings", "retention_policy",
    })
    HASH_FIELDS = frozenset({"source_sha256", "workload_manifest_sha256", "prepared_input_sha256",
                             "ordered_coverage_sha256", "temporal_binding_sha256"})

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        string_fields = cls.FIELDS - {"operations", "top_k", "constructor_budget", "encoding_budget",
                                      "max_wall_clock_seconds", "technical_commitments", "resource_ceilings",
                                      "retention_policy"}
        if any(type(d[key]) is not str or not d[key] for key in string_fields):
            raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_STRING")
        if any(_SHA256.fullmatch(d[key]) is None for key in cls.HASH_FIELDS):
            raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_DIGEST")
        if type(d["operations"]) is not list or d["operations"] != ["build", "query"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_OPERATIONS")
        for key in ("top_k", "constructor_budget", "encoding_budget"):
            if type(d[key]) is not int or d[key] <= 0:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_TYPE_PREVIEW_{key.upper()}")
        wall = d["max_wall_clock_seconds"]
        if type(wall) not in (int, float) or type(wall) is bool or not math.isfinite(wall) or wall <= 0:
            raise PersonalLocalContractError("PERSONAL_LOCAL_TYPE_PREVIEW_WALL_CLOCK")
        for path_key in ("model_root", "output_root"):
            root = PurePath(d[path_key])
            if not root.is_absolute() or ".." in root.parts or "\x00" in d[path_key]:
                raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_PATH_INVALID")
        if _ATTEMPT_ID.fullmatch(d["attempt_namespace"]) is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_ATTEMPT_NAMESPACE_INVALID")
        _validate_technical_commitments(d["technical_commitments"])
        _validate_resource_ceilings(d["resource_ceilings"])
        _validate_retention_policy(d["retention_policy"])
        if d["application_identity"] != d["technical_commitments"]["application"]["identity"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_APPLICATION_IDENTITY_MISMATCH")
        for public_key, nested in (("model_identity", "model"), ("processor_identity", "processor"),
                                   ("runtime_identity", "runtime")):
            if d[public_key] != d["technical_commitments"][nested]["identity"]:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_PREVIEW_{public_key.upper()}_MISMATCH")
        if d["constructor_budget"] != 1 or d["resource_ceilings"]["max_constructors"] != 1:
            raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_CONSTRUCTOR_BUDGET_MISMATCH")
        if d["encoding_budget"] != d["resource_ceilings"]["max_encoded_inputs"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_ENCODING_BUDGET_MISMATCH")


class PersonalLocalStartupConfig(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.startup.v1"
    FIELDS = frozenset({"schema_id", "workload_manifest_sha256", "application_identity",
                        "runtime_identity", "technical_commitments", "model_root", "output_root", "attempt_namespace",
                        "max_wall_clock_seconds", "resource_ceilings", "retention_policy"})

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        if type(d["workload_manifest_sha256"]) is not str or _SHA256.fullmatch(d["workload_manifest_sha256"]) is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_DIGEST_INVALID")
        for key in ("application_identity", "runtime_identity", "model_root", "output_root", "attempt_namespace"):
            if type(d[key]) is not str or not d[key]:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_STARTUP_{key.upper()}_INVALID")
        if _ATTEMPT_ID.fullmatch(d["attempt_namespace"]) is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_ATTEMPT_NAMESPACE_INVALID")
        for path_key in ("model_root", "output_root"):
            root = PurePath(d[path_key])
            if not root.is_absolute() or ".." in root.parts or "\x00" in d[path_key]:
                raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_PATH_INVALID")
        if type(d["max_wall_clock_seconds"]) not in (int, float) or type(d["max_wall_clock_seconds"]) is bool:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_WALL_CLOCK_INVALID")
        if not math.isfinite(d["max_wall_clock_seconds"]) or d["max_wall_clock_seconds"] <= 0:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_WALL_CLOCK_INVALID")
        _validate_technical_commitments(d["technical_commitments"])
        _validate_resource_ceilings(d["resource_ceilings"])
        _validate_retention_policy(d["retention_policy"])
        if d["application_identity"] != d["technical_commitments"]["application"]["identity"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_APPLICATION_IDENTITY_MISMATCH")
        if d["runtime_identity"] != d["technical_commitments"]["runtime"]["identity"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_RUNTIME_IDENTITY_MISMATCH")


class PersonalLocalConsentRecord(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.consent.v1"
    FIELDS = frozenset({"schema_id", "consent_id", "preview_sha256", "accepted_at",
                        "active_session_id", "accepted"})
    DELEGATED_SCHEMA_ID = "vip.personal-local.delegated-authorization.v1"
    DELEGATED_FIELDS = frozenset({"schema_id", "authorization_id", "authorization_mode",
                                  "authorization_reference", "preview_sha256", "attempt_id",
                                  "authorized_at"})

    @classmethod
    def _fields_for_schema(cls, schema_id: object) -> frozenset[str] | None:
        if schema_id == cls.DELEGATED_SCHEMA_ID:
            return cls.DELEGATED_FIELDS
        return super()._fields_for_schema(schema_id)

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        if d["schema_id"] == cls.DELEGATED_SCHEMA_ID:
            if (type(d["authorization_id"]) is not str or not d["authorization_id"]
                    or d["authorization_mode"] != "DELEGATED_OWNER_AUTHORIZED"
                    or type(d["authorization_reference"]) is not str
                    or not d["authorization_reference"].strip()
                    or d["authorization_reference"] != d["authorization_reference"].strip()
                    or len(d["authorization_reference"]) > 256
                    or type(d["attempt_id"]) is not str
                    or _ATTEMPT_ID.fullmatch(d["attempt_id"]) is None):
                raise PersonalLocalContractError("PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_INVALID")
            timestamp_field = "authorized_at"
        else:
            for key in ("consent_id", "accepted_at", "active_session_id"):
                if type(d[key]) is not str or not d[key]:
                    raise PersonalLocalContractError(f"PERSONAL_LOCAL_CONSENT_{key.upper()}_INVALID")
            if d["accepted"] is not True:
                raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_NOT_ACCEPTED")
            timestamp_field = "accepted_at"
        if type(d["preview_sha256"]) is not str or _SHA256.fullmatch(d["preview_sha256"]) is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_PREVIEW_DIGEST_INVALID")
        try:
            accepted_at = datetime.fromisoformat(d[timestamp_field].replace("Z", "+00:00"))
        except (AttributeError, ValueError) as exc:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_TIME_INVALID") from exc
        if accepted_at.tzinfo is None or accepted_at.utcoffset() is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_TIME_INVALID")

    @classmethod
    def create_delegated(
        cls, *, authorization_id: str, authorization_reference: str, preview_sha256: str,
        attempt_id: str, authorized_at: str,
    ) -> "PersonalLocalConsentRecord":
        payload = {
            "schema_id": cls.DELEGATED_SCHEMA_ID, "authorization_id": authorization_id,
            "authorization_mode": "DELEGATED_OWNER_AUTHORIZED",
            "authorization_reference": authorization_reference,
            "preview_sha256": preview_sha256, "attempt_id": attempt_id,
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
        if (self.schema_id == self.DELEGATED_SCHEMA_ID
                and self.attempt_id != attempt_id):
            raise PersonalLocalContractError("PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_ATTEMPT_MISMATCH")


class PersonalLocalBatchGrant(_PinnedRecord):
    """One immutable batch approval from which bounded existing consents derive."""

    SCHEMA_ID = "vip.personal-local.batch-grant.v1"
    FIELDS = frozenset({"schema_id", "grant_id", "proposal_sha256", "profile_sha256",
                        "limits_sha256", "accepted_at", "active_session_id", "accepted",
                        "members"})

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        for key in ("grant_id", "active_session_id", "accepted_at"):
            if type(d[key]) is not str or not d[key].strip():
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_BATCH_{key.upper()}_INVALID")
        for key in ("proposal_sha256", "profile_sha256", "limits_sha256"):
            if type(d[key]) is not str or _SHA256.fullmatch(d[key]) is None:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_BATCH_{key.upper()}_INVALID")
        if d["accepted"] is not True:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BATCH_NOT_ACCEPTED")
        try:
            accepted_at = datetime.fromisoformat(d["accepted_at"].replace("Z", "+00:00"))
        except ValueError as exc:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BATCH_TIME_INVALID") from exc
        if accepted_at.tzinfo is None or accepted_at.utcoffset() is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BATCH_TIME_INVALID")
        members = d["members"]
        fields = {"source_identity", "source_revision_id", "source_sha256", "preview_sha256", "attempt_ids"}
        if type(members) is not list or not members:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BATCH_MEMBERS_INVALID")
        source_ids: set[str] = set()
        attempts: set[str] = set()
        for member in members:
            if (type(member) is not dict or set(member) != fields
                    or any(type(member[key]) is not str or not member[key]
                           for key in ("source_identity", "source_revision_id"))
                    or any(type(member[key]) is not str or _SHA256.fullmatch(member[key]) is None
                           for key in ("source_sha256", "preview_sha256"))
                    or type(member["attempt_ids"]) is not list or not member["attempt_ids"]
                    or any(type(attempt_id) is not str or _ATTEMPT_ID.fullmatch(attempt_id) is None
                           for attempt_id in member["attempt_ids"])
                    or len(member["attempt_ids"]) != len(set(member["attempt_ids"]))
                    or member["source_identity"] in source_ids
                    or any(attempt_id in attempts for attempt_id in member["attempt_ids"])):
                raise PersonalLocalContractError("PERSONAL_LOCAL_BATCH_MEMBER_INVALID")
            source_ids.add(member["source_identity"])
            attempts.update(member["attempt_ids"])

    def derive_member_consent(
        self, *, preview: PersonalLocalWorkloadPreview, attempt_id: str, authorized_at: str,
    ) -> "PersonalLocalConsentRecord":
        self.validate_independently(expected_sha256=self.sha256)
        match = next((m for m in self.members
                      if m["source_identity"] == preview.source_identity
                      and m["source_revision_id"] == preview.source_revision_id
                      and m["source_sha256"] == preview.source_sha256
                      and m["preview_sha256"] == preview.sha256
                      and attempt_id in m["attempt_ids"]), None)
        if match is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BATCH_MEMBER_NOT_AUTHORIZED")
        reference = f"personal-local-batch-sha256:{self.sha256}"
        consent = PersonalLocalConsentRecord.create_delegated(
            authorization_id=f"{self.grant_id}:{attempt_id}",
            authorization_reference=reference, preview_sha256=preview.sha256,
            attempt_id=attempt_id, authorized_at=authorized_at,
        )
        consent.validate_independently(expected_sha256=consent.sha256)
        consent.require_preview(preview)
        consent.require_attempt(attempt_id)
        return consent


class PersonalLocalAttemptRecord(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.attempt.v1"
    FIELDS = frozenset({"schema_id", "attempt_id", "preview_sha256", "consent_sha256", "output_namespace",
                        "state", "created_at"})

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        for key in ("attempt_id", "output_namespace", "created_at"):
            if type(d[key]) is not str or not d[key]:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_ATTEMPT_{key.upper()}_INVALID")
        for key in ("preview_sha256", "consent_sha256"):
            if type(d[key]) is not str or _SHA256.fullmatch(d[key]) is None:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_ATTEMPT_{key.upper()}_INVALID")
        if type(d["state"]) is not str or d["state"] not in ("RESERVED", "SUCCEEDED", "FAILED", "INTERRUPTED"):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_STATE_INVALID")


class PersonalLocalCompletionReceipt(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.completion.v1"
    FIELDS = frozenset({"schema_id", "completion_id", "consent_sha256", "attempt_id",
                        "terminal_disposition", "source_identity", "source_revision_id", "source_sha256",
                        "workload_manifest_sha256", "artifact_inventory_sha256", "encoded_input_count",
                        "temporal_binding_sha256", "technical_commitments", "resource_observations",
                        "execution_accounting"})

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        for key in ("completion_id", "attempt_id", "source_identity", "source_revision_id"):
            if type(d[key]) is not str or not d[key]:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_COMPLETION_{key.upper()}_INVALID")
        for key in ("consent_sha256", "source_sha256", "workload_manifest_sha256",
                    "artifact_inventory_sha256", "temporal_binding_sha256"):
            if type(d[key]) is not str or _SHA256.fullmatch(d[key]) is None:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_COMPLETION_{key.upper()}_INVALID")
        if d["terminal_disposition"] != "SUCCEEDED":
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_NOT_SUCCESSFUL")
        if type(d["encoded_input_count"]) is not int or d["encoded_input_count"] < 0:
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_ENCODING_COUNT_INVALID")
        accounting = d["execution_accounting"]
        fields = {"physical_constructor_entries", "build_encoding_attempts", "build_encoding_successes",
                  "query_encoding_attempts", "query_encoding_successes", "persisted_window_count",
                  "elapsed_wall_clock_ms"}
        if (type(accounting) is not dict or set(accounting) != fields
                or any(type(accounting[key]) is not int or accounting[key] < 0 for key in fields)
                or accounting["physical_constructor_entries"] != 1
                or accounting["build_encoding_successes"] > accounting["build_encoding_attempts"]
                or accounting["query_encoding_attempts"] != 1
                or accounting["query_encoding_successes"] != 1
                or accounting["build_encoding_successes"] != accounting["persisted_window_count"]
                or d["encoded_input_count"] != accounting["build_encoding_successes"] + accounting["query_encoding_successes"]):
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_EXECUTION_ACCOUNTING_INVALID")
        _validate_technical_commitments(d["technical_commitments"])
        observations = d["resource_observations"]
        if type(observations) is not dict or set(observations) != {"rss_bytes", "mps_driver_bytes", "temp_bytes", "classification"}:
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_RESOURCE_OBSERVATIONS_FIELD_SET_INVALID")
        if observations["classification"] not in ("SAMPLED", "UNAVAILABLE"):
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_RESOURCE_CLASSIFICATION_INVALID")
        for key in ("rss_bytes", "mps_driver_bytes", "temp_bytes"):
            value = observations[key]
            if value is not None and (type(value) is not int or value < 0):
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_COMPLETION_RESOURCE_{key.upper()}_INVALID")
        if observations["classification"] == "UNAVAILABLE" and any(
            observations[key] is not None for key in ("rss_bytes", "mps_driver_bytes", "temp_bytes")
        ):
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_RESOURCE_CLASSIFICATION_MISMATCH")


def require_personal_local_startup_matches_preview(
    startup: PersonalLocalStartupConfig, preview: PersonalLocalWorkloadPreview,
    *, expected_startup_sha256: str | None = None, expected_preview_sha256: str | None = None,
) -> None:
    if type(startup) is not PersonalLocalStartupConfig or type(preview) is not PersonalLocalWorkloadPreview:
        raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_PREVIEW_TYPE_INVALID")
    startup_pin = expected_startup_sha256 or startup.sha256
    preview_pin = expected_preview_sha256 or preview.sha256
    startup.validate_independently(expected_sha256=startup_pin)
    preview.validate_independently(expected_sha256=preview_pin)
    expected = {
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "application_identity": preview.application_identity,
        "runtime_identity": preview.runtime_identity,
        "technical_commitments": preview.technical_commitments,
        "output_root": preview.output_root,
        "attempt_namespace": preview.attempt_namespace,
        "model_root": preview.model_root,
        "max_wall_clock_seconds": preview.max_wall_clock_seconds,
        "resource_ceilings": preview.resource_ceilings,
        "retention_policy": preview.retention_policy,
    }
    actual = {key: getattr(startup, key) for key in expected}
    if actual != expected:
        raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_PREVIEW_MISMATCH")


def _parse_timestamp(value: str, code: str) -> None:
    if type(value) is not str:
        raise PersonalLocalContractError(code)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise PersonalLocalContractError(code) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise PersonalLocalContractError(code)


def current_personal_local_application_implementation_sha256(
    repository_root: Path | None = None,
) -> str:
    """Digest the source modules that implement the consented Personal Local app."""
    root = repository_root or Path(__file__).resolve().parents[2]
    observed: dict[str, str] = {}
    try:
        for relative in _PERSONAL_LOCAL_IMPLEMENTATION_PATHS:
            path = root / relative
            if path.is_symlink() or not path.is_file():
                raise OSError("Personal Local implementation source is unavailable")
            observed[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_APPLICATION_IDENTITY_UNAVAILABLE") from exc
    return hashlib.sha256(canonical_bytes(observed)).hexdigest()


def verify_personal_local_technical_identity(
    *, technical_commitments: object, direct_modality_identity: object,
    application_identity: str, model_root: str | Path, repository_root: Path | None = None,
) -> None:
    """Independently verify the consented app, runtime, model, and processor pins.

    This composes only profile-neutral technical checks. It does not load model
    weights, resolve helpers, inspect Strict trust, or consume authority proofs.
    """
    import platform
    import sys

    from .local_semantic import DirectModalityEG2Identity
    from .ordinary_v2_build import (
        OrdinaryV2BuildDenied, _require_build_implementation_identities, _verify_build_model_inventory,
        _verify_current_build_runtime_identity,
    )

    if type(direct_modality_identity) is not DirectModalityEG2Identity or not isinstance(
        technical_commitments, Mapping,
    ):
        raise PersonalLocalContractError("PERSONAL_LOCAL_TECHNICAL_IDENTITY_INVALID")
    try:
        technical = technical_commitments
        app = technical["application"]
        model = technical["model"]
        processor = technical["processor"]
        runtime = technical["runtime"]
        if (application_identity != PERSONAL_LOCAL_APPLICATION_IDENTITY
                or app["identity"] != application_identity
                or app["version"] != PERSONAL_LOCAL_APPLICATION_VERSION
                or app["implementation_sha256"]
                   != current_personal_local_application_implementation_sha256(repository_root)):
            raise PersonalLocalContractError("PERSONAL_LOCAL_APPLICATION_IDENTITY_MISMATCH")
        root = repository_root or Path(__file__).resolve().parents[2]
        implementation_digests = {
            relative: hashlib.sha256((root / relative).read_bytes()).hexdigest()
            for relative in _PERSONAL_LOCAL_IMPLEMENTATION_PATHS
        }
        _require_build_implementation_identities(implementation_digests)
        loader_path = root / "src/vip_fvs/eg2_model_loader.py"
        if loader_path.is_symlink() or not loader_path.is_file():
            raise OSError("controlled loader implementation source is unavailable")
        loader_implementation_sha256 = hashlib.sha256(loader_path.read_bytes()).hexdigest()
        if (runtime["version"] != sys.version.split()[0]
                or runtime["identity"] != direct_modality_identity.runtime_identity
                or runtime["runtime_lock_sha256"] != direct_modality_identity.runtime_lock_sha256
                or runtime["package_set_sha256"] != direct_modality_identity.package_set_sha256
                or runtime["implementation_sha256"] != loader_implementation_sha256
                or model["identity"] != direct_modality_identity.representation_id
                or model["revision"] != direct_modality_identity.model_revision
                or model["weights_sha256"] != direct_modality_identity.weights_sha256
                or model["artifact_inventory_sha256"] != direct_modality_identity.model_inventory_sha256
                or processor["identity"] != direct_modality_identity.processor_identity
                or processor["artifact_inventory_sha256"] != direct_modality_identity.processor_digest):
            raise PersonalLocalContractError("PERSONAL_LOCAL_TECHNICAL_COMMITMENT_MISMATCH")
        record = {
            "lexical_interpreter": str(Path(sys.executable).absolute()),
            "environment_prefix": str(Path(sys.prefix).resolve()),
            "python_version": sys.version.split()[0],
            "platform": f"{platform.system().lower()}-{platform.machine().lower()}",
        }
        _verify_current_build_runtime_identity(record, direct_modality_identity, root)
        _verify_build_model_inventory(model_root, model["artifact_inventory_sha256"])
    except PersonalLocalContractError:
        raise
    except (KeyError, TypeError, ValueError, OSError, OrdinaryV2BuildDenied) as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_TECHNICAL_IDENTITY_MISMATCH") from exc


def _open_personal_local_directory(path: Path, *, create: bool) -> int:
    import errno
    import sys
    from ._sandbox_fs import open_directory_sandbox_fallback_darwin

    if not path.is_absolute() or ".." in path.parts:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID")
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)

    def _step_component(dir_fd: int, component: str) -> int:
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

    fd = -1
    try:
        try:
            fd = os.open(os.sep, flags)
            for part in path.parts[1:]:
                next_fd = _step_component(fd, part)
                os.close(fd)
                fd = next_fd
        except FileNotFoundError:
            raise
        except OSError as exc:
            if fd >= 0:
                os.close(fd)
                fd = -1
            if sys.platform == "darwin" and exc.errno in (errno.EPERM, errno.EACCES):
                try:
                    fd, remaining = open_directory_sandbox_fallback_darwin(
                        path.parts, flags=flags, allow_missing_suffix=create
                    )
                    for part in remaining:
                        next_fd = _step_component(fd, part)
                        os.close(fd)
                        fd = next_fd
                except FileNotFoundError:
                    raise
                except OSError as fb_exc:
                    raise PersonalLocalContractError(
                        "PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID"
                    ) from fb_exc
            else:
                raise PersonalLocalContractError(
                    "PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID"
                ) from exc
        if not stat.S_ISDIR(os.fstat(fd).st_mode):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID")
        opened, fd = fd, -1
        return opened
    finally:
        if fd >= 0:
            os.close(fd)


def _attempt_directory(startup: PersonalLocalStartupConfig, attempt_id: str) -> Path:
    if type(attempt_id) is not str or _ATTEMPT_ID.fullmatch(attempt_id) is None:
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
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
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


def _read_regular_file_at(directory_fd: int, name: str, *, max_bytes: int = 1_048_576) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(name, flags, dir_fd=directory_fd)
    except FileNotFoundError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_UNAVAILABLE") from exc
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_INVALID") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > max_bytes:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_INVALID")
        chunks = bytearray()
        while len(chunks) <= max_bytes:
            part = os.read(fd, min(65536, max_bytes + 1 - len(chunks)))
            if not part:
                break
            chunks.extend(part)
        final = os.fstat(fd)
        before = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        after = (final.st_dev, final.st_ino, final.st_size, final.st_mtime_ns, final.st_ctime_ns)
        if len(chunks) > max_bytes or before != after:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_UNSTABLE")
        return bytes(chunks)
    finally:
        os.close(fd)


def reserve_personal_local_attempt(
    *, startup: PersonalLocalStartupConfig, preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord, attempt_id: str, created_at: str,
    expected_startup_sha256: str, expected_preview_sha256: str, expected_consent_sha256: str,
) -> PersonalLocalAttemptRecord:
    """Durably reserve a single attempt before any constructor can be entered."""
    if type(startup) is not PersonalLocalStartupConfig or type(preview) is not PersonalLocalWorkloadPreview:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_INPUT_TYPE_INVALID")
    if type(consent) is not PersonalLocalConsentRecord:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_CONSENT_TYPE_INVALID")
    startup.validate_independently(expected_sha256=expected_startup_sha256)
    preview.validate_independently(expected_sha256=expected_preview_sha256)
    consent.validate_independently(expected_sha256=expected_consent_sha256)
    require_personal_local_startup_matches_preview(
        startup, preview, expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
    )
    consent.require_preview(preview)
    consent.require_attempt(attempt_id)
    _parse_timestamp(created_at, "PERSONAL_LOCAL_ATTEMPT_TIME_INVALID")
    directory = _attempt_directory(startup, attempt_id)
    namespace_fd = _open_personal_local_directory(directory.parent, create=True)
    try:
        try:
            os.mkdir("consumed-consents", mode=0o700, dir_fd=namespace_fd)
            os.fsync(namespace_fd)
        except FileExistsError:
            pass
        consent_dir_fd = os.open("consumed-consents", os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                                 | getattr(os, "O_NOFOLLOW", 0), dir_fd=namespace_fd)
        try:
            if consent.schema_id == PersonalLocalConsentRecord.DELEGATED_SCHEMA_ID:
                marker_payload = {
                    "schema_id": "vip.personal-local.delegated-authorization-use.v1",
                    "consent_sha256": expected_consent_sha256, "attempt_id": attempt_id,
                    "preview_sha256": expected_preview_sha256,
                    "authorization_mode": consent.authorization_mode,
                    "authorization_id": consent.authorization_id,
                    "authorization_reference": consent.authorization_reference,
                }
            else:
                marker_payload = {"schema_id": "vip.personal-local.consent-use.v1",
                                  "consent_sha256": expected_consent_sha256,
                                  "attempt_id": attempt_id, "preview_sha256": expected_preview_sha256}
            marker = canonical_bytes(marker_payload)
            _write_once_at(consent_dir_fd, expected_consent_sha256 + ".json", marker,
                           duplicate_code="PERSONAL_LOCAL_CONSENT_ALREADY_CONSUMED")
        finally:
            os.close(consent_dir_fd)
        try:
            os.mkdir(attempt_id, mode=0o700, dir_fd=namespace_fd)
        except FileExistsError as exc:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_ALREADY_RESERVED") from exc
        os.fsync(namespace_fd)
        attempt_fd = os.open(attempt_id, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                             | getattr(os, "O_NOFOLLOW", 0), dir_fd=namespace_fd)
    finally:
        os.close(namespace_fd)
    payload = {
        "schema_id": PersonalLocalAttemptRecord.SCHEMA_ID,
        "attempt_id": attempt_id,
        "preview_sha256": expected_preview_sha256,
        "consent_sha256": expected_consent_sha256,
        "output_namespace": f"{startup.attempt_namespace}/{attempt_id}",
        "state": "RESERVED",
        "created_at": created_at,
    }
    raw = canonical_bytes(payload)
    record = PersonalLocalAttemptRecord.from_canonical_bytes(raw, expected_sha256=hashlib.sha256(raw).hexdigest())
    try:
        _write_once_at(attempt_fd, "reservation.json", raw, duplicate_code="PERSONAL_LOCAL_ATTEMPT_ALREADY_RESERVED")
        lock_fd = os.open(".state.lock", os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                          0o600, dir_fd=attempt_fd)
        try:
            os.fsync(lock_fd)
            os.fsync(attempt_fd)
        finally:
            os.close(lock_fd)
    finally:
        os.close(attempt_fd)
    return record


def get_personal_local_attempt_state(
    *, startup: PersonalLocalStartupConfig, attempt_id: str, expected_startup_sha256: str,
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
        try:
            raw = _read_regular_file_at(directory_fd, "reservation.json")
        except PersonalLocalContractError as exc:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_NOT_RESERVED") from exc
        record = PersonalLocalAttemptRecord.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
        )
        if record.sha256 != expected_attempt_sha256 or record.attempt_id != attempt_id:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_IDENTITY_MISMATCH")
        try:
            terminal_raw = _read_regular_file_at(directory_fd, "terminal.json")
        except PersonalLocalContractError as exc:
            if "UNAVAILABLE" in str(exc):
                return "RESERVED"
            raise
        try:
            terminal = json.loads(terminal_raw.decode("utf-8"), object_pairs_hook=_object_without_duplicate_keys)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_INVALID") from exc
        fields = {"schema_id", "attempt_id", "disposition", "reservation_sha256", "finished_at"}
        disposition = terminal.get("disposition") if type(terminal) is dict else None
        if disposition == "SUCCEEDED":
            fields.add("completion_sha256")
        if (type(terminal) is not dict or set(terminal) != fields
                or canonical_bytes(terminal) != terminal_raw
                or terminal["schema_id"] != "vip.personal-local.attempt-terminal.v1"
                or terminal["attempt_id"] != attempt_id
                or terminal["reservation_sha256"] != expected_attempt_sha256
                or terminal["disposition"] not in ("FAILED", "INTERRUPTED", "SUCCEEDED")):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_INVALID")
        _parse_timestamp(terminal["finished_at"], "PERSONAL_LOCAL_ATTEMPT_TERMINAL_TIME_INVALID")
        if disposition == "SUCCEEDED":
            completion_raw = _read_regular_file_at(directory_fd, "completion.json")
            completion = PersonalLocalCompletionReceipt.from_canonical_bytes(
                completion_raw, expected_sha256=terminal["completion_sha256"],
            )
            if (completion.attempt_id != attempt_id
                    or completion.consent_sha256 != record.consent_sha256):
                raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_ATTEMPT_MISMATCH")
        return terminal["disposition"]
    finally:
        os.close(directory_fd)


def finish_personal_local_attempt(
    *, startup: PersonalLocalStartupConfig, attempt_id: str, disposition: str,
    finished_at: str, expected_startup_sha256: str, expected_attempt_sha256: str,
) -> None:
    if disposition not in ("FAILED", "INTERRUPTED"):
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_DISPOSITION_INVALID")
    _parse_timestamp(finished_at, "PERSONAL_LOCAL_ATTEMPT_TERMINAL_TIME_INVALID")
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        state = get_personal_local_attempt_state(
            startup=startup, attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
            expected_attempt_sha256=expected_attempt_sha256,
        )
        if state != "RESERVED":
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL")
        reservation_raw = _read_regular_file_at(directory_fd, "reservation.json")
        reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
            reservation_raw, expected_sha256=expected_attempt_sha256,
        )
        if reservation.attempt_id != attempt_id:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_IDENTITY_MISMATCH")
        terminal = {
            "schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": attempt_id,
            "disposition": disposition, "reservation_sha256": expected_attempt_sha256,
            "finished_at": finished_at,
        }
        _write_once_at(directory_fd, "terminal.json", canonical_bytes(terminal),
                       duplicate_code="PERSONAL_LOCAL_ATTEMPT_TERMINAL")


def publish_personal_local_failure_evidence(
    *, startup: PersonalLocalStartupConfig, attempt_id: str, failure_phase: str,
    failure_code: str, execution_accounting: Mapping[str, int],
    expected_startup_sha256: str, expected_attempt_sha256: str,
) -> None:
    """Persist bounded failure context and consumed counters before FAILED terminal state."""
    if (failure_phase, failure_code) not in {
        ("PUBLIC_RESULT_PROJECTION", "PUBLIC_RESULT_PROJECTION_REJECTED"),
        ("PRODUCER", "FAILED"), ("PRODUCER", "INTERRUPTED"),
    }:
        raise PersonalLocalContractError("PERSONAL_LOCAL_FAILURE_EVIDENCE_CLASSIFICATION_INVALID")
    required_accounting = {
        "physical_constructor_entries", "build_encoding_attempts", "build_encoding_successes",
        "query_encoding_attempts", "query_encoding_successes", "persisted_window_count",
        "elapsed_wall_clock_ms",
    }
    if (not isinstance(execution_accounting, Mapping)
            or set(execution_accounting) != required_accounting
            or any(type(value) is not int or value < 0 for value in execution_accounting.values())):
        raise PersonalLocalContractError("PERSONAL_LOCAL_FAILURE_ACCOUNTING_INVALID")
    record = {
        "schema_id": "vip.personal-local.failure.v1", "attempt_id": attempt_id,
        "reservation_sha256": expected_attempt_sha256, "failure_phase": failure_phase,
        "failure_code": failure_code, "execution_accounting": dict(execution_accounting),
    }
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        if get_personal_local_attempt_state(
            startup=startup, attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
            expected_attempt_sha256=expected_attempt_sha256,
        ) != "RESERVED":
            raise PersonalLocalContractError("PERSONAL_LOCAL_FAILURE_ATTEMPT_NOT_RESERVED")
        _write_once_at(
            directory_fd, "failure.json", canonical_bytes(record),
            duplicate_code="PERSONAL_LOCAL_FAILURE_ALREADY_PUBLISHED",
        )


def publish_personal_local_completion(
    *, startup: PersonalLocalStartupConfig, preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord, attempt_id: str,
    completion: PersonalLocalCompletionReceipt, observed_output: object, paths: object = None,
    independently_pinned_identity: object = None, prepared_windows: object = None,
    execution_session: object = None, query_evidence: object = None,
    finished_at: str, expected_startup_sha256: str, expected_preview_sha256: str,
    expected_consent_sha256: str, expected_attempt_sha256: str,
) -> None:
    """Publish success only after the independent sealed-output verifier has reopened artifacts."""
    from .ordinary_v2_output_evidence import (
        ObservedPersonalLocalOutput, _PERSONAL_LOCAL_OBSERVATION_SEAL,
        inspect_sealed_personal_local_output,
    )

    if (type(observed_output) is not ObservedPersonalLocalOutput
            or observed_output._seal is not _PERSONAL_LOCAL_OBSERVATION_SEAL):
        raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_NOT_INDEPENDENTLY_VERIFIED")
    if (type(preview) is not PersonalLocalWorkloadPreview
            or type(consent) is not PersonalLocalConsentRecord
            or type(completion) is not PersonalLocalCompletionReceipt):
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_INPUT_TYPE_INVALID")
    startup.validate_independently(expected_sha256=expected_startup_sha256)
    preview.validate_independently(expected_sha256=expected_preview_sha256)
    consent.validate_independently(expected_sha256=expected_consent_sha256)
    completion.validate_independently(expected_sha256=completion.sha256)
    consent.require_preview(preview)
    require_personal_local_startup_matches_preview(
        startup, preview, expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
    )
    _parse_timestamp(finished_at, "PERSONAL_LOCAL_ATTEMPT_TERMINAL_TIME_INVALID")
    if (completion.attempt_id != attempt_id or observed_output.attempt_id != attempt_id
            or completion.consent_sha256 != consent.sha256
            or completion.source_identity != preview.source_identity
            or observed_output.source_identity != preview.source_identity
            or completion.source_revision_id != preview.source_revision_id
            or observed_output.source_revision_id != preview.source_revision_id
            or completion.source_sha256 != preview.source_sha256
            or observed_output.source_sha256 != preview.source_sha256
            or completion.workload_manifest_sha256 != preview.workload_manifest_sha256
            or observed_output.workload_manifest_sha256 != preview.workload_manifest_sha256
            or completion.artifact_inventory_sha256 != observed_output.artifact_inventory_sha256
            or completion.temporal_binding_sha256 != preview.temporal_binding_sha256
            or completion.execution_accounting["persisted_window_count"] != observed_output.persisted_window_count
            or completion.execution_accounting["build_encoding_attempts"]
               + completion.execution_accounting["query_encoding_attempts"] > preview.encoding_budget
            or completion.encoded_input_count > preview.encoding_budget
            or completion.technical_commitments != preview.technical_commitments):
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_OUTPUT_MISMATCH")
    ceilings = preview.resource_ceilings
    observations = completion.resource_observations
    if observations["classification"] == "SAMPLED" and any(
        observations[name] is not None and observations[name] > ceilings[f"max_{name}"]
        for name in ("rss_bytes", "mps_driver_bytes", "temp_bytes")
    ):
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_RESOURCE_CEILING_EXCEEDED")
    accounting = completion.execution_accounting
    if accounting["elapsed_wall_clock_ms"] > preview.max_wall_clock_seconds * 1000:
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_EXECUTION_ACCOUNTING_INVALID")
    from persistent_local_index.storage import WriterLock
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        with WriterLock.existing_shared(paths.lock):
            state = get_personal_local_attempt_state(
                startup=startup, attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
                expected_attempt_sha256=expected_attempt_sha256,
            )
            if state != "RESERVED":
                raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL")
            fresh_output = inspect_sealed_personal_local_output(
                paths, independently_pinned_identity=independently_pinned_identity,
                prepared_windows=prepared_windows, startup=startup, preview=preview, consent=consent,
                attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
                expected_preview_sha256=expected_preview_sha256, expected_consent_sha256=expected_consent_sha256,
                expected_attempt_sha256=expected_attempt_sha256, output_lock_held=True,
            )
            if fresh_output._payload_sha256 != observed_output._payload_sha256:
                raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_CHANGED_AFTER_INSPECTION")
            if type(execution_session) is not PersonalLocalSession:
                raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_NOT_ACCEPTED")
            if (type(query_evidence) is not PersonalLocalQueryEvidence
                    or query_evidence.attempt_id != attempt_id
                    or query_evidence.reservation_sha256 != expected_attempt_sha256
                    or query_evidence.generation_id != independently_pinned_identity.video_generation_id
                    or query_evidence.revision_id != independently_pinned_identity.video_revision_id
                    or query_evidence.artifact_inventory_sha256 != fresh_output.artifact_inventory_sha256):
                raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_OUTPUT_BINDING_MISMATCH")
            execution_session.require_publication_evidence(
                query_evidence=query_evidence, execution_accounting=completion.execution_accounting,
            )
            reservation_raw = _read_regular_file_at(directory_fd, "reservation.json")
            reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
                reservation_raw, expected_sha256=expected_attempt_sha256,
            )
            if reservation.consent_sha256 != consent.sha256 or reservation.preview_sha256 != preview.sha256:
                raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_ATTEMPT_MISMATCH")
            claim_raw = _read_regular_file_at(directory_fd, "constructor-claim.json")
            claim = json.loads(claim_raw.decode("utf-8"))
            if (claim != {"schema_id": "vip.personal-local.constructor-claim.v1", "attempt_id": attempt_id,
                         "reservation_sha256": expected_attempt_sha256}
                    or canonical_bytes(claim) != claim_raw):
                raise PersonalLocalContractError("PERSONAL_LOCAL_CONSTRUCTOR_CLAIM_INVALID")
            execution_session._require_before_deadline()
            raw = completion.to_canonical_bytes()
            _write_once_at(directory_fd, "completion.json", raw,
                           duplicate_code="PERSONAL_LOCAL_COMPLETION_ALREADY_PUBLISHED")
            execution_session._require_before_deadline()
            terminal = {"schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": attempt_id,
                        "disposition": "SUCCEEDED", "reservation_sha256": expected_attempt_sha256,
                        "finished_at": finished_at, "completion_sha256": completion.sha256}
            _write_once_at(directory_fd, "terminal.json", canonical_bytes(terminal),
                           duplicate_code="PERSONAL_LOCAL_ATTEMPT_TERMINAL")


def claim_personal_local_attempt_constructor(
    *, startup: PersonalLocalStartupConfig, attempt_id: str,
    expected_startup_sha256: str, expected_attempt_sha256: str,
) -> None:
    """Durably and exclusively claim the only physical constructor entry."""
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        state = get_personal_local_attempt_state(
            startup=startup, attempt_id=attempt_id,
            expected_startup_sha256=expected_startup_sha256,
            expected_attempt_sha256=expected_attempt_sha256,
        )
        if state != "RESERVED":
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_NOT_CONSTRUCTIBLE")
        reservation_raw = _read_regular_file_at(directory_fd, "reservation.json")
        reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
            reservation_raw, expected_sha256=expected_attempt_sha256,
        )
        if reservation.attempt_id != attempt_id:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_IDENTITY_MISMATCH")
        claim = canonical_bytes({
            "schema_id": "vip.personal-local.constructor-claim.v1",
            "attempt_id": attempt_id,
            "reservation_sha256": expected_attempt_sha256,
        })
        _write_once_at(directory_fd, "constructor-claim.json", claim,
                       duplicate_code="PERSONAL_LOCAL_CONSTRUCTOR_ALREADY_CLAIMED")


_PERSONAL_LOCAL_GATE_SEAL = object()


class PersonalLocalExecutionAccounting:
    """Thread-safe run-local counters for constructor and successful/attempted encodings."""

    __slots__ = ("_lock", "_started", "_constructor_entries", "_build_attempts", "_build_successes",
                 "_query_attempts", "_query_successes")

    def __init__(self):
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
        if type(count) is not int or count <= 0:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BUILD_ACCOUNTING_INVALID")
        with self._lock:
            self._build_attempts += count

    def build_success(self, count: int = 1) -> None:
        if type(count) is not int or count <= 0:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BUILD_ACCOUNTING_INVALID")
        with self._lock:
            self._build_successes += count
            if self._build_successes > self._build_attempts:
                raise PersonalLocalContractError("PERSONAL_LOCAL_BUILD_ACCOUNTING_INVALID")

    def query_attempt(self, count: int = 1) -> None:
        if type(count) is not int or count <= 0:
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_ACCOUNTING_INVALID")
        with self._lock:
            self._query_attempts += count

    def reserve_build_encoding(self, *, budget: int) -> None:
        """Atomically debit one combined BUILD/query encoding slot before encoder entry."""
        with self._lock:
            if type(budget) is not int or budget <= 0:
                raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_INVALID")
            if self._build_attempts + self._query_attempts + 1 > budget:
                raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_EXCEEDED")
            self._build_attempts += 1

    def reserve_query_encoding(self, *, budget: int) -> None:
        """Reserve the one bounded query atomically before retrieval can invoke its encoder."""
        with self._lock:
            if type(budget) is not int or budget <= 0:
                raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_INVALID")
            if self._build_attempts + self._query_attempts + 1 > budget:
                raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_EXCEEDED")
            self._query_attempts += 1

    def query_success(self, count: int = 1) -> None:
        if type(count) is not int or count <= 0:
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_ACCOUNTING_INVALID")
        with self._lock:
            self._query_successes += count
            if self._query_successes > self._query_attempts:
                raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_ACCOUNTING_INVALID")

    def completion_snapshot(self, *, persisted_window_count: int) -> dict[str, int]:
        if type(persisted_window_count) is not int or persisted_window_count < 0:
            raise PersonalLocalContractError("PERSONAL_LOCAL_PERSISTED_WINDOW_COUNT_INVALID")
        with self._lock:
            return {
                "physical_constructor_entries": self._constructor_entries,
                "build_encoding_attempts": self._build_attempts,
                "build_encoding_successes": self._build_successes,
                "query_encoding_attempts": self._query_attempts,
                "query_encoding_successes": self._query_successes,
                "persisted_window_count": persisted_window_count,
                # Round upward so the durable receipt cannot understate the
                # measured monotonic duration at the snapshot boundary.
                "elapsed_wall_clock_ms": max(0, math.ceil((time.monotonic() - self._started) * 1000)),
            }

    def require_encoding_budget(self, *, additional_encodings: int, budget: int) -> None:
        if (type(additional_encodings) is not int or additional_encodings <= 0
                or type(budget) is not int or budget <= 0):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_INVALID")
        with self._lock:
            if self._build_attempts + self._query_attempts + additional_encodings > budget:
                raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_EXCEEDED")

    @property
    def started_monotonic(self) -> float:
        return self._started


class PersonalLocalConstructionGate:
    """Internal one-shot loader gate issued only after local consent and reservation."""

    __slots__ = ("_seal", "_startup", "_preview", "_consent", "_reservation", "_pins", "_accounting",
                 "_claimed", "_claim_lock")

    def __init__(self, seal: object, startup: PersonalLocalStartupConfig,
                 preview: PersonalLocalWorkloadPreview, consent: PersonalLocalConsentRecord,
                 reservation: PersonalLocalAttemptRecord, pins: tuple[str, str, str],
                 accounting: PersonalLocalExecutionAccounting | None = None):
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
        self, *, model_root: str | Path, model_revision: str, weights_sha256: str,
        processor_digest: str, artifact_inventory_sha256: str | None,
        direct_modality_identity: object, expected_profile_fingerprints: tuple[str, str] | None,
        application_identity: str | None, application_version: str | None,
        application_implementation_sha256: str | None, runtime_implementation_sha256: str,
        precall_binding: object | None,
    ) -> None:
        from .local_semantic import DirectModalityEG2Identity

        if self._seal is not _PERSONAL_LOCAL_GATE_SEAL or precall_binding is not None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_LOADER_GATE_INVALID")
        startup_pin, preview_pin, consent_pin = self._pins
        self._startup.validate_independently(expected_sha256=startup_pin)
        self._preview.validate_independently(expected_sha256=preview_pin)
        self._consent.validate_independently(expected_sha256=consent_pin)
        require_personal_local_startup_matches_preview(
            self._startup, self._preview, expected_startup_sha256=startup_pin,
            expected_preview_sha256=preview_pin,
        )
        self._consent.require_preview(self._preview)
        tech = self._startup.technical_commitments
        model = tech["model"]
        processor = tech["processor"]
        runtime = tech["runtime"]
        application = tech["application"]
        profiles = tech["modality_profile"]
        if (str(Path(model_root)) != self._startup.model_root
                or model_revision != model["revision"] or weights_sha256 != model["weights_sha256"]
                or artifact_inventory_sha256 != model["artifact_inventory_sha256"]
                or processor_digest != processor["artifact_inventory_sha256"]
                or type(direct_modality_identity) is not DirectModalityEG2Identity
                or expected_profile_fingerprints is None
                or len(expected_profile_fingerprints) != 2
                or expected_profile_fingerprints != (profiles["point_fingerprint"], profiles["video_fingerprint"])
                or application_identity != application["identity"]
                or application_version != application["version"]
                or application_implementation_sha256 != application["implementation_sha256"]
                or runtime_implementation_sha256 != runtime["implementation_sha256"]
                or get_personal_local_attempt_state(
                    startup=self._startup, attempt_id=self._reservation.attempt_id,
                    expected_startup_sha256=startup_pin,
                    expected_attempt_sha256=self._reservation.sha256,
                ) != "RESERVED"):
            raise PersonalLocalContractError("PERSONAL_LOCAL_LOADER_COMMITMENT_MISMATCH")
        if (direct_modality_identity.model_revision != model["revision"]
                or direct_modality_identity.weights_sha256 != model["weights_sha256"]
                or direct_modality_identity.model_inventory_sha256 != model["artifact_inventory_sha256"]
                or direct_modality_identity.processor_identity != processor["identity"]
                or direct_modality_identity.processor_digest != processor_digest
                or direct_modality_identity.runtime_identity != runtime["identity"]
                or direct_modality_identity.runtime_lock_sha256 != runtime["runtime_lock_sha256"]
                or direct_modality_identity.package_set_sha256 != runtime["package_set_sha256"]):
            raise PersonalLocalContractError("PERSONAL_LOCAL_LOADER_IDENTITY_MISMATCH")

    def claim_constructor(self) -> None:
        with self._claim_lock:
            if self._seal is not _PERSONAL_LOCAL_GATE_SEAL or self._claimed:
                raise PersonalLocalContractError("PERSONAL_LOCAL_CONSTRUCTOR_ALREADY_CLAIMED")
            claim_personal_local_attempt_constructor(
                startup=self._startup, attempt_id=self._reservation.attempt_id,
                expected_startup_sha256=self._pins[0],
                expected_attempt_sha256=self._reservation.sha256,
            )
            object.__setattr__(self, "_claimed", True)
            if self._accounting is not None:
                self._accounting.physical_constructor_entry()


def open_personal_local_construction_gate(
    *, startup: PersonalLocalStartupConfig, preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord, attempt_id: str, created_at: str,
    expected_startup_sha256: str, expected_preview_sha256: str, expected_consent_sha256: str,
    accounting: PersonalLocalExecutionAccounting | None = None,
) -> tuple[PersonalLocalConstructionGate, PersonalLocalAttemptRecord]:
    """Validate consent and durably reserve before issuing the one-constructor gate."""
    if accounting is not None and type(accounting) is not PersonalLocalExecutionAccounting:
        raise PersonalLocalContractError("PERSONAL_LOCAL_EXECUTION_ACCOUNTING_INVALID")
    reservation = reserve_personal_local_attempt(
        startup=startup, preview=preview, consent=consent, attempt_id=attempt_id,
        created_at=created_at, expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256,
    )
    pins = (expected_startup_sha256, expected_preview_sha256, expected_consent_sha256)
    return PersonalLocalConstructionGate(
        _PERSONAL_LOCAL_GATE_SEAL, startup, preview, consent, reservation, pins, accounting,
    ), reservation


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
        raw = canonical_bytes({"query_sha256": self.query_sha256, "runtime_identity": self.runtime_identity,
                               "runtime_object_id": self.runtime_object_id, "top_k": self.top_k,
                               "hit_count": self.hit_count, "attempt_id": self.attempt_id,
                               "reservation_sha256": self.reservation_sha256,
                               "generation_id": self.generation_id, "revision_id": self.revision_id,
                               "artifact_inventory_sha256": self.artifact_inventory_sha256})
        if (self._seal is not _PERSONAL_LOCAL_QUERY_SEAL
                or hashlib.sha256(raw).hexdigest() != self._payload_sha256):
            raise TypeError("Personal Local query evidence is session-issued")


class PersonalLocalSession:
    """One-runtime BUILD/query facade over shared technical and ranking operations."""

    __slots__ = ("_preview", "_startup", "_runtime", "_accounting", "_deadline", "_query_issued",
                 "_query_evidence", "_snapshot", "_output_revalidator", "_completion_accounting",
                 "_construction_gate", "_verified_output")

    def __init__(
        self, *, startup: PersonalLocalStartupConfig, preview: PersonalLocalWorkloadPreview,
        consent: PersonalLocalConsentRecord, runtime: object,
        accounting: PersonalLocalExecutionAccounting, construction_gate: PersonalLocalConstructionGate,
        expected_startup_sha256: str,
        expected_preview_sha256: str, snapshot: object = None,
        output_revalidator: object = None, verified_output: object = None,
    ):
        from .local_semantic import CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime
        if verified_output is not None:
            from .ordinary_v2_output_evidence import (
                ObservedPersonalLocalOutput, _PERSONAL_LOCAL_OBSERVATION_SEAL,
            )
            if (type(verified_output) is not ObservedPersonalLocalOutput
                    or verified_output._seal is not _PERSONAL_LOCAL_OBSERVATION_SEAL):
                raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_NOT_INDEPENDENTLY_VERIFIED")

        startup.validate_independently(expected_sha256=expected_startup_sha256)
        preview.validate_independently(expected_sha256=expected_preview_sha256)
        require_personal_local_startup_matches_preview(
            startup, preview, expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256,
        )
        consent.validate_independently(expected_sha256=consent.sha256)
        consent.require_preview(preview)
        if type(runtime) not in (CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime):
            raise PersonalLocalContractError("PERSONAL_LOCAL_CHECKED_RUNTIME_REQUIRED")
        if (type(accounting) is not PersonalLocalExecutionAccounting
                or type(construction_gate) is not PersonalLocalConstructionGate
                or construction_gate._seal is not _PERSONAL_LOCAL_GATE_SEAL
                or construction_gate._claimed is not True
                or construction_gate._accounting is not accounting
                or construction_gate._preview.sha256 != preview.sha256
                or construction_gate._consent.sha256 != consent.sha256
                or construction_gate._startup.sha256 != startup.sha256
                or getattr(runtime.profile, "representation_kind", "VIDEO_WINDOW") != "VIDEO_WINDOW"
                or runtime.profile.profile_fingerprint != preview.technical_commitments["modality_profile"]["video_fingerprint"]):
            raise PersonalLocalContractError("PERSONAL_LOCAL_RUNTIME_PREVIEW_MISMATCH")
        object.__setattr__(self, "_preview", preview)
        object.__setattr__(self, "_startup", startup)
        object.__setattr__(self, "_runtime", runtime)
        object.__setattr__(self, "_accounting", accounting)
        object.__setattr__(self, "_deadline", accounting.started_monotonic + preview.max_wall_clock_seconds)
        object.__setattr__(self, "_query_issued", False)
        object.__setattr__(self, "_query_evidence", None)
        if output_revalidator is not None and not callable(output_revalidator):
            raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_REVALIDATOR_INVALID")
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
        if (len(batch.receipts) != 1 or batch.vectors.shape[0] != 1):
            raise PersonalLocalContractError("PERSONAL_LOCAL_BUILD_ENCODING_RESULT_INVALID")
        self._accounting.build_success()
        return batch

    def query(self, snapshot: object = None, *, query: str | None = None, top_k: int | None = None) -> tuple[object, PersonalLocalQueryEvidence]:
        from .video_retrieval import search_video_window_snapshot

        if self._query_issued:
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_ALREADY_EXECUTED")
        if self._snapshot is not None:
            if snapshot is not None and snapshot is not self._snapshot:
                raise PersonalLocalContractError("PERSONAL_LOCAL_SESSION_SNAPSHOT_MISMATCH")
            snapshot = self._snapshot
        if snapshot is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_SESSION_SNAPSHOT_REQUIRED")
        value = self._preview.query if query is None else query
        limit = self._preview.top_k if top_k is None else top_k
        if (type(value) is not str or value != self._preview.query
                or type(limit) is not int or limit <= 0 or limit > self._preview.top_k):
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_PREVIEW_MISMATCH")
        self._require_before_deadline()
        self._accounting.reserve_query_encoding(budget=self._preview.encoding_budget)
        self._require_before_deadline()
        result = search_video_window_snapshot(
            snapshot=snapshot, runtime=self._runtime, query=value, top_k=limit,
            revalidate=self._revalidate,
            on_query_success=self._query_success_before_deadline,
        )
        self._require_before_deadline()
        object.__setattr__(self, "_query_issued", True)
        record = {
            "query_sha256": hashlib.sha256(value.encode("utf-8")).hexdigest(),
            "runtime_identity": self._runtime.profile.profile_fingerprint,
            "runtime_object_id": id(self._runtime), "top_k": limit, "hit_count": len(result.hits),
            "attempt_id": self._construction_gate._reservation.attempt_id,
            "reservation_sha256": self._construction_gate._reservation.sha256,
            "generation_id": snapshot.generation_id, "revision_id": snapshot.revision_id,
            "artifact_inventory_sha256": getattr(self._verified_output, "artifact_inventory_sha256", ""),
        }
        evidence = PersonalLocalQueryEvidence(
            **record, _payload_sha256=hashlib.sha256(canonical_bytes(record)).hexdigest(),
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
        self, *, query_evidence: object, execution_accounting: object,
    ) -> None:
        """Bind successful publication to this session's completed query and live counters."""
        if (type(query_evidence) is not PersonalLocalQueryEvidence
                or query_evidence is not self._query_evidence or not self._query_issued
                or query_evidence._seal is not _PERSONAL_LOCAL_QUERY_SEAL):
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_NOT_ACCEPTED")
        record = {
            "query_sha256": hashlib.sha256(self._preview.query.encode("utf-8")).hexdigest(),
            "runtime_identity": self._runtime.profile.profile_fingerprint,
            "runtime_object_id": id(self._runtime), "top_k": query_evidence.top_k,
            "hit_count": query_evidence.hit_count,
            "attempt_id": self._construction_gate._reservation.attempt_id,
            "reservation_sha256": self._construction_gate._reservation.sha256,
            "generation_id": self._snapshot.generation_id if self._snapshot is not None else "",
            "revision_id": self._snapshot.revision_id if self._snapshot is not None else "",
            "artifact_inventory_sha256": getattr(self._verified_output, "artifact_inventory_sha256", ""),
        }
        if (query_evidence._payload_sha256 != hashlib.sha256(canonical_bytes(record)).hexdigest()
                or query_evidence.runtime_identity != self._runtime.profile.profile_fingerprint
                or query_evidence.runtime_object_id != id(self._runtime)
                or self._verified_output is None
                or self._verified_output.attempt_id != self._construction_gate._reservation.attempt_id
                or query_evidence.artifact_inventory_sha256 != self._verified_output.artifact_inventory_sha256
                or self._snapshot is None
                or query_evidence.generation_id != self._snapshot.generation_id
                or query_evidence.revision_id != self._snapshot.revision_id
                or not isinstance(execution_accounting, Mapping)):
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_EVIDENCE_INVALID")
        persisted = execution_accounting.get("persisted_window_count")
        current = self._accounting.completion_snapshot(persisted_window_count=persisted)
        issued = self._completion_accounting
        if (set(execution_accounting) != set(current)
                or issued is None or dict(execution_accounting) != dict(issued)
                or any(execution_accounting[key] != current[key] for key in current if key != "elapsed_wall_clock_ms")
                or type(execution_accounting.get("elapsed_wall_clock_ms")) is not int
                or execution_accounting["elapsed_wall_clock_ms"] < 0
                # This is the immutable session-issued duration snapshot. The
                # publication path separately enforces the live workflow
                # deadline immediately before writing completion/terminal.
                or execution_accounting["elapsed_wall_clock_ms"] > current["elapsed_wall_clock_ms"]
                or current["physical_constructor_entries"] != 1
                or current["query_encoding_attempts"] != 1 or current["query_encoding_successes"] != 1
                or current["build_encoding_successes"] != persisted):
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
    *, paths: object, independently_pinned_identity: object, prepared_windows: object,
    startup: PersonalLocalStartupConfig, preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord, attempt_id: str, runtime: object,
    accounting: PersonalLocalExecutionAccounting, construction_gate: PersonalLocalConstructionGate,
    expected_startup_sha256: str,
    expected_preview_sha256: str, expected_consent_sha256: str, expected_attempt_sha256: str,
) -> PersonalLocalSession:
    """Open a query-scoped session only after freshly reopening its reserved Personal Local artifacts."""
    from .ordinary_v2_output_evidence import (
        inspect_sealed_personal_local_output, read_personal_local_video_snapshot,
    )

    snapshot, observed = read_personal_local_video_snapshot(
        paths, independently_pinned_identity=independently_pinned_identity,
        prepared_windows=prepared_windows, startup=startup, preview=preview, consent=consent,
        attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256, expected_consent_sha256=expected_consent_sha256,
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
        startup=startup, preview=preview, consent=consent, runtime=runtime, accounting=accounting,
        construction_gate=construction_gate,
        expected_startup_sha256=expected_startup_sha256, expected_preview_sha256=expected_preview_sha256,
        snapshot=snapshot, output_revalidator=revalidate_output, verified_output=observed,
    )


def preview_personal_local_video_workload(
    *, workload: object, artifact_root: Path, startup: PersonalLocalStartupConfig,
    expected_workload_sha256: str, expected_pts_timebase_evidence_sha256: str,
    query: str, top_k: int, preview_id: str, expected_startup_sha256: str,
) -> PersonalLocalWorkloadPreview:
    """Create a closed preview from independently validated workload inputs and startup pins."""
    from dataclasses import replace
    from persistent_local_index.video_persistence import build_video_identity
    from .ordinary_v2_build import prepare_personal_local_video_inputs
    from .ordinary_v2_output_evidence import personal_local_prepared_input_commitments

    startup.validate_independently(expected_sha256=expected_startup_sha256)
    if startup.workload_manifest_sha256 != expected_workload_sha256:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_WORKLOAD_PIN_MISMATCH")
    if type(query) is not str or not query.strip() or type(top_k) is not int or top_k <= 0:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_QUERY_INVALID")
    if type(preview_id) is not str or not preview_id:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_ID_INVALID")
    spec, windows = prepare_personal_local_video_inputs(
        workload, expected_workload_sha256=expected_workload_sha256,
        expected_pts_timebase_evidence_sha256=expected_pts_timebase_evidence_sha256,
        artifact_root=artifact_root,
    )
    if not windows:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_PREPARED_INPUTS_EMPTY")
    modality = startup.technical_commitments["modality_profile"]
    spec = replace(spec, qualification_mode="PERSONAL_LOCAL",
                   runtime_identity=modality["video_fingerprint"])
    identity = build_video_identity(spec)
    prepared_sha, coverage_sha, temporal_sha = personal_local_prepared_input_commitments(identity, windows)
    source = identity.declared_inventory[0]
    payload = {
        "schema_id": PersonalLocalWorkloadPreview.SCHEMA_ID,
        "preview_id": preview_id,
        "source_identity": source["occurrence_id"],
        "source_revision_id": source["source_revision_id"],
        "source_sha256": source["source_sha256"],
        "workload_manifest_sha256": expected_workload_sha256,
        "prepared_input_sha256": prepared_sha,
        "ordered_coverage_sha256": coverage_sha,
        "temporal_binding_sha256": temporal_sha,
        "application_identity": startup.application_identity,
        "model_identity": startup.technical_commitments["model"]["identity"],
        "processor_identity": startup.technical_commitments["processor"]["identity"],
        "runtime_identity": startup.runtime_identity,
        "operations": ["build", "query"], "model_root": startup.model_root,
        "output_root": startup.output_root, "attempt_namespace": startup.attempt_namespace,
        "query": query, "top_k": top_k, "constructor_budget": 1,
        "encoding_budget": startup.resource_ceilings["max_encoded_inputs"],
        "max_wall_clock_seconds": startup.max_wall_clock_seconds,
        "technical_commitments": startup.technical_commitments,
        "resource_ceilings": startup.resource_ceilings,
        "retention_policy": startup.retention_policy,
    }
    raw = canonical_bytes(payload)
    return PersonalLocalWorkloadPreview.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )


def run_personal_local_video_workflow(
    *, workload: object, artifact_root: Path, startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview, consent: PersonalLocalConsentRecord,
    attempt_id: str, created_at: str, direct_modality_identity: object,
    expected_workload_sha256: str, expected_pts_timebase_evidence_sha256: str,
    expected_startup_sha256: str, expected_preview_sha256: str,
    expected_consent_sha256: str, on_event: object = None,
    _synthetic_test_runtime: object = None,
) -> tuple[object, PersonalLocalCompletionReceipt]:
    """Run one consented local BUILD, persist, reopen, query and publish workflow.

    Ordinary execution uses the controlled EG2 loader. A type-checked
    ``CheckedSyntheticEG2Runtime`` may substitute only in generated tests and
    still consumes the one-constructor gate. Callers provide pinned records
    and verified prepared-input provenance, never a model factory.
    """
    import uuid
    from dataclasses import replace
    from datetime import datetime, timezone

    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, begin_video_finalization,
        build_video_identity, open_video_revision, resume_video_finalization,
        video_revision_paths,
    )
    from .eg2_model_loader import load_controlled_local_eg2_runtime
    from .local_semantic import CheckedSyntheticEG2Runtime
    from .ordinary_v2_build import prepare_personal_local_video_inputs
    from .ordinary_v2_output_evidence import (
        personal_local_prepared_input_commitments, require_personal_local_preview_identity,
    )

    if (type(startup) is not PersonalLocalStartupConfig
            or type(preview) is not PersonalLocalWorkloadPreview
            or type(consent) is not PersonalLocalConsentRecord):
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_INPUT_TYPE_INVALID")
    if on_event is not None and not callable(on_event):
        raise PersonalLocalContractError("PERSONAL_LOCAL_EVENT_OBSERVER_INVALID")
    startup.validate_independently(expected_sha256=expected_startup_sha256)
    preview.validate_independently(expected_sha256=expected_preview_sha256)
    consent.validate_independently(expected_sha256=expected_consent_sha256)
    consent.require_preview(preview)
    require_personal_local_startup_matches_preview(
        startup, preview, expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
    )
    if (expected_workload_sha256 != preview.workload_manifest_sha256
            or expected_workload_sha256 != startup.workload_manifest_sha256):
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKLOAD_EXPECTATION_MISMATCH")
    verify_personal_local_technical_identity(
        technical_commitments=preview.technical_commitments,
        direct_modality_identity=direct_modality_identity,
        application_identity=startup.application_identity,
        model_root=preview.model_root,
    )
    accounting = PersonalLocalExecutionAccounting()
    persisted_window_count = 0
    failure_evidence_published = False
    gate, reservation = open_personal_local_construction_gate(
        startup=startup, preview=preview, consent=consent, attempt_id=attempt_id,
        created_at=created_at, expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256, expected_consent_sha256=expected_consent_sha256,
        accounting=accounting,
    )
    try:
        def observe(event: str, *, completed_windows: int | None = None,
                    total_windows: int | None = None) -> None:
            if on_event is not None:
                on_event({
                    "event": event, "source_identity": preview.source_identity,
                    "source_revision_id": preview.source_revision_id, "attempt_id": attempt_id,
                    "phase": "BUILD", "completed_windows": completed_windows,
                    "total_windows": total_windows,
                })

        observe("STARTED")
        spec, windows = prepare_personal_local_video_inputs(
            workload, expected_workload_sha256=expected_workload_sha256,
            expected_pts_timebase_evidence_sha256=expected_pts_timebase_evidence_sha256,
            artifact_root=artifact_root,
        )
        if type(spec) is not VideoBuildSpec or not windows:
            raise PersonalLocalContractError("PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")
        tech = preview.technical_commitments
        modality = tech["modality_profile"]
        # Persistence carries the exact checked video profile fingerprint used
        # by the shared compatibility/ranking seam.
        spec = replace(spec, qualification_mode="PERSONAL_LOCAL",
                       runtime_identity=modality["video_fingerprint"])
        identity = build_video_identity(spec)
        require_personal_local_preview_identity(preview, identity, windows)
        prepared_sha, coverage_sha, temporal_sha = personal_local_prepared_input_commitments(identity, windows)
        if (prepared_sha != preview.prepared_input_sha256
                or coverage_sha != preview.ordered_coverage_sha256
                or temporal_sha != preview.temporal_binding_sha256):
            raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_COMMITMENT_MISMATCH")
        constructor_observations: list[dict[str, object]] = []
        processor_observations: list[dict[str, object]] = []
        if _synthetic_test_runtime is not None:
            if type(_synthetic_test_runtime) is not CheckedSyntheticEG2Runtime:
                raise PersonalLocalContractError("PERSONAL_LOCAL_TEST_RUNTIME_INVALID")
            # The generated test runtime substitutes only the protected model
            # constructor; it still consumes the existing one-constructor gate.
            gate.claim_constructor()
            runtime = _synthetic_test_runtime
        else:
            _, runtime = load_controlled_local_eg2_runtime(
                model_root=preview.model_root, model_revision=tech["model"]["revision"],
                weights_sha256=tech["model"]["weights_sha256"],
                processor_digest=tech["processor"]["artifact_inventory_sha256"],
                artifact_inventory_sha256=tech["model"]["artifact_inventory_sha256"],
                representation_version="direct-modality-v2", direct_modality_identity=direct_modality_identity,
                expected_profile_fingerprints=(modality["point_fingerprint"], modality["video_fingerprint"]),
                personal_local_gate=gate,
                personal_local_application_identity=tech["application"]["identity"],
                personal_local_application_version=tech["application"]["version"],
                personal_local_application_implementation_sha256=tech["application"]["implementation_sha256"],
                processor_observations_out=processor_observations,
                model_entry_observations_out=constructor_observations,
            )
        if ((_synthetic_test_runtime is None and type(runtime.profile).__name__ != "RealEG2Profile")
                or runtime.profile.profile_fingerprint != modality["video_fingerprint"]):
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONTROLLED_RUNTIME_MISMATCH")
        root = _attempt_directory(startup, attempt_id)
        paths = video_revision_paths(root, identity.video_generation_id, identity.video_revision_id)
        with open_video_revision(paths, identity, create=True) as store:
            for window_index, window in enumerate(windows, 1):
                if time.monotonic() - accounting.started_monotonic > preview.max_wall_clock_seconds:
                    raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_DEADLINE_EXCEEDED")
                accounting.reserve_build_encoding(budget=preview.encoding_budget)
                if time.monotonic() - accounting.started_monotonic > preview.max_wall_clock_seconds:
                    raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_DEADLINE_EXCEEDED")
                batch = runtime.encode_video_windows((window,))
                if time.monotonic() - accounting.started_monotonic > preview.max_wall_clock_seconds:
                    raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_DEADLINE_EXCEEDED")
                if len(batch.receipts) != 1 or batch.vectors.shape[0] != 1:
                    raise PersonalLocalContractError("PERSONAL_LOCAL_BUILD_ENCODING_RESULT_INVALID")
                accounting.build_success()
                expected = next(item for item in identity.expected_coverage
                                if item["window_fingerprint"] == batch.receipts[0].window_fingerprint)
                append_video_window(store, window, batch.receipts[0], expected["occurrence_bindings"],
                                    batch.vectors[0])
                persisted_window_count += 1
                observe("WINDOW_COMPLETED", completed_windows=window_index, total_windows=len(windows))
            begin_video_finalization(store)
        resume_video_finalization(paths, identity)
        session = open_personal_local_video_session(
            paths=paths, independently_pinned_identity=identity, prepared_windows=windows,
            startup=startup, preview=preview, consent=consent, attempt_id=attempt_id,
            runtime=runtime, accounting=accounting, construction_gate=gate,
            expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256,
            expected_consent_sha256=expected_consent_sha256,
            expected_attempt_sha256=reservation.sha256,
        )
        result, query_evidence = session.query()
        from .video_serving import project_personal_local_video_window_search_result
        try:
            projected_result = project_personal_local_video_window_search_result(result)
            json.dumps(projected_result, allow_nan=False, sort_keys=True, separators=(",", ":"))
        except Exception:
            execution = accounting.completion_snapshot(
                persisted_window_count=session._verified_output.persisted_window_count,
            )
            publish_personal_local_failure_evidence(
                startup=startup, attempt_id=attempt_id,
                failure_phase="PUBLIC_RESULT_PROJECTION",
                failure_code="PUBLIC_RESULT_PROJECTION_REJECTED",
                execution_accounting=execution,
                expected_startup_sha256=expected_startup_sha256,
                expected_attempt_sha256=reservation.sha256,
            )
            failure_evidence_published = True
            raise
        observed = session._verified_output
        from .eg2_model_loader import sample_local_mps_resources
        resource_sample = sample_local_mps_resources(accounting.started_monotonic, root)
        session._require_before_deadline()
        execution = session.execution_accounting(persisted_window_count=observed.persisted_window_count)
        completion_record = {
            "schema_id": PersonalLocalCompletionReceipt.SCHEMA_ID,
            "completion_id": str(uuid.uuid4()), "consent_sha256": consent.sha256,
            "attempt_id": attempt_id, "terminal_disposition": "SUCCEEDED",
            "source_identity": preview.source_identity, "source_revision_id": preview.source_revision_id,
            "source_sha256": preview.source_sha256,
            "workload_manifest_sha256": preview.workload_manifest_sha256,
            "artifact_inventory_sha256": observed.artifact_inventory_sha256,
            "encoded_input_count": execution["build_encoding_successes"] + execution["query_encoding_successes"],
            "temporal_binding_sha256": preview.temporal_binding_sha256,
            "technical_commitments": preview.technical_commitments,
            "resource_observations": {
                "rss_bytes": resource_sample.peak_rss_bytes,
                "mps_driver_bytes": resource_sample.mps_driver_bytes,
                "temp_bytes": resource_sample.temp_bytes,
                "classification": "SAMPLED",
            },
            "execution_accounting": dict(execution),
        }
        completion_raw = canonical_bytes(completion_record)
        completion = PersonalLocalCompletionReceipt.from_canonical_bytes(
            completion_raw, expected_sha256=hashlib.sha256(completion_raw).hexdigest(),
        )
        publish_personal_local_completion(
            startup=startup, preview=preview, consent=consent, attempt_id=attempt_id,
            completion=completion, observed_output=observed, paths=paths,
            independently_pinned_identity=identity, prepared_windows=windows,
            execution_session=session, query_evidence=query_evidence,
            finished_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256,
            expected_consent_sha256=expected_consent_sha256,
            expected_attempt_sha256=reservation.sha256,
        )
        if get_personal_local_attempt_state(
            startup=startup, attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
            expected_attempt_sha256=reservation.sha256,
        ) != "SUCCEEDED":
            raise PersonalLocalContractError("PERSONAL_LOCAL_SUCCESS_TERMINAL_READBACK_FAILED")
        observe("SUCCEEDED", completed_windows=len(windows), total_windows=len(windows))
        return result, completion
    except BaseException as exc:
        if on_event is not None:
            on_event({
                "event": "INTERRUPTED" if isinstance(exc, KeyboardInterrupt) else "FAILED",
                "source_identity": preview.source_identity,
                "source_revision_id": preview.source_revision_id, "attempt_id": attempt_id,
                "phase": "BUILD", "completed_windows": None, "total_windows": None,
            })
        try:
            if get_personal_local_attempt_state(
                startup=startup, attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
                expected_attempt_sha256=reservation.sha256,
            ) == "RESERVED":
                if not failure_evidence_published:
                    snapshot = accounting.completion_snapshot(persisted_window_count=persisted_window_count)
                    publish_personal_local_failure_evidence(
                        startup=startup, attempt_id=attempt_id, failure_phase="PRODUCER",
                        failure_code="INTERRUPTED" if isinstance(exc, KeyboardInterrupt) else "FAILED",
                        execution_accounting=snapshot, expected_startup_sha256=expected_startup_sha256,
                        expected_attempt_sha256=reservation.sha256,
                    )
                finish_personal_local_attempt(
                    startup=startup, attempt_id=attempt_id,
                    disposition="INTERRUPTED" if isinstance(exc, KeyboardInterrupt) else "FAILED",
                    finished_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                    expected_startup_sha256=expected_startup_sha256,
                    expected_attempt_sha256=reservation.sha256,
                )
        except Exception:
            pass
        raise


def build_personal_local_playback_link(
    projected_hit: object, *, player_mapping: object = None,
) -> dict[str, object]:
    """Preserve source-native coordinates; accept player seek coordinates only from exact mapping."""
    import math

    if type(projected_hit) is not dict or projected_hit.get("representation_kind") != "VIDEO_WINDOW":
        raise PersonalLocalContractError("PERSONAL_LOCAL_PLAYBACK_HIT_INVALID")
    bindings = projected_hit.get("occurrence_bindings")
    if type(bindings) is not list or len(bindings) != 1 or type(bindings[0]) is not dict:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PLAYBACK_SOURCE_BINDING_INVALID")
    binding = bindings[0]
    source = {
        "source_identity": binding.get("occurrence_id"),
        "source_revision_id": binding.get("source_revision_id"),
        "source_sha256": projected_hit.get("source_sha256"),
    }
    coords = {key: projected_hit.get(key) for key in (
        "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    )}
    i64_min, i64_max = -(1 << 63), (1 << 63) - 1
    if (any(type(value) is not int for value in coords.values())
            or coords["stream_index"] < 0 or coords["stream_index"] > i64_max
            or not i64_min <= coords["start_pts"] <= i64_max
            or not i64_min <= coords["end_pts_exclusive"] <= i64_max
            or coords["end_pts_exclusive"] <= coords["start_pts"]
            or not 1 <= coords["timebase_num"] <= i64_max
            or not 1 <= coords["timebase_den"] <= i64_max
            or any(type(source[key]) is not str or not source[key] for key in source)
            or binding.get("source_sha256") != source["source_sha256"]):
        raise PersonalLocalContractError("PERSONAL_LOCAL_PLAYBACK_TEMPORAL_IDENTITY_INVALID")
    link: dict[str, object] = {
        **source, **coords, "seek_available": False,
        "player_seek_start_seconds": None, "player_seek_end_seconds": None,
    }
    fields = set(source) | set(coords) | {"player_seek_start_seconds", "player_seek_end_seconds"}
    if type(player_mapping) is dict and set(player_mapping) == fields:
        start, end = (player_mapping["player_seek_start_seconds"],
                      player_mapping["player_seek_end_seconds"])
        if (all(player_mapping[key] == value for key, value in {**source, **coords}.items())
                and type(start) in (int, float) and type(start) is not bool
                and type(end) in (int, float) and type(end) is not bool
                and math.isfinite(start) and math.isfinite(end) and 0 <= start < end):
            link.update({"seek_available": True, "player_seek_start_seconds": float(start),
                         "player_seek_end_seconds": float(end)})
    return link
