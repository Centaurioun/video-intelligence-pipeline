"""Install as storage/start.py with a local release.json pin beside it."""
import hashlib
import json
import os
from pathlib import Path
import sys


def main():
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


if __name__ == "__main__":
    main()
