"""Purpose-bound, locally pinned authority for V2 serving sessions.

This module verifies locally supplied canonical grants and trust/status snapshots.
It does not issue grants, activate trust, construct a model, or admit an index.
"""
from __future__ import annotations

import base64
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
import os
import re
from pathlib import Path
import stat
import subprocess
import time
from types import MappingProxyType
from typing import Mapping

from gate0.canonical_json import canonical_bytes
from vip_fvs.source_authority.contracts import (
    ExpectedGrantScope, GrantPayload, LocalV2ServingScope, LocalV2ServingExactQueryScope, TrustAnchor, fingerprint_public_key,
    parse_envelope,
)
from vip_fvs.source_authority.macos import MacOSSignatureVerifier
from vip_fvs.source_authority.macos_identity import HelperIdentity
from vip_fvs.source_authority.macos_runtime import HelperRuntime
from vip_fvs.source_authority.macos_protocol import NativeAuthorityError, NativeErrorCode
from vip_fvs.source_authority.signature_check import TrustStore
from vip_fvs.source_authority.verify import VerificationDenied, verify_grant


_CONFIG_SCHEMA = "vip_fvs.local_v2_trust_config.v1"
_STATUS_SCHEMA = "vip_fvs.local_v2_trust_status.v1"
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_CONFIG_FIELDS = frozenset({
    "schema_id", "config_id", "issuer_ref", "algorithm", "public_key_x963", "fingerprint_sha256",
    "provenance_ref", "classification", "permitted_purposes", "helper_path", "helper_bundle_identifier",
    "helper_team_identifier", "effective_at", "expires_at",
})
_STATUS_FIELDS = frozenset({
    "schema_id", "issuer_ref", "fingerprint_sha256", "status", "checked_at", "valid_until", "sequence",
    "revoked_grant_ids",
})
_STARTUP_CONFIG_SCHEMA = "vip_fvs.local_v2_startup_config.v1"
_STARTUP_CONFIG_FIELDS = frozenset({
    "schema_id", "config_id", "model_root", "index_root_path", "model_inventory_sha256", "runtime_identity_sha256",
    "qualification_preflight_path", "qualification_preflight_sha256", "qualification_receipt_path",
    "qualification_receipt_sha256", "historical_binding_path",
    "historical_binding_sha256", "serving_binding_path", "serving_binding_sha256", "grant_path",
    "grant_sha256", "trust_config_path", "trust_config_sha256", "trust_status_path", "trust_status_sha256",
    "reservation_root", "reservation_root_sha256", "admission_policy_path", "admission_policy_sha256",
    "owner_manifest_path", "owner_manifest_sha256", "admission_expectation_path", "admission_expectation_sha256",
    "source_rights_path", "source_rights_sha256", "source_rights_trust_config_path",
    "source_rights_trust_config_sha256", "source_rights_trust_status_path", "source_rights_trust_status_sha256",
    "output_attestation_path", "output_attestation_sha256", "output_trust_config_path",
    "output_trust_config_sha256", "output_trust_status_path", "output_trust_status_sha256",
})
_TRUST_SEAL = object()
_GRANT_SEAL = object()
_PURPOSE_ARTIFACT = "local_v2_session"
_RETENTION_SCOPE = "LOCAL_SESSION_ONLY"
_RESERVATION_ROOT = Path.home() / "Library" / "Application Support" / "Centaurioun" / "VIP" / "LocalV2Reservations"
_RESERVATION_DOMAIN = b"VIP07:LOCAL-V2-CONSTRUCTION-RESERVATION:v1\x00"
_RESERVATION_ROOT_DOMAIN = b"VIP07:LOCAL-V2-RESERVATION-ROOT:v1\x00"
_ORDINARY_V2_BUILD_HELPER_DEADLINE: ContextVar[float | None] = ContextVar(
    "ordinary_v2_build_helper_deadline", default=None,
)
_DEFAULT_HELPER_TIMEOUT_SECONDS = 10.0
# Closed mapping from local V2 expected_purpose to operational_trust_config.v3
# OPERATIONAL_ROLES. Note: OWNER_CONTROLLED_LOCAL serving in local_v2_session.py
# verifies LOCAL_V2_SERVING, ORDINARY_V2_SOURCE_RIGHTS, and
# ORDINARY_V2_OUTPUT_ATTESTATION, so serving hosts must pin RETRIEVAL, BUILD,
# and OUTPUT_ATTESTATION in permitted_roles.
_OWNER_LOCAL_PURPOSE_ROLES: Mapping[str, str] = MappingProxyType({
    "ORDINARY_V2_BUILD": "BUILD",
    "ORDINARY_V2_SOURCE_RIGHTS": "BUILD",
    "ORDINARY_V2_OUTPUT_ATTESTATION": "OUTPUT_ATTESTATION",
    "LOCAL_V2_SERVING": "RETRIEVAL",
})


class LocalV2AuthorityDenied(ValueError):
    """A local V2 grant, trust snapshot, or reservation is invalid."""


@contextmanager
def _ordinary_v2_build_helper_budget(deadline_monotonic: float):
    """Privately bind native trust verification to the active BUILD deadline."""
    if (type(deadline_monotonic) not in (float, int)
            or not math.isfinite(float(deadline_monotonic))):
        raise LocalV2AuthorityDenied("ordinary V2 BUILD helper deadline is invalid")
    token = _ORDINARY_V2_BUILD_HELPER_DEADLINE.set(float(deadline_monotonic))
    try:
        yield
    finally:
        _ORDINARY_V2_BUILD_HELPER_DEADLINE.reset(token)


def _validated_helper_timeout(configured_timeout: object) -> float:
    if configured_timeout is None:
        return float(_DEFAULT_HELPER_TIMEOUT_SECONDS)
    if type(configured_timeout) not in (float, int):
        raise LocalV2AuthorityDenied("native helper timeout is invalid")
    value = float(configured_timeout)
    if not math.isfinite(value) or value <= 0:
        raise LocalV2AuthorityDenied("native helper timeout is invalid")
    return value


def _run_build_budgeted_helper(args, **kwargs):
    """Use the existing helper process boundary with BUILD-only remaining-time clipping."""
    bounded_timeout = _validated_helper_timeout(kwargs.get("timeout"))
    deadline = _ORDINARY_V2_BUILD_HELPER_DEADLINE.get()
    if deadline is not None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise NativeAuthorityError(
                NativeErrorCode.NATIVE_FAILURE, "ordinary V2 BUILD helper budget exhausted",
            )
        bounded_timeout = min(bounded_timeout, remaining)
    kwargs["timeout"] = bounded_timeout
    return subprocess.run(args, **kwargs)


@dataclass(frozen=True)
class LocalV2StartupConfig:
    """Closed startup paths and independent content commitments shared by product entrypoints."""

    config_id: str
    model_root: Path
    index_root_path: Path
    model_inventory_sha256: str
    runtime_identity_sha256: str
    qualification_preflight_path: Path
    qualification_preflight_sha256: str
    qualification_receipt_path: Path
    qualification_receipt_sha256: str
    historical_binding_path: Path
    historical_binding_sha256: str
    serving_binding_path: Path
    serving_binding_sha256: str
    grant_path: Path
    grant_sha256: str
    trust_config_path: Path
    trust_config_sha256: str
    trust_status_path: Path
    trust_status_sha256: str
    reservation_root: Path
    reservation_root_sha256: str
    admission_policy_path: Path
    admission_policy_sha256: str
    owner_manifest_path: Path
    owner_manifest_sha256: str
    admission_expectation_path: Path
    admission_expectation_sha256: str
    source_rights_path: Path
    source_rights_sha256: str
    source_rights_trust_config_path: Path
    source_rights_trust_config_sha256: str
    source_rights_trust_status_path: Path
    source_rights_trust_status_sha256: str
    output_attestation_path: Path
    output_attestation_sha256: str
    output_trust_config_path: Path
    output_trust_config_sha256: str
    output_trust_status_path: Path
    output_trust_status_sha256: str
    config_sha256: str
    canonical_bytes: bytes = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _TRUST_SEAL:
            raise TypeError("local V2 startup configurations are loader-issued")
        if (type(self.canonical_bytes) is not bytes
                or hashlib.sha256(self.canonical_bytes).hexdigest() != self.config_sha256):
            raise TypeError("local V2 startup configuration bytes do not match their verified digest")


def load_local_v2_startup_config(raw_config: bytes, *, expected_config_sha256: str) -> LocalV2StartupConfig:
    """Load the sole closed CLI/MCP/Desktop startup contract from independently pinned bytes."""
    expected = _check_digest(expected_config_sha256, "expected startup config digest")
    if type(raw_config) is not bytes or hashlib.sha256(raw_config).hexdigest() != expected:
        raise LocalV2AuthorityDenied("startup config digest mismatch")
    doc = _canonical_document(raw_config, _STARTUP_CONFIG_FIELDS, "startup config")
    if doc["schema_id"] != _STARTUP_CONFIG_SCHEMA:
        raise LocalV2AuthorityDenied("unsupported local V2 startup config schema")
    if type(doc["config_id"]) is not str or not doc["config_id"].strip():
        raise LocalV2AuthorityDenied("startup config id is invalid")
    paths: dict[str, Path] = {}
    for name in ("model_root", "index_root_path", "qualification_preflight_path", "qualification_receipt_path",
                 "historical_binding_path", "serving_binding_path",
                 "grant_path", "trust_config_path", "trust_status_path", "reservation_root",
                 "admission_policy_path", "owner_manifest_path", "admission_expectation_path",
                 "source_rights_path", "source_rights_trust_config_path", "source_rights_trust_status_path",
                 "output_attestation_path", "output_trust_config_path", "output_trust_status_path"):
        value = doc[name]
        if type(value) is not str or not value or "\x00" in value:
            raise LocalV2AuthorityDenied(f"startup config {name} is invalid")
        path = Path(value)
        if not path.is_absolute() or str(path) != value or any(part in {".", ".."} for part in path.parts):
            raise LocalV2AuthorityDenied(f"startup config {name} must be an absolute normalized path")
        paths[name] = path
    digests = {name: _check_digest(doc[name], f"startup config {name}") for name in _STARTUP_CONFIG_FIELDS if name.endswith("sha256")}
    if (paths["model_root"] == paths["reservation_root"] or paths["reservation_root"].is_relative_to(paths["model_root"])
            or paths["index_root_path"] in (paths["model_root"], paths["reservation_root"])):
        raise LocalV2AuthorityDenied("reservation root must be separate from the model root")
    expected_reservation_root_sha256 = hashlib.sha256(
        _RESERVATION_ROOT_DOMAIN + canonical_bytes(str(_RESERVATION_ROOT))
    ).hexdigest()
    if (paths["reservation_root"] != _RESERVATION_ROOT
            or digests["reservation_root_sha256"] != expected_reservation_root_sha256):
        raise LocalV2AuthorityDenied("startup config does not bind the canonical reservation root")
    values: dict[str, object] = {
        "config_id": doc["config_id"], **paths, **digests, "config_sha256": expected,
        "canonical_bytes": raw_config, "_seal": _TRUST_SEAL,
    }
    return LocalV2StartupConfig(**values)


@dataclass(frozen=True)
class LocalV2TrustSnapshot:
    issuer_ref: str
    fingerprint_sha256: str
    config_sha256: str
    status_sha256: str
    purpose: str
    classification: str
    valid_until: datetime
    revoked_grant_ids: tuple[str, ...]
    trust_store: TrustStore = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _TRUST_SEAL:
            raise TypeError("local V2 trust snapshots are loader-issued")
        if type(self.trust_store) is not TrustStore:
            raise TypeError("local V2 trust store must be internally constructed")

    @property
    def test_only(self) -> bool:
        return self.classification == "TEST_ONLY"


@dataclass(frozen=True)
class VerifiedLocalV2ServingGrant:
    payload: GrantPayload
    grant_sha256: str
    trust_config_sha256: str
    status_sha256: str
    trust_valid_until: datetime
    test_only: bool
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _GRANT_SEAL:
            raise TypeError("verified local V2 grants are verifier-issued")
        if type(self.payload.scope) not in (LocalV2ServingScope, LocalV2ServingExactQueryScope):
            raise TypeError("verified local V2 grant has the wrong scope type")


@dataclass(frozen=True)
class LocalV2ConstructionReservation:
    reservation_id: str
    grant_sha256: str
    session_namespace: str
    reserved_at: str
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _GRANT_SEAL:
            raise TypeError("local V2 reservations are consumed by the durable reservation writer")


def _build_signature_verifier(runtime: HelperRuntime) -> MacOSSignatureVerifier:
    """The production adapter is fixed here; callers cannot supply one through request data."""
    return MacOSSignatureVerifier(runtime)


def _canonical_document(raw: bytes, fields: frozenset[str], label: str) -> dict[str, object]:
    if type(raw) is not bytes:
        raise LocalV2AuthorityDenied(f"{label} must be bytes")
    try:
        doc = json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise LocalV2AuthorityDenied(f"{label} is not valid UTF-8 JSON") from exc
    if type(doc) is not dict or set(doc) != fields or canonical_bytes(doc) != raw:
        raise LocalV2AuthorityDenied(f"{label} fields or canonical encoding are invalid")
    return doc


def _parse_time(value: object, label: str) -> datetime:
    if type(value) is not str:
        raise LocalV2AuthorityDenied(f"{label} is invalid")
    try:
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise LocalV2AuthorityDenied(f"{label} is invalid") from exc
    if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        raise LocalV2AuthorityDenied(f"{label} is not canonical UTC")
    return parsed


def _check_digest(value: object, label: str) -> str:
    if type(value) is not str or not _DIGEST.fullmatch(value):
        raise LocalV2AuthorityDenied(f"{label} is not lowercase SHA-256")
    return value


def load_local_v2_trust_snapshot(
    raw_config: bytes,
    raw_status: bytes,
    *,
    expected_config_sha256: str,
    expected_status_sha256: str,
    expected_issuer_ref: str,
    expected_fingerprint: str,
    expected_purpose: str,
    now_utc: datetime,
) -> LocalV2TrustSnapshot:
    """Verify closed local trust/status bytes against independently supplied digest pins."""
    if type(raw_config) is not bytes or type(raw_status) is not bytes:
        raise LocalV2AuthorityDenied("trust config and status must be canonical bytes")
    config_digest = _check_digest(expected_config_sha256, "expected trust config digest")
    status_digest = _check_digest(expected_status_sha256, "expected trust status digest")
    if (type(expected_issuer_ref) is not str or not expected_issuer_ref
            or type(expected_purpose) is not str or not expected_purpose):
        raise LocalV2AuthorityDenied("expected issuer and purpose must be explicit")
    if type(now_utc) is not datetime or now_utc.tzinfo is None or now_utc.utcoffset() is None:
        raise LocalV2AuthorityDenied("use time must be timezone-aware")
    now = now_utc.astimezone(timezone.utc)
    if hashlib.sha256(raw_config).hexdigest() != config_digest or hashlib.sha256(raw_status).hexdigest() != status_digest:
        raise LocalV2AuthorityDenied("trust config or status digest mismatch")
    config = _canonical_document(raw_config, _CONFIG_FIELDS, "trust config")
    status = _canonical_document(raw_status, _STATUS_FIELDS, "trust status")
    if config["schema_id"] != _CONFIG_SCHEMA or status["schema_id"] != _STATUS_SCHEMA:
        raise LocalV2AuthorityDenied("unsupported local V2 trust schema")
    for name in ("config_id", "issuer_ref", "provenance_ref", "helper_path", "helper_bundle_identifier", "helper_team_identifier"):
        if type(config[name]) is not str or not config[name] or "\x00" in config[name]:
            raise LocalV2AuthorityDenied(f"trust config {name} is invalid")
    if config["algorithm"] != "ECDSA_P256_SHA256":
        raise LocalV2AuthorityDenied("unsupported local V2 trust algorithm")
    if config["classification"] not in ("TEST_ONLY", "OWNER_CONTROLLED_LOCAL"):
        raise LocalV2AuthorityDenied("trust classification is invalid")
    purposes = config["permitted_purposes"]
    if type(purposes) is not list or not purposes or any(type(x) is not str for x in purposes) or purposes != sorted(set(purposes)):
        raise LocalV2AuthorityDenied("trust purposes must be canonical unique values")
    if expected_purpose not in purposes:
        raise LocalV2AuthorityDenied("trust config does not permit the required purpose")
    if config["issuer_ref"] != expected_issuer_ref or config["fingerprint_sha256"] != expected_fingerprint:
        raise LocalV2AuthorityDenied("trust issuer or fingerprint pin mismatch")
    try:
        key = base64.b64decode(config["public_key_x963"], validate=True)
    except (ValueError, TypeError) as exc:
        raise LocalV2AuthorityDenied("trust public key encoding is invalid") from exc
    if len(key) != 65 or key[0] != 0x04 or base64.b64encode(key).decode("ascii") != config["public_key_x963"]:
        raise LocalV2AuthorityDenied("trust public key is not canonical P-256 X9.63")
    fingerprint = fingerprint_public_key(key)
    if config["fingerprint_sha256"] != fingerprint:
        raise LocalV2AuthorityDenied("trust public key fingerprint mismatch")
    config_start = _parse_time(config["effective_at"], "trust effective_at")
    config_end = _parse_time(config["expires_at"], "trust expires_at")
    if not config_start <= now < config_end:
        raise LocalV2AuthorityDenied("trust config is not currently valid")
    owner_local_profile = None
    if config["classification"] == "OWNER_CONTROLLED_LOCAL":
        owner_local_profile = _verify_owner_local_deployment(
            config, expected_purpose, (config_start, config_end),
        )
    if status["issuer_ref"] != expected_issuer_ref or status["fingerprint_sha256"] != fingerprint or status["status"] != "ACTIVE":
        raise LocalV2AuthorityDenied("trust status issuer, fingerprint, or status is invalid")
    checked = _parse_time(status["checked_at"], "trust status checked_at")
    valid_until = _parse_time(status["valid_until"], "trust status valid_until")
    sequence = status["sequence"]
    revoked = status["revoked_grant_ids"]
    if checked > now or valid_until <= now or valid_until > config_end or type(sequence) is not int or sequence <= 0:
        raise LocalV2AuthorityDenied("trust status is stale or invalid")
    if type(revoked) is not list or any(type(item) is not str or not item for item in revoked) or revoked != sorted(set(revoked)):
        raise LocalV2AuthorityDenied("revoked grant list is not canonical")
    if owner_local_profile is not None:
        identity = owner_local_profile.parsed.helper_identity
        helper_path = Path(identity.path)
    else:
        try:
            identity = HelperIdentity(config["helper_bundle_identifier"], config["helper_team_identifier"])
        except (ValueError, TypeError) as exc:
            raise LocalV2AuthorityDenied("trusted helper identity is invalid") from exc
        helper_path = Path(config["helper_path"])
    runtime = HelperRuntime(helper_path, identity, runner=_run_build_budgeted_helper)
    verifier = _build_signature_verifier(runtime)
    store = TrustStore({expected_issuer_ref: TrustAnchor(expected_issuer_ref, fingerprint, key)}, verifier)
    return LocalV2TrustSnapshot(
        expected_issuer_ref, fingerprint, config_digest, status_digest, expected_purpose, config["classification"],
        valid_until, tuple(revoked), store, _TRUST_SEAL,
    )


def _resolve_owner_local_role(expected_purpose: str) -> str:
    """Map a local V2 purpose to its required operational role, failing closed."""
    role = _OWNER_LOCAL_PURPOSE_ROLES.get(expected_purpose)
    if role is None:
        raise LocalV2AuthorityDenied(
            f"owner-controlled local trust does not permit unmapped purpose {expected_purpose!r}"
        )
    return role


def _require_owner_local_purpose_role(owner_local_profile, role: str, expected_purpose: str) -> None:
    """Enforce root-pinned permitted_roles for an owner-controlled local trust purpose.

    Serving hosts using OWNER_CONTROLLED_LOCAL in local_v2_session.py verify
    LOCAL_V2_SERVING, ORDINARY_V2_SOURCE_RIGHTS, and ORDINARY_V2_OUTPUT_ATTESTATION,
    so permitted_roles must pin RETRIEVAL, BUILD, and OUTPUT_ATTESTATION.
    """
    from vip_fvs.pilot_authority import PilotAuthorityUnavailable
    from vip_fvs.pilot_trust_config import require_pinned_operational_role

    try:
        require_pinned_operational_role(owner_local_profile, role)
    except PilotAuthorityUnavailable as exc:
        raise LocalV2AuthorityDenied(
            f"pinned operational trust profile does not permit role {role} for {expected_purpose}"
        ) from exc


def _verify_owner_local_deployment(
    config: Mapping[str, object],
    expected_purpose: str,
    validity_window: tuple[datetime, datetime],
):
    """Validate owner-controlled local trust against the root-pinned v3 deployment profile."""
    role = _resolve_owner_local_role(expected_purpose)
    owner_local_profile = _load_owner_local_deployment_profile()
    config_start, config_end = validity_window
    if not _owner_local_profile_matches(
        config, owner_local_profile.parsed, config_start=config_start, config_end=config_end,
    ):
        raise LocalV2AuthorityDenied(
            "ordinary trust config does not match the independently pinned owner deployment"
        )
    _require_owner_local_purpose_role(owner_local_profile, role, expected_purpose)
    return owner_local_profile


def _load_owner_local_deployment_profile():
    """Load the independently root-pinned full deployment identity for production trust."""
    from vip_fvs.pilot_trust_config import (
        VerifiedOperationalTrustConfig, _VERIFIED_CONFIG_SEAL, load_pinned_operational_trust_config,
    )
    from vip_fvs.pilot_authority import PilotAuthorityUnavailable

    try:
        profile = load_pinned_operational_trust_config()
    except PilotAuthorityUnavailable as exc:
        raise LocalV2AuthorityDenied("owner-controlled local trust requires the pinned v3 deployment profile") from exc
    if (type(profile) is not VerifiedOperationalTrustConfig or profile._seal is not _VERIFIED_CONFIG_SEAL
            or profile.parsed.schema_id != "vip_fvs.operational_trust_config.v3"
            or profile.parsed.helper_identity.signer_profile != "APPLE_DEVELOPMENT_LOCAL_V1"):
        raise LocalV2AuthorityDenied("owner-controlled local trust requires the full pinned v3 deployment identity")
    return profile


def _owner_local_profile_matches(config: Mapping[str, object], approved, *, config_start: datetime, config_end: datetime) -> bool:
    """Compare ordinary issuer/helper claims to a sealed root-loaded deployment profile."""
    identity = approved.helper_identity
    return bool(
        approved.schema_id == "vip_fvs.operational_trust_config.v3"
        and config["issuer_ref"] == approved.issuer_ref
        and config["algorithm"] == approved.algorithm
        and config["public_key_x963"] == base64.b64encode(approved.public_key).decode("ascii")
        and config["fingerprint_sha256"] == approved.fingerprint_sha256
        and config_start >= _parse_time(approved.effective_at, "owner deployment effective_at")
        and config_end <= _parse_time(approved.expires_at, "owner deployment expires_at")
        and config["helper_path"] == str(identity.path)
        and config["helper_bundle_identifier"] == identity.bundle_identifier
        and config["helper_team_identifier"] == identity.team_identifier
    )


def verify_local_v2_serving_grant(
    envelope_bytes: bytes,
    *,
    expected_grant_sha256: str,
    expected_trust_config_sha256: str,
    expected_status_sha256: str,
    expected_commitments: Mapping[str, object],
    trust: LocalV2TrustSnapshot,
    now_utc: datetime,
) -> VerifiedLocalV2ServingGrant:
    if type(trust) is not LocalV2TrustSnapshot or trust._seal is not _TRUST_SEAL:
        raise LocalV2AuthorityDenied("local V2 trust snapshot is not verifier-issued")
    if trust.purpose != "LOCAL_V2_SERVING" or trust.classification not in ("TEST_ONLY", "OWNER_CONTROLLED_LOCAL"):
        raise LocalV2AuthorityDenied("local V2 trust snapshot has an invalid purpose")
    if type(now_utc) is not datetime or now_utc.tzinfo is None or now_utc.utcoffset() is None:
        raise LocalV2AuthorityDenied("use time must be timezone-aware")
    if (expected_trust_config_sha256 != trust.config_sha256 or expected_status_sha256 != trust.status_sha256
            or now_utc.astimezone(timezone.utc) >= trust.valid_until):
        raise LocalV2AuthorityDenied("local V2 trust/status identity changed or expired")
    if hashlib.sha256(envelope_bytes).hexdigest() != _check_digest(expected_grant_sha256, "expected grant digest"):
        raise LocalV2AuthorityDenied("local V2 grant digest mismatch")
    try:
        envelope = parse_envelope(envelope_bytes)
        if envelope.to_bytes() != envelope_bytes:
            raise LocalV2AuthorityDenied("local V2 grant must be canonical")
        payload = envelope.payload
        if (type(payload.scope) not in (LocalV2ServingScope, LocalV2ServingExactQueryScope)
                or canonical_bytes(payload.scope.to_dict()) != canonical_bytes(dict(expected_commitments))):
            raise LocalV2AuthorityDenied("local V2 serving commitments mismatch")
        if payload.grant_id in trust.revoked_grant_ids:
            raise LocalV2AuthorityDenied("local V2 grant is revoked")
        expected = ExpectedGrantScope(
            "LOCAL_V2_SERVING", ("LOCAL_V2_SERVING",), (_PURPOSE_ARTIFACT,), _RETENTION_SCOPE, payload.scope,
        )
        proof = verify_grant(envelope_bytes, trust.trust_store, now_utc, expected)
        if proof.payload.boundary != "LOCAL_ONLY":
            raise LocalV2AuthorityDenied("local V2 grant boundary is not local")
        return VerifiedLocalV2ServingGrant(
            proof.payload, expected_grant_sha256, trust.config_sha256, trust.status_sha256,
            trust.valid_until, trust.test_only, _GRANT_SEAL,
        )
    except (VerificationDenied, TypeError, ValueError) as exc:
        if isinstance(exc, LocalV2AuthorityDenied):
            raise
        raise LocalV2AuthorityDenied("local V2 serving grant verification failed") from exc


def require_production_local_v2_grant(grant: VerifiedLocalV2ServingGrant) -> None:
    if type(grant) is not VerifiedLocalV2ServingGrant or grant._seal is not _GRANT_SEAL or grant.test_only:
        raise LocalV2AuthorityDenied("test-only or unverified local V2 grant cannot authorize serving")


def _reservation_identity(grant: VerifiedLocalV2ServingGrant) -> str:
    scope = grant.payload.scope
    identity = {
        "issuer_ref": grant.payload.issuer_ref, "grant_id": grant.payload.grant_id,
        "session_id": scope.session_id, "session_namespace": scope.session_namespace,
    }
    return hashlib.sha256(_RESERVATION_DOMAIN + canonical_bytes(identity)).hexdigest()


def _checked_reservation_root(root: Path, *, create: bool) -> Path:
    if not root.is_absolute():
        raise LocalV2AuthorityDenied("reservation root must be absolute")
    current = Path(root.anchor)
    for part in root.parts[1:]:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            if not create:
                raise LocalV2AuthorityDenied("reservation root does not exist")
            try:
                current.mkdir(mode=0o700)
            except FileExistsError:
                # Another process may have created this component; validate its
                # identity and permissions below before proceeding.
                pass
            try:
                info = current.lstat()
            except FileNotFoundError as exc:
                raise LocalV2AuthorityDenied("reservation root changed during creation") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise LocalV2AuthorityDenied("reservation root contains a symlink or non-directory")
        if info.st_uid not in (0, os.getuid()) or info.st_mode & 0o022:
            raise LocalV2AuthorityDenied("reservation root ownership or permissions are unsafe")
    final_info = root.lstat()
    if final_info.st_uid != os.getuid() or final_info.st_mode & 0o077:
        raise LocalV2AuthorityDenied("reservation root must be private to the current user")
    return root


def _reserve_local_v2_construction_at(root: Path, grant: VerifiedLocalV2ServingGrant) -> LocalV2ConstructionReservation:
    if type(grant) is not VerifiedLocalV2ServingGrant or grant._seal is not _GRANT_SEAL:
        raise LocalV2AuthorityDenied("construction reservation requires a verifier-issued grant")
    root = _checked_reservation_root(Path(root), create=True)
    root_fd = os.open(root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    lock_fd = None
    try:
        try:
            lock_fd = os.open(
                ".reservation.lock",
                os.O_RDWR | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                0o600,
                dir_fd=root_fd,
            )
        except FileExistsError:
            # A separate exclusive-create step avoids the observed Darwin
            # race in concurrent dir_fd-relative O_CREAT openat calls.
            # If the lock disappears here, fail closed rather than recreating
            # it or retrying against a potentially changed directory.
            lock_fd = os.open(
                ".reservation.lock",
                os.O_RDWR | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=root_fd,
            )
        lock_info = os.fstat(lock_fd)
        if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_uid != os.getuid() or lock_info.st_mode & 0o077:
            raise LocalV2AuthorityDenied("reservation lock file is unsafe")
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        reservation_id = _reservation_identity(grant)
        reserved_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        claims = {
            "schema_id": "vip_fvs.local_v2_construction_reservation.v1", "reservation_id": reservation_id,
            "grant_sha256": grant.grant_sha256, "trust_config_sha256": grant.trust_config_sha256,
            "status_sha256": grant.status_sha256, "session_namespace": grant.payload.scope.session_namespace,
            "application_commit": grant.payload.scope.application_commit, "application_tree": grant.payload.scope.application_tree,
            "reserved_at": reserved_at,
        }
        try:
            record_fd = os.open(reservation_id + ".json", os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600, dir_fd=root_fd)
        except FileExistsError as exc:
            raise LocalV2AuthorityDenied("local V2 construction grant already consumed") from exc
        with os.fdopen(record_fd, "wb") as stream:
            stream.write(canonical_bytes(claims))
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(root_fd)
        return LocalV2ConstructionReservation(reservation_id, grant.grant_sha256, grant.payload.scope.session_namespace, reserved_at, _GRANT_SEAL)
    finally:
        if lock_fd is not None:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)
        os.close(root_fd)


def reserve_local_v2_construction(grant: VerifiedLocalV2ServingGrant) -> LocalV2ConstructionReservation:
    """Consume the grant once in the fixed per-user application reservation root."""
    require_production_local_v2_grant(grant)
    return _reserve_local_v2_construction_at(_RESERVATION_ROOT, grant)


__all__ = [
    "LocalV2AuthorityDenied", "LocalV2StartupConfig", "LocalV2TrustSnapshot", "VerifiedLocalV2ServingGrant",
    "load_local_v2_startup_config",
    "LocalV2ConstructionReservation", "load_local_v2_trust_snapshot", "verify_local_v2_serving_grant",
    "require_production_local_v2_grant", "reserve_local_v2_construction",
]
