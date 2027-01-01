"""Assemble one local sandbox pair from an already staged development bundle."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import plistlib
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "source", "host", "offline", "python"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--identity", required=True)
    args = parser.parse_args()
    os.umask(0o077)
    tools = Path(__file__).resolve().parent
    resources = tools.parents[1] / "VIPDesktop/Resources"
    base = args.base.resolve(strict=True)
    app = base / "VIP Discovery Sandbox.app"
    contents = app / "Contents"
    files = contents / "Resources"
    host = base / "VIPModelGroup"
    bundle = "local.vip.ballet.qa3"
    if not args.source.is_absolute() or args.source.resolve(strict=True) != args.source or not args.source.is_dir():
        parser.error("Expected an absolute source directory without links")
    if not args.python.is_absolute() or not os.access(args.python, os.X_OK):
        parser.error("Expected a local Python executable")

    def sign(item, identifier, entitlements=None):
        cmd = ["/usr/bin/codesign", "-f", "--timestamp=none", "-s", args.identity, "-i", identifier]
        if entitlements:
            cmd.extend(["--entitlements", entitlements])
        subprocess.run([*cmd, item], check=True)

    def write_plist(path, fields):
        path.write_bytes(plistlib.dumps(fields))

    shutil.copy2(args.host, host)
    sign(host, "local.vip.model.group")
    info = subprocess.check_output(["/usr/bin/codesign", "-dv", host], stderr=subprocess.STDOUT, text=True)
    team = next(x.split("=")[1] for x in info.splitlines() if x.startswith("TeamIdentifier="))
    if not (team.isascii() and team.isalnum() and len(team) == 10):
        parser.error("Apple development team required")
    (base / "team").write_text(team + "\n")
    entitlement = {"com.apple.security.application-groups": [team + ".vip.local.model"]}
    write_plist(base / "host.plist", entitlement)
    sign(host, "local.vip.model.group", base / "host.plist")
    group = subprocess.check_output([host, "--container"], text=True).strip()
    if not Path(group).is_dir() or Path(group).name != team + ".vip.local.model":
        raise RuntimeError("Group unavailable")
    workspace = files / "scope"
    launchers = workspace / "runtime/current/launchers"
    launchers.mkdir(parents=True, exist_ok=True)
    shutil.copy2(tools / "vip-runtime.sh", launchers / "vip-runtime.sh")
    shutil.copy2(tools / "desktop.py", files / "desktop.py")
    (files / "group.json").write_text(json.dumps(dict(
        bundle_id=bundle, source_directory=str(args.source), group_directory=group,
    )))
    info_file = contents / "Info.plist"
    info = plistlib.loads(info_file.read_bytes())
    info.update(CFBundleIdentifier=bundle, VIPDiscoveryWorkspace=str(workspace))
    write_plist(info_file, info)
    parent = plistlib.loads((resources / "VIPDesktop.entitlements").read_bytes())
    write_plist(base / "app.plist", {**parent, **entitlement})
    helper = resources / "VIPDesktopHelper.entitlements"
    sign(files / "venv/bin/python3", "local.vip.model.bridge", helper)
    for name in ("ffmpeg", "ffprobe"):
        sign(contents / "Helpers" / name, "local.vip.model." + name, helper)
    sign(app, bundle, base / "app.plist")
    subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", app], check=True)
    shutil.copy2(tools / "launch.py", base / "launch.py")
    shutil.copy2(tools / "supervisor.py", base / "supervisor.py")
    manifest = Path.home() / "VIP-Discovery/runtime/current/release-manifest.json"
    (base / "owner.sha256").write_text(hashlib.sha256(manifest.read_bytes()).hexdigest())
    shutil.copy2(args.offline, base / "offline.sb")
    import shlex
    launcher = base / "VIP Discovery Sandbox.command"
    launcher.write_text('#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\nexec '
                        + shlex.quote(str(args.python)) + ' -IB launch.py\n')
    launcher.chmod(0o700)


if __name__ == "__main__":
    main()
