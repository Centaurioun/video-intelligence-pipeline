"""Private descriptor-anchored Task-3 source capture implementation."""
from __future__ import annotations

from dataclasses import dataclass, field
import os
import stat
import threading

from gate0.feasibility.macos_stage_b_evidence_constants import EvidenceDagError


_GRAPH = (
    (None, None, "directory", "root"),
    (0, ".stage-b-build", "directory", "build"),
    (1, None, "directory", "generation"),
    (2, "StageBSandboxRunner.app", "directory", "application"),
    (3, "Contents", "directory", "Contents"),
    (4, "MacOS", "directory", "MacOS"),
    (4, "_CodeSignature", "directory", "_CodeSignature"),
    (5, "StageBSandboxRunner", "file", "executable"),
    (4, "Info.plist", "file", "info_plist"),
    (6, "CodeResources", "file", "code_resources"),
)
_DIRECTORY = "directory"
_FILE = "file"


def _fail(reason: str) -> EvidenceDagError:
    from gate0.feasibility import macos_stage_b_evidence_boundary as boundary
    return boundary._fail(reason)


@dataclass
class _GraphEntry:
    index: int
    parent_index: int | None
    name: str | None
    kind: str
    role: str
    fd: int
    identity: tuple[int, int, int] | None
    stat_snapshot: os.stat_result | None


@dataclass
class _CaptureSession:
    context: object
    application: object
    generation: str
    entries: list[_GraphEntry] = field(default_factory=list)
    role_fds: dict[str, int] = field(default_factory=dict)
    origin_live: bool = True
    release_requested: bool = False
    released: bool = False
    release_attempted: bool = False
    refusal_reason: str | None = None
    operation_lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def descriptors(self) -> tuple[int, ...]:
        return tuple(entry.fd for entry in self.entries)


def _identity(st: os.stat_result) -> tuple[int, int, int]:
    return st.st_dev, st.st_ino, stat.S_IFMT(st.st_mode)


def _required_platform_semantics() -> None:
    required_flags = ("O_RDONLY", "O_CLOEXEC", "O_NOFOLLOW", "O_DIRECTORY")
    nonzero_flags = ("O_CLOEXEC", "O_NOFOLLOW", "O_DIRECTORY")
    if any(not hasattr(os, flag) for flag in required_flags) or any(
            getattr(os, flag) == 0 for flag in nonzero_flags):
        raise _fail("NOT_OBSERVED: required no-follow descriptor flags are unavailable")
    if os.open not in os.supports_dir_fd or os.stat not in os.supports_dir_fd:
        raise _fail("NOT_OBSERVED: directory-relative open/stat is unavailable")
    if os.stat not in os.supports_follow_symlinks:
        raise _fail("NOT_OBSERVED: no-follow namespace stat is unavailable")


def _open_flags(kind: str) -> int:
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW
    if kind == _DIRECTORY:
        flags |= os.O_DIRECTORY
    return flags


def _record_entry(session: _CaptureSession, parent_index: int | None,
                  name: str | None, kind: str, role: str, fd: int) -> _GraphEntry:
    entry = _GraphEntry(len(session.entries), parent_index, name, kind, role, fd, None, None)
    session.entries.append(entry)
    st = os.fstat(fd)
    expected = stat.S_ISDIR(st.st_mode) if kind == _DIRECTORY else stat.S_ISREG(st.st_mode)
    if not expected or st.st_nlink < 1:
        raise _fail(f"NOT_OBSERVED: required {role} object has invalid type or availability")
    entry.identity = _identity(st)
    entry.stat_snapshot = st
    if kind == _FILE:
        session.role_fds[role] = fd
    return entry


def _acquire_origin_graph(context, application) -> _CaptureSession:
    """Anchor and retain the complete fixed graph without reading source bytes."""
    _required_platform_semantics()
    session = _CaptureSession(context, application, context.generation_identity)
    root_path = context.canonical_root
    try:
        for index, (parent_index, name, kind, role) in enumerate(_GRAPH):
            if index == 0:
                fd = os.open(root_path, _open_flags(kind))
            else:
                if role == "generation":
                    name = session.generation
                parent = session.entries[parent_index]
                fd = os.open(name, _open_flags(kind), dir_fd=parent.fd)
            entry = _record_entry(session, parent_index, name, kind, role, fd)
            if role == "root" and (entry.identity[0] != context.root_device
                                    or entry.identity[1] != context.root_inode):
                raise _fail("NOT_OBSERVED: repository root differs from registered context")
            if role == "application" and os.fstat(fd).st_ino != os.stat(
                    application._subject_path.name,
                    dir_fd=session.entries[2].fd,
                    follow_symlinks=False,
            ).st_ino:
                raise _fail("NOT_OBSERVED: application binding differs from registered subject")
        _validate_origin_graph(session)
        return session
    except EvidenceDagError as exc:
        session.origin_live = False
        session.refusal_reason = str(exc)
    except (OSError, NotImplementedError, TypeError, ValueError) as exc:
        session.origin_live = False
        session.refusal_reason = f"NOT_OBSERVED: descriptor graph acquisition failed: {type(exc).__name__}"
    if session.refusal_reason is not None:
        try:
            _release_origin_graph(session)
        except EvidenceDagError as cleanup_error:
            session.refusal_reason = f"{session.refusal_reason}; {cleanup_error.reason}"
    return session


def _validate_origin_graph(session: _CaptureSession) -> None:
    if session.released or not session.origin_live or len(session.entries) != len(_GRAPH):
        raise _fail("NOT_OBSERVED: registration-origin descriptor lifetime is unavailable")
    for entry in session.entries:
        if entry.identity is None or entry.stat_snapshot is None:
            session.origin_live = False
            raise _fail(f"NOT_OBSERVED: retained {entry.role} descriptor metadata is unavailable")
        try:
            held = os.fstat(entry.fd)
        except OSError as exc:
            session.origin_live = False
            session.refusal_reason = "NOT_OBSERVED: retained origin descriptor was lost"
            raise _fail(session.refusal_reason) from exc
        if (_identity(held) != entry.identity or held.st_nlink < 1
                or (stat.S_ISDIR(held.st_mode) != (entry.kind == _DIRECTORY))
                or held.st_size != entry.stat_snapshot.st_size
                or held.st_mtime_ns != entry.stat_snapshot.st_mtime_ns):
            raise _fail(f"NOT_OBSERVED: retained {entry.role} object changed")
        if entry.parent_index is not None:
            parent = session.entries[entry.parent_index]
            try:
                current = os.stat(entry.name, dir_fd=parent.fd, follow_symlinks=False)
            except (OSError, NotImplementedError) as exc:
                raise _fail(f"NOT_OBSERVED: current {entry.role} binding is unavailable") from exc
            if (_identity(current) != entry.identity or current.st_nlink < 1
                    or stat.S_ISLNK(current.st_mode)):
                raise _fail(f"NOT_OBSERVED: current {entry.role} binding differs from origin")
    root = session.entries[0]
    try:
        current_root = os.stat(session.context.canonical_root, follow_symlinks=False)
    except (OSError, NotImplementedError) as exc:
        raise _fail("NOT_OBSERVED: repository root binding is unavailable") from exc
    if _identity(current_root) != root.identity or stat.S_ISLNK(current_root.st_mode):
        raise _fail("NOT_OBSERVED: repository root binding differs from origin")


def _release_origin_graph(session: _CaptureSession) -> None:
    if session.released:
        return
    if session.release_attempted:
        raise _fail(session.refusal_reason or "NOT_OBSERVED: descriptor cleanup remains unresolved")
    session.release_attempted = True
    first_error = None
    unresolved = set()
    for entry in reversed(session.entries):
        try:
            os.close(entry.fd)
        except OSError as exc:
            first_error = first_error or exc
            unresolved.add(entry.index)
    if first_error is None:
        session.entries.clear()
        session.role_fds.clear()
    else:
        session.entries[:] = [entry for entry in session.entries if entry.index in unresolved]
        session.role_fds = {
            role: fd for role, fd in session.role_fds.items()
            if any(entry.fd == fd for entry in session.entries)
        }
    session.released = first_error is None
    session.origin_live = False
    if first_error is not None:
        session.refusal_reason = "NOT_OBSERVED: descriptor cleanup failed"
        raise _fail(session.refusal_reason) from first_error
