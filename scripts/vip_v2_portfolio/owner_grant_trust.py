"""Offline, synthetic owner-grant verification primitives.

This module does not issue grants, authenticate a human, persist trust state,
consume attempts, reserve leases, activate admission, or establish READY.
Callers must supply independently pinned SSH public-key anchors and a verifier
for the current local trust-state evidence. Profile A provides
LOCAL_CONSISTENCY_ONLY / WHOLE_STATE_ROLLBACK_NOT_CERTIFIED; it does not claim a
hardware-protected monotonic root. Callers supply a Profile A local OS clock
observation, which is an assumption with consistency checks and is not
authenticated UTC. This module does not provide a production trusted-time source.
No SSH signature implies fresh human approval or biometric interaction.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile

from vip_v2_portfolio.profile_a_time import (
    LOCAL_OS_CLOCK_ASSUMED,
    ClockObservation,
    ProfileATimeError,
    ResolvedLocalTime,
    assert_snapshot_fresh,
    resolve_local_time,
)


GRANT_SCHEMA = "VIP_V2_OWNER_GRANT_V1"
REVOCATION_SCHEMA = "VIP_V2_REVOCATION_SNAPSHOT_V1"
GRANT_SIGNATURE_NAMESPACE = "vip-v2-owner-grant-v1"
REVOCATION_SIGNATURE_NAMESPACE = "vip-v2-revocation-snapshot-v1"
REVOCATION_SNAPSHOT_MAX_AGE_SECONDS = 3600
TRUST_STATE_CAPABILITY = "LOCAL_CONSISTENCY_ONLY"
TRUST_STATE_ROLLBACK_STATUS = "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"

_GRANT_KEYS = frozenset(
    {
        "schema", "portfolio_id", "h0_id", "node_id", "grant_id", "attempt_id",
        "source_commit", "source_tree", "consumed_contracts", "operations", "paths",
        "commands", "resources", "issuer_id", "issued_at", "expires_at",
    }
)
_SCOPE_KEYS = (
    "portfolio_id", "h0_id", "node_id", "grant_id", "attempt_id", "source_commit",
    "source_tree", "consumed_contracts", "operations", "paths", "commands", "resources",
)
_REVOCATION_KEYS = frozenset(
    {"schema", "sequence", "generated_at", "revoked_grant_ids", "revoked_attempt_ids"}
)
_GIT_OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_UTC_SECONDS = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")


class OwnerGrantVerificationError(ValueError):
    """Owner-grant or trust-state evidence is invalid or insufficient."""


@dataclass(frozen=True, slots=True)
class TrustAnchors:
    """Out-of-band pinned OpenSSH allowed_signers records.

    Owner-grant and revocation keys are separate policy inputs. Updating or
    revoking either anchor is an external trust-administration operation.
    """

    owner_grant_allowed_signers: bytes
    revocation_allowed_signers: bytes
    revocation_issuer: str


@dataclass(frozen=True, slots=True)
class TrustStateEvidence:
    """Local record evidence presented to the caller's state verifier.

    ``proof`` is an exact checkpoint binding checked by that callback; bytes in
    this field are not cryptographic proof or rollback protection by themselves.
    """

    revocation_snapshot: bytes
    revocation_signature: bytes
    high_water_sequence: int
    high_water_digest: str
    known_revoked_grant_ids: frozenset[str]
    known_revoked_attempt_ids: frozenset[str]
    proof: bytes
    capability_status: str = TRUST_STATE_CAPABILITY
    rollback_status: str = TRUST_STATE_ROLLBACK_STATUS
    clock_observation: ClockObservation | None = None


@dataclass(frozen=True, slots=True)
class AuthenticatedTrustState:
    """Validated high-water state returned by the local-state callback.

    Constructing this dataclass does not itself authenticate or validate its
    values. Profile A callbacks validate retained local records and fail
    closed on corruption or ambiguity. They do not protect against whole-state
    rollback or authenticate the operating-system clock.
    """

    high_water_sequence: int
    high_water_digest: str
    known_revoked_grant_ids: frozenset[str]
    known_revoked_attempt_ids: frozenset[str]
    capability_status: str = TRUST_STATE_CAPABILITY
    rollback_status: str = TRUST_STATE_ROLLBACK_STATUS
    resolved_local_time: ResolvedLocalTime | None = None


@dataclass(frozen=True, slots=True)
class VerifiedOwnerGrant:
    """Exact synthetic scope authenticated by this verifier invocation."""

    grant_id: str
    attempt_id: str
    issuer_id: str
    source_commit: str
    source_tree: str
    revocation_sequence: int
    revocation_snapshot_digest: str
    time_assurance: str
    time_continuity: str
    trust_capability: str
    rollback_status: str


def _reject_duplicate_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise OwnerGrantVerificationError("duplicate JSON object key")
        result[key] = value
    return result


def _parse_canonical_object(raw: bytes, *, label: str) -> dict[str, object]:
    if not isinstance(raw, bytes) or not raw:
        raise OwnerGrantVerificationError(f"{label} must be non-empty bytes")
    try:
        decoded = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_pairs,
            parse_constant=lambda value: (_ for _ in ()).throw(
                OwnerGrantVerificationError(f"{label} contains invalid numeric constant {value}")
            ),
        )
    except OwnerGrantVerificationError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise OwnerGrantVerificationError(f"{label} is not valid UTF-8 JSON") from exc
    if not isinstance(decoded, dict):
        raise OwnerGrantVerificationError(f"{label} must be a JSON object")
    _validate_json_value(decoded, label=label)
    if canonical_json(decoded) != raw:
        raise OwnerGrantVerificationError(f"{label} bytes are not canonical")
    return decoded


def _validate_json_value(value: object, *, label: str) -> None:
    if value is None or isinstance(value, (bool, float)):
        raise OwnerGrantVerificationError(f"{label} contains an unsupported JSON value")
    if isinstance(value, str):
        if any(ord(ch) < 0x20 for ch in value):
            raise OwnerGrantVerificationError(f"{label} contains a control character")
        return
    if isinstance(value, int):
        return
    if isinstance(value, list):
        for item in value:
            _validate_json_value(item, label=label)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise OwnerGrantVerificationError(f"{label} object keys must be strings")
            _validate_json_value(key, label=label)
            _validate_json_value(item, label=label)
        return
    raise OwnerGrantVerificationError(f"{label} contains an unsupported JSON value")


def canonical_json(value: Mapping[str, object]) -> bytes:
    """Serialize the closed JSON value subset used by V1 envelopes."""
    try:
        _validate_json_value(dict(value), label="canonical JSON")
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        if isinstance(exc, OwnerGrantVerificationError):
            raise
        raise OwnerGrantVerificationError("value cannot be canonically serialized") from exc


def _required_text(record: Mapping[str, object], field: str) -> str:
    value = record.get(field)
    if not isinstance(value, str) or not value or value != value.strip():
        raise OwnerGrantVerificationError(f"{field} must be a non-empty canonical string")
    return value


def _parse_utc_seconds(value: object, *, field: str) -> datetime:
    if not isinstance(value, str) or _UTC_SECONDS.fullmatch(value) is None:
        raise OwnerGrantVerificationError(f"{field} must use UTC RFC3339 seconds ending in Z")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise OwnerGrantVerificationError(f"{field} is not a valid UTC timestamp") from exc


def _text_array(record: Mapping[str, object], field: str) -> tuple[str, ...]:
    raw = record.get(field)
    if not isinstance(raw, list) or not raw:
        raise OwnerGrantVerificationError(f"{field} must be a non-empty array")
    if any(not isinstance(item, str) or not item or item != item.strip() for item in raw):
        raise OwnerGrantVerificationError(f"{field} must contain non-empty canonical strings")
    if raw != sorted(set(raw)):
        raise OwnerGrantVerificationError(f"{field} must be sorted and unique")
    return tuple(raw)


def _validate_commands(raw: object) -> tuple[tuple[str, ...], ...]:
    if not isinstance(raw, list) or not raw:
        raise OwnerGrantVerificationError("commands must be a non-empty array of argv arrays")
    commands: list[tuple[str, ...]] = []
    for command in raw:
        if not isinstance(command, list) or not command:
            raise OwnerGrantVerificationError("each command must be a non-empty argv array")
        if any(not isinstance(part, str) or not part or part != part.strip() for part in command):
            raise OwnerGrantVerificationError("command argv values must be non-empty canonical strings")
        if not Path(command[0]).is_absolute():
            raise OwnerGrantVerificationError("command executable must be an absolute path")
        commands.append(tuple(command))
    serialized = [canonical_json({"argv": list(command)}) for command in commands]
    if serialized != sorted(set(serialized)):
        raise OwnerGrantVerificationError("commands must be sorted and unique")
    return tuple(commands)


def _validate_paths(raw: Mapping[str, object]) -> tuple[str, ...]:
    paths = _text_array(raw, "paths")
    for value in paths:
        path = PurePosixPath(value)
        if (
            path.is_absolute()
            or "\\" in value
            or any(part in ("", ".", "..") for part in value.split("/"))
        ):
            raise OwnerGrantVerificationError("paths must be canonical repository-relative paths")
        if str(path) != value:
            raise OwnerGrantVerificationError("paths must use canonical POSIX spelling")
    return paths


def _validate_contracts(raw: object) -> dict[str, str]:
    if not isinstance(raw, dict) or not raw:
        raise OwnerGrantVerificationError("consumed_contracts must be a non-empty object")
    result: dict[str, str] = {}
    for name, fingerprint in raw.items():
        if not isinstance(name, str) or not name or name != name.strip():
            raise OwnerGrantVerificationError("contract names must be canonical non-empty strings")
        if not isinstance(fingerprint, str) or _SHA256.fullmatch(fingerprint) is None:
            raise OwnerGrantVerificationError("contract fingerprints must be lowercase SHA-256 hex")
        result[name] = fingerprint
    return result


def _validate_grant(raw: dict[str, object], *, expected_scope: Mapping[str, object], now: datetime | None) -> None:
    if set(raw) != _GRANT_KEYS or raw.get("schema") != GRANT_SCHEMA:
        raise OwnerGrantVerificationError("owner grant has unsupported schema or fields")
    for field in ("portfolio_id", "h0_id", "node_id", "grant_id", "attempt_id", "issuer_id"):
        _required_text(raw, field)
    for field in ("source_commit", "source_tree"):
        value = _required_text(raw, field)
        if _GIT_OID.fullmatch(value) is None:
            raise OwnerGrantVerificationError(f"{field} must be a lowercase full Git object ID")
    contracts = _validate_contracts(raw.get("consumed_contracts"))
    if _text_array(raw, "operations") == () or _text_array(raw, "resources") == ():
        raise OwnerGrantVerificationError("operations and resources cannot be empty")
    paths = _validate_paths(raw)
    commands = _validate_commands(raw.get("commands"))
    normalized_scope = {
        "portfolio_id": raw["portfolio_id"], "h0_id": raw["h0_id"], "node_id": raw["node_id"],
        "grant_id": raw["grant_id"], "attempt_id": raw["attempt_id"],
        "source_commit": raw["source_commit"], "source_tree": raw["source_tree"],
        "consumed_contracts": contracts, "operations": _text_array(raw, "operations"),
        "paths": paths, "commands": commands, "resources": _text_array(raw, "resources"),
    }
    if not isinstance(expected_scope, Mapping) or set(expected_scope) != set(_SCOPE_KEYS):
        raise OwnerGrantVerificationError("expected scope must provide every exact binding field")
    expected_normalized = dict(expected_scope)
    expected_normalized["consumed_contracts"] = dict(expected_normalized.get("consumed_contracts", {}))
    for field in ("operations", "paths", "resources"):
        value = expected_normalized.get(field)
        if not isinstance(value, (list, tuple)):
            raise OwnerGrantVerificationError(f"expected {field} must be an ordered sequence")
        expected_normalized[field] = tuple(value)
    expected_commands = expected_normalized.get("commands")
    if not isinstance(expected_commands, (list, tuple)):
        raise OwnerGrantVerificationError("expected commands must be an ordered sequence")
    expected_normalized["commands"] = tuple(tuple(command) for command in expected_commands)
    if normalized_scope != expected_normalized:
        raise OwnerGrantVerificationError("owner grant scope does not match the exact expected scope")
    issued = _parse_utc_seconds(raw.get("issued_at"), field="issued_at")
    expires = _parse_utc_seconds(raw.get("expires_at"), field="expires_at")
    if now is not None:
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise OwnerGrantVerificationError("verification time must be timezone-aware")
        now_utc = now.astimezone(timezone.utc)
        if not issued <= now_utc < expires:
            raise OwnerGrantVerificationError("owner grant is not currently within its validity interval")


def _validate_snapshot(raw: dict[str, object], *, now: datetime) -> tuple[int, datetime, frozenset[str], frozenset[str]]:
    if set(raw) != _REVOCATION_KEYS or raw.get("schema") != REVOCATION_SCHEMA:
        raise OwnerGrantVerificationError("revocation snapshot has unsupported schema or fields")
    sequence = raw.get("sequence")
    if type(sequence) is not int or sequence <= 0:
        raise OwnerGrantVerificationError("revocation sequence must be a positive integer")
    generated = _parse_utc_seconds(raw.get("generated_at"), field="generated_at")
    now_utc = now.astimezone(timezone.utc)
    age = (now_utc - generated).total_seconds()
    if age < 0:
        raise OwnerGrantVerificationError("revocation snapshot timestamp is in the future")
    if age > REVOCATION_SNAPSHOT_MAX_AGE_SECONDS:
        raise OwnerGrantVerificationError("revocation snapshot is stale")
    grant_ids = frozenset(_text_array_allow_empty(raw, "revoked_grant_ids"))
    attempt_ids = frozenset(_text_array_allow_empty(raw, "revoked_attempt_ids"))
    return sequence, generated, grant_ids, attempt_ids


def _text_array_allow_empty(raw: Mapping[str, object], field: str) -> tuple[str, ...]:
    values = raw.get(field)
    if not isinstance(values, list):
        raise OwnerGrantVerificationError(f"{field} must be an array")
    if any(not isinstance(value, str) or not value or value != value.strip() for value in values):
        raise OwnerGrantVerificationError(f"{field} must contain canonical non-empty strings")
    if values != sorted(set(values)):
        raise OwnerGrantVerificationError(f"{field} must be sorted and unique")
    return tuple(values)


def _verify_ssh_signature(
    payload: bytes,
    signature: bytes,
    *,
    namespace: str,
    principal: str,
    allowed_signers: bytes,
    ssh_keygen: str,
) -> None:
    """Verify exact payload bytes with OpenSSH; never reads keys or uses shell."""
    executable = Path(ssh_keygen)
    if not executable.is_absolute() or not executable.is_file() or not os.access(executable, os.X_OK):
        raise OwnerGrantVerificationError("absolute executable ssh-keygen is unavailable")
    if not payload or not signature or not allowed_signers or not principal:
        raise OwnerGrantVerificationError("signature, payload, principal, and trust anchor are required")
    try:
        with tempfile.TemporaryDirectory(prefix="vipv2-owner-trust-") as temp_dir:
            root = Path(temp_dir)
            allowed_path = root / "allowed_signers"
            signature_path = root / "signature"
            allowed_path.write_bytes(allowed_signers)
            signature_path.write_bytes(signature)
            result = subprocess.run(
                [
                    str(executable), "-Y", "verify", "-f", str(allowed_path), "-I", principal,
                    "-n", namespace, "-s", str(signature_path),
                ],
                input=payload,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=temp_dir,
                env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                shell=False,
                check=False,
            )
    except (OSError, subprocess.SubprocessError) as exc:
        raise OwnerGrantVerificationError("OpenSSH signature verification unavailable") from exc
    if result.returncode != 0:
        raise OwnerGrantVerificationError("OpenSSH signature verification failed")


def verify_owner_grant(
    envelope: bytes,
    signature: bytes,
    *,
    expected_scope: Mapping[str, object],
    anchors: TrustAnchors,
    trust_state_evidence: TrustStateEvidence | None,
    trust_state_verifier: Callable[[TrustStateEvidence, ClockObservation], AuthenticatedTrustState] | None,
    current_observation: ClockObservation | None,
    ssh_keygen: str = "/usr/bin/ssh-keygen",
) -> VerifiedOwnerGrant:
    """Verify a synthetic owner-grant envelope using offline trust inputs.

    The trust-state callback validates the exact retained local state. This
    function accepts only a snapshot whose digest and sequence exactly equal
    that state; it never
    advances the high-water mark itself. A newer snapshot must first be
    authenticated and durably committed by the caller. Cached state can expose
    the documented up-to-one-hour revocation window: an unseen revocation is
    unknowable until a fresher trusted snapshot arrives.
    """
    if not isinstance(anchors, TrustAnchors):
        raise OwnerGrantVerificationError("pinned trust anchors are required")
    if not isinstance(trust_state_evidence, TrustStateEvidence) or trust_state_verifier is None:
        raise OwnerGrantVerificationError("validated local trust state is required")
    if not isinstance(current_observation, ClockObservation):
        raise OwnerGrantVerificationError("Profile A local clock observation is required")
    if not isinstance(trust_state_evidence.clock_observation, ClockObservation):
        raise OwnerGrantVerificationError("persisted Profile A clock observation is required")
    if (
        trust_state_evidence.capability_status != TRUST_STATE_CAPABILITY
        or trust_state_evidence.rollback_status != TRUST_STATE_ROLLBACK_STATUS
    ):
        raise OwnerGrantVerificationError("trust-state capability status is unsupported")
    raw_grant = _parse_canonical_object(envelope, label="owner grant")
    # Structural and exact-scope checks precede any callback that may persist
    # a clock observation. Time bounds are checked after the callback binds it.
    _validate_grant(raw_grant, expected_scope=expected_scope, now=None)
    issuer = _required_text(raw_grant, "issuer_id")
    _verify_ssh_signature(
        envelope, signature, namespace=GRANT_SIGNATURE_NAMESPACE, principal=issuer,
        allowed_signers=anchors.owner_grant_allowed_signers, ssh_keygen=ssh_keygen,
    )

    try:
        authenticated = trust_state_verifier(trust_state_evidence, current_observation)
    except Exception as exc:
        raise OwnerGrantVerificationError("local trust-state verification failed") from exc
    if not isinstance(authenticated, AuthenticatedTrustState):
        raise OwnerGrantVerificationError("local trust-state verifier returned invalid state")
    if (
        authenticated.high_water_sequence != trust_state_evidence.high_water_sequence
        or authenticated.high_water_digest != trust_state_evidence.high_water_digest
        or authenticated.known_revoked_grant_ids != trust_state_evidence.known_revoked_grant_ids
        or authenticated.known_revoked_attempt_ids != trust_state_evidence.known_revoked_attempt_ids
        or authenticated.capability_status != TRUST_STATE_CAPABILITY
        or authenticated.rollback_status != TRUST_STATE_ROLLBACK_STATUS
    ):
        raise OwnerGrantVerificationError("local trust state does not match validated evidence")

    snapshot_bytes = trust_state_evidence.revocation_snapshot
    raw_snapshot = _parse_canonical_object(snapshot_bytes, label="revocation snapshot")
    resolved_time = authenticated.resolved_local_time
    if (
        not isinstance(resolved_time, ResolvedLocalTime)
        or resolved_time.assurance != LOCAL_OS_CLOCK_ASSUMED
        or resolved_time.continuity not in {"INITIAL_BASELINE", "SAME_BOOT", "BOOT_BOUNDARY_ASSUMED"}
    ):
        raise OwnerGrantVerificationError("Profile A resolved local time is missing or unsupported")
    try:
        expected_resolved_time = resolve_local_time(current_observation, trust_state_evidence.clock_observation)
    except ProfileATimeError as exc:
        raise OwnerGrantVerificationError("Profile A clock transition is invalid") from exc
    if resolved_time != expected_resolved_time:
        raise OwnerGrantVerificationError("local trust verifier returned a different clock transition")
    now = resolved_time.now_utc
    _validate_grant(raw_grant, expected_scope=expected_scope, now=now)
    sequence, generated_at, revoked_grants, revoked_attempts = _validate_snapshot(raw_snapshot, now=now)
    try:
        assert_snapshot_fresh(generated_at, resolved_time)
    except ProfileATimeError as exc:
        raise OwnerGrantVerificationError("revocation snapshot freshness refused by Profile A time") from exc
    snapshot_digest = hashlib.sha256(snapshot_bytes).hexdigest()
    high_water = authenticated.high_water_sequence
    if sequence < high_water:
        raise OwnerGrantVerificationError("revocation snapshot rollback detected")
    if sequence > high_water:
        raise OwnerGrantVerificationError("revocation snapshot is not committed at the local high-water mark")
    if snapshot_digest != authenticated.high_water_digest:
        raise OwnerGrantVerificationError("revocation snapshot digest differs from local high-water state")
    if (
        type(high_water) is not int
        or high_water <= 0
        or not isinstance(authenticated.high_water_digest, str)
        or _SHA256.fullmatch(authenticated.high_water_digest) is None
    ):
        raise OwnerGrantVerificationError("local trust high-water state is invalid")
    if not isinstance(trust_state_evidence.proof, bytes) or not trust_state_evidence.proof:
        raise OwnerGrantVerificationError("local trust-state checkpoint proof is unavailable")
    if not isinstance(anchors.revocation_issuer, str) or not anchors.revocation_issuer:
        raise OwnerGrantVerificationError("pinned revocation signer is required")
    _verify_ssh_signature(
        snapshot_bytes, trust_state_evidence.revocation_signature,
        namespace=REVOCATION_SIGNATURE_NAMESPACE, principal=anchors.revocation_issuer,
        allowed_signers=anchors.revocation_allowed_signers, ssh_keygen=ssh_keygen,
    )

    grant_id = raw_grant["grant_id"]
    attempt_id = raw_grant["attempt_id"]
    if (
        grant_id in revoked_grants
        or attempt_id in revoked_attempts
        or grant_id in authenticated.known_revoked_grant_ids
        or attempt_id in authenticated.known_revoked_attempt_ids
    ):
        raise OwnerGrantVerificationError("owner grant or attempt is revoked")
    return VerifiedOwnerGrant(
        grant_id=grant_id,
        attempt_id=attempt_id,
        issuer_id=issuer,
        source_commit=raw_grant["source_commit"],
        source_tree=raw_grant["source_tree"],
        revocation_sequence=sequence,
        revocation_snapshot_digest=snapshot_digest,
        time_assurance=resolved_time.assurance,
        time_continuity=resolved_time.continuity,
        trust_capability=authenticated.capability_status,
        rollback_status=authenticated.rollback_status,
    )
