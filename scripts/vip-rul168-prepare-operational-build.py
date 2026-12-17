#!/usr/bin/env python3
"""Generate non-circular, candidate-bound Swift build identity constants."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import plistlib
import stat
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
BUILD_ROOT = REPO / "apps/macos/VIPSandboxQualification/.build/rul157-activation-tests"
SWIFTC = Path("/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc")
SWIFT_FRONTEND = SWIFTC.with_name("swift-frontend")
SDK = Path("/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk")
MANIFEST_SHA256 = "f5dbf91d3873f393fe1095763070444ebf7932cfa610e623b49c0340f6bb0a9a"
TARGET = "arm64-apple-macosx13.0"
FLAGS = ["-D", "VIP_STAGE2_OPERATIONAL_BUILD", "-D", "VIP_STAGE2_OPERATIONAL_LAUNCHER_ENTRYPOINT"]
SOURCES = [
    "apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift",
    "apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ActivationRecord.swift",
    "apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SentinelIdentityCapture.swift",
    "apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SystemToolIdentity.swift",
    "apps/macos/VIPSandboxQualification/Sources/Harness/Stage2OperationalDispatcher.swift",
    "apps/macos/VIPSandboxQualification/Sources/Harness/Stage2DarwinOperationalEffects.swift",
    "apps/macos/VIPSandboxQualification/Sources/Harness/Stage2OperationalLauncher.swift",
]
BUILD_COMMAND = "scripts/build-vip-rul168-operational-launcher.sh"
MANIFEST_PATH = "docs/agent-runs/2026-12-17-rul164-stage2-operation-manifest-v2.json"
BUILD_INPUTS = SOURCES + [MANIFEST_PATH, BUILD_COMMAND, "scripts/vip-rul168-prepare-operational-build.py"]


def read_regular_nofollow(path: Path, limit: int) -> bytes:
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_size < 0 or before.st_size > limit:
            raise ValueError(f"not a bounded regular file: {path}")
        with os.fdopen(os.dup(fd), "rb") as stream:
            value = stream.read(limit + 1)
        after = os.fstat(fd)
        if (len(value) != before.st_size or before.st_dev != after.st_dev or before.st_ino != after.st_ino
                or before.st_size != after.st_size or before.st_mtime_ns != after.st_mtime_ns
                or before.st_ctime_ns != after.st_ctime_ns):
            raise ValueError(f"file changed during identity read: {path}")
        return value
    finally:
        os.close(fd)


def require_directory_chain_without_symlinks(path: Path) -> None:
    current = Path(path.anchor)
    for component in path.parts[1:]:
        current = current / component
        info = current.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"build path contains a symlink or non-directory component: {current}")


def main() -> int:
    if len(sys.argv) != 4:
        print("usage: vip-rul168-prepare-operational-build.py OUT_DIR SOURCE_COMMIT SOURCE_TREE", file=sys.stderr)
        return 64
    out_dir = Path(os.path.abspath(sys.argv[1]))
    source_commit, source_tree = sys.argv[2:]
    if len(source_commit) != 40 or any(c not in "0123456789abcdef" for c in source_commit):
        raise ValueError("invalid source commit")
    if len(source_tree) != 40 or any(c not in "0123456789abcdef" for c in source_tree):
        raise ValueError("invalid source tree")
    observed_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
        check=True, capture_output=True, text=True).stdout.strip()
    observed_tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=REPO,
        check=True, capture_output=True, text=True).stdout.strip()
    if (observed_commit, observed_tree) != (source_commit, source_tree):
        raise ValueError("declared build source identity differs from current committed HEAD/tree")
    exact_inputs = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", *BUILD_INPUTS], cwd=REPO)
    if exact_inputs.returncode != 0:
        raise ValueError("selected source, manifest, or build command differs from committed HEAD")
    if out_dir.parent != BUILD_ROOT or not out_dir.name.startswith("rul168-operational-launcher-"):
        raise ValueError("output must be a fresh RUL-168 child of the authorized synthetic build root")
    require_directory_chain_without_symlinks(REPO)
    require_directory_chain_without_symlinks(BUILD_ROOT)
    if out_dir.parent.resolve() != BUILD_ROOT:
        raise ValueError("build output parent does not resolve to the exact authorized build root")
    if out_dir.exists() or out_dir.is_symlink():
        raise ValueError("build output already exists")
    out_dir.mkdir(parents=True, mode=0o700)
    (out_dir / "module-cache").mkdir(mode=0o700)

    link_target = os.readlink(SWIFTC)
    if link_target != SWIFT_FRONTEND.name:
        raise ValueError("swiftc link target differs from the frozen Xcode toolchain identity")
    compiler_identity = read_regular_nofollow(SWIFT_FRONTEND, 256 * 1024 * 1024)
    compiler_sha256 = hashlib.sha256(compiler_identity).hexdigest()
    sdk_settings_bytes = read_regular_nofollow(SDK / "SDKSettings.plist", 2 * 1024 * 1024)
    sdk_settings = plistlib.loads(sdk_settings_bytes)
    sdk_version = str(sdk_settings.get("Version", "NOT_OBSERVED"))
    manifest = read_regular_nofollow(REPO / MANIFEST_PATH, 1_048_576)
    document = json.loads(manifest)
    if document.get("integrity", {}).get("canonicalPayloadSHA256") != MANIFEST_SHA256:
        raise ValueError("committed manifest declaration does not match the frozen digest")
    compiler_version = subprocess.run([str(SWIFTC), "--version"], check=True, capture_output=True,
        text=True).stdout.strip()
    commitment = {
        "format": "VIP-RUL-168-BUILD-INPUT-COMMITMENT-v1",
        "sourceCommit": source_commit,
        "sourceTree": source_tree,
        "manifestSHA256": MANIFEST_SHA256,
        "compilerPath": str(SWIFTC),
        "compilerLinkTarget": link_target,
        "compilerResolvedPath": str(SWIFT_FRONTEND),
        "compilerSHA256": compiler_sha256,
        "compilerVersion": compiler_version,
        "sdkPath": str(SDK),
        "sdkVersion": sdk_version,
        "sdkSettingsSHA256": hashlib.sha256(sdk_settings_bytes).hexdigest(),
        "target": TARGET,
        "flags": FLAGS,
        "orderedSources": SOURCES,
        "buildCommand": BUILD_COMMAND,
        "buildCommandSHA256": hashlib.sha256(read_regular_nofollow(REPO / BUILD_COMMAND, 64 * 1024)).hexdigest(),
        "identityGenerator": "scripts/vip-rul168-prepare-operational-build.py",
    }
    commitment_bytes = json.dumps(commitment, sort_keys=True, separators=(",", ":")).encode("utf-8")
    build_input_sha256 = hashlib.sha256(commitment_bytes).hexdigest()
    swift = (
        "// Generated only beneath the isolated RUL-168 synthetic build root.\n"
        "enum Stage2OperationalCompiledBuildIdentity {\n"
        "    static let current = Stage2OperationalBuildIdentity(\n"
        f'        sourceCommit: "{source_commit}", sourceTree: "{source_tree}",\n'
        f'        manifestSHA256: "{MANIFEST_SHA256}", buildInputCommitmentSHA256: "{build_input_sha256}")\n'
        "}\n"
    )
    with (out_dir / "Stage2OperationalCompiledBuildIdentity.swift").open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(swift)
    (out_dir / "build-input-commitment.json").write_bytes(commitment_bytes + b"\n")
    print(f"BUILD_INPUT_COMMITMENT_SHA256={build_input_sha256}")
    print(f"GENERATED_BUILD_IDENTITY={out_dir / 'Stage2OperationalCompiledBuildIdentity.swift'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
