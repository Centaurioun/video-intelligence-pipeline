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
    if not isinstance(value, str) or not value or "\x00" in value:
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


@dataclass(frozen=True)
class DiscoverMember:
    occurrence_id: str
    root: str
    relative_locator: str
    custody_ref: str

    def __post_init__(self) -> None:
        for name in ("occurrence_id", "root", "relative_locator", "custody_ref"):
            _text(getattr(self, name), name)
        locator = self.relative_locator
        if locator.startswith("/") or "\\" in locator or "://" in locator or any(p in ("", ".", "..") for p in locator.split("/")):
            raise GrantContractError("relative_locator must be a literal, non-traversing relative locator")

    def to_dict(self) -> dict[str, str]:
        return {"occurrence_id": self.occurrence_id, "root": self.root, "relative_locator": self.relative_locator, "custody_ref": self.custody_ref}


@dataclass(frozen=True)
class DiscoverScope:
    proposal_digest: str
    members: tuple[DiscoverMember, ...]

    def __post_init__(self) -> None:
        if not _HEX.fullmatch(self.proposal_digest):
            raise GrantContractError("proposal_digest must be lowercase SHA-256 hex")
        if not isinstance(self.members, tuple) or not self.members:
            raise GrantContractError("members must be a non-empty ordered tuple")
        ids = tuple(x.occurrence_id for x in self.members)
        if len(set(ids)) != len(ids):
            raise GrantContractError("member occurrence ids must be unique")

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
        if not _HEX.fullmatch(self.manifest_digest):
            raise GrantContractError("manifest_digest must be lowercase SHA-256 hex")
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
        if not _HEX.fullmatch(self.generation_digest):
            raise GrantContractError("generation_digest must be lowercase SHA-256 hex")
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
        if self.schema_version != _SCHEMA or self.signature_domain != _DOMAIN:
            raise GrantContractError("unsupported schema version or signature domain")
        for field in ("grant_id", "issuer_ref", "retention_scope"):
            _text(getattr(self, field), field)
        if not _HEX.fullmatch(self.issuer_fingerprint):
            raise GrantContractError("issuer_fingerprint must be lowercase SHA-256 hex")
        _timestamp(self.issued_at, "issued_at")
        _timestamp(self.expires_at, "expires_at")
        if self.expires_at <= self.issued_at:
            raise GrantContractError("expires_at must follow issued_at")
        if self.purpose not in _PURPOSE_OPS or self.scope.__class__ is not _PURPOSE_SCOPE[self.purpose]:
            raise GrantContractError("purpose and typed scope do not match")
        if self.operations != _PURPOSE_OPS[self.purpose]:
            raise GrantContractError("operations do not match exact purpose permissions")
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


def _scope_from_dict(purpose: str, obj: Any) -> Any:
    if not isinstance(obj, dict):
        raise GrantContractError("scope must be an object")
    if purpose == "DISCOVER":
        if set(obj) != {"proposal_digest", "members"} or not isinstance(obj["members"], list):
            raise GrantContractError("invalid DISCOVER scope fields")
        members = []
        for member in obj["members"]:
            if not isinstance(member, dict) or set(member) != {"occurrence_id", "root", "relative_locator", "custody_ref"}:
                raise GrantContractError("invalid DISCOVER member fields")
            members.append(DiscoverMember(**member))
        return DiscoverScope(obj["proposal_digest"], tuple(members))
    fields = {"PROCESS": {"manifest_digest", "revision_scope", "attempt_id", "generation_id", "model_id", "processor_id", "semantic_space_id", "output_scope"}, "CACHE_READ": {"generation_id", "generation_digest", "revision_scope"}, "PROJECTION_READ": {"generation_id", "generation_digest", "revision_scope", "projection_scope"}}[purpose]
    if set(obj) != fields:
        raise GrantContractError(f"invalid {purpose} scope fields")
    kwargs = dict(obj)
    for field in ("revision_scope", "output_scope", "projection_scope"):
        if field in kwargs:
            if not isinstance(kwargs[field], list):
                raise GrantContractError(f"{field} must be an array")
            kwargs[field] = tuple(kwargs[field])
    return _PURPOSE_SCOPE[purpose](**kwargs)


def _payload_from_dict(obj: Any) -> GrantPayload:
    fields = {"schema_version", "signature_domain", "grant_id", "issuer_ref", "issuer_fingerprint", "issued_at", "expires_at", "purpose", "operations", "artifact_types", "boundary", "retention_scope", "scope"}
    if not isinstance(obj, dict) or set(obj) != fields:
        raise GrantContractError("invalid payload fields")
    purpose = obj.get("purpose")
    if purpose not in _PURPOSE_SCOPE:
        raise GrantContractError("unsupported grant purpose")
    kwargs = dict(obj)
    for field in ("operations", "artifact_types"):
        if not isinstance(kwargs[field], list):
            raise GrantContractError(f"{field} must be an array")
        kwargs[field] = tuple(kwargs[field])
    kwargs["scope"] = _scope_from_dict(purpose, kwargs["scope"])
    return GrantPayload(**kwargs)


def parse_envelope(raw: bytes) -> GrantEnvelope:
    if not isinstance(raw, bytes):
        raise GrantContractError("envelope must be bytes")
    try:
        doc = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_object, parse_constant=lambda value: (_ for _ in ()).throw(GrantContractError(f"invalid constant {value}")))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise GrantContractError("invalid UTF-8 JSON envelope") from exc
    if not isinstance(doc, dict) or set(doc) != {"algorithm", "payload", "signature"}:
        raise GrantContractError("invalid envelope fields")
    if doc["algorithm"] != ALGORITHM:
        raise GrantContractError("unsupported signature algorithm")
    if not isinstance(doc["signature"], str):
        raise GrantContractError("signature must be base64 text")
    try:
        signature = base64.b64decode(doc["signature"], validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise GrantContractError("invalid signature encoding") from exc
    env = GrantEnvelope(ALGORITHM, _payload_from_dict(doc["payload"]), signature)
    if env.to_bytes() != raw:
        raise GrantContractError("envelope is not canonical JSON")
    return env
