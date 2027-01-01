"""Install as storage/start.py with a local release.json pin beside it."""
import hashlib
import importlib.abc
import importlib.util
import json
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath

_STARTUP_ERROR_CODES = {
    "STORAGE_RELEASE_MISMATCH": "STORAGE_RELEASE_MISMATCH",
    "STORAGE_INTERPRETER_MISMATCH": "STORAGE_INTERPRETER_MISMATCH",
}
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_MAX_PIN_BYTES = 256 * 1024
_MAX_RELEASE_FILE_BYTES = 4 * 1024 * 1024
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


class _VerifiedBytesLoader(importlib.abc.SourceLoader):
    def __init__(self, source_bytes: bytes, origin: str) -> None:
        self._source_bytes = source_bytes
        self._origin = origin

    def get_filename(self, fullname: str) -> str:
        return self._origin

    def get_data(self, path: str) -> bytes:
        if path != self._origin:
            raise OSError(path)
        return self._source_bytes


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


def _fail_release() -> None:
    raise RuntimeError("STORAGE_RELEASE_MISMATCH")


def _open_fd(path_or_name, flags: int, dir_fd: int | None = None) -> int:
    try:
        return os.open(path_or_name, flags, dir_fd=dir_fd)
    except OSError:
        _fail_release()


def _read_bounded_fd(file_fd: int, max_bytes: int) -> bytes:
    with os.fdopen(file_fd, "rb", closefd=False) as stream:
        raw = stream.read(max_bytes + 1)
    if len(raw) > max_bytes:
        _fail_release()
    return raw


def _read_private_file_bytes(directory: Path, filename: str, max_bytes: int) -> bytes:
    if filename in {"", ".", ".."} or Path(filename).name != filename:
        _fail_release()
    uid = os.getuid()
    dir_fd = _open_fd(directory, _DIR_FLAGS)
    try:
        dir_info = os.fstat(dir_fd)
        if not stat.S_ISDIR(dir_info.st_mode) or dir_info.st_uid != uid or (dir_info.st_mode & 0o077):
            _fail_release()
        file_fd = _open_fd(filename, _FILE_FLAGS, dir_fd=dir_fd)
        try:
            file_info = os.fstat(file_fd)
            if (
                not stat.S_ISREG(file_info.st_mode)
                or file_info.st_uid != uid
                or (file_info.st_mode & 0o077)
                or file_info.st_size > max_bytes
            ):
                _fail_release()
            return _read_bounded_fd(file_fd, max_bytes)
        finally:
            os.close(file_fd)
    except OSError:
        _fail_release()
    finally:
        os.close(dir_fd)


def _expected_launcher_digests(manifest: object) -> dict[str, str]:
    if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), dict):
        _fail_release()
    expected: dict[str, str] = {}
    for rel, digest in manifest["files"].items():
        if not isinstance(rel, str) or not rel.startswith("launchers/"):
            continue
        if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
            _fail_release()
        pure = PurePosixPath(rel)
        if pure.is_absolute() or not pure.parts or any(part in {".", ".."} for part in pure.parts):
            _fail_release()
        expected[rel] = digest
    return expected


def _read_verified_launcher_file(dir_fd: int, name: str, expected_digest: str, uid: int) -> bytes:
    file_fd = _open_fd(name, _FILE_FLAGS, dir_fd=dir_fd)
    try:
        info = os.fstat(file_fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != uid
            or (info.st_mode & 0o022)
            or info.st_nlink != 1
            or info.st_size > _MAX_RELEASE_FILE_BYTES
        ):
            _fail_release()
        raw = _read_bounded_fd(file_fd, _MAX_RELEASE_FILE_BYTES)
    except OSError:
        _fail_release()
    finally:
        os.close(file_fd)
    if hashlib.sha256(raw).hexdigest() != expected_digest:
        _fail_release()
    return raw


def _walk_verified_launchers(
    dir_fd: int,
    prefix: str,
    expected: dict[str, str],
    verified: dict[str, bytes],
    uid: int,
) -> None:
    dir_info = os.fstat(dir_fd)
    if not stat.S_ISDIR(dir_info.st_mode) or dir_info.st_uid != uid or (dir_info.st_mode & 0o022):
        _fail_release()
    for name in sorted(os.listdir(dir_fd)):
        rel = f"{prefix}/{name}"
        entry_info = os.lstat(name, dir_fd=dir_fd)
        if stat.S_ISLNK(entry_info.st_mode):
            _fail_release()
        if stat.S_ISDIR(entry_info.st_mode):
            sub_fd = _open_fd(name, _DIR_FLAGS, dir_fd=dir_fd)
            try:
                _walk_verified_launchers(sub_fd, rel, expected, verified, uid)
            finally:
                os.close(sub_fd)
            continue
        expected_digest = expected.get(rel)
        if expected_digest is None:
            _fail_release()
        verified[rel] = _read_verified_launcher_file(dir_fd, name, expected_digest, uid)


def _verify_launchers_tree(release: Path, manifest: object) -> dict[str, bytes]:
    expected = _expected_launcher_digests(manifest)
    verified: dict[str, bytes] = {}
    uid = os.getuid()
    release_fd = _open_fd(release, _DIR_FLAGS)
    try:
        launchers_fd = _open_fd("launchers", _DIR_FLAGS, dir_fd=release_fd)
        try:
            _walk_verified_launchers(launchers_fd, "launchers", expected, verified, uid)
        finally:
            os.close(launchers_fd)
    except OSError:
        _fail_release()
    finally:
        os.close(release_fd)
    if set(verified) != set(expected):
        _fail_release()
    return verified


def _exec_verified_module(
    module_name: str,
    origin: Path,
    source_bytes: bytes,
    *,
    is_package: bool = False,
):
    loader = _VerifiedBytesLoader(source_bytes, str(origin))
    spec = importlib.util.spec_from_file_location(
        module_name,
        str(origin),
        loader=loader,
        submodule_search_locations=[] if is_package else None,
    )
    if spec is None or spec.loader is None:
        _fail_release()
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _load_verified_runtime_release(release: Path, verified: dict[str, bytes]):
    runtime_rel = "launchers/vip_runtime/runtime_release.py"
    if runtime_rel not in verified:
        _fail_release()
    for name in [key for key in sys.modules if key == "vip_runtime" or key.startswith("vip_runtime.")]:
        sys.modules.pop(name, None)
    init_bytes = verified.get("launchers/vip_runtime/__init__.py", b"")
    package = _exec_verified_module(
        "vip_runtime",
        release / "launchers/vip_runtime/__init__.py",
        init_bytes,
        is_package=True,
    )
    runtime_mod = _exec_verified_module(
        "vip_runtime.runtime_release",
        release / runtime_rel,
        verified[runtime_rel],
    )
    package.runtime_release = runtime_mod
    return runtime_mod


def _load_pin(here: Path) -> tuple[str, str]:
    try:
        pin = json.loads(_read_private_file_bytes(here, "release.json", _MAX_PIN_BYTES).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        _fail_release()
    if not isinstance(pin, dict):
        _fail_release()
    directory = pin.get("directory")
    expected_sha = pin.get("sha256")
    if (
        not isinstance(directory, str)
        or directory in {"", ".", ".."}
        or Path(directory).name != directory
        or not isinstance(expected_sha, str)
        or not _SHA256_RE.fullmatch(expected_sha)
    ):
        _fail_release()
    return directory, expected_sha


def _verify_pinned_release(here: Path, workspace: Path) -> tuple[Path, dict[str, bytes]]:
    directory, expected_sha = _load_pin(here)
    releases = (workspace / "runtime/releases").resolve(strict=True)
    release = (releases / directory).resolve(strict=True)
    if release.parent != releases:
        _fail_release()
    manifest_bytes = _read_private_file_bytes(release, "release-manifest.json", _MAX_RELEASE_FILE_BYTES)
    if hashlib.sha256(manifest_bytes).hexdigest() != expected_sha:
        _fail_release()
    try:
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        _fail_release()
    return release, _verify_launchers_tree(release, manifest)


def _run():
    os.umask(0o077)
    here = Path(__file__).resolve().parent
    workspace = here.parent
    release, verified = _verify_pinned_release(here, workspace)
    runtime_mod = _load_verified_runtime_release(release, verified)
    server = runtime_mod.resolve_release(workspace, release)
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
