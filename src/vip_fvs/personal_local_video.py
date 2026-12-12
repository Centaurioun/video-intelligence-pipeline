"""Closed, digest-pinned contracts for the bounded Personal Local workflow.

These records describe local application observations.  They are deliberately
separate from Strict Authority proof, grant, capability and trust contracts.
"""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import math
import re
from pathlib import PurePath
from types import MappingProxyType
from typing import Any, ClassVar

from gate0.canonical_json import canonical_bytes


_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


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


def _json_value(value: Any, path: str = "$") -> None:
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float:
        if not math.isfinite(value):
            raise PersonalLocalContractError(f"PERSONAL_LOCAL_TYPE_NONFINITE:{path}")
        return
    if type(value) is list:
        for index, item in enumerate(value):
            _json_value(item, f"{path}[{index}]")
        return
    if type(value) is dict and all(type(key) is str for key in value):
        for key, item in value.items():
            _json_value(item, f"{path}.{key}")
        return
    raise PersonalLocalContractError(f"PERSONAL_LOCAL_TYPE_JSON:{path}")


class _PinnedRecord:
    __slots__ = ("_raw",)
    SCHEMA_ID: ClassVar[str]
    FIELDS: ClassVar[frozenset[str]]

    def __init__(self, raw: bytes) -> None:
        self._raw = raw

    def __setattr__(self, name: str, value: Any) -> None:
        if hasattr(self, name):
            raise AttributeError("Personal Local records are immutable")
        object.__setattr__(self, name, value)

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
        return cls(raw)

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


class PersonalLocalWorkloadPreview(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.preview.v1"
    FIELDS = frozenset({
        "schema_id", "preview_id", "source_identity", "source_revision_id", "source_sha256",
        "workload_manifest_sha256", "prepared_input_sha256", "ordered_coverage_sha256",
        "temporal_binding_sha256", "model_identity", "processor_identity", "runtime_identity",
        "operations", "output_root", "query", "top_k", "constructor_budget", "encoding_budget",
        "max_wall_clock_seconds", "resource_ceilings", "retention_policy",
    })
    HASH_FIELDS = frozenset({"source_sha256", "workload_manifest_sha256", "prepared_input_sha256",
                             "ordered_coverage_sha256", "temporal_binding_sha256"})

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        string_fields = cls.FIELDS - {"operations", "top_k", "constructor_budget", "encoding_budget",
                                      "max_wall_clock_seconds", "resource_ceilings", "retention_policy"}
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
        for key in ("resource_ceilings", "retention_policy"):
            if type(d[key]) is not dict:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_TYPE_PREVIEW_{key.upper()}")
            _json_value(d[key], key)


class PersonalLocalStartupConfig(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.startup.v1"
    FIELDS = frozenset({"schema_id", "workload_manifest_sha256", "application_identity",
                        "runtime_identity", "output_root", "attempt_namespace",
                        "max_wall_clock_seconds", "max_rss_bytes", "retention_policy"})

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
        if type(d["max_rss_bytes"]) is not int or d["max_rss_bytes"] <= 0:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_RSS_INVALID")
        if type(d["retention_policy"]) is not dict:
            raise PersonalLocalContractError("PERSONAL_LOCAL_STARTUP_RETENTION_INVALID")
        _json_value(d["retention_policy"], "retention_policy")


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
        if not isinstance(preview, PersonalLocalWorkloadPreview) or preview.sha256 != self.preview_sha256:
            raise PersonalLocalContractError("PERSONAL_LOCAL_CONSENT_STALE")


class PersonalLocalAttemptRecord(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.attempt.v1"
    FIELDS = frozenset({"schema_id", "attempt_id", "preview_sha256", "output_namespace",
                        "state", "created_at"})

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        for key in ("attempt_id", "output_namespace", "created_at"):
            if type(d[key]) is not str or not d[key]:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_ATTEMPT_{key.upper()}_INVALID")
        if type(d["preview_sha256"]) is not str or _SHA256.fullmatch(d["preview_sha256"]) is None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_PREVIEW_DIGEST_INVALID")
        if type(d["state"]) is not str or d["state"] not in ("RESERVED", "SUCCEEDED", "FAILED", "INTERRUPTED"):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_STATE_INVALID")


class PersonalLocalCompletionReceipt(_PinnedRecord):
    SCHEMA_ID = "vip.personal-local.completion.v1"
    FIELDS = frozenset({"schema_id", "completion_id", "consent_sha256", "attempt_id",
                        "terminal_disposition", "source_sha256", "artifact_inventory_sha256",
                        "encoded_input_count", "temporal_binding_sha256", "resource_observations"})

    @classmethod
    def _validate(cls, d: dict[str, Any]) -> None:
        for key in ("completion_id", "attempt_id"):
            if type(d[key]) is not str or not d[key]:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_COMPLETION_{key.upper()}_INVALID")
        for key in ("consent_sha256", "source_sha256", "artifact_inventory_sha256", "temporal_binding_sha256"):
            if type(d[key]) is not str or _SHA256.fullmatch(d[key]) is None:
                raise PersonalLocalContractError(f"PERSONAL_LOCAL_COMPLETION_{key.upper()}_INVALID")
        if d["terminal_disposition"] != "SUCCEEDED":
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_NOT_SUCCESSFUL")
        if type(d["encoded_input_count"]) is not int or d["encoded_input_count"] < 0:
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_ENCODING_COUNT_INVALID")
        if type(d["resource_observations"]) is not dict:
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_RESOURCE_OBSERVATIONS_INVALID")
        _json_value(d["resource_observations"], "resource_observations")
