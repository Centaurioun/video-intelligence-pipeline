"""Local/synthetic source identity and Gate-0 inventory boundary.

The adapter deliberately keeps the logical revision handle separate from the
observed byte digest.  It delegates inventory validation and publication to
Gate-0, so source bytes remain read-only and all policy/custody records retain
their native contracts.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
from types import MappingProxyType
from typing import Any, Sequence

from gate0.canonical_json import canonical_bytes
from gate0.contracts.types import ArtifactEnvelope, record_digest
from gate0.identity import digest_bytes, opaque_id
from gate0.inventory import (
    InventoryPayload,
    ProbeEvidence,
    RevisionRef,
    SourceOccurrence,
    validate_inventory_authorization,
)
from gate0.policy import PolicyDecision, PolicyDenied, resolve_policy_use_time
from gate0.stages.inventory import inventory
from .real_source_probe import ProbeFailure, probe_real_source
from .reels_contracts import (
    MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    MULTI_SOURCE_MANIFEST_V1_SCHEMA,
    OCCURRENCE_IDENTITY_STATES,
    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
)


@dataclass(frozen=True)
class SourceBinding:
    """Immutable source identity passed from Gate-0 to later FVS adapters."""

    revision_ref: RevisionRef
    source_path: Path
    source_sha256: str
    inventory: InventoryPayload
    policy_decision_ref: str
    custody_state: str
    inventory_envelope: ArtifactEnvelope | None = None

    @property
    def revision_id(self) -> str:
        return self.revision_ref.revision_id

    def to_dict(self) -> dict[str, Any]:
        """Return a provenance-safe summary without copying source bytes."""
        return {
            "revision_ref": {
                "revision_id": self.revision_ref.revision_id,
                "content_id": self.revision_ref.content_id,
                "locator": self.revision_ref.locator,
                "selected_stream_index": self.revision_ref.selected_stream_index,
                "selection_source": self.revision_ref.selection_source,
            },
            "source_path": str(self.source_path),
            "source_sha256": self.source_sha256,
            "inventory_digest": self.inventory.inventory_digest,
            "policy_decision_ref": self.policy_decision_ref,
            "custody_state": self.custody_state,
            "inventory_envelope": self.inventory_envelope.to_dict() if self.inventory_envelope else None,
        }


_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_DEFAULT_MAX_MANIFEST_BYTES = 64 * 1024 * 1024
_STREAM_CHUNK_BYTES = 1024 * 1024


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant: {token}")


def _validate_occurrence_id(
    value: Any, *, revision_id: str, source_sha256: str
) -> str:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError("occurrence_id must be a non-empty string without NUL")
    if re.fullmatch(r"[0-9a-fA-F]{64}", value):
        raise ValueError("occurrence_id must remain distinct from a content digest")
    if value == revision_id:
        raise ValueError("occurrence_id must never equal or be synthesized from revision_id")
    if value == source_sha256:
        raise ValueError("occurrence_id must never equal source_sha256")
    return value


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        info.st_size,
        stat.S_IMODE(info.st_mode),
        info.st_mtime_ns,
    )


def _macos_system_root_parts(abs_path: Path) -> tuple[str, ...]:
    """Normalize only verified root-owned macOS /var, /tmp, /etc aliases."""
    parts = abs_path.parts
    if len(parts) >= 2 and parts[0] == os.sep and parts[1] in {"var", "tmp", "etc"}:
        alias = Path(os.sep, parts[1])
        try:
            info = alias.lstat()
            if (
                stat.S_ISLNK(info.st_mode)
                and info.st_uid == 0
                and os.readlink(alias) == f"private/{parts[1]}"
                and Path(os.sep, "private", parts[1]).is_dir()
            ):
                return (os.sep, "private", parts[1], *parts[2:])
        except OSError:
            pass
    return parts


def _walk_dir_parts_nofollow(
    start_fd: int, parts: tuple[str, ...], *, code_prefix: str
) -> int:
    fd = start_fd
    try:
        for idx, part in enumerate(parts):
            try:
                info = os.lstat(part, dir_fd=fd)
            except OSError as exc:
                raise ValueError(f"{code_prefix}_PARENT_UNREADABLE") from exc
            if stat.S_ISLNK(info.st_mode):
                err_code = (
                    f"{code_prefix}_PARENT_SYMLINK_REFUSED"
                    if idx == len(parts) - 1
                    else f"{code_prefix}_SYMLINK_REFUSED"
                )
                raise ValueError(err_code)
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError(f"{code_prefix}_PARENT_NOT_DIRECTORY")
            try:
                child = os.open(
                    part,
                    os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
                    dir_fd=fd,
                )
            except OSError as exc:
                if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
                    raise ValueError(f"{code_prefix}_SYMLINK_REFUSED") from exc
                if exc.errno == errno.ENOTDIR:
                    raise ValueError(f"{code_prefix}_PARENT_NOT_DIRECTORY") from exc
                raise ValueError(f"{code_prefix}_PARENT_UNREADABLE") from exc
            os.close(fd)
            fd = child
    except BaseException:
        os.close(fd)
        raise
    return fd


def _open_parent_dir_sandbox_fallback_darwin(
    parts: tuple[str, ...], abs_parent: Path, *, code_prefix: str
) -> int:
    """Open an already-granted leaf parent directory on Darwin when App Sandbox denies O_RDONLY on ancestors."""
    rel_parts = parts[1:]
    for idx in range(len(rel_parts)):
        prefix = Path(os.sep, *rel_parts[: idx + 1])
        try:
            info = prefix.lstat()
        except OSError as exc:
            if idx == len(rel_parts) - 1 or exc.errno not in {errno.EPERM, errno.EACCES}:
                raise ValueError(f"{code_prefix}_PARENT_UNREADABLE") from exc
            continue
        if stat.S_ISLNK(info.st_mode):
            err_code = (
                f"{code_prefix}_PARENT_SYMLINK_REFUSED"
                if idx == len(rel_parts) - 1
                else f"{code_prefix}_SYMLINK_REFUSED"
            )
            raise ValueError(err_code)
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"{code_prefix}_PARENT_NOT_DIRECTORY")

    normalized_parent = Path(*parts)
    try:
        parent_lstat = normalized_parent.lstat()
    except OSError as exc:
        raise ValueError(f"{code_prefix}_PARENT_UNREADABLE") from exc
    if stat.S_ISLNK(parent_lstat.st_mode):
        raise ValueError(f"{code_prefix}_PARENT_SYMLINK_REFUSED")
    if not stat.S_ISDIR(parent_lstat.st_mode):
        raise ValueError(f"{code_prefix}_PARENT_NOT_DIRECTORY")

    try:
        fd = os.open(
            os.fspath(normalized_parent),
            os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
        )
    except OSError as exc:
        if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
            raise ValueError(f"{code_prefix}_PARENT_SYMLINK_REFUSED") from exc
        if exc.errno == errno.ENOTDIR:
            raise ValueError(f"{code_prefix}_PARENT_NOT_DIRECTORY") from exc
        raise ValueError(f"{code_prefix}_PARENT_UNREADABLE") from exc

    try:
        fd_stat = os.fstat(fd)
        if (fd_stat.st_dev, fd_stat.st_ino) != (parent_lstat.st_dev, parent_lstat.st_ino):
            raise ValueError(f"{code_prefix}_PARENT_SYMLINK_REFUSED")
        f_getpath = getattr(fcntl, "F_GETPATH", None)
        if f_getpath is not None:
            raw_path = fcntl.fcntl(fd, f_getpath, b"\x00" * 1024)
            kernel_path = os.fsdecode(raw_path.split(b"\x00", 1)[0])
            expected_path = os.path.normpath(os.fspath(normalized_parent))
            if os.path.normpath(kernel_path) != expected_path:
                raise ValueError(f"{code_prefix}_SYMLINK_REFUSED")
    except BaseException:
        os.close(fd)
        raise
    return fd


def _open_parent_dir_nofollow(
    path: Path, *, allowed_root: str | Path | None = None, code_prefix: str = "PATH"
) -> tuple[int, str, Path]:
    raw_text = os.fspath(path)
    if "\x00" in raw_text:
        raise ValueError(f"{code_prefix}_NUL_REFUSED")
    target = Path(raw_text)
    if target.name in {"", ".", ".."}:
        raise ValueError(f"{code_prefix}_FILENAME_INVALID")
    if ".." in target.parts:
        raise ValueError(f"{code_prefix}_PATH_ESCAPE")

    if allowed_root is not None:
        root_text = os.fspath(allowed_root)
        if "\x00" in root_text:
            raise ValueError(f"{code_prefix}_ROOT_NUL_REFUSED")
        root_path = Path(root_text)
        try:
            root_lstat = root_path.lstat()
        except OSError as exc:
            raise ValueError(f"{code_prefix}_ROOT_UNREADABLE") from exc
        if stat.S_ISLNK(root_lstat.st_mode):
            raise ValueError(f"{code_prefix}_ROOT_SYMLINK_REFUSED")
        if not stat.S_ISDIR(root_lstat.st_mode):
            raise ValueError(f"{code_prefix}_ROOT_NOT_DIRECTORY")
        resolved_root = root_path.resolve(strict=True)

        if not target.is_absolute():
            rel_parts = target.parent.parts
        else:
            target_parent = Path(os.path.normpath(target.parent))
            root_abs = Path(os.path.normpath(os.path.abspath(root_path)))
            root_macos_norm = Path(*_macos_system_root_parts(root_abs))
            target_macos_norm = Path(*_macos_system_root_parts(target_parent))
            rel_parts = None
            for cand_parent, cand_root in (
                (target_parent, root_abs),
                (target_parent, resolved_root),
                (target_macos_norm, resolved_root),
                (target_macos_norm, root_macos_norm),
            ):
                try:
                    rel_parts = cand_parent.relative_to(cand_root).parts
                    break
                except ValueError:
                    continue
            if rel_parts is None:
                raise ValueError(f"{code_prefix}_PATH_ESCAPE")

        start_fd = os.open(
            os.fspath(resolved_root),
            os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
        )
        fd = _walk_dir_parts_nofollow(start_fd, rel_parts, code_prefix=code_prefix)
        try:
            resolved_parent = resolved_root.joinpath(*rel_parts).resolve(strict=True)
            if resolved_parent != resolved_root and resolved_root not in resolved_parent.parents:
                raise ValueError(f"{code_prefix}_PATH_ESCAPE")
        except BaseException:
            os.close(fd)
            raise
        return fd, target.name, resolved_parent / target.name

    abs_parent = Path(
        os.path.normpath((Path.cwd() / target.parent) if not target.is_absolute() else target.parent)
    )
    parts = _macos_system_root_parts(abs_parent)
    try:
        start_fd = os.open(os.sep, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC)
        fd = _walk_dir_parts_nofollow(start_fd, parts[1:], code_prefix=code_prefix)
    except OSError as exc:
        if sys.platform == "darwin" and exc.errno in {errno.EPERM, errno.EACCES}:
            fd = _open_parent_dir_sandbox_fallback_darwin(parts, abs_parent, code_prefix=code_prefix)
        else:
            raise
    except ValueError as exc:
        cause = exc.__cause__
        if (
            sys.platform == "darwin"
            and str(exc) == f"{code_prefix}_PARENT_UNREADABLE"
            and isinstance(cause, OSError)
            and cause.errno in {errno.EPERM, errno.EACCES}
        ):
            fd = _open_parent_dir_sandbox_fallback_darwin(parts, abs_parent, code_prefix=code_prefix)
        else:
            raise
    try:
        resolved_parent = abs_parent.resolve(strict=True)
    except BaseException:
        os.close(fd)
        raise
    return fd, target.name, resolved_parent / target.name


def _observe_source_availability_nofollow(path: Path) -> str:
    """Observe whether a trusted source path is readable without hashing its bytes."""
    try:
        parent_fd, leaf_name, _ = _open_parent_dir_nofollow(path, code_prefix="SOURCE")
    except (OSError, ValueError):
        return "NOT_OBSERVED"
    try:
        try:
            before = os.stat(leaf_name, dir_fd=parent_fd, follow_symlinks=False)
        except FileNotFoundError:
            return "UNAVAILABLE"
        except OSError:
            return "NOT_OBSERVED"
        if (stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode)
                or before.st_nlink != 1):
            return "NOT_OBSERVED"
        try:
            source_fd = os.open(
                leaf_name, os.O_RDONLY | os.O_NONBLOCK | _O_NOFOLLOW | _O_CLOEXEC,
                dir_fd=parent_fd,
            )
        except FileNotFoundError:
            return "UNAVAILABLE"
        except OSError:
            return "NOT_OBSERVED"
        try:
            after = os.fstat(source_fd)
            if (not stat.S_ISREG(after.st_mode) or after.st_nlink != 1
                    or (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino)
                    or _stat_identity(before) != _stat_identity(after)):
                return "NOT_OBSERVED"
            return "AVAILABLE"
        finally:
            os.close(source_fd)
    finally:
        os.close(parent_fd)


def _read_regular_file_bytes(
    path: str | Path,
    *,
    allowed_root: str | Path | None = None,
    max_bytes: int = _DEFAULT_MAX_MANIFEST_BYTES,
    missing_error: str | None = None,
    code_prefix: str = "FILE",
) -> bytes:
    target = Path(os.fspath(path))
    parent_fd, leaf_name, _ = _open_parent_dir_nofollow(
        target, allowed_root=allowed_root, code_prefix=code_prefix
    )
    try:
        try:
            linfo = os.lstat(leaf_name, dir_fd=parent_fd)
        except FileNotFoundError as exc:
            if missing_error is not None:
                raise ValueError(missing_error) from exc
            raise
        if stat.S_ISLNK(linfo.st_mode):
            raise ValueError(f"{code_prefix}_SYMLINK_REFUSED")
        if not stat.S_ISREG(linfo.st_mode):
            raise ValueError(f"{code_prefix}_NOT_REGULAR_FILE")
        if linfo.st_nlink != 1:
            raise ValueError(f"{code_prefix}_HARDLINK_REFUSED")

        try:
            fd = os.open(leaf_name, os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=parent_fd)
        except OSError as exc:
            if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
                raise ValueError(f"{code_prefix}_SYMLINK_REFUSED") from exc
            if exc.errno == errno.ENOENT and missing_error is not None:
                raise ValueError(missing_error) from exc
            raise
    finally:
        os.close(parent_fd)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"{code_prefix}_NOT_REGULAR_FILE")
        if before.st_nlink != 1:
            raise ValueError(f"{code_prefix}_HARDLINK_REFUSED")
        if (before.st_dev, before.st_ino) != (linfo.st_dev, linfo.st_ino):
            raise ValueError(f"{code_prefix}_IDENTITY_CHANGED")
        if before.st_size > max_bytes:
            raise ValueError(f"{code_prefix}_QUOTA_EXCEEDED")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, _STREAM_CHUNK_BYTES)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise ValueError(f"{code_prefix}_QUOTA_EXCEEDED")
            chunks.append(chunk)
        after = os.fstat(fd)
        if _stat_identity(after) != _stat_identity(before):
            raise ValueError(f"{code_prefix}_MUTATED_DURING_READ")
        return b"".join(chunks)
    finally:
        os.close(fd)


def _stream_source_sha256_nofollow(path: Path) -> tuple[str, tuple[int, int, int, int, int]]:
    try:
        linfo = path.lstat()
    except FileNotFoundError as exc:
        raise ValueError("SOURCE_UNREADABLE") from exc
    except OSError as exc:
        raise ValueError("SOURCE_UNREADABLE") from exc
    if stat.S_ISLNK(linfo.st_mode):
        raise ValueError("SOURCE_SYMLINK_REFUSED")
    if not stat.S_ISREG(linfo.st_mode):
        raise ValueError("SOURCE_UNREADABLE")
    if linfo.st_nlink != 1:
        raise ValueError("SOURCE_HARDLINK_REFUSED")

    parent_fd, leaf_name, _ = _open_parent_dir_nofollow(path, code_prefix="SOURCE")
    try:
        try:
            fd = os.open(leaf_name, os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=parent_fd)
        except OSError as exc:
            if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
                raise ValueError("SOURCE_SYMLINK_REFUSED") from exc
            raise ValueError("SOURCE_UNREADABLE") from exc
    finally:
        os.close(parent_fd)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("SOURCE_UNREADABLE")
        if before.st_nlink != 1:
            raise ValueError("SOURCE_HARDLINK_REFUSED")
        if (before.st_dev, before.st_ino) != (linfo.st_dev, linfo.st_ino):
            raise ValueError("SOURCE_IDENTITY_CHANGED")
        hasher = hashlib.sha256()
        while True:
            chunk = os.read(fd, _STREAM_CHUNK_BYTES)
            if not chunk:
                break
            hasher.update(chunk)
        after = os.fstat(fd)
        before_id = _stat_identity(before)
        if _stat_identity(after) != before_id:
            raise ValueError("SOURCE_MUTATED")
        return hasher.hexdigest(), before_id
    finally:
        os.close(fd)


@dataclass(frozen=True)
class SourceManifestEntry:
    """One inventory-backed source occurrence in a persisted snapshot."""

    revision_id: str
    content_id: str
    source_path: Path
    source_sha256: str
    selected_stream_index: int
    selection_source: str
    inventory_digest: str
    policy_decision_ref: str
    custody_state: str
    inventory_artifact_id: str | None = None
    inventory_payload_digest: str | None = None
    occurrence_id: str | None = None
    occurrence_identity_state: str | None = None

    def __post_init__(self) -> None:
        for name in ("revision_id", "content_id", "selection_source",
                     "policy_decision_ref", "custody_state"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name):
                raise ValueError(f"{name} must be a non-empty string")
        if re.fullmatch(r"[0-9a-fA-F]{64}", self.revision_id):
            raise ValueError("revision_id must remain distinct from a content digest")
        for name in ("source_sha256", "inventory_digest"):
            value = getattr(self, name)
            if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
                raise ValueError(f"{name} must be a lowercase SHA-256 digest")
        if not isinstance(self.source_path, Path):
            raise ValueError("source_path must be a Path")
        if isinstance(self.selected_stream_index, bool) or not isinstance(self.selected_stream_index, int) or self.selected_stream_index < 0:
            raise ValueError("selected_stream_index must be a non-negative integer")
        for name in ("inventory_artifact_id", "inventory_payload_digest"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value):
                raise ValueError(f"{name} must be a non-empty string or None")
        if (self.inventory_artifact_id is None) != (self.inventory_payload_digest is None):
            raise ValueError("inventory artifact id and payload digest must be paired")
        if self.inventory_payload_digest is not None and re.fullmatch(r"[0-9a-f]{64}", self.inventory_payload_digest) is None:
            raise ValueError("inventory_payload_digest must be a lowercase SHA-256 digest")
        if self.occurrence_id is not None:
            _validate_occurrence_id(
                self.occurrence_id,
                revision_id=self.revision_id,
                source_sha256=self.source_sha256,
            )
        state = self.occurrence_identity_state
        if state is None:
            state = "VERIFIED" if self.occurrence_id is not None else "NOT_RECORDED_IN_V1_MANIFEST"
            object.__setattr__(self, "occurrence_identity_state", state)
        if state not in OCCURRENCE_IDENTITY_STATES:
            raise ValueError(f"invalid occurrence_identity_state: {state!r}")
        if state == "NOT_RECORDED_IN_V1_MANIFEST" and self.occurrence_id is not None:
            raise ValueError("NOT_RECORDED_IN_V1_MANIFEST requires occurrence_id=None")
        if state == "VERIFIED" and self.occurrence_id is None:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)


@dataclass(frozen=True)
class MultiSourceManifest:
    """Closed, deterministic snapshot of inventory-backed source bindings."""

    entries: tuple[SourceManifestEntry, ...]
    manifest_digest: str
    schema_version: str = MULTI_SOURCE_MANIFEST_V1_SCHEMA

    def __post_init__(self) -> None:
        if self.schema_version not in _VALID_MANIFEST_SCHEMAS:
            raise ValueError("manifest schema mismatch")
        if type(self.entries) is not tuple or not self.entries or any(type(e) is not SourceManifestEntry for e in self.entries):
            raise ValueError("entries must be a non-empty tuple of SourceManifestEntry")
        if len({entry.revision_id for entry in self.entries}) != len(self.entries):
            raise ValueError("duplicate revision_id")
        if len({str(entry.source_path) for entry in self.entries}) != len(self.entries):
            raise ValueError("duplicate locator")
        ordered = tuple(sorted(self.entries, key=lambda entry: (entry.revision_id.encode("utf-8"), str(entry.source_path).encode("utf-8"))))
        if ordered != self.entries:
            raise ValueError("manifest entries are not canonically ordered")
        if not isinstance(self.manifest_digest, str) or re.fullmatch(r"[0-9a-f]{64}", self.manifest_digest) is None:
            raise ValueError("manifest_digest must be a lowercase SHA-256 digest")
        if self.schema_version == _MULTI_SOURCE_SCHEMA_V1_1:
            if any(entry.occurrence_id is None or entry.occurrence_identity_state != "VERIFIED" for entry in self.entries):
                raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
            if len({entry.occurrence_id for entry in self.entries}) != len(self.entries):
                raise ValueError("duplicate occurrence_id")

    def find_entry(self, locator: str | Path, source_sha256: str) -> SourceManifestEntry | None:
        """Find only an exact locator and byte-digest pair; do not normalize locators."""
        locator_text = str(locator)
        return next((entry for entry in self.entries
                     if str(entry.source_path) == locator_text and entry.source_sha256 == source_sha256), None)


def _expected_manifest_digest(manifest: MultiSourceManifest) -> str:
    body = _manifest_body(manifest.entries, schema_version=manifest.schema_version)
    return hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest()


def _build_manifest_lookup_maps(
    entries: tuple[SourceManifestEntry, ...],
) -> tuple[
    dict[tuple[str, str], tuple[SourceManifestEntry, ...]],
    dict[str, tuple[SourceManifestEntry, ...]],
]:
    by_loc_sha: dict[tuple[str, str], list[SourceManifestEntry]] = {}
    by_sha: dict[str, list[SourceManifestEntry]] = {}
    for entry in entries:
        by_loc_sha.setdefault((str(entry.source_path), entry.source_sha256), []).append(entry)
        by_sha.setdefault(entry.source_sha256, []).append(entry)
    return (
        {key: tuple(items) for key, items in by_loc_sha.items()},
        {key: tuple(items) for key, items in by_sha.items()},
    )


def _validate_indexed_manifest_digest(manifest: MultiSourceManifest, manifest_digest: str) -> None:
    expected = _expected_manifest_digest(manifest)
    if manifest.manifest_digest != expected or manifest_digest != expected:
        raise ValueError("manifest digest mismatch")


def _validate_indexed_manifest_maps(
    entries: tuple[SourceManifestEntry, ...],
    entries_by_locator_and_sha256: Mapping[tuple[str, str], tuple[SourceManifestEntry, ...]],
    entries_by_sha256: Mapping[str, tuple[SourceManifestEntry, ...]],
) -> tuple[
    Mapping[tuple[str, str], tuple[SourceManifestEntry, ...]],
    Mapping[str, tuple[SourceManifestEntry, ...]],
]:
    if not isinstance(entries_by_locator_and_sha256, Mapping):
        raise TypeError("entries_by_locator_and_sha256 must be a Mapping")
    if not isinstance(entries_by_sha256, Mapping):
        raise TypeError("entries_by_sha256 must be a Mapping")
    expected_by_loc_sha, expected_by_sha = _build_manifest_lookup_maps(entries)
    if dict(entries_by_locator_and_sha256) != expected_by_loc_sha:
        raise ValueError("indexed manifest lookup maps mismatch")
    if dict(entries_by_sha256) != expected_by_sha:
        raise ValueError("indexed manifest lookup maps mismatch")
    return MappingProxyType(expected_by_loc_sha), MappingProxyType(expected_by_sha)


@dataclass(frozen=True)
class IndexedMultiSourceManifest:
    """Immutable indexed lookup view bound to a cryptographically verified MultiSourceManifest."""

    manifest: MultiSourceManifest
    manifest_digest: str
    entries_by_locator_and_sha256: Mapping[tuple[str, str], tuple[SourceManifestEntry, ...]]
    entries_by_sha256: Mapping[str, tuple[SourceManifestEntry, ...]]

    def __post_init__(self) -> None:
        if type(self.manifest) is not MultiSourceManifest:
            raise TypeError("manifest must be MultiSourceManifest")
        _validate_indexed_manifest_digest(self.manifest, self.manifest_digest)
        frozen_by_loc_sha, frozen_by_sha = _validate_indexed_manifest_maps(
            self.manifest.entries,
            self.entries_by_locator_and_sha256,
            self.entries_by_sha256,
        )
        object.__setattr__(self, "entries_by_locator_and_sha256", frozen_by_loc_sha)
        object.__setattr__(self, "entries_by_sha256", frozen_by_sha)

    @classmethod
    def from_manifest(cls, manifest: MultiSourceManifest) -> IndexedMultiSourceManifest:
        """Build an immutable indexed wrapper from a verified MultiSourceManifest."""
        if type(manifest) is not MultiSourceManifest:
            raise TypeError("manifest must be MultiSourceManifest")
        by_loc_sha, by_sha = _build_manifest_lookup_maps(manifest.entries)
        return cls(
            manifest=manifest,
            manifest_digest=manifest.manifest_digest,
            entries_by_locator_and_sha256=MappingProxyType(by_loc_sha),
            entries_by_sha256=MappingProxyType(by_sha),
        )

    def find_entry(self, locator: str | Path, source_sha256: str) -> SourceManifestEntry | None:
        """Find only an exact locator and byte-digest pair in O(1); do not normalize locators."""
        matches = self.entries_by_locator_and_sha256.get((str(locator), source_sha256), ())
        return matches[0] if len(matches) == 1 else None

    def entries_for_sha256(self, source_sha256: str) -> tuple[SourceManifestEntry, ...]:
        """Return all manifest entries matching ``source_sha256`` in O(1)."""
        return self.entries_by_sha256.get(source_sha256, ())


def index_multi_source_manifest(manifest: MultiSourceManifest) -> IndexedMultiSourceManifest:
    """Build an immutable IndexedMultiSourceManifest for repeated retrieval calls."""
    return IndexedMultiSourceManifest.from_manifest(manifest)


_MULTI_SOURCE_SCHEMA = MULTI_SOURCE_MANIFEST_V1_SCHEMA
_MULTI_SOURCE_SCHEMA_V1_1 = MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
_VALID_MANIFEST_SCHEMAS = (_MULTI_SOURCE_SCHEMA, _MULTI_SOURCE_SCHEMA_V1_1)
_ENTRY_FIELDS = (
    "revision_id", "content_id", "source_path", "source_sha256",
    "selected_stream_index", "selection_source", "inventory_digest",
    "policy_decision_ref", "custody_state", "inventory_artifact_id",
    "inventory_payload_digest",
)
_ENTRY_FIELDS_V1_1 = (*_ENTRY_FIELDS, "occurrence_id")


def _entry_dict(
    entry: SourceManifestEntry, *, schema_version: str = _MULTI_SOURCE_SCHEMA
) -> dict[str, Any]:
    if schema_version not in _VALID_MANIFEST_SCHEMAS:
        raise ValueError("manifest schema mismatch")
    base = {
        "revision_id": entry.revision_id,
        "content_id": entry.content_id,
        "source_path": str(entry.source_path),
        "source_sha256": entry.source_sha256,
        "selected_stream_index": entry.selected_stream_index,
        "selection_source": entry.selection_source,
        "inventory_digest": entry.inventory_digest,
        "policy_decision_ref": entry.policy_decision_ref,
        "custody_state": entry.custody_state,
        "inventory_artifact_id": entry.inventory_artifact_id,
        "inventory_payload_digest": entry.inventory_payload_digest,
    }
    if schema_version == _MULTI_SOURCE_SCHEMA_V1_1:
        if entry.occurrence_id is None or entry.occurrence_identity_state != "VERIFIED":
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        base["occurrence_id"] = entry.occurrence_id
    return base


def _manifest_body(
    entries: tuple[SourceManifestEntry, ...], *, schema_version: str = _MULTI_SOURCE_SCHEMA
) -> dict[str, Any]:
    if schema_version not in _VALID_MANIFEST_SCHEMAS:
        raise ValueError("manifest schema mismatch")
    return {
        "entries": [_entry_dict(entry, schema_version=schema_version) for entry in entries],
        "schema_version": schema_version,
    }


def _canonical_manifest_bytes(document: dict[str, Any]) -> bytes:
    return json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def build_multi_source_manifest(
    bindings: Any, *, schema_version: str = _MULTI_SOURCE_SCHEMA
) -> MultiSourceManifest:
    """Build a snapshot from exact Gate-0 SourceBinding values without source I/O."""
    if schema_version not in _VALID_MANIFEST_SCHEMAS:
        raise ValueError("manifest schema mismatch")
    values = tuple(bindings)
    if not values:
        raise ValueError("manifest requires a non-empty snapshot")
    if any(type(binding) is not SourceBinding for binding in values):
        raise TypeError("manifest accepts SourceBinding values only")
    revisions = [binding.revision_ref.revision_id for binding in values]
    locators = [binding.revision_ref.locator for binding in values]
    if len(set(revisions)) != len(revisions):
        raise ValueError("duplicate revision_id")
    if len(set(locators)) != len(locators):
        raise ValueError("duplicate locator")
    entries = []
    seen_occurrences: set[str] = set()
    for binding in values:
        if str(binding.source_path) != binding.revision_ref.locator:
            raise ValueError("source path and inventory locator disagree")
        inventory_payload = binding.inventory
        if type(inventory_payload) is not InventoryPayload:
            raise ValueError("binding inventory has an invalid type")
        policy_ref = inventory_payload.policy_decision.policy_decision_id
        if policy_ref != binding.policy_decision_ref:
            raise ValueError("policy decision reference disagrees with inventory")
        inventory_records = (*inventory_payload.source_records, *inventory_payload.discovery_records)
        for row in inventory_records:
            if not isinstance(row, dict):
                raise ValueError("inventory record has an invalid type")
            try:
                expected_record_digest = record_digest(row)
            except (TypeError, ValueError) as exc:
                raise ValueError("inventory record envelope is invalid") from exc
            if row.get("record_digest") != expected_record_digest:
                raise ValueError("inventory record digest mismatch")
        inventory_body = {
            "source_records": list(inventory_payload.source_records),
            "discovery_records": list(inventory_payload.discovery_records),
            "policy_decision_id": policy_ref,
        }
        expected_inventory_digest = digest_bytes(canonical_bytes(inventory_body))
        if inventory_payload.inventory_digest != expected_inventory_digest:
            # Multi-occurrence Gate-0 inventories sort discovery_records by record_id while
            # hashing discovery rows in source_records order.
            auth_by_id = {
                row.get("payload", {}).get("discovery_authorization_id"): row
                for row in inventory_payload.discovery_records
                if isinstance(row, dict) and isinstance(row.get("payload"), dict)
            }
            ordered_auth = [
                auth_by_id.get(row.get("payload", {}).get("discovery_authorization_id"))
                for row in inventory_payload.source_records
                if isinstance(row, dict) and isinstance(row.get("payload"), dict)
            ]
            alt_digest = digest_bytes(
                canonical_bytes({
                    "source_records": list(inventory_payload.source_records),
                    "discovery_records": ordered_auth,
                    "policy_decision_id": policy_ref,
                })
            )
            if any(item is None for item in ordered_auth) or inventory_payload.inventory_digest != alt_digest:
                raise ValueError("inventory digest mismatch")
        records = [
            row.get("payload") for row in inventory_payload.source_records
            if isinstance(row, dict) and isinstance(row.get("payload"), dict)
            and row["payload"].get("revision_id") == binding.revision_ref.revision_id
            and row["payload"].get("locator") == binding.revision_ref.locator
        ]
        if len(records) != 1:
            raise ValueError("binding must resolve to exactly one inventory record")
        record = records[0]
        if (record.get("content_id") != binding.revision_ref.content_id
                or record.get("content_digest") != binding.source_sha256
                or record.get("custody", {}).get("state") != binding.custody_state
                or binding.revision_ref not in inventory_payload.revision_refs):
            raise ValueError("binding fields disagree with inventory provenance")
        envelope = binding.inventory_envelope
        if envelope is not None:
            envelope_payload = {"records": list(inventory_payload.source_records), "revision_ids": [binding.revision_ref.revision_id]}
            if envelope.policy_decision_id != binding.policy_decision_ref or not envelope.binds(envelope_payload):
                raise ValueError("inventory artifact does not bind the source inventory")

        entry_occ_id: str | None = None
        entry_occ_state = "NOT_RECORDED_IN_V1_MANIFEST"
        if schema_version == _MULTI_SOURCE_SCHEMA_V1_1:
            raw_occ_id = record.get("occurrence_id")
            entry_occ_id = _validate_occurrence_id(
                raw_occ_id,
                revision_id=binding.revision_ref.revision_id,
                source_sha256=binding.source_sha256,
            )
            auth_id = record.get("discovery_authorization_id")
            matching_auth = [
                row.get("payload")
                for row in inventory_payload.discovery_records
                if isinstance(row, dict)
                and isinstance(row.get("payload"), dict)
                and row["payload"].get("discovery_authorization_id") == auth_id
            ]
            if matching_auth:
                auth_payload = matching_auth[0]
                if (
                    entry_occ_id not in auth_payload.get("occurrence_scope", ())
                    or str(binding.source_path) not in auth_payload.get("locator_scope", ())
                    or auth_payload.get("policy_decision_id") != policy_ref
                ):
                    raise ValueError("discovery authorization scope disagrees with occurrence_id")
            if entry_occ_id in seen_occurrences:
                raise ValueError("duplicate occurrence_id")
            seen_occurrences.add(entry_occ_id)
            entry_occ_state = "VERIFIED"

        entries.append(SourceManifestEntry(
            revision_id=binding.revision_ref.revision_id,
            content_id=binding.revision_ref.content_id,
            source_path=binding.source_path,
            source_sha256=binding.source_sha256,
            selected_stream_index=binding.revision_ref.selected_stream_index,
            selection_source=binding.revision_ref.selection_source,
            inventory_digest=binding.inventory.inventory_digest,
            policy_decision_ref=binding.policy_decision_ref,
            custody_state=binding.custody_state,
            inventory_artifact_id=envelope.artifact_id if envelope else None,
            inventory_payload_digest=envelope.payload_digest if envelope else None,
            occurrence_id=entry_occ_id,
            occurrence_identity_state=entry_occ_state,
        ))
    ordered = tuple(sorted(entries, key=lambda entry: (entry.revision_id.encode("utf-8"), str(entry.source_path).encode("utf-8"))))
    digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body(ordered, schema_version=schema_version))).hexdigest()
    return MultiSourceManifest(ordered, digest, schema_version=schema_version)


def save_multi_source_manifest(
    manifest: MultiSourceManifest,
    destination: str | Path,
    *,
    authorized_output_root: str | Path | None = None,
    allowed_root: str | Path | None = None,
) -> None:
    """Persist canonical JSON atomically with no-follow, hardlink, and optional root containment guards."""
    if not isinstance(manifest, MultiSourceManifest):
        raise TypeError("manifest must be MultiSourceManifest")
    if authorized_output_root is not None and allowed_root is not None:
        if Path(authorized_output_root).resolve() != Path(allowed_root).resolve():
            raise ValueError("MANIFEST_OUTPUT_ROOT_MISMATCH")
    containment_root = authorized_output_root if authorized_output_root is not None else allowed_root

    target = Path(os.fspath(destination))
    for entry in manifest.entries:
        if str(target) == str(entry.source_path):
            raise ValueError("manifest destination overlaps a source locator")
        try:
            if target.samefile(entry.source_path):
                raise ValueError("manifest destination aliases a source file")
        except FileNotFoundError:
            pass
        except OSError as exc:
            raise ValueError("cannot verify manifest destination is separate from source files") from exc

    body = _manifest_body(manifest.entries, schema_version=manifest.schema_version)
    expected = hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest()
    if manifest.manifest_digest != expected:
        raise ValueError("manifest digest mismatch")
    document = dict(body, manifest_digest=manifest.manifest_digest)
    raw = _canonical_manifest_bytes(document)

    parent_fd, leaf_name, resolved_target = _open_parent_dir_nofollow(
        target, allowed_root=containment_root, code_prefix="MANIFEST_OUTPUT"
    )
    tmp_name = ""
    try:
        for entry in manifest.entries:
            if str(resolved_target) == str(entry.source_path):
                raise ValueError("manifest destination overlaps a source locator")
            try:
                src_stat = entry.source_path.lstat()
            except FileNotFoundError:
                src_stat = None
            except OSError as exc:
                raise ValueError("cannot verify manifest destination is separate from source files") from exc
            if src_stat is not None:
                try:
                    dst_stat = os.lstat(leaf_name, dir_fd=parent_fd)
                except FileNotFoundError:
                    dst_stat = None
                if dst_stat is not None and (dst_stat.st_dev, dst_stat.st_ino) == (src_stat.st_dev, src_stat.st_ino):
                    raise ValueError("manifest destination aliases a source file")

        try:
            existing_info = os.lstat(leaf_name, dir_fd=parent_fd)
        except FileNotFoundError:
            existing_info = None
        if existing_info is not None:
            if stat.S_ISLNK(existing_info.st_mode):
                raise ValueError("MANIFEST_OUTPUT_SYMLINK_REFUSED")
            if not stat.S_ISREG(existing_info.st_mode):
                raise ValueError("MANIFEST_OUTPUT_NOT_REGULAR_FILE")
            if existing_info.st_nlink != 1:
                raise ValueError("MANIFEST_OUTPUT_HARDLINK_REFUSED")

        for _ in range(10):
            candidate_tmp = f".manifest-{secrets.token_hex(12)}.tmp"
            try:
                fd = os.open(
                    candidate_tmp,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC,
                    0o600,
                    dir_fd=parent_fd,
                )
                tmp_name = candidate_tmp
                break
            except FileExistsError:
                continue
        else:
            raise FileExistsError("MANIFEST_OUTPUT_TEMP_EXHAUSTED")

        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp_name, leaf_name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
        tmp_name = ""
        os.fsync(parent_fd)
    finally:
        if tmp_name:
            try:
                os.unlink(tmp_name, dir_fd=parent_fd)
            except FileNotFoundError:
                pass
        os.close(parent_fd)


def load_multi_source_manifest(
    source: str | Path, *, allowed_root: str | Path | None = None
) -> MultiSourceManifest:
    """Load and verify canonical manifest JSON without opening any listed source."""
    raw = _read_regular_file_bytes(
        source, allowed_root=allowed_root, code_prefix="MANIFEST"
    )
    try:
        document = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_finite_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("invalid manifest JSON") from exc
    if not isinstance(document, dict) or set(document) != {"schema_version", "entries", "manifest_digest"}:
        raise ValueError("manifest fields mismatch")
    schema_version = document["schema_version"]
    if schema_version not in _VALID_MANIFEST_SCHEMAS or not isinstance(document["entries"], list):
        raise ValueError("manifest schema mismatch")
    expected_fields = (
        _ENTRY_FIELDS if schema_version == _MULTI_SOURCE_SCHEMA else _ENTRY_FIELDS_V1_1
    )
    entries = []
    for item in document["entries"]:
        if not isinstance(item, dict) or set(item) != set(expected_fields):
            raise ValueError("manifest entry fields mismatch")
        if not isinstance(item["source_path"], str):
            raise ValueError("source_path must be a string")
        try:
            extra = (
                {"occurrence_id": None, "occurrence_identity_state": "NOT_RECORDED_IN_V1_MANIFEST"}
                if schema_version == _MULTI_SOURCE_SCHEMA
                else {"occurrence_identity_state": "VERIFIED"}
            )
            entries.append(
                SourceManifestEntry(**{**item, "source_path": Path(item["source_path"]), **extra})
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("invalid manifest entry") from exc
    entry_tuple = tuple(entries)
    if not entry_tuple:
        raise ValueError("manifest requires a non-empty snapshot")
    if len({entry.revision_id for entry in entry_tuple}) != len(entry_tuple):
        raise ValueError("duplicate revision_id")
    if len({str(entry.source_path) for entry in entry_tuple}) != len(entry_tuple):
        raise ValueError("duplicate locator")
    if schema_version == _MULTI_SOURCE_SCHEMA_V1_1:
        if len({entry.occurrence_id for entry in entry_tuple}) != len(entry_tuple):
            raise ValueError("duplicate occurrence_id")
    ordered = tuple(sorted(entry_tuple, key=lambda entry: (entry.revision_id.encode("utf-8"), str(entry.source_path).encode("utf-8"))))
    if ordered != entry_tuple:
        raise ValueError("manifest entries are not canonically ordered")
    body = _manifest_body(entry_tuple, schema_version=schema_version)
    expected = hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest()
    if not isinstance(document["manifest_digest"], str) or document["manifest_digest"] != expected:
        raise ValueError("manifest digest mismatch")
    if raw != _canonical_manifest_bytes(dict(body, manifest_digest=expected)):
        raise ValueError("manifest JSON is not canonical")
    return MultiSourceManifest(entry_tuple, expected, schema_version=schema_version)


def _verify_inventory_records_and_digest(
    source_records: Sequence[Any],
    discovery_records: Sequence[Any],
    policy_decision_id: str,
    expected_inventory_digest: str,
) -> bool:
    for row in (*source_records, *discovery_records):
        if not isinstance(row, dict):
            return False
        try:
            if row.get("record_digest") != record_digest(row):
                return False
        except (TypeError, ValueError):
            return False
    direct_body = {
        "source_records": list(source_records),
        "discovery_records": list(discovery_records),
        "policy_decision_id": policy_decision_id,
    }
    if digest_bytes(canonical_bytes(direct_body)) == expected_inventory_digest:
        return True
    auth_by_id = {
        row.get("payload", {}).get("discovery_authorization_id"): row
        for row in discovery_records
        if isinstance(row, dict) and isinstance(row.get("payload"), dict)
    }
    ordered_auth = [
        auth_by_id.get(row.get("payload", {}).get("discovery_authorization_id"))
        for row in source_records
        if isinstance(row, dict) and isinstance(row.get("payload"), dict)
    ]
    if ordered_auth and not any(item is None for item in ordered_auth):
        alt_body = {
            "source_records": list(source_records),
            "discovery_records": ordered_auth,
            "policy_decision_id": policy_decision_id,
        }
        if digest_bytes(canonical_bytes(alt_body)) == expected_inventory_digest:
            return True
    return False


def _extract_verified_occurrence_id(
    entry: SourceManifestEntry,
    source_records: Sequence[Any],
    discovery_records: Sequence[Any],
) -> str:
    matches = [
        row.get("payload")
        for row in source_records
        if isinstance(row, dict)
        and isinstance(row.get("payload"), dict)
        and row["payload"].get("revision_id") == entry.revision_id
        and row["payload"].get("locator") == str(entry.source_path)
    ]
    if len(matches) != 1:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    rec = matches[0]
    if (
        rec.get("content_id") != entry.content_id
        or rec.get("content_digest") != entry.source_sha256
        or rec.get("custody", {}).get("state") != entry.custody_state
    ):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    try:
        occ_id = _validate_occurrence_id(
            rec.get("occurrence_id"),
            revision_id=entry.revision_id,
            source_sha256=entry.source_sha256,
        )
    except ValueError as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    auth_id = rec.get("discovery_authorization_id")
    matching_auth = [
        row.get("payload")
        for row in discovery_records
        if isinstance(row, dict)
        and isinstance(row.get("payload"), dict)
        and row["payload"].get("discovery_authorization_id") == auth_id
    ]
    if discovery_records:
        if len(matching_auth) != 1:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        auth = matching_auth[0]
        if (
            occ_id not in auth.get("occurrence_scope", ())
            or str(entry.source_path) not in auth.get("locator_scope", ())
            or auth.get("policy_decision_id") != entry.policy_decision_ref
        ):
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return occ_id


def recover_occurrence_id_from_inventory_payload(
    entry: SourceManifestEntry, payload: InventoryPayload
) -> str:
    """Cryptographically recover occurrence_id for a manifest entry from a Gate-0 InventoryPayload."""
    if not isinstance(entry, SourceManifestEntry) or type(payload) is not InventoryPayload:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    if payload.policy_decision.policy_decision_id != entry.policy_decision_ref:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    if payload.inventory_digest != entry.inventory_digest:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    if not _verify_inventory_records_and_digest(
        payload.source_records,
        payload.discovery_records,
        entry.policy_decision_ref,
        entry.inventory_digest,
    ):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    if entry.inventory_payload_digest is not None:
        rev_ids = [
            row["payload"]["revision_id"]
            for row in payload.source_records
            if isinstance(row, dict) and isinstance(row.get("payload"), dict)
        ]
        cand_single = digest_bytes(
            canonical_bytes({"records": list(payload.source_records), "revision_ids": [entry.revision_id]})
        )
        cand_all = digest_bytes(
            canonical_bytes({"records": list(payload.source_records), "revision_ids": rev_ids})
        )
        if entry.inventory_payload_digest not in {cand_single, cand_all}:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return _extract_verified_occurrence_id(
        entry, payload.source_records, payload.discovery_records
    )


def recover_occurrence_id_from_source_manifest(
    entry: SourceManifestEntry,
    source_manifest_path: str | Path,
    *,
    allowed_root: str | Path | None = None,
) -> str:
    """Cryptographically recover occurrence_id for a manifest entry from Gate-0 source_manifest.json."""
    if not isinstance(entry, SourceManifestEntry):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    sm_path = Path(os.fspath(source_manifest_path))
    try:
        raw = _read_regular_file_bytes(
            sm_path,
            allowed_root=allowed_root,
            code_prefix="SOURCE_MANIFEST",
        )
        doc = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_finite_constant,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    if (
        not isinstance(doc, dict)
        or set(doc) != {"records", "revision_ids"}
        or not isinstance(doc["records"], list)
        or not isinstance(doc["revision_ids"], list)
        or entry.revision_id not in doc["revision_ids"]
    ):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    for row in doc["records"]:
        if (
            not isinstance(row, dict)
            or row.get("record_type") != "occurrence_revision"
            or row.get("record_schema_version") != "gate0.v1"
        ):
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        try:
            if row.get("record_digest") != record_digest(row):
                raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        except (TypeError, ValueError) as exc:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc

    has_payload_binding = False
    if entry.inventory_payload_digest is not None:
        actual_payload_digest = digest_bytes(canonical_bytes(doc))
        if actual_payload_digest != entry.inventory_payload_digest:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        if entry.inventory_artifact_id is not None:
            expected_artifact_id = opaque_id(
                "artifact", {"type": "source_manifest.json", "digest": actual_payload_digest}
            )
            if expected_artifact_id != entry.inventory_artifact_id:
                raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        has_payload_binding = True

    discovery_records: list[dict[str, Any]] = []
    has_inventory_binding = False
    auth_path = sm_path.parent / "discovery_authorizations.jsonl"
    try:
        auth_raw = _read_regular_file_bytes(
            auth_path,
            allowed_root=allowed_root,
            code_prefix="DISCOVERY_AUTH",
        )
        auth_exists = True
    except FileNotFoundError:
        auth_raw = b""
        auth_exists = False
    except (OSError, ValueError) as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    if auth_exists:
        try:
            for line in auth_raw.decode("utf-8").splitlines():
                if not line.strip():
                    continue
                auth_row = json.loads(
                    line,
                    object_pairs_hook=_reject_duplicate_keys,
                    parse_constant=_reject_non_finite_constant,
                )
                if not isinstance(auth_row, dict):
                    raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
                discovery_records.append(auth_row)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
        if not _verify_inventory_records_and_digest(
            doc["records"],
            discovery_records,
            entry.policy_decision_ref,
            entry.inventory_digest,
        ):
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        has_inventory_binding = True

    if not has_payload_binding and not has_inventory_binding:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)

    return _extract_verified_occurrence_id(entry, doc["records"], discovery_records)


def _entry_matches_inventory_payload(entry: SourceManifestEntry, payload: InventoryPayload) -> bool:
    if payload.inventory_digest != entry.inventory_digest:
        return False
    return any(
        isinstance(row, dict)
        and isinstance(row.get("payload"), dict)
        and row["payload"].get("revision_id") == entry.revision_id
        and row["payload"].get("locator") == str(entry.source_path)
        for row in payload.source_records
    )


def _entry_matches_source_manifest(
    entry: SourceManifestEntry,
    source_manifest_path: str | Path,
    *,
    allowed_root: str | Path | None = None,
) -> bool:
    try:
        raw = _read_regular_file_bytes(
            source_manifest_path,
            allowed_root=allowed_root,
            code_prefix="SOURCE_MANIFEST",
        )
        doc = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_finite_constant,
        )
    except ValueError as exc:
        msg = str(exc)
        if msg.startswith(("SOURCE_MANIFEST_", "MANIFEST_")) and any(
            token in msg
            for token in (
                "SYMLINK",
                "HARDLINK",
                "ESCAPE",
                "NOT_REGULAR_FILE",
                "NOT_DIRECTORY",
                "NUL_REFUSED",
                "FILENAME_INVALID",
                "IDENTITY_CHANGED",
                "MUTATED_DURING_READ",
            )
        ):
            raise
        return False
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    if not isinstance(doc, dict) or not isinstance(doc.get("records"), list):
        return False
    return any(
        isinstance(row, dict)
        and isinstance(row.get("payload"), dict)
        and row["payload"].get("revision_id") == entry.revision_id
        and row["payload"].get("locator") == str(entry.source_path)
        for row in doc["records"]
    )


def resolve_manifest_occurrence_ids(
    manifest: MultiSourceManifest,
    *,
    inventory_payloads: Sequence[InventoryPayload] = (),
    source_manifest_paths: Sequence[str | Path] = (),
    allowed_root: str | Path | None = None,
) -> dict[tuple[str, str], str]:
    """Resolve and verify unique occurrence_id for every entry in ``manifest``."""
    if not isinstance(manifest, MultiSourceManifest):
        raise TypeError("manifest must be MultiSourceManifest")
    resolved: dict[tuple[str, str], str] = {}
    for entry in manifest.entries:
        key = (entry.revision_id, str(entry.source_path))
        if entry.occurrence_id is not None and entry.occurrence_identity_state == "VERIFIED":
            resolved[key] = entry.occurrence_id
            continue
        candidates: list[str] = []
        for payload in inventory_payloads:
            if type(payload) is InventoryPayload and _entry_matches_inventory_payload(entry, payload):
                candidates.append(recover_occurrence_id_from_inventory_payload(entry, payload))
        for sm_path in source_manifest_paths:
            if _entry_matches_source_manifest(entry, sm_path, allowed_root=allowed_root):
                candidates.append(
                    recover_occurrence_id_from_source_manifest(
                        entry, sm_path, allowed_root=allowed_root
                    )
                )
        unique_candidates = set(candidates)
        if len(unique_candidates) != 1:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        resolved[key] = next(iter(unique_candidates))

    if len(set(resolved.values())) != len(resolved):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return resolved


def _synthetic_probe() -> ProbeEvidence:
    """Provide the minimal local probe required for a synthetic source.

    This is structural probe evidence, not a claim about a decoded media
    stream. Real media probing remains outside Gate-0/FVS scope.
    """
    return ProbeEvidence(
        ffprobe_json={"streams": [{"index": 0, "codec_type": "video"}]},
        time_base=(1, 1),
        probe_ref="synthetic_probe",
    )


def inventory_source(
    source_path: str | Path,
    run_dir: str | Path,
    policy: PolicyDecision,
    *,
    occurrence_id: str | None = None,
    revision_id: str | None = None,
    content_id: str | None = None,
    selected_stream_index: int = 0,
    now: str | None = None,
    expected_egress_manifest_digest: str | None = None,
) -> SourceBinding:
    """Inventory one local source under an already-issued discovery policy.

    The source is opened only for hashing and Gate-0 inventory.  No copy,
    rewrite, canonicalization, or deletion is performed on the source path.
    """
    if not isinstance(policy, PolicyDecision):
        raise PolicyDenied("missing discovery policy")
    now = resolve_policy_use_time(now)
    path = Path(source_path)

    if revision_id is None:
        if len(policy.revision_scope) != 1:
            raise ValueError("REVISION_ID_REQUIRED_FOR_MULTI_SCOPE_POLICY")
        revision_id = policy.revision_scope[0]
    if re.fullmatch(r"[0-9a-fA-F]{64}", str(revision_id)):
        raise ValueError("revision identifier must remain a logical revision, not a content digest")
    if revision_id not in policy.revision_scope:
        raise ValueError("REVISION_OUTSIDE_POLICY_SCOPE")

    validate_inventory_authorization(
        (revision_id,),
        policy,
        now=now,
        expected_egress_manifest_digest=expected_egress_manifest_digest,
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
    )

    source_sha256, pre_identity = _stream_source_sha256_nofollow(path)
    run_path = Path(run_dir)
    if run_path.exists() or run_path.is_symlink():
        try:
            rinfo = run_path.lstat()
        except OSError as exc:
            raise ValueError("RUN_DIR_UNREADABLE") from exc
        if stat.S_ISLNK(rinfo.st_mode) or not stat.S_ISDIR(rinfo.st_mode):
            raise ValueError("RUN_DIR_SYMLINK_REFUSED")
    content_id = content_id or opaque_id("content", {"path": str(path), "digest": source_sha256})
    occurrence_id = occurrence_id or opaque_id("occurrence", {"revision": revision_id, "path": str(path)})
    occurrence = SourceOccurrence(occurrence_id, revision_id, content_id, path)
    payload = inventory(
        occurrences=(occurrence,),
        probe_by_revision={revision_id: _synthetic_probe()},
        authorization=policy,
        output_root=run_path,
        selected_stream_index=selected_stream_index,
        now=now,
        expected_egress_manifest_digest=expected_egress_manifest_digest,
    ).payload
    post_sha256, post_identity = _stream_source_sha256_nofollow(path)
    if post_sha256 != source_sha256 or post_identity != pre_identity:
        raise ValueError("SOURCE_MUTATED_DURING_INVENTORY")
    if (
        not payload.source_records
        or payload.source_records[0].get("payload", {}).get("content_digest") != source_sha256
    ):
        raise ValueError("INVENTORY_DIGEST_MISMATCH")
    revision_ref = payload.revision_refs[0]
    manifest_payload = {"records": list(payload.source_records), "revision_ids": [revision_id]}
    envelope = ArtifactEnvelope.create(
        "source_manifest.json",
        manifest_payload,
        producer_attempt_id=opaque_id("attempt", {"source": source_sha256, "revision": revision_id}),
        policy_decision_id=policy.policy_decision_id,
        retention_class="SOURCE_REFERENCE",
        created_at=now,
    )
    return SourceBinding(
        revision_ref=revision_ref,
        source_path=path,
        source_sha256=source_sha256,
        inventory=payload,
        policy_decision_ref=policy.policy_decision_id,
        custody_state="PRESERVED",
        inventory_envelope=envelope,
    )
