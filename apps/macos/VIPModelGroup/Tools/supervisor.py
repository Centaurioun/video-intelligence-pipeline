"""Keep a lease on the installed, offline model owner while the desktop runs."""
import hashlib
import importlib.abc
import importlib.util
import json
import os
import re
import select
import stat
import sys
import uuid
from pathlib import Path, PurePosixPath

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


def _open_fd(path_or_name, flags: int, dir_fd: int | None = None, *, message: str) -> int:
    try:
        return os.open(path_or_name, flags, dir_fd=dir_fd)
    except OSError as exc:
        raise RuntimeError(message) from exc


def _read_bounded_fd(file_fd: int, max_bytes: int, *, message: str) -> bytes:
    with os.fdopen(file_fd, "rb", closefd=False) as stream:
        raw = stream.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise RuntimeError(message)
    return raw


def _read_private_file_bytes(directory: Path, filename: str, max_bytes: int, *, message: str) -> bytes:
    if filename in {"", ".", ".."} or Path(filename).name != filename:
        raise RuntimeError(message)
    uid = os.getuid()
    dir_fd = _open_fd(directory, _DIR_FLAGS, message=message)
    try:
        dir_info = os.fstat(dir_fd)
        if not stat.S_ISDIR(dir_info.st_mode) or dir_info.st_uid != uid or (dir_info.st_mode & 0o077):
            raise RuntimeError(message)
        file_fd = _open_fd(filename, _FILE_FLAGS, dir_fd=dir_fd, message=message)
        try:
            file_info = os.fstat(file_fd)
            if (
                not stat.S_ISREG(file_info.st_mode)
                or file_info.st_uid != uid
                or (file_info.st_mode & 0o077)
                or file_info.st_size > max_bytes
            ):
                raise RuntimeError(message)
            return _read_bounded_fd(file_fd, max_bytes, message=message)
        finally:
            os.close(file_fd)
    except OSError as exc:
        raise RuntimeError(message) from exc
    finally:
        os.close(dir_fd)


def _expected_launcher_digests(manifest: object) -> dict[str, str]:
    files = manifest.get("files") if isinstance(manifest, dict) else None
    if not files or not isinstance(files, dict):
        raise RuntimeError("Invalid release manifest")
    expected: dict[str, str] = {}
    for rel, digest in files.items():
        if not isinstance(rel, str) or not rel.startswith("launchers/"):
            continue
        if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
            raise RuntimeError("Invalid launcher manifest entry")
        pure = PurePosixPath(rel)
        if pure.is_absolute() or not pure.parts or any(part in {".", ".."} for part in pure.parts):
            raise RuntimeError("Invalid launcher manifest path")
        expected[rel] = digest
    return expected


def _read_verified_launcher_file(dir_fd: int, name: str, expected_digest: str, uid: int) -> bytes:
    message = "Launcher verification failed"
    file_fd = _open_fd(name, _FILE_FLAGS, dir_fd=dir_fd, message=message)
    try:
        info = os.fstat(file_fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != uid
            or (info.st_mode & 0o022)
            or info.st_nlink != 1
            or info.st_size > _MAX_RELEASE_FILE_BYTES
        ):
            raise RuntimeError(message)
        raw = _read_bounded_fd(file_fd, _MAX_RELEASE_FILE_BYTES, message=message)
    except OSError as exc:
        raise RuntimeError(message) from exc
    finally:
        os.close(file_fd)
    if hashlib.sha256(raw).hexdigest() != expected_digest:
        raise RuntimeError(message)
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
        raise RuntimeError("Launcher directory verification failed")
    for name in sorted(os.listdir(dir_fd)):
        rel = f"{prefix}/{name}"
        entry_info = os.lstat(name, dir_fd=dir_fd)
        if stat.S_ISLNK(entry_info.st_mode):
            raise RuntimeError("Launcher symlink rejected")
        if stat.S_ISDIR(entry_info.st_mode):
            sub_fd = _open_fd(name, _DIR_FLAGS, dir_fd=dir_fd, message="Launcher directory verification failed")
            try:
                _walk_verified_launchers(sub_fd, rel, expected, verified, uid)
            finally:
                os.close(sub_fd)
            continue
        expected_digest = expected.get(rel)
        if expected_digest is None:
            raise RuntimeError("Unlisted launcher file rejected")
        verified[rel] = _read_verified_launcher_file(dir_fd, name, expected_digest, uid)


def _verify_launchers_tree(installed: Path, manifest: object) -> dict[str, bytes]:
    expected = _expected_launcher_digests(manifest)
    verified: dict[str, bytes] = {}
    uid = os.getuid()
    release_fd = _open_fd(installed, _DIR_FLAGS, message="Launcher directory verification failed")
    try:
        launchers_fd = _open_fd("launchers", _DIR_FLAGS, dir_fd=release_fd, message="Launcher directory verification failed")
        try:
            _walk_verified_launchers(launchers_fd, "launchers", expected, verified, uid)
        finally:
            os.close(launchers_fd)
    except OSError as exc:
        raise RuntimeError("Launcher directory verification failed") from exc
    finally:
        os.close(release_fd)
    if set(verified) != set(expected):
        raise RuntimeError("Launcher manifest inventory mismatch")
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
        raise RuntimeError("Unable to load verified launcher module")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _load_verified_launcher_modules(installed: Path, verified: dict[str, bytes]):
    runtime_rel = "launchers/vip_runtime/runtime_release.py"
    launch_rel = "launchers/vip_runtime/launch.py"
    if runtime_rel not in verified or launch_rel not in verified:
        raise RuntimeError("Required launcher modules missing from manifest")
    for name in [key for key in sys.modules if key == "vip_runtime" or key.startswith("vip_runtime.")]:
        sys.modules.pop(name, None)
    init_bytes = verified.get("launchers/vip_runtime/__init__.py", b"")
    package = _exec_verified_module(
        "vip_runtime",
        installed / "launchers/vip_runtime/__init__.py",
        init_bytes,
        is_package=True,
    )
    runtime_mod = _exec_verified_module(
        "vip_runtime.runtime_release",
        installed / runtime_rel,
        verified[runtime_rel],
    )
    package.runtime_release = runtime_mod
    launch_mod = _exec_verified_module(
        "vip_runtime.launch",
        installed / launch_rel,
        verified[launch_rel],
    )
    package.launch = launch_mod
    return runtime_mod, launch_mod


def _load_verified_owner_release(root: Path, pin_dir: Path):
    releases = (root / "runtime/releases").resolve(strict=True)
    installed = (root / "runtime/current").resolve(strict=True)
    if installed.parent != releases:
        raise RuntimeError("Owner release outside managed store")
    pin_raw = _read_private_file_bytes(pin_dir, "owner.sha256", _MAX_PIN_BYTES, message="Private owner pin required")
    try:
        pin = pin_raw.decode("utf-8").strip()
    except UnicodeDecodeError as exc:
        raise RuntimeError("Owner release changed") from exc
    if not _SHA256_RE.fullmatch(pin):
        raise RuntimeError("Owner release changed")
    manifest_bytes = _read_private_file_bytes(
        installed,
        "release-manifest.json",
        _MAX_RELEASE_FILE_BYTES,
        message="Private release manifest required",
    )
    if hashlib.sha256(manifest_bytes).hexdigest() != pin:
        raise RuntimeError("Owner release changed")
    try:
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Invalid release manifest") from exc
    verified = _verify_launchers_tree(installed, manifest)
    runtime_mod, launch_mod = _load_verified_launcher_modules(installed, verified)
    return installed, runtime_mod, launch_mod


def supervise(check, stopped, ready):
    check()
    ready()
    failures = 0
    while not stopped():
        try:
            check()
        except (OSError, RuntimeError):
            failures += 1
            if failures >= 3:
                raise
        else:
            failures = 0


def main():
    root = Path.home() / "VIP-Discovery"
    installed, runtime_mod, launch_mod = _load_verified_owner_release(root, Path(__file__).resolve().parent)
    if not launch_mod._is_kernel_sandboxed():
        raise RuntimeError("Offline sandbox required")
    owner = runtime_mod.resolve_release(root, installed)
    launch_mod.verify_delivery(root, installed, owner)
    if owner.python_executable != Path(sys.executable):
        raise RuntimeError("Interpreter mismatch")
    os.environ.clear()
    os.environ.update(owner.child_environment)
    os.environ.pop("PYTORCH_ENABLE_MPS_FALLBACK", None)
    os.environ.update(VIP_WORKSPACE=str(root), HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1", TOKENIZERS_PARALLELISM="false")
    sys.path[:0] = [str(owner.application_path / n) for n in ("src", "experiments")]
    from vip_fvs import personal_delivery as pd
    from vip_fvs.personal_model_client import PersonalModelExecutionClient
    from vip_fvs.personal_model_ipc import Operation
    state = root / "personal"
    if state.is_symlink() or state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
        raise RuntimeError("Private state required")

    def check():
        client = PersonalModelExecutionClient(state / "owner.sock", pd.production_release(),
                                              client_id="desktop-" + uuid.uuid4().hex)
        try:
            pd.ensure_owner(state, lambda: pd._launch_personal_owner(state),
                            lambda: client._exchange(Operation.HEALTH, (), timeout=5))
        finally:
            client.close()

    with pd.attached(state):
        supervise(check, lambda: bool(select.select([sys.stdin], [], [], 2)[0]),
                  lambda: print("READY", flush=True))


if __name__ == "__main__":
    main()
