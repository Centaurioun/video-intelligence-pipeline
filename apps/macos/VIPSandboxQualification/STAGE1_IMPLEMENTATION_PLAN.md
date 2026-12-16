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
4. **Implementation:** compile the app, helper, and fixed-loopback controller with the installed Xcode toolchain, assemble the app bundle in the isolated `.build/stage1` directory, sign the helper before the app with ad hoc signatures, and statically read back both identities and entitlements.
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
- `Sources/Bridge/VIPSandboxQualificationBridge.swift` (future correlated loopback, frozen sentinel, attempt-bound scratch-volume, and bounded descendant fixtures)
- `Sources/Control/VIPSandboxQualificationLoopbackControl.swift` (future fixed-loopback receiver and positive-control utility; compiled in Stage 1 but never executed)

Expected signed artifacts (local, ignored, never committed):

- `apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app`
- `.../Contents/MacOS/VIPSandboxQualification`
- `.../Contents/Helpers/VIPSandboxQualificationBridge`
- `.../.build/stage1/VIPSandboxQualificationLoopbackControl` (local control utility, never executed in Stage 1)

All explicit build outputs, module caches, and temporary files are confined below `apps/macos/VIPSandboxQualification/.build/stage1/`. No Xcode project/package resolution is used; the existing Swift compiler and SDK compile the three Swift source files directly. No signing identity, certificate, keychain, or provisioning profile is required.

## Frozen host/toolchain selection

- Host architecture: `arm64`.
- Xcode: `27.3 (27C47)`.
- macOS SDK: `27.3`, resolved from `/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk`.
- Swift compiler: `/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc`, Swift `6.4.4` (as reported by the selected `/Applications/Xcode.app` toolchain).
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
/usr/bin/xcrun --sdk macosx swiftc -parse-as-library -target arm64-apple-macosx13.0 -sdk "$SDK" -module-cache-path "$OUT/swift-module-cache" -framework Foundation -o "$OUT/VIPSandboxQualificationLoopbackControl" "$QUAL_ROOT/Sources/Control/VIPSandboxQualificationLoopbackControl.swift"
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

After signing, generate `.build/stage1/bundle-manifest.v1` from the exact app bundle and hash that manifest. Canonical schema: ASCII header `VIP-RUL-147-CANONICAL-BUNDLE-MANIFEST<TAB>1<LF>`; one LF-terminated tab-delimited record for every bundle entry, including the root directory, with paths sorted bytewise under `LC_ALL=C` by relative POSIX path. `D<TAB>0<TAB>-<TAB><relative-path>` represents a directory; `F<TAB><decimal-byte-size><TAB><lowercase-SHA256-of-file-bytes><TAB><relative-path>` represents a regular file; `L<TAB><literal-target-byte-size><TAB><lowercase-SHA256-of-literal-target-bytes><TAB><relative-path><TAB><literal-target>` represents a symlink. Other file types abort generation. Paths and symlink targets must be printable ASCII and contain no tab, CR or LF; paths have no leading slash, `.` or `..` component, and use `/`. Directories use size `0` and digest `-`; record fields have no escaping because control characters are rejected. Empty directories remain represented. All post-sign files are included, including `Contents/Info.plist` and `Contents/_CodeSignature/CodeResources`; directory permission bits are not included. The manifest itself and standalone controller are outside the app bundle and excluded. Stage 1 found no symlinks or special files. Independent recomputation must apply this exact schema to the exact final signed bundle, then SHA-256 the serialized manifest. Do not include the ignored `.build` tree in the source commit. Do not run any executable, app bundle, `open`, `xcrun simctl`, listener, positive control, probe, or behavioral test.

## Deferred evidence and aborts

RUL-147 static safeguards: sentinel opens require a frozen exact path plus Owner-recorded parent-directory and file device/inode, regular-file type and expected initial size; each attempt parent must be created exclusively from a previously absent exact path during separately authorized Stage 2 preparation. Descriptor-relative traversal uses `O_NOFOLLOW`, and targets are never created or truncated. Loopback targets are fixed to `127.0.0.1:49152/TCP`, `[::1]:49153/TCP`, and `127.0.0.1:49154/UDP`; correlation IDs and acknowledgements are required, with a separate positive-control exchange designed to prove endpoint availability. The receiver waits up to 30 seconds for each positive control and, after observing it, records app-probe arrival or non-arrival over a separate 20-second window; poll errors remain distinct. A non-arrival event is inconclusive, not denial proof. Error labels preserve inconclusive outcomes; send success or TCP refusal alone is not a denial claim. Scratch opens the exact attempt mount without symlink traversal, verifies its filesystem identity differs from the containing volume, compares the expected volume UUID, records `statfs` identity/capacity and created directory/file device/inode, creates an exclusive attempt-private directory and exclusive file, and reports requested/successful bytes, capacity errors, other I/O errors, deadline and cancellation separately. Loopback socket timeouts are reduced to the remaining shared monotonic deadline before blocking I/O. The finite requested write is 257 MiB against the proposed 256 MiB image; no aggregate quota claim is made. Process output distinguishes termination requests, observed exit/reap status and descendant observations; descendants remain `NOT_OBSERVED` absent explicit child output. One monotonic deadline is passed through app, helper and child operations; a future Stage 2 outer watchdog is required. These are source-level safeguards only, unexecuted and unverified behaviorally. The Owner must provision a fresh attempt-private image and record UUID, mount point and filesystem identity before a future run. Stage 1 compilation/signature/entitlement identity do not show sandbox enforcement, network denial, filesystem denial, scratch capacity, lifecycle behavior, Metal/MPS behavior, Python/PyTorch compatibility, or runtime-root access. Each remains a separate result category requiring explicit Stage 2 authorization. No tests run in Stage 1 because behavioral verification requires launching the artifact.

Abort before further writes if a pinned tool path/version does not match observation, any source or generated output would escape the qualification root, signature verification fails, effective entitlements differ, or build/signing requires network, packages, certificates, provisioning, keychain changes, host security changes, or an app/helper launch.
