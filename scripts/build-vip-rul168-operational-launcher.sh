#!/bin/zsh
set -euo pipefail

if [[ $# -ne 1 ]]; then
  print -u2 -- "usage: scripts/build-vip-rul168-operational-launcher.sh FRESH_OUTPUT_DIR"
  exit 64
fi

repo_root="$(git rev-parse --show-toplevel)"
expected_root="$repo_root/apps/macos/VIPSandboxQualification/.build/rul157-activation-tests"
output_dir="$1"
case "$output_dir" in
  "$expected_root"/rul168-operational-launcher-*) ;;
  *) print -u2 -- "output must be a fresh child of the authorized RUL-157 synthetic build root"; exit 64 ;;
esac

swiftc_path="/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"
sdk_path="/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk"
source_commit="$(git rev-parse HEAD)"
source_tree="$(git rev-parse 'HEAD^{tree}')"

/usr/bin/python3 "$repo_root/scripts/vip-rul168-prepare-operational-build.py" \
  "$output_dir" "$source_commit" "$source_tree"

exec "$swiftc_path" \
  -sdk "$sdk_path" \
  -target arm64-apple-macosx13.0 \
  -module-cache-path "$output_dir/module-cache" \
  -D VIP_STAGE2_OPERATIONAL_BUILD \
  -D VIP_STAGE2_OPERATIONAL_LAUNCHER_ENTRYPOINT \
  "$repo_root/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift" \
  "$repo_root/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ActivationRecord.swift" \
  "$repo_root/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SentinelIdentityCapture.swift" \
  "$repo_root/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SystemToolIdentity.swift" \
  "$repo_root/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2OperationalDispatcher.swift" \
  "$repo_root/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2DarwinOperationalEffects.swift" \
  "$repo_root/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2OperationalLauncher.swift" \
  "$output_dir/Stage2OperationalCompiledBuildIdentity.swift" \
  -o "$output_dir/VIPStage2OperationalLauncher"
