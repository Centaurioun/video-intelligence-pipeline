"""Keep a lease on the installed, offline model owner while the desktop runs."""
import hashlib
import os
from pathlib import Path
import select
import sys
import uuid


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
    installed = (root / "runtime/current").resolve(strict=True)
    pin = Path(__file__).with_name("owner.sha256").read_text().strip()
    if hashlib.sha256((installed / "release-manifest.json").read_bytes()).hexdigest() != pin:
        raise RuntimeError("Owner release changed")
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
        supervise(check, lambda: bool(select.select([sys.stdin], [], [], 15)[0]),
                  lambda: print("READY", flush=True))


if __name__ == "__main__":
    main()
