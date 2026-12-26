"""Private filesystem custody and artifact lifecycle helpers for the persistent index."""
from __future__ import annotations

import ctypes
import errno
import json
import os
import stat
import sys
from pathlib import Path
from typing import Callable, Protocol

from persistent_local_index.model_space import (
    GenerationSpec,
    _V2_MANIFEST_WRITE_PERMIT,
    load_manifest,
    validate_manifest_compatibility,
    write_manifest,
)


class _GenerationPathsLike(Protocol):
    root: Path
    manifest: Path
    database: Path
    vectors: Path
    staging: Path


def _reject_acl_fd(fd: int, label: str, *, directory: bool) -> None:
    """Refuse ACL-bearing custody objects; fail closed when inspection is unclear."""
    if sys.platform == "darwin":
        _reject_darwin_acl_fd(fd, label)
        return
    if sys.platform.startswith("linux"):
        _reject_linux_acl_fd(fd, label, directory=directory)
        return
    raise ValueError(f"INDEX_ACL_INSPECTION_UNAVAILABLE:{label}:UNSUPPORTED_PLATFORM")


def _reject_darwin_acl_fd(fd: int, label: str) -> None:
    libc = ctypes.CDLL(None, use_errno=True)
    try:
        get_acl = libc.acl_get_fd_np
        free_acl = libc.acl_free
    except AttributeError as exc:
        raise ValueError(f"INDEX_ACL_INSPECTION_UNAVAILABLE:{label}") from exc
    get_acl.argtypes = (ctypes.c_int, ctypes.c_int)
    get_acl.restype = ctypes.c_void_p
    free_acl.argtypes = (ctypes.c_void_p,)
    free_acl.restype = ctypes.c_int
    ctypes.set_errno(0)
    acl = get_acl(fd, 0x100)  # ACL_TYPE_EXTENDED from Darwin <sys/acl.h>.
    call_errno = ctypes.get_errno()
    if acl:
        try:
            raise ValueError(f"INDEX_ACL_PRESENT:{label}")
        finally:
            if free_acl(acl) != 0:
                raise ValueError(f"INDEX_ACL_INSPECTION_UNAVAILABLE:{label}:ACL_FREE")
    if call_errno != errno.ENOENT:
        raise ValueError(f"INDEX_ACL_INSPECTION_UNAVAILABLE:{label}:{call_errno}")


def _reject_linux_acl_fd(fd: int, label: str, *, directory: bool) -> None:
    getxattr = getattr(os, "getxattr", None)
    if getxattr is None:
        raise ValueError(f"INDEX_ACL_INSPECTION_UNAVAILABLE:{label}:GETXATTR")
    names = ["system.posix_acl_access"]
    if directory:
        names.append("system.posix_acl_default")
    absent = {getattr(errno, "ENODATA", -1), getattr(errno, "ENOATTR", -2)}
    for name in names:
        try:
            getxattr(fd, name)
        except OSError as exc:
            if exc.errno in absent:
                continue
            raise ValueError(
                f"INDEX_ACL_INSPECTION_UNAVAILABLE:{label}:{name}:{exc.errno}"
            ) from exc
        raise ValueError(f"INDEX_ACL_PRESENT:{label}:{name}")


def _directory_flags() -> int:
    return (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )


def _validate_directory_fd(fd: int, label: str) -> os.stat_result:
    result = os.fstat(fd)
    if not stat.S_ISDIR(result.st_mode):
        raise ValueError(f"INDEX_DIRECTORY_UNSAFE:{label}:NOT_DIRECTORY")
    _reject_acl_fd(fd, label, directory=True)
    if result.st_uid != os.geteuid() or result.st_mode & 0o022:
        raise ValueError(f"INDEX_DIRECTORY_UNSAFE:{label}:CUSTODY")
    return result


def _validate_ancestor_fd(fd: int, label: str) -> os.stat_result:
    """Require a namespace ancestor with no lower-trust rename authority.

    Root-owned, non-writable system directories and effective-user-owned
    non-writable directories are accepted. A root-owned sticky directory (for
    example Darwin's canonical temporary directory) is also accepted. POSIX
    mode bits do not establish the full effective ACL on Darwin; the security
    claim is therefore limited to the mode/ownership policy checked here.
    """
    result = os.fstat(fd)
    if not stat.S_ISDIR(result.st_mode):
        raise ValueError(f"INDEX_DIRECTORY_UNSAFE:{label}:NOT_DIRECTORY")
    _reject_acl_fd(fd, label, directory=True)
    if result.st_uid not in (0, os.geteuid()):
        raise ValueError(f"INDEX_DIRECTORY_UNSAFE:{label}:ANCESTOR_CUSTODY")
    writable = result.st_mode & 0o022
    sticky_system = result.st_uid == 0 and bool(result.st_mode & stat.S_ISVTX)
    if writable and not sticky_system:
        raise ValueError(f"INDEX_DIRECTORY_UNSAFE:{label}:ANCESTOR_CUSTODY")
    return result


def _require_generation_identity(
    generations_fd: int, generation_fd: int, generation_name: str,
    expected: os.stat_result,
) -> None:
    opened = os.fstat(generation_fd)
    try:
        named = os.stat(generation_name, dir_fd=generations_fd, follow_symlinks=False)
    except OSError as exc:
        raise ValueError("GENERATION_CHANGED_DURING_INITIALIZATION") from exc
    if ((opened.st_dev, opened.st_ino) != (expected.st_dev, expected.st_ino)
            or (named.st_dev, named.st_ino) != (expected.st_dev, expected.st_ino)
            or not stat.S_ISDIR(named.st_mode)):
        raise ValueError("GENERATION_CHANGED_DURING_INITIALIZATION")


def _open_directory_child(parent_fd: int, name: str, *, create: bool) -> int:
    flags = _directory_flags()
    try:
        return os.open(name, flags, dir_fd=parent_fd)
    except FileNotFoundError:
        if not create:
            raise ValueError(f"INDEX_DIRECTORY_MISSING:{name}")
        try:
            os.mkdir(name, 0o700, dir_fd=parent_fd)
        except FileExistsError:
            pass
        try:
            return os.open(name, flags, dir_fd=parent_fd)
        except OSError as exc:
            raise ValueError(f"INDEX_DIRECTORY_UNSAFE:{name}:{exc.errno}") from exc
    except OSError as exc:
        raise ValueError(f"INDEX_DIRECTORY_UNSAFE:{name}:{exc.errno}") from exc


def _ensure_generation_directory(
    generations_fd: int, name: str, *, before_create: Callable[[], None]
) -> tuple[int, bool, os.stat_result]:
    """Open one generation directory, creating it only after caller checks."""
    try:
        os.stat(name, dir_fd=generations_fd, follow_symlinks=False)
        created = False
    except FileNotFoundError:
        before_create()
        try:
            os.mkdir(name, 0o700, dir_fd=generations_fd)
        except FileExistsError as exc:
            raise ValueError("GENERATION_CHANGED_DURING_CREATE") from exc
        created = True

    generation_fd = _open_directory_child(generations_fd, name, create=False)
    try:
        identity = _validate_directory_fd(generation_fd, name)
        return generation_fd, created, identity
    except BaseException:
        os.close(generation_fd)
        raise


def _open_index_root(index_root: Path, *, create: bool) -> tuple[int, Path]:
    """Canonicalize the explicitly selected root, then pin each component."""
    index_root = Path(index_root)
    try:
        canonical = index_root.resolve(strict=False)
        expected = None
        if canonical.exists():
            expected = os.stat(canonical, follow_symlinks=False)
    except OSError as exc:
        raise ValueError(f"INDEX_ROOT_UNAVAILABLE:{exc.errno}") from exc

    fd = os.open(os.sep, _directory_flags())
    try:
        for part in canonical.parts[1:]:
            child = _open_directory_child(fd, part, create=create)
            try:
                _validate_ancestor_fd(child, part)
            except BaseException:
                os.close(child)
                raise
            os.close(fd)
            fd = child
        actual = _validate_directory_fd(fd, str(canonical))
        if expected is not None and (actual.st_dev, actual.st_ino) != (expected.st_dev, expected.st_ino):
            raise ValueError("INDEX_ROOT_CHANGED_DURING_OPEN")
        return fd, canonical
    except BaseException:
        os.close(fd)
        raise


def _open_generation_directory(paths: _GenerationPathsLike) -> int:
    if paths.root.parent.name != "generations":
        raise ValueError("GENERATION_PATH_LAYOUT_UNSUPPORTED")
    root_fd, _ = _open_index_root(paths.root.parent.parent, create=False)
    generations_fd = None
    try:
        generations_fd = _open_directory_child(root_fd, "generations", create=False)
        _validate_directory_fd(generations_fd, "generations")
        generation_fd = _open_directory_child(generations_fd, paths.root.name, create=False)
        try:
            _validate_directory_fd(generation_fd, paths.root.name)
            return generation_fd
        except BaseException:
            os.close(generation_fd)
            raise
    finally:
        if generations_fd is not None:
            os.close(generations_fd)
        os.close(root_fd)


def _read_json_at(directory_fd: int, name: str) -> dict[str, object] | None:
    try:
        fd = os.open(name, os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
                     | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
                     dir_fd=directory_fd)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError(f"INDEX_ARTIFACT_UNSAFE:{name}:{exc.errno}") from exc
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_uid != os.geteuid() or info.st_mode & 0o022):
            raise ValueError(f"INDEX_ARTIFACT_UNSAFE:{name}:TYPE_OR_LINKS")
        _reject_acl_fd(fd, name, directory=False)
        with os.fdopen(fd, "rb", closefd=False) as handle:
            value = json.loads(handle.read().decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError(f"MANIFEST_NOT_OBJECT:{name}")
        return value
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"MANIFEST_UNREADABLE:{name}") from exc
    finally:
        os.close(fd)


def _open_vectors_writable(paths: _GenerationPathsLike, *, append: bool = False) -> int:
    directory_fd = _open_generation_directory(paths)
    try:
        flags = (os.O_RDWR | getattr(os, "O_CLOEXEC", 0)
                 | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        if append:
            flags |= os.O_APPEND
        try:
            fd = os.open("vectors.f32", flags, 0o600, dir_fd=directory_fd)
        except FileNotFoundError as exc:
            raise ValueError("VECTOR_ARTIFACT_MISSING") from exc
        except OSError as exc:
            raise ValueError(f"VECTOR_ARTIFACT_UNSAFE:{exc.errno}") from exc
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or info.st_uid != os.geteuid() or info.st_mode & 0o022):
                raise ValueError("VECTOR_ARTIFACT_UNSAFE:TYPE_LINKS_OWNER_OR_MODE")
            _reject_acl_fd(fd, "vectors.f32", directory=False)
        except BaseException:
            os.close(fd)
            raise
        return fd
    finally:
        os.close(directory_fd)


def _create_regular_artifact(directory_fd: int, name: str, mode: int = 0o600) -> None:
    try:
        fd = os.open(
            name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL
            | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0),
            mode,
            dir_fd=directory_fd,
        )
    except FileExistsError as exc:
        raise ValueError(f"INDEX_ARTIFACT_ALREADY_EXISTS:{name}") from exc
    except OSError as exc:
        raise ValueError(f"INDEX_ARTIFACT_UNSAFE:{name}:{exc.errno}") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.geteuid():
            raise ValueError(f"INDEX_ARTIFACT_UNSAFE:{name}:TYPE_LINKS_OR_OWNER")
        _reject_acl_fd(fd, name, directory=False)
    finally:
        os.close(fd)


def _validate_existing_artifact(directory_fd: int, name: str) -> bool:
    """Inspect an existing regular generation artifact through its descriptor.

    The caller has already validated the generation directory as effective-user
    owned, non-group/world-writable and ACL-free. Its private namespace blocks
    lower-trust users from reaching these names; same-UID mutation is outside
    this custody claim. Artifacts are additionally required to be regular,
    singly linked, effective-user owned and ACL-free.
    """
    try:
        fd = os.open(
            name,
            os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
            dir_fd=directory_fd,
        )
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise ValueError(f"INDEX_ARTIFACT_UNSAFE:{name}:{exc.errno}") from exc
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_uid != os.geteuid() or info.st_mode & 0o022):
            raise ValueError(f"INDEX_ARTIFACT_UNSAFE:{name}:TYPE_LINKS_OWNER_OR_MODE")
        _reject_acl_fd(fd, name, directory=False)
        return True
    finally:
        os.close(fd)


def _read_protected_manifest(paths: _GenerationPathsLike) -> dict[str, object]:
    """Read a manifest only after descriptor-based generation and ACL checks."""
    if paths.root.parent.name != "generations":
        return load_manifest(paths.manifest)
    generation_fd = _open_generation_directory(paths)
    try:
        manifest = _read_json_at(generation_fd, "manifest.json")
        if manifest is None:
            raise ValueError("INDEX_ARTIFACT_MISSING:manifest.json")
        return manifest
    finally:
        os.close(generation_fd)


def _validate_generation_id(generation_id: str) -> None:
    """Require the canonical single-component identity emitted by the schema."""
    if (not isinstance(generation_id, str) or len(generation_id) != 64
            or any(char not in "0123456789abcdef" for char in generation_id)):
        raise ValueError("GENERATION_ID_INVALID")


def _validate_resumed_generation(
    generation_fd: int, manifest: dict[str, object] | None, spec: GenerationSpec
) -> None:
    if manifest is None:
        raise ValueError("UNVERIFIED_GENERATION_FOR_RESUME")
    validate_manifest_compatibility(manifest, spec)
    for name in ("vectors.f32", "index.sqlite", "writer.lock"):
        if not _validate_existing_artifact(generation_fd, name):
            raise ValueError(f"UNVERIFIED_GENERATION_ARTIFACT_MISSING:{name}")
    for name in ("thumbs", "staging"):
        child_fd = _open_directory_child(generation_fd, name, create=False)
        try:
            _validate_directory_fd(child_fd, name)
        finally:
            os.close(child_fd)


def _initialize_generation_artifacts(
    generations_fd: int,
    generation_fd: int,
    generation_identity: os.stat_result,
    paths: _GenerationPathsLike,
    spec: GenerationSpec,
    manifest: dict[str, object] | None,
) -> None:
    if manifest is not None:
        raise ValueError("GENERATION_CHANGED_DURING_CREATE")
    for name in ("thumbs", "staging"):
        child_fd = _open_directory_child(generation_fd, name, create=True)
        try:
            _validate_directory_fd(child_fd, name)
        finally:
            os.close(child_fd)
    _require_generation_identity(
        generations_fd, generation_fd, spec.generation_id, generation_identity
    )
    write_manifest(
        paths.manifest,
        spec,
        committed_rows=0,
        _v2_write_permit=(
            _V2_MANIFEST_WRITE_PERMIT if spec.schema_version == 2 else None
        ),
    )
    if not _validate_existing_artifact(generation_fd, "manifest.json"):
        raise ValueError("INDEX_ARTIFACT_UNSAFE:manifest.json:CREATE_NOT_VISIBLE")
    _require_generation_identity(
        generations_fd, generation_fd, spec.generation_id, generation_identity
    )
    for name in ("vectors.f32", "index.sqlite", "writer.lock"):
        _create_regular_artifact(generation_fd, name)


def _write_all(fd: int, payload: bytes) -> None:
    view = memoryview(payload)
    written = 0
    while written < len(view):
        count = os.write(fd, view[written:])
        if count <= 0:
            raise OSError("VECTOR_APPEND_ZERO_WRITE")
        written += count
