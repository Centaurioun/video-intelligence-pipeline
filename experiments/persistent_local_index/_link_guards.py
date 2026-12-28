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


def _reject_nul_path(path: Path, code: str) -> None:
    if "\x00" in os.fspath(path):
        raise ValueError(f"INDEX_PATH_NUL_REFUSED:{code}")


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


def _assert_no_symlink_dir(path: Path, code: str) -> None:
    _reject_nul_path(path, code)
    try:
        info = path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"INDEX_DIR_MISSING:{code}:{path}") from exc
    except OSError as exc:
        raise ValueError(f"INDEX_DIR_UNREADABLE:{code}:{path}") from exc
    _assert_dir_mode(info, path, code)


def _assert_optional_no_symlink_dir(path: Path, code: str) -> None:
    _reject_nul_path(path, code)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError(f"INDEX_DIR_UNREADABLE:{code}:{path}") from exc
    _assert_dir_mode(info, path, code)


def _assert_regular_single_link(path: Path, code: str) -> os.stat_result:
    _reject_nul_path(path, code)
    try:
        info = path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"INDEX_FILE_MISSING:{code}:{path}") from exc
    except OSError as exc:
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    _assert_regular_mode(info, path, code)
    return info


def _assert_optional_regular_single_link(path: Path, code: str) -> None:
    _reject_nul_path(path, code)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    _assert_regular_mode(info, path, code)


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
        return os.open(
            path.name,
            os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC,
            dir_fd=parent_fd,
        )
    except OSError as exc:
        if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
            raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}") from exc
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    finally:
        os.close(parent_fd)


def _open_readonly_binary_nofollow(path: Path, code: str):
    expected_lstat = _assert_regular_single_link(path, code)
    fd = _open_fd_in_verified_parent(path, code)
    try:
        finfo = os.fstat(fd)
        _assert_regular_mode(finfo, path, code)
        if (finfo.st_dev, finfo.st_ino) != (expected_lstat.st_dev, expected_lstat.st_ino):
            raise ValueError(f"INDEX_FILE_IDENTITY_CHANGED:{code}:{path}")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def _load_manifest_nofollow(path: Path) -> dict[str, object]:
    """Load and structurally validate a generation manifest without following links."""
    path = Path(path)
    try:
        path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"MANIFEST_MISSING:{path}") from exc
    with _open_readonly_binary_nofollow(path, "MANIFEST") as fh:
        raw = fh.read()
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise ValueError(f"MANIFEST_UNREADABLE:{path.name}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"MANIFEST_NOT_OBJECT:{path.name}")
    if not isinstance(payload.get("space"), dict):
        raise ValueError("MANIFEST_SPACE_NOT_OBJECT")
    return payload


def _connect_db_ro_guarded(
    generation: GenerationPaths, *, immutable: bool = False
) -> sqlite3.Connection:
    _assert_no_symlink_dir(generation.root, "GENERATION_ROOT")
    _assert_optional_regular_single_link(Path(f"{generation.database}-wal"), "DATABASE_WAL")
    _assert_optional_regular_single_link(Path(f"{generation.database}-shm"), "DATABASE_SHM")
    with _open_readonly_binary_nofollow(generation.database, "DATABASE") as probe:
        probe_stat = os.fstat(probe.fileno())
        resolved_db = generation.database.resolve(strict=True)
        resolved_stat = resolved_db.stat()
        if (resolved_stat.st_dev, resolved_stat.st_ino) != (probe_stat.st_dev, probe_stat.st_ino):
            raise ValueError(f"INDEX_FILE_IDENTITY_CHANGED:DATABASE:{generation.database}")
        uri = f"{resolved_db.as_uri()}?mode=ro" + ("&immutable=1" if immutable else "")
        conn = sqlite3.connect(uri, uri=True, isolation_level=None)
        try:
            after_lstat = _assert_regular_single_link(generation.database, "DATABASE")
            if (after_lstat.st_dev, after_lstat.st_ino) != (probe_stat.st_dev, probe_stat.st_ino):
                raise ValueError(f"INDEX_FILE_IDENTITY_CHANGED:DATABASE:{generation.database}")
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA query_only=ON")
            return conn
        except BaseException:
            conn.close()
            raise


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


def _validate_generation_tree_links(
    index_root: Path, live_spec: GenerationSpec, *, allow_missing_root: bool = False
) -> GenerationPaths:
    index_root = Path(index_root)
    if allow_missing_root:
        _assert_optional_no_symlink_dir(index_root, "INDEX_ROOT")
    else:
        _assert_no_symlink_dir(index_root, "INDEX_ROOT")
    generations_dir = index_root / "generations"
    _assert_optional_no_symlink_dir(generations_dir, "GENERATIONS_DIR")
    _assert_optional_regular_single_link(generations_dir / ".creation.lock", "CREATION_LOCK")
    generation = _generation_paths_for_spec(generations_dir, live_spec)
    try:
        gen_info = generation.root.lstat()
    except FileNotFoundError:
        return generation
    except OSError as exc:
        raise ValueError(f"INDEX_DIR_UNREADABLE:GENERATION_ROOT:{generation.root}") from exc
    _assert_dir_mode(gen_info, generation.root, "GENERATION_ROOT")
    _assert_optional_regular_single_link(generation.manifest, "MANIFEST")
    _assert_optional_regular_single_link(generation.database, "DATABASE")
    _assert_optional_regular_single_link(Path(f"{generation.database}-wal"), "DATABASE_WAL")
    _assert_optional_regular_single_link(Path(f"{generation.database}-shm"), "DATABASE_SHM")
    _assert_optional_regular_single_link(generation.vectors, "VECTORS")
    _assert_optional_regular_single_link(generation.lock, "WRITER_LOCK")
    _assert_optional_no_symlink_dir(generation.thumbs, "THUMBS_DIR")
    _validate_provenance_dir_links(generation.root)
    return generation


def _assert_no_wal_sidecars(database: Path) -> None:
    for suffix, code in (("-wal", "DATABASE_WAL"), ("-shm", "DATABASE_SHM")):
        sidecar = Path(f"{database}{suffix}")
        _assert_optional_regular_single_link(sidecar, code)
        if sidecar.exists():
            raise ValueError("PROVENANCE_SQLITE_WAL_AMBIGUOUS")


def _guarded_vector_size(vectors_path: Path) -> int:
    try:
        vectors_path.lstat()
    except FileNotFoundError:
        return 0
    return _assert_regular_single_link(vectors_path, "VECTORS").st_size


def _read_provenance_record(
    paths: GenerationPaths, record_path: Path, code: str, missing_error: str
) -> tuple[bytes, object]:
    _assert_no_symlink_dir(paths.root, "GENERATION_ROOT")
    _validate_provenance_dir_links(paths.root)
    try:
        record_path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(missing_error) from exc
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
