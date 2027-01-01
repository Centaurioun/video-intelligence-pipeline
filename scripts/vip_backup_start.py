"""Install as storage/backup_start.py with a local release.json pin beside it."""
import hashlib
import json
import os
import sys
from pathlib import Path

_STARTUP_ERROR_CODES = {
    "STORAGE_RELEASE_MISMATCH": "STORAGE_RELEASE_MISMATCH",
    "STORAGE_INTERPRETER_MISMATCH": "STORAGE_INTERPRETER_MISMATCH",
}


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


def _verify_pinned_release(here, workspace):
    pin = json.loads((here / "release.json").read_text(encoding="utf-8"))
    releases = (workspace / "runtime/releases").resolve(strict=True)
    release = (releases / pin["directory"]).resolve(strict=True)
    manifest_digest = hashlib.sha256((release / "release-manifest.json").read_bytes()).hexdigest()
    if release.parent != releases or manifest_digest != pin["sha256"]:
        raise RuntimeError("STORAGE_RELEASE_MISMATCH")
    return release


def _run():
    os.umask(0o077)
    here = Path(__file__).resolve().parent
    workspace = here.parent
    release = _verify_pinned_release(here, workspace)
    sys.path.insert(0, str(release / "launchers"))
    from vip_runtime.runtime_release import resolve_release
    server = resolve_release(workspace, release)
    if server.python_executable != Path(sys.executable):
        raise RuntimeError("STORAGE_INTERPRETER_MISMATCH")
    sys.path[:0] = [str(server.application_path / folder) for folder in ("src", "experiments")]
    os.environ.update(VIP_WORKSPACE=str(workspace), HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    from vip_fvs.portable_backup import main as backup_main
    backup_main()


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
