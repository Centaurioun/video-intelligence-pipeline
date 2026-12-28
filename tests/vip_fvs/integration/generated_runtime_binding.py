"""External CP06-D generated harness. Never included in application artifacts."""
import importlib
import json
import os
from pathlib import Path
import sys


def _generated_release(script):
    workspace = script.parents[4]
    if script.parents[3].name != "harness" or not (workspace / ".generated-only").is_file():
        raise RuntimeError("Explicit generated delivery workspace required")
    release = (workspace / "runtime/current").resolve(strict=True)
    if release.parent != workspace / "runtime/releases":
        raise RuntimeError("Invalid generated runtime pointer")
    return workspace, release


def _application_origins(resolved):
    origins = {}
    for name in ("vip_fvs.bridge", "vip_fvs.mcp_server", "vip_fvs.personal_library_management",
                 "vip_fvs.personal_library_indexing", "vip_fvs.personal_model_controller",
                 "vip_fvs.personal_model_guardian", "persistent_local_index.video_persistence"):
        module = importlib.import_module(name)
        path = Path(module.__file__).resolve()
        if not path.is_relative_to(resolved.application_path):
            raise RuntimeError("Unexpected application origin")
        origins[name] = str(path)
    return origins


def bind(script):
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError("Generated delivery requires isolated Python with -I -B")
    workspace, release = _generated_release(script)
    sys.path.insert(0, str(release / "launchers/vip_runtime"))
    from runtime_release import resolve_release

    resolved = resolve_release(workspace, release, generated=True)
    if resolved.python_executable != Path(sys.executable):
        raise RuntimeError("Relaunch with the configured generated runtime interpreter")
    sys.path[:0] = resolved.child_environment["PYTHONPATH"].split(os.pathsep)
    origins = _application_origins(resolved)
    record = dict(mode=sys.argv[1], pid=os.getpid(), python=sys.executable,
                  release=resolved.release_id, origins=origins, isolated=sys.flags.isolated)
    with (workspace / "origins.jsonl").open("a") as log:
        print(json.dumps(record, sort_keys=True), file=log)
