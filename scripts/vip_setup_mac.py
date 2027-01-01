"""Fresh local reader install. Use a verified checkout and the target venv interpreter."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / name) for name in ("scripts", "src", "experiments")]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO, text=True, timeout=30).strip()


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def preflight(model, commit):
    if platform.system() != "Darwin" or platform.machine() != "arm64" or sys.version_info[:2] != (3, 13):
        raise SystemExit("Use the arm64 Python 3.13 runtime on Apple silicon.")
    if commit != git("rev-parse", "HEAD") or git("status", "--porcelain", "--untracked-files=normal"):
        raise SystemExit("Use a clean checkout at the requested full commit.")
    from vip_runtime.runtime_release import _locked_dependencies, _validate_python
    from vip_fvs.eg2_model_loader import verify_eg2_artifact_inventory
    from vip_fvs.eg2_candidate_identity import _PINNED_MODEL
    from persistent_local_index.model_space import canonical_json
    _validate_python(sys.executable, os.environ, _locked_dependencies(REPO))
    inventory = verify_eg2_artifact_inventory(model)
    if hashlib.sha256(canonical_json(inventory).encode()).hexdigest() != _PINNED_MODEL["model_inventory_sha256"]:
        raise SystemExit("UNVERIFIED_EG2_INVENTORY")
    tools = {}
    for name in ("ffmpeg", "ffprobe", "xcrun", "codesign"):
        path = shutil.which(name)
        if not path:
            raise SystemExit(f"Missing {name}")
        tools[name] = str(Path(path).resolve(strict=True))
    for command in ([tools["ffmpeg"], "-version"], [tools["ffprobe"], "-version"],
                    [tools["xcrun"], "swift", "--version"]):
        subprocess.run(command, check=True, timeout=30, stdout=subprocess.DEVNULL)
    return tools, _PINNED_MODEL["model_revision"]


def install(args, tools, revision):
    from vip_runtime.build_release import build_release
    from vip_runtime.runtime_release import activate_release, resolve_current
    from vip_runtime.launch import verify_delivery
    root = args.workspace
    if root.exists() or root.is_symlink() or root.resolve() != root:
        raise SystemExit("Choose a new absolute workspace without symlinks.")
    root.mkdir(mode=0o700)
    config = root / "config"
    config.mkdir()
    releases = root / "runtime/releases"
    releases.mkdir(parents=True)
    stage = releases / ".stage"
    build_release(REPO, args.commit, git("rev-parse", "HEAD^{tree}"), stage)
    settings = dict(python_executable=sys.executable, authority="PERSONAL_LOCAL", allowed_root=None,
                    models=[dict(name="eg2", path=str(args.model), revision=revision)],
                    ffmpeg_path=tools["ffmpeg"], ffprobe_path=tools["ffprobe"],
                    allow_mcp_frame_disclosure=args.visual,
                    delivery_pins=dict(python=digest(sys.executable), ffmpeg=digest(tools["ffmpeg"]),
                                       ffprobe=digest(tools["ffprobe"]), manifest=digest(stage / "release-manifest.json")))
    (config / "runtime.json").write_text(json.dumps(settings))
    (config / "python-executable").write_text(sys.executable + "\n")
    (config / "management.json").write_text(json.dumps(dict(
        collection_read=args.collections, session_capabilities=dict(allow_collection_read=args.collections))))
    release = activate_release(root, stage, python_executable=Path(sys.executable))
    verify_delivery(root, release, resolve_current(root))
    storage = root / "storage"
    storage.mkdir()
    shutil.copyfile(REPO / "scripts/vip_storage_start.py", storage / "start.py")
    backup_start = storage / "backup_start.py"
    shutil.copyfile(REPO / "scripts/vip_backup_start.py", backup_start)
    backup_start.chmod(0o600)
    (storage / "release.json").write_text(json.dumps(dict(directory=release.name,
                                                        sha256=digest(release / "release-manifest.json"))))
    launcher = root / "vip-mcp.sh"
    launcher.write_text('''#!/bin/sh
set -eu
umask 077
VIP_WORKSPACE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
export VIP_WORKSPACE
exec /bin/sh "$VIP_WORKSPACE/runtime/current/launchers/vip-runtime.sh" personal-mcp
''')
    launcher.chmod(0o700)
    (root / "personal").mkdir(mode=0o700)
    result = subprocess.run([sys.executable, "-I", "-B", str(storage / "start.py")],
                            input='{"action":"status"}', capture_output=True, text=True, timeout=60)
    if result.returncode or json.loads(result.stdout)["readers"] != []:
        raise SystemExit("Storage probe failed: " + result.stderr[-500:])
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        subprocess.run(["/bin/sh", str(REPO / "apps/macos/VIPDesktop/build_app.sh"),
                        "--workspace", str(root), "--scratch-path", tmp + "/swift",
                        "--out", tmp, "--no-bundle-helpers", "--no-entitlements"], check=True, timeout=900)
        (Path(tmp) / "VIPDesktop.app").rename(root / "VIP Discovery.app")
    print(json.dumps(dict(workspace=str(root), release=release.name, mcp=str(launcher),
                          desktop=str(root / "VIP Discovery.app"))))


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--workspace", type=Path, default=Path.home() / "VIP-Discovery")
    parser.add_argument("--visual", action="store_true")
    parser.add_argument("--collections", action="store_true")
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    args.model = args.model.expanduser().resolve(strict=True)
    tools, revision = preflight(args.model, args.commit)
    print("Preflight verified", revision, flush=True)
    if args.install:
        install(args, tools, revision)


if __name__ == "__main__":
    main()
