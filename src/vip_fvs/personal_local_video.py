"""Closed, digest-pinned contracts for the bounded Personal Local workflow.

These records describe local application observations.  They are deliberately
separate from Strict Authority proof, grant, capability and trust contracts.
"""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import math
import os
import re
from pathlib import PurePath
from pathlib import Path
from types import MappingProxyType
from typing import Any, ClassVar

from gate0.canonical_json import canonical_bytes


_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_TECHNICAL_KEYS = {
    "model": {"identity", "revision", "weights_sha256", "artifact_inventory_sha256"},
    "processor": {"identity", "revision", "artifact_inventory_sha256"},
    "runtime": {"identity", "version", "implementation_sha256", "package_set_sha256"},
    "application": {"identity", "version", "implementation_sha256"},
    "modality_profile": {"identity", "fingerprint"},
}
_RESOURCE_KEYS = {"max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
                  "max_encoded_inputs", "max_constructors"}
_RETENTION_KEYS = {"retain_source_media", "retain_prepared_inputs", "retain_vectors",
                   "retain_debug_artifacts", "expires_after_days"}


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
        if set(document) != cls.FIELDS:
            raise PersonalLocalContractError("PERSONAL_LOCAL_FIELD_SET_INVALID")
        if document.get("schema_id") != cls.SCHEMA_ID:
            raise PersonalLocalContractError("PERSONAL_LOCAL_SCHEMA_ID_INVALID")
        cls._validate(document)
        return cls._construct_validated(raw)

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
        "runtime": {"implementation_sha256", "package_set_sha256"},
        "application": {"implementation_sha256"},
        "modality_profile": {"fingerprint"},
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
        "operations", "output_root", "query", "top_k", "constructor_budget", "encoding_budget",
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
        root = PurePath(d["output_root"])
        if not root.is_absolute() or ".." in root.parts or "\x00" in d["output_root"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_OUTPUT_ROOT_INVALID")
        _validate_technical_commitments(d["technical_commitments"])
        _validate_resource_ceilings(d["resource_ceilings"])
        _validate_retention_policy(d["retention_policy"])
        if d["application_identity"] != d["technical_commitments"]["application"]["identity"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_APPLICATION_IDENTITY_MISMATCH")
        for public_key, nested in (("model_identity", "model"), ("processor_identity", "processor"),
                                   ("runtime_identity", "runtime")):
            if d[public_key] != d["technical_commitments"][nested]["identity"]:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_PREVIEW_{public_key.upper()}_MISMATCH")
        if d["constructor_budget"] != d["resource_ceilings"]["max_constructors"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_CONSTRUCTOR_BUDGET_MISMATCH")
        if d["encoding_budget"] != d["resource_ceilings"]["max_encoded_inputs"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_ENCODING_BUDGET_MISMATCH")


class PersonalLocalStartupConfig(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.startup.v1"
    FIELDS = frozenset({"schema_id", "workload_manifest_sha256", "application_identity",
                        "runtime_identity", "technical_commitments", "output_root", "attempt_namespace",
                        "max_wall_clock_seconds", "resource_ceilings", "retention_policy"})

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        if type(d["workload_manifest_sha256"]) is not str or _SHA256.fullmatch(d["workload_manifest_sha256"]) is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_DIGEST_INVALID")
        for key in ("application_identity", "runtime_identity", "output_root", "attempt_namespace"):
            if type(d[key]) is not str or not d[key]:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_STARTUP_{key.upper()}_INVALID")
        root = PurePath(d["output_root"])
        if not root.is_absolute() or ".." in root.parts or "\x00" in d["output_root"]:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_OUTPUT_ROOT_INVALID")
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

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        for key in ("consent_id", "accepted_at", "active_session_id"):
            if type(d[key]) is not str or not d[key]:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_CONSENT_{key.upper()}_INVALID")
        if type(d["preview_sha256"]) is not str or _SHA256.fullmatch(d["preview_sha256"]) is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_PREVIEW_DIGEST_INVALID")
        if d["accepted"] is not True:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_NOT_ACCEPTED")
        try:
            accepted_at = datetime.fromisoformat(d["accepted_at"].replace("Z", "+00:00"))
        except ValueError as exc:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_TIME_INVALID") from exc
        if accepted_at.tzinfo is None or accepted_at.utcoffset() is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_TIME_INVALID")

    def require_preview(self, preview: PersonalLocalWorkloadPreview) -> None:
        if type(preview) is not PersonalLocalWorkloadPreview:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_STALE")
        if preview.sha256 != self.preview_sha256:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_STALE")
        preview.validate_independently(expected_sha256=self.preview_sha256)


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
                        "temporal_binding_sha256", "technical_commitments", "resource_observations"})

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
        "max_wall_clock_seconds": preview.max_wall_clock_seconds,
        "resource_ceilings": preview.resource_ceilings,
        "retention_policy": preview.retention_policy,
    }
    actual = {key: getattr(startup, key) for key in expected}
    if actual != expected:
        raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_PREVIEW_MISMATCH")


_ATTEMPT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")


def _parse_timestamp(value: str, code: str) -> None:
    if type(value) is not str:
        raise PersonalLocalContractError(code)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise PersonalLocalContractError(code) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise PersonalLocalContractError(code)


def _attempt_directory(startup: PersonalLocalStartupConfig, attempt_id: str, *, create: bool = True) -> Path:
    if type(attempt_id) is not str or _ATTEMPT_ID.fullmatch(attempt_id) is None:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_ID_INVALID")
    namespace = startup.attempt_namespace
    if _ATTEMPT_ID.fullmatch(namespace) is None:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_NAMESPACE_INVALID")
    root = Path(startup.output_root)
    if create:
        root.mkdir(parents=True, exist_ok=True)
    if root.is_symlink() or not root.is_dir():
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_OUTPUT_ROOT_INVALID")
    namespace_path = root / namespace
    if create:
        namespace_path.mkdir(mode=0o700, exist_ok=True)
    if namespace_path.is_symlink() or not namespace_path.is_dir():
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_NAMESPACE_PATH_INVALID")
    return namespace_path / attempt_id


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
    _parse_timestamp(created_at, "PERSONAL_LOCAL_ATTEMPT_TIME_INVALID")
    directory = _attempt_directory(startup, attempt_id)
    try:
        directory.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_ALREADY_RESERVED") from exc
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DIRECTORY_CREATE_FAILED") from exc
    parent_fd = os.open(directory.parent, os.O_RDONLY)
    try:
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)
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
    _write_once(directory / "reservation.json", raw, duplicate_code="PERSONAL_LOCAL_ATTEMPT_ALREADY_RESERVED")
    return record


def get_personal_local_attempt_state(
    *, startup: PersonalLocalStartupConfig, attempt_id: str, expected_startup_sha256: str,
) -> str:
    if type(startup) is not PersonalLocalStartupConfig:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_STARTUP_TYPE_INVALID")
    startup.validate_independently(expected_sha256=expected_startup_sha256)
    directory = _attempt_directory(startup, attempt_id, create=False)
    reservation_path = directory / "reservation.json"
    try:
        raw = reservation_path.read_bytes()
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_NOT_RESERVED") from exc
    record = PersonalLocalAttemptRecord.from_canonical_bytes(raw, expected_sha256=hashlib.sha256(raw).hexdigest())
    if record.attempt_id != attempt_id:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_IDENTITY_MISMATCH")
    terminal_path = directory / "terminal.json"
    if not terminal_path.exists():
        return "RESERVED"
    try:
        terminal_raw = terminal_path.read_bytes()
        terminal = json.loads(terminal_raw.decode("utf-8"), object_pairs_hook=_object_without_duplicate_keys)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_INVALID") from exc
    if (type(terminal) is not dict or set(terminal) != {"schema_id", "attempt_id", "disposition", "reservation_sha256", "finished_at"}
            or canonical_bytes(terminal) != terminal_raw
            or terminal["schema_id"] != "vip.personal-local.attempt-terminal.v1"
            or terminal["attempt_id"] != attempt_id
            or terminal["reservation_sha256"] != hashlib.sha256(raw).hexdigest()
            or terminal["disposition"] not in ("FAILED", "INTERRUPTED")):
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_INVALID")
    _parse_timestamp(terminal["finished_at"], "PERSONAL_LOCAL_ATTEMPT_TERMINAL_TIME_INVALID")
    return terminal["disposition"]


def finish_personal_local_attempt(
    *, startup: PersonalLocalStartupConfig, attempt_id: str, disposition: str,
    finished_at: str, expected_startup_sha256: str,
) -> None:
    if disposition not in ("FAILED", "INTERRUPTED"):
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_DISPOSITION_INVALID")
    state = get_personal_local_attempt_state(
        startup=startup, attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
    )
    if state != "RESERVED":
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL")
    directory = _attempt_directory(startup, attempt_id)
    reservation_raw = (directory / "reservation.json").read_bytes()
    _parse_timestamp(finished_at, "PERSONAL_LOCAL_ATTEMPT_TERMINAL_TIME_INVALID")
    terminal = {
        "schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": attempt_id,
        "disposition": disposition, "reservation_sha256": hashlib.sha256(reservation_raw).hexdigest(),
        "finished_at": finished_at,
    }
    _write_once(directory / "terminal.json", canonical_bytes(terminal),
                duplicate_code="PERSONAL_LOCAL_ATTEMPT_TERMINAL")
