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
from ._inventory_boundary import (
    EXPECTED_PROVIDER_MODEL_BOUNDARY,
    EXPECTED_RETENTION_CLASS,
    InventoryDigestInput,
    precheck_discovery_policy_boundary,
    verify_inventory_digest_input,
    verify_inventory_payload_digest,
)
from ._sandbox_fs import (
    SandboxDirectoryChangedError,
    SandboxDirectorySymlinkError,
    macos_system_root_parts,
    open_directory_sandbox_fallback_darwin,
)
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
_DIR_OPEN_FLAGS = os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC
_REG_OPEN_FLAGS = os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC
_DEFAULT_MAX_MANIFEST_BYTES = 64 * 1024 * 1024
_STREAM_CHUNK_BYTES = 1024 * 1024

_HEX64_ANY_RE = re.compile(r"[0-9a-fA-F]{64}")
_HEX64_LOWER_RE = re.compile(r"[0-9a-f]{64}")
_SECURITY_READ_ERROR_TOKENS = (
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

_MULTI_SOURCE_SCHEMA = MULTI_SOURCE_MANIFEST_V1_SCHEMA
_MULTI_SOURCE_SCHEMA_V1_1 = MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
_VALID_MANIFEST_SCHEMAS = (_MULTI_SOURCE_SCHEMA, _MULTI_SOURCE_SCHEMA_V1_1)
_ENTRY_FIELDS = (
    "revision_id",
    "content_id",
    "source_path",
    "source_sha256",
    "selected_stream_index",
    "selection_source",
    "inventory_digest",
    "policy_decision_ref",
    "custody_state",
    "inventory_artifact_id",
    "inventory_payload_digest",
)
_ENTRY_FIELDS_V1_1 = (*_ENTRY_FIELDS, "occurrence_id")

_macos_system_root_parts = macos_system_root_parts


def _require(condition: bool, message: str, exc_type: type[Exception] = ValueError) -> None:
    if not condition:
        raise exc_type(message)


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        _require(key not in result, "duplicate JSON object key")
        result[key] = value
    return result


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant: {token}")


def _is_non_empty_no_nul(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    return bool(value.strip()) and "\x00" not in value


def _validate_occurrence_id(
    value: Any, *, revision_id: str, source_sha256: str
) -> str:
    _require(_is_non_empty_no_nul(value), "occurrence_id must be a non-empty string without NUL")
    _require(not _HEX64_ANY_RE.fullmatch(value), "occurrence_id must remain distinct from a content digest")
    _require(value != revision_id, "occurrence_id must never equal or be synthesized from revision_id")
    _require(value != source_sha256, "occurrence_id must never equal source_sha256")
    return value


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        info.st_size,
        stat.S_IMODE(info.st_mode),
        info.st_mtime_ns,
    )


class _NoFollowPathOpener:
    """Descriptor-relative parent directory validation and opening without symlinks."""

    @staticmethod
    def _raise_dir_open_error(exc: OSError, code_prefix: str, symlink_suffix: str) -> None:
        if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
            raise ValueError(f"{code_prefix}_{symlink_suffix}") from exc
        if exc.errno == errno.ENOTDIR:
            raise ValueError(f"{code_prefix}_PARENT_NOT_DIRECTORY") from exc
        raise ValueError(f"{code_prefix}_PARENT_UNREADABLE") from exc

    @classmethod
    def open_dir_step(cls, fd: int, part: str, is_leaf: bool, code_prefix: str) -> int:
        try:
            info = os.lstat(part, dir_fd=fd)
        except OSError as exc:
            raise ValueError(f"{code_prefix}_PARENT_UNREADABLE") from exc
        symlink_suffix = "PARENT_SYMLINK_REFUSED" if is_leaf else "SYMLINK_REFUSED"
        _require(not stat.S_ISLNK(info.st_mode), f"{code_prefix}_{symlink_suffix}")
        _require(stat.S_ISDIR(info.st_mode), f"{code_prefix}_PARENT_NOT_DIRECTORY")
        try:
            return os.open(part, _DIR_OPEN_FLAGS, dir_fd=fd)
        except OSError as exc:
            cls._raise_dir_open_error(exc, code_prefix, "SYMLINK_REFUSED")
            raise  # unreachable

    @classmethod
    def walk_dir_parts(
        cls, start_fd: int, parts: tuple[str, ...], code_prefix: str
    ) -> int:
        fd = start_fd
        last_idx = len(parts) - 1
        try:
            for idx, part in enumerate(parts):
                child = cls.open_dir_step(fd, part, idx == last_idx, code_prefix)
                os.close(fd)
                fd = child
        except BaseException:
            os.close(fd)
            raise
        return fd

    @classmethod
    def sandbox_fallback_darwin(cls, parts: tuple[str, ...], code_prefix: str) -> int:
        try:
            fd, _ = open_directory_sandbox_fallback_darwin(parts, flags=_DIR_OPEN_FLAGS)
            return fd
        except SandboxDirectoryChangedError as exc:
            raise ValueError(f"{code_prefix}_PARENT_SYMLINK_REFUSED") from exc
        except SandboxDirectorySymlinkError as exc:
            suffix = "PARENT_SYMLINK_REFUSED" if exc.is_leaf else "SYMLINK_REFUSED"
            raise ValueError(f"{code_prefix}_{suffix}") from exc
        except OSError as exc:
            cls._raise_dir_open_error(exc, code_prefix, "PARENT_SYMLINK_REFUSED")
            raise  # unreachable

    @staticmethod
    def resolve_allowed_root(allowed_root: str | Path, code_prefix: str) -> tuple[Path, Path]:
        root_text = os.fspath(allowed_root)
        _require("\x00" not in root_text, f"{code_prefix}_ROOT_NUL_REFUSED")
        root_path = Path(root_text)
        try:
            root_lstat = root_path.lstat()
        except OSError as exc:
            raise ValueError(f"{code_prefix}_ROOT_UNREADABLE") from exc
        _require(not stat.S_ISLNK(root_lstat.st_mode), f"{code_prefix}_ROOT_SYMLINK_REFUSED")
        _require(stat.S_ISDIR(root_lstat.st_mode), f"{code_prefix}_ROOT_NOT_DIRECTORY")
        return root_path, root_path.resolve(strict=True)

    @staticmethod
    def relative_parent_parts(
        target: Path, root_path: Path, resolved_root: Path, code_prefix: str
    ) -> tuple[str, ...]:
        if not target.is_absolute():
            return target.parent.parts
        target_parent = Path(os.path.normpath(target.parent))
        root_abs = Path(os.path.normpath(os.path.abspath(root_path)))
        root_macos = Path(*_macos_system_root_parts(root_abs))
        target_macos = Path(*_macos_system_root_parts(target_parent))
        for cand_parent, cand_root in (
            (target_parent, root_abs),
            (target_parent, resolved_root),
            (target_macos, resolved_root),
            (target_macos, root_macos),
        ):
            try:
                return cand_parent.relative_to(cand_root).parts
            except ValueError:
                continue
        raise ValueError(f"{code_prefix}_PATH_ESCAPE")

    @classmethod
    def open_under_root(
        cls, target: Path, allowed_root: str | Path, code_prefix: str
    ) -> tuple[int, str, Path]:
        root_path, resolved_root = cls.resolve_allowed_root(allowed_root, code_prefix)
        rel_parts = cls.relative_parent_parts(target, root_path, resolved_root, code_prefix)
        start_fd = os.open(os.fspath(resolved_root), _DIR_OPEN_FLAGS)
        fd = cls.walk_dir_parts(start_fd, rel_parts, code_prefix)
        try:
            resolved_parent = resolved_root.joinpath(*rel_parts).resolve(strict=True)
            in_root = resolved_parent == resolved_root or resolved_root in resolved_parent.parents
            _require(in_root, f"{code_prefix}_PATH_ESCAPE")
        except BaseException:
            os.close(fd)
            raise
        return fd, target.name, resolved_parent / target.name

    @classmethod
    def open_unrestricted(cls, target: Path, code_prefix: str) -> tuple[int, str, Path]:
        raw_parent = (Path.cwd() / target.parent) if not target.is_absolute() else target.parent
        abs_parent = Path(os.path.normpath(raw_parent))
        parts = _macos_system_root_parts(abs_parent)
        try:
            start_fd = os.open(os.sep, _DIR_OPEN_FLAGS)
            fd = cls.walk_dir_parts(start_fd, parts[1:], code_prefix)
        except (OSError, ValueError) as exc:
            cause = exc.__cause__ if isinstance(exc, ValueError) else exc
            is_eperm = isinstance(cause, OSError) and cause.errno in {errno.EPERM, errno.EACCES}
            if sys.platform != "darwin" or not is_eperm:
                raise
            if isinstance(exc, ValueError) and str(exc) != f"{code_prefix}_PARENT_UNREADABLE":
                raise
            fd = cls.sandbox_fallback_darwin(parts, code_prefix)
        try:
            resolved_parent = abs_parent.resolve(strict=True)
        except BaseException:
            os.close(fd)
            raise
        return fd, target.name, resolved_parent / target.name

    @classmethod
    def open_parent_dir(
        cls,
        path: str | Path,
        allowed_root: str | Path | None,
        code_prefix: str,
    ) -> tuple[int, str, Path]:
        raw_text = os.fspath(path)
        _require("\x00" not in raw_text, f"{code_prefix}_NUL_REFUSED")
        target = Path(raw_text)
        _require(target.name not in {"", ".", ".."}, f"{code_prefix}_FILENAME_INVALID")
        _require(".." not in target.parts, f"{code_prefix}_PATH_ESCAPE")
        if allowed_root is not None:
            return cls.open_under_root(target, allowed_root, code_prefix)
        return cls.open_unrestricted(target, code_prefix)


class _NoFollowFileReader:
    """Safe regular-file reads, hashing, and availability checks via dir_fd."""

    @staticmethod
    def _is_single_regular(info: os.stat_result) -> bool:
        return (
            not stat.S_ISLNK(info.st_mode)
            and stat.S_ISREG(info.st_mode)
            and info.st_nlink == 1
        )

    @classmethod
    def probe_availability_in_parent(cls, parent_fd: int, leaf_name: str) -> str:
        try:
            before = os.stat(leaf_name, dir_fd=parent_fd, follow_symlinks=False)
            if not cls._is_single_regular(before):
                return "NOT_OBSERVED"
            source_fd = os.open(
                leaf_name, os.O_RDONLY | os.O_NONBLOCK | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=parent_fd
            )
        except FileNotFoundError:
            return "UNAVAILABLE"
        except OSError:
            return "NOT_OBSERVED"
        try:
            after = os.fstat(source_fd)
            same = cls._is_single_regular(after) and _stat_identity(before) == _stat_identity(after)
            return "AVAILABLE" if same else "NOT_OBSERVED"
        finally:
            os.close(source_fd)

    @staticmethod
    def check_lstat_regular(linfo: os.stat_result, code_prefix: str, nonreg_suffix: str) -> None:
        _require(not stat.S_ISLNK(linfo.st_mode), f"{code_prefix}_SYMLINK_REFUSED")
        _require(stat.S_ISREG(linfo.st_mode), f"{code_prefix}_{nonreg_suffix}")
        _require(linfo.st_nlink == 1, f"{code_prefix}_HARDLINK_REFUSED")

    @staticmethod
    def open_fd_nofollow(
        parent_fd: int,
        leaf_name: str,
        missing_error: str | None,
        code_prefix: str,
    ) -> int:
        try:
            return os.open(leaf_name, _REG_OPEN_FLAGS, dir_fd=parent_fd)
        except OSError as exc:
            if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
                raise ValueError(f"{code_prefix}_SYMLINK_REFUSED") from exc
            if exc.errno == errno.ENOENT and missing_error is not None:
                raise ValueError(missing_error) from exc
            raise

    @staticmethod
    def verify_fstat_matches_lstat(
        fd: int, linfo: os.stat_result, code_prefix: str, nonreg_suffix: str
    ) -> os.stat_result:
        before = os.fstat(fd)
        _require(stat.S_ISREG(before.st_mode), f"{code_prefix}_{nonreg_suffix}")
        _require(before.st_nlink == 1, f"{code_prefix}_HARDLINK_REFUSED")
        _require((before.st_dev, before.st_ino) == (linfo.st_dev, linfo.st_ino), f"{code_prefix}_IDENTITY_CHANGED")
        return before

    @staticmethod
    def read_fd_bounded(fd: int, before: os.stat_result, max_bytes: int, code_prefix: str) -> bytes:
        _require(before.st_size <= max_bytes, f"{code_prefix}_QUOTA_EXCEEDED")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, _STREAM_CHUNK_BYTES)
            if not chunk:
                break
            total += len(chunk)
            _require(total <= max_bytes, f"{code_prefix}_QUOTA_EXCEEDED")
            chunks.append(chunk)
        _require(_stat_identity(os.fstat(fd)) == _stat_identity(before), f"{code_prefix}_MUTATED_DURING_READ")
        return b"".join(chunks)

    @classmethod
    def open_verified_for_read(
        cls,
        path: Path,
        allowed_root: str | Path | None,
        missing_error: str | None,
        code_prefix: str,
    ) -> tuple[int, os.stat_result]:
        parent_fd, leaf_name, _ = _open_parent_dir_nofollow(
            path, allowed_root=allowed_root, code_prefix=code_prefix
        )
        try:
            try:
                linfo = os.lstat(leaf_name, dir_fd=parent_fd)
            except FileNotFoundError as exc:
                if missing_error is not None:
                    raise ValueError(missing_error) from exc
                raise
            cls.check_lstat_regular(linfo, code_prefix, "NOT_REGULAR_FILE")
            fd = cls.open_fd_nofollow(parent_fd, leaf_name, missing_error, code_prefix)
        finally:
            os.close(parent_fd)
        try:
            before = cls.verify_fstat_matches_lstat(fd, linfo, code_prefix, "NOT_REGULAR_FILE")
        except BaseException:
            os.close(fd)
            raise
        return fd, before

    @classmethod
    def stream_sha256(cls, path: Path) -> tuple[str, tuple[int, int, int, int, int]]:
        try:
            linfo = path.lstat()
        except OSError as exc:
            raise ValueError("SOURCE_UNREADABLE") from exc
        cls.check_lstat_regular(linfo, "SOURCE", "UNREADABLE")
        parent_fd, leaf_name, _ = _open_parent_dir_nofollow(path, code_prefix="SOURCE")
        try:
            try:
                fd = cls.open_fd_nofollow(parent_fd, leaf_name, "SOURCE_UNREADABLE", "SOURCE")
            except OSError as exc:
                raise ValueError("SOURCE_UNREADABLE") from exc
        finally:
            os.close(parent_fd)
        try:
            before = cls.verify_fstat_matches_lstat(fd, linfo, "SOURCE", "UNREADABLE")
            hasher = hashlib.sha256()
            while chunk := os.read(fd, _STREAM_CHUNK_BYTES):
                hasher.update(chunk)
            before_id = _stat_identity(before)
            _require(_stat_identity(os.fstat(fd)) == before_id, "SOURCE_MUTATED")
            return hasher.hexdigest(), before_id
        finally:
            os.close(fd)


def _open_parent_dir_nofollow(
    path: Path, *, allowed_root: str | Path | None = None, code_prefix: str = "PATH"
) -> tuple[int, str, Path]:
    return _NoFollowPathOpener.open_parent_dir(path, allowed_root, code_prefix)


def _observe_source_availability_nofollow(path: Path) -> str:
    """Observe whether a trusted source path is readable without hashing its bytes."""
    try:
        parent_fd, leaf_name, _ = _open_parent_dir_nofollow(path, code_prefix="SOURCE")
    except (OSError, ValueError):
        return "NOT_OBSERVED"
    try:
        return _NoFollowFileReader.probe_availability_in_parent(parent_fd, leaf_name)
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
    fd, before = _NoFollowFileReader.open_verified_for_read(
        target, allowed_root, missing_error, code_prefix
    )
    try:
        return _NoFollowFileReader.read_fd_bounded(fd, before, max_bytes, code_prefix)
    finally:
        os.close(fd)


def _stream_source_sha256_nofollow(path: Path) -> tuple[str, tuple[int, int, int, int, int]]:
    return _NoFollowFileReader.stream_sha256(path)


class _ManifestValidator:
    """Validation helpers for SourceManifestEntry and MultiSourceManifest invariants."""

    _REQUIRED_ENTRY_STRINGS = (
        "revision_id",
        "content_id",
        "selection_source",
        "policy_decision_ref",
        "custody_state",
    )

    @staticmethod
    def is_lower_sha256(value: Any) -> bool:
        return isinstance(value, str) and _HEX64_LOWER_RE.fullmatch(value) is not None

    @classmethod
    def validate_entry(cls, entry: SourceManifestEntry) -> None:
        for name in cls._REQUIRED_ENTRY_STRINGS:
            value = getattr(entry, name)
            _require(isinstance(value, str) and bool(value), f"{name} must be a non-empty string")
        _require(not _HEX64_ANY_RE.fullmatch(entry.revision_id), "revision_id must remain distinct from a content digest")
        for name in ("source_sha256", "inventory_digest"):
            _require(cls.is_lower_sha256(getattr(entry, name)), f"{name} must be a lowercase SHA-256 digest")
        _require(isinstance(entry.source_path, Path), "source_path must be a Path")
        idx = entry.selected_stream_index
        valid_idx = isinstance(idx, int) and not isinstance(idx, bool) and idx >= 0
        _require(valid_idx, "selected_stream_index must be a non-negative integer")
        cls._validate_entry_optional_fields(entry)

    @classmethod
    def _validate_entry_optional_fields(cls, entry: SourceManifestEntry) -> None:
        for name in ("inventory_artifact_id", "inventory_payload_digest"):
            value = getattr(entry, name)
            _require(value is None or (isinstance(value, str) and bool(value)), f"{name} must be a non-empty string or None")
        _require(
            (entry.inventory_artifact_id is None) == (entry.inventory_payload_digest is None),
            "inventory artifact id and payload digest must be paired",
        )
        if entry.inventory_payload_digest is not None:
            _require(cls.is_lower_sha256(entry.inventory_payload_digest), "inventory_payload_digest must be a lowercase SHA-256 digest")
        if entry.occurrence_id is not None:
            _validate_occurrence_id(
                entry.occurrence_id, revision_id=entry.revision_id, source_sha256=entry.source_sha256
            )
        state = entry.occurrence_identity_state
        if state is None:
            state = "VERIFIED" if entry.occurrence_id is not None else "NOT_RECORDED_IN_V1_MANIFEST"
            object.__setattr__(entry, "occurrence_identity_state", state)
        _require(state in OCCURRENCE_IDENTITY_STATES, f"invalid occurrence_identity_state: {state!r}")
        _require(
            not (state == "NOT_RECORDED_IN_V1_MANIFEST" and entry.occurrence_id is not None),
            "NOT_RECORDED_IN_V1_MANIFEST requires occurrence_id=None",
        )
        _require(
            not (state == "VERIFIED" and entry.occurrence_id is None),
            OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
        )

    @classmethod
    def validate_manifest(cls, manifest: MultiSourceManifest) -> None:
        _require(manifest.schema_version in _VALID_MANIFEST_SCHEMAS, "manifest schema mismatch")
        entries = manifest.entries
        _require(type(entries) is tuple and bool(entries), "entries must be a non-empty tuple of SourceManifestEntry")
        for entry in entries:
            _require(type(entry) is SourceManifestEntry, "entries must be a non-empty tuple of SourceManifestEntry")
        cls.validate_entry_collection(entries, manifest.schema_version)
        _require(cls.is_lower_sha256(manifest.manifest_digest), "manifest_digest must be a lowercase SHA-256 digest")

    @staticmethod
    def validate_entry_collection(entries: tuple[SourceManifestEntry, ...], schema_version: str) -> None:
        _require(bool(entries), "manifest requires a non-empty snapshot")
        seen_revs: set[str] = set()
        seen_locs: set[str] = set()
        keys: list[tuple[bytes, bytes]] = []
        for entry in entries:
            _require(entry.revision_id not in seen_revs, "duplicate revision_id")
            seen_revs.add(entry.revision_id)
            loc = str(entry.source_path)
            _require(loc not in seen_locs, "duplicate locator")
            seen_locs.add(loc)
            keys.append((entry.revision_id.encode("utf-8"), loc.encode("utf-8")))
        _require(keys == sorted(keys), "manifest entries are not canonically ordered")
        if schema_version == _MULTI_SOURCE_SCHEMA_V1_1:
            _ManifestValidator._validate_v1_1_entries(entries)

    @staticmethod
    def _validate_v1_1_entries(entries: tuple[SourceManifestEntry, ...]) -> None:
        seen_occ: set[str] = set()
        for entry in entries:
            _require(
                entry.occurrence_id is not None and entry.occurrence_identity_state == "VERIFIED",
                OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
            )
            _require(entry.occurrence_id not in seen_occ, "duplicate occurrence_id")
            seen_occ.add(entry.occurrence_id)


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
        _ManifestValidator.validate_entry(self)


@dataclass(frozen=True)
class MultiSourceManifest:
    """Closed, deterministic snapshot of inventory-backed source bindings."""

    entries: tuple[SourceManifestEntry, ...]
    manifest_digest: str
    schema_version: str = MULTI_SOURCE_MANIFEST_V1_SCHEMA

    def __post_init__(self) -> None:
        _ManifestValidator.validate_manifest(self)

    def find_entry(self, locator: str | Path, source_sha256: str) -> SourceManifestEntry | None:
        """Find only an exact locator and byte-digest pair; do not normalize locators."""
        locator_text = str(locator)
        for entry in self.entries:
            if str(entry.source_path) == locator_text and entry.source_sha256 == source_sha256:
                return entry
        return None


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


@dataclass(frozen=True)
class IndexedMultiSourceManifest:
    """Immutable indexed lookup view bound to a cryptographically verified MultiSourceManifest."""

    manifest: MultiSourceManifest
    manifest_digest: str
    entries_by_locator_and_sha256: Mapping[tuple[str, str], tuple[SourceManifestEntry, ...]]
    entries_by_sha256: Mapping[str, tuple[SourceManifestEntry, ...]]

    def __post_init__(self) -> None:
        _require(type(self.manifest) is MultiSourceManifest, "manifest must be MultiSourceManifest", TypeError)
        expected = _expected_manifest_digest(self.manifest)
        _require(
            self.manifest.manifest_digest == expected and self.manifest_digest == expected,
            "manifest digest mismatch",
        )
        _require(
            isinstance(self.entries_by_locator_and_sha256, Mapping),
            "entries_by_locator_and_sha256 must be a Mapping",
            TypeError,
        )
        _require(isinstance(self.entries_by_sha256, Mapping), "entries_by_sha256 must be a Mapping", TypeError)
        expected_loc, expected_sha = _build_manifest_lookup_maps(self.manifest.entries)
        _require(
            dict(self.entries_by_locator_and_sha256) == expected_loc and dict(self.entries_by_sha256) == expected_sha,
            "indexed manifest lookup maps mismatch",
        )
        object.__setattr__(self, "entries_by_locator_and_sha256", MappingProxyType(expected_loc))
        object.__setattr__(self, "entries_by_sha256", MappingProxyType(expected_sha))

    @classmethod
    def from_manifest(cls, manifest: MultiSourceManifest) -> IndexedMultiSourceManifest:
        """Build an immutable indexed wrapper from a verified MultiSourceManifest."""
        _require(type(manifest) is MultiSourceManifest, "manifest must be MultiSourceManifest", TypeError)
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


def _entry_dict(
    entry: SourceManifestEntry, *, schema_version: str = _MULTI_SOURCE_SCHEMA
) -> dict[str, Any]:
    _require(schema_version in _VALID_MANIFEST_SCHEMAS, "manifest schema mismatch")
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
        _require(
            entry.occurrence_id is not None and entry.occurrence_identity_state == "VERIFIED",
            OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
        )
        base["occurrence_id"] = entry.occurrence_id
    return base


def _manifest_body(
    entries: tuple[SourceManifestEntry, ...], *, schema_version: str = _MULTI_SOURCE_SCHEMA
) -> dict[str, Any]:
    _require(schema_version in _VALID_MANIFEST_SCHEMAS, "manifest schema mismatch")
    return {
        "entries": [_entry_dict(entry, schema_version=schema_version) for entry in entries],
        "schema_version": schema_version,
    }


def _canonical_manifest_bytes(document: dict[str, Any]) -> bytes:
    return json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


class _ManifestBuilder:
    """Build verified SourceManifestEntry snapshots from Gate-0 SourceBinding values."""

    @staticmethod
    def validate_bindings(bindings: Any, schema_version: str) -> tuple[SourceBinding, ...]:
        _require(schema_version in _VALID_MANIFEST_SCHEMAS, "manifest schema mismatch")
        values = tuple(bindings)
        _require(bool(values), "manifest requires a non-empty snapshot")
        seen_revs: set[str] = set()
        seen_locs: set[str] = set()
        for binding in values:
            _require(type(binding) is SourceBinding, "manifest accepts SourceBinding values only", TypeError)
            rev_id = binding.revision_ref.revision_id
            _require(rev_id not in seen_revs, "duplicate revision_id")
            seen_revs.add(rev_id)
            loc = binding.revision_ref.locator
            _require(loc not in seen_locs, "duplicate locator")
            seen_locs.add(loc)
        return values

    @staticmethod
    def single_binding_record(binding: SourceBinding, inventory_payload: InventoryPayload) -> dict[str, Any]:
        records = _OccurrenceRecovery.matching_source_payloads(
            inventory_payload.source_records,
            binding.revision_ref.revision_id,
            binding.revision_ref.locator,
        )
        _require(len(records) == 1, "binding must resolve to exactly one inventory record")
        record = records[0]
        custody = record.get("custody", {})
        custody_state = custody.get("state") if isinstance(custody, dict) else None
        _require(
            record.get("content_id") == binding.revision_ref.content_id
            and record.get("content_digest") == binding.source_sha256
            and custody_state == binding.custody_state
            and binding.revision_ref in inventory_payload.revision_refs,
            "binding fields disagree with inventory provenance",
        )
        return record

    @staticmethod
    def resolve_v1_1_occurrence(
        binding: SourceBinding,
        record: dict[str, Any],
        inventory_payload: InventoryPayload,
    ) -> str:
        occ_id = _validate_occurrence_id(
            record.get("occurrence_id"),
            revision_id=binding.revision_ref.revision_id,
            source_sha256=binding.source_sha256,
        )
        auth_id = record.get("discovery_authorization_id")
        matching_auth = _OccurrenceRecovery.matching_discovery_payloads(
            inventory_payload.discovery_records, auth_id
        )
        if matching_auth:
            auth = matching_auth[0]
            _require(
                occ_id in auth.get("occurrence_scope", ())
                and str(binding.source_path) in auth.get("locator_scope", ())
                and auth.get("policy_decision_id") == binding.policy_decision_ref,
                "discovery authorization scope disagrees with occurrence_id",
            )
        return occ_id

    @classmethod
    def entry_from_binding(
        cls,
        binding: SourceBinding,
        schema_version: str,
        allow_legacy_unsorted_digest: bool,
    ) -> SourceManifestEntry:
        _require(str(binding.source_path) == binding.revision_ref.locator, "source path and inventory locator disagree")
        inventory_payload = binding.inventory
        _require(type(inventory_payload) is InventoryPayload, "binding inventory has an invalid type")
        _require(
            inventory_payload.policy_decision.policy_decision_id == binding.policy_decision_ref,
            "policy decision reference disagrees with inventory",
        )
        verify_inventory_payload_digest(
            inventory_payload, allow_legacy_unsorted_digest=allow_legacy_unsorted_digest
        )
        record = cls.single_binding_record(binding, inventory_payload)
        envelope = binding.inventory_envelope
        if envelope is not None:
            envelope_payload = {
                "records": list(inventory_payload.source_records),
                "revision_ids": [binding.revision_ref.revision_id],
            }
            _require(
                envelope.policy_decision_id == binding.policy_decision_ref and envelope.binds(envelope_payload),
                "inventory artifact does not bind the source inventory",
            )

        occ_id: str | None = None
        occ_state = "NOT_RECORDED_IN_V1_MANIFEST"
        if schema_version == _MULTI_SOURCE_SCHEMA_V1_1:
            occ_id = cls.resolve_v1_1_occurrence(binding, record, inventory_payload)
            occ_state = "VERIFIED"

        return SourceManifestEntry(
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
            occurrence_id=occ_id,
            occurrence_identity_state=occ_state,
        )


def build_multi_source_manifest(
    bindings: Any,
    *,
    schema_version: str = _MULTI_SOURCE_SCHEMA,
    allow_legacy_unsorted_digest: bool = False,
) -> MultiSourceManifest:
    """Build a snapshot from exact Gate-0 SourceBinding values without source I/O."""
    values = _ManifestBuilder.validate_bindings(bindings, schema_version)
    entries = [
        _ManifestBuilder.entry_from_binding(binding, schema_version, allow_legacy_unsorted_digest)
        for binding in values
    ]
    if schema_version == _MULTI_SOURCE_SCHEMA_V1_1:
        seen_occ: set[str | None] = set()
        for entry in entries:
            _require(entry.occurrence_id not in seen_occ, "duplicate occurrence_id")
            seen_occ.add(entry.occurrence_id)
    ordered = tuple(
        sorted(entries, key=lambda entry: (entry.revision_id.encode("utf-8"), str(entry.source_path).encode("utf-8")))
    )
    digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body(ordered, schema_version=schema_version))).hexdigest()
    return MultiSourceManifest(ordered, digest, schema_version=schema_version)


class _ManifestIO:
    """Safe atomic persistence and strict canonical JSON loading for MultiSourceManifest."""

    @staticmethod
    def ensure_target_distinct_from_sources(
        target: Path, entries: tuple[SourceManifestEntry, ...]
    ) -> None:
        for entry in entries:
            _require(str(target) != str(entry.source_path), "manifest destination overlaps a source locator")
            try:
                _require(not target.samefile(entry.source_path), "manifest destination aliases a source file")
            except FileNotFoundError:
                pass
            except OSError as exc:
                raise ValueError("cannot verify manifest destination is separate from source files") from exc

    @staticmethod
    def ensure_opened_target_distinct(
        parent_fd: int,
        leaf_name: str,
        resolved_target: Path,
        entries: tuple[SourceManifestEntry, ...],
    ) -> None:
        try:
            dst_stat = os.lstat(leaf_name, dir_fd=parent_fd)
        except FileNotFoundError:
            dst_stat = None
        for entry in entries:
            _require(str(resolved_target) != str(entry.source_path), "manifest destination overlaps a source locator")
            try:
                src_stat = entry.source_path.lstat()
            except FileNotFoundError:
                continue
            except OSError as exc:
                raise ValueError("cannot verify manifest destination is separate from source files") from exc
            if dst_stat is not None:
                _require(
                    (dst_stat.st_dev, dst_stat.st_ino) != (src_stat.st_dev, src_stat.st_ino),
                    "manifest destination aliases a source file",
                )

    @staticmethod
    def ensure_existing_target_regular(parent_fd: int, leaf_name: str) -> None:
        try:
            existing_info = os.lstat(leaf_name, dir_fd=parent_fd)
        except FileNotFoundError:
            return
        _NoFollowFileReader.check_lstat_regular(existing_info, "MANIFEST_OUTPUT", "NOT_REGULAR_FILE")

    @staticmethod
    def write_atomic(parent_fd: int, leaf_name: str, raw: bytes) -> None:
        tmp_name = ""
        for _ in range(10):
            candidate = f".manifest-{secrets.token_hex(12)}.tmp"
            try:
                fd = os.open(
                    candidate,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC,
                    0o600,
                    dir_fd=parent_fd,
                )
                tmp_name = candidate
                break
            except FileExistsError:
                continue
        _require(bool(tmp_name), "MANIFEST_OUTPUT_TEMP_EXHAUSTED", FileExistsError)
        try:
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

    @staticmethod
    def parse_strict_json(raw: bytes, error_message: str) -> Any:
        try:
            return json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=_reject_non_finite_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise ValueError(error_message) from exc

    @staticmethod
    def parse_entry(
        item: Any, schema_version: str, expected_fields: tuple[str, ...]
    ) -> SourceManifestEntry:
        _require(isinstance(item, dict) and set(item) == set(expected_fields), "manifest entry fields mismatch")
        _require(isinstance(item["source_path"], str), "source_path must be a string")
        extra = (
            {"occurrence_id": None, "occurrence_identity_state": "NOT_RECORDED_IN_V1_MANIFEST"}
            if schema_version == _MULTI_SOURCE_SCHEMA
            else {"occurrence_identity_state": "VERIFIED"}
        )
        try:
            return SourceManifestEntry(**{**item, "source_path": Path(item["source_path"]), **extra})
        except (TypeError, ValueError) as exc:
            raise ValueError("invalid manifest entry") from exc


def save_multi_source_manifest(
    manifest: MultiSourceManifest,
    destination: str | Path,
    *,
    authorized_output_root: str | Path | None = None,
    allowed_root: str | Path | None = None,
) -> None:
    """Persist canonical JSON atomically with no-follow, hardlink, and optional root containment guards."""
    _require(isinstance(manifest, MultiSourceManifest), "manifest must be MultiSourceManifest", TypeError)
    if authorized_output_root is not None and allowed_root is not None:
        _require(
            Path(authorized_output_root).resolve() == Path(allowed_root).resolve(),
            "MANIFEST_OUTPUT_ROOT_MISMATCH",
        )
    containment_root = authorized_output_root if authorized_output_root is not None else allowed_root
    target = Path(os.fspath(destination))
    _ManifestIO.ensure_target_distinct_from_sources(target, manifest.entries)

    body = _manifest_body(manifest.entries, schema_version=manifest.schema_version)
    expected = hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest()
    _require(manifest.manifest_digest == expected, "manifest digest mismatch")
    raw = _canonical_manifest_bytes(dict(body, manifest_digest=manifest.manifest_digest))

    parent_fd, leaf_name, resolved_target = _open_parent_dir_nofollow(
        target, allowed_root=containment_root, code_prefix="MANIFEST_OUTPUT"
    )
    try:
        _ManifestIO.ensure_opened_target_distinct(parent_fd, leaf_name, resolved_target, manifest.entries)
        _ManifestIO.ensure_existing_target_regular(parent_fd, leaf_name)
        _ManifestIO.write_atomic(parent_fd, leaf_name, raw)
    finally:
        os.close(parent_fd)


def load_multi_source_manifest(
    source: str | Path, *, allowed_root: str | Path | None = None
) -> MultiSourceManifest:
    """Load and verify canonical manifest JSON without opening any listed source."""
    raw = _read_regular_file_bytes(source, allowed_root=allowed_root, code_prefix="MANIFEST")
    document = _ManifestIO.parse_strict_json(raw, "invalid manifest JSON")
    _require(
        isinstance(document, dict) and set(document) == {"schema_version", "entries", "manifest_digest"},
        "manifest fields mismatch",
    )
    schema_version = document["schema_version"]
    _require(
        schema_version in _VALID_MANIFEST_SCHEMAS and isinstance(document["entries"], list),
        "manifest schema mismatch",
    )
    expected_fields = _ENTRY_FIELDS if schema_version == _MULTI_SOURCE_SCHEMA else _ENTRY_FIELDS_V1_1
    entry_tuple = tuple(
        _ManifestIO.parse_entry(item, schema_version, expected_fields)
        for item in document["entries"]
    )
    _ManifestValidator.validate_entry_collection(entry_tuple, schema_version)
    body = _manifest_body(entry_tuple, schema_version=schema_version)
    expected = hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest()
    _require(isinstance(document["manifest_digest"], str) and document["manifest_digest"] == expected, "manifest digest mismatch")
    _require(raw == _canonical_manifest_bytes(dict(body, manifest_digest=expected)), "manifest JSON is not canonical")
    return MultiSourceManifest(entry_tuple, expected, schema_version=schema_version)


def _verify_inventory_records_and_digest(
    source_records: Sequence[Any],
    discovery_records: Sequence[Any],
    policy_decision_id: str,
    expected_inventory_digest: str,
    *,
    allow_legacy_unsorted_digest: bool = False,
) -> bool:
    digest_input = InventoryDigestInput(
        source_records=source_records,
        discovery_records=discovery_records,
        policy_decision_id=policy_decision_id,
        inventory_digest=expected_inventory_digest,
    )
    return verify_inventory_digest_input(
        digest_input,
        allow_legacy_unsorted_digest=allow_legacy_unsorted_digest,
    )


class _OccurrenceRecovery:
    """Cryptographic v1 occurrence_id recovery from InventoryPayload and source_manifest.json."""

    @staticmethod
    def matching_source_payloads(
        records: Sequence[Any], revision_id: str, locator: str
    ) -> list[dict[str, Any]]:
        matched: list[dict[str, Any]] = []
        for row in records:
            payload = row.get("payload") if isinstance(row, dict) else None
            if isinstance(payload, dict) and payload.get("revision_id") == revision_id and payload.get("locator") == locator:
                matched.append(payload)
        return matched

    @staticmethod
    def matching_discovery_payloads(
        discovery_records: Sequence[Any], auth_id: Any
    ) -> list[dict[str, Any]]:
        matched: list[dict[str, Any]] = []
        for row in discovery_records:
            payload = row.get("payload") if isinstance(row, dict) else None
            if isinstance(payload, dict) and payload.get("discovery_authorization_id") == auth_id:
                matched.append(payload)
        return matched

    @classmethod
    def extract_verified_occurrence_id(
        cls,
        entry: SourceManifestEntry,
        source_records: Sequence[Any],
        discovery_records: Sequence[Any],
    ) -> str:
        matches = cls.matching_source_payloads(source_records, entry.revision_id, str(entry.source_path))
        _require(len(matches) == 1, OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        rec = matches[0]
        custody = rec.get("custody")
        custody_state = custody.get("state") if isinstance(custody, dict) else None
        actual = (rec.get("content_id"), rec.get("content_digest"), custody_state)
        _require(actual == (entry.content_id, entry.source_sha256, entry.custody_state), OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        try:
            occ_id = _validate_occurrence_id(
                rec.get("occurrence_id"), revision_id=entry.revision_id, source_sha256=entry.source_sha256
            )
        except ValueError as exc:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
        if discovery_records:
            matching_auth = cls.matching_discovery_payloads(discovery_records, rec.get("discovery_authorization_id"))
            _require(len(matching_auth) == 1, OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
            auth = matching_auth[0]
            _require(
                occ_id in auth.get("occurrence_scope", ())
                and str(entry.source_path) in auth.get("locator_scope", ())
                and auth.get("policy_decision_id") == entry.policy_decision_ref,
                OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
            )
        return occ_id

    @staticmethod
    def verify_payload_envelope(entry: SourceManifestEntry, payload: InventoryPayload) -> None:
        if entry.inventory_payload_digest is None:
            return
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
        _require(
            entry.inventory_payload_digest in {cand_single, cand_all},
            OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
        )

    @staticmethod
    def load_and_verify_source_manifest(
        sm_path: Path, entry: SourceManifestEntry, allowed_root: str | Path | None
    ) -> dict[str, Any]:
        try:
            raw = _read_regular_file_bytes(sm_path, allowed_root=allowed_root, code_prefix="SOURCE_MANIFEST")
            doc = _ManifestIO.parse_strict_json(raw, OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        except (OSError, ValueError) as exc:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
        _require(isinstance(doc, dict) and set(doc) == {"records", "revision_ids"}, OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        records, rev_ids = doc["records"], doc["revision_ids"]
        _require(
            isinstance(records, list) and isinstance(rev_ids, list) and entry.revision_id in rev_ids,
            OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
        )
        for row in records:
            _require(isinstance(row, dict), OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
            _require(
                row.get("record_type") == "occurrence_revision" and row.get("record_schema_version") == "gate0.v1",
                OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
            )
            try:
                expected_digest = record_digest(row)
            except (TypeError, ValueError) as exc:
                raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
            _require(row.get("record_digest") == expected_digest, OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        return doc

    @staticmethod
    def verify_source_manifest_payload_binding(entry: SourceManifestEntry, doc: dict[str, Any]) -> bool:
        if entry.inventory_payload_digest is None:
            return False
        actual_digest = digest_bytes(canonical_bytes(doc))
        _require(actual_digest == entry.inventory_payload_digest, OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        if entry.inventory_artifact_id is not None:
            expected_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": actual_digest})
            _require(expected_id == entry.inventory_artifact_id, OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        return True

    @staticmethod
    def read_discovery_records(
        sm_path: Path, allowed_root: str | Path | None
    ) -> tuple[bool, list[dict[str, Any]]]:
        auth_path = sm_path.parent / "discovery_authorizations.jsonl"
        try:
            auth_raw = _read_regular_file_bytes(
                auth_path, allowed_root=allowed_root, code_prefix="DISCOVERY_AUTH"
            )
            lines = auth_raw.decode("utf-8").splitlines()
        except FileNotFoundError:
            return False, []
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
        records: list[dict[str, Any]] = []
        for line in lines:
            if not line.strip():
                continue
            auth_row = _ManifestIO.parse_strict_json(
                line.encode("utf-8"), OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST
            )
            _require(isinstance(auth_row, dict), OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
            records.append(auth_row)
        return True, records

    @classmethod
    def entry_matches_source_manifest(
        cls,
        entry: SourceManifestEntry,
        source_manifest_path: str | Path,
        allowed_root: str | Path | None,
    ) -> bool:
        try:
            raw = _read_regular_file_bytes(
                source_manifest_path, allowed_root=allowed_root, code_prefix="SOURCE_MANIFEST"
            )
            doc = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=_reject_non_finite_constant,
            )
        except ValueError as exc:
            msg = str(exc)
            if msg.startswith(("SOURCE_MANIFEST_", "MANIFEST_")) and any(
                token in msg for token in _SECURITY_READ_ERROR_TOKENS
            ):
                raise
            return False
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return False
        if not isinstance(doc, dict) or not isinstance(doc.get("records"), list):
            return False
        return bool(cls.matching_source_payloads(doc["records"], entry.revision_id, str(entry.source_path)))

    @classmethod
    def resolve_entry(
        cls,
        entry: SourceManifestEntry,
        inventory_payloads: Sequence[InventoryPayload],
        source_manifest_paths: Sequence[str | Path],
        allowed_root: str | Path | None,
    ) -> str:
        if entry.occurrence_id is not None and entry.occurrence_identity_state == "VERIFIED":
            return entry.occurrence_id
        candidates = [
            recover_occurrence_id_from_inventory_payload(entry, payload)
            for payload in inventory_payloads
            if type(payload) is InventoryPayload and _entry_matches_inventory_payload(entry, payload)
        ]
        for sm_path in source_manifest_paths:
            if cls.entry_matches_source_manifest(entry, sm_path, allowed_root):
                candidates.append(
                    recover_occurrence_id_from_source_manifest(entry, sm_path, allowed_root=allowed_root)
                )
        unique_candidates = set(candidates)
        _require(len(unique_candidates) == 1, OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        return next(iter(unique_candidates))


def recover_occurrence_id_from_inventory_payload(
    entry: SourceManifestEntry, payload: InventoryPayload
) -> str:
    """Cryptographically recover occurrence_id for a manifest entry from a Gate-0 InventoryPayload."""
    _require(
        isinstance(entry, SourceManifestEntry) and type(payload) is InventoryPayload,
        OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
    )
    _require(
        payload.policy_decision.policy_decision_id == entry.policy_decision_ref,
        OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
    )
    _require(payload.inventory_digest == entry.inventory_digest, OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    _require(
        _verify_inventory_records_and_digest(
            payload.source_records,
            payload.discovery_records,
            entry.policy_decision_ref,
            entry.inventory_digest,
            allow_legacy_unsorted_digest=True,
        ),
        OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
    )
    _OccurrenceRecovery.verify_payload_envelope(entry, payload)
    return _OccurrenceRecovery.extract_verified_occurrence_id(
        entry, payload.source_records, payload.discovery_records
    )


def recover_occurrence_id_from_source_manifest(
    entry: SourceManifestEntry,
    source_manifest_path: str | Path,
    *,
    allowed_root: str | Path | None = None,
) -> str:
    """Cryptographically recover occurrence_id for a manifest entry from Gate-0 source_manifest.json."""
    _require(isinstance(entry, SourceManifestEntry), OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    sm_path = Path(os.fspath(source_manifest_path))
    doc = _OccurrenceRecovery.load_and_verify_source_manifest(sm_path, entry, allowed_root)
    has_payload_binding = _OccurrenceRecovery.verify_source_manifest_payload_binding(entry, doc)
    auth_exists, discovery_records = _OccurrenceRecovery.read_discovery_records(sm_path, allowed_root)
    if auth_exists:
        _require(
            _verify_inventory_records_and_digest(
                doc["records"],
                discovery_records,
                entry.policy_decision_ref,
                entry.inventory_digest,
                allow_legacy_unsorted_digest=True,
            ),
            OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
        )
    _require(has_payload_binding or auth_exists, OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return _OccurrenceRecovery.extract_verified_occurrence_id(
        entry, doc["records"], discovery_records
    )


def _entry_matches_inventory_payload(entry: SourceManifestEntry, payload: InventoryPayload) -> bool:
    if payload.inventory_digest != entry.inventory_digest:
        return False
    return bool(_OccurrenceRecovery.matching_source_payloads(payload.source_records, entry.revision_id, str(entry.source_path)))


def resolve_manifest_occurrence_ids(
    manifest: MultiSourceManifest,
    *,
    inventory_payloads: Sequence[InventoryPayload] = (),
    source_manifest_paths: Sequence[str | Path] = (),
    allowed_root: str | Path | None = None,
) -> dict[tuple[str, str], str]:
    """Resolve and verify unique occurrence_id for every entry in ``manifest``."""
    _require(isinstance(manifest, MultiSourceManifest), "manifest must be MultiSourceManifest", TypeError)
    resolved = {
        (entry.revision_id, str(entry.source_path)): _OccurrenceRecovery.resolve_entry(
            entry, inventory_payloads, source_manifest_paths, allowed_root
        )
        for entry in manifest.entries
    }
    _require(len(set(resolved.values())) == len(resolved), OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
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


class _InventoryRunner:
    """Validation and binding helpers for single-source Gate-0 inventory."""

    @staticmethod
    def resolve_revision_id(revision_id: str | None, policy: PolicyDecision) -> str:
        if revision_id is None:
            _require(len(policy.revision_scope) == 1, "REVISION_ID_REQUIRED_FOR_MULTI_SCOPE_POLICY")
            revision_id = policy.revision_scope[0]
        _require(
            not _HEX64_ANY_RE.fullmatch(str(revision_id)),
            "revision identifier must remain a logical revision, not a content digest",
        )
        _require(revision_id in policy.revision_scope, "REVISION_OUTSIDE_POLICY_SCOPE")
        return revision_id

    @staticmethod
    def validate_run_dir(run_path: Path) -> None:
        if not (run_path.exists() or run_path.is_symlink()):
            return
        try:
            rinfo = run_path.lstat()
        except OSError as exc:
            raise ValueError("RUN_DIR_UNREADABLE") from exc
        _require(not stat.S_ISLNK(rinfo.st_mode) and stat.S_ISDIR(rinfo.st_mode), "RUN_DIR_SYMLINK_REFUSED")

    @staticmethod
    def finalize_binding(
        path: Path,
        policy: PolicyDecision,
        payload: InventoryPayload,
        pre_state: tuple[str, tuple[int, int, int, int, int], str],
    ) -> SourceBinding:
        source_sha256, pre_identity, now = pre_state
        verify_inventory_payload_digest(payload, allow_legacy_unsorted_digest=False)
        post_sha256, post_identity = _stream_source_sha256_nofollow(path)
        _require(post_sha256 == source_sha256 and post_identity == pre_identity, "SOURCE_MUTATED_DURING_INVENTORY")
        records = payload.source_records
        _require(
            bool(records) and records[0].get("payload", {}).get("content_digest") == source_sha256,
            "INVENTORY_DIGEST_MISMATCH",
        )
        revision_ref = payload.revision_refs[0]
        envelope = ArtifactEnvelope.create(
            "source_manifest.json",
            {"records": list(records), "revision_ids": [revision_ref.revision_id]},
            producer_attempt_id=opaque_id("attempt", {"source": source_sha256, "revision": revision_ref.revision_id}),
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

    Callers must explicitly pass a non-empty ``expected_egress_manifest_digest``;
    omitted or mismatched digests and hostile policy boundaries fail closed with
    ``PolicyDenied`` before any source bytes are read.

    Open Gate-0 freeze dependency (Finding OT-2026-014): ``src/gate0/inventory.py``,
    ``src/gate0/stages/inventory.py``, and ``src/gate0/execution.py`` remain
    frozen under ``EXPECTED_GATE0_TREE_HASH``.  Direct Gate-0 callers are not
    protected by this ``vip_fvs`` wrapper.
    """
    pinned_egress = precheck_discovery_policy_boundary(policy, expected_egress_manifest_digest)
    now = resolve_policy_use_time(now)
    path = Path(source_path)
    revision_id = _InventoryRunner.resolve_revision_id(revision_id, policy)
    validate_inventory_authorization(
        (revision_id,),
        policy,
        now=now,
        expected_egress_manifest_digest=pinned_egress,
        provider_model_boundary=EXPECTED_PROVIDER_MODEL_BOUNDARY,
        retention_class=EXPECTED_RETENTION_CLASS,
    )
    source_sha256, pre_identity = _stream_source_sha256_nofollow(path)
    run_path = Path(run_dir)
    _InventoryRunner.validate_run_dir(run_path)
    content_id = content_id or opaque_id("content", {"path": str(path), "digest": source_sha256})
    occurrence_id = occurrence_id or opaque_id("occurrence", {"revision": revision_id, "path": str(path)})
    occurrence = SourceOccurrence(occurrence_id, revision_id, content_id, path)
    precheck_discovery_policy_boundary(policy, pinned_egress)
    payload = inventory(
        occurrences=(occurrence,),
        probe_by_revision={revision_id: _synthetic_probe()},
        authorization=policy,
        output_root=run_path,
        selected_stream_index=selected_stream_index,
        now=now,
        expected_egress_manifest_digest=pinned_egress,
    ).payload
    return _InventoryRunner.finalize_binding(path, policy, payload, (source_sha256, pre_identity, now))
