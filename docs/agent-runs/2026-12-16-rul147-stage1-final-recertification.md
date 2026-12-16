# VIP-RUL-147 — Stage 1 final recertification receipt

**Status:** `STAGE1_CERTIFIED_STATIC / STAGE2_AWAITING_OWNER_AUTHORIZATION`
**Authority:** RUL-145 Owner grants; RUL-146 controller-only isolated-worktree exception; RUL-147 bounded F12–F15 remediation.
**Controller:** `01a27cae-eb8f-72b1-901f-f27eb53a39a7`

## Final source and execution binding

- Repository: `Centaurioun/video-intelligence-pipeline`.
- Branch: `codex/vip-rul145-sandbox-qualification-stage1-20261216`.
- Worktree: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline`.
- Final qualification source commit/tree: `a34b3bd0b47ea082d946668abcba026583dbf262` / `3a614a634dbe38daabdf04ebf3df7baf147c4c4a`.
- Frozen engineering base: `f0f2238a063a93f9da214907b0abcf28aef00896` / `ce1215cff5d84610b30f021184eeadf0d40f01bb`.
- Canonical main observed by direct remote readback: `8b726fdb38835b808deddf6a654b22575abb3889`.
- Qualification worktree was isolated; only `apps/macos/VIPSandboxQualification/` source/docs and ignored `.build/stage1/` outputs were used. No product or production source changed.
- Source commits are signed; `git verify-commit` passed for the final source commit. Build outputs are ignored and were not committed.

## Final build and static artifact identity

- Xcode: `27.3 (27C47)`; selected developer directory `/Applications/Xcode.app/Contents/Developer`.
- Swift compiler: `/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc`, Swift `6.4.4`.
- SDK: `/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk`.
- Build tool: `/usr/bin/xcrun`, version `72`; target `arm64-apple-macosx13.0`.
- App bundle: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app`.
- App executable: `Contents/MacOS/VIPSandboxQualification`; size `141424` bytes; SHA-256 `6c0afc9dc8eab27dfbf3740f2b7797f75ba7bc4fc2edc3106c172f5520992f36`; thin arm64 Mach-O.
- Helper executable: `Contents/Helpers/VIPSandboxQualificationBridge`; size `212688` bytes; SHA-256 `8f31a7a7f1c0ee0bfd102f9e76750955f95c40220bcd075351d08d2ecd41aac9`; thin arm64 Mach-O.
- Standalone loopback control utility: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualificationLoopbackControl`; SHA-256 `cd1e7297681e28fbce0d6463610fef1e29dd4146a1033a9120c1161b331b0564`; thin arm64 Mach-O. It is not embedded in the app bundle and was not executed.
- App bundle identifier: `org.centaurioun.vip.sandbox-qualification`.
- Signing: helper first, then app; ad hoc (`codesign --sign -`), no certificate, provisioning profile, keychain change or network acquisition.
- Helper strict signature verification passed. App deep/strict signature verification passed. Both report valid on disk and satisfy designated requirements.
- App effective entitlements are exactly App Sandbox plus `com.apple.security.files.user-selected.read-only`; canonical entitlement XML SHA-256 `266f07f1f0cbe818aa41489ef1273c15e9cadfcb1885f827c4e056f7af818ee9`.
- Helper effective entitlements are exactly App Sandbox plus `com.apple.security.inherit`; canonical entitlement XML SHA-256 `367fd06da553732455876f7e31bd0abc7862848d7f1464f41eeadb6121efb568`.

## Canonical bundle manifest v1

- Manifest file: ignored local output `.build/stage1/bundle-manifest.v1`.
- SHA-256: `1da17c68fde6fa405a90d64ae8525cc87141facfeaf722b444a346dc10006ce4`.
- Independent reviewer recomputed the canonical bytes and confirmed byte-for-byte equality with the stored manifest; all `9` records matched.
- The manifest records the bundle root and all descendants. It has the fixed ASCII header, LF line endings, bytewise `LC_ALL=C` path ordering and explicit `D`, `F`, and `L` records for directories, regular files and symlinks. Records include type, relative path, applicable byte size and SHA-256; symlink records include the literal target. Paths use normalized relative POSIX syntax and control characters are rejected. Special file types abort. Directory permissions are excluded. Signed `Info.plist`, `_CodeSignature/CodeResources`, and executable bytes containing embedded signature metadata are included. The standalone controller and manifest file are outside the app bundle and excluded.
- Stage 1 artifact inspection found no symlinks or special files in the app bundle.

The exact manifest was generated after final app signing. The previous SHA/path-only manifest schema and its digest are superseded historical evidence; prior receipts and artifact identities remain preserved unchanged.

## F12–F15 source disposition

- **F12 — bounded writes and lifecycle:** the synthetic scratch attempt is finite (requested `257 MiB` against a proposed `256 MiB` image), writes in bounded chunks, checks cancellation and the shared monotonic deadline, and records requested/successful bytes separately from capacity, other I/O, deadline and cancellation outcomes. App/helper/child deadlines are propagated. Process output distinguishes termination requested/observed, exit status, helper reap and descendant observation. It reports one descendant exit only when that child printed a completed status; all other descendants remain `NOT_OBSERVED`. A future Stage 2 outer watchdog and explicit escalation are required.
- **F13 — network measurement:** targets are fixed to `127.0.0.1:49152/TCP`, `[::1]:49153/TCP`, and `127.0.0.1:49154/UDP`. Request and acknowledgement strings carry the attempt correlation ID. The separate control utility proves endpoint availability before app execution. Each protocol has a 30-second positive-control window followed by a 20-second app-probe observation window; poll failures and non-arrival timeouts are separately labelled. UDP uses a connected loopback socket and receiver-side evidence. Refusal, send success, or receiver non-arrival alone remains inconclusive; results do not establish universal egress denial.
- **F14 — exact sentinels:** only the two frozen synthetic paths in the Stage 2 request are accepted. Parent and file device/inode, regular-file type and initial size are supplied from separately recorded Owner fixture preparation. Descriptor-relative `openat` traversal uses `O_NOFOLLOW`; the helper never creates, truncates or overwrites a sentinel and aborts on identity mismatch.
- **F15 — scratch identity:** the helper opens the exact attempt mount through no-follow component traversal, verifies the mounted volume UUID, verifies filesystem identity differs from the containing volume, and records available capacity. It creates an exclusive attempt-private directory and exclusive file and reports their device/inode identities. Path operations are descriptor-relative. Aggregate writable-state quota is explicitly `NOT_ESTABLISHED`.
- The app/helper/controller contain no default probe execution. The app requires `--stage2-inert-once`; the Bridge’s ordinary mode exits without a probe; the control utility requires an explicit listener or positive-control mode.
- Stage 1 did not launch the app, helper or control utility; create or mount an image; execute a listener/probe; access the runtime, Python interpreter, media, models or providers; or change host/security settings. No behavioral tests were run. Behavioral RED/GREEN evidence is `DEFERRED_PENDING_STAGE2_AUTHORIZATION`.

## Independent review

- Source review: `READY` for exact final source commit/tree above. The reviewer inspected F12–F15, manifest schema, Stage 1 inertness and Stage 2 boundaries. This was an independent read-only Codex reviewer lane under the RUL-146 fallback, not a native-root worker and not runtime verification.
- Artifact review: `READY` for the exact final source/build. It independently recomputed app/helper hashes and manifest bytes, verified signatures, architecture and effective entitlements. No app/helper/controller launch or probe occurred.
- Reviews establish static identity and source-level safeguards only. They do not establish runtime sandbox enforcement or behavior.

## Lane A and remaining boundaries

- RUL-140-A: `ESCAPED_TARGET_NOT_INSPECTED`. All authorized venv entrypoints resolve to `/Users/yusuf/.local/share/uv/python/cpython-3.13-macos-aarch64-none/bin/python3.13`, outside the authorized root. The target remains uninspected pending a separate exact Owner grant. Python/PyTorch compatibility is `NOT_OBSERVED`.
- Stage 2 app/helper launch, sentinel creation, sparse image creation/mount, loopback listeners/positive controls, MPS operation and bounded synthetic probes remain `AWAITING_OWNER_AUTHORIZATION`.
- Runtime-root access, Python execution/import, model acquisition/inference, media/archive access, providers/cloud, production app/Bridge operation, T10-B1, D2/D3/RUL-130B, host/security changes, qualification integration, canonical-main mutation, product acceptance and Gate promotion remain held.
- RUL-059 and RUL-060 remain unresolved.

## Publication and remote readback

This receipt is intended for publication on the existing qualification branch using a signed commit and a normal non-force push only after final validation. The engineering branch remains at `f0f2238a063a93f9da214907b0abcf28aef00896`; canonical main remains at `8b726fdb38835b808deddf6a654b22575abb3889`. No engineering or canonical-main integration is authorized.
