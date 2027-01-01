"""Verified LaunchAgent config, strict plist validation, and atomic 0o600 writes."""
from __future__ import annotations

from dataclasses import dataclass
import errno
import hashlib
import json
import os
from pathlib import Path
import plistlib
import stat
import sys
import uuid

_MAX_PLIST_BYTES = 1 << 20
_LAUNCH_WRAPPER = (
    "import runpy, sys; "
    "sys.path[:0] = sys.argv[1:3]; "
    "sys.argv = ['vip_fvs.portable_backup', *sys.argv[3:]]; "
    "runpy.run_module('vip_fvs.portable_backup', run_name='__main__', alter_sys=True)"
)


@dataclass(frozen=True)
class AgentSpec:
    label: str
    workspace: Path
    vault: Path
    state: Path
    key: Path


def _check_stat(info: os.stat_result, *, is_dir: bool, require_private: bool) -> None:
    valid_type = stat.S_ISDIR(info.st_mode) if is_dir else stat.S_ISREG(info.st_mode)
    if not valid_type:
        raise ValueError("NOT_A_DIRECTORY" if is_dir else "NOT_A_REGULAR_FILE")
    mask = 0o077 if require_private else 0o022
    if info.st_uid != os.getuid() or (info.st_mode & mask):
        raise PermissionError("NON_PRIVATE_PATH")


def check_directory_fd(fd: int, *, require_private: bool = True) -> None:
    """Verify an already-opened directory fd is owned by current UID with safe mode."""
    _check_stat(os.fstat(fd), is_dir=True, require_private=require_private)


def check_directory(path: Path, *, require_private: bool = True) -> None:
    """Verify path is a real non-symlink directory owned by current UID."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
    try:
        check_directory_fd(fd, require_private=require_private)
    finally:
        os.close(fd)


def check_regular_file(
    path: Path, *, require_private: bool = True, dir_fd: int | None = None
) -> None:
    """Verify path is a real non-symlink regular file without reading its contents."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dir_fd)
    try:
        _check_stat(os.fstat(fd), is_dir=False, require_private=require_private)
    finally:
        os.close(fd)


def read_regular_file(
    path: Path, *, require_private: bool = False, max_bytes: int = _MAX_PLIST_BYTES
) -> bytes:
    """Read a regular non-symlink file owned by the current UID."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        _check_stat(os.fstat(stream.fileno()), is_dir=False, require_private=require_private)
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("FILE_TOO_LARGE")
    return data


def _is_single_basename(name: object) -> bool:
    return (
        isinstance(name, str)
        and bool(name)
        and "/" not in name
        and "\\" not in name
        and name not in (".", "..")
    )


def _parse_pin_payload(pin: object) -> tuple[str, str]:
    if not isinstance(pin, dict):
        raise RuntimeError("STORAGE_RELEASE_MISMATCH")
    directory, digest = pin.get("directory"), pin.get("sha256")
    if not _is_single_basename(directory) or not isinstance(digest, str):
        raise RuntimeError("STORAGE_RELEASE_MISMATCH")
    return directory, digest


def _read_release_pin(workspace: Path, pin_path: Path | None) -> tuple[str, str]:
    target = workspace / "storage/release.json" if pin_path is None else Path(pin_path)
    try:
        pin = json.loads(read_regular_file(target, require_private=False))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError("STORAGE_RELEASE_MISMATCH") from exc
    return _parse_pin_payload(pin)


def _resolve_release_dir(workspace: Path, directory: str, expected_sha: str) -> Path:
    try:
        releases = (workspace / "runtime/releases").resolve(strict=True)
        candidate = releases / directory
        release = candidate.resolve(strict=True)
        manifest_bytes = read_regular_file(release / "release-manifest.json")
    except (OSError, ValueError) as exc:
        raise RuntimeError("STORAGE_RELEASE_MISMATCH") from exc
    actual_sha = hashlib.sha256(manifest_bytes).hexdigest()
    if candidate.is_symlink() or release.parent != releases or actual_sha != expected_sha:
        raise RuntimeError("STORAGE_RELEASE_MISMATCH")
    return release


def _load_resolved_release(workspace: Path, release: Path):
    launchers = str(release / "launchers")
    if launchers not in sys.path:
        sys.path.insert(0, launchers)
    try:
        from vip_runtime.runtime_release import resolve_release
        return resolve_release(workspace, release)
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        raise RuntimeError("STORAGE_RELEASE_MISMATCH") from exc


def verify_pinned_release(workspace: Path, pin_path: Path | None = None):
    """Verify release.json against release-manifest.json, resolve_release(), and sys.executable."""
    directory, expected_sha = _read_release_pin(workspace, pin_path)
    release = _resolve_release_dir(workspace, directory, expected_sha)
    server = _load_resolved_release(workspace, release)
    if server.python_executable != Path(sys.executable):
        raise RuntimeError("STORAGE_INTERPRETER_MISMATCH")
    return server


def build_agent_config(server, spec: AgentSpec) -> dict[str, object]:
    """Build canonical isolated LaunchAgent configuration pinned to a verified release."""
    app_path = server.application_path
    return {
        "Label": spec.label,
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 60,
        "WorkingDirectory": str(app_path),
        "ProcessType": "Background",
        "Umask": 0o077,
        "ProgramArguments": [
            str(server.python_executable),
            "-I",
            "-B",
            "-u",
            "-c",
            _LAUNCH_WRAPPER,
            str(app_path / "src"),
            str(app_path / "experiments"),
            "--vault",
            str(spec.vault),
            "watch",
            "--state",
            str(spec.state),
            "--key",
            str(spec.key),
        ],
        "EnvironmentVariables": {
            "VIP_WORKSPACE": str(spec.workspace),
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "DO_NOT_TRACK": "1",
            "TOKENIZERS_PARALLELISM": "false",
        },
    }


def _matches_expected_config(config: object, expected: dict[str, object]) -> bool:
    if not isinstance(config, dict):
        return False
    return (
        config.get("Label") == expected["Label"]
        and config.get("ProgramArguments") == expected["ProgramArguments"]
        and config.get("EnvironmentVariables") == expected["EnvironmentVariables"]
    )


def _parse_agent_plist(raw: bytes) -> object:
    try:
        return plistlib.loads(raw)
    except (plistlib.InvalidFileException, ValueError, TypeError) as exc:
        raise ValueError("INVALID_AGENT") from exc


def _read_optional_agent(path: Path) -> bytes | None:
    try:
        return read_regular_file(path, require_private=True)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise ValueError("INVALID_AGENT") from exc


def validate_existing_agent(path: Path, expected: dict[str, object]) -> bool:
    """Validate an existing LaunchAgent plist with O_NOFOLLOW, UID, mode, and config checks."""
    raw = _read_optional_agent(path)
    if raw is None:
        return False
    if not _matches_expected_config(_parse_agent_plist(raw), expected):
        raise ValueError("INVALID_AGENT")
    return True


def _fsync_directory(directory: Path) -> None:
    dir_fd = os.open(directory, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


def _ensure_absent(path: Path) -> None:
    if os.path.lexists(path):
        raise FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST), str(path))


def _write_temp_plist(tmp: Path, data: bytes) -> None:
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW
    fd = os.open(tmp, flags, 0o600)
    with os.fdopen(fd, "wb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def write_agent_plist(path: Path, config: dict[str, object]) -> None:
    """Atomically write a new 0o600 LaunchAgent plist without overwriting existing files."""
    check_directory(path.parent, require_private=False)
    _ensure_absent(path)
    data = plistlib.dumps(config)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        _write_temp_plist(tmp, data)
        _ensure_absent(path)
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    _fsync_directory(path.parent)
