"""Single, deployment-rooted operational trust configuration for VIP07.

The parser is intentionally non-authorizing and useful to model-free tests.
Only ``load_pinned_operational_trust_config`` reads the fixed deployment paths;
callers cannot supply either path or the independently installed digest.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from types import MappingProxyType
from typing import Mapping

from gate0.canonical_json import canonical_bytes
from vip_fvs.pilot_authority import PilotAuthorityUnavailable
from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.macos_deployment import root_protected_deployment_path
from vip_fvs.source_authority.macos_identity import HelperIdentity
from vip_fvs.source_authority.macos_runtime import HelperRuntime
from vip_fvs.source_authority.macos import MacOSSignatureVerifier
from vip_fvs.source_authority.signature_check import TrustStore


CONFIG_PATH = Path("/Library/Application Support/Centaurioun/VIP/operational-trust.json")
APPROVED_DIGEST_PATH = Path("/Library/Application Support/Centaurioun/VIP/operational-trust.sha256")
HELPER_PATH = Path("/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper")
CONFIG_SCHEMA = "vip_fvs.operational_trust_config.v1"
CONFIG_SCOPE = "VIP07-R193-STAGE2-BUILD"
ROLE_CONFIG_SCHEMA = "vip_fvs.operational_trust_config.v2"
OWNER_LOCAL_CONFIG_SCHEMA = "vip_fvs.operational_trust_config.v3"
ROLE_CONFIG_SCOPE = "VIP07-R193-STAGE2"
OPERATIONAL_ROLES = frozenset({"BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"})
_CANONICAL_UTC = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_CONFIG_FIELDS = frozenset({
    "schema_id", "config_id", "issuer_ref", "algorithm", "public_key_x963",
    "fingerprint_sha256", "provenance_ref", "effective_at", "expires_at",
    "scope_id", "helper",
})
_ROLE_CONFIG_FIELDS = _CONFIG_FIELDS | {"permitted_roles"}
_HELPER_FIELDS = frozenset({"path", "bundle_identifier", "team_identifier"})
_OWNER_LOCAL_HELPER_FIELDS = _HELPER_FIELDS | {
    "signer_profile", "leaf_certificate_sha256", "executable_sha256", "entitlements", "code_signing_options",
}
_VERIFIED_CONFIG_SEAL = object()


@dataclass(frozen=True)
class ParsedOperationalTrustConfig:
    """Validated config data only; never sufficient to mint operational proof."""

    config_id: str
    issuer_ref: str
    algorithm: str
    public_key: bytes = field(repr=False)
    fingerprint_sha256: str
    provenance_ref: str
    effective_at: str
    expires_at: str
    helper_identity: HelperIdentity
    config_sha256: str
    schema_id: str
    permitted_roles: tuple[str, ...] = ("BUILD",)
    test_only: bool = field(default=True, init=False)


@dataclass(frozen=True)
class VerifiedOperationalTrustConfig:
    """Root-loaded trust context. The fixed loader is the only issuer."""

    parsed: ParsedOperationalTrustConfig
    trust_store: TrustStore = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _VERIFIED_CONFIG_SEAL:
            raise TypeError("verified operational trust config is deployment-loader issued")


def parse_operational_trust_config(raw: bytes, *, approved_sha256: str) -> ParsedOperationalTrustConfig:
    """Parse closed canonical bytes against a digest; output is always test-only."""
    if type(raw) is not bytes:
        raise ValueError("operational trust config must be bytes")
    if type(approved_sha256) is not str or not _DIGEST.fullmatch(approved_sha256):
        raise ValueError("approved config digest is invalid")
    observed = hashlib.sha256(raw).hexdigest()
    if observed != approved_sha256:
        raise ValueError("operational trust config digest does not match approved digest")
    try:
        document = json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("operational trust config is not valid UTF-8 JSON") from exc
    if type(document) is not dict or set(document) not in (_CONFIG_FIELDS, _ROLE_CONFIG_FIELDS):
        raise ValueError("operational trust config fields are not closed")
    if canonical_bytes(document) != raw:
        raise ValueError("operational trust config must use canonical JSON")
    for key in ("config_id", "issuer_ref", "provenance_ref"):
        value = document[key]
        if type(value) is not str or not value or "\x00" in value:
            raise ValueError(f"operational trust config {key} is invalid")
    schema_id = document["schema_id"]
    if schema_id not in {CONFIG_SCHEMA, ROLE_CONFIG_SCHEMA, OWNER_LOCAL_CONFIG_SCHEMA}:
        raise ValueError("unsupported operational trust config schema")
    if schema_id == CONFIG_SCHEMA and set(document) != _CONFIG_FIELDS:
        raise ValueError("v1 operational trust config must retain its frozen BUILD-only fields")
    if schema_id == ROLE_CONFIG_SCHEMA and set(document) != _ROLE_CONFIG_FIELDS:
        raise ValueError("v2 operational trust config requires an explicit closed role policy")
    if schema_id == OWNER_LOCAL_CONFIG_SCHEMA and set(document) != _ROLE_CONFIG_FIELDS:
        raise ValueError("v3 owner-local operational trust config requires an explicit closed role policy")
    if document["algorithm"] != "ECDSA_P256_SHA256":
        raise ValueError("unsupported operational trust signature algorithm")
    roles = ("BUILD",)
    if schema_id == CONFIG_SCHEMA:
        if document["scope_id"] != CONFIG_SCOPE:
            raise ValueError("operational trust config scope is invalid")
    else:
        if document["scope_id"] != ROLE_CONFIG_SCOPE:
            raise ValueError("role-enabled operational trust config scope is invalid")
        declared_roles = document["permitted_roles"]
        if (type(declared_roles) is not list or not declared_roles
                or any(type(role) is not str or role not in OPERATIONAL_ROLES for role in declared_roles)
                or len(declared_roles) != len(set(declared_roles))):
            raise ValueError("operational trust permitted_roles must be a unique closed role list")
        roles = tuple(declared_roles)
    for field_name in ("effective_at", "expires_at"):
        value = document[field_name]
        if type(value) is not str or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", value):
            raise ValueError(f"operational trust config {field_name} is invalid")
        try:
            datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError as exc:
            raise ValueError(f"operational trust config {field_name} is invalid") from exc
    if document["effective_at"] >= document["expires_at"]:
        raise ValueError("operational trust config validity interval is invalid")
    helper = document["helper"]
    helper_fields = _OWNER_LOCAL_HELPER_FIELDS if schema_id == OWNER_LOCAL_CONFIG_SCHEMA else _HELPER_FIELDS
    if type(helper) is not dict or set(helper) != helper_fields:
        raise ValueError("operational trust helper identity fields are not closed")
    if helper["path"] != str(HELPER_PATH):
        raise ValueError("operational trust helper path is not the fixed deployment path")
    if type(helper["bundle_identifier"]) is not str or type(helper["team_identifier"]) is not str:
        raise ValueError("operational trust helper identity is invalid")
    try:
        if schema_id == OWNER_LOCAL_CONFIG_SCHEMA:
            if (helper["signer_profile"] != "APPLE_DEVELOPMENT_LOCAL_V1"
                    or type(helper["entitlements"]) is not dict or helper["entitlements"] != {}
                    or type(helper["code_signing_options"]) is not list
                    or helper["code_signing_options"] != ["CS_REQUIRE_LV", "CS_RUNTIME"]):
                raise ValueError("owner-local helper profile is invalid")
            helper_identity = HelperIdentity(
                helper["bundle_identifier"], helper["team_identifier"], helper["signer_profile"],
                helper["leaf_certificate_sha256"], helper["executable_sha256"], MappingProxyType({}),
                tuple(helper["code_signing_options"]), helper["path"],
            )
        else:
            helper_identity = HelperIdentity(helper["bundle_identifier"], helper["team_identifier"])
    except ValueError as exc:
        raise ValueError("operational trust helper identity is invalid") from exc
    encoded_key = document["public_key_x963"]
    if type(encoded_key) is not str:
        raise ValueError("operational trust public key is invalid")
    try:
        public_key = base64.b64decode(encoded_key, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ValueError("operational trust public key is invalid") from exc
    if (len(public_key) != 65 or public_key[0] != 0x04
            or base64.b64encode(public_key).decode("ascii") != encoded_key):
        raise ValueError("operational trust public key is not canonical P-256 X9.63")
    fingerprint = fingerprint_public_key(public_key)
    if document["fingerprint_sha256"] != fingerprint:
        raise ValueError("operational trust public-key fingerprint mismatch")
    return ParsedOperationalTrustConfig(
        document["config_id"], document["issuer_ref"], document["algorithm"], public_key,
        fingerprint, document["provenance_ref"], document["effective_at"], document["expires_at"],
        helper_identity, observed,
        schema_id, roles,
    )


def _require_sealed_config(config: object) -> VerifiedOperationalTrustConfig:
    if type(config) is not VerifiedOperationalTrustConfig:
        raise PilotAuthorityUnavailable("pinned operational trust configuration is unavailable")
    if config._seal is not _VERIFIED_CONFIG_SEAL:
        raise PilotAuthorityUnavailable("pinned operational trust configuration is unavailable")
    if type(config.parsed) is not ParsedOperationalTrustConfig:
        raise PilotAuthorityUnavailable("pinned operational trust configuration is unavailable")
    return config


def _parse_canonical_utc(value: object) -> datetime:
    if type(value) is not str:
        raise ValueError("timestamp must be canonical UTC seconds")
    if _CANONICAL_UTC.fullmatch(value) is None:
        raise ValueError("timestamp must be canonical UTC seconds")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _coerce_utc_datetime(value: object) -> datetime:
    if not isinstance(value, datetime):
        raise PilotAuthorityUnavailable("pinned operational trust verification time must be timezone-aware")
    if value.tzinfo is None:
        raise PilotAuthorityUnavailable("pinned operational trust verification time must be timezone-aware")
    if value.utcoffset() is None:
        raise PilotAuthorityUnavailable("pinned operational trust verification time must be timezone-aware")
    return value.astimezone(timezone.utc)


def _coerce_utc_timestamp(now_utc: object) -> datetime:
    if type(now_utc) is str:
        try:
            return _parse_canonical_utc(now_utc)
        except ValueError as exc:
            raise PilotAuthorityUnavailable("pinned operational trust verification time is invalid") from exc
    return _coerce_utc_datetime(now_utc)


def _parse_config_validity_window(
    parsed: ParsedOperationalTrustConfig,
) -> tuple[datetime, datetime]:
    try:
        effective_at = _parse_canonical_utc(parsed.effective_at)
        expires_at = _parse_canonical_utc(parsed.expires_at)
    except ValueError as exc:
        raise PilotAuthorityUnavailable("pinned operational trust validity window is invalid") from exc
    if effective_at >= expires_at:
        raise PilotAuthorityUnavailable("pinned operational trust validity window is invalid")
    return effective_at, expires_at


def _require_valid_role(role: object) -> str:
    if type(role) is not str:
        raise PilotAuthorityUnavailable("pinned operational trust role is unavailable")
    if role not in OPERATIONAL_ROLES:
        raise PilotAuthorityUnavailable("pinned operational trust role is unavailable")
    return role


def require_pinned_operational_trust_active(
    config: VerifiedOperationalTrustConfig,
    now_utc: str | datetime,
) -> None:
    """Require a sealed root-loaded trust config to be active at ``now_utc``."""
    verified = _require_sealed_config(config)
    current = _coerce_utc_timestamp(now_utc)
    effective_at, expires_at = _parse_config_validity_window(verified.parsed)
    if current < effective_at:
        raise PilotAuthorityUnavailable("pinned operational trust configuration is not yet effective")
    if current >= expires_at:
        raise PilotAuthorityUnavailable("pinned operational trust configuration is expired")


def require_pinned_operational_role(
    config: VerifiedOperationalTrustConfig,
    role: str,
    now_utc: str | datetime | None = None,
) -> None:
    """Require a role from the root-loaded, independently digest-pinned config."""
    verified = _require_sealed_config(config)
    valid_role = _require_valid_role(role)
    if not _parsed_config_permits_role(verified.parsed, valid_role):
        raise PilotAuthorityUnavailable(f"operational trust configuration does not permit {valid_role}")
    if now_utc is not None:
        require_pinned_operational_trust_active(verified, now_utc)


def _parsed_config_permits_role(config: ParsedOperationalTrustConfig, role: str) -> bool:
    """Non-authorizing predicate for unit checks; parsed config never mints proof."""
    return (type(config) is ParsedOperationalTrustConfig and type(role) is str
            and role in OPERATIONAL_ROLES and role in config.permitted_roles)


def load_pinned_operational_trust_config() -> VerifiedOperationalTrustConfig:
    """Load the config only against its separately root-owned approved digest."""
    for path in (APPROVED_DIGEST_PATH, CONFIG_PATH, HELPER_PATH):
        if not root_protected_deployment_path(path):
            raise PilotAuthorityUnavailable("operational trust deployment root or helper is unavailable")
    try:
        digest_bytes = APPROVED_DIGEST_PATH.read_bytes()
        if digest_bytes.endswith(b"\n"):
            digest_bytes = digest_bytes[:-1]
        approved_sha256 = digest_bytes.decode("ascii", "strict")
        if not _DIGEST.fullmatch(approved_sha256):
            raise ValueError("approved digest record is malformed")
        parsed = parse_operational_trust_config(CONFIG_PATH.read_bytes(), approved_sha256=approved_sha256)
        if parsed.schema_id != OWNER_LOCAL_CONFIG_SCHEMA:
            raise ValueError("operational deployment requires the full v3 helper identity profile")
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise PilotAuthorityUnavailable("operational trust deployment root is unavailable or invalid") from exc
    trust_store = TrustStore({parsed.issuer_ref: TrustAnchor(
        parsed.issuer_ref, parsed.fingerprint_sha256, parsed.public_key,
    )}, MacOSSignatureVerifier(HelperRuntime(HELPER_PATH, parsed.helper_identity)))
    return VerifiedOperationalTrustConfig(parsed, trust_store, _seal=_VERIFIED_CONFIG_SEAL)


__all__ = [
    "ParsedOperationalTrustConfig", "VerifiedOperationalTrustConfig",
    "load_pinned_operational_trust_config", "parse_operational_trust_config",
    "require_pinned_operational_role", "require_pinned_operational_trust_active",
    "OPERATIONAL_ROLES",
]
