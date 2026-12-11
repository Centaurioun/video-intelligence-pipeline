"""Verification and durable single-use reservations for ordinary V2 BUILD grants."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import fcntl
import hashlib
import os
from pathlib import Path
import stat

from gate0.canonical_json import canonical_bytes
from .local_v2_authority import LocalV2TrustSnapshot, _TRUST_SEAL
from .ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL
from .source_authority.contracts import (
    ExpectedGrantScope, OrdinaryV2BuildScope, OrdinaryV2SourceRightsScope,
)
from .source_authority.verify import verify_grant


_RELEASE_SEAL = object()
_RESERVATION_SEAL = object()
_RESERVATION_DOMAIN = b"VIP07:ORDINARY-V2-BUILD-RESERVATION:v1\x00"
_RESERVATION_SCHEMA = "vip07.ordinary_v2_build_reservation.v1"
_CONSTRUCTOR_CLAIM_SCHEMA = "vip07.ordinary_v2_build_constructor_claim.v1"
_RESERVATION_ROOT = (Path.home() / "Library" / "Application Support" / "Centaurioun" / "VIP"
                     / "ordinary-v2-build-reservations")


class OrdinaryV2BuildAuthorityDenied(ValueError):
    """A BUILD release or its one-use reservation failed verification."""


@dataclass(frozen=True)
class VerifiedOrdinaryV2BuildRelease:
    payload: GrantPayload
    release_sha256: str
    trust_config_sha256: str
    status_sha256: str
    test_only: bool
    envelope_bytes: bytes = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)
    _trust_snapshot: LocalV2TrustSnapshot = field(default=None, repr=False, compare=False)
    _source_rights: VerifiedSourceRights = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if (self._seal is not _RELEASE_SEAL or type(self.payload.scope) is not OrdinaryV2BuildScope
                or self.payload.purpose != "ORDINARY_V2_BUILD" or type(self.envelope_bytes) is not bytes
                or hashlib.sha256(self.envelope_bytes).hexdigest() != self.release_sha256):
            raise TypeError("ordinary V2 BUILD release is not verifier-issued")


@dataclass(frozen=True)
class OrdinaryV2BuildReservation:
    reservation_id: str
    release_sha256: str
    attempt_id: str
    reserved_at: str
    test_only: bool
    _seal: object = field(default=None, repr=False, compare=False)
    record_path: str = ""
    record_sha256: str = ""

    def __post_init__(self) -> None:
        if (self._seal is not _RESERVATION_SEAL or not self.record_path
                or len(self.record_sha256) != 64
                or any(char not in "0123456789abcdef" for char in self.record_sha256)):
            raise TypeError("ordinary V2 BUILD reservation is not verifier-issued")


def verify_ordinary_v2_build_release(
    envelope_bytes: bytes,
    *,
    expected_sha256: str,
    expected_scope: ExpectedGrantScope,
    trust: LocalV2TrustSnapshot,
    source_rights: VerifiedSourceRights,
    now_utc: datetime,
) -> VerifiedOrdinaryV2BuildRelease:
    """Verify a signed BUILD release against pinned trust and a verified source-rights proof."""
    if (type(trust) is not LocalV2TrustSnapshot or trust._seal is not _TRUST_SEAL
            or trust.purpose != "ORDINARY_V2_BUILD"):
        raise OrdinaryV2BuildAuthorityDenied("BUILD trust snapshot is not independently verified")
    if (type(source_rights) is not VerifiedSourceRights or source_rights._seal is not _PROOF_SEAL
            or type(source_rights.payload.scope) is not OrdinaryV2SourceRightsScope
            or source_rights.payload.purpose != "ORDINARY_V2_SOURCE_RIGHTS"):
        raise OrdinaryV2BuildAuthorityDenied("BUILD requires a verified source-rights proof")
    rights_scope = source_rights.payload.scope
    if "READ_FOR_INDEX" not in rights_scope.permitted_operations:
        raise OrdinaryV2BuildAuthorityDenied("source-rights proof does not permit indexing")
    if (type(expected_scope) is not ExpectedGrantScope or expected_scope.purpose != "ORDINARY_V2_BUILD"
            or expected_scope.operations != ("ORDINARY_V2_BUILD",)
            or type(expected_scope.scope) is not OrdinaryV2BuildScope):
        raise OrdinaryV2BuildAuthorityDenied("expected BUILD scope is not independently pinned")
    if type(envelope_bytes) is not bytes or type(expected_sha256) is not str:
        raise OrdinaryV2BuildAuthorityDenied("BUILD release bytes or digest are invalid")
    digest = hashlib.sha256(envelope_bytes).hexdigest()
    if digest != expected_sha256:
        raise OrdinaryV2BuildAuthorityDenied("BUILD release digest mismatch")
    try:
        verified = verify_grant(envelope_bytes, trust.trust_store, now_utc, expected_scope)
    except Exception as exc:
        raise OrdinaryV2BuildAuthorityDenied("signed BUILD release verification failed") from exc
    build = verified.payload.scope
    if verified.payload.grant_id in trust.revoked_grant_ids:
        raise OrdinaryV2BuildAuthorityDenied("BUILD release is revoked")
    if (build.status_snapshot_sha256 != trust.status_sha256
            or build.source_rights_grant_sha256 != source_rights.envelope_sha256
            or build.source_id != rights_scope.source_id
            or build.source_revision != rights_scope.source_revision
            or build.source_sha256 != rights_scope.source_sha256):
        raise OrdinaryV2BuildAuthorityDenied("BUILD release does not match current status or source rights")
    return VerifiedOrdinaryV2BuildRelease(
        verified.payload, digest, trust.config_sha256, trust.status_sha256,
        bool(trust.classification == "TEST_ONLY" or source_rights.test_only), envelope_bytes, _RELEASE_SEAL,
        trust, source_rights,
    )


def require_production_ordinary_v2_build_release(release: VerifiedOrdinaryV2BuildRelease) -> None:
    if (type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL
            or release.test_only):
        raise OrdinaryV2BuildAuthorityDenied("TEST_ONLY or unverified authority cannot authorize production BUILD")


def _revalidate_ordinary_v2_source_rights(rights: VerifiedSourceRights, *, now_utc: datetime) -> None:
    """Recheck source-rights signature, trust-status freshness, revocation and interval."""
    if type(now_utc) is not datetime or now_utc.tzinfo is None or now_utc.utcoffset() is None:
        raise OrdinaryV2BuildAuthorityDenied("source-rights revalidation time must be timezone-aware")
    if (type(rights) is not VerifiedSourceRights or rights._seal is not _PROOF_SEAL
            or type(rights._trust_snapshot) is not LocalV2TrustSnapshot
            or rights._trust_snapshot._seal is not _TRUST_SEAL
            or rights._trust_snapshot.purpose != "ORDINARY_V2_SOURCE_RIGHTS"
            or rights._trust_snapshot.config_sha256 != rights.trust_config_sha256
            or rights._trust_snapshot.status_sha256 != rights.status_sha256):
        raise OrdinaryV2BuildAuthorityDenied("source-rights trust/status snapshot is unavailable")
    now = now_utc.astimezone(timezone.utc)
    if (now >= rights._trust_snapshot.valid_until
            or rights.payload.grant_id in rights._trust_snapshot.revoked_grant_ids
            or now >= datetime.strptime(rights.payload.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)):
        raise OrdinaryV2BuildAuthorityDenied("source-rights grant or trust status expired or revoked")
    expected = ExpectedGrantScope(
        rights.payload.purpose, rights.payload.operations, rights.payload.artifact_types,
        rights.payload.retention_scope, rights.payload.scope,
    )
    try:
        proof = verify_grant(rights.envelope_bytes, rights._trust_snapshot.trust_store, now, expected)
    except Exception as exc:
        raise OrdinaryV2BuildAuthorityDenied("source-rights trust/status revalidation failed") from exc
    if (proof.payload != rights.payload or proof.payload.boundary != "LOCAL_ONLY"
            or "READ_FOR_INDEX" not in proof.payload.scope.permitted_operations):
        raise OrdinaryV2BuildAuthorityDenied("source-rights grant changed or lacks indexing permission")


def _checked_reservation_root(root: Path, *, create: bool) -> Path:
    if not root.is_absolute():
        raise OrdinaryV2BuildAuthorityDenied("BUILD reservation root must be absolute")
    current = Path(root.anchor)
    for part in root.parts[1:]:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            if not create:
                raise OrdinaryV2BuildAuthorityDenied("BUILD reservation root does not exist")
            try:
                current.mkdir(mode=0o700)
            except FileExistsError:
                pass
            try:
                info = current.lstat()
            except FileNotFoundError as exc:
                raise OrdinaryV2BuildAuthorityDenied("BUILD reservation root changed during creation") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise OrdinaryV2BuildAuthorityDenied("BUILD reservation root contains a symlink or non-directory")
        if info.st_uid not in (0, os.getuid()) or info.st_mode & 0o022:
            raise OrdinaryV2BuildAuthorityDenied("BUILD reservation root ownership or permissions are unsafe")
    final = root.lstat()
    if final.st_uid != os.getuid() or final.st_mode & 0o077:
        raise OrdinaryV2BuildAuthorityDenied("BUILD reservation root must be private to the current user")
    return root


def _reservation_identity(release: VerifiedOrdinaryV2BuildRelease) -> str:
    payload = release.payload
    claims = {
        "issuer_ref": payload.issuer_ref, "grant_id": payload.grant_id,
        "release_sha256": release.release_sha256, "attempt_id": payload.scope.attempt_id,
        "reservation_id": payload.scope.reservation_id, "purpose": payload.purpose,
    }
    return hashlib.sha256(_RESERVATION_DOMAIN + canonical_bytes(claims)).hexdigest()


def _reserve_at(
    root: Path, release: VerifiedOrdinaryV2BuildRelease, *, now_utc: datetime, test_only_allowed: bool,
) -> OrdinaryV2BuildReservation:
    if type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL:
        raise OrdinaryV2BuildAuthorityDenied("reservation requires a verifier-issued BUILD release")
    if release.test_only and not test_only_allowed:
        raise OrdinaryV2BuildAuthorityDenied("TEST_ONLY BUILD authority cannot consume production reservation")
    if type(now_utc) is not datetime or now_utc.tzinfo is None or now_utc.utcoffset() is None:
        raise OrdinaryV2BuildAuthorityDenied("reservation time must be timezone-aware")
    now = now_utc.astimezone(timezone.utc)
    expires_at = datetime.strptime(release.payload.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if now >= expires_at:
        raise OrdinaryV2BuildAuthorityDenied("BUILD release has expired before reservation")
    trust = release._trust_snapshot
    rights = release._source_rights
    if (type(trust) is not LocalV2TrustSnapshot or trust._seal is not _TRUST_SEAL
            or trust.purpose != "ORDINARY_V2_BUILD" or trust.config_sha256 != release.trust_config_sha256
            or trust.status_sha256 != release.status_sha256 or now >= trust.valid_until
            or release.payload.grant_id in trust.revoked_grant_ids
            or type(rights) is not VerifiedSourceRights or rights._seal is not _PROOF_SEAL):
        raise OrdinaryV2BuildAuthorityDenied("BUILD release, trust status or source-rights proof is no longer current")
    _revalidate_ordinary_v2_source_rights(rights, now_utc=now)
    expected_scope = ExpectedGrantScope(
        release.payload.purpose, release.payload.operations, release.payload.artifact_types,
        release.payload.retention_scope, release.payload.scope,
    )
    try:
        if verify_grant(release.envelope_bytes, trust.trust_store, now, expected_scope).payload != release.payload:
            raise OrdinaryV2BuildAuthorityDenied("BUILD release changed before reservation")
    except OrdinaryV2BuildAuthorityDenied:
        raise
    except Exception as exc:
        raise OrdinaryV2BuildAuthorityDenied("BUILD release revalidation failed before reservation") from exc
    root = _checked_reservation_root(Path(root), create=True)
    root_fd = os.open(root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    lock_fd = None
    try:
        try:
            lock_fd = os.open(".reservation.lock", os.O_RDWR | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600, dir_fd=root_fd)
        except FileExistsError:
            lock_fd = os.open(".reservation.lock", os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), dir_fd=root_fd)
        lock_info = os.fstat(lock_fd)
        if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_uid != os.getuid() or lock_info.st_mode & 0o077:
            raise OrdinaryV2BuildAuthorityDenied("BUILD reservation lock is unsafe")
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        reservation_id = _reservation_identity(release)
        reserved_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        record = {
            "schema_id": _RESERVATION_SCHEMA, "purpose": "ORDINARY_V2_BUILD",
            "reservation_id": reservation_id, "signed_reservation_id": release.payload.scope.reservation_id,
            "release_sha256": release.release_sha256, "trust_config_sha256": release.trust_config_sha256,
            "status_sha256": release.status_sha256, "attempt_id": release.payload.scope.attempt_id,
            "issuer_ref": release.payload.issuer_ref, "grant_id": release.payload.grant_id,
            "reserved_at": reserved_at, "test_only": release.test_only,
        }
        try:
            fd = os.open(reservation_id + ".json", os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600, dir_fd=root_fd)
        except FileExistsError as exc:
            raise OrdinaryV2BuildAuthorityDenied("ordinary V2 BUILD release already consumed") from exc
        with os.fdopen(fd, "wb") as stream:
            encoded = canonical_bytes(record)
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(root_fd)
        return OrdinaryV2BuildReservation(reservation_id, release.release_sha256,
                                          release.payload.scope.attempt_id, reserved_at,
                                          release.test_only, _RESERVATION_SEAL,
                                          str(root / (reservation_id + ".json")), hashlib.sha256(encoded).hexdigest())
    finally:
        if lock_fd is not None:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)
        os.close(root_fd)


def reserve_ordinary_v2_build(release: VerifiedOrdinaryV2BuildRelease) -> OrdinaryV2BuildReservation:
    """Consume one production BUILD release in the fixed application reservation namespace."""
    require_production_ordinary_v2_build_release(release)
    return _reserve_at(_RESERVATION_ROOT, release, now_utc=datetime.now(timezone.utc), test_only_allowed=False)


def claim_ordinary_v2_build_constructor(
    release: VerifiedOrdinaryV2BuildRelease, reservation: OrdinaryV2BuildReservation,
    *, binding_sha256: str, now_utc: datetime,
) -> None:
    """Durably claim the one physical constructor immediately before model construction."""
    if (type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL
            or type(reservation) is not OrdinaryV2BuildReservation or reservation._seal is not _RESERVATION_SEAL
            or release.test_only or reservation.test_only):
        raise OrdinaryV2BuildAuthorityDenied("BUILD constructor authority classification mismatch")
    if (type(binding_sha256) is not str or len(binding_sha256) != 64
            or any(char not in "0123456789abcdef" for char in binding_sha256)):
        raise OrdinaryV2BuildAuthorityDenied("BUILD constructor binding digest is invalid")
    if (reservation.release_sha256 != release.release_sha256
            or reservation.attempt_id != release.payload.scope.attempt_id
            or reservation.reservation_id != _reservation_identity(release)):
        raise OrdinaryV2BuildAuthorityDenied("BUILD constructor reservation mismatch")
    now = now_utc.astimezone(timezone.utc)
    scope = release.payload.scope
    valid_from = datetime.strptime(scope.valid_from, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    scope_expiry = datetime.strptime(scope.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    rights_expiry = datetime.strptime(release._source_rights.payload.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if (now < valid_from or now >= scope_expiry or now >= rights_expiry
            or now >= release._trust_snapshot.valid_until
            or release.payload.grant_id in release._trust_snapshot.revoked_grant_ids
            or now >= datetime.strptime(release.payload.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)):
        raise OrdinaryV2BuildAuthorityDenied("BUILD authority expired or revoked before constructor")
    _revalidate_ordinary_v2_source_rights(release._source_rights, now_utc=now)
    root = Path(reservation.record_path).parent
    if root != _RESERVATION_ROOT:
        raise OrdinaryV2BuildAuthorityDenied("BUILD constructor reservation root mismatch")
    root_fd = os.open(root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    lock_fd = None
    try:
        lock_fd = os.open(".reservation.lock", os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), dir_fd=root_fd)
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        claim = {
            "schema_id": _CONSTRUCTOR_CLAIM_SCHEMA, "purpose": "ORDINARY_V2_BUILD",
            "reservation_id": reservation.reservation_id, "release_sha256": release.release_sha256,
            "attempt_id": scope.attempt_id, "binding_sha256": binding_sha256,
            "claimed_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "test_only": release.test_only,
        }
        encoded = canonical_bytes(claim)
        try:
            fd = os.open(reservation.reservation_id + ".constructor-claim.json",
                         os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                         0o600, dir_fd=root_fd)
        except FileExistsError as exc:
            raise OrdinaryV2BuildAuthorityDenied("BUILD physical constructor already claimed") from exc
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(root_fd)
    finally:
        if lock_fd is not None:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)
        os.close(root_fd)


def _claim_ordinary_v2_build_constructor_for_test(
    release: VerifiedOrdinaryV2BuildRelease, reservation: OrdinaryV2BuildReservation,
    *, binding_sha256: str, now_utc: datetime,
) -> None:
    if (type(release) is not VerifiedOrdinaryV2BuildRelease or not release.test_only
            or type(reservation) is not OrdinaryV2BuildReservation or not reservation.test_only):
        raise OrdinaryV2BuildAuthorityDenied("private constructor fixture requires TEST_ONLY authority")
    _claim_constructor(release, reservation, binding_sha256=binding_sha256, now_utc=now_utc, test_only=True)


def _claim_constructor(release, reservation, *, binding_sha256, now_utc, test_only):
    """Shared atomic claim core; classification is selected only by closed private callers."""
    if (type(now_utc) is not datetime or now_utc.tzinfo is None or now_utc.utcoffset() is None):
        raise OrdinaryV2BuildAuthorityDenied("BUILD constructor time must be timezone-aware")
    if (type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL
            or type(reservation) is not OrdinaryV2BuildReservation or reservation._seal is not _RESERVATION_SEAL
            or release.test_only is not test_only or reservation.test_only is not test_only):
        raise OrdinaryV2BuildAuthorityDenied("BUILD constructor authority classification mismatch")
    if (type(binding_sha256) is not str or len(binding_sha256) != 64
            or any(char not in "0123456789abcdef" for char in binding_sha256)):
        raise OrdinaryV2BuildAuthorityDenied("BUILD constructor binding digest is invalid")
    if (reservation.release_sha256 != release.release_sha256
            or reservation.attempt_id != release.payload.scope.attempt_id
            or reservation.reservation_id != _reservation_identity(release)):
        raise OrdinaryV2BuildAuthorityDenied("BUILD constructor reservation mismatch")
    now = now_utc.astimezone(timezone.utc)
    scope = release.payload.scope
    valid_from = datetime.strptime(scope.valid_from, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    scope_expiry = datetime.strptime(scope.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    rights_expiry = datetime.strptime(release._source_rights.payload.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if (now < valid_from or now >= scope_expiry or now >= rights_expiry
            or now >= release._trust_snapshot.valid_until
            or release.payload.grant_id in release._trust_snapshot.revoked_grant_ids
            or now >= datetime.strptime(release.payload.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)):
        raise OrdinaryV2BuildAuthorityDenied("BUILD authority expired or revoked before constructor")
    root = Path(reservation.record_path).parent
    if not test_only and root != _RESERVATION_ROOT:
        raise OrdinaryV2BuildAuthorityDenied("BUILD constructor reservation root mismatch")
    root_fd = os.open(root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    lock_fd = None
    try:
        lock_fd = os.open(".reservation.lock", os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), dir_fd=root_fd)
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        claim = {
            "schema_id": _CONSTRUCTOR_CLAIM_SCHEMA, "purpose": "ORDINARY_V2_BUILD",
            "reservation_id": reservation.reservation_id, "release_sha256": release.release_sha256,
            "attempt_id": scope.attempt_id, "binding_sha256": binding_sha256,
            "claimed_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "test_only": test_only,
        }
        encoded = canonical_bytes(claim)
        try:
            fd = os.open(reservation.reservation_id + ".constructor-claim.json",
                         os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                         0o600, dir_fd=root_fd)
        except FileExistsError as exc:
            raise OrdinaryV2BuildAuthorityDenied("BUILD physical constructor already claimed") from exc
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(root_fd)
    finally:
        if lock_fd is not None:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)
        os.close(root_fd)


def _reserve_ordinary_v2_build_for_test(
    release: VerifiedOrdinaryV2BuildRelease, *, reservation_root: Path, now_utc: datetime,
) -> OrdinaryV2BuildReservation:
    """Private isolated fixture reservation; test-only and never production authority."""
    if not release.test_only:
        raise OrdinaryV2BuildAuthorityDenied("private fixture reservation accepts TEST_ONLY proof only")
    return _reserve_at(reservation_root, release, now_utc=now_utc, test_only_allowed=True)


__all__ = [
    "OrdinaryV2BuildAuthorityDenied", "VerifiedOrdinaryV2BuildRelease", "OrdinaryV2BuildReservation",
    "verify_ordinary_v2_build_release", "require_production_ordinary_v2_build_release",
    "reserve_ordinary_v2_build", "claim_ordinary_v2_build_constructor",
]
