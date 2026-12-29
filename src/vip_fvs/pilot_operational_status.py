"""Signed issuer-status verification and durable local high-water tracking.

The public test verifier can only produce ``test_only=True`` records. Production
status is read from fixed deployment inputs after a root-loaded config exists;
there is no caller-selected verifier, status source, or trust anchor.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from types import MappingProxyType
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes
from vip_fvs.pilot_authority import PilotAuthorityUnavailable
from vip_fvs.source_authority.signature_check import TrustStore


STATUS_DOMAIN = b"VIP-FVS-PILOT-OPERATIONAL-STATUS/v1\x00"
STATUS_SCHEMA = "vip_fvs.operational_status.v1"
STATUS_PATH = Path("/Library/Application Support/Centaurioun/VIP/operational-status.json")
HIGH_WATER_PATH = Path.home() / "Library/Application Support/Centaurioun/VIP/status-high-water"
_FIELDS = frozenset({
    "schema_id", "issuer_ref", "fingerprint", "config_sha256", "release_sha256",
    "status_ref", "attempt_id", "sequence", "status", "checked_at", "issued_at", "expires_at",
})
_HEX = re.compile(r"^[0-9a-f]{64}$")
_ISSUER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_ATTEMPT = _ISSUER
_VERIFIED_STATUS_SEAL = object()


class OperationalStatusError(ValueError):
    """Malformed, stale, revoked, mismatched, or rolled-back issuer status."""


@dataclass(frozen=True)
class VerifiedOperationalStatus:
    """Immutable status proof. Caller-supplied trust can only mint test-only proof."""

    issuer_ref: str
    fingerprint: str
    status_ref: str
    config_sha256: str
    release_sha256: str
    attempt_id: str
    sequence: int
    status: str
    issued_at: str
    expires_at: str
    snapshot_sha256: str
    authenticated_sha256: str
    test_only: bool
    claims: Mapping[str, Any] = field(repr=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _VERIFIED_STATUS_SEAL:
            raise TypeError("VerifiedOperationalStatus is verifier-issued")
        object.__setattr__(self, "claims", MappingProxyType(dict(self.claims)))

    @property
    def checked_at(self) -> str:
        return self.issued_at


def _parse_time(value: object, field_name: str) -> datetime:
    if type(value) is not str or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", value):
        raise OperationalStatusError(f"operational status {field_name} is invalid")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise OperationalStatusError(f"operational status {field_name} is invalid") from exc


def _validate_payload(payload: object) -> dict[str, Any]:
    if type(payload) is not dict or set(payload) != _FIELDS:
        raise OperationalStatusError("operational status fields are not closed")
    if payload["schema_id"] != STATUS_SCHEMA:
        raise OperationalStatusError("unsupported operational status schema")
    if type(payload["issuer_ref"]) is not str or not _ISSUER.fullmatch(payload["issuer_ref"]):
        raise OperationalStatusError("operational status issuer is invalid")
    if type(payload["status_ref"]) is not str or not _ISSUER.fullmatch(payload["status_ref"]):
        raise OperationalStatusError("operational status reference is invalid")
    if type(payload["attempt_id"]) is not str or not _ATTEMPT.fullmatch(payload["attempt_id"]):
        raise OperationalStatusError("operational status attempt is invalid")
    for name in ("fingerprint", "config_sha256", "release_sha256"):
        if type(payload[name]) is not str or not _HEX.fullmatch(payload[name]):
            raise OperationalStatusError(f"operational status {name} is invalid")
    if type(payload["sequence"]) is not int or payload["sequence"] <= 0:
        raise OperationalStatusError("operational status sequence is invalid")
    if payload["status"] not in {"ACTIVE", "REVOKED", "SUSPENDED"}:
        raise OperationalStatusError("operational status value is invalid")
    checked = _parse_time(payload["checked_at"], "checked_at")
    issued = _parse_time(payload["issued_at"], "issued_at")
    expires = _parse_time(payload["expires_at"], "expires_at")
    if checked != issued or expires <= issued or expires - issued > timedelta(minutes=15):
        raise OperationalStatusError("operational status validity interval is invalid")
    return payload


def status_snapshot_sha256(payload: Mapping[str, object]) -> str:
    """Reproduce the frozen R240 initial-status projection digest."""
    return hashlib.sha256(canonical_bytes({
        "issuer_ref": payload["issuer_ref"], "fingerprint": payload["fingerprint"],
        "status_ref": payload["status_ref"], "status": payload["status"],
        "checked_at": payload["checked_at"],
    })).hexdigest()


def authenticated_status_sha256(payload: Mapping[str, object]) -> str:
    """Digest the complete signed status claims for same-sequence and high-water checks."""
    return hashlib.sha256(canonical_bytes(dict(payload))).hexdigest()


def check_status_progress(previous: Mapping[str, object], current: Mapping[str, object]) -> str:
    """Compare authenticated status claims; equal sequence requires identical bytes."""
    old = _validate_payload(dict(previous))
    new = _validate_payload(dict(current))
    if old["issuer_ref"] != new["issuer_ref"]:
        raise OperationalStatusError("operational status issuer changed")
    old_sequence, new_sequence = old["sequence"], new["sequence"]
    old_digest, new_digest = authenticated_status_sha256(old), authenticated_status_sha256(new)
    if new_sequence < old_sequence:
        raise OperationalStatusError("operational status sequence rollback")
    if new_sequence == old_sequence and new_digest != old_digest:
        raise OperationalStatusError("operational status same-sequence contradiction")
    return new_digest


def _verify_envelope(
    raw: bytes,
    *,
    trust_store: TrustStore,
    now_utc: str | datetime,
    expected_config_sha256: str | None,
    expected_release_sha256: str | None,
    expected_attempt_id: str | None,
    test_only: bool,
) -> VerifiedOperationalStatus:
    if type(raw) is not bytes:
        raise OperationalStatusError("operational status envelope must be bytes")
    try:
        document = json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise OperationalStatusError("operational status envelope is invalid JSON") from exc
    if (type(document) is not dict or set(document) != {"algorithm", "payload", "signature"}
            or document["algorithm"] != "ECDSA_P256_SHA256"):
        raise OperationalStatusError("operational status envelope fields are invalid")
    if canonical_bytes(document) != raw:
        raise OperationalStatusError("operational status envelope must be canonical")
    payload = _validate_payload(document["payload"])
    for name, expected in (("config_sha256", expected_config_sha256),
                           ("release_sha256", expected_release_sha256),
                           ("attempt_id", expected_attempt_id)):
        if expected is not None and payload[name] != expected:
            raise OperationalStatusError(f"operational status {name} mismatch")
    if trust_store.verifier is None:
        raise PilotAuthorityUnavailable("operational status signature verifier is unavailable")
    anchor = trust_store.anchors.get(payload["issuer_ref"])
    if anchor is None or anchor.issuer_ref != payload["issuer_ref"]:
        raise OperationalStatusError("operational status issuer is not trusted")
    from vip_fvs.source_authority.contracts import fingerprint_public_key

    if (anchor.fingerprint != fingerprint_public_key(anchor.public_key)
            or payload["fingerprint"] != anchor.fingerprint):
        raise OperationalStatusError("operational status issuer fingerprint is invalid")
    signature_text = document["signature"]
    if type(signature_text) is not str:
        raise OperationalStatusError("operational status signature is invalid")
    import base64

    try:
        signature = base64.b64decode(signature_text, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise OperationalStatusError("operational status signature is invalid") from exc
    if base64.b64encode(signature).decode("ascii") != signature_text:
        raise OperationalStatusError("operational status signature is noncanonical")
    try:
        valid_signature = trust_store.verifier.verify(
            anchor.public_key, STATUS_DOMAIN + canonical_bytes(payload), signature,
        )
    except Exception as exc:
        raise OperationalStatusError("operational status signature verification failed") from exc
    if valid_signature is not True:
        raise OperationalStatusError("operational status signature verification failed")
    now = _parse_time(now_utc, "verification_time") if type(now_utc) is str else now_utc
    if not isinstance(now, datetime) or now.tzinfo is None:
        raise OperationalStatusError("operational status verification time must be timezone-aware")
    issued, expires = _parse_time(payload["issued_at"], "issued_at"), _parse_time(payload["expires_at"], "expires_at")
    now = now.astimezone(timezone.utc)
    if issued > now + timedelta(seconds=60):
        raise OperationalStatusError("operational status is too far in the future")
    if now - issued > timedelta(minutes=5):
        raise OperationalStatusError("operational status is not fresh")
    if expires <= now:
        raise OperationalStatusError("operational status is expired")
    digest = status_snapshot_sha256(payload)
    full_digest = authenticated_status_sha256(payload)
    return VerifiedOperationalStatus(
        payload["issuer_ref"], payload["fingerprint"], payload["status_ref"],
        payload["config_sha256"], payload["release_sha256"],
        payload["attempt_id"], payload["sequence"], payload["status"],
        payload["issued_at"], payload["expires_at"], digest, full_digest,
        test_only, payload,
        _seal=_VERIFIED_STATUS_SEAL,
    )


def verify_test_operational_status(
    raw: bytes,
    *,
    trust_store: TrustStore,
    now_utc: str | datetime,
    expected_config_sha256: str | None = None,
    expected_release_sha256: str | None = None,
    expected_attempt_id: str | None = None,
) -> VerifiedOperationalStatus:
    """Verify a signed fixture using caller-owned trust; result is always test-only."""
    if type(trust_store) is not TrustStore:
        raise OperationalStatusError("caller-owned test trust store required")
    return _verify_envelope(
        raw, trust_store=trust_store, now_utc=now_utc,
        expected_config_sha256=expected_config_sha256,
        expected_release_sha256=expected_release_sha256,
        expected_attempt_id=expected_attempt_id, test_only=True,
    )


class StatusHighWaterStore:
    """Owner-only local rollback record; not resistant to a privileged host user."""

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)

    def _prepare_directory(self) -> None:
        if self.directory.is_symlink():
            raise OperationalStatusError("status high-water directory is a symlink")
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        metadata = self.directory.lstat()
        if not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.geteuid():
            raise OperationalStatusError("status high-water directory owner or type is invalid")
        if stat.S_IMODE(metadata.st_mode) & 0o077:
            raise OperationalStatusError("status high-water directory permissions are too broad")

    def _path(self, issuer_ref: str) -> Path:
        if type(issuer_ref) is not str or not _ISSUER.fullmatch(issuer_ref):
            raise OperationalStatusError("status high-water issuer is invalid")
        name = hashlib.sha256(issuer_ref.encode("utf-8")).hexdigest() + ".json"
        return self.directory / name

    def read(self, issuer_ref: str) -> tuple[int, str] | None:
        self._prepare_directory()
        path = self._path(issuer_ref)
        if path.is_symlink():
            raise OperationalStatusError("status high-water file is a symlink")
        if not path.exists():
            return None
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            metadata = os.fstat(fd)
            if (not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.geteuid()
                    or stat.S_IMODE(metadata.st_mode) != 0o600 or metadata.st_nlink != 1):
                raise OperationalStatusError("status high-water file permissions or identity are invalid")
            chunks = []
            while True:
                chunk = os.read(fd, 4096)
                if not chunk:
                    break
                chunks.append(chunk)
                if sum(map(len, chunks)) > 4096:
                    raise OperationalStatusError("status high-water record is too large")
        finally:
            os.close(fd)
        try:
            record = json.loads(b"".join(chunks).decode("ascii"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise OperationalStatusError("status high-water record is malformed") from exc
        if type(record) is not dict or set(record) != {"issuer_ref", "sequence", "snapshot_sha256"}:
            raise OperationalStatusError("status high-water fields are invalid")
        if (record["issuer_ref"] != issuer_ref or type(record["sequence"]) is not int
                or record["sequence"] < 1 or type(record["snapshot_sha256"]) is not str
                or not _HEX.fullmatch(record["snapshot_sha256"])):
            raise OperationalStatusError("status high-water identity is invalid")
        return record["sequence"], record["snapshot_sha256"]

    def advance(self, issuer_ref: str, sequence: int, snapshot_sha256: str) -> tuple[int, str]:
        if type(sequence) is not int or sequence < 1 or type(snapshot_sha256) is not str or not _HEX.fullmatch(snapshot_sha256):
            raise OperationalStatusError("status high-water value is invalid")
        self._prepare_directory()
        path = self._path(issuer_ref)
        lock_path = path.with_suffix(".lock")
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            lock_meta = os.fstat(lock_fd)
            if not stat.S_ISREG(lock_meta.st_mode) or lock_meta.st_uid != os.geteuid() or stat.S_IMODE(lock_meta.st_mode) != 0o600:
                raise OperationalStatusError("status high-water lock identity is invalid")
            fcntl.flock(lock_fd, fcntl.LOCK_EX)
            previous = self.read(issuer_ref)
            if previous is not None:
                old_sequence, old_digest = previous
                if sequence < old_sequence:
                    raise OperationalStatusError("status high-water sequence rollback")
                if sequence == old_sequence and snapshot_sha256 != old_digest:
                    raise OperationalStatusError("status high-water same-sequence contradiction")
                if sequence == old_sequence:
                    return previous
            record = canonical_bytes({"issuer_ref": issuer_ref, "sequence": sequence,
                                      "snapshot_sha256": snapshot_sha256})
            temporary = self.directory / ("." + path.name + "." + str(os.getpid()) + ".tmp")
            temp_fd = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
            try:
                os.write(temp_fd, record)
                os.fsync(temp_fd)
            finally:
                os.close(temp_fd)
            os.replace(temporary, path)
            directory_fd = os.open(self.directory, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
            return sequence, snapshot_sha256
        finally:
            os.close(lock_fd)


def _require_status_within_config_window(status: VerifiedOperationalStatus, trust_config: Any) -> None:
    issued = _parse_time(status.issued_at, "issued_at")
    expires = _parse_time(status.expires_at, "expires_at")
    effective_at = _parse_time(trust_config.parsed.effective_at, "config.effective_at")
    config_expires = _parse_time(trust_config.parsed.expires_at, "config.expires_at")
    if issued < effective_at or expires > config_expires:
        raise OperationalStatusError("operational status validity window exceeds pinned configuration")


def load_current_operational_status(
    *,
    expected_release_sha256: str,
    expected_attempt_id: str,
) -> VerifiedOperationalStatus:
    """Refresh status from the fixed signed deployment file and user-local high-water."""
    from vip_fvs.pilot_trust_config import (
        load_pinned_operational_trust_config,
        require_pinned_operational_trust_active,
    )

    trust_config = load_pinned_operational_trust_config()
    now_utc = datetime.now(timezone.utc)
    require_pinned_operational_trust_active(trust_config, now_utc)
    try:
        raw = STATUS_PATH.read_bytes()
    except OSError as exc:
        raise PilotAuthorityUnavailable("independently authenticated issuer status is unavailable") from exc
    status = _verify_envelope(
        raw, trust_store=trust_config.trust_store, now_utc=now_utc,
        expected_config_sha256=trust_config.parsed.config_sha256,
        expected_release_sha256=expected_release_sha256,
        expected_attempt_id=expected_attempt_id, test_only=False,
    )
    _require_status_within_config_window(status, trust_config)
    if status.status != "ACTIVE":
        raise OperationalStatusError("operational issuer status is not active")
    high_water = StatusHighWaterStore(HIGH_WATER_PATH)
    previous = high_water.read(status.issuer_ref)
    if previous is not None:
        seq, digest = previous
        if status.sequence < seq:
            raise OperationalStatusError("status high-water sequence rollback")
        if status.sequence == seq and status.authenticated_sha256 != digest:
            raise OperationalStatusError("status high-water same-sequence contradiction")
        if status.sequence == seq and status.authenticated_sha256 == digest:
            pass
    high_water.advance(status.issuer_ref, status.sequence, status.authenticated_sha256)
    return status


__all__ = [
    "OperationalStatusError", "StatusHighWaterStore", "VerifiedOperationalStatus",
    "check_status_progress", "load_current_operational_status", "status_snapshot_sha256",
    "verify_test_operational_status",
]
