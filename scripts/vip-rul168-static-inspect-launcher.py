#!/usr/bin/env python3
"""Read-only no-follow static identity inspection for the RUL-168 CLI artifact."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import stat
import sys

REPO = Path(__file__).resolve().parents[1]
BUILD_ROOT = REPO / "apps/macos/VIPSandboxQualification/.build/rul157-activation-tests"
MAX_BYTES = 512 * 1024 * 1024


def require_directory_chain_without_symlinks(path: Path) -> None:
    current = Path(path.anchor)
    for component in path.parts[1:]:
        current = current / component
        info = current.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"inspection path contains a symlink or non-directory component: {current}")


def inspect(path: Path) -> dict[str, object]:
    if (path.parent.parent != BUILD_ROOT or
            not path.parent.name.startswith("rul168-operational-launcher-") or
            not path.name.startswith("VIPStage2OperationalLauncher")):
        raise ValueError("artifact is outside the RUL-168 synthetic build root")
    require_directory_chain_without_symlinks(REPO)
    require_directory_chain_without_symlinks(BUILD_ROOT)
    require_directory_chain_without_symlinks(path.parent)
    if path.parent.parent.resolve() != BUILD_ROOT:
        raise ValueError("artifact output directory is not contained by the exact authorized build root")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    digest = hashlib.sha256()
    prefix = b""
    total = 0
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or before.st_size < 0 or before.st_size > MAX_BYTES:
            raise ValueError("artifact is not a bounded regular file")
        while True:
            block = os.read(descriptor, 1024 * 1024)
            if not block:
                break
            if len(prefix) < 32:
                prefix += block[:32 - len(prefix)]
            total += len(block)
            if total > MAX_BYTES:
                raise ValueError("artifact exceeded the static inspection limit")
            digest.update(block)
        after = os.fstat(descriptor)
        if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
            after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns
        ) or total != before.st_size:
            raise ValueError("artifact changed during static identity inspection")
    finally:
        os.close(descriptor)

    if prefix[:4] == bytes.fromhex("cffaedfe") and len(prefix) >= 16:
        cpu_type = int.from_bytes(prefix[4:8], "little", signed=True)
        file_type = int.from_bytes(prefix[12:16], "little")
        fmt = "MACH_O_64_LE"
    else:
        cpu_type = None
        file_type = None
        fmt = "NOT_RECOGNIZED_MACH_O"
    return {
        "path": str(path), "size": total, "sha256": digest.hexdigest(), "format": fmt,
        "cpuType": cpu_type, "fileType": file_type,
        "adHocSignatureStatus": "NOT_SIGNED_BY_BUILD_COMMAND; cryptographic signature validation NOT_PERFORMED",
    }


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: vip-rul168-static-inspect-launcher.py ARTIFACT", file=sys.stderr)
        return 64
    import json
    print(json.dumps(inspect(Path(os.path.abspath(sys.argv[1]))), sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
