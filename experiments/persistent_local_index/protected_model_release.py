"""Fail-closed verification of closed protected-release file sets.

This module only inspects already-present bytes.  It never writes, imports, or
loads an artifact.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import unicodedata
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Mapping, Sequence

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


@dataclass(frozen=True)
class VerifiedTransform:
    sha256: str
    source_digest: str
    release_digest: str
    dispositions: Mapping[str, str]
    authority_digest: str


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


def _read_leaf(root_fd: int, relative: str) -> tuple[bytes, os.stat_result, os.stat_result]:
    parts = relative.split("/")
    current = os.dup(root_fd)
    try:
        for component in parts[:-1]:
            try:
                nxt = os.open(component, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=current)
            except OSError:
                _refuse("PATH", "SYMLINK_OR_MISSING_PARENT")
            os.close(current)
            current = nxt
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
            return b"".join(chunks), opened, after
        finally:
            os.close(fd)
    finally:
        os.close(current)


def _walk_names(root_fd: int) -> set[str]:
    found: set[str] = set()

    def visit(fd: int, prefix: str) -> None:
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
                    visit(sub, rel)
                finally:
                    os.close(sub)
            elif stat.S_ISREG(st.st_mode):
                found.add(rel)
            else:
                _refuse("SCAN", "SPECIAL_FILE")

    visit(root_fd, "")
    return found


def inspect_closed_file_set(root: Path, declared_records: Sequence[FileRecord], *, unicode_data_version: str) -> VerifiedFileSet:
    if not all(hasattr(os, name) for name in ("open", "stat", "listdir")) or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "supports_dir_fd") or os.open not in os.supports_dir_fd or os.stat not in os.supports_dir_fd:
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
    root_fd, root_stat, root_name = _open_root(root)
    try:
        observed = _walk_names(root_fd)
        declared_paths = set(declared)
        if observed != declared_paths:
            _refuse("CLOSED_SET", "UNDECLARED_EXTRA_FILE" if observed - declared_paths else "MISSING_DECLARED_FILE")
        files: list[VerifiedFile] = []
        for path in sorted(declared_paths, key=lambda x: x.encode("utf-8")):
            rec = declared[path]
            content, before, _after = _read_leaf(root_fd, path)
            if type(_field(rec, "byte_size")) is not int or len(content) != _field(rec, "byte_size"):
                _refuse("CONTENT", "BYTE_SIZE_MISMATCH")
            digest = hashlib.sha256(content).hexdigest()
            expected = _field(rec, "sha256")
            if not isinstance(expected, str) or digest != expected:
                _refuse("CONTENT", "SHA256_MISMATCH")
            files.append(VerifiedFile(path, str(_field(rec, "role")), len(content), digest, before.st_dev, before.st_ino, before.st_nlink))
        root_after = os.fstat(root_fd)
        if (root_stat.st_dev, root_stat.st_ino) != (root_after.st_dev, root_after.st_ino):
            _refuse("ROOT", "SOURCE_ROOT_IDENTITY_CHANGED")
        check_fd, check_stat, _ = _open_root(Path(root_name))
        try:
            if (root_stat.st_dev, root_stat.st_ino) != (check_stat.st_dev, check_stat.st_ino):
                _refuse("ROOT", "SOURCE_ROOT_IDENTITY_CHANGED")
        finally:
            os.close(check_fd)
        return VerifiedFileSet(root_name, root_stat.st_dev, root_stat.st_ino, tuple(files), True, unicodedata.unidata_version)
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


def verify_transformation_manifest(source, release, transform_bytes, expected_transform_sha256, authority) -> VerifiedTransform | None:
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
    if not isinstance(authority, Mapping):
        _refuse("AUTHORITY", "MISSING_INDEPENDENT_AUTHORITY")
    if authority.get("expected_transformation_manifest_sha256") != digest:
        _refuse("AUTHORITY", "AUTHORITY_TRANSFORMATION_MISMATCH")
    authority_digest = authority.get("authority_source_sha256")
    if not isinstance(authority_digest, str) or len(authority_digest) != 64 or any(c not in "0123456789abcdef" for c in authority_digest):
        _refuse("AUTHORITY", "INVALID_AUTHORITY_BINDING")
    try:
        manifest = json.loads(transform_bytes.decode("utf-8"), object_pairs_hook=_unique_pairs)
    except Exception:
        _refuse("TRANSFORM", "INVALID_TRANSFORMATION_MANIFEST")
    if not isinstance(manifest, dict) or manifest.get("schema_version") != "protected-model-release-transformation.v1" or manifest.get("immutable") is not True:
        _refuse("TRANSFORM", "INCOMPLETE_TRANSFORMATION_DISPOSITION")
    if manifest.get("semantic_identity_changed") is True or manifest.get("semantic_identity_preserved") is not True:
        _refuse("TRANSFORM", "SEMANTIC_IDENTITY_LAUNDERING")
    if manifest.get("source_projection") != [list(x) for x in src] or manifest.get("release_projection") != [list(x) for x in dst]:
        _refuse("TRANSFORM", "SOURCE_RELEASE_MISMATCH")
    dispositions = manifest.get("dispositions")
    if not isinstance(dispositions, dict) or set(dispositions) != {x[0] for x in src} or any(not isinstance(v, str) or not v for v in dispositions.values()):
        _refuse("TRANSFORM", "INCOMPLETE_TRANSFORMATION_DISPOSITION")
    return VerifiedTransform(digest, _records_digest(src), _records_digest(dst), dict(dispositions), str(authority.get("authority_source_sha256", "")))


def _unique_pairs(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError("DUPLICATE_KEY")
        obj[k] = v
    return obj


def _records_digest(records) -> str:
    data = json.dumps([list(x) for x in records], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()
