"""Shared nofollow and single-link filesystem guards for v2 generation paths."""
from __future__ import annotations

import errno
import json
import os
import sqlite3
import stat
from pathlib import Path

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.storage import GenerationPaths

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)


def _assert_dir_mode(info: os.stat_result, path: Path, code: str) -> None:
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"INDEX_NOT_DIRECTORY:{code}:{path}")


def _assert_regular_mode(info: os.stat_result, path: Path, code: str) -> None:
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"INDEX_NOT_REGULAR:{code}:{path}")
    if info.st_nlink != 1:
        raise ValueError(f"INDEX_HARDLINK_REFUSED:{code}:{path}")


def _lstat_optional(path: Path, code: str, kind: str) -> os.stat_result | None:
    if "\x00" in os.fspath(path):
        raise ValueError(f"INDEX_PATH_NUL_REFUSED:{code}")
    try:
        return path.lstat()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError(f"INDEX_{kind}_UNREADABLE:{code}:{path}") from exc


def _lstat_required(path: Path, code: str, kind: str) -> os.stat_result:
    info = _lstat_optional(path, code, kind)
    if info is None:
        raise ValueError(f"INDEX_{kind}_MISSING:{code}:{path}")
    return info


def _assert_no_symlink_dir(path: Path, code: str) -> None:
    _assert_dir_mode(_lstat_required(path, code, "DIR"), path, code)


def _assert_optional_no_symlink_dir(path: Path, code: str) -> None:
    info = _lstat_optional(path, code, "DIR")
    if info is not None:
        _assert_dir_mode(info, path, code)


def _assert_regular_single_link(path: Path, code: str) -> os.stat_result:
    info = _lstat_required(path, code, "FILE")
    _assert_regular_mode(info, path, code)
    return info


def _assert_optional_regular_single_link(path: Path, code: str) -> None:
    info = _lstat_optional(path, code, "FILE")
    if info is not None:
        _assert_regular_mode(info, path, code)


def _assert_same_inode(
    actual: os.stat_result, expected: os.stat_result, code: str, path: Path
) -> None:
    if (actual.st_dev, actual.st_ino) != (expected.st_dev, expected.st_ino):
        raise ValueError(f"INDEX_FILE_IDENTITY_CHANGED:{code}:{path}")


def _open_child_fd(parent_fd: int, path: Path, code: str) -> int:
    try:
        return os.open(
            path.name,
            os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC,
            dir_fd=parent_fd,
        )
    except OSError as exc:
        if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
            raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}") from exc
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc


def _open_fd_in_verified_parent(path: Path, code: str) -> int:
    _assert_no_symlink_dir(path.parent, f"{code}_PARENT")
    try:
        resolved_parent = path.parent.resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"INDEX_PARENT_UNREADABLE:{code}:{path}") from exc
    parent_fd = os.open(
        os.fspath(resolved_parent),
        os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
    )
    try:
        return _open_child_fd(parent_fd, path, code)
    finally:
        os.close(parent_fd)


def _open_readonly_binary_nofollow(path: Path, code: str):
    expected_lstat = _assert_regular_single_link(path, code)
    fd = _open_fd_in_verified_parent(path, code)
    try:
        finfo = os.fstat(fd)
        _assert_regular_mode(finfo, path, code)
        _assert_same_inode(finfo, expected_lstat, code, path)
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def _parse_manifest_bytes(raw: bytes, name: str) -> dict[str, object]:
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise ValueError(f"MANIFEST_UNREADABLE:{name}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"MANIFEST_NOT_OBJECT:{name}")
    if not isinstance(payload.get("space"), dict):
        raise ValueError("MANIFEST_SPACE_NOT_OBJECT")
    return payload


def _require_existing_lstat(path: Path, missing_error: str) -> None:
    try:
        path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(missing_error) from exc


def _load_manifest_nofollow(path: Path) -> dict[str, object]:
    """Load and structurally validate a generation manifest without following links."""
    path = Path(path)
    _require_existing_lstat(path, f"MANIFEST_MISSING:{path}")
    with _open_readonly_binary_nofollow(path, "MANIFEST") as fh:
        raw = fh.read()
    return _parse_manifest_bytes(raw, path.name)


def _configure_ro_connection(
    conn: sqlite3.Connection, db_path: Path, probe_stat: os.stat_result
) -> sqlite3.Connection:
    try:
        after_lstat = _assert_regular_single_link(db_path, "DATABASE")
        _assert_same_inode(after_lstat, probe_stat, "DATABASE", db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA query_only=ON")
        return conn
    except BaseException:
        conn.close()
        raise


def _connect_db_ro_guarded(
    generation: GenerationPaths, *, immutable: bool = False
) -> sqlite3.Connection:
    _assert_no_symlink_dir(generation.root, "GENERATION_ROOT")
    _assert_optional_regular_single_link(Path(f"{generation.database}-wal"), "DATABASE_WAL")
    _assert_optional_regular_single_link(Path(f"{generation.database}-shm"), "DATABASE_SHM")
    with _open_readonly_binary_nofollow(generation.database, "DATABASE") as probe:
        probe_stat = os.fstat(probe.fileno())
        resolved_db = generation.database.resolve(strict=True)
        _assert_same_inode(resolved_db.stat(), probe_stat, "DATABASE", generation.database)
        suffix = "&immutable=1" if immutable else ""
        conn = sqlite3.connect(f"{resolved_db.as_uri()}?mode=ro{suffix}", uri=True, isolation_level=None)
        return _configure_ro_connection(conn, generation.database, probe_stat)


def _validate_provenance_dir_links(generation_root: Path) -> None:
    provenance_dir = generation_root / "provenance"
    _assert_optional_no_symlink_dir(provenance_dir, "PROVENANCE_DIR")
    _assert_optional_no_symlink_dir(provenance_dir / "receipts", "PROVENANCE_RECEIPTS_DIR")
    _assert_optional_no_symlink_dir(provenance_dir / "attestations", "PROVENANCE_ATTESTATIONS_DIR")


def _generation_paths_for_spec(generations_dir: Path, live_spec: GenerationSpec) -> GenerationPaths:
    generation_root = generations_dir / live_spec.generation_id
    return GenerationPaths(
        root=generation_root,
        manifest=generation_root / "manifest.json",
        database=generation_root / "index.sqlite",
        vectors=generation_root / "vectors.f32",
        thumbs=generation_root / "thumbs",
        staging=generation_root / "staging",
        lock=generation_root / "writer.lock",
    )


def _validate_generation_files(generation: GenerationPaths) -> None:
    targets = (
        (generation.manifest, "MANIFEST"),
        (generation.database, "DATABASE"),
        (Path(f"{generation.database}-wal"), "DATABASE_WAL"),
        (Path(f"{generation.database}-shm"), "DATABASE_SHM"),
        (generation.vectors, "VECTORS"),
        (generation.lock, "WRITER_LOCK"),
    )
    for target, code in targets:
        _assert_optional_regular_single_link(target, code)
    _assert_optional_no_symlink_dir(generation.thumbs, "THUMBS_DIR")
    _validate_provenance_dir_links(generation.root)


def _validate_generation_tree_links(
    index_root: Path, live_spec: GenerationSpec, *, allow_missing_root: bool = False
) -> GenerationPaths:
    index_root = Path(index_root)
    root_guard = _assert_optional_no_symlink_dir if allow_missing_root else _assert_no_symlink_dir
    root_guard(index_root, "INDEX_ROOT")
    generations_dir = index_root / "generations"
    _assert_optional_no_symlink_dir(generations_dir, "GENERATIONS_DIR")
    _assert_optional_regular_single_link(generations_dir / ".creation.lock", "CREATION_LOCK")
    generation = _generation_paths_for_spec(generations_dir, live_spec)
    gen_info = _lstat_optional(generation.root, "GENERATION_ROOT", "DIR")
    if gen_info is None:
        return generation
    _assert_dir_mode(gen_info, generation.root, "GENERATION_ROOT")
    _validate_generation_files(generation)
    return generation


def _assert_no_wal_sidecars(database: Path) -> None:
    for suffix, code in (("-wal", "DATABASE_WAL"), ("-shm", "DATABASE_SHM")):
        sidecar = Path(f"{database}{suffix}")
        _assert_optional_regular_single_link(sidecar, code)
        if sidecar.exists():
            raise ValueError("PROVENANCE_SQLITE_WAL_AMBIGUOUS")


def _guarded_vector_size(vectors_path: Path) -> int:
    info = _lstat_optional(vectors_path, "VECTORS", "FILE")
    if info is None:
        return 0
    _assert_regular_mode(info, vectors_path, "VECTORS")
    return info.st_size


def _read_provenance_record(
    paths: GenerationPaths, record_path: Path, code: str, missing_error: str
) -> tuple[bytes, object]:
    _assert_no_symlink_dir(paths.root, "GENERATION_ROOT")
    _validate_provenance_dir_links(paths.root)
    _require_existing_lstat(record_path, missing_error)
    with _open_readonly_binary_nofollow(record_path, code) as stream:
        raw = stream.read()
    try:
        return raw, json.loads(raw)
    except (UnicodeDecodeError, ValueError) as exc:
        raise ValueError(missing_error) from exc


def _validate_review_write_links(paths: GenerationPaths) -> Path:
    root_lock_path = paths.root.parent / ".creation.lock"
    _assert_no_symlink_dir(paths.root.parent, "GENERATIONS_DIR")
    _assert_no_symlink_dir(paths.root, "GENERATION_ROOT")
    _assert_optional_regular_single_link(root_lock_path, "CREATION_LOCK")
    _assert_optional_regular_single_link(paths.lock, "WRITER_LOCK")
    _validate_provenance_dir_links(paths.root)
    return root_lock_path
