"""Stable Desktop/MCP dispatcher installed inside each immutable release."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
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


def manifest_digest(release):
    return hashlib.sha256((release / "release-manifest.json").read_bytes()).hexdigest()


def verify_delivery(workspace, release, runtime):
    pins = json.loads((workspace / "config/runtime.json").read_text()).get("delivery_pins")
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
