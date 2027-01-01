"""Install as storage/start.py with a local release.json pin beside it."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


_STARTUP_ERROR_CODES = {
    "STORAGE_RELEASE_MISMATCH": "STORAGE_RELEASE_MISMATCH",
    "STORAGE_INTERPRETER_MISMATCH": "STORAGE_INTERPRETER_MISMATCH",
}
_MISMATCH = "STORAGE_RELEASE_MISMATCH"
_LAUNCHER_PREFIX = "launchers/vip_runtime/"
_MAX_PIN_BYTES = 256 * 1024
_MAX_MANIFEST_BYTES = 16 * 1024 * 1024
_MAX_LAUNCHER_BYTES = 2 * 1024 * 1024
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


def _classify_startup_error(exc):
    if isinstance(exc, (RuntimeError, ValueError)):
        return _STARTUP_ERROR_CODES.get(str(exc).strip(), "STORAGE_UNAVAILABLE")
    if isinstance(exc, PermissionError):
        return "PERMISSION_DENIED"
    if isinstance(exc, FileNotFoundError):
        return "FILE_NOT_FOUND"
    return "STORAGE_UNAVAILABLE"


def _emit_startup_error(exc, stream=None):
    target = sys.stderr if stream is None else stream
    target.write(json.dumps({"error_code": _classify_startup_error(exc)}, allow_nan=False) + "\n")
    target.flush()


def _open_nofollow(path_or_name, flags, dir_fd=None):
    try:
        return os.open(path_or_name, flags, dir_fd=dir_fd)
    except OSError as exc:
        raise RuntimeError(_MISMATCH) from exc


def _read_bounded_fd(file_fd, max_bytes):
    with os.fdopen(file_fd, "rb", closefd=False) as stream:
        raw = stream.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise RuntimeError(_MISMATCH)
    return raw


def _read_private_bytes(path, max_bytes):
    file_fd = _open_nofollow(path, _FILE_FLAGS)
    try:
        info = os.fstat(file_fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
            or info.st_size > max_bytes
        ):
            raise RuntimeError(_MISMATCH)
        return _read_bounded_fd(file_fd, max_bytes)
    except OSError as exc:
        raise RuntimeError(_MISMATCH) from exc
    finally:
        os.close(file_fd)


def _open_safe_dir(path_or_name, dir_fd=None):
    opened = _open_nofollow(path_or_name, _DIR_FLAGS, dir_fd=dir_fd)
    try:
        info = os.fstat(opened)
        if (
            not stat.S_ISDIR(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o022
        ):
            raise RuntimeError(_MISMATCH)
        return opened
    except Exception:
        os.close(opened)
        raise


def _parse_json_object(raw_bytes):
    try:
        parsed = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(_MISMATCH) from exc
    if not isinstance(parsed, dict):
        raise RuntimeError(_MISMATCH)
    return parsed


def _extract_launcher_name(relative, digest):
    name = relative[len(_LAUNCHER_PREFIX):]
    if (
        "/" in name
        or name in {"", ".", ".."}
        or not name.endswith(".py")
        or not isinstance(digest, str)
        or len(digest) != 64
    ):
        raise RuntimeError(_MISMATCH)
    return name


def _declared_launcher_files(manifest):
    files = manifest.get("files")
    if not isinstance(files, dict):
        raise RuntimeError(_MISMATCH)
    declared = {
        _extract_launcher_name(relative, digest): digest
        for relative, digest in files.items()
        if isinstance(relative, str) and relative.startswith(_LAUNCHER_PREFIX)
    }
    if "runtime_release.py" not in declared:
        raise RuntimeError(_MISMATCH)
    return declared


def _verify_launcher_file(pkg_fd, name, expected_sha):
    file_fd = _open_nofollow(name, _FILE_FLAGS, dir_fd=pkg_fd)
    try:
        info = os.fstat(file_fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o022
            or info.st_nlink != 1
            or info.st_size > _MAX_LAUNCHER_BYTES
        ):
            raise RuntimeError(_MISMATCH)
        raw = _read_bounded_fd(file_fd, _MAX_LAUNCHER_BYTES)
    except OSError as exc:
        raise RuntimeError(_MISMATCH) from exc
    finally:
        os.close(file_fd)
    if hashlib.sha256(raw).hexdigest() != expected_sha:
        raise RuntimeError(_MISMATCH)


def _verify_launchers(release, manifest):
    declared = _declared_launcher_files(manifest)
    launchers_fd = _open_safe_dir(release / "launchers")
    try:
        if "vip_runtime.py" in os.listdir(launchers_fd):
            raise RuntimeError(_MISMATCH)
        pkg_fd = _open_safe_dir("vip_runtime", dir_fd=launchers_fd)
        try:
            if set(os.listdir(pkg_fd)) != set(declared.keys()):
                raise RuntimeError(_MISMATCH)
            for name, expected_sha in declared.items():
                _verify_launcher_file(pkg_fd, name, expected_sha)
        finally:
            os.close(pkg_fd)
    finally:
        os.close(launchers_fd)


def _resolve_pinned_release(workspace, directory):
    try:
        releases = (workspace / "runtime/releases").resolve(strict=True)
        release = (releases / directory).resolve(strict=True)
    except OSError as exc:
        raise RuntimeError(_MISMATCH) from exc
    if release.parent != releases:
        raise RuntimeError(_MISMATCH)
    return release


def _load_verified_release(here, workspace):
    pin = _parse_json_object(_read_private_bytes(here / "release.json", _MAX_PIN_BYTES))
    directory = pin.get("directory")
    expected_sha = pin.get("sha256")
    if not isinstance(directory, str) or not directory or not isinstance(expected_sha, str):
        raise RuntimeError(_MISMATCH)
    release = _resolve_pinned_release(workspace, directory)
    manifest_bytes = _read_private_bytes(release / "release-manifest.json", _MAX_MANIFEST_BYTES)
    if hashlib.sha256(manifest_bytes).hexdigest() != expected_sha:
        raise RuntimeError(_MISMATCH)
    _verify_launchers(release, _parse_json_object(manifest_bytes))
    return release


def _run():
    os.umask(0o077)
    here = Path(__file__).resolve().parent
    workspace = here.parent
    release = _load_verified_release(here, workspace)
    sys.path.insert(0, str(release / "launchers"))
    from vip_runtime.runtime_release import resolve_release
    server = resolve_release(workspace, release)
    if server.python_executable != Path(sys.executable):
        raise RuntimeError("STORAGE_INTERPRETER_MISMATCH")
    sys.path[:0] = [str(server.application_path / folder) for folder in ("src", "experiments")]
    os.environ.update(VIP_WORKSPACE=str(workspace), HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    from vip_fvs.portable_settings import main as storage_main
    storage_main(workspace)


def main():
    try:
        _run()
    except SystemExit:
        raise
    except Exception as exc:
        _emit_startup_error(exc)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
