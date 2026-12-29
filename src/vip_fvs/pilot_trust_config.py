"""Single, deployment-rooted operational trust configuration for VIP07.

The parser is intentionally non-authorizing and useful to model-free tests.
Only ``load_pinned_operational_trust_config`` reads the fixed deployment paths;
callers cannot supply either path or the independently installed digest.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from types import MappingProxyType
from typing import Mapping

from gate0.canonical_json import canonical_bytes
from vip_fvs._pilot_trust_window import (
    require_active_window,
    require_valid_role,
    validate_config_validity_interval,
)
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
_OWNER_LOCAL_CODE_SIGNING_OPTIONS = ["CS_REQUIRE_LV", "CS_RUNTIME"]
_SCHEMA_FIELD_SPECS = {
    CONFIG_SCHEMA: (_CONFIG_FIELDS, "v1 operational trust config must retain its frozen BUILD-only fields"),
    ROLE_CONFIG_SCHEMA: (_ROLE_CONFIG_FIELDS, "v2 operational trust config requires an explicit closed role policy"),
    OWNER_LOCAL_CONFIG_SCHEMA: (
        _ROLE_CONFIG_FIELDS,
        "v3 owner-local operational trust config requires an explicit closed role policy",
    ),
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


def _is_valid_digest(value: object) -> bool:
    return type(value) is str and _DIGEST.fullmatch(value) is not None


def _require_matching_digest(raw: bytes, approved_sha256: str) -> str:
    observed = hashlib.sha256(raw).hexdigest()
    if observed != approved_sha256:
        raise ValueError("operational trust config digest does not match approved digest")
    return observed


def _verify_raw_config_digest(raw: object, approved_sha256: object) -> str:
    if type(raw) is not bytes:
        raise ValueError("operational trust config must be bytes")
    if not _is_valid_digest(approved_sha256):
        raise ValueError("approved config digest is invalid")
    return _require_matching_digest(raw, approved_sha256)


def _load_utf8_json_document(raw: bytes) -> object:
    try:
        return json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("operational trust config is not valid UTF-8 JSON") from exc


def _is_closed_config_mapping(document: object) -> bool:
    return type(document) is dict and set(document) in (_CONFIG_FIELDS, _ROLE_CONFIG_FIELDS)


def _decode_canonical_config_document(raw: bytes) -> dict[str, object]:
    document = _load_utf8_json_document(raw)
    if not _is_closed_config_mapping(document):
        raise ValueError("operational trust config fields are not closed")
    if canonical_bytes(document) != raw:
        raise ValueError("operational trust config must use canonical JSON")
    return document


def _is_nonempty_safe_text(value: object) -> bool:
    return type(value) is str and bool(value) and "\x00" not in value


def _validate_identity_text_fields(document: Mapping[str, object]) -> None:
    for key in ("config_id", "issuer_ref", "provenance_ref"):
        if not _is_nonempty_safe_text(document[key]):
            raise ValueError(f"operational trust config {key} is invalid")


def _validate_schema_fields(document: Mapping[str, object]) -> str:
    schema_id = document["schema_id"]
    spec = _SCHEMA_FIELD_SPECS.get(schema_id)
    if spec is None:
        raise ValueError("unsupported operational trust config schema")
    expected_fields, error_message = spec
    if set(document) != expected_fields:
        raise ValueError(error_message)
    return schema_id


def _is_valid_role_entry(role: object) -> bool:
    return type(role) is str and role in OPERATIONAL_ROLES


def _is_nonempty_list(value: object) -> bool:
    return type(value) is list and bool(value)


def _all_roles_valid(declared_roles: list[object]) -> bool:
    return all(_is_valid_role_entry(role) for role in declared_roles)


def _has_unique_roles(declared_roles: list[object]) -> bool:
    return len(declared_roles) == len(set(declared_roles))


def _validate_declared_roles(declared_roles: object) -> tuple[str, ...]:
    if not _is_nonempty_list(declared_roles):
        raise ValueError("operational trust permitted_roles must be a unique closed role list")
    if not _all_roles_valid(declared_roles):
        raise ValueError("operational trust permitted_roles must be a unique closed role list")
    if not _has_unique_roles(declared_roles):
        raise ValueError("operational trust permitted_roles must be a unique closed role list")
    return tuple(declared_roles)


def _validate_v1_scope(document: Mapping[str, object]) -> tuple[str, ...]:
    if document["scope_id"] != CONFIG_SCOPE:
        raise ValueError("operational trust config scope is invalid")
    return ("BUILD",)


def _resolve_scope_and_roles(document: Mapping[str, object], schema_id: str) -> tuple[str, ...]:
    if schema_id == CONFIG_SCHEMA:
        return _validate_v1_scope(document)
    if document["scope_id"] != ROLE_CONFIG_SCOPE:
        raise ValueError("role-enabled operational trust config scope is invalid")
    return _validate_declared_roles(document["permitted_roles"])


def _has_empty_entitlements(helper: Mapping[str, object]) -> bool:
    return type(helper["entitlements"]) is dict and helper["entitlements"] == {}


def _has_owner_local_signing_options(helper: Mapping[str, object]) -> bool:
    return (
        type(helper["code_signing_options"]) is list
        and helper["code_signing_options"] == _OWNER_LOCAL_CODE_SIGNING_OPTIONS
    )


def _is_valid_owner_local_profile(helper: Mapping[str, object]) -> bool:
    return (
        helper["signer_profile"] == "APPLE_DEVELOPMENT_LOCAL_V1"
        and _has_empty_entitlements(helper)
        and _has_owner_local_signing_options(helper)
    )


def _build_helper_identity(helper: Mapping[str, object], schema_id: str) -> HelperIdentity:
    if schema_id != OWNER_LOCAL_CONFIG_SCHEMA:
        return HelperIdentity(helper["bundle_identifier"], helper["team_identifier"])
    if not _is_valid_owner_local_profile(helper):
        raise ValueError("owner-local helper profile is invalid")
    return HelperIdentity(
        helper["bundle_identifier"],
        helper["team_identifier"],
        helper["signer_profile"],
        helper["leaf_certificate_sha256"],
        helper["executable_sha256"],
        MappingProxyType({}),
        tuple(helper["code_signing_options"]),
        helper["path"],
    )


def _expected_helper_fields(schema_id: str) -> frozenset[str]:
    if schema_id == OWNER_LOCAL_CONFIG_SCHEMA:
        return _OWNER_LOCAL_HELPER_FIELDS
    return _HELPER_FIELDS


def _is_closed_helper_mapping(helper: object, schema_id: str) -> bool:
    return type(helper) is dict and set(helper) == _expected_helper_fields(schema_id)


def _has_string_helper_identifiers(helper: Mapping[str, object]) -> bool:
    return type(helper["bundle_identifier"]) is str and type(helper["team_identifier"]) is str


def _validate_helper_mapping(helper: object, schema_id: str) -> Mapping[str, object]:
    if not _is_closed_helper_mapping(helper, schema_id):
        raise ValueError("operational trust helper identity fields are not closed")
    if helper["path"] != str(HELPER_PATH):
        raise ValueError("operational trust helper path is not the fixed deployment path")
    return helper


def _parse_helper_identity(helper: object, schema_id: str) -> HelperIdentity:
    validated = _validate_helper_mapping(helper, schema_id)
    if not _has_string_helper_identifiers(validated):
        raise ValueError("operational trust helper identity is invalid")
    try:
        return _build_helper_identity(validated, schema_id)
    except ValueError as exc:
        raise ValueError("operational trust helper identity is invalid") from exc


def _decode_base64_key(encoded_key: object) -> bytes:
    if type(encoded_key) is not str:
        raise ValueError("operational trust public key is invalid")
    try:
        return base64.b64decode(encoded_key, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ValueError("operational trust public key is invalid") from exc


def _is_canonical_p256_x963(public_key: bytes, encoded_key: str) -> bool:
    if len(public_key) != 65 or public_key[0] != 0x04:
        return False
    return base64.b64encode(public_key).decode("ascii") == encoded_key


def _parse_verified_public_key(document: Mapping[str, object]) -> tuple[bytes, str]:
    encoded_key = document["public_key_x963"]
    public_key = _decode_base64_key(encoded_key)
    if not _is_canonical_p256_x963(public_key, encoded_key):
        raise ValueError("operational trust public key is not canonical P-256 X9.63")
    fingerprint = fingerprint_public_key(public_key)
    if document["fingerprint_sha256"] != fingerprint:
        raise ValueError("operational trust public-key fingerprint mismatch")
    return public_key, fingerprint


def parse_operational_trust_config(raw: bytes, *, approved_sha256: str) -> ParsedOperationalTrustConfig:
    """Parse closed canonical bytes against a digest; output is always test-only."""
    observed = _verify_raw_config_digest(raw, approved_sha256)
    document = _decode_canonical_config_document(raw)
    _validate_identity_text_fields(document)
    schema_id = _validate_schema_fields(document)
    if document["algorithm"] != "ECDSA_P256_SHA256":
        raise ValueError("unsupported operational trust signature algorithm")
    roles = _resolve_scope_and_roles(document, schema_id)
    validate_config_validity_interval(document["effective_at"], document["expires_at"])
    helper_identity = _parse_helper_identity(document["helper"], schema_id)
    public_key, fingerprint = _parse_verified_public_key(document)
    return ParsedOperationalTrustConfig(
        document["config_id"], document["issuer_ref"], document["algorithm"], public_key,
        fingerprint, document["provenance_ref"], document["effective_at"], document["expires_at"],
        helper_identity, observed,
        schema_id, roles,
    )


def _is_sealed_config(config: object) -> bool:
    if type(config) is not VerifiedOperationalTrustConfig:
        return False
    return config._seal is _VERIFIED_CONFIG_SEAL and type(config.parsed) is ParsedOperationalTrustConfig


def _require_sealed_config(config: object) -> VerifiedOperationalTrustConfig:
    if not _is_sealed_config(config):
        raise PilotAuthorityUnavailable("pinned operational trust configuration is unavailable")
    return config


def require_pinned_operational_trust_active(
    config: VerifiedOperationalTrustConfig,
    now_utc: str | datetime,
) -> None:
    """Require a sealed root-loaded trust config to be active at ``now_utc``."""
    verified = _require_sealed_config(config)
    require_active_window(
        verified.parsed.effective_at,
        verified.parsed.expires_at,
        now_utc,
    )


def require_pinned_operational_role(
    config: VerifiedOperationalTrustConfig,
    role: str,
    now_utc: str | datetime | None = None,
) -> None:
    """Require a role from the root-loaded, independently digest-pinned config."""
    verified = _require_sealed_config(config)
    valid_role = require_valid_role(role, OPERATIONAL_ROLES)
    if not _parsed_config_permits_role(verified.parsed, valid_role):
        raise PilotAuthorityUnavailable(f"operational trust configuration does not permit {valid_role}")
    if now_utc is not None:
        require_pinned_operational_trust_active(verified, now_utc)


def _is_permitted_role_value(config: ParsedOperationalTrustConfig, role: str) -> bool:
    return role in OPERATIONAL_ROLES and role in config.permitted_roles


def _parsed_config_permits_role(config: ParsedOperationalTrustConfig, role: str) -> bool:
    """Non-authorizing predicate for unit checks; parsed config never mints proof."""
    if type(config) is not ParsedOperationalTrustConfig or type(role) is not str:
        return False
    return _is_permitted_role_value(config, role)


def _require_root_protected_deployment_paths() -> None:
    for path in (APPROVED_DIGEST_PATH, CONFIG_PATH, HELPER_PATH):
        if not root_protected_deployment_path(path):
            raise PilotAuthorityUnavailable("operational trust deployment root or helper is unavailable")


def _read_approved_digest() -> str:
    digest_bytes = APPROVED_DIGEST_PATH.read_bytes()
    if digest_bytes.endswith(b"\n"):
        digest_bytes = digest_bytes[:-1]
    approved_sha256 = digest_bytes.decode("ascii", "strict")
    if not _DIGEST.fullmatch(approved_sha256):
        raise ValueError("approved digest record is malformed")
    return approved_sha256


def _load_parsed_deployment_config() -> ParsedOperationalTrustConfig:
    approved_sha256 = _read_approved_digest()
    parsed = parse_operational_trust_config(CONFIG_PATH.read_bytes(), approved_sha256=approved_sha256)
    if parsed.schema_id != OWNER_LOCAL_CONFIG_SCHEMA:
        raise ValueError("operational deployment requires the full v3 helper identity profile")
    return parsed


def load_pinned_operational_trust_config() -> VerifiedOperationalTrustConfig:
    """Load the config only against its separately root-owned approved digest."""
    _require_root_protected_deployment_paths()
    try:
        parsed = _load_parsed_deployment_config()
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
