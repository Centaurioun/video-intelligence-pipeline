"""Private, digest-verified custody for authorized local source bytes.

Successful snapshots are durable evidence inputs and are never automatically
expired or evicted. POSIX permissions and digest checks protect against
accidental changes and other users, not a malicious process under this user.
"""
from __future__ import annotations

from dataclasses import dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import uuid
from typing import Any


class SourceSnapshotError(ValueError):
    """Raised when source bytes cannot be safely captured or consumed."""


@dataclass(frozen=True)
class VerifiedSourceSnapshot:
    source_locator: str
    snapshot_path: Path
    manifest_path: Path
    sha256: str
    byte_count: int
    authorization_id: str
    source_revision_id: str | None
    manifest_sha256: str
    max_source_bytes: int
    max_store_bytes: int

    def as_evidence(self) -> dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_path.parent.name,
            "snapshot_path": str(self.snapshot_path),
            "manifest_path": str(self.manifest_path),
            "snapshot_sha256": self.sha256,
            "source_byte_count": self.byte_count,
            "source_locator": self.source_locator,
            "authorization_id": self.authorization_id,
            "source_revision_id": self.source_revision_id,
            "snapshot_manifest_sha256": self.manifest_sha256,
            "max_source_bytes": self.max_source_bytes,
            "max_store_bytes": self.max_store_bytes,
        }


def _error(code: str) -> SourceSnapshotError:
    return SourceSnapshotError(code)


def _positive_limit(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise _error(f"{name}_MUST_BE_POSITIVE_FINITE_INTEGER")
    return value


def _digest(value: str) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(ch in "0123456789abcdef" for ch in value))


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        written = os.write(fd, view)
        if written <= 0:
            raise _error("SNAPSHOT_WRITE_FAILED")
        view = view[written:]


def _fsync_dir(path: Path) -> None:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _open_regular_nofollow(path: Path, *, writable: bool = False) -> int:
    flags = (os.O_RDWR if writable else os.O_RDONLY) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise _error("SNAPSHOT_PATH_OPEN_FAILED") from exc
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        os.close(fd)
        raise _error("SNAPSHOT_PATH_NOT_REGULAR_NOFOLLOW")
    return fd


def _digest_fd(fd: int, *, limit: int | None = None) -> tuple[int, str]:
    digest = hashlib.sha256()
    total = 0
    os.lseek(fd, 0, os.SEEK_SET)
    while True:
        block = os.read(fd, 1024 * 1024)
        if not block:
            break
        total += len(block)
        if limit is not None and total > limit:
            raise _error("SOURCE_QUOTA_EXCEEDED")
        digest.update(block)
    return total, digest.hexdigest()


def _owned_private_dir(path: Path, *, create: bool) -> None:
    try:
        path.mkdir(mode=0o700, parents=False, exist_ok=True) if create else None
        info = path.lstat()
    except OSError as exc:
        raise _error("SNAPSHOT_STORE_UNAVAILABLE") from exc
    if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
        raise _error("SNAPSHOT_STORE_NOT_PRIVATE_DIRECTORY")
    if info.st_uid != os.getuid():
        raise _error("SNAPSHOT_STORE_OWNER_MISMATCH")
    if stat.S_IMODE(info.st_mode) & 0o077:
        raise _error("SNAPSHOT_STORE_PERMISSIONS_UNSAFE")


class SourceSnapshotStore:
    """Serialized finite-quota snapshot store with durable successful objects."""

    def __init__(self, root: Path, *, max_source_bytes: int, max_store_bytes: int) -> None:
        self.root = Path(root)
        if not self.root.is_absolute():
            raise _error("SNAPSHOT_ROOT_MUST_BE_ABSOLUTE")
        if self.root.resolve(strict=False) != self.root:
            raise _error("SNAPSHOT_ROOT_PATH_SUBSTITUTED")
        self.max_source_bytes = _positive_limit(max_source_bytes, "MAX_SOURCE_BYTES")
        self.max_store_bytes = _positive_limit(max_store_bytes, "MAX_STORE_BYTES")
        # The configured parent must already exist. This avoids silently
        # creating an unbounded chain outside the service-owned boundary.
        if not self.root.parent.is_dir() or self.root.parent.is_symlink():
            raise _error("SNAPSHOT_ROOT_PARENT_UNAVAILABLE")
        _owned_private_dir(self.root, create=True)
        self.snapshots = self.root / "snapshots"
        self.staging = self.root / "staging"
        _owned_private_dir(self.snapshots, create=True)
        _owned_private_dir(self.staging, create=True)
        self.lock_path = self.root / ".snapshot-store.lock"
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(self.lock_path, flags, 0o600)
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise _error("SNAPSHOT_LOCK_NOT_REGULAR")
            os.fchmod(fd, 0o600)
            os.close(fd)
        except OSError as exc:
            raise _error("SNAPSHOT_STORE_LOCK_UNAVAILABLE") from exc
        _fsync_dir(self.root)

    def _lock(self) -> int:
        fd = os.open(self.lock_path, os.O_RDWR | getattr(os, "O_NOFOLLOW", 0))
        fcntl.flock(fd, fcntl.LOCK_EX)
        return fd

    @staticmethod
    def _manifest_bytes(payload: dict[str, Any]) -> bytes:
        body = dict(payload)
        body["manifest_sha256"] = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        return (json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")

    def _retained_bytes(self) -> int:
        total = 0
        for parent in (self.snapshots, self.staging):
            for child in parent.iterdir():
                if child.is_symlink() or not child.is_dir():
                    raise _error("SNAPSHOT_STORE_ENTRY_INVALID")
                for item in child.iterdir():
                    if item.is_symlink() or not item.is_file():
                        raise _error("SNAPSHOT_STORE_ENTRY_INVALID")
                    total += item.lstat().st_size
        return total

    def capture(
        self,
        source_path: Path,
        *,
        expected_sha256: str,
        authorization_id: str,
        source_revision_id: str | None = None,
    ) -> VerifiedSourceSnapshot:
        """Capture only after caller has completed preliminary authorization."""
        source = Path(source_path)
        if not source.is_absolute():
            raise _error("SOURCE_PATH_SUBSTITUTED")
        try:
            source_stat = source.lstat()
        except OSError as exc:
            raise _error("SOURCE_PATH_NOT_REGULAR_NOFOLLOW") from exc
        if not stat.S_ISREG(source_stat.st_mode) or stat.S_ISLNK(source_stat.st_mode):
            raise _error("SOURCE_PATH_NOT_REGULAR_NOFOLLOW")
        if source.resolve(strict=True) != source:
            raise _error("SOURCE_PATH_SUBSTITUTED")
        if not _digest(expected_sha256):
            raise _error("AUTHORIZED_SOURCE_DIGEST_INVALID")
        if not isinstance(authorization_id, str) or not authorization_id.strip():
            raise _error("AUTHORIZATION_ID_REQUIRED")
        if source_stat.st_size > self.max_source_bytes:
            raise _error("SOURCE_QUOTA_EXCEEDED")

        lock_fd = self._lock()
        stage_dir = self.staging / uuid.uuid4().hex
        stage_fd = source_fd = out_fd = -1
        published = False
        try:
            retained_before = self._retained_bytes()
            # Reserve bounded room for the manifest as well as captured bytes.
            # This is conservative by design: capacity is never assumed based
            # only on media bytes while omitting replay metadata.
            if retained_before + source_stat.st_size + 4096 > self.max_store_bytes:
                raise _error("STORE_QUOTA_EXCEEDED")
            try:
                stage_dir.mkdir(mode=0o700)
                source_fd = _open_regular_nofollow(source)
                opened = os.fstat(source_fd)
                if not stat.S_ISREG(opened.st_mode) or (opened.st_dev, opened.st_ino) != (source_stat.st_dev, source_stat.st_ino):
                    raise _error("SOURCE_PATH_IDENTITY_CHANGED")
                stage_fd = os.open(stage_dir, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
                suffix = source.suffix.lower()
                if suffix and (len(suffix) > 16 or not suffix[1:].isalnum()):
                    suffix = ""
                snapshot_name = f"source{suffix}"
                out_fd = os.open(
                    stage_dir / snapshot_name,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                    0o600,
                )
                digest = hashlib.sha256()
                count = 0
                while True:
                    block = os.read(source_fd, 1024 * 1024)
                    if not block:
                        break
                    count += len(block)
                    if count > self.max_source_bytes or retained_before + count > self.max_store_bytes:
                        raise _error("SOURCE_QUOTA_EXCEEDED" if count > self.max_source_bytes else "STORE_QUOTA_EXCEEDED")
                    digest.update(block)
                    _write_all(out_fd, block)
                final_source = os.fstat(source_fd)
                if (final_source.st_dev, final_source.st_ino, final_source.st_size) != (opened.st_dev, opened.st_ino, count):
                    raise _error("SOURCE_CHANGED_DURING_CAPTURE")
                if digest.hexdigest() != expected_sha256:
                    raise _error("SOURCE_DIGEST_MISMATCH")
                os.fchmod(out_fd, 0o400)
                os.fsync(out_fd)
                manifest = {
                    "schema_version": 1,
                    "snapshot_id": stage_dir.name,
                    "source_locator": str(source),
                    "source_revision_id": source_revision_id,
                    "authorization_id": authorization_id,
                    "snapshot_sha256": digest.hexdigest(),
                    "source_byte_count": count,
                    "max_source_bytes": self.max_source_bytes,
                    "max_store_bytes": self.max_store_bytes,
                    "retention": "retain_while_evidence_replayable",
                    "threat_model": "protects_against_other_users_and_accidental_changes_not_malicious_same_user_processes",
                }
                manifest_bytes = self._manifest_bytes(manifest)
                if retained_before + count + len(manifest_bytes) > self.max_store_bytes:
                    raise _error("STORE_QUOTA_EXCEEDED")
                manifest_fd = os.open(
                    stage_dir / "manifest.json",
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                    0o600,
                )
                try:
                    _write_all(manifest_fd, manifest_bytes)
                    os.fchmod(manifest_fd, 0o400)
                    os.fsync(manifest_fd)
                finally:
                    os.close(manifest_fd)
                _fsync_dir(stage_dir)
                snapshot_dir = self.snapshots / stage_dir.name
                if snapshot_dir.exists() or snapshot_dir.is_symlink():
                    raise _error("SNAPSHOT_ID_COLLISION")
                os.rename(stage_dir, snapshot_dir)
                published = True
                _fsync_dir(self.snapshots)
                result = VerifiedSourceSnapshot(
                    source_locator=str(source),
                    snapshot_path=snapshot_dir / snapshot_name,
                    manifest_path=snapshot_dir / "manifest.json",
                    sha256=digest.hexdigest(),
                    byte_count=count,
                    authorization_id=authorization_id,
                    source_revision_id=source_revision_id,
                    manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
                    max_source_bytes=self.max_source_bytes,
                    max_store_bytes=self.max_store_bytes,
                )
                self.verify(result)
                return result
            except SourceSnapshotError:
                raise
            except OSError as exc:
                raise _error("SOURCE_SNAPSHOT_CAPTURE_FAILED") from exc
        finally:
            for fd in (out_fd, source_fd, stage_fd):
                if fd >= 0:
                    try:
                        os.close(fd)
                    except OSError:
                        pass
            if not published and stage_dir.exists() and not stage_dir.is_symlink():
                # This path is a fresh UUID created by this call only.
                for child in stage_dir.iterdir():
                    if child.is_file() and not child.is_symlink():
                        try:
                            child.chmod(0o600)
                            child.unlink()
                        except OSError:
                            pass
                try:
                    stage_dir.rmdir()
                except OSError:
                    pass
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)

    def verify(self, snapshot: VerifiedSourceSnapshot) -> None:
        """Revalidate snapshot bytes and manifest immediately before consumption."""
        expected_dir = self.snapshots / snapshot.snapshot_path.parent.name
        if snapshot.snapshot_path.parent != expected_dir or snapshot.manifest_path != expected_dir / "manifest.json":
            raise _error("SNAPSHOT_PATH_OUTSIDE_STORE")
        try:
            dstat = expected_dir.lstat()
            if not stat.S_ISDIR(dstat.st_mode) or stat.S_IMODE(dstat.st_mode) & 0o077:
                raise _error("SNAPSHOT_DIRECTORY_PERMISSIONS_UNSAFE")
            source_fd = _open_regular_nofollow(snapshot.snapshot_path)
            manifest_fd = _open_regular_nofollow(snapshot.manifest_path)
            try:
                source_stat = os.fstat(source_fd)
                manifest_stat = os.fstat(manifest_fd)
                if stat.S_IMODE(source_stat.st_mode) != 0o400 or stat.S_IMODE(manifest_stat.st_mode) != 0o400:
                    raise _error("SNAPSHOT_FILE_PERMISSIONS_UNSAFE")
                source_count, digest = _digest_fd(source_fd, limit=self.max_source_bytes)
                manifest_count, manifest_file_digest = _digest_fd(manifest_fd, limit=1024 * 1024)
                if manifest_count > 1024 * 1024:
                    raise _error("SNAPSHOT_MANIFEST_TOO_LARGE")
                os.lseek(manifest_fd, 0, os.SEEK_SET)
                manifest_data = os.read(manifest_fd, manifest_count + 1)
            finally:
                os.close(source_fd)
                os.close(manifest_fd)
            manifest = json.loads(manifest_data)
        except SourceSnapshotError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise _error("SNAPSHOT_EVIDENCE_UNREADABLE") from exc
        if digest != snapshot.sha256 or source_count != snapshot.byte_count:
            raise _error("SNAPSHOT_DIGEST_MISMATCH")
        if manifest_file_digest != snapshot.manifest_sha256:
            raise _error("SNAPSHOT_MANIFEST_DIGEST_MISMATCH")
        if (not isinstance(manifest, dict) or manifest.get("snapshot_sha256") != digest
                or type(manifest.get("schema_version")) is not int
                or manifest.get("schema_version") != 1
                or manifest.get("retention") != "retain_while_evidence_replayable"
                or any(type(manifest.get(key)) is not int for key in (
                    "source_byte_count", "max_source_bytes", "max_store_bytes"))
                or manifest.get("source_byte_count") != source_count
                or manifest.get("source_locator") != snapshot.source_locator
                or manifest.get("authorization_id") != snapshot.authorization_id
                or manifest.get("source_revision_id") != snapshot.source_revision_id
                or manifest.get("max_source_bytes") != snapshot.max_source_bytes
                or manifest.get("max_store_bytes") != snapshot.max_store_bytes
                or manifest.get("snapshot_id") != expected_dir.name):
            raise _error("SNAPSHOT_MANIFEST_MISMATCH")
        supplied_manifest_digest = manifest.pop("manifest_sha256", None)
        calculated = hashlib.sha256(
            json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        if supplied_manifest_digest != calculated:
            raise _error("SNAPSHOT_MANIFEST_DIGEST_MISMATCH")


def verify_snapshot_evidence(evidence: Any) -> None:
    """Verify a persisted snapshot evidence projection without changing state."""
    if not isinstance(evidence, dict):
        raise SourceSnapshotError("SNAPSHOT_EVIDENCE_INVALID")
    required = {
        "snapshot_id", "snapshot_path", "manifest_path", "snapshot_sha256",
        "source_byte_count", "source_locator", "authorization_id", "source_revision_id",
        "snapshot_manifest_sha256", "max_source_bytes", "max_store_bytes",
    }
    if set(evidence) != required:
        raise SourceSnapshotError("SNAPSHOT_EVIDENCE_FIELDS_INVALID")
    if (not _digest(evidence["snapshot_sha256"])
            or not _digest(evidence["snapshot_manifest_sha256"])
            or type(evidence["source_byte_count"]) is not int
            or type(evidence["max_source_bytes"]) is not int
            or type(evidence["max_store_bytes"]) is not int
            or evidence["source_byte_count"] < 0
            or evidence["max_source_bytes"] <= 0
            or evidence["max_store_bytes"] <= 0
            or evidence["source_byte_count"] > evidence["max_source_bytes"]
            or evidence["source_byte_count"] > evidence["max_store_bytes"]):
        raise SourceSnapshotError("SNAPSHOT_EVIDENCE_LIMIT_OR_DIGEST_INVALID")
    snapshot_path = Path(evidence["snapshot_path"])
    manifest_path = Path(evidence["manifest_path"])
    snapshot_dir = snapshot_path.parent
    if (not snapshot_path.is_absolute() or not manifest_path.is_absolute()
            or snapshot_dir.name != evidence["snapshot_id"]
            or snapshot_dir.parent.name != "snapshots"
            or manifest_path != snapshot_dir / "manifest.json"):
        raise SourceSnapshotError("SNAPSHOT_PATH_BINDING_INVALID")
    # Enforce the private path components without following symlinks.
    for directory in (snapshot_dir.parent.parent, snapshot_dir.parent, snapshot_dir):
        info = directory.lstat()
        if (not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o700
                or info.st_uid != os.getuid()):
            raise SourceSnapshotError("SNAPSHOT_DIRECTORY_PERMISSIONS_UNSAFE")
    store_root = snapshot_dir.parent.parent
    if store_root.is_symlink() or store_root.parent.is_symlink():
        raise SourceSnapshotError("SNAPSHOT_STORE_PATH_SUBSTITUTED")
    source_fd = _open_regular_nofollow(snapshot_path)
    manifest_fd = _open_regular_nofollow(manifest_path)
    try:
        source_count, source_digest = _digest_fd(source_fd, limit=evidence["max_source_bytes"])
        manifest_count, manifest_digest = _digest_fd(manifest_fd, limit=1024 * 1024)
        os.lseek(manifest_fd, 0, os.SEEK_SET)
        manifest_raw = os.read(manifest_fd, manifest_count + 1)
        if stat.S_IMODE(os.fstat(source_fd).st_mode) != 0o400 or stat.S_IMODE(os.fstat(manifest_fd).st_mode) != 0o400:
            raise SourceSnapshotError("SNAPSHOT_FILE_PERMISSIONS_UNSAFE")
    finally:
        os.close(source_fd)
        os.close(manifest_fd)
    if source_count != evidence["source_byte_count"] or source_digest != evidence["snapshot_sha256"]:
        raise SourceSnapshotError("SNAPSHOT_DIGEST_MISMATCH")
    if manifest_digest != evidence["snapshot_manifest_sha256"]:
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_DIGEST_MISMATCH")
    try:
        manifest = json.loads(manifest_raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_UNREADABLE") from exc
    if (type(manifest.get("schema_version")) is not int
            or manifest.get("schema_version") != 1
            or manifest.get("retention") != "retain_while_evidence_replayable"
            or any(type(manifest.get(key)) is not int for key in (
                "source_byte_count", "max_source_bytes", "max_store_bytes"))
            or manifest.get("snapshot_sha256") != source_digest
            or manifest.get("source_byte_count") != source_count
            or manifest.get("source_locator") != evidence["source_locator"]
            or manifest.get("source_revision_id") != evidence["source_revision_id"]
            or manifest.get("authorization_id") != evidence["authorization_id"]
            or manifest.get("max_source_bytes") != evidence["max_source_bytes"]
            or manifest.get("max_store_bytes") != evidence["max_store_bytes"]
            or manifest.get("snapshot_id") != evidence["snapshot_id"]):
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_BINDING_MISMATCH")
    supplied = manifest.pop("manifest_sha256", None)
    expected = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    if supplied != expected:
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_CONTENT_DIGEST_MISMATCH")
