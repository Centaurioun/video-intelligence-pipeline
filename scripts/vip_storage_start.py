"""Install as storage/start.py with a local release.json pin beside it."""
import hashlib
import json
import os
from pathlib import Path
import sys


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


def _run():
    os.umask(0o077)
    here = Path(__file__).resolve().parent
    workspace = here.parent
    pin = json.loads((here / "release.json").read_text())
    releases = (workspace / "runtime/releases").resolve(strict=True)
    release = (releases / pin["directory"]).resolve(strict=True)
    if release.parent != releases or hashlib.sha256(
            (release / "release-manifest.json").read_bytes()).hexdigest() != pin["sha256"]:
        raise RuntimeError("STORAGE_RELEASE_MISMATCH")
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
