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
PURPOSE_TO_OPERATIONAL_ROLE: Mapping[str, str] = MappingProxyType({
    "BUILD": "BUILD",
    "OUTPUT_ATTESTATION": "OUTPUT_ATTESTATION",
    "RETRIEVAL": "RETRIEVAL",
    "ORDINARY_V2_BUILD": "BUILD",
    "ORDINARY_V2_SOURCE_RIGHTS": "BUILD",
    "ORDINARY_V2_OUTPUT_ATTESTATION": "OUTPUT_ATTESTATION",
    "LOCAL_V2_SERVING": "RETRIEVAL",
})
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_UTC_TIMESTAMP = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")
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


def _require_value(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _require_authority(condition: bool, message: str) -> None:
    if not condition:
        raise PilotAuthorityUnavailable(message)


def _parse_utc_timestamp(value: object, label: str) -> datetime:
    _require_value(type(value) is str and bool(_UTC_TIMESTAMP.fullmatch(value)), f"{label} is invalid")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValueError(f"{label} is invalid") from exc


def _decode_trust_config_document(raw: bytes, approved_sha256: str) -> tuple[dict[str, object], str]:
    _require_value(type(raw) is bytes, "operational trust config must be bytes")
    _require_value(
        type(approved_sha256) is str and bool(_DIGEST.fullmatch(approved_sha256)),
        "approved config digest is invalid",
    )
    observed = hashlib.sha256(raw).hexdigest()
    _require_value(observed == approved_sha256, "operational trust config digest does not match approved digest")
    try:
        document = json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("operational trust config is not valid UTF-8 JSON") from exc
    _require_value(
        type(document) is dict and set(document) in (_CONFIG_FIELDS, _ROLE_CONFIG_FIELDS),
        "operational trust config fields are not closed",
    )
    _require_value(canonical_bytes(document) == raw, "operational trust config must use canonical JSON")
    return document, observed


def _validate_nonempty_str(value: object, message: str) -> str:
    _require_value(type(value) is str and bool(value), message)
    _require_value("\x00" not in value, message)
    return value


def _validate_schema_fields(document: dict[str, object]) -> str:
    schema_id = document["schema_id"]
    schema_rules = {
        CONFIG_SCHEMA: (_CONFIG_FIELDS, "v1 operational trust config must retain its frozen BUILD-only fields"),
        ROLE_CONFIG_SCHEMA: (_ROLE_CONFIG_FIELDS, "v2 operational trust config requires an explicit closed role policy"),
        OWNER_LOCAL_CONFIG_SCHEMA: (_ROLE_CONFIG_FIELDS, "v3 owner-local operational trust config requires an explicit closed role policy"),
    }
    rule = schema_rules.get(schema_id)
    _require_value(rule is not None, "unsupported operational trust config schema")
    expected_fields, message = rule
    _require_value(set(document) == expected_fields, message)
    return schema_id


def _parse_permitted_roles(document: dict[str, object], schema_id: str) -> tuple[str, ...]:
    if schema_id == CONFIG_SCHEMA:
        _require_value(document["scope_id"] == CONFIG_SCOPE, "operational trust config scope is invalid")
        return ("BUILD",)
    _require_value(document["scope_id"] == ROLE_CONFIG_SCOPE, "role-enabled operational trust config scope is invalid")
    declared_roles = document["permitted_roles"]
    _require_value(
        type(declared_roles) is list and bool(declared_roles),
        "operational trust permitted_roles must be a unique closed role list",
    )
    valid_roles = all(type(role) is str and role in OPERATIONAL_ROLES for role in declared_roles)
    _require_value(
        valid_roles and len(declared_roles) == len(set(declared_roles)),
        "operational trust permitted_roles must be a unique closed role list",
    )
    return tuple(declared_roles)


def _validate_owner_local_helper(helper: dict[str, object]) -> HelperIdentity:
    _require_value(helper["signer_profile"] == "APPLE_DEVELOPMENT_LOCAL_V1", "owner-local helper profile is invalid")
    _require_value(type(helper["entitlements"]) is dict and helper["entitlements"] == {}, "owner-local helper profile is invalid")
    _require_value(type(helper["code_signing_options"]) is list, "owner-local helper profile is invalid")
    _require_value(helper["code_signing_options"] == ["CS_REQUIRE_LV", "CS_RUNTIME"], "owner-local helper profile is invalid")
    return HelperIdentity(
        helper["bundle_identifier"], helper["team_identifier"], helper["signer_profile"],
        helper["leaf_certificate_sha256"], helper["executable_sha256"], MappingProxyType({}),
        tuple(helper["code_signing_options"]), helper["path"],
    )


def _parse_helper_identity(helper: object, schema_id: str) -> HelperIdentity:
    helper_fields = _OWNER_LOCAL_HELPER_FIELDS if schema_id == OWNER_LOCAL_CONFIG_SCHEMA else _HELPER_FIELDS
    _require_value(type(helper) is dict and set(helper) == helper_fields, "operational trust helper identity fields are not closed")
    _require_value(helper["path"] == str(HELPER_PATH), "operational trust helper path is not the fixed deployment path")
    _require_value(
        type(helper["bundle_identifier"]) is str and type(helper["team_identifier"]) is str,
        "operational trust helper identity is invalid",
    )
    try:
        if schema_id == OWNER_LOCAL_CONFIG_SCHEMA:
            return _validate_owner_local_helper(helper)
        return HelperIdentity(helper["bundle_identifier"], helper["team_identifier"])
    except ValueError as exc:
        raise ValueError("operational trust helper identity is invalid") from exc


def _parse_public_key(encoded_key: object, expected_fingerprint: object) -> tuple[bytes, str]:
    _require_value(type(encoded_key) is str, "operational trust public key is invalid")
    try:
        public_key = base64.b64decode(encoded_key, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ValueError("operational trust public key is invalid") from exc
    _require_value(len(public_key) == 65 and public_key[0] == 0x04, "operational trust public key is not canonical P-256 X9.63")
    _require_value(
        base64.b64encode(public_key).decode("ascii") == encoded_key,
        "operational trust public key is not canonical P-256 X9.63",
    )
    fingerprint = fingerprint_public_key(public_key)
    _require_value(expected_fingerprint == fingerprint, "operational trust public-key fingerprint mismatch")
    return public_key, fingerprint


def parse_operational_trust_config(raw: bytes, *, approved_sha256: str) -> ParsedOperationalTrustConfig:
    """Parse closed canonical bytes against a digest; output is always test-only."""
    document, observed = _decode_trust_config_document(raw, approved_sha256)
    for key in ("config_id", "issuer_ref", "provenance_ref"):
        _validate_nonempty_str(document[key], f"operational trust config {key} is invalid")
    schema_id = _validate_schema_fields(document)
    _require_value(document["algorithm"] == "ECDSA_P256_SHA256", "unsupported operational trust signature algorithm")
    roles = _parse_permitted_roles(document, schema_id)
    effective_at = _parse_utc_timestamp(document["effective_at"], "operational trust config effective_at")
    expires_at = _parse_utc_timestamp(document["expires_at"], "operational trust config expires_at")
    _require_value(effective_at < expires_at, "operational trust config validity interval is invalid")
    helper_identity = _parse_helper_identity(document["helper"], schema_id)
    public_key, fingerprint = _parse_public_key(document["public_key_x963"], document["fingerprint_sha256"])
    return ParsedOperationalTrustConfig(
        document["config_id"], document["issuer_ref"], document["algorithm"], public_key,
        fingerprint, document["provenance_ref"], document["effective_at"], document["expires_at"],
        helper_identity, observed,
        schema_id, roles,
    )


def require_pinned_operational_role(config: VerifiedOperationalTrustConfig, role: str) -> None:
    """Require a role from the root-loaded, independently digest-pinned config."""
    if (type(config) is not VerifiedOperationalTrustConfig or config._seal is not _VERIFIED_CONFIG_SEAL
            or type(role) is not str or role not in OPERATIONAL_ROLES):
        raise PilotAuthorityUnavailable("pinned operational trust role is unavailable")
    if not _parsed_config_permits_role(config.parsed, role):
        raise PilotAuthorityUnavailable(f"operational trust configuration does not permit {role}")


def _parsed_config_permits_role(config: ParsedOperationalTrustConfig, role: str) -> bool:
    """Non-authorizing predicate for unit checks; parsed config never mints proof."""
    return (type(config) is ParsedOperationalTrustConfig and type(role) is str
            and role in OPERATIONAL_ROLES and role in config.permitted_roles)


def _require_sealed_trust_config(config: object) -> VerifiedOperationalTrustConfig:
    _require_authority(
        type(config) is VerifiedOperationalTrustConfig and config._seal is _VERIFIED_CONFIG_SEAL,
        "pinned operational trust configuration is unavailable",
    )
    return config


def _normalize_utc_now(now_utc: object) -> datetime:
    _require_authority(
        type(now_utc) is datetime and now_utc.utcoffset() is not None,
        "pinned operational trust verification time must be timezone-aware",
    )
    return now_utc.astimezone(timezone.utc)


def _resolve_operational_role(purpose_or_role: object) -> str:
    _require_authority(
        type(purpose_or_role) is str and purpose_or_role in PURPOSE_TO_OPERATIONAL_ROLE,
        f"unsupported operational trust purpose or role: {purpose_or_role}",
    )
    return PURPOSE_TO_OPERATIONAL_ROLE[purpose_or_role]


def _require_active_validity_window(parsed: object, current_utc: datetime) -> None:
    try:
        effective_at = _parse_utc_timestamp(parsed.effective_at, "pinned operational trust validity timestamp")
        expires_at = _parse_utc_timestamp(parsed.expires_at, "pinned operational trust validity timestamp")
    except (AttributeError, ValueError) as exc:
        raise PilotAuthorityUnavailable("pinned operational trust validity timestamp is invalid") from exc
    _require_authority(
        effective_at <= current_utc < expires_at,
        "pinned operational trust configuration is outside its validity window",
    )


def verify_pinned_operational_purpose(
    config: VerifiedOperationalTrustConfig,
    purpose_or_role: str,
    *,
    now_utc: datetime,
) -> str:
    """Verify seal, validity window, purpose-to-role mapping, and pinned permitted_roles."""
    sealed = _require_sealed_trust_config(config)
    current_utc = _normalize_utc_now(now_utc)
    role = _resolve_operational_role(purpose_or_role)
    _require_active_validity_window(sealed.parsed, current_utc)
    require_pinned_operational_role(sealed, role)
    return role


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
    "require_pinned_operational_role", "verify_pinned_operational_purpose",
    "OPERATIONAL_ROLES", "PURPOSE_TO_OPERATIONAL_ROLE",
]
