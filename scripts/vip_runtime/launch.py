"""Stable Desktop/MCP dispatcher installed inside each immutable release."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from runtime_release import RuntimeResolutionError, resolve_release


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
        env = dict(runtime.child_environment)
        env.update(VIP_WORKSPACE=str(workspace), HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                   HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1", TOKENIZERS_PARALLELISM="false")
        os.chdir(release_path)
        command = [str(runtime.python_executable), "-P", "-B", "-m", "vip_fvs.personal_delivery",
                   args.surface.removeprefix("personal-")]
        os.execve(command[0], command, env)
        return 127
    module = "vip_fvs.bridge" if args.surface == "desktop" else "vip_fvs.mcp_server"
    command = [str(runtime.python_executable), "-m", module, *args.arguments]
    os.execve(str(runtime.python_executable), command, dict(runtime.child_environment))
    return 127


if __name__ == "__main__":
    raise SystemExit(main())
