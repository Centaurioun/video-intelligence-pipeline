"""Fail-closed verification of closed protected-release file sets.

This module only inspects already-present bytes.  It never writes, imports, or
loads an artifact.
"""
from __future__ import annotations

import hashlib
import ctypes
import errno
import tempfile
import hmac
import json
import os
import stat
import unicodedata
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from typing import Mapping, Sequence

from .model_release_manifest import (
    compute_release_file_set_digest,
    compute_role_assignment_digest,
    compute_source_file_set_digest,
    compute_weight_set_manifest_digest,
    compute_full_release_manifest_digest,
)
from .model_space import SemanticSpace, semantic_space_id

class ReleaseVerificationError(ValueError):
    """Refusal with machine-readable stage/reason evidence."""

    def __init__(self, stage: str, reason: str):
        self.stage, self.reason = stage, reason
        super().__init__(f"{stage}:{reason}")


@dataclass(frozen=True)
class FileRecord:
    relative_path: str
    role: str
    byte_size: int
    sha256: str


@dataclass(frozen=True)
class VerifiedFile:
    path: str
    role: str
    byte_size: int
    sha256: str
    device: int
    inode: int
    link_count: int


@dataclass(frozen=True)
class VerifiedFileSet:
    root: str
    root_device: int
    root_inode: int
    files: tuple[VerifiedFile, ...]
    scan_complete: bool
    unicode_data_version: str
    refusal_stage: str | None = None
    refusal_reason: str | None = None
    _attestation: str = ""


@dataclass(frozen=True)
class PublishedSyntheticRelease:
    published_path: Path
    verified: VerifiedFileSet
    full_release_manifest_digest: str
    source_file_set_digest: str
    release_file_set_digest: str
    status: str = "PUBLISHED_NOT_ADMITTED"


@dataclass(frozen=True)
class VerifiedTransform:
    sha256: str
    source_digest: str
    release_digest: str
    dispositions: Mapping[str, str]
    authority_digest: str


@dataclass(frozen=True)
class VerifiedTransformationAuthority:
    authority_ref: str
    authority_sha256: str
    expected: Mapping[str, object]
    _attestation: str = ""


def _publish_directory_noreplace_at(parent_fd: int, stage_name: str, generation: str) -> bool:
    """Atomically rename a verified directory to a fresh name without replacement."""
    if os.uname().sysname != "Darwin":
        _refuse("PUBLISH", "ATOMIC_NOREPLACE_UNSUPPORTED")
    primitive = getattr(ctypes.CDLL(None, use_errno=True), "renameatx_np", None)
    if primitive is None:
        _refuse("PUBLISH", "ATOMIC_NOREPLACE_UNSUPPORTED")
    primitive.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    primitive.restype = ctypes.c_int
    if primitive(parent_fd, os.fsencode(stage_name), parent_fd, os.fsencode(generation), 0x00000004) == 0:
        return True
    error = ctypes.get_errno()
    if error == errno.EEXIST:
        return False
    _refuse("PUBLISH", f"ATOMIC_NOREPLACE_FAILED:{error}")


def _path_for_directory_fd(fd: int) -> Path:
    if os.uname().sysname != "Darwin":
        _refuse("PUBLISH", "PINNED_DIRECTORY_PATH_UNSUPPORTED")
    raw = __import__("fcntl").fcntl(fd, 50, b"\0" * 1024)
    value = raw.split(b"\0", 1)[0]
    if not value:
        _refuse("PUBLISH", "PINNED_DIRECTORY_PATH_UNAVAILABLE")
    return Path(os.fsdecode(value))


def _verify_release_set_at(root_fd: int, label: Path, records: Sequence[FileRecord], *, unicode_data_version: str) -> VerifiedFileSet:
    return inspect_closed_file_set(label, records, unicode_data_version=unicode_data_version, _pinned_root_fd=root_fd)


def _write_stage_file(root_fd: int, relative: str, content: bytes) -> None:
    parts = relative.split("/")
    current = os.dup(root_fd)
    try:
        for component in parts[:-1]:
            try:
                os.mkdir(component, 0o700, dir_fd=current)
            except FileExistsError:
                pass
            child = os.open(component, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=current)
            os.close(current)
            current = child
        fd = os.open(parts[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600, dir_fd=current)
        try:
            view = memoryview(content)
            while view:
                count = os.write(fd, view)
                if count <= 0:
                    _refuse("STAGE", "SHORT_WRITE")
                view = view[count:]
        finally:
            os.close(fd)
    finally:
        os.close(current)


def _remove_stage_at(parent_fd: int, name: str) -> None:
    fd = os.open(name, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
    try:
        for child in os.listdir(fd):
            st = os.stat(child, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISDIR(st.st_mode):
                _remove_stage_at(fd, child)
            else:
                os.unlink(child, dir_fd=fd)
    finally:
        os.close(fd)
    os.rmdir(name, dir_fd=parent_fd)


def stage_and_publish_synthetic_release(
    source_root: Path, records: Sequence[FileRecord], destination_root: Path, generation: str,
    *, unicode_data_version: str, release_manifest: Mapping[str, object],
) -> PublishedSyntheticRelease:
    """Privately stage, fully verify, close writes, then atomically publish a local synthetic release."""
    if not isinstance(generation, str) or not generation or "\x00" in generation or generation in {".", ".."} or "/" in generation or "\\" in generation:
        _refuse("PUBLISH", "INVALID_GENERATION")
    if not isinstance(release_manifest, Mapping):
        _refuse("MANIFEST", "VERIFIED_RELEASE_MANIFEST_REQUIRED")
    manifest_digest = compute_full_release_manifest_digest(release_manifest)
    if release_manifest.get("full_release_manifest_digest") != manifest_digest:
        _refuse("MANIFEST", "FULL_RELEASE_MANIFEST_DIGEST_MISMATCH")
    source_records = release_manifest.get("source_file_set")
    release_records = release_manifest.get("release_file_set")
    if not isinstance(source_records, Sequence) or not isinstance(release_records, Sequence):
        _refuse("MANIFEST", "MANIFEST_FILE_SET_INVALID")
    source_digest = compute_source_file_set_digest(source_records)
    release_digest = compute_release_file_set_digest(release_records)
    if source_digest != release_manifest.get("source_file_set_digest") or release_digest != release_manifest.get("release_file_set_digest"):
        _refuse("MANIFEST", "FILE_SET_DIGEST_MISMATCH")
    if _records(source_records) != _records(release_records) or _records(records) != _records(release_records):
        _refuse("TRANSFORM", "SYNTHETIC_PUBLICATION_REQUIRES_IDENTICAL_SOURCE_RELEASE_SET")
    source = verify_source_set(source_root, source_records, unicode_data_version=unicode_data_version)
    destination = Path(os.path.abspath(os.fspath(destination_root)))
    parent_fd, _parent_stat, _parent_name = _open_root(destination)
    stage_name = f".release-stage-{next(tempfile._get_candidate_names())}"
    stage_fd = -1
    stage_created = False
    committed = False
    try:
        os.mkdir(stage_name, 0o700, dir_fd=parent_fd)
        stage_created = True
        stage_fd = os.open(stage_name, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
        for item in source.files:
            # Read through no-follow descriptors tied to a fresh closed-tree scan.
            latest = verify_source_set(source_root, records, unicode_data_version=unicode_data_version)
            if latest.files != source.files or (latest.root_device, latest.root_inode) != (source.root_device, source.root_inode):
                _refuse("SOURCE", "SOURCE_CHANGED_DURING_STAGE")
            source_fd, _root_stat, _root_name = _open_root(Path(source.root))
            try:
                observed, directories, files = _walk_names(source_fd)
                if observed != {record.relative_path for record in records}:
                    _refuse("SOURCE", "SOURCE_CHANGED_BEFORE_COPY")
                content, opened, _after = _read_leaf(source_fd, item.path, directories, files)
                if len(content) != item.byte_size or hashlib.sha256(content).hexdigest() != item.sha256 or (opened.st_dev, opened.st_ino, opened.st_nlink) != (item.device, item.inode, item.link_count):
                    _refuse("SOURCE", "SOURCE_CHANGED_BEFORE_COPY")
            finally:
                os.close(source_fd)
            _write_stage_file(stage_fd, item.path, content)
        source_after = verify_source_set(source_root, records, unicode_data_version=unicode_data_version)
        if source_after.files != source.files or (source_after.root_device, source_after.root_inode) != (source.root_device, source.root_inode):
            _refuse("SOURCE", "SOURCE_CHANGED_DURING_STAGE")
        staged_label = _path_for_directory_fd(parent_fd) / stage_name
        staged = _verify_release_set_at(stage_fd, staged_label, records, unicode_data_version=unicode_data_version)
        if not staged.scan_complete:
            _refuse("STAGE", "STAGED_SET_INCOMPLETE")
        # All deterministic evidence is finalized before the transaction closes writes.
        verified_records = [{"relative_path": item.path, "role": item.role, "byte_size": item.byte_size, "sha256": item.sha256} for item in staged.files]
        if compute_release_file_set_digest(verified_records) != release_digest:
            _refuse("STAGE", "STAGED_RELEASE_DIGEST_MISMATCH")
        if not _publish_directory_noreplace_at(parent_fd, stage_name, generation):
            _refuse("PUBLISH", "GENERATION_ALREADY_EXISTS")
        committed = True
        # Post-commit checks are diagnostic only and may never withdraw the committed name.
        try:
            published_fd = os.open(generation, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
            try:
                post = _verify_release_set_at(published_fd, _path_for_directory_fd(parent_fd) / generation, records, unicode_data_version=unicode_data_version)
            finally:
                os.close(published_fd)
            if (post.root_device, post.root_inode) != (staged.root_device, staged.root_inode):
                _refuse("DIAGNOSTIC", "PUBLISHED_OBJECT_IDENTITY_MISMATCH")
        except Exception as exc:
            reason = exc.reason if isinstance(exc, ReleaseVerificationError) else "PUBLISHED_RECHECK_FAILED"
            raise ReleaseVerificationError("PUBLISHED_DIAGNOSTIC_FAILURE", reason) from exc
        return PublishedSyntheticRelease(_path_for_directory_fd(parent_fd) / generation, post, manifest_digest, source_digest, release_digest)
    except BaseException:
        if not committed and stage_created:
            try:
                _remove_stage_at(parent_fd, stage_name)
            except FileNotFoundError:
                pass
            except OSError:
                pass
        raise
    finally:
        if stage_fd >= 0:
            os.close(stage_fd)
        os.close(parent_fd)


_SEAL_KEY = os.urandom(32)
_OPEN_SUPPORTS_DIR_FD = hasattr(os, "supports_dir_fd") and os.open in os.supports_dir_fd
_STAT_SUPPORTS_DIR_FD = hasattr(os, "supports_dir_fd") and os.stat in os.supports_dir_fd


def _seal(payload: bytes) -> str:
    return hmac.new(_SEAL_KEY, payload, hashlib.sha256).hexdigest()


def _file_set_payload(root: str, device: int, inode: int, files: Sequence[VerifiedFile], complete: bool, unicode_version: str) -> bytes:
    value = {
        "root": root, "device": device, "inode": inode, "complete": complete,
        "unicode_version": unicode_version,
        "files": [[f.path, f.role, f.byte_size, f.sha256, f.device, f.inode, f.link_count] for f in files],
    }
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _has_valid_file_set_seal(value: VerifiedFileSet) -> bool:
    expected = _seal(_file_set_payload(value.root, value.root_device, value.root_inode, value.files, value.scan_complete, value.unicode_data_version))
    return value.scan_complete and hmac.compare_digest(value._attestation, expected)


def _authority_payload(ref: str, digest: str, expected: Mapping[str, object]) -> bytes:
    return json.dumps({"ref": ref, "digest": digest, "expected": dict(expected)}, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _has_valid_authority_seal(value: VerifiedTransformationAuthority) -> bool:
    return hmac.compare_digest(value._attestation, _seal(_authority_payload(value.authority_ref, value.authority_sha256, value.expected)))


def _refuse(stage: str, reason: str) -> None:
    raise ReleaseVerificationError(stage, reason)


def _field(record: object, name: str) -> object:
    return record.get(name) if isinstance(record, Mapping) else getattr(record, name, None)


def _valid_path(value: object) -> str:
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        _refuse("PATH", "INVALID_PATH")
    try:
        value.encode("utf-8", "strict")
    except UnicodeError:
        _refuse("PATH", "INVALID_UNICODE")
    p = PurePosixPath(value)
    if p.is_absolute():
        _refuse("PATH", "INVALID_PATH")
    if any(x in ("", ".", "..") for x in value.split("/")):
        _refuse("PATH", "INVALID_PATH_COMPONENT")
    return value


def _stat_id(st: os.stat_result) -> tuple[int, int, int]:
    return st.st_dev, st.st_ino, st.st_nlink


def _open_root(root: Path) -> tuple[int, os.stat_result, str]:
    absolute = Path(os.path.abspath(os.fspath(root)))
    # Walk every ancestor without following links, anchoring each next open to
    # the already-open parent descriptor.
    fd = os.open("/", os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        for component in absolute.parts[1:]:
            try:
                child = os.open(component, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=fd)
            except OSError:
                _refuse("ROOT", "ROOT_ESCAPE_OR_SYMLINK")
            os.close(fd)
            fd = child
        st = os.fstat(fd)
        if not stat.S_ISDIR(st.st_mode):
            _refuse("ROOT", "ROOT_NOT_DIRECTORY")
        return fd, st, str(absolute)
    except BaseException:
        os.close(fd)
        raise


def _read_leaf(root_fd: int, relative: str, expected_directories, expected_files) -> tuple[bytes, os.stat_result, os.stat_result]:
    parts = relative.split("/")
    current = os.dup(root_fd)
    try:
        root_opened = os.fstat(current)
        expected_root = expected_directories[""]
        if (root_opened.st_dev, root_opened.st_ino) != expected_root[:2]:
            _refuse("IDENTITY", "ROOT_DESCRIPTOR_IDENTITY_CHANGED")
        prefix = ""
        for component in parts[:-1]:
            try:
                nxt = os.open(component, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=current)
            except OSError:
                _refuse("PATH", "SYMLINK_OR_MISSING_PARENT")
            os.close(current)
            current = nxt
            prefix = f"{prefix}/{component}" if prefix else component
            opened_parent = os.fstat(current)
            expected_parent = expected_directories.get(prefix)
            if expected_parent is None or (opened_parent.st_dev, opened_parent.st_ino) != expected_parent[:2]:
                _refuse("IDENTITY", "PARENT_DIRECTORY_IDENTITY_CHANGED")
        try:
            before = os.stat(parts[-1], dir_fd=current, follow_symlinks=False)
        except OSError:
            _refuse("PATH", "MISSING_OR_UNREADABLE")
        if stat.S_ISLNK(before.st_mode):
            _refuse("PATH", "SYMLINK_LEAF")
        if not stat.S_ISREG(before.st_mode):
            _refuse("PATH", "SPECIAL_FILE")
        if before.st_nlink != 1:
            _refuse("IDENTITY", "HARDLINK_ALIAS")
        try:
            fd = os.open(parts[-1], os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=current)
        except OSError:
            _refuse("PATH", "OPEN_NOFOLLOW_FAILED")
        try:
            opened = os.fstat(fd)
            if not stat.S_ISREG(opened.st_mode) or _stat_id(opened) != _stat_id(before):
                _refuse("IDENTITY", "LEAF_CHANGED_BEFORE_READ")
            expected_file = expected_files.get(relative)
            if expected_file is None or (opened.st_dev, opened.st_ino, opened.st_nlink, opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns) != expected_file:
                _refuse("IDENTITY", "FILE_IDENTITY_DIFFERS_FROM_SCAN")
            chunks = []
            while True:
                b = os.read(fd, 1024 * 1024)
                if not b:
                    break
                chunks.append(b)
            after = os.fstat(fd)
            if _stat_id(opened) != _stat_id(after) or opened.st_size != after.st_size or opened.st_mtime_ns != after.st_mtime_ns or opened.st_ctime_ns != after.st_ctime_ns:
                _refuse("HASH", "FILE_CHANGED_DURING_HASH")
            try:
                path_after = os.stat(parts[-1], dir_fd=current, follow_symlinks=False)
            except OSError:
                _refuse("IDENTITY", "FILE_PATH_CHANGED_DURING_HASH")
            if _stat_id(after) != _stat_id(path_after):
                _refuse("IDENTITY", "FILE_PATH_CHANGED_DURING_HASH")
            # Reopen the parent chain from the root descriptor so a detached
            # directory descriptor cannot attest bytes from a replaced tree.
            check_parent = os.dup(root_fd)
            try:
                check_prefix = ""
                for component in parts[:-1]:
                    try:
                        next_parent = os.open(component, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=check_parent)
                    except OSError:
                        _refuse("IDENTITY", "PARENT_DIRECTORY_PATH_CHANGED")
                    os.close(check_parent)
                    check_parent = next_parent
                    check_prefix = f"{check_prefix}/{component}" if check_prefix else component
                    check_stat = os.fstat(check_parent)
                    expected_parent = expected_directories.get(check_prefix)
                    if expected_parent is None or (check_stat.st_dev, check_stat.st_ino) != expected_parent[:2]:
                        _refuse("IDENTITY", "PARENT_DIRECTORY_PATH_CHANGED")
                current_leaf = os.stat(parts[-1], dir_fd=check_parent, follow_symlinks=False)
                if (current_leaf.st_dev, current_leaf.st_ino, current_leaf.st_nlink, current_leaf.st_size, current_leaf.st_mtime_ns, current_leaf.st_ctime_ns) != expected_file:
                    _refuse("IDENTITY", "FILE_PATH_CHANGED_DURING_HASH")
            finally:
                os.close(check_parent)
            return b"".join(chunks), opened, after
        finally:
            os.close(fd)
    finally:
        os.close(current)


def _walk_names(root_fd: int) -> tuple[set[str], dict[str, tuple[int, int, int, int, int]], dict[str, tuple[int, int, int, int, int, int]]]:
    found: set[str] = set()
    directories: dict[str, tuple[int, int, int, int, int]] = {}
    files: dict[str, tuple[int, int, int, int, int, int]] = {}

    def visit(fd: int, prefix: str) -> None:
        before_dir = os.fstat(fd)
        if not stat.S_ISDIR(before_dir.st_mode):
            _refuse("SCAN", "DIRECTORY_IDENTITY_CHANGED")
        directories[prefix] = (before_dir.st_dev, before_dir.st_ino, before_dir.st_size, before_dir.st_mtime_ns, before_dir.st_ctime_ns)
        try:
            names = os.listdir(fd)
        except OSError:
            _refuse("SCAN", "DIRECTORY_SCAN_FAILED")
        for name in names:
            rel = f"{prefix}/{name}" if prefix else name
            if name.startswith("."):
                _refuse("SCAN", "HIDDEN_FILE")
            try:
                st = os.stat(name, dir_fd=fd, follow_symlinks=False)
            except OSError:
                _refuse("SCAN", "ENTRY_CHANGED_DURING_SCAN")
            if stat.S_ISLNK(st.st_mode):
                _refuse("SCAN", "SYMLINK")
            if stat.S_ISDIR(st.st_mode):
                try:
                    sub = os.open(name, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=fd)
                except OSError:
                    _refuse("SCAN", "DIRECTORY_CHANGED_DURING_SCAN")
                try:
                    opened_dir = os.fstat(sub)
                    if not stat.S_ISDIR(opened_dir.st_mode) or (st.st_dev, st.st_ino) != (opened_dir.st_dev, opened_dir.st_ino):
                        _refuse("SCAN", "DIRECTORY_IDENTITY_CHANGED")
                    visit(sub, rel)
                    try:
                        path_after = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    except OSError:
                        _refuse("SCAN", "DIRECTORY_PATH_CHANGED")
                    if (path_after.st_dev, path_after.st_ino) != (opened_dir.st_dev, opened_dir.st_ino):
                        _refuse("SCAN", "DIRECTORY_PATH_CHANGED")
                finally:
                    os.close(sub)
            elif stat.S_ISREG(st.st_mode):
                found.add(rel)
                files[rel] = (st.st_dev, st.st_ino, st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
            else:
                _refuse("SCAN", "SPECIAL_FILE")
        after_dir = os.fstat(fd)
        if (before_dir.st_dev, before_dir.st_ino, before_dir.st_size, before_dir.st_mtime_ns, before_dir.st_ctime_ns) != (after_dir.st_dev, after_dir.st_ino, after_dir.st_size, after_dir.st_mtime_ns, after_dir.st_ctime_ns):
            _refuse("SCAN", "DIRECTORY_CHANGED_DURING_SCAN")

    visit(root_fd, "")
    return found, directories, files


def inspect_closed_file_set(root: Path, declared_records: Sequence[FileRecord], *, unicode_data_version: str, _pinned_root_fd: int | None = None) -> VerifiedFileSet:
    if not all(hasattr(os, name) for name in ("open", "stat", "listdir")) or not hasattr(os, "O_NOFOLLOW") or not _OPEN_SUPPORTS_DIR_FD or not _STAT_SUPPORTS_DIR_FD:
        _refuse("PLATFORM", "NOFOLLOW_DIRFD_UNSUPPORTED")
    if not isinstance(unicode_data_version, str) or unicode_data_version != unicodedata.unidata_version:
        _refuse("UNICODE", f"UNICODE_VERSION_UNAVAILABLE:{unicodedata.unidata_version}")
    declared: dict[str, object] = {}
    collision: dict[str, str] = {}
    for rec in declared_records:
        path = _valid_path(_field(rec, "relative_path"))
        if path in declared:
            _refuse("PATH", "DUPLICATE_PATH")
        key = unicodedata.normalize("NFC", unicodedata.normalize("NFC", path).casefold())
        if key in collision:
            _refuse("UNICODE", "NFC_CASEFOLD_COLLISION")
        collision[key] = path
        role = _field(rec, "role")
        if not isinstance(role, str) or role not in {"runtime_weight", "runtime_processor_tokenizer_asset", "auxiliary_evidence"}:
            _refuse("ROLE", "INVALID_ROLE")
        if role == "runtime_processor_tokenizer_asset" and path not in {"config.json", "preprocessor_config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "spiece.model"}:
            _refuse("ROLE", "PROCESSOR_PATH_MISMATCH")
        if path in {"config.json", "preprocessor_config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "spiece.model"} and role != "runtime_processor_tokenizer_asset":
            _refuse("ROLE", "ROLE_PATH_MISMATCH")
        declared[path] = rec
    if _pinned_root_fd is None:
        root_fd, root_stat, root_name = _open_root(root)
    else:
        root_fd = os.dup(_pinned_root_fd)
        root_stat = os.fstat(root_fd)
        root_name = str(Path(os.path.abspath(os.fspath(root))))
    try:
        observed, directory_snapshot, file_snapshot = _walk_names(root_fd)
        declared_paths = set(declared)
        if observed != declared_paths:
            _refuse("CLOSED_SET", "UNDECLARED_EXTRA_FILE" if observed - declared_paths else "MISSING_DECLARED_FILE")
        files: list[VerifiedFile] = []
        for path in sorted(declared_paths, key=lambda x: x.encode("utf-8")):
            rec = declared[path]
            content, before, _after = _read_leaf(root_fd, path, directory_snapshot, file_snapshot)
            if type(_field(rec, "byte_size")) is not int or len(content) != _field(rec, "byte_size"):
                _refuse("CONTENT", "BYTE_SIZE_MISMATCH")
            digest = hashlib.sha256(content).hexdigest()
            expected = _field(rec, "sha256")
            if not isinstance(expected, str) or digest != expected:
                _refuse("CONTENT", "SHA256_MISMATCH")
            files.append(VerifiedFile(path, str(_field(rec, "role")), len(content), digest, before.st_dev, before.st_ino, before.st_nlink))
        observed_again, directory_snapshot_again, file_snapshot_again = _walk_names(root_fd)
        if observed_again != observed or directory_snapshot_again != directory_snapshot or file_snapshot_again != file_snapshot:
            _refuse("SCAN", "TREE_CHANGED_DURING_VERIFICATION")
        root_after = os.fstat(root_fd)
        if (root_stat.st_dev, root_stat.st_ino) != (root_after.st_dev, root_after.st_ino):
            _refuse("ROOT", "SOURCE_ROOT_IDENTITY_CHANGED")
        if _pinned_root_fd is None:
            check_fd, check_stat, _ = _open_root(Path(root_name))
            try:
                if (root_stat.st_dev, root_stat.st_ino) != (check_stat.st_dev, check_stat.st_ino):
                    _refuse("ROOT", "SOURCE_ROOT_IDENTITY_CHANGED")
            finally:
                os.close(check_fd)
        frozen_files = tuple(files)
        payload = _file_set_payload(root_name, root_stat.st_dev, root_stat.st_ino, frozen_files, True, unicodedata.unidata_version)
        return VerifiedFileSet(root_name, root_stat.st_dev, root_stat.st_ino, frozen_files, True, unicodedata.unidata_version, _attestation=_seal(payload))
    finally:
        os.close(root_fd)


def _records(records: Sequence[object]) -> tuple[tuple[str, str, int, str], ...]:
    if isinstance(records, VerifiedFileSet):
        records = records.files
    out = []
    for item in records:
        path = _valid_path(_field(item, "relative_path") if _field(item, "relative_path") is not None else _field(item, "path"))
        role, size, digest = _field(item, "role"), _field(item, "byte_size"), _field(item, "sha256")
        if not isinstance(role, str) or type(size) is not int or size < 0 or not isinstance(digest, str) or len(digest) != 64:
            _refuse("CONTRACT", "INVALID_FILE_RECORD")
        out.append((path, role, size, digest))
    return tuple(sorted(out))


def verify_source_set(root: Path, declared_records: Sequence[FileRecord], *, unicode_data_version: str) -> VerifiedFileSet:
    return inspect_closed_file_set(root, declared_records, unicode_data_version=unicode_data_version)


def verify_release_set(root: Path, declared_records: Sequence[FileRecord], *, unicode_data_version: str) -> VerifiedFileSet:
    return inspect_closed_file_set(root, declared_records, unicode_data_version=unicode_data_version)


def verify_transformation_authority(
    selection_authority: Mapping[str, object],
    *,
    resolve_authority_source=None,
) -> VerifiedTransformationAuthority:
    """Resolve and verify authority through a separately supplied trust channel.

    ``selection_authority`` is the independently trusted Manifest-v2 binding;
    the resolver obtains the exact authority document named by that binding.
    This seam does not claim publisher authentication or cryptographic identity:
    callers must source both inputs from the designated local trust channel.
    """
    if not callable(resolve_authority_source):
        _refuse("AUTHORITY", "TRUSTED_AUTHORITY_RESOLVER_REQUIRED")
    required_selection = {
        "authority_source_ref", "authority_source_sha256", "expected_model_identity",
        "expected_frozen_revision", "expected_raw_weights_content_sha256",
        "expected_weight_set_manifest_digest", "expected_processor_digest",
        "expected_image_preprocessing_digest", "expected_space_id", "expected_schema_version",
        "expected_role_assignment_digest", "expected_source_file_set_digest",
        "expected_release_file_set_digest", "expected_transformation_manifest_sha256",
    }
    if not isinstance(selection_authority, Mapping) or set(selection_authority) != required_selection:
        _refuse("AUTHORITY", "SELECTION_AUTHORITY_BINDING_INVALID")
    selection = dict(selection_authority)
    if selection["expected_schema_version"] != "protected-model-release-manifest.v2":
        _refuse("AUTHORITY", "SELECTION_AUTHORITY_SCHEMA_UNSUPPORTED")
    ref = selection["authority_source_ref"]
    expected_digest = selection["authority_source_sha256"]
    if not isinstance(ref, str) or not ref:
        _refuse("AUTHORITY", "AUTHORITY_REFERENCE_INVALID")
    if not isinstance(expected_digest, str) or len(expected_digest) != 64 or any(c not in "0123456789abcdef" for c in expected_digest):
        _refuse("AUTHORITY", "SELECTION_AUTHORITY_BINDING_INVALID")
    try:
        authority_bytes = resolve_authority_source(ref)
    except Exception:
        _refuse("AUTHORITY", "AUTHORITY_SOURCE_NOT_RESOLVED")
    if not isinstance(authority_bytes, bytes):
        _refuse("AUTHORITY", "AUTHORITY_BYTES_REQUIRED")
    digest = hashlib.sha256(authority_bytes).hexdigest()
    if digest != expected_digest:
        _refuse("AUTHORITY", "AUTHORITY_DIGEST_MISMATCH")
    try:
        value = json.loads(authority_bytes.decode("utf-8"), object_pairs_hook=_unique_pairs)
    except Exception:
        _refuse("AUTHORITY", "INVALID_AUTHORITY_DOCUMENT")
    required = {
        "schema_version", "authority_source_ref", "status", "immutable",
        "expected_transformation_manifest_sha256", "expected_source_file_set_digest",
        "expected_release_file_set_digest", "expected_model_identity",
        "expected_frozen_revision", "expected_raw_weights_content_sha256",
        "expected_weight_set_manifest_digest", "expected_processor_digest",
        "expected_image_preprocessing_digest", "expected_space_id",
        "expected_role_assignment_digest",
    }
    if not isinstance(value, dict) or set(value) != required:
        _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    if value["schema_version"] != "protected-model-release-transformation-authority.v1" or value["status"] != "OWNER_AUTHORIZED" or value["immutable"] is not True:
        _refuse("AUTHORITY", "AUTHORITY_NOT_OWNER_AUTHORIZED_IMMUTABLE")
    if not isinstance(value["authority_source_ref"], str) or not value["authority_source_ref"]:
        _refuse("AUTHORITY", "AUTHORITY_REFERENCE_INVALID")
    if value["authority_source_ref"] != ref:
        _refuse("AUTHORITY", "AUTHORITY_REFERENCE_MISMATCH")
    expected_fields = (
        "expected_model_identity", "expected_frozen_revision", "expected_raw_weights_content_sha256",
        "expected_weight_set_manifest_digest", "expected_processor_digest",
        "expected_image_preprocessing_digest", "expected_space_id", "expected_role_assignment_digest",
        "expected_source_file_set_digest", "expected_release_file_set_digest",
        "expected_transformation_manifest_sha256",
    )
    if any(value[field] != selection[field] for field in expected_fields):
        _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_BINDING_MISMATCH")
    for key, expected_len in (("expected_transformation_manifest_sha256", 64), ("expected_source_file_set_digest", 64), ("expected_release_file_set_digest", 64), ("expected_frozen_revision", 40)):
        item = value[key]
        if not isinstance(item, str) or len(item) != expected_len or any(c not in "0123456789abcdef" for c in item):
            _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    for key in (
        "expected_transformation_manifest_sha256", "expected_source_file_set_digest",
        "expected_release_file_set_digest", "expected_weight_set_manifest_digest",
        "expected_processor_digest", "expected_image_preprocessing_digest",
        "expected_space_id", "expected_role_assignment_digest",
    ):
        item = value[key]
        if not isinstance(item, str) or len(item) != 64 or any(c not in "0123456789abcdef" for c in item):
            _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    if value["expected_raw_weights_content_sha256"] is not None:
        item = value["expected_raw_weights_content_sha256"]
        if not isinstance(item, str) or len(item) != 64 or any(c not in "0123456789abcdef" for c in item):
            _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    if not isinstance(value["expected_model_identity"], str) or not value["expected_model_identity"]:
        _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    frozen_expected = MappingProxyType(dict(value))
    return VerifiedTransformationAuthority(value["authority_source_ref"], digest, frozen_expected, _seal(_authority_payload(value["authority_source_ref"], digest, frozen_expected)))


def verify_transformation_manifest(source, release, transform_bytes, expected_transform_sha256, authority: VerifiedTransformationAuthority) -> VerifiedTransform | None:
    if not isinstance(source, VerifiedFileSet) or not isinstance(release, VerifiedFileSet) or not _has_valid_file_set_seal(source) or not _has_valid_file_set_seal(release):
        _refuse("TRANSFORM", "SOURCE_RELEASE_NOT_VERIFIED")
    src = _records(source)
    dst = _records(release)
    if src == dst:
        if transform_bytes is not None:
            _refuse("TRANSFORM", "UNEXPECTED_TRANSFORMATION_FOR_IDENTICAL_PROJECTION")
        return None
    if not isinstance(transform_bytes, bytes):
        _refuse("TRANSFORM", "MISSING_TRANSFORMATION_EVIDENCE")
    digest = hashlib.sha256(transform_bytes).hexdigest()
    if digest != expected_transform_sha256:
        _refuse("TRANSFORM", "TRANSFORMATION_DIGEST_MISMATCH")
    if not isinstance(authority, VerifiedTransformationAuthority) or not _has_valid_authority_seal(authority):
        _refuse("AUTHORITY", "MISSING_VERIFIED_INDEPENDENT_AUTHORITY")
    expected_authority = authority.expected
    if expected_authority.get("expected_transformation_manifest_sha256") != digest:
        _refuse("AUTHORITY", "AUTHORITY_TRANSFORMATION_MISMATCH")
    try:
        manifest = json.loads(transform_bytes.decode("utf-8"), object_pairs_hook=_unique_pairs)
    except Exception:
        _refuse("TRANSFORM", "INVALID_TRANSFORMATION_MANIFEST")
    if not isinstance(manifest, dict) or manifest.get("schema_version") != "protected-model-release-transformation.v1" or manifest.get("immutable") is not True or manifest.get("rule") != "copy-or-omit-v1":
        _refuse("TRANSFORM", "INCOMPLETE_TRANSFORMATION_DISPOSITION")
    if manifest.get("semantic_identity_changed") is True or manifest.get("semantic_identity_preserved") is not True:
        _refuse("TRANSFORM", "SEMANTIC_IDENTITY_LAUNDERING")
    source_objects, release_objects = _record_objects(src), _record_objects(dst)
    src_digest = compute_source_file_set_digest(source_objects)
    dst_digest = compute_release_file_set_digest(release_objects)
    if manifest.get("source_projection") != [list(x) for x in src] or manifest.get("release_projection") != [list(x) for x in dst] or manifest.get("source_file_set_digest") != src_digest or manifest.get("release_file_set_digest") != dst_digest:
        _refuse("TRANSFORM", "SOURCE_RELEASE_MISMATCH")
    identity_keys = (
        "model_identity", "frozen_revision", "raw_weights_content_sha256",
        "weight_set_manifest_digest", "processor_digest",
        "image_preprocessing_digest", "space_id", "role_assignment_digest",
    )
    for key in identity_keys:
        expected_value = expected_authority.get("expected_" + key)
        if manifest.get(key) != expected_value:
            _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    raw_weights = expected_authority.get("expected_raw_weights_content_sha256")
    if raw_weights is None:
        _refuse("TRANSFORM", "SEMANTIC_IDENTITY_UNAVAILABLE_FOR_WEIGHT_SET")
    try:
        recomputed_space_id = semantic_space_id(SemanticSpace(
            model_identity=str(expected_authority["expected_model_identity"]),
            frozen_revision=str(expected_authority["expected_frozen_revision"]),
            weights_sha256=str(raw_weights),
            processor_digest=str(expected_authority["expected_processor_digest"]),
            image_preprocessing_digest=str(expected_authority["expected_image_preprocessing_digest"]),
            text_preprocessing_contract="padding=max_length",
            embedding_dim=768,
            dtype="float32",
            normalization="l2",
        ))
    except (KeyError, TypeError, ValueError):
        _refuse("TRANSFORM", "SEMANTIC_IDENTITY_RECOMPUTE_FAILED")
    if manifest.get("space_id") != recomputed_space_id:
        _refuse("TRANSFORM", "SEMANTIC_IDENTITY_LAUNDERING")
    if expected_authority.get("expected_source_file_set_digest") != compute_source_file_set_digest(source_objects) or expected_authority.get("expected_release_file_set_digest") != compute_release_file_set_digest(release_objects):
        _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    if expected_authority.get("expected_role_assignment_digest") != compute_role_assignment_digest(release_objects):
        _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    weight_records = [item for item in source_objects if item["role"] == "runtime_weight"]
    if expected_authority.get("expected_weight_set_manifest_digest") != compute_weight_set_manifest_digest(weight_records):
        _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    if len(weight_records) == 1 and expected_authority.get("expected_raw_weights_content_sha256") != weight_records[0]["sha256"]:
        _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    if len(weight_records) != 1 and expected_authority.get("expected_raw_weights_content_sha256") is not None:
        _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    prep = next((item for item in source_objects if item["relative_path"] == "preprocessor_config.json"), None)
    processor_paths = ("config.json", "preprocessor_config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "spiece.model")
    processor_by_path = {item["relative_path"]: item for item in source_objects if item["role"] == "runtime_processor_tokenizer_asset"}
    if set(processor_by_path) != set(processor_paths) or prep is None:
        _refuse("AUTHORITY", "INCOMPLETE_PROCESSOR_SET")
    if expected_authority.get("expected_image_preprocessing_digest") != prep["sha256"]:
        _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    processor_hash = hashlib.sha256()
    for path in sorted(processor_paths):
        processor_hash.update(path.encode("utf-8") + b"\0" + processor_by_path[path]["sha256"].encode("ascii") + b"\n")
    if expected_authority.get("expected_processor_digest") != processor_hash.hexdigest():
        _refuse("AUTHORITY", "AUTHORITY_EXPECTATION_TAMPER")
    dispositions = manifest.get("dispositions")
    if not isinstance(dispositions, dict) or set(dispositions) != {x[0] for x in src}:
        _refuse("TRANSFORM", "INCOMPLETE_TRANSFORMATION_DISPOSITION")
    source_by_path = {x[0]: x for x in src}
    release_by_path = {x[0]: x for x in dst}
    copied_targets: set[str] = set()
    for source_path, disposition in dispositions.items():
        if not isinstance(disposition, str) or not disposition:
            _refuse("TRANSFORM", "INCOMPLETE_TRANSFORMATION_DISPOSITION")
        if disposition.startswith("omit:"):
            omit_reason = disposition.removeprefix("omit:")
            if source_by_path[source_path][1] != "auxiliary_evidence":
                _refuse("TRANSFORM", "SEMANTIC_IDENTITY_LAUNDERING")
            if omit_reason not in {"auxiliary_evidence_only", "owner_authorized_auxiliary_exclusion"}:
                _refuse("TRANSFORM", "INCOMPLETE_TRANSFORMATION_DISPOSITION")
            continue
        if not disposition.startswith("copy:"):
            _refuse("TRANSFORM", "UNSUPPORTED_TRANSFORMATION_RULE")
        target = disposition.removeprefix("copy:")
        target_record = release_by_path.get(target)
        if target_record is None or target in copied_targets:
            _refuse("TRANSFORM", "TRANSFORMATION_COPY_TARGET_INVALID")
        if source_by_path[source_path][1:] != target_record[1:]:
            _refuse("TRANSFORM", "TRANSFORMATION_COPIED_BYTES_MISMATCH")
        copied_targets.add(target)
    if copied_targets != set(release_by_path):
        _refuse("TRANSFORM", "TRANSFORMATION_RELEASE_UNACCOUNTED")
    return VerifiedTransform(digest, src_digest, dst_digest, dict(dispositions), authority.authority_sha256)


def _unique_pairs(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError("DUPLICATE_KEY")
        obj[k] = v
    return obj


def _record_objects(records):
    return [{"relative_path": x[0], "role": x[1], "byte_size": x[2], "sha256": x[3]} for x in records]
