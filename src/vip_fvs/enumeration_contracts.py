"""Closed immutable values for the C03 source-scope enumeration contract.

This module defines data shapes and canonical commitments only. It deliberately
does not acquire source views, persist records, assign trusted principals, or
verify authority.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Mapping
from uuid import UUID

from .source_adapter import MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _entry_dict, _manifest_body


_SHA256 = re.compile(r"[0-9a-f]{64}\Z", re.ASCII)
_IDENTITY = re.compile(r"[a-z][a-z0-9._-]{0,127}\Z", re.ASCII)
_AUTHORITY_ID = re.compile(r"c03:(enum-attempt|scope-policy|enum-receipt|policy-revocation|snapshot-revision):([0-9a-f-]{36})\Z", re.ASCII)
_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z\Z", re.ASCII)
_MAX_COUNT = (1 << 63) - 1
_EMPTY_ENTRY_SET_DIGEST = "23fccfd5c114e6dcfeab9c34bd8eb0dce61a2ca85cb300864ad4585edffea5ae"

ATTEMPT_SCHEMA = "vip_fvs.completed_enumeration_attempt.v1"
POLICY_SCHEMA = "vip_fvs.scope_policy_decision.v1"
RECEIPT_SCHEMA = "vip_fvs.completed_enumeration_receipt.v1"
REVOCATION_SCHEMA = "vip_fvs.scope_policy_revocation.v1"
TERMINAL_STATES = frozenset({"COMPLETE", "PARTIAL", "FAILED", "CANCELLED"})
ENUMERATION_STATES = frozenset({"RUNNING", *TERMINAL_STATES})
REVOCATION_REASONS = frozenset({
    "POLICY_WITHDRAWN", "ISSUER_REVOKED", "SCOPE_AUTHORITY_CHANGED", "ADMINISTRATIVE_INVALIDATION",
})
POLICY_ROLE = "ENUMERATE_SOURCE_SCOPE_POLICY"
RECEIPT_ROLE = "ENUMERATION_RECEIPT"


def _plain_value(value: Any) -> Any:
    """Convert frozen record/tuple containers to JSON data without coercion."""
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return _plain_value(value.to_dict())
    if isinstance(value, Mapping):
        return {key: _plain_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain_value(item) for item in value]
    return value


def _validate_json_value(value: Any, path: str = "value") -> None:
    if value is None or isinstance(value, (str, bool)):
        if isinstance(value, str):
            try:
                value.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise ValueError(f"{path} contains an unpaired surrogate") from exc
            if "\x00" in value:
                raise ValueError(f"{path} contains NUL")
        return
    if isinstance(value, int) and not isinstance(value, bool):
        return
    if isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _validate_json_value(item, f"{path}[{index}]")
        return
    if isinstance(value, Mapping):
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(f"{path} object keys must be strings")
            _validate_json_value(key, f"{path} key")
            _validate_json_value(item, f"{path}.{key}")
        return
    raise TypeError(f"{path} contains a non-JSON value")


def canonical_json_bytes(value: Any) -> bytes:
    """Return contract canonical UTF-8 JSON bytes (no BOM or trailing newline)."""
    plain = _plain_value(value)
    _validate_json_value(plain)
    try:
        return json.dumps(
            plain, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise ValueError("value is not canonical JSON data") from exc


def canonical_digest(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def _sha256(value: Any, field: str) -> str:
    if not isinstance(value, str) or _SHA256.fullmatch(value) is None:
        raise ValueError(f"{field} must be a lowercase SHA-256 digest")
    return value


def _opaque(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} must be a non-empty exact string")
    _validate_json_value(value, field)
    return value


def _exact_scope(value: Any, field: str) -> str:
    result = _opaque(value, field)
    if any(marker in result for marker in ("*", "?", "[", "]")):
        raise ValueError(f"{field} cannot contain wildcard syntax")
    return result


def _identity(value: Any, field: str) -> str:
    if not isinstance(value, str) or _IDENTITY.fullmatch(value) is None:
        raise ValueError(f"{field} must be a lowercase stable identity")
    return value


def _authority_id(value: Any, kind: str, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a typed c03 authority ID")
    match = _AUTHORITY_ID.fullmatch(value)
    if match is None or match.group(1) != kind:
        raise ValueError(f"{field} must be a typed c03:{kind} ID")
    try:
        parsed = UUID(match.group(2))
    except ValueError as exc:
        raise ValueError(f"{field} must contain a canonical UUIDv4") from exc
    if str(parsed) != match.group(2) or parsed.version != 4 or parsed.variant != "specified in RFC 4122":
        raise ValueError(f"{field} must contain a canonical UUIDv4")
    return value


def _timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or _TIMESTAMP.fullmatch(value) is None:
        raise ValueError(f"{field} must be UTC RFC 3339 with six fractional digits and Z")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
    except ValueError as exc:
        raise ValueError(f"{field} is not a valid UTC timestamp") from exc


def _count(value: Any, field: str = "entry_count") -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= _MAX_COUNT:
        raise ValueError(f"{field} must be an integer in [0, 2^63-1]")
    return value


def _closed_dict(value: Any, names: tuple[str, ...], *, record: str, digest_field: str | None = None) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{record} must be a mapping")
    actual = set(value)
    expected = set(names)
    unknown = actual - expected
    missing = expected - actual
    if unknown:
        raise ValueError(f"{record} has unknown fields: {sorted(unknown)!r}")
    if missing:
        raise ValueError(f"{record} has missing fields: {sorted(missing)!r}")
    result = {name: value[name] for name in names}
    if digest_field is not None:
        _sha256(result[digest_field], digest_field)
        if record_digest_body(result, digest_field) != result[digest_field]:
            raise ValueError(f"{digest_field} does not match canonical body")
    return result


def record_body(value: Any, digest_field: str) -> dict[str, Any]:
    plain = _plain_value(value)
    if not isinstance(plain, Mapping) or digest_field not in plain:
        raise ValueError(f"record is missing {digest_field}")
    return {key: item for key, item in plain.items() if key != digest_field}


def record_digest_body(value: Any, digest_field: str) -> str:
    return canonical_digest(record_body(value, digest_field))


@dataclass(frozen=True)
class EnumerationArtifactRef:
    artifact_id: str
    artifact_digest: str

    _FIELDS = ("artifact_id", "artifact_digest")

    def __post_init__(self) -> None:
        _sha256(self.artifact_digest, "artifact_digest")
        expected = "c03-enumeration-artifact:sha256:" + self.artifact_digest
        if self.artifact_id != expected:
            raise ValueError("artifact_id must content-address artifact_digest")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "EnumerationArtifactRef":
        return cls(**_closed_dict(value, cls._FIELDS, record="EnumerationArtifactRef"))

    def to_dict(self) -> dict[str, str]:
        return {"artifact_id": self.artifact_id, "artifact_digest": self.artifact_digest}


@dataclass(frozen=True)
class EnumerationArtifactEnvelope:
    schema_version: str
    artifact_type: str
    attempt_id: str
    payload_digest: str

    _FIELDS = ("schema_version", "artifact_type", "attempt_id", "payload_digest")

    def __post_init__(self) -> None:
        if self.schema_version != "vip_fvs.enumeration_artifact_envelope.v1":
            raise ValueError("schema_version mismatch")
        if self.artifact_type != "C03_COMPLETED_ENUMERATION":
            raise ValueError("artifact_type must be C03_COMPLETED_ENUMERATION")
        _authority_id(self.attempt_id, "enum-attempt", "attempt_id")
        _sha256(self.payload_digest, "payload_digest")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "EnumerationArtifactEnvelope":
        return cls(**_closed_dict(value, cls._FIELDS, record="EnumerationArtifactEnvelope"))

    def to_dict(self) -> dict[str, str]:
        return {name: getattr(self, name) for name in self._FIELDS}


@dataclass(frozen=True)
class CompletedEnumerationArtifact:
    schema_version: str
    attempt_id: str
    source_scope_id: str
    scope_definition_digest: str
    source_view_ref: str
    source_view_digest: str
    snapshot_revision_id: str
    enumeration_status: str
    entry_count: int
    entry_set_digest: str
    producer_id: str
    configuration_digest: str
    scope_policy_decision_ref: str
    scope_policy_decision_digest: str
    result_entries: tuple[SourceManifestEntry, ...]

    _FIELDS = (
        "schema_version", "attempt_id", "source_scope_id", "scope_definition_digest", "source_view_ref",
        "source_view_digest", "snapshot_revision_id", "enumeration_status", "entry_count", "entry_set_digest",
        "producer_id", "configuration_digest", "scope_policy_decision_ref", "scope_policy_decision_digest",
        "result_entries",
    )

    def __post_init__(self) -> None:
        if self.schema_version != "vip_fvs.completed_enumeration_artifact.v1":
            raise ValueError("schema_version mismatch")
        _authority_id(self.attempt_id, "enum-attempt", "attempt_id")
        _authority_id(self.snapshot_revision_id, "snapshot-revision", "snapshot_revision_id")
        _authority_id(self.scope_policy_decision_ref, "scope-policy", "scope_policy_decision_ref")
        _exact_scope(self.source_scope_id, "source_scope_id")
        _opaque(self.source_view_ref, "source_view_ref")
        for name in ("scope_definition_digest", "source_view_digest", "entry_set_digest", "configuration_digest", "scope_policy_decision_digest"):
            _sha256(getattr(self, name), name)
        _identity(self.producer_id, "producer_id")
        if self.enumeration_status not in TERMINAL_STATES:
            raise ValueError("enumeration_status must be a terminal enumeration state")
        _count(self.entry_count)
        if not isinstance(self.result_entries, tuple) or any(type(entry) is not SourceManifestEntry for entry in self.result_entries):
            raise ValueError("result_entries must be an immutable tuple of SourceManifestEntry")
        if self.entry_count != len(self.result_entries):
            raise ValueError("entry_count must equal len(result_entries)")
        revisions = [entry.revision_id for entry in self.result_entries]
        locators = [str(entry.source_path) for entry in self.result_entries]
        if len(set(revisions)) != len(revisions) or len(set(locators)) != len(locators):
            raise ValueError("result_entries contain duplicate exact source members")
        ordered = tuple(sorted(self.result_entries, key=lambda entry: (entry.revision_id.encode("utf-8"), str(entry.source_path).encode("utf-8"))))
        if ordered != self.result_entries:
            raise ValueError("result_entries are not canonically ordered")
        expected_entry_digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body(self.result_entries))).hexdigest()
        if self.entry_set_digest != expected_entry_digest:
            raise ValueError("entry_set_digest does not match the legacy manifest projection")
        if self.enumeration_status == "COMPLETE" and self.entry_count > 0:
            MultiSourceManifest(self.result_entries, self.entry_set_digest)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "CompletedEnumerationArtifact":
        data = _closed_dict(value, cls._FIELDS, record="CompletedEnumerationArtifact")
        if not isinstance(data["result_entries"], list):
            raise ValueError("result_entries must be an array")
        entries = []
        for row in data["result_entries"]:
            if not isinstance(row, Mapping) or set(row) != set((
                "revision_id", "content_id", "source_path", "source_sha256", "selected_stream_index",
                "selection_source", "inventory_digest", "policy_decision_ref", "custody_state",
                "inventory_artifact_id", "inventory_payload_digest",
            )):
                raise ValueError("result entry fields mismatch")
            fields_value = dict(row)
            if not isinstance(fields_value["source_path"], str):
                raise ValueError("result entry source_path must be a string")
            fields_value["source_path"] = Path(fields_value["source_path"])
            entries.append(SourceManifestEntry(**fields_value))
        data["result_entries"] = tuple(entries)
        return cls(**data)

    def to_dict(self) -> dict[str, Any]:
        result = {name: getattr(self, name) for name in self._FIELDS}
        result["result_entries"] = [_entry_dict(entry) for entry in self.result_entries]
        return result


@dataclass(frozen=True)
class CompletedEnumerationAttempt:
    schema_version: str
    attempt_id: str
    source_scope_id: str
    scope_definition_digest: str
    source_view_ref: str
    source_view_digest: str
    snapshot_revision_id: str
    entry_set_digest: str
    entry_count: int
    producer_id: str
    configuration_digest: str
    state: str
    started_at: str
    finished_at: str
    enumeration_artifact_ref: EnumerationArtifactRef
    enumeration_artifact_digest: str
    scope_policy_decision_ref: str
    scope_policy_decision_digest: str
    failure_refs: tuple[str, ...]
    attempt_digest: str

    _FIELDS = (
        "schema_version", "attempt_id", "source_scope_id", "scope_definition_digest", "source_view_ref",
        "source_view_digest", "snapshot_revision_id", "entry_set_digest", "entry_count", "producer_id",
        "configuration_digest", "state", "started_at", "finished_at", "enumeration_artifact_ref",
        "enumeration_artifact_digest", "scope_policy_decision_ref", "scope_policy_decision_digest",
        "failure_refs", "attempt_digest",
    )

    def __post_init__(self) -> None:
        if self.schema_version != ATTEMPT_SCHEMA:
            raise ValueError("schema_version mismatch")
        _authority_id(self.attempt_id, "enum-attempt", "attempt_id")
        _authority_id(self.snapshot_revision_id, "snapshot-revision", "snapshot_revision_id")
        _authority_id(self.scope_policy_decision_ref, "scope-policy", "scope_policy_decision_ref")
        _exact_scope(self.source_scope_id, "source_scope_id")
        _opaque(self.source_view_ref, "source_view_ref")
        for name in ("scope_definition_digest", "source_view_digest", "entry_set_digest", "configuration_digest", "enumeration_artifact_digest", "scope_policy_decision_digest", "attempt_digest"):
            _sha256(getattr(self, name), name)
        _identity(self.producer_id, "producer_id")
        if not isinstance(self.enumeration_artifact_ref, EnumerationArtifactRef):
            raise ValueError("enumeration_artifact_ref must be EnumerationArtifactRef")
        if self.enumeration_artifact_ref.artifact_digest != self.enumeration_artifact_digest:
            raise ValueError("enumeration_artifact_ref and digest mismatch")
        if self.state not in TERMINAL_STATES:
            raise ValueError("state must be a terminal enumeration state")
        start = _timestamp(self.started_at, "started_at")
        finish = _timestamp(self.finished_at, "finished_at")
        if finish < start:
            raise ValueError("finished_at cannot precede started_at")
        _count(self.entry_count)
        if not isinstance(self.failure_refs, tuple):
            raise ValueError("failure_refs must be an immutable tuple")
        refs = tuple(_opaque(ref, "failure_refs") for ref in self.failure_refs)
        if refs != tuple(sorted(set(refs), key=lambda item: item.encode("utf-8"))):
            raise ValueError("failure_refs must be sorted and unique")
        if self.state == "COMPLETE" and self.entry_count == 0 and self.entry_set_digest != _EMPTY_ENTRY_SET_DIGEST:
            raise ValueError("COMPLETE empty result must use the canonical empty entry-set digest")
        if self.state == "COMPLETE" and self.entry_count > 0 and self.entry_set_digest == _EMPTY_ENTRY_SET_DIGEST:
            raise ValueError("COMPLETE populated result must have a positive entry-set commitment")
        body = {name: getattr(self, name) for name in self._FIELDS if name != "attempt_digest"}
        body["failure_refs"] = list(self.failure_refs)
        if canonical_digest(body) != self.attempt_digest:
            raise ValueError("attempt_digest does not match canonical body")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "CompletedEnumerationAttempt":
        data = _closed_dict(value, cls._FIELDS, record="CompletedEnumerationAttempt", digest_field="attempt_digest")
        if not isinstance(data["failure_refs"], list):
            raise ValueError("failure_refs must be an array")
        if not isinstance(data["enumeration_artifact_ref"], Mapping):
            raise ValueError("enumeration_artifact_ref must be a closed reference object")
        data["enumeration_artifact_ref"] = EnumerationArtifactRef.from_dict(data["enumeration_artifact_ref"])
        data["failure_refs"] = tuple(data["failure_refs"])
        return cls(**data)

    def to_dict(self) -> dict[str, Any]:
        result = {name: getattr(self, name) for name in self._FIELDS}
        result["enumeration_artifact_ref"] = self.enumeration_artifact_ref.to_dict()
        result["failure_refs"] = list(self.failure_refs)
        return result

    @property
    def receipt_eligible(self) -> bool:
        return self.state == "COMPLETE"


@dataclass(frozen=True)
class ScopePolicyDecision:
    schema_version: str
    decision_id: str
    source_scope_id: str
    scope_definition_digest: str
    source_view_ref: str
    source_view_digest: str
    purpose: str
    decision: str
    issuer_id: str
    issued_at: str
    not_before: str
    expires_at: str
    revocation_ref: str
    policy_config_digest: str
    decision_digest: str

    _FIELDS = (
        "schema_version", "decision_id", "source_scope_id", "scope_definition_digest", "source_view_ref",
        "source_view_digest", "purpose", "decision", "issuer_id", "issued_at", "not_before", "expires_at",
        "revocation_ref", "policy_config_digest", "decision_digest",
    )

    def __post_init__(self) -> None:
        if self.schema_version != POLICY_SCHEMA:
            raise ValueError("schema_version mismatch")
        _authority_id(self.decision_id, "scope-policy", "decision_id")
        _exact_scope(self.source_scope_id, "source_scope_id")
        _opaque(self.source_view_ref, "source_view_ref")
        for name in ("scope_definition_digest", "source_view_digest", "policy_config_digest", "decision_digest"):
            _sha256(getattr(self, name), name)
        if self.purpose != "ENUMERATE_SOURCE_SCOPE":
            raise ValueError("purpose must be ENUMERATE_SOURCE_SCOPE")
        if self.decision not in {"ALLOW", "DENY"}:
            raise ValueError("decision must be ALLOW or DENY")
        _identity(self.issuer_id, "issuer_id")
        for name in ("issued_at", "not_before", "expires_at"):
            _timestamp(getattr(self, name), name)
        if not self.issued_at <= self.not_before < self.expires_at:
            raise ValueError("policy timestamps must satisfy issued_at <= not_before < expires_at")
        _opaque(self.revocation_ref, "revocation_ref")
        expected_revocation = "c03:policy-revocation-status:" + self.decision_id.rsplit(":", 1)[1]
        if self.revocation_ref != expected_revocation:
            raise ValueError("revocation_ref must address this decision's status stream")
        body = {name: getattr(self, name) for name in self._FIELDS if name != "decision_digest"}
        if canonical_digest(body) != self.decision_digest:
            raise ValueError("decision_digest does not match canonical body")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "ScopePolicyDecision":
        return cls(**_closed_dict(value, cls._FIELDS, record="ScopePolicyDecision", digest_field="decision_digest"))

    def to_dict(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in self._FIELDS}


@dataclass(frozen=True)
class CompletedEnumerationReceipt:
    schema_version: str
    receipt_id: str
    attempt_id: str
    source_scope_id: str
    scope_definition_digest: str
    source_view_ref: str
    source_view_digest: str
    snapshot_revision_id: str
    enumeration_status: str
    entry_set_digest: str
    entry_count: int
    enumeration_artifact_ref: EnumerationArtifactRef
    enumeration_artifact_digest: str
    scope_policy_decision_ref: str
    scope_policy_decision_digest: str
    producer_id: str
    configuration_digest: str
    receipt_issuer_id: str
    scope_policy_issuer_id: str
    producer_registry_record_digest: str
    receipt_issuer_registry_record_digest: str
    policy_issuer_registry_record_digest: str
    trust_registry_digest: str
    issued_at: str
    receipt_digest: str

    _FIELDS = (
        "schema_version", "receipt_id", "attempt_id", "source_scope_id", "scope_definition_digest",
        "source_view_ref", "source_view_digest", "snapshot_revision_id", "enumeration_status", "entry_set_digest",
        "entry_count", "enumeration_artifact_ref", "enumeration_artifact_digest", "scope_policy_decision_ref",
        "scope_policy_decision_digest", "producer_id", "configuration_digest", "receipt_issuer_id",
        "scope_policy_issuer_id", "producer_registry_record_digest", "receipt_issuer_registry_record_digest",
        "policy_issuer_registry_record_digest", "trust_registry_digest", "issued_at", "receipt_digest",
    )

    def __post_init__(self) -> None:
        if self.schema_version != RECEIPT_SCHEMA:
            raise ValueError("schema_version mismatch")
        _authority_id(self.receipt_id, "enum-receipt", "receipt_id")
        _authority_id(self.attempt_id, "enum-attempt", "attempt_id")
        _authority_id(self.snapshot_revision_id, "snapshot-revision", "snapshot_revision_id")
        _authority_id(self.scope_policy_decision_ref, "scope-policy", "scope_policy_decision_ref")
        _exact_scope(self.source_scope_id, "source_scope_id")
        _opaque(self.source_view_ref, "source_view_ref")
        for name in ("scope_definition_digest", "source_view_digest", "entry_set_digest", "enumeration_artifact_digest", "scope_policy_decision_digest", "configuration_digest", "producer_registry_record_digest", "receipt_issuer_registry_record_digest", "policy_issuer_registry_record_digest", "trust_registry_digest", "receipt_digest"):
            _sha256(getattr(self, name), name)
        _count(self.entry_count)
        if self.enumeration_status != "COMPLETE":
            raise ValueError("enumeration_status must be COMPLETE for a receipt")
        if self.entry_count == 0 and self.entry_set_digest != _EMPTY_ENTRY_SET_DIGEST:
            raise ValueError("COMPLETE empty receipt must use the canonical empty entry-set digest")
        if self.entry_count > 0 and self.entry_set_digest == _EMPTY_ENTRY_SET_DIGEST:
            raise ValueError("COMPLETE populated receipt must have a positive entry-set commitment")
        _identity(self.producer_id, "producer_id")
        _identity(self.receipt_issuer_id, "receipt_issuer_id")
        _identity(self.scope_policy_issuer_id, "scope_policy_issuer_id")
        _timestamp(self.issued_at, "issued_at")
        if not isinstance(self.enumeration_artifact_ref, EnumerationArtifactRef) or self.enumeration_artifact_ref.artifact_digest != self.enumeration_artifact_digest:
            raise ValueError("enumeration artifact ref/digest mismatch")
        body = {name: getattr(self, name) for name in self._FIELDS if name != "receipt_digest"}
        if canonical_digest(body) != self.receipt_digest:
            raise ValueError("receipt_digest does not match canonical body")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "CompletedEnumerationReceipt":
        data = _closed_dict(value, cls._FIELDS, record="CompletedEnumerationReceipt", digest_field="receipt_digest")
        if not isinstance(data["enumeration_artifact_ref"], Mapping):
            raise ValueError("enumeration_artifact_ref must be a closed reference object")
        data["enumeration_artifact_ref"] = EnumerationArtifactRef.from_dict(data["enumeration_artifact_ref"])
        return cls(**data)

    def to_dict(self) -> dict[str, Any]:
        result = {name: getattr(self, name) for name in self._FIELDS}
        result["enumeration_artifact_ref"] = self.enumeration_artifact_ref.to_dict()
        return result


@dataclass(frozen=True)
class ProducerRegistryEntry:
    producer_id: str
    implementation_id: str
    implementation_digest: str
    allowed_configuration_digests: tuple[str, ...]
    artifact_schema_version: str
    status: str

    _FIELDS = ("producer_id", "implementation_id", "implementation_digest", "allowed_configuration_digests", "artifact_schema_version", "status")

    def __post_init__(self) -> None:
        _identity(self.producer_id, "producer_id")
        _opaque(self.implementation_id, "implementation_id")
        _sha256(self.implementation_digest, "implementation_digest")
        if self.artifact_schema_version != "vip_fvs.completed_enumeration_artifact.v1":
            raise ValueError("artifact_schema_version is not the closed C03 artifact schema")
        _sorted_unique_digests(self.allowed_configuration_digests, "allowed_configuration_digests")
        if self.status not in {"ACCEPTED", "REVOKED"}:
            raise ValueError("status must be ACCEPTED or REVOKED")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "ProducerRegistryEntry":
        data = _closed_dict(value, cls._FIELDS, record="ProducerRegistryEntry")
        if not isinstance(data["allowed_configuration_digests"], list):
            raise ValueError("allowed_configuration_digests must be an array")
        data["allowed_configuration_digests"] = tuple(data["allowed_configuration_digests"])
        return cls(**data)

    def to_dict(self) -> dict[str, Any]:
        return {"producer_id": self.producer_id, "implementation_id": self.implementation_id, "implementation_digest": self.implementation_digest, "allowed_configuration_digests": list(self.allowed_configuration_digests), "artifact_schema_version": self.artifact_schema_version, "status": self.status}


@dataclass(frozen=True)
class IssuerRegistryEntry:
    issuer_id: str
    roles: tuple[str, ...]
    allowed_policy_config_digests: tuple[str, ...]
    status: str

    _FIELDS = ("issuer_id", "roles", "allowed_policy_config_digests", "status")

    def __post_init__(self) -> None:
        _identity(self.issuer_id, "issuer_id")
        if not isinstance(self.roles, tuple) or not self.roles or self.roles != tuple(sorted(set(self.roles))):
            raise ValueError("roles must be a non-empty sorted unique tuple")
        if not set(self.roles) <= {POLICY_ROLE, RECEIPT_ROLE}:
            raise ValueError("roles contains an unknown issuer role")
        _sorted_unique_digests(self.allowed_policy_config_digests, "allowed_policy_config_digests")
        if POLICY_ROLE not in self.roles and self.allowed_policy_config_digests:
            raise ValueError("allowed_policy_config_digests must be empty without policy role")
        if self.status not in {"ACCEPTED", "REVOKED"}:
            raise ValueError("status must be ACCEPTED or REVOKED")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "IssuerRegistryEntry":
        data = _closed_dict(value, cls._FIELDS, record="IssuerRegistryEntry")
        if not isinstance(data["roles"], list) or not isinstance(data["allowed_policy_config_digests"], list):
            raise ValueError("roles and allowed_policy_config_digests must be arrays")
        data["roles"] = tuple(data["roles"])
        data["allowed_policy_config_digests"] = tuple(data["allowed_policy_config_digests"])
        return cls(**data)

    def to_dict(self) -> dict[str, Any]:
        return {"issuer_id": self.issuer_id, "roles": list(self.roles), "allowed_policy_config_digests": list(self.allowed_policy_config_digests), "status": self.status}


def _sorted_unique_digests(values: tuple[str, ...], field: str) -> None:
    if not isinstance(values, tuple):
        raise ValueError(f"{field} must be an immutable tuple")
    for value in values:
        _sha256(value, field)
    if values != tuple(sorted(set(values))):
        raise ValueError(f"{field} must be sorted and unique")


@dataclass(frozen=True)
class RevocationRecord:
    schema_version: str
    revocation_id: str
    decision_id: str
    decision_digest: str
    issuer_id: str
    revoked_at: str
    reason_code: str
    revocation_digest: str

    _FIELDS = ("schema_version", "revocation_id", "decision_id", "decision_digest", "issuer_id", "revoked_at", "reason_code", "revocation_digest")

    def __post_init__(self) -> None:
        if self.schema_version != REVOCATION_SCHEMA:
            raise ValueError("schema_version mismatch")
        _authority_id(self.revocation_id, "policy-revocation", "revocation_id")
        _authority_id(self.decision_id, "scope-policy", "decision_id")
        _sha256(self.decision_digest, "decision_digest")
        _identity(self.issuer_id, "issuer_id")
        _timestamp(self.revoked_at, "revoked_at")
        if self.reason_code not in REVOCATION_REASONS:
            raise ValueError("reason_code is not a closed revocation reason")
        if canonical_digest({name: getattr(self, name) for name in self._FIELDS if name != "revocation_digest"}) != self.revocation_digest:
            raise ValueError("revocation_digest does not match canonical body")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "RevocationRecord":
        return cls(**_closed_dict(value, cls._FIELDS, record="RevocationRecord", digest_field="revocation_digest"))

    def to_dict(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in self._FIELDS}


def _record_value(record: Any) -> dict[str, Any]:
    if not hasattr(record, "to_dict"):
        raise TypeError("record must be a frozen contract value")
    return record.to_dict()


def completed_attempt_body(record: CompletedEnumerationAttempt) -> dict[str, Any]:
    return record_body(_record_value(record), "attempt_digest")


def completed_attempt_digest(record: CompletedEnumerationAttempt) -> str:
    return canonical_digest(completed_attempt_body(record))


def policy_decision_body(record: ScopePolicyDecision) -> dict[str, Any]:
    return record_body(_record_value(record), "decision_digest")


def policy_decision_digest(record: ScopePolicyDecision) -> str:
    return canonical_digest(policy_decision_body(record))


def completed_receipt_body(record: CompletedEnumerationReceipt) -> dict[str, Any]:
    return record_body(_record_value(record), "receipt_digest")


def completed_receipt_digest(record: CompletedEnumerationReceipt) -> str:
    return canonical_digest(completed_receipt_body(record))


def completed_artifact_body(record: CompletedEnumerationArtifact) -> dict[str, Any]:
    if not isinstance(record, CompletedEnumerationArtifact):
        raise TypeError("record must be CompletedEnumerationArtifact")
    return record.to_dict()


def completed_artifact_payload_digest(record: CompletedEnumerationArtifact) -> str:
    return canonical_digest(completed_artifact_body(record))


def enumeration_artifact_envelope_digest(envelope: EnumerationArtifactEnvelope) -> str:
    if not isinstance(envelope, EnumerationArtifactEnvelope):
        raise TypeError("envelope must be EnumerationArtifactEnvelope")
    return canonical_digest(envelope.to_dict())


def enumeration_artifact_ref(envelope: EnumerationArtifactEnvelope) -> EnumerationArtifactRef:
    digest = enumeration_artifact_envelope_digest(envelope)
    return EnumerationArtifactRef("c03-enumeration-artifact:sha256:" + digest, digest)


def validate_artifact_envelope_binding(
    artifact: CompletedEnumerationArtifact,
    envelope: EnumerationArtifactEnvelope,
    reference: EnumerationArtifactRef,
) -> None:
    if not isinstance(artifact, CompletedEnumerationArtifact) or not isinstance(envelope, EnumerationArtifactEnvelope) or not isinstance(reference, EnumerationArtifactRef):
        raise TypeError("artifact, envelope, and reference must be their closed contract values")
    if artifact.attempt_id != envelope.attempt_id:
        raise ValueError("artifact and envelope attempt binding mismatch")
    if completed_artifact_payload_digest(artifact) != envelope.payload_digest:
        raise ValueError("envelope payload_digest does not match completed artifact")
    if enumeration_artifact_ref(envelope) != reference:
        raise ValueError("artifact reference does not content-address the envelope")


def validate_attempt_artifact_binding(attempt: CompletedEnumerationAttempt, artifact: CompletedEnumerationArtifact) -> None:
    if not isinstance(attempt, CompletedEnumerationAttempt) or not isinstance(artifact, CompletedEnumerationArtifact):
        raise TypeError("attempt and artifact must be their closed contract values")
    expected = {
        "attempt_id": attempt.attempt_id,
        "source_scope_id": attempt.source_scope_id,
        "scope_definition_digest": attempt.scope_definition_digest,
        "source_view_ref": attempt.source_view_ref,
        "source_view_digest": attempt.source_view_digest,
        "snapshot_revision_id": attempt.snapshot_revision_id,
        "enumeration_status": attempt.state,
        "entry_count": attempt.entry_count,
        "entry_set_digest": attempt.entry_set_digest,
        "producer_id": attempt.producer_id,
        "configuration_digest": attempt.configuration_digest,
        "scope_policy_decision_ref": attempt.scope_policy_decision_ref,
        "scope_policy_decision_digest": attempt.scope_policy_decision_digest,
    }
    if any(getattr(artifact, name) != value for name, value in expected.items()):
        raise ValueError("attempt and artifact binding mismatch")


def revocation_record_body(record: RevocationRecord) -> dict[str, Any]:
    if not isinstance(record, RevocationRecord):
        raise TypeError("record must be RevocationRecord")
    return record_body(_record_value(record), "revocation_digest")


def revocation_record_digest(record: RevocationRecord) -> str:
    return canonical_digest(revocation_record_body(record))


def producer_registry_entry_body(entry: ProducerRegistryEntry | Mapping[str, Any]) -> dict[str, Any]:
    value = entry.to_dict() if isinstance(entry, ProducerRegistryEntry) else _closed_dict(entry, ProducerRegistryEntry._FIELDS, record="ProducerRegistryEntry")
    if not isinstance(value["allowed_configuration_digests"], (list, tuple)):
        raise ValueError("allowed_configuration_digests must be an array")
    value["allowed_configuration_digests"] = list(value["allowed_configuration_digests"])
    ProducerRegistryEntry.from_dict(value)
    return value


def issuer_registry_entry_body(entry: IssuerRegistryEntry | Mapping[str, Any]) -> dict[str, Any]:
    value = entry.to_dict() if isinstance(entry, IssuerRegistryEntry) else _closed_dict(entry, IssuerRegistryEntry._FIELDS, record="IssuerRegistryEntry")
    if not isinstance(value["roles"], (list, tuple)) or not isinstance(value["allowed_policy_config_digests"], (list, tuple)):
        raise ValueError("issuer role and digest fields must be arrays")
    value["roles"] = list(value["roles"])
    value["allowed_policy_config_digests"] = list(value["allowed_policy_config_digests"])
    IssuerRegistryEntry.from_dict(value)
    return value


def producer_registry_entry_digest(entry: ProducerRegistryEntry | Mapping[str, Any]) -> str:
    return canonical_digest(producer_registry_entry_body(entry))


def issuer_registry_entry_digest(entry: IssuerRegistryEntry | Mapping[str, Any]) -> str:
    return canonical_digest(issuer_registry_entry_body(entry))


def registry_body(*, registry_generation: int, producers: tuple[ProducerRegistryEntry, ...], issuers: tuple[IssuerRegistryEntry, ...]) -> dict[str, Any]:
    if isinstance(registry_generation, bool) or not isinstance(registry_generation, int) or not 1 <= registry_generation <= _MAX_COUNT:
        raise ValueError("registry_generation must be a positive signed-63-bit integer")
    if not isinstance(producers, tuple) or not isinstance(issuers, tuple):
        raise ValueError("registry producer and issuer collections must be immutable tuples")
    producer_bodies = [producer_registry_entry_body(item) for item in producers]
    issuer_bodies = [issuer_registry_entry_body(item) for item in issuers]
    producer_ids = [item["producer_id"] for item in producer_bodies]
    issuer_ids = [item["issuer_id"] for item in issuer_bodies]
    if producer_ids != sorted(set(producer_ids)) or issuer_ids != sorted(set(issuer_ids)):
        raise ValueError("registry entries must be identity-sorted and unique")
    return {
        "schema_version": "vip_fvs.enumeration_trust_registry.v1",
        "registry_generation": registry_generation,
        "producers": producer_bodies,
        "issuers": issuer_bodies,
    }


def registry_digest(*, registry_generation: int, producers: tuple[ProducerRegistryEntry, ...], issuers: tuple[IssuerRegistryEntry, ...]) -> str:
    return canonical_digest(registry_body(registry_generation=registry_generation, producers=producers, issuers=issuers))


def scope_definition_body(*, source_scope_id: str, source_adapter_id: str, adapter_definition_digest: str) -> dict[str, Any]:
    _exact_scope(source_scope_id, "source_scope_id")
    _identity(source_adapter_id, "source_adapter_id")
    _sha256(adapter_definition_digest, "adapter_definition_digest")
    return {"schema_version": "vip_fvs.source_scope_definition.v1", "source_scope_id": source_scope_id, "source_adapter_id": source_adapter_id, "adapter_definition_digest": adapter_definition_digest}


def scope_definition_digest(*, source_scope_id: str, source_adapter_id: str, adapter_definition_digest: str) -> str:
    return canonical_digest(scope_definition_body(source_scope_id=source_scope_id, source_adapter_id=source_adapter_id, adapter_definition_digest=adapter_definition_digest))


def source_view_body(*, source_scope_id: str, scope_definition_digest: str, source_adapter_id: str, source_view_ref: str, source_view_descriptor_digest: str) -> dict[str, Any]:
    _exact_scope(source_scope_id, "source_scope_id")
    _sha256(scope_definition_digest, "scope_definition_digest")
    _identity(source_adapter_id, "source_adapter_id")
    _opaque(source_view_ref, "source_view_ref")
    _sha256(source_view_descriptor_digest, "source_view_descriptor_digest")
    return {"schema_version": "vip_fvs.source_view.v1", "source_scope_id": source_scope_id, "scope_definition_digest": scope_definition_digest, "source_adapter_id": source_adapter_id, "source_view_ref": source_view_ref, "source_view_descriptor_digest": source_view_descriptor_digest}


def source_view_digest(**kwargs: str) -> str:
    return canonical_digest(source_view_body(**kwargs))


def _mapping_value(value: Any, field: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field} must be a mapping")
    return value


def configuration_body(configuration: Mapping[str, Any]) -> dict[str, Any]:
    return {"schema_version": "vip_fvs.enumeration_configuration.v1", "configuration": _mapping_value(configuration, "configuration")}


def configuration_digest(configuration: Mapping[str, Any]) -> str:
    return canonical_digest(configuration_body(configuration))


def policy_configuration_digest(configuration: Mapping[str, Any]) -> str:
    _mapping_value(configuration, "configuration")
    return canonical_digest({"schema_version": "vip_fvs.scope_enumeration_policy_config.v1", "configuration": configuration})


def adapter_definition_digest(definition: Mapping[str, Any]) -> str:
    _mapping_value(definition, "definition")
    return canonical_digest({"schema_version": "vip_fvs.source_adapter_scope_definition.v1", "definition": definition})


def source_view_descriptor_digest(descriptor: Mapping[str, Any]) -> str:
    _mapping_value(descriptor, "descriptor")
    return canonical_digest({"schema_version": "vip_fvs.source_view_descriptor.v1", "descriptor": descriptor})


def entry_set_digest_for_entries(entries: tuple[Any, ...]) -> str:
    """Hash the legacy manifest projection; callers must never pass an empty list."""
    if not isinstance(entries, tuple) or not entries or any(type(entry) is not SourceManifestEntry for entry in entries):
        raise ValueError("entry set requires a non-empty manifest entry tuple")
    revisions = [entry.revision_id for entry in entries]
    locators = [str(entry.source_path) for entry in entries]
    if len(set(revisions)) != len(revisions) or len(set(locators)) != len(locators):
        raise ValueError("entry set contains duplicate source members")
    if entries != tuple(sorted(entries, key=lambda entry: (entry.revision_id.encode("utf-8"), str(entry.source_path).encode("utf-8")))):
        raise ValueError("entry set is not in canonical manifest order")
    body = _manifest_body(entries)
    return hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest()


def manifest_entry_set_digest(manifest: MultiSourceManifest) -> str:
    if not isinstance(manifest, MultiSourceManifest):
        raise TypeError("manifest must be MultiSourceManifest")
    expected = hashlib.sha256(_canonical_manifest_bytes(_manifest_body(manifest.entries))).hexdigest()
    if manifest.manifest_digest != expected:
        raise ValueError("manifest digest mismatch")
    return expected


def validate_entry_set_binding(manifest: MultiSourceManifest | None, *, entry_set_digest: str, entry_count: int) -> None:
    """Validate either an existing populated manifest or the separate EMPTY form."""
    _sha256(entry_set_digest, "entry_set_digest")
    _count(entry_count)
    if manifest is None:
        if entry_count != 0 or entry_set_digest != _EMPTY_ENTRY_SET_DIGEST:
            raise ValueError("EMPTY entry set requires count zero and the canonical empty commitment")
        return
    if not isinstance(manifest, MultiSourceManifest):
        raise TypeError("populated entry set requires MultiSourceManifest")
    if entry_count != len(manifest.entries) or entry_count <= 0:
        raise ValueError("populated entry count must equal the exact positive manifest entry count")
    if entry_set_digest != manifest_entry_set_digest(manifest):
        raise ValueError("populated entry-set digest must equal the unchanged manifest digest")


def empty_entry_set_digest() -> str:
    """Return the zero-entry commitment without constructing an empty manifest."""
    return _EMPTY_ENTRY_SET_DIGEST


def validate_attempt_policy_binding(attempt: CompletedEnumerationAttempt, decision: ScopePolicyDecision) -> None:
    """Require exact scope-definition and source-view equality across records."""
    if not isinstance(attempt, CompletedEnumerationAttempt) or not isinstance(decision, ScopePolicyDecision):
        raise TypeError("attempt and decision must be their closed contract values")
    fields_to_match = ("source_scope_id", "scope_definition_digest", "source_view_ref", "source_view_digest")
    if any(getattr(attempt, name) != getattr(decision, name) for name in fields_to_match):
        raise ValueError("attempt and policy scope/view binding mismatch")
    if attempt.scope_policy_decision_ref != decision.decision_id or attempt.scope_policy_decision_digest != decision.decision_digest:
        raise ValueError("attempt and policy decision reference/digest mismatch")


def validate_receipt_bindings(attempt: CompletedEnumerationAttempt, decision: ScopePolicyDecision, receipt: CompletedEnumerationReceipt) -> None:
    """Check the closed value tuple without treating it as authenticated evidence."""
    validate_attempt_policy_binding(attempt, decision)
    if not isinstance(receipt, CompletedEnumerationReceipt):
        raise TypeError("receipt must be CompletedEnumerationReceipt")
    expected = {
        "attempt_id": attempt.attempt_id,
        "source_scope_id": attempt.source_scope_id,
        "scope_definition_digest": attempt.scope_definition_digest,
        "source_view_ref": attempt.source_view_ref,
        "source_view_digest": attempt.source_view_digest,
        "snapshot_revision_id": attempt.snapshot_revision_id,
        "enumeration_status": attempt.state,
        "entry_set_digest": attempt.entry_set_digest,
        "entry_count": attempt.entry_count,
        "enumeration_artifact_ref": attempt.enumeration_artifact_ref,
        "enumeration_artifact_digest": attempt.enumeration_artifact_digest,
        "scope_policy_decision_ref": decision.decision_id,
        "scope_policy_decision_digest": decision.decision_digest,
        "producer_id": attempt.producer_id,
        "configuration_digest": attempt.configuration_digest,
        "scope_policy_issuer_id": decision.issuer_id,
    }
    if any(getattr(receipt, key) != value for key, value in expected.items()):
        raise ValueError("attempt, policy, and receipt binding mismatch")


def validate_revocation_binding(decision: ScopePolicyDecision, revocation: RevocationRecord) -> None:
    if not isinstance(decision, ScopePolicyDecision) or not isinstance(revocation, RevocationRecord):
        raise TypeError("decision and revocation must be closed contract values")
    if revocation.decision_id != decision.decision_id or revocation.decision_digest != decision.decision_digest:
        raise ValueError("revocation decision binding mismatch")
    if _timestamp(revocation.revoked_at, "revoked_at") < _timestamp(decision.issued_at, "issued_at"):
        raise ValueError("revoked_at cannot precede issued_at")


def create_once_bytes(existing: Any, proposed: Any) -> bytes:
    """Return identical canonical record bytes or reject ID reuse/conflict."""
    left = _record_value(existing)
    right = _record_value(proposed)
    if type(existing) is not type(proposed):
        raise ValueError("ambiguous create-once identity")
    identity_name = next((name for name in ("attempt_id", "decision_id", "receipt_id", "revocation_id") if name in left and name in right), None)
    if identity_name is None or left[identity_name] != right[identity_name]:
        raise ValueError("ambiguous create-once identity")
    left_bytes = canonical_json_bytes(left)
    right_bytes = canonical_json_bytes(right)
    if left_bytes != right_bytes:
        raise ValueError("IDENTITY_PAYLOAD_CONFLICT")
    return left_bytes
