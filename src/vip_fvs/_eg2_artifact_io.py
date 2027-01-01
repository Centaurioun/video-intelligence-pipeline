"""Private symlink-safe, O_NOFOLLOW, regular-file I/O helpers for EG2 model artifacts.

Follows the ancestor-symlink rejection, O_RDONLY | O_NOFOLLOW | O_NONBLOCK open,
and os.fstat(S_ISREG) verification pattern established in ``_preview_auth_io.py``.
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import stat
from pathlib import Path

from ._preview_auth_io import reject_symlink_ancestors

_READ_CHUNK_BYTES = 1024 * 1024
_OPEN_ERRNO_CODES: dict[int, str] = {
    errno.ELOOP: "EG2_ARTIFACT_SYMLINK",
    errno.EISDIR: "EG2_ARTIFACT_NOT_REGULAR_FILE",
}


def _close_fd_safely(fd: int) -> None:
    if fd >= 0:
        os.close(fd)


def _assert_regular_fd(fd: int, *, rel_label: str) -> None:
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode):
        raise ValueError(f"EG2_ARTIFACT_NOT_REGULAR_FILE:{rel_label}")


def _lstat_model_root(root: Path) -> os.stat_result:
    try:
        return os.lstat(root)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"EG2_MODEL_ROOT_NOT_FOUND:{root}") from exc
    except OSError as exc:
        raise ValueError(f"EG2_MODEL_ROOT_UNREADABLE:{root}") from exc


def _assert_not_symlink_root(root: Path, st_mode: int) -> None:
    if stat.S_ISLNK(st_mode):
        raise ValueError(f"EG2_MODEL_ROOT_SYMLINK:{root}")


def _assert_is_directory_root(root: Path, st_mode: int) -> None:
    if not stat.S_ISDIR(st_mode):
        raise FileNotFoundError(f"EG2_MODEL_ROOT_NOT_FOUND:{root}")


def validate_eg2_model_root(model_root: str | Path) -> Path:
    """Reject symlink ancestors/root and verify ``model_root`` is a real directory."""
    root = Path(model_root)
    reject_symlink_ancestors(root, label="EG2 model root", allow_missing=True)
    info = _lstat_model_root(root)
    _assert_not_symlink_root(root, info.st_mode)
    _assert_is_directory_root(root, info.st_mode)
    return root


def _map_open_error(exc: OSError, *, rel_label: str) -> None:
    code = _OPEN_ERRNO_CODES.get(exc.errno, "EG2_ARTIFACT_OPEN_FAILED")
    raise ValueError(f"{code}:{rel_label}") from exc


def _open_raw_nofollow(target: Path, *, rel_label: str) -> int:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        return os.open(os.fspath(target), flags)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"EG2_ARTIFACT_MISSING:{rel_label}") from exc
    except OSError as exc:
        _map_open_error(exc, rel_label=rel_label)
        raise AssertionError("unreachable") from exc


def _verify_regular_fd_or_close(fd: int, *, rel_label: str) -> int:
    try:
        _assert_regular_fd(fd, rel_label=rel_label)
    except Exception:
        _close_fd_safely(fd)
        raise
    return fd


def open_eg2_regular_nofollow(target: Path, *, rel_label: str) -> int:
    """Reject symlink ancestors, open ``target`` without following symlinks, and verify S_ISREG."""
    reject_symlink_ancestors(target, label=f"EG2 artifact {rel_label}", allow_missing=True)
    fd = _open_raw_nofollow(target, rel_label=rel_label)
    return _verify_regular_fd_or_close(fd, rel_label=rel_label)


def sha256_eg2_regular_file(target: Path, *, rel_label: str) -> str:
    """Stream SHA-256 of a verified regular EG2 artifact without following symlinks."""
    fd = open_eg2_regular_nofollow(target, rel_label=rel_label)
    try:
        digest = hashlib.sha256()
        with os.fdopen(fd, "rb") as stream:
            fd = -1
            for chunk in iter(lambda: stream.read(_READ_CHUNK_BYTES), b""):
                digest.update(chunk)
        return digest.hexdigest()
    finally:
        _close_fd_safely(fd)


def read_eg2_regular_file_bytes(target: Path, *, rel_label: str) -> bytes:
    """Read all bytes of a verified regular EG2 artifact without following symlinks."""
    fd = open_eg2_regular_nofollow(target, rel_label=rel_label)
    try:
        with os.fdopen(fd, "rb") as stream:
            fd = -1
            return stream.read()
    finally:
        _close_fd_safely(fd)


def _assert_not_symlink_subdir(subdir: Path, rel: str) -> None:
    info = os.lstat(subdir)
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"EG2_DIRECT_MODALITY_TOKENIZER_SYMLINK:{rel}")


def _assert_not_tokenizer_dirname(dirname: str, rel: str, tokenizer_names: frozenset[str]) -> None:
    if dirname in tokenizer_names:
        raise ValueError(f"EG2_ARTIFACT_NOT_REGULAR_FILE:{rel}")


def _check_subdir_entry(
    root: Path,
    dirpath: Path,
    dirname: str,
    tokenizer_names: frozenset[str],
) -> None:
    subdir = dirpath / dirname
    rel = subdir.relative_to(root).as_posix()
    _assert_not_symlink_subdir(subdir, rel)
    _assert_not_tokenizer_dirname(dirname, rel, tokenizer_names)


def _reject_symlink_subdirectories(
    root: Path,
    dirpath: Path,
    dirnames: list[str],
    tokenizer_names: frozenset[str],
) -> None:
    for dirname in sorted(dirnames):
        _check_subdir_entry(root, dirpath, dirname, tokenizer_names)


def _collect_dir_tokenizers(
    root: Path,
    dirpath: Path,
    filenames: list[str],
    tokenizer_names: frozenset[str],
) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    for filename in sorted(filenames):
        if filename not in tokenizer_names:
            continue
        target = dirpath / filename
        rel = target.relative_to(root).as_posix()
        found.append({"path": rel, "sha256": sha256_eg2_regular_file(target, rel_label=rel)})
    return found


def _raise_tokenizer_scan_error(exc: OSError) -> None:
    raise ValueError("EG2_DIRECT_MODALITY_TOKENIZER_INVENTORY_UNREADABLE") from exc


def _collect_tokenizer_entries(
    root: Path,
    tokenizer_names: frozenset[str],
) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for raw_dirpath, dirnames, filenames in os.walk(root, followlinks=False, onerror=_raise_tokenizer_scan_error):
        dirpath = Path(raw_dirpath)
        _reject_symlink_subdirectories(root, dirpath, dirnames, tokenizer_names)
        entries.extend(_collect_dir_tokenizers(root, dirpath, filenames, tokenizer_names))
    # Match the qualification inventory's component-wise sorted(Path) order.
    entries.sort(key=lambda item: Path(item["path"]))
    return entries


def compute_direct_modality_tokenizer_digest(
    model_root: str | Path,
    tokenizer_names: frozenset[str],
) -> str:
    """Compute canonical SHA-256 over all verified regular tokenizer files under ``model_root``."""
    root = validate_eg2_model_root(model_root)
    entries = _collect_tokenizer_entries(root, tokenizer_names)
    if not entries:
        raise ValueError("EG2_DIRECT_MODALITY_TOKENIZER_INVENTORY_MISSING")
    payload = json.dumps(
        entries,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
