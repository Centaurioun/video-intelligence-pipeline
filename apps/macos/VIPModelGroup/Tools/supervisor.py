"""Keep a lease on the installed, offline model owner while the desktop runs."""
import hashlib
import json
import os
from pathlib import Path
import select
import stat
import sys
import uuid


_LAUNCHER_PREFIX = "launchers/vip_runtime/"
_REQUIRED_LAUNCHERS = ("launch.py", "runtime_release.py")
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


def _open_nofollow(path_or_name, flags, dir_fd=None):
    try:
        return os.open(path_or_name, flags, dir_fd=dir_fd)
    except OSError as exc:
        raise RuntimeError("Owner release invalid") from exc


def _read_bounded_fd(file_fd, max_bytes):
    with os.fdopen(file_fd, "rb", closefd=False) as stream:
        raw = stream.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise RuntimeError("Owner release file exceeds size limit")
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
            raise RuntimeError("Private owner release file required")
        return _read_bounded_fd(file_fd, max_bytes)
    except OSError as exc:
        raise RuntimeError("Owner release invalid") from exc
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
            raise RuntimeError("Owner launcher directory invalid")
        return opened
    except Exception:
        os.close(opened)
        raise


def _extract_launcher_name(relative, digest):
    name = relative[len(_LAUNCHER_PREFIX):]
    if (
        "/" in name
        or name in {"", ".", ".."}
        or not name.endswith(".py")
        or not isinstance(digest, str)
        or len(digest) != 64
    ):
        raise RuntimeError("Owner release launcher entry invalid")
    return name


def _declared_launcher_files(manifest):
    files = manifest.get("files") if isinstance(manifest, dict) else None
    if not isinstance(files, dict):
        raise RuntimeError("Owner release manifest invalid")
    declared = {
        _extract_launcher_name(relative, digest): digest
        for relative, digest in files.items()
        if isinstance(relative, str) and relative.startswith(_LAUNCHER_PREFIX)
    }
    if not all(name in declared for name in _REQUIRED_LAUNCHERS):
        raise RuntimeError("Owner release missing required launchers")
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
            raise RuntimeError("Owner launcher file invalid")
        raw = _read_bounded_fd(file_fd, _MAX_LAUNCHER_BYTES)
    except OSError as exc:
        raise RuntimeError("Owner launcher file invalid") from exc
    finally:
        os.close(file_fd)
    if hashlib.sha256(raw).hexdigest() != expected_sha:
        raise RuntimeError("Owner launcher digest mismatch")


def _verify_launchers(release, manifest):
    declared = _declared_launcher_files(manifest)
    launchers_fd = _open_safe_dir(release / "launchers")
    try:
        if "vip_runtime.py" in os.listdir(launchers_fd):
            raise RuntimeError("Unexpected launcher shadowing module")
        pkg_fd = _open_safe_dir("vip_runtime", dir_fd=launchers_fd)
        try:
            if set(os.listdir(pkg_fd)) != set(declared.keys()):
                raise RuntimeError("Unexpected or missing launcher files")
            for name, expected_sha in declared.items():
                _verify_launcher_file(pkg_fd, name, expected_sha)
        finally:
            os.close(pkg_fd)
    finally:
        os.close(launchers_fd)


def _resolve_managed_current(root):
    try:
        releases = (root / "runtime/releases").resolve(strict=True)
        installed = (root / "runtime/current").resolve(strict=True)
    except OSError as exc:
        raise RuntimeError("Owner release unavailable") from exc
    if installed.parent != releases:
        raise RuntimeError("Owner release outside managed release store")
    return installed


def _read_owner_pin(pin_path):
    try:
        return _read_private_bytes(pin_path, _MAX_PIN_BYTES).decode("utf-8").strip()
    except UnicodeDecodeError as exc:
        raise RuntimeError("Owner pin invalid") from exc


def _parse_manifest(manifest_bytes):
    try:
        return json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Owner release manifest invalid") from exc


def _verify_installed_release(root, pin_path):
    installed = _resolve_managed_current(root)
    pin = _read_owner_pin(pin_path)
    manifest_bytes = _read_private_bytes(
        installed / "release-manifest.json", _MAX_MANIFEST_BYTES
    )
    if hashlib.sha256(manifest_bytes).hexdigest() != pin:
        raise RuntimeError("Owner release changed")
    _verify_launchers(installed, _parse_manifest(manifest_bytes))
    return installed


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
    installed = _verify_installed_release(root, Path(__file__).with_name("owner.sha256"))
    sys.path.insert(0, str(installed / "launchers"))
    from vip_runtime.launch import _is_kernel_sandboxed, verify_delivery
    from vip_runtime.runtime_release import resolve_release
    if not _is_kernel_sandboxed():
        raise RuntimeError("Offline sandbox required")
    owner = resolve_release(root, installed)
    verify_delivery(root, installed, owner)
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
