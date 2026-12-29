"""Shared constants, seals, immutable models, and primitive validators for pilot authority."""
from __future__ import annotations

import base64
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import re
import sys
from types import MappingProxyType
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes
from vip_fvs.source_authority.contracts import ALGORITHM
from vip_fvs.source_authority.signature_check import TrustStore, resolve_anchor, verify_signature
from vip_fvs.source_authority.verification_policy import VerificationDenied, _parse_time

SCHEMA_VERSION = "vip_fvs.pilot_authority.v1"
SIGNATURE_DOMAIN_PREFIX = b"VIP-FVS-REAL-PILOT-AUTHORITY/v1\x00"
PILOT_PHASE_SCHEMA_VERSION = "vip_fvs.pilot_phase_authority.v2"
PILOT_PHASE_SIGNATURE_DOMAIN = b"VIP-FVS-PILOT-PHASE-AUTHORITY/v2\x00"
PILOT_OPERATIONAL_RELEASE_SCHEMA = "vip_fvs.pilot_operational_release.v1"
PILOT_OPERATIONAL_RELEASE_DOMAIN = b"VIP-FVS-PILOT-OPERATIONAL-RELEASE/v1\x00"
PILOT_OUTPUT_ATTESTATION_SCHEMA = "vip_fvs.pilot_output_attestation.v2"
PILOT_OUTPUT_ATTESTATION_DOMAIN = b"VIP-FVS-PILOT-OUTPUT-ATTESTATION/v1\x00"

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_SHA1_HEX = re.compile(r"^[0-9a-f]{40}$")
_ENVELOPE_FIELDS = frozenset({"algorithm", "payload", "signature"})

_VERIFIED_AUTHORITY_SEAL = object()
_VERIFIED_OPERATIONAL_RELEASE_SEAL = object()
_VERIFIED_OUTPUT_ATTESTATION_SEAL = object()

_FACADE_MODULE = "vip_fvs.pilot_authority"


def _facade_attr(name: str, default: Any) -> Any:
    """Resolve hookable symbols through the public facade when loaded."""
    module = sys.modules.get(_FACADE_MODULE)
    if module is None:
        return default
    return getattr(module, name, default)


class PilotAuthorityError(ValueError):
    """Malformed, untrusted, expired, revoked, or out-of-scope pilot authority."""


class PilotAuthorityUnavailable(RuntimeError):
    """A production signature verifier or current issuer status is unavailable."""


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PilotAuthorityError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise PilotAuthorityError(f"invalid JSON constant: {value}")


def _is_non_empty_clean_str(value: Any) -> bool:
    if type(value) is not str:
        return False
    return bool(value) and "\x00" not in value


def _text(value: Any, name: str) -> str:
    if not _is_non_empty_clean_str(value):
        raise PilotAuthorityError(f"{name} must be non-empty text")
    return value


def _is_sha256_hex(value: Any) -> bool:
    return type(value) is str and _DIGEST.fullmatch(value) is not None


def _is_sha1_hex(value: Any) -> bool:
    return type(value) is str and _SHA1_HEX.fullmatch(value) is not None


def _digest(value: Any, name: str) -> str:
    if not _is_sha256_hex(value):
        raise PilotAuthorityError(f"{name} must be lowercase SHA-256 hex")
    return value


def _deep_freeze(value: Any) -> Any:
    if type(value) is dict:
        return MappingProxyType({key: _deep_freeze(item) for key, item in value.items()})
    if type(value) is list:
        return tuple(_deep_freeze(item) for item in value)
    return value


def _deep_thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _deep_thaw(item) for key, item in value.items()}
    if type(value) in (tuple, list):
        return [_deep_thaw(item) for item in value]
    return value


def _plain_authority_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _plain_authority_value(item) for key, item in value.items()}
    if type(value) in (list, tuple):
        return [_plain_authority_value(item) for item in value]
    return value


def _has_non_str_keys(mapping: dict[Any, Any]) -> bool:
    return any(type(key) is not str for key in mapping)


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if type(value) is not dict or not value:
        raise PilotAuthorityError(f"{name} must be a non-empty object")
    if _has_non_str_keys(value):
        raise PilotAuthorityError(f"{name} must be a non-empty object")
    return _deep_freeze(value)


def _parse_time_hook(value: Any) -> Any:
    parser = _facade_attr("_parse_time", _parse_time)
    return parser(value)


def _resolve_pinned_now_utc(now: Any) -> datetime:
    """Resolve a verification clock value to a datetime for pinned trust checks."""
    if type(now) is datetime:
        return now
    try:
        return _parse_time_hook(now).replace(tzinfo=timezone.utc)
    except VerificationDenied as exc:
        raise PilotAuthorityError("invalid verification timestamp") from exc


def _canonical_bytes_hook(value: Any) -> bytes:
    serializer = _facade_attr("canonical_bytes", canonical_bytes)
    return serializer(value)


def _load_strict_json(raw: bytes) -> Any:
    decoded = raw.decode("utf-8", "strict")
    return json.loads(decoded, object_pairs_hook=_object, parse_constant=_reject_constant)


def _is_canonical_envelope_dict(doc: Any, raw: bytes) -> bool:
    if type(doc) is not dict or set(doc) != _ENVELOPE_FIELDS:
        return False
    return doc["algorithm"] == ALGORITHM and _canonical_bytes_hook(doc) == raw


def _is_canonical_non_empty_b64(decoded: bytes, encoded: str) -> bool:
    return bool(decoded) and base64.b64encode(decoded).decode("ascii") == encoded


def _decode_signature_bytes(encoded: Any) -> bytes:
    if type(encoded) is not str:
        raise PilotAuthorityError("signature must be base64 text")
    signature = base64.b64decode(encoded, validate=True)
    if not _is_canonical_non_empty_b64(signature, encoded):
        raise PilotAuthorityError("non-canonical signature encoding")
    return signature


@dataclass(frozen=True)
class _DomainSigningAdapter:
    issuer_ref: str
    issuer_fingerprint: str
    domain_prefix: bytes
    payload: Mapping[str, Any]

    def to_signing_bytes(self) -> bytes:
        return self.domain_prefix + _canonical_bytes_hook(dict(self.payload))


def _verify_domain_signature(
    trust_store: TrustStore,
    payload: Mapping[str, Any],
    domain_prefix: bytes,
    signature: bytes,
) -> None:
    adapter = _DomainSigningAdapter(
        issuer_ref=payload["issuer_ref"],
        issuer_fingerprint=payload["issuer_fingerprint"],
        domain_prefix=domain_prefix,
        payload=payload,
    )
    anchor_resolver = _facade_attr("resolve_anchor", resolve_anchor)
    signature_verifier = _facade_attr("verify_signature", verify_signature)
    anchor = anchor_resolver(adapter, trust_store)
    signature_verifier(trust_store.verifier, anchor, adapter, signature)


@dataclass(frozen=True)
class PilotBudgetSnapshot:
    authority_id: str
    authority_sha256: str
    limits: Mapping[str, Any]
    query_invocations: int
    asset_count: int
    window_count: int
    elapsed_seconds: float
    refusal_count: int
    refusal_reasons: tuple[str, ...]
    terminal: bool
    stop_reason: str | None


@dataclass(frozen=True)
class IssuerStatus:
    issuer_ref: str
    fingerprint: str
    status_ref: str
    status: str
    checked_at: str
    sequence: int | None = None
    authenticated_sha256: str | None = None
    config_sha256: str | None = None
    release_sha256: str | None = None
    attempt_id: str | None = None
    expires_at: str | None = None


@dataclass(frozen=True)
class PilotTrustSnapshot:
    """Caller-owned trust anchors and a current, independently obtained status snapshot."""

    trust_store: TrustStore
    issuer_status: Mapping[str, IssuerStatus]
    config_sha256: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.trust_store, TrustStore):
            raise TypeError("trust_store must be a source-authority TrustStore")
        object.__setattr__(self, "issuer_status", MappingProxyType(dict(self.issuer_status)))


def _trust_is_test_only(trust: PilotTrustSnapshot) -> bool:
    """Fail closed while operational issuer anchors remain caller-owned inputs."""
    del trust
    return True


@dataclass(frozen=True)
class VerifiedPilotOperationalRelease:
    """Verifier-issued one-run release; no constructor or free-form ref grants authority."""

    release_id: str
    digest: str
    envelope_bytes: bytes = field(repr=False, compare=False)
    payload: Mapping[str, Any]
    trust_snapshot: PilotTrustSnapshot = field(repr=False, compare=False)
    status_revalidator: Any = field(repr=False, compare=False)
    test_only: bool = False
    current_status: IssuerStatus | None = field(default=None, repr=False, compare=False)
    trust_config_sha256: str | None = field(default=None, repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _VERIFIED_OPERATIONAL_RELEASE_SEAL:
            raise TypeError("VerifiedPilotOperationalRelease is verifier-issued")
        if type(self.envelope_bytes) is not bytes:
            raise TypeError("VerifiedPilotOperationalRelease must retain signed envelope bytes")
        object.__setattr__(self, "payload", _deep_freeze(self.payload))


@dataclass(frozen=True)
class PilotBuildAuthority:
    """Closed pre-build scope that is independent of future index artifacts."""

    authority_id: str
    digest: str
    payload: Mapping[str, Any]
    run_budget: Any = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)
    test_only: bool = True
    trust_config_sha256: str | None = None
    envelope_bytes: bytes | None = field(default=None, repr=False, compare=False)
    expected_payload: Mapping[str, Any] | None = field(default=None, repr=False, compare=False)
    operational_release: VerifiedPilotOperationalRelease | None = field(
        default=None, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        if self._seal is not _VERIFIED_AUTHORITY_SEAL:
            raise TypeError("PilotBuildAuthority is verifier-issued")


@dataclass(frozen=True)
class PilotRetrievalAuthority:
    """Post-build scope bound to one verified build authority and pilot receipt."""

    authority_id: str
    digest: str
    build_authority_sha256: str
    payload: Mapping[str, Any]
    build_authority: PilotBuildAuthority = field(repr=False, compare=False)
    run_budget: Any = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)
    test_only: bool = True
    trust_config_sha256: str | None = None
    envelope_bytes: bytes | None = field(default=None, repr=False, compare=False)
    expected_payload: Mapping[str, Any] | None = field(default=None, repr=False, compare=False)
    operational_release: VerifiedPilotOperationalRelease | None = field(
        default=None, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        if self._seal is not _VERIFIED_AUTHORITY_SEAL:
            raise TypeError("PilotRetrievalAuthority is verifier-issued")


@dataclass(frozen=True)
class VerifiedPilotOutputAttestation:
    """Independent, pinned-role signed statement about one completed BUILD output."""

    attestation_id: str
    digest: str
    payload: Mapping[str, Any]
    envelope_bytes: bytes = field(repr=False, compare=False)
    operational_release: VerifiedPilotOperationalRelease = field(repr=False, compare=False)
    build_authority: PilotBuildAuthority = field(repr=False, compare=False)
    observed_output: object = field(repr=False, compare=False)
    trust_config_sha256: str
    expected_payload: Mapping[str, Any] = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _VERIFIED_OUTPUT_ATTESTATION_SEAL:
            raise TypeError("VerifiedPilotOutputAttestation is verifier-issued")
        object.__setattr__(self, "payload", _deep_freeze(self.payload))
        object.__setattr__(self, "expected_payload", _deep_freeze(self.expected_payload))


@dataclass(frozen=True)
class PilotAuthority:
    """Validated immutable envelope; ``digest`` is of the canonical signed payload."""

    authority_id: str
    issuer_ref: str
    issuer_fingerprint: str
    issued_at: str
    expires_at: str
    status_ref: str
    operation: str
    denied_operations: tuple[str, ...]
    corpus: Mapping[str, Any]
    queries: Mapping[str, Any]
    runtime: Mapping[str, Any]
    index: Mapping[str, Any]
    limits: Mapping[str, Any]
    handling: Mapping[str, Any]
    digest: str
    run_budget: Any = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _VERIFIED_AUTHORITY_SEAL:
            raise TypeError("PilotAuthority can only be issued by verify_pilot_authority")


for _exported_cls in (
    PilotAuthorityError,
    PilotAuthorityUnavailable,
    PilotBudgetSnapshot,
    IssuerStatus,
    PilotTrustSnapshot,
    VerifiedPilotOperationalRelease,
    PilotBuildAuthority,
    PilotRetrievalAuthority,
    VerifiedPilotOutputAttestation,
    PilotAuthority,
):
    _exported_cls.__module__ = _FACADE_MODULE
