"""Canonical, exact-scoped grant envelopes for the local source authority."""
from __future__ import annotations

from dataclasses import dataclass
import base64
import hashlib
import json
import re
from typing import Any

from gate0.canonical_json import canonical_bytes

ALGORITHM = "ECDSA_P256_SHA256"
SIGNING_DOMAIN_PREFIX = b"VIP-SOURCE-AUTHORITY-GRANT/v1\x00"
_SCHEMA = "vip_fvs.source_authority.grant.v1"
_DOMAIN = "vip-source-authority/grant/v1"
_HEX = re.compile(r"^[0-9a-f]{64}$")
_TIME = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


class GrantContractError(ValueError):
    """Malformed, unsupported, or noncanonical grant data."""


def _text(value: str, label: str) -> None:
    if not isinstance(value, str):
        raise GrantContractError(f"{label} must be non-empty text")
    if not value or "\x00" in value:
        raise GrantContractError(f"{label} must be non-empty text")
    try:
        value.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise GrantContractError(f"{label} is not valid UTF-8 text") from exc


def _timestamp(value: str, label: str) -> None:
    if not isinstance(value, str) or not _TIME.fullmatch(value):
        raise GrantContractError(f"{label} must be canonical UTC seconds")
    from datetime import datetime
    try:
        if datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").strftime("%Y-%m-%dT%H:%M:%SZ") != value:
            raise ValueError(value)
    except ValueError as exc:
        raise GrantContractError(f"{label} is invalid") from exc


def _unique_tuple(values: tuple[str, ...], label: str) -> None:
    if not isinstance(values, tuple) or not values:
        raise GrantContractError(f"{label} must be a non-empty tuple")
    for value in values:
        _text(value, label)
    if len(set(values)) != len(values):
        raise GrantContractError(f"{label} values must be unique")


def _valid_relative_locator(value: str) -> bool:
    parts = value.split("/")
    return not value.startswith("/") and "\\" not in value and "://" not in value and all(part not in ("", ".", "..") for part in parts)


@dataclass(frozen=True)
class DiscoverMember:
    occurrence_id: str
    root: str
    relative_locator: str
    custody_ref: str

    def __post_init__(self) -> None:
        for name in ("occurrence_id", "root", "relative_locator", "custody_ref"):
            _text(getattr(self, name), name)
        if not _valid_relative_locator(self.relative_locator):
            raise GrantContractError("relative_locator must be a literal, non-traversing relative locator")

    def to_dict(self) -> dict[str, str]:
        return {"occurrence_id": self.occurrence_id, "root": self.root, "relative_locator": self.relative_locator, "custody_ref": self.custody_ref}


@dataclass(frozen=True)
class DiscoverScope:
    proposal_digest: str
    members: tuple[DiscoverMember, ...]

    def __post_init__(self) -> None:
        _validate_discover_scope(self.proposal_digest, self.members)

    def to_dict(self) -> dict[str, Any]:
        return {"proposal_digest": self.proposal_digest, "members": [x.to_dict() for x in self.members]}


@dataclass(frozen=True)
class ProcessScope:
    manifest_digest: str
    revision_scope: tuple[str, ...]
    attempt_id: str
    generation_id: str
    model_id: str
    processor_id: str
    semantic_space_id: str
    output_scope: tuple[str, ...]

    def __post_init__(self) -> None:
        _validate_sha256(self.manifest_digest, "manifest_digest")
        for field in ("revision_scope", "output_scope"):
            _unique_tuple(getattr(self, field), field)
        for field in ("attempt_id", "generation_id", "model_id", "processor_id", "semantic_space_id"):
            _text(getattr(self, field), field)

    def to_dict(self) -> dict[str, Any]:
        return {"manifest_digest": self.manifest_digest, "revision_scope": list(self.revision_scope), "attempt_id": self.attempt_id, "generation_id": self.generation_id, "model_id": self.model_id, "processor_id": self.processor_id, "semantic_space_id": self.semantic_space_id, "output_scope": list(self.output_scope)}


@dataclass(frozen=True)
class CacheReadScope:
    generation_id: str
    generation_digest: str
    revision_scope: tuple[str, ...]

    def __post_init__(self) -> None:
        _text(self.generation_id, "generation_id")
        _validate_sha256(self.generation_digest, "generation_digest")
        _unique_tuple(self.revision_scope, "revision_scope")

    def to_dict(self) -> dict[str, Any]:
        return {"generation_id": self.generation_id, "generation_digest": self.generation_digest, "revision_scope": list(self.revision_scope)}


@dataclass(frozen=True)
class ProjectionReadScope(CacheReadScope):
    projection_scope: tuple[str, ...]

    def __post_init__(self) -> None:
        super().__post_init__()
        _unique_tuple(self.projection_scope, "projection_scope")

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "projection_scope": list(self.projection_scope)}


_PURPOSE_OPS = {"DISCOVER": ("DISCOVER", "HASH", "PROBE"), "PROCESS": ("PROCESS",), "CACHE_READ": ("CACHE_READ",), "PROJECTION_READ": ("PROJECTION_READ",)}
_PURPOSE_SCOPE = {"DISCOVER": DiscoverScope, "PROCESS": ProcessScope, "CACHE_READ": CacheReadScope, "PROJECTION_READ": ProjectionReadScope}


def _validate_payload_identity(payload: GrantPayload) -> None:
    _validate_schema_domain(payload.schema_version, payload.signature_domain)
    for field in ("grant_id", "issuer_ref", "retention_scope"):
        _text(getattr(payload, field), field)
    _validate_issuer_fingerprint(payload.issuer_fingerprint)
    _validate_grant_times(payload.issued_at, payload.expires_at)


def _validate_schema_domain(schema_version: str, signature_domain: str) -> None:
    if schema_version != _SCHEMA or signature_domain != _DOMAIN:
        raise GrantContractError("unsupported schema version or signature domain")


def _validate_issuer_fingerprint(fingerprint: str) -> None:
    if not isinstance(fingerprint, str) or not _HEX.fullmatch(fingerprint):
        raise GrantContractError("issuer_fingerprint must be lowercase SHA-256 hex")


def _validate_grant_times(issued_at: str, expires_at: str) -> None:
    _timestamp(issued_at, "issued_at")
    _timestamp(expires_at, "expires_at")
    if expires_at <= issued_at:
        raise GrantContractError("expires_at must follow issued_at")


def _validate_discover_scope(proposal_digest: str, members: tuple[DiscoverMember, ...]) -> None:
    _validate_proposal_digest(proposal_digest)
    _validate_discover_members(members)


def _validate_proposal_digest(value: str) -> None:
    _validate_sha256(value, "proposal_digest")


def _validate_sha256(value: str, label: str) -> None:
    if not isinstance(value, str) or not _HEX.fullmatch(value):
        raise GrantContractError(f"{label} must be lowercase SHA-256 hex")


def _validate_discover_members(members: tuple[DiscoverMember, ...]) -> None:
    _require_discover_member_values(members)
    _require_unique_occurrences(members)


def _require_discover_member_values(members: tuple[DiscoverMember, ...]) -> None:
    if not isinstance(members, tuple) or not members:
        raise GrantContractError("members must be a non-empty ordered tuple")
    if any(not isinstance(member, DiscoverMember) for member in members):
        raise GrantContractError("members must contain only DiscoverMember values")


def _require_unique_occurrences(members: tuple[DiscoverMember, ...]) -> None:
    occurrence_ids = tuple(member.occurrence_id for member in members)
    if len(set(occurrence_ids)) != len(occurrence_ids):
        raise GrantContractError("member occurrence ids must be unique")


def _validate_payload_permissions(payload: GrantPayload) -> None:
    if not isinstance(payload.purpose, str) or payload.purpose not in _PURPOSE_OPS:
        raise GrantContractError("unsupported grant purpose")
    if type(payload.scope) is not _PURPOSE_SCOPE[payload.purpose]:
        raise GrantContractError("purpose and typed scope do not match")
    if payload.operations != _PURPOSE_OPS[payload.purpose]:
        raise GrantContractError("operations do not match exact purpose permissions")


@dataclass(frozen=True)
class GrantPayload:
    schema_version: str
    signature_domain: str
    grant_id: str
    issuer_ref: str
    issuer_fingerprint: str
    issued_at: str
    expires_at: str
    purpose: str
    operations: tuple[str, ...]
    artifact_types: tuple[str, ...]
    boundary: str
    retention_scope: str
    scope: DiscoverScope | ProcessScope | CacheReadScope | ProjectionReadScope

    def __post_init__(self) -> None:
        _validate_payload_identity(self)
        _validate_payload_permissions(self)
        _unique_tuple(self.artifact_types, "artifact_types")
        if self.boundary != "LOCAL_ONLY":
            raise GrantContractError("only LOCAL_ONLY grants are supported")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": self.schema_version, "signature_domain": self.signature_domain, "grant_id": self.grant_id, "issuer_ref": self.issuer_ref, "issuer_fingerprint": self.issuer_fingerprint, "issued_at": self.issued_at, "expires_at": self.expires_at, "purpose": self.purpose, "operations": list(self.operations), "artifact_types": list(self.artifact_types), "boundary": self.boundary, "retention_scope": self.retention_scope, "scope": self.scope.to_dict()}

    def to_signing_bytes(self) -> bytes:
        return SIGNING_DOMAIN_PREFIX + canonical_bytes(self.to_dict())


@dataclass(frozen=True)
class GrantEnvelope:
    algorithm: str
    payload: GrantPayload
    signature: bytes

    def __post_init__(self) -> None:
        if self.algorithm != ALGORITHM:
            raise GrantContractError("unsupported signature algorithm")
        if not isinstance(self.signature, bytes) or not self.signature:
            raise GrantContractError("signature must be non-empty bytes")

    def to_bytes(self) -> bytes:
        return canonical_bytes({"algorithm": self.algorithm, "payload": self.payload.to_dict(), "signature": base64.b64encode(self.signature).decode("ascii")})


@dataclass(frozen=True)
class ExpectedGrantScope:
    purpose: str
    operations: tuple[str, ...]
    artifact_types: tuple[str, ...]
    retention_scope: str
    scope: DiscoverScope | ProcessScope | CacheReadScope | ProjectionReadScope


@dataclass(frozen=True)
class TrustAnchor:
    issuer_ref: str
    fingerprint: str
    public_key: bytes


def fingerprint_public_key(public_key: bytes) -> str:
    if not isinstance(public_key, bytes) or not public_key:
        raise GrantContractError("public key must be non-empty bytes")
    return hashlib.sha256(b"VIP-SOURCE-AUTHORITY-KEY/v1\x00" + public_key).hexdigest()


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise GrantContractError(f"duplicate JSON field {key}")
        result[key] = value
    return result


def _discover_scope(obj: dict[str, Any]) -> DiscoverScope:
    if set(obj) != {"proposal_digest", "members"} or not isinstance(obj["members"], list):
        raise GrantContractError("invalid DISCOVER scope fields")
    members = []
    expected = {"occurrence_id", "root", "relative_locator", "custody_ref"}
    for member in obj["members"]:
        if not isinstance(member, dict) or set(member) != expected:
            raise GrantContractError("invalid DISCOVER member fields")
        members.append(DiscoverMember(**member))
    return DiscoverScope(obj["proposal_digest"], tuple(members))


_SCOPE_FIELDS = {
    "PROCESS": {"manifest_digest", "revision_scope", "attempt_id", "generation_id", "model_id", "processor_id", "semantic_space_id", "output_scope"},
    "CACHE_READ": {"generation_id", "generation_digest", "revision_scope"},
    "PROJECTION_READ": {"generation_id", "generation_digest", "revision_scope", "projection_scope"},
}


def _tuple_scope_fields(values: dict[str, Any]) -> dict[str, Any]:
    for field in ("revision_scope", "output_scope", "projection_scope"):
        if field in values:
            if not isinstance(values[field], list):
                raise GrantContractError(f"{field} must be an array")
            values[field] = tuple(values[field])
    return values


def _scope_from_dict(purpose: str, obj: Any) -> Any:
    if not isinstance(obj, dict):
        raise GrantContractError("scope must be an object")
    if purpose == "DISCOVER":
        return _discover_scope(obj)
    if set(obj) != _SCOPE_FIELDS[purpose]:
        raise GrantContractError(f"invalid {purpose} scope fields")
    return _PURPOSE_SCOPE[purpose](**_tuple_scope_fields(dict(obj)))


def _payload_from_dict(obj: Any) -> GrantPayload:
    values = _require_payload_fields(obj)
    purpose = _require_purpose(values["purpose"])
    values = _payload_tuples(values)
    values["scope"] = _scope_from_dict(purpose, values["scope"])
    return GrantPayload(**values)


def _require_payload_fields(obj: Any) -> dict[str, Any]:
    if not isinstance(obj, dict) or set(obj) != _PAYLOAD_FIELDS:
        raise GrantContractError("invalid payload fields")
    return dict(obj)


def _require_purpose(value: Any) -> str:
    if not isinstance(value, str) or value not in _PURPOSE_SCOPE:
        raise GrantContractError("unsupported grant purpose")
    return value


def _payload_tuples(values: dict[str, Any]) -> dict[str, Any]:
    for field in ("operations", "artifact_types"):
        if not isinstance(values[field], list):
            raise GrantContractError(f"{field} must be an array")
        values[field] = tuple(values[field])
    return values


_PAYLOAD_FIELDS = {"schema_version", "signature_domain", "grant_id", "issuer_ref", "issuer_fingerprint", "issued_at", "expires_at", "purpose", "operations", "artifact_types", "boundary", "retention_scope", "scope"}


def _parse_json(raw: bytes) -> Any:
    try:
        def reject_constant(value: str) -> None:
            raise GrantContractError(f"invalid constant {value}")

        return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_object, parse_constant=reject_constant)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise GrantContractError("invalid UTF-8 JSON envelope") from exc


def _decode_signature(value: Any) -> bytes:
    if not isinstance(value, str):
        raise GrantContractError("signature must be base64 text")
    try:
        return base64.b64decode(value, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise GrantContractError("invalid signature encoding") from exc


def _validate_envelope_fields(doc: Any) -> dict[str, Any]:
    if not isinstance(doc, dict) or set(doc) != {"algorithm", "payload", "signature"}:
        raise GrantContractError("invalid envelope fields")
    if doc["algorithm"] != ALGORITHM:
        raise GrantContractError("unsupported signature algorithm")
    return doc


def _build_envelope(doc: dict[str, Any]) -> GrantEnvelope:
    payload = _payload_from_dict(doc["payload"])
    signature = _decode_signature(doc["signature"])
    return GrantEnvelope(ALGORITHM, payload, signature)


def parse_envelope(raw: bytes) -> GrantEnvelope:
    if not isinstance(raw, bytes):
        raise GrantContractError("envelope must be bytes")
    doc = _parse_json(raw)
    env = _build_envelope(_validate_envelope_fields(doc))
    if env.to_bytes() != raw:
        raise GrantContractError("envelope is not canonical JSON")
    return env
