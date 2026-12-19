"""Deterministic, read-only inventory under an explicit library-root capability."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import stat
import uuid

from .personal_library_registry import ContentId, OccurrenceId, SourceRevisionId, LibraryId

SUPPORTED_VIDEO_SUFFIXES = frozenset({".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mpg", ".mpeg"})
_CHUNK_SIZE = 1024 * 1024


class InventoryError(RuntimeError):
    """Inventory could not establish a safe, complete source observation."""


@dataclass(frozen=True)
class InventoryRoot:
    """An explicit user-selected root capability, independent of UI bookmarks."""
    path: Path
    library_id: str
    _selected: os.stat_result | None = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        LibraryId(self.library_id)
        if not isinstance(self.path, Path) or not self.path.is_absolute():
            raise ValueError("EXPLICIT_INVENTORY_ROOT_REQUIRED")
        if self.path.is_symlink():
            raise InventoryError("INVENTORY_ROOT_SYMLINK_REJECTED")

        try:
            selected = self.path.lstat()
        except FileNotFoundError:
            selected = None
        object.__setattr__(self, "_selected", selected)

    @classmethod
    def create(cls, path: str | Path, library_id: str, *, allow_missing: bool = False) -> "InventoryRoot":
        LibraryId(library_id)
        supplied = Path(path).expanduser()
        if supplied.is_symlink():
            raise InventoryError("INVENTORY_ROOT_SYMLINK_REJECTED")
        root = supplied.resolve(strict=not allow_missing)
        if root.exists() and not root.is_dir():
            raise InventoryError("INVENTORY_ROOT_INVALID")
        return cls(root, library_id)


@dataclass(frozen=True)
class InventoryIssue:
    path: str
    code: str


@dataclass(frozen=True)
class InventoryEntry:
    relative_path: str
    occurrence_id: str
    content_id: str
    source_revision_id: str
    size_bytes: int
    modified_ns: int
    sha256: str
    relocation_candidate_for: str | None = None


@dataclass(frozen=True)
class InventorySnapshot:
    library_id: str
    entries: tuple[InventoryEntry, ...]
    issues: tuple[InventoryIssue, ...]


def _id(prefix: str, namespace: uuid.UUID, value: str) -> str:
    return f"{prefix}_{uuid.uuid5(namespace, value).hex}"


def _stable_file_digest(directory_fd: int, name: str, observed: os.stat_result) -> tuple[str, os.stat_result]:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(name, flags | os.O_NONBLOCK, dir_fd=directory_fd)
    except OSError as exc:
        raise InventoryError("SOURCE_UNAVAILABLE") from exc
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or (before.st_dev, before.st_ino) != (observed.st_dev, observed.st_ino):
            raise InventoryError("SOURCE_REVISION_CHANGED")
        digest = hashlib.sha256()
        total = 0
        while True:
            chunk = os.read(fd, _CHUNK_SIZE)
            if not chunk:
                break
            total += len(chunk)
            digest.update(chunk)
        after = os.fstat(fd)
        identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
        if identity(before) != identity(after) or total != after.st_size:
            raise InventoryError("SOURCE_REVISION_CHANGED")
        return digest.hexdigest(), after
    finally:
        os.close(fd)


def _revision(namespace: uuid.UUID, digest: str, metadata: os.stat_result) -> str:
    return _id("rev", namespace, f"{digest}:{metadata.st_size}:{metadata.st_mtime_ns}")


def scan_inventory(root: InventoryRoot, *, previous: InventorySnapshot | None = None) -> InventorySnapshot:
    if not isinstance(root, InventoryRoot):
        raise ValueError("EXPLICIT_INVENTORY_ROOT_REQUIRED")
    if previous is not None and previous.library_id != root.library_id:
        raise ValueError("INVENTORY_LIBRARY_MISMATCH")
    try:
        root_stat = root.path.lstat()
    except OSError as exc:
        raise InventoryError("INVENTORY_ROOT_UNAVAILABLE") from exc
    if (not stat.S_ISDIR(root_stat.st_mode) or root._selected is None
            or not os.path.samestat(root_stat, root._selected)):
        raise InventoryError("INVENTORY_ROOT_INVALID")
    namespace = uuid.uuid5(uuid.NAMESPACE_URL, root.library_id)
    old_by_path = {entry.relative_path: entry for entry in previous.entries} if previous else {}
    old_by_digest: dict[str, list[InventoryEntry]] = {}
    if previous:
        for entry in previous.entries:
            old_by_digest.setdefault(entry.sha256, []).append(entry)
    found: list[InventoryEntry] = []
    issues: list[InventoryIssue] = []
    observed_paths: set[str] = set()

    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW

    def visit(directory: Path, directory_fd: int) -> None:
        try:
            with os.scandir(directory_fd) as entries:
                children = sorted(entries, key=lambda item: (item.name.casefold(), item.name))
        except OSError as exc:
            relative = directory.relative_to(root.path).as_posix()
            issues.append(InventoryIssue(relative if relative != "." else "", "DIRECTORY_UNAVAILABLE"))
            return
        for child in children:
            path = directory / child.name
            relative = path.relative_to(root.path).as_posix()
            observed_paths.add(relative)
            try:
                metadata = child.stat(follow_symlinks=False)
            except OSError:
                issues.append(InventoryIssue(relative, "SOURCE_UNAVAILABLE"))
                continue
            if stat.S_ISLNK(metadata.st_mode):
                issues.append(InventoryIssue(relative, "SYMLINK_SKIPPED"))
                continue
            if child.name.startswith("."):
                issues.append(InventoryIssue(relative, "HIDDEN_SKIPPED"))
                continue
            if stat.S_ISDIR(metadata.st_mode):
                try:
                    child_fd = os.open(child.name, flags, dir_fd=directory_fd)
                    try:
                        if not os.path.samestat(metadata, os.fstat(child_fd)):
                            raise InventoryError("SOURCE_REVISION_CHANGED")
                        visit(path, child_fd)
                        if not os.path.samestat(metadata, os.stat(child.name, dir_fd=directory_fd,
                                                                  follow_symlinks=False)):
                            raise InventoryError("SOURCE_REVISION_CHANGED")
                    finally:
                        os.close(child_fd)
                except OSError:
                    issues.append(InventoryIssue(relative, "DIRECTORY_UNAVAILABLE"))
                continue
            if not stat.S_ISREG(metadata.st_mode):
                issues.append(InventoryIssue(relative, "UNSUPPORTED_FILE_TYPE"))
                continue
            if path.suffix.lower() not in SUPPORTED_VIDEO_SUFFIXES:
                issues.append(InventoryIssue(relative, "UNSUPPORTED_FORMAT"))
                continue
            try:
                digest, final_metadata = _stable_file_digest(directory_fd, child.name, metadata)
                # Refuse a path swap after opening, including symlink replacement.
                current = os.stat(child.name, dir_fd=directory_fd, follow_symlinks=False)
                if stat.S_ISLNK(current.st_mode) or (current.st_dev, current.st_ino) != (final_metadata.st_dev, final_metadata.st_ino):
                    raise InventoryError("SOURCE_REVISION_CHANGED")
            except InventoryError as exc:
                issues.append(InventoryIssue(relative, str(exc)))
                continue
            previous_entry = old_by_path.get(relative)
            occurrence_id = (previous_entry.occurrence_id if previous_entry else
                             _id("occ", namespace, "path:" + relative))
            content_id = _id("cnt", namespace, "sha256:" + digest)
            revision_id = _revision(namespace, digest, final_metadata)
            relocation = None
            candidates = old_by_digest.get(digest, [])
            if previous_entry is None and len(candidates) == 1:
                relocation = candidates[0].occurrence_id
            found.append(InventoryEntry(relative, occurrence_id, content_id, revision_id,
                                        final_metadata.st_size, final_metadata.st_mtime_ns,
                                        digest, relocation))

    try:
        root_fd = os.open(root.path, flags)
        try:
            if not os.path.samestat(root_stat, os.fstat(root_fd)):
                raise InventoryError("INVENTORY_ROOT_CHANGED")
            visit(root.path, root_fd)
            if not os.path.samestat(root_stat, root.path.lstat()):
                raise InventoryError("INVENTORY_ROOT_CHANGED")
        finally:
            os.close(root_fd)
    except OSError as exc:
        raise InventoryError("INVENTORY_ROOT_UNAVAILABLE") from exc
    found.sort(key=lambda entry: entry.relative_path.casefold())
    present = observed_paths
    old_path_by_occurrence = {entry.occurrence_id: entry.relative_path for entry in old_by_path.values()}
    found = [
        InventoryEntry(entry.relative_path, entry.occurrence_id, entry.content_id,
                       entry.source_revision_id, entry.size_bytes, entry.modified_ns,
                       entry.sha256,
                       (entry.relocation_candidate_for
                        if entry.relocation_candidate_for is not None
                        and old_path_by_occurrence.get(entry.relocation_candidate_for) not in present
                        else None))
        for entry in found
    ]
    issues.sort(key=lambda issue: (issue.path.casefold(), issue.code))
    return InventorySnapshot(root.library_id, tuple(found), tuple(issues))


def verify_source_revision(root: InventoryRoot, expected: InventoryEntry) -> InventoryEntry:
    """Re-read and compare a single source immediately before/after derived work."""
    from contextlib import ExitStack
    path = Path(expected.relative_path)
    if (path.is_absolute() or not path.parts or path.as_posix() != expected.relative_path
            or any(x.startswith(".") for x in path.parts)
            or path.suffix.lower() not in SUPPORTED_VIDEO_SUFFIXES or root._selected is None):
        raise InventoryError("SOURCE_REVISION_CHANGED")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    try:
        with ExitStack() as stack:
            fd = os.open(root.path, flags)
            stack.callback(os.close, fd)
            if not os.path.samestat(root._selected, os.fstat(fd)):
                raise InventoryError("SOURCE_REVISION_CHANGED")
            chain = []
            for name in path.parts[:-1]:
                child = os.open(name, flags, dir_fd=fd)
                stack.callback(os.close, child)
                chain.append((fd, name, os.fstat(child)))
                fd = child
            before = os.stat(path.name, dir_fd=fd, follow_symlinks=False)
            if not stat.S_ISREG(before.st_mode):
                raise InventoryError("SOURCE_REVISION_CHANGED")
            digest, after = _stable_file_digest(fd, path.name, before)
            current = os.stat(path.name, dir_fd=fd, follow_symlinks=False)
            ns = uuid.uuid5(uuid.NAMESPACE_URL, root.library_id)
            if (not os.path.samestat(after, current) or digest != expected.sha256
                    or after.st_ctime_ns != current.st_ctime_ns
                    or _revision(ns, digest, current) != expected.source_revision_id):
                raise InventoryError("SOURCE_REVISION_CHANGED")
            for parent, name, opened in reversed(chain):
                if not os.path.samestat(opened, os.stat(name, dir_fd=parent, follow_symlinks=False)):
                    raise InventoryError("SOURCE_REVISION_CHANGED")
            if not os.path.samestat(root._selected, root.path.lstat()):
                raise InventoryError("SOURCE_REVISION_CHANGED")
    except OSError as exc:
        raise InventoryError("SOURCE_REVISION_CHANGED") from exc
    return expected
