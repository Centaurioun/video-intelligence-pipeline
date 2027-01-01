"""Stable Desktop/MCP dispatcher installed inside each immutable release."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

try:
    from .runtime_release import RuntimeResolutionError, resolve_release
except ImportError:  # pragma: no cover - direct script execution
    from runtime_release import RuntimeResolutionError, resolve_release


OFFLINE_PROFILE = """(version 1)
(allow default)
(deny network-outbound (remote ip "*:*"))
(deny network-inbound (local ip "*:*"))
"""
_MAX_PRIVATE_CONFIG_BYTES = 256 * 1024
_MAX_MANIFEST_BYTES = 16 * 1024 * 1024
_PRIVATE_CONFIG_ERROR = "PRIVATE_CONFIG_REQUIRED"
_DIR_FLAGS = (
    os.O_RDONLY
    | getattr(os, "O_DIRECTORY", 0)
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_CLOEXEC", 0)
)
_FILE_FLAGS = (
    os.O_RDONLY
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_CLOEXEC", 0)
    | getattr(os, "O_NONBLOCK", 0)
)


def _is_kernel_sandboxed() -> bool:
    """Detect active kernel sandbox confinement without trusting environment variables."""
    if sys.platform != "darwin":
        return False
    try:
        libsystem = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
        sandbox_check = libsystem.sandbox_check
        sandbox_check.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        sandbox_check.restype = ctypes.c_int
        return sandbox_check(os.getpid(), None, 0) == 1
    except (OSError, AttributeError):
        return False


def _is_owner_private_stat(info: os.stat_result) -> bool:
    if info.st_uid != os.getuid():
        return False
    return (info.st_mode & 0o077) == 0


def _open_private_fd(
    path_or_name: Path | str,
    flags: int,
    dir_fd: int | None = None,
) -> int:
    try:
        return os.open(path_or_name, flags, dir_fd=dir_fd)
    except OSError as exc:
        raise ValueError(_PRIVATE_CONFIG_ERROR) from exc


def _read_verified_fd_bytes(file_fd: int, max_bytes: int) -> bytes:
    info = os.fstat(file_fd)
    if (
        not stat.S_ISREG(info.st_mode)
        or not _is_owner_private_stat(info)
        or info.st_size > max_bytes
    ):
        raise ValueError(_PRIVATE_CONFIG_ERROR)
    with os.fdopen(file_fd, "rb", closefd=False) as stream:
        raw = stream.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(_PRIVATE_CONFIG_ERROR)
    return raw


def _read_private_file_bytes(directory: Path, filename: str, max_bytes: int) -> bytes:
    if filename in {"", ".", ".."} or Path(filename).name != filename:
        raise ValueError(_PRIVATE_CONFIG_ERROR)
    dir_fd = _open_private_fd(directory, _DIR_FLAGS)
    try:
        dir_info = os.fstat(dir_fd)
        if not stat.S_ISDIR(dir_info.st_mode) or not _is_owner_private_stat(dir_info):
            raise ValueError(_PRIVATE_CONFIG_ERROR)
        file_fd = _open_private_fd(filename, _FILE_FLAGS, dir_fd=dir_fd)
        try:
            return _read_verified_fd_bytes(file_fd, max_bytes)
        finally:
            os.close(file_fd)
    except OSError as exc:
        raise ValueError(_PRIVATE_CONFIG_ERROR) from exc
    finally:
        os.close(dir_fd)


def manifest_digest(release):
    raw = _read_private_file_bytes(
        Path(release), "release-manifest.json", _MAX_MANIFEST_BYTES
    )
    return hashlib.sha256(raw).hexdigest()


def _load_delivery_pins(workspace):
    raw = _read_private_file_bytes(
        Path(workspace) / "config", "runtime.json", _MAX_PRIVATE_CONFIG_BYTES
    )
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(_PRIVATE_CONFIG_ERROR) from exc
    return parsed.get("delivery_pins") if isinstance(parsed, dict) else None


def verify_delivery(workspace, release, runtime):
    pins = _load_delivery_pins(workspace)
    if not isinstance(pins, dict) or pins.get("manifest") != manifest_digest(release):
        raise ValueError("Restore the pinned Discovery release and configuration before relaunching.")
    for name, path in (("python", runtime.python_executable), ("ffmpeg", runtime.ffmpeg_path),
                       ("ffprobe", runtime.ffprobe_path)):
        if not path or hashlib.sha256(path.read_bytes()).hexdigest() != pins.get(name):
            raise ValueError(f"Restore the qualified {name} executable before relaunching VIP Discovery.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated-qualification", action="store_true")
    parser.add_argument("surface", choices=("desktop", "mcp", "info", "personal-desktop", "personal-mcp"))
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    personal = args.surface.startswith("personal-")
    if personal and (args.generated_qualification or args.arguments or "VIP_CP05_FIXTURE" in os.environ):
        parser.error("Personal surfaces require an installed runtime without overrides")
    release_path = Path(__file__).resolve(strict=True).parents[2]
    workspace = Path(os.environ.get("VIP_WORKSPACE", str(Path.home() / "VIP-Workspace"))).expanduser()
    try:
        if args.generated_qualification:
            if args.arguments != ([] if args.surface == "info" else ["--help"]):
                parser.error("Generated qualification allows only info and parser probes")
            runtime = resolve_release(workspace, release_path, generated=True)
        else:
            runtime = resolve_release(workspace, release_path)
    except RuntimeResolutionError as error:
        parser.error(str(error))
    if Path(sys.executable).absolute() != runtime.python_executable:
        parser.error("The stable launcher Python differs from config/runtime.json; update config/python-executable and relaunch.")
    if args.surface == "info":
        print(json.dumps({
            "release_id": runtime.release_id,
            "release_path": str(runtime.release_path),
            "python_executable": str(runtime.python_executable),
            "python_version": runtime.python_version,
            "python_architecture": runtime.python_architecture,
            "dependencies": runtime.dependencies,
            "models": runtime.model_references,
            "ffmpeg": str(runtime.ffmpeg_path) if runtime.ffmpeg_path else None,
            "ffprobe": str(runtime.ffprobe_path) if runtime.ffprobe_path else None,
        }, sort_keys=True))
        return 0
    if personal:
        try:
            verify_delivery(workspace, release_path, runtime)
        except (OSError, ValueError) as error:
            parser.error(str(error))
        env = dict(runtime.child_environment)
        env.pop("PYTORCH_ENABLE_MPS_FALLBACK", None)
        env.update(VIP_WORKSPACE=str(workspace), HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                   HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1", TOKENIZERS_PARALLELISM="false")
        os.chdir(release_path)
        python_command = [
            str(runtime.python_executable),
            "-P",
            "-B",
            "-m",
            "vip_fvs.personal_delivery",
            args.surface.removeprefix("personal-"),
        ]
        if _is_kernel_sandboxed():
            os.execve(str(runtime.python_executable), python_command, env)
        else:
            command = ["/usr/bin/sandbox-exec", "-p", OFFLINE_PROFILE, *python_command]
            os.execve(command[0], command, env)
        return 127
    module = "vip_fvs.bridge" if args.surface == "desktop" else "vip_fvs.mcp_server"
    os.chdir(release_path)
    command = [str(runtime.python_executable), "-P", "-B", "-m", module, *args.arguments]
    os.execve(str(runtime.python_executable), command, dict(runtime.child_environment))
    return 127


if __name__ == "__main__":
    raise SystemExit(main())
