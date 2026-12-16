# VIP-RUL-160 — Static Tool Identity and Activation Reconciliation

**Status:** `BLOCKED_WITH_EXACT_MATERIAL_REASON`
**Authority:** bounded static identity acquisition under RUL-160
**Qualification branch:** `codex/vip-rul145-sandbox-qualification-stage1-20261216`
**Stage 2 operational execution:** `NOT_AUTHORIZED`

## RUL-159 adjudication and source reconciliation

`RUL159_ADJUDICATION_RECORDED`: `VERIFIED`. The Principal Architect accepted the bounded synthetic isolation checkpoint, including the two 42/42 synthetic regression results, while preserving F32/F33 deviations as confirmed and not retrospectively authorized. F33 prospective isolation is accepted; historical-root integrity remains `UNRESOLVED`. No historical root was inspected or modified during this RUL-160 continuation.

`INDEPENDENT_REPRODUCTION_SOURCE_EQUIVALENCE`: `VERIFIED`. The two actual Swift build inputs have identical Git blobs at the reviewed candidate `8ef698d2fa6b1be02c989ab7b1c1f4d8c023a3ca`, independent reproduction checkout `0480c1ac0c1ea4604cc08d532e3e587b6e541e98`, and qualification HEAD `aea21c80365b2c0576dbe278f8c77058a4d55230`:

| Build input | Blob at all three revisions |
|---|---|
| `apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift` | `6f21e50f3537449232bee435ee5fb12262952add` |
| `apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift` | `8f4817f9a7fe5bffc977dce7e04c0449a22fd9b6` |

The documented independent compile used the same Swift 6 toolchain path, macOS 27.3 SDK path, arm64 target and these two source files. No regression suite was rerun for this reconciliation.

## Static inspector and independent review

`STATIC_INSPECTOR_SOURCE_IDENTITY`: qualification source commit `881dea41e22f5efea4e0661a0d1580b22f4a35ed`, tree `457a3f37aeb70bb8dbc63bcaab0ba0b8b3c2536f`, source blob `e9437caba2ae1520c802502ddad1f6d950e4bb54` at `apps/macos/VIPSandboxQualification/Sources/Qualification/StaticToolIdentityInspector.swift`. The commit signature was verified. The independent reviewer returned `READY` on this exact source blob before it was compiled or executed; the review found no arbitrary-path input, subprocess launch, or file write. It confirmed descriptor-relative `fstatat(AT_SYMLINK_NOFOLLOW)` / `openat(O_NOFOLLOW)` traversal, pinned parent descriptors, identity comparisons and literal `readlinkat` handling.

Exact compile command:

```sh
/usr/bin/swiftc -sdk /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk -target arm64-apple-macosx13.0 apps/macos/VIPSandboxQualification/Sources/Qualification/StaticToolIdentityInspector.swift -framework CryptoKit -o apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/StaticToolIdentityInspector-rul160-20261217-01
```

Compile exit status: `0`, no compiler output. The output used a fresh exclusive name beneath the authorized RUL-157 synthetic root. The single inspection invocation was:

```sh
apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/StaticToolIdentityInspector-rul160-20261217-01
```

Exit status: `0`; no child processes, network requests, or report-file writes. Structured evidence was emitted to stdout. No listed utility was executed. The inspector read only the exact eight targets and necessary path components, and did not inspect historical test roots, an interpreter, runtime, model, media or archive.

## Eight exact target results

Each target resolved through no-follow component checks to a regular file; no symlink or redirection was observed. For all targets, before/after device, inode, owner, group, mode, size, mtime and ctime matched. All were regular executable files (`0100755`) owned by `0:0` on device `16777229`. Static format identification was limited to magic bytes; it does not establish provenance, signature validity or safe behavior.

| Exact authorized path | Inode | Size (bytes) | SHA-256 | Static result |
|---|---:|---:|---|---|
| `/usr/bin/codesign` | `1152921500312607711` | `973408` | `d517c9be608ffd266ec106c685e880cda71abc94001450e36d2476016406dd1e` | `FAT_MACH_O`; `VERIFIED_STATIC_IDENTITY` |
| `/usr/bin/shasum` | `1152921500312608709` | `9979` | `0812595f981a26f813d98dc380af14d4af427626c9339eda29eb849ae13de1e3` | Script/shebang detected; `VERIFIED_STATIC_IDENTITY`; interpreter not inspected |
| `/bin/mkdir` | `1152921500312607345` | `166816` | `66709e3c4d94672a1599c16696714744dd56beabf76aa498de0c2f7b87e6736e` | `FAT_MACH_O`; `VERIFIED_STATIC_IDENTITY` |
| `/usr/bin/hdiutil` | `1152921500312608024` | `763552` | `82b49498870a824e8dcbddee86ee8f321a0b5d3577d5e171f94c357892e555ff` | `FAT_MACH_O`; `VERIFIED_STATIC_IDENTITY` |
| `/usr/sbin/diskutil` | `1152921500312611992` | `2971200` | `81c90e225c6c28f812d2f2563be7fefa630266b592ca2fe02fe590fd67fca5ac` | `FAT_MACH_O`; `VERIFIED_STATIC_IDENTITY` |
| `/usr/libexec/PlistBuddy` | `1152921500312610509` | `239088` | `a0c4bd88dd6a4e9d1f4693a5aa4123d595fe396a6d871d5a29790a829f1831d3` | `FAT_MACH_O`; `VERIFIED_STATIC_IDENTITY` |
| `/bin/df` | `1152921500312607323` | `184496` | `eb5b6b85a37afa7b201baada03cc6b4173bbdcdd07e4fae586dfd6841ea2f1db` | `FAT_MACH_O`; `VERIFIED_STATIC_IDENTITY` |
| `/usr/bin/stat` | `1152921500312608631` | `184112` | `2dc55748b64cf63d2452300bcf2cd3fc337425e76c76f8c484212026840d5a3c` | `FAT_MACH_O`; `VERIFIED_STATIC_IDENTITY` |

All identities are static observations at inspection time and proposed commitments for a later authorized preflight. They do not prove Apple provenance/authenticity, code-signature validity, execution safety, runtime compatibility, transitive interpreter/library identity, or Stage 2 readiness.

`INSPECTION_BUDGET_RESULTS`: `VERIFIED_WITH_COOPERATIVE_LIMITS`. Aggregate bytes hashed: `5,492,651` of `268,435,456`; largest file: `2,971,200` of `67,108,864` bytes; total elapsed: `18,500,750 ns` of `120,000,000,000 ns`. Per-target measured times were all below `15,000,000,000 ns` (maximum `7,761,042 ns`). Limits were checked cooperatively using a monotonic clock and bounded reads; no independent hard-timeout mechanism was used. No retry occurred.

`STATIC_IDENTITY_BASELINE_STATUS`: all eight exact regular-file content identities are `VERIFIED_STATIC_IDENTITY`; operational preflight execution and compatibility remain `NOT_ESTABLISHED`.

## Final activation packet reconciliation

`FINAL_OPERATION_MANIFEST_SHA256`: `ea66c5d5cb08479d1d5c743fab4637cb77a618a7266def61ad543b5ebf404235`, carried from the signed RUL-156 preparation receipt. The current manifest Git blob `3460f0e9e69e15c70086eeee3452b63c872e0af6` matches the blob at that receipt's candidate commit `a064a05c2fd7fa9daaeb64aea0e82d256adcf1b4`, so the manifest bytes have not changed since that recorded digest.

`FINAL_ACTIVATION_SOURCE_SHA_AND_TREE`: the exact reviewed Stage 2 harness source remains `8ef698d2fa6b1be02c989ab7b1c1f4d8c023a3ca` / `587648799814f685e9daa09d927d1c1c6c52ceed`; the current harness source blob is unchanged at `6f21e50f3537449232bee435ee5fb12262952add`. Qualification snapshot after adding the inspector is `881dea41e22f5efea4e0661a0d1580b22f4a35ed` / `457a3f37aeb70bb8dbc63bcaab0ba0b8b3c2536f`.

Accepted Stage 1 commitments remain the signed source `a34b3bd0b47ea082d946668abcba026583dbf262` / tree `3a614a634dbe38daabdf04ebf3df7baf147c4c4a`, with no rebuild, re-sign or launch:

| Artifact | Exact path | SHA-256 |
|---|---|---|
| App executable | `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/MacOS/VIPSandboxQualification` | `6c0afc9dc8eab27dfbf3740f2b7797f75ba7bc4fc2edc3106c172f5520992f36` |
| Helper executable | `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge` | `8f31a7a7f1c0ee0bfd102f9e76750955f95c40220bcd075351d08d2ecd41aac9` |
| Loopback control | `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualificationLoopbackControl` | `cd1e7297681e28fbce0d6463610fef1e29dd4146a1033a9120c1161b331b0564` |
| Bundle manifest | Accepted Stage 1 bundle manifest | `1da17c68fde6fa405a90d64ae8525cc87141facfeaf722b444a346dc10006ce4` |
| App effective entitlements | Accepted Stage 1 readback | `266f07f1f0cbe818aa41489ef1273c15e9cadfcb1885f827c4e056f7af818ee9` |
| Helper effective entitlements | Accepted Stage 1 readback | `367fd06da553732455876f7e31bd0abc7862848d7f1464f41eeadb6121efb568` |

The current manifest identifies proposed attempt `rul156-20261216-b`, consumed predecessor `rul147-20261216-a`, and `operationalDispatchEnabled: false`. Its bounded proposal includes one 180-second global attempt, operational activity ending by 150 seconds with a 30-second stop/reap reserve, TERM grace at most 5 seconds, direct-child reap at most 10 seconds, and a separate post-attempt evidence window at most 30 seconds. The separate optional non-force detach is at most 10 seconds and requires its own grant.

Proposed mutation scope, if later separately authorized, is limited to:

- Attempt root `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage2/rul156-20261216-b/` and one 256 MiB APFS sparse image at `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage2/rul156-20261216-b/scratch.sparseimage`.
- Mount `/Volumes/VIPRUL142-rul156-20261216-b`.
- User sentinel `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/rul156-20261216-b/sentinel.bin` and temporary sentinel `/private/tmp/VIP-RUL142-denied-target-rul156-20261216-b/sentinel.bin`, one byte each.
- At most one requested 257 MiB logical write.
- Controlled loopback endpoints `127.0.0.1:49152/TCP`, `[::1]:49153/TCP`, and `127.0.0.1:49154/UDP`.
- One qualification app/helper attempt, including one synthetic 2×2 FP32 MPS operation only if available within the authorized contract.
- Evidence and partial results under the attempt root, preserved without retry or cleanup.

The separately proposed detach is exactly `/usr/bin/hdiutil detach /Volumes/VIPRUL142-rul156-20261216-b`, non-force, at most 10 seconds, and not authorized by this record.

`CONCRETE_OPERATIONAL_ADAPTER_STATUS`: `ABSENT`. `Stage2ExecutionHarness.swift` exposes the inert-only `InertRehearsalAdapter` interface and maps manifest entries to the synthetic fixture runner. The manifest's executable paths and operation descriptors are data; no operational adapter or launcher enables their dispatch. `operationalDispatchEnabled` remains `false`.

`DURABLE_ADMISSION_MARKER_PATH`: `NOT_ESTABLISHED`. The admission code accepts a caller-supplied `DescriptorRelativeWriter` root, but the implementation has no operational adapter binding the proposed attempt ID, marker, preflight order and attempt root together. The historical rehearsal root is not being inspected or reused to fill this gap. Choosing a marker location without that implementation would invent an activation contract.

Therefore the exact final Owner authorization packet is **not ready**. The concrete material blocker is the absent operational adapter and the resulting unbound durable admission marker path. RUL-160 does not authorize implementing that adapter or enabling operational dispatch. The next bounded Architect directive must either authorize a narrow adapter/marker-path implementation and review, or adjudicate a different activation design. A future Owner authorization must then bind the exact source/tree, manifest digest, accepted artifact identities, these eight proposed static identity commitments, marker path, permitted mutations, endpoints, process lifecycle, deadlines, abort/preservation rules and any separately requested detach.

`OPERATIONAL_DISPATCH_DISABLED`: `VERIFIED`. `ORIGINAL_ATTEMPT_CONSUMED_AND_PRESERVED`: `VERIFIED` for `rul147-20261216-a`. `PROPOSED_ATTEMPT_UNUSED`: `VERIFIED` for `rul156-20261216-b`; no marker, image, mount, sentinel, listener, probe, app/helper/control launch, MPS operation or detach was created or run in this RUL-160 work.

## Publication and remaining restrictions

Only the qualification-local inspector source and this sanitized record are in scope for signed, non-force publication on the existing qualification branch. Engineering and canonical `main` remain unchanged. The pre-existing untracked `docs/agent-runs/2026-12-17-rul157-final-activation-boundary-plan.md` is preserved and excluded from staging.

The workspace verifier was not run because its current implementation executes `shasum -a 256` at `scripts/verify-workspace.sh:224`; `/usr/bin/shasum` is one of the eight tools that RUL-160 authorizes only for static inspection and prohibits executing. The exact staged-file secret scan and whitespace check are performed separately before publication. No substitute or shim is used for the prohibited utility.

RUL-059 and RUL-060 remain unresolved. Historical test-root integrity remains `UNRESOLVED`. Product acceptance, operational qualification and Gate promotion are not established. No Stage 2 attempt is authorized or scheduled.

## Publication checkpoint

The inspector source and this reconciliation record are present in signed local commits. At the final fetch, the qualification branch was local `f8ce8ae9bab80a118cdaef7e9fa774bed4ae064c` / tree `6ce90ad1202125433305fb49d8487dc0d3c1a9c1`; remote qualification remained `aea21c80365b2c0576dbe278f8c77058a4d55230`. The workspace verifier and verifier-scope secret audit were not run as a combined command because `scripts/verify-workspace.sh:224` executes the exact inspected `/usr/bin/shasum`, which RUL-160 prohibits executing. The equivalent staged-file high-confidence secret scan completed clean, and `git diff --cached --check` passed for the record. Publication and remote readback are therefore `BLOCKED_PENDING_ARCHITECT_ADJUDICATION`; no push was attempted. The eight-tool static inspection did not modify qualification, engineering or canonical-main refs. The prior untracked RUL-157 plan remains untouched and unstaged.
