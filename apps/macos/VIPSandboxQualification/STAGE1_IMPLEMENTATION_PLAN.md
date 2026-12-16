# RUL-145 Stage 1 implementation plan

## Frozen execution binding

- Repository: `/Users/yusuf/Repos/video-intelligence-pipeline`
- Worktree: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline`
- Branch: `codex/vip-rul145-sandbox-qualification-stage1-20261216`
- Base commit/tree: `f0f2238a063a93f9da214907b0abcf28aef00896` / `ce1215cff5d84610b30f021184eeadf0d40f01bb`
- Exclusive source ownership: `apps/macos/VIPSandboxQualification/`
- Bundle identifier: `org.centaurioun.vip.sandbox-qualification`
- Controller-only continuation: RUL-146, after one failed native dispatch; exact error and no-thread result will be recorded in the RUL-145 receipt.

## Six-cycle refinement

1. **User value:** produce a separate, statically verifiable macOS qualification app/helper for a later, separately authorized inert containment attempt.
2. **Evidence:** the accepted RUL-142 design selects `APP_SANDBOX_HELPER`; RUL-143 keeps runtime access disabled in Stage 1; no source root or app project exists at the frozen base.
3. **Boundary:** create only a sandboxed informational app and inherited helper with the exact accepted entitlements. No third-party packages, production VIP sources, runtime paths, or media are inputs.
4. **Implementation:** compile two standalone Swift targets with the installed Xcode toolchain, assemble the app bundle in the isolated `.build/stage1` directory, sign the helper before the app with ad hoc signatures, and statically read back both identities and entitlements.
5. **Failure review:** stop if the compiler/SDK is absent, signing requires a certificate/keychain/provisioning change, entitlements differ, or any command would launch an artifact, mount an image, access the runtime, or use the network. Behavioral isolation remains untested.
6. **Verification:** validate plist syntax, build exit status, `codesign --verify`, effective entitlements, executable hashes, static architecture, a sorted relative-path bundle manifest digest, and source-to-artifact commit/tree. Independent read-only review is required; absence of a reviewer means `STAGE1_ARTIFACTS_PREPARED / INDEPENDENT_REVIEW_PENDING`.

## Source and artifact paths

Committed qualification source/configuration:

- `STAGE1_IMPLEMENTATION_PLAN.md`
- `.gitignore`
- `Info.plist`
- `Entitlements/App.entitlements`
- `Entitlements/Helper.entitlements`
- `Sources/App/VIPSandboxQualificationApp.swift` (status UI, explicitly gated future attempt dispatch, synthetic Metal/MPS matrix case)
- `Sources/Bridge/VIPSandboxQualificationBridge.swift` (future loopback-only, exact sentinel-path, bounded scratch-volume, and bounded descendant fixtures)

Expected signed artifacts (local, ignored, never committed):

- `apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app`
- `.../Contents/MacOS/VIPSandboxQualification`
- `.../Contents/Helpers/VIPSandboxQualificationBridge`

All explicit build outputs, module caches, and temporary files are confined below `apps/macos/VIPSandboxQualification/.build/stage1/`. No Xcode project/package resolution is used; the existing Swift compiler and SDK compile the two source files directly. No signing identity, certificate, keychain, or provisioning profile is required.

## Frozen host/toolchain selection

- Host architecture: `arm64`.
- Xcode: `27.3 (27C47)`.
- macOS SDK: `27.3`, resolved from `/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk`.
- Swift compiler: `/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc`, Swift `6.3.3`.
- Build tool: `/usr/bin/xcrun`, Xcode `27.3`.
- Deployment target: `macOS 13.0`, architecture `arm64`.
- Sign/verify tool: `/usr/bin/codesign`. Its `--version` option is unsupported; the tool path and supported command syntax are recorded instead.

## Entitlements

`Entitlements/App.entitlements` contains exactly:

- `com.apple.security.app-sandbox = true`
- `com.apple.security.files.user-selected.read-only = true`

`Entitlements/Helper.entitlements` contains exactly:

- `com.apple.security.app-sandbox = true`
- `com.apple.security.inherit = true`

No network, incoming-server, user-selected write, broad filesystem, app-group, debugger, or unrelated entitlement is allowed. The runtime-root bookmark/access case is omitted, disabled, and unexecuted in Stage 1.

## Exact build and static verification commands

Run from the isolated worktree root. Define the fixed paths without globbing:

```sh
QUAL_ROOT=/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification
OUT="$QUAL_ROOT/.build/stage1"
SDK=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk
export TMPDIR="$OUT/tmp"
export CLANG_MODULE_CACHE_PATH="$OUT/clang-module-cache"
mkdir -p "$OUT/tmp" "$OUT/clang-module-cache" "$OUT/VIPSandboxQualification.app/Contents/MacOS" "$OUT/VIPSandboxQualification.app/Contents/Helpers"
plutil -lint "$QUAL_ROOT/Info.plist" "$QUAL_ROOT/Entitlements/App.entitlements" "$QUAL_ROOT/Entitlements/Helper.entitlements"
/usr/bin/xcrun --sdk macosx swiftc -parse-as-library -target arm64-apple-macosx13.0 -sdk "$SDK" -module-cache-path "$OUT/swift-module-cache" -framework SwiftUI -framework Foundation -framework Metal -framework MetalPerformanceShaders -o "$OUT/VIPSandboxQualification.app/Contents/MacOS/VIPSandboxQualification" "$QUAL_ROOT/Sources/App/VIPSandboxQualificationApp.swift"
/usr/bin/xcrun --sdk macosx swiftc -parse-as-library -target arm64-apple-macosx13.0 -sdk "$SDK" -module-cache-path "$OUT/swift-module-cache" -framework Foundation -o "$OUT/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge" "$QUAL_ROOT/Sources/Bridge/VIPSandboxQualificationBridge.swift"
/bin/cp "$QUAL_ROOT/Info.plist" "$OUT/VIPSandboxQualification.app/Contents/Info.plist"
/usr/bin/codesign --force --sign - --identifier org.centaurioun.vip.sandbox-qualification.bridge --entitlements "$QUAL_ROOT/Entitlements/Helper.entitlements" "$OUT/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge"
/usr/bin/codesign --force --sign - --identifier org.centaurioun.vip.sandbox-qualification --entitlements "$QUAL_ROOT/Entitlements/App.entitlements" "$OUT/VIPSandboxQualification.app"
/usr/bin/codesign --verify --strict --verbose=2 "$OUT/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge"
/usr/bin/codesign --verify --strict --deep --verbose=2 "$OUT/VIPSandboxQualification.app"
/usr/bin/codesign -d --entitlements :- "$OUT/VIPSandboxQualification.app"
/usr/bin/codesign -d --entitlements :- "$OUT/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge"
/usr/bin/file "$OUT/VIPSandboxQualification.app/Contents/MacOS/VIPSandboxQualification" "$OUT/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge"
/usr/bin/shasum -a 256 "$OUT/VIPSandboxQualification.app/Contents/MacOS/VIPSandboxQualification" "$OUT/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge"
```

After signing, from `$OUT`, run `find VIPSandboxQualification.app -type f -print0 | LC_ALL=C sort -z | xargs -0 /usr/bin/shasum -a 256 > bundle-manifest.sha256`, then `/usr/bin/shasum -a 256 bundle-manifest.sha256`. This creates sorted relative paths and a reproducible manifest digest. Do not include the ignored `.build` tree in the source commit. Do not run either executable, app bundle, `open`, `xcrun simctl`, any probe, or any behavioral test.

## Deferred evidence and aborts

The app/helper sources include the planned synthetic/negative Stage 2 fixture entrypoints, but no probe runs unless an explicit `--stage2-inert-once` argument is supplied after a separate grant. Runtime access is absent from these sources. Following independent review, the fixtures require one fixed user-sentinel root (`/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/<attempt>/sentinel.bin`) traversed with descriptor-relative `openat` calls and `O_NOFOLLOW`; an expected scratch-volume UUID, a mount directory opened component-by-component with `O_NOFOLLOW`, a fresh attempt directory created with `mkdirat`, and an exclusive/no-follow scratch file capped at 256 MiB; and one monotonic 180-second deadline propagated through the MPS wait, helper, and descendants. Each process arms an alarm against that shared deadline; the app terminates and reaps the helper if its remaining deadline expires. TCP errors remain cause-undetermined and UDP reports local submission only; neither result proves policy denial. These are static source safeguards only; their runtime behavior remains unverified. The Owner must provision a fresh attempt-private 256 MiB image and verify its filesystem capacity/UUID before any future run; the code does not independently prove image privacy or aggregate writable-state enforcement. Stage 1 compilation/signature/entitlement identity do not show sandbox enforcement, network denial, filesystem denial, scratch capacity, lifecycle behavior, Metal/MPS behavior, Python/PyTorch compatibility, or runtime-root access. These remain separate future result categories and require explicit Stage 2 authorization. No tests are run under Stage 1 because the behavioral tests require launching the artifact.

Abort before further writes if a pinned tool path/version does not match observation, any source or generated output would escape the qualification root, signature verification fails, effective entitlements differ, or build/signing requires network, packages, certificates, provisioning, keychain changes, host security changes, or an app/helper launch.
