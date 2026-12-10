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
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_CONFIG_FIELDS = frozenset({
    "schema_id", "config_id", "issuer_ref", "algorithm", "public_key_x963",
    "fingerprint_sha256", "provenance_ref", "effective_at", "expires_at",
    "scope_id", "helper",
})
_HELPER_FIELDS = frozenset({"path", "bundle_identifier", "team_identifier"})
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
    if type(document) is not dict or set(document) != _CONFIG_FIELDS:
        raise ValueError("operational trust config fields are not closed")
    if canonical_bytes(document) != raw:
        raise ValueError("operational trust config must use canonical JSON")
    for key in ("config_id", "issuer_ref", "provenance_ref"):
        value = document[key]
        if type(value) is not str or not value or "\x00" in value:
            raise ValueError(f"operational trust config {key} is invalid")
    if document["schema_id"] != CONFIG_SCHEMA:
        raise ValueError("unsupported operational trust config schema")
    if document["algorithm"] != "ECDSA_P256_SHA256":
        raise ValueError("unsupported operational trust signature algorithm")
    if document["scope_id"] != CONFIG_SCOPE:
        raise ValueError("operational trust config scope is invalid")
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
    if type(helper) is not dict or set(helper) != _HELPER_FIELDS:
        raise ValueError("operational trust helper identity fields are not closed")
    if helper["path"] != str(HELPER_PATH):
        raise ValueError("operational trust helper path is not the fixed deployment path")
    if type(helper["bundle_identifier"]) is not str or type(helper["team_identifier"]) is not str:
        raise ValueError("operational trust helper identity is invalid")
    try:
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
    )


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
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise PilotAuthorityUnavailable("operational trust deployment root is unavailable or invalid") from exc
    trust_store = TrustStore({parsed.issuer_ref: TrustAnchor(
        parsed.issuer_ref, parsed.fingerprint_sha256, parsed.public_key,
    )}, MacOSSignatureVerifier(HelperRuntime(HELPER_PATH, parsed.helper_identity)))
    return VerifiedOperationalTrustConfig(parsed, trust_store, _seal=_VERIFIED_CONFIG_SEAL)


__all__ = [
    "ParsedOperationalTrustConfig", "VerifiedOperationalTrustConfig",
    "load_pinned_operational_trust_config", "parse_operational_trust_config",
]
