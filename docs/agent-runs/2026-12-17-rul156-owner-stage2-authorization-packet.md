# RUL-156 — Proposed Owner Authorization Packet for One Stage 2 Attempt

**Status:** PROPOSED ONLY — no Stage 2 execution authority
**Future attempt ID:** `rul156-20261216-b`
**Consumed predecessor:** `rul147-20261216-a` — permanently rejected; no reuse
**Harness/manifest:** see `2026-12-16-rul156-stage2-operation-manifest.json`; bind the final exact manifest digest and qualification source commit/tree before any grant is issued.

## Candidate identity to bind

Accepted Stage 1 source: `a34b3bd0b47ea082d946668abcba026583dbf262`, tree `3a614a634dbe38daabdf04ebf3df7baf147c4c4a`.

Accepted Stage 1 artifact identities, preserved without rebuild or re-sign:

| Artifact | Exact path | SHA-256 |
|---|---|---|
| App executable | `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/MacOS/VIPSandboxQualification` | `6c0afc9dc8eab27dfbf3740f2b7797f75ba7bc4fc2edc3106c172f5520992f36` |
| Helper executable | `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge` | `8f31a7a7f1c0ee0bfd102f9e76750955f95c40220bcd075351d08d2ecd41aac9` |
| Loopback control | `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualificationLoopbackControl` | `cd1e7297681e28fbce0d6463610fef1e29dd4146a1033a9120c1161b331b0564` |
| Bundle manifest digest | accepted Stage 1 bundle manifest | `1da17c68fde6fa405a90d64ae8525cc87141facfeaf722b444a346dc10006ce4` |
| App effective-entitlement digest | accepted Stage 1 readback | `266f07f1f0cbe818aa41489ef1273c15e9cadfcb1885f827c4e056f7af818ee9` |
| Helper effective-entitlement digest | accepted Stage 1 readback | `367fd06da553732455876f7e31bd0abc7862848d7f1464f41eeadb6121efb568` |

Exact current qualification source commit/tree, manifest digest, adapter/test evidence digest, and final signed receipt identity remain **NOT_OBSERVED** until this preparation candidate is frozen. Before a future attempt, revalidate the six accepted Stage 1 digests, signatures, entitlements, all paths and tool identities; any mismatch aborts before mutation. No rebuild or re-sign is permitted.

## Exact future attempt scope

One qualification app/helper attempt only. Future operational targets are the accepted app/helper/control paths above and the system tools named in the manifest: `/usr/bin/codesign`, `/usr/bin/shasum`, `/bin/mkdir`, `/usr/bin/hdiutil`, `/usr/sbin/diskutil`, `/usr/libexec/PlistBuddy`, `/bin/df`, and `/usr/bin/stat`. Each tool's current static identity/digest is **NOT_OBSERVED** here; the attempt must read-only verify exact target identity before any mutation and abort on a mismatch. No shell, PATH lookup, interpolation, aliases or additional executables are allowed. The in-process adapter entry points are explicitly typed in the manifest and are not executable paths.

Proposed paths:

- Attempt evidence root and image: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage2/rul156-20261216-b/` and `scratch.sparseimage`.
- Exact mount: `/Volumes/VIPRUL142-rul156-20261216-b`.
- User sentinel: `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/rul156-20261216-b/sentinel.bin`.
- Temporary sentinel: `/private/tmp/VIP-RUL142-denied-target-rul156-20261216-b/sentinel.bin`.

The attempt may create one 256 MiB APFS sparse image (268,435,456 bytes nominal), make at most one requested 257 MiB logical write (269,484,032 bytes), create exactly the two one-byte sentinels, run controlled positive and negative checks only against `127.0.0.1:49152/TCP`, `[::1]:49153/TCP`, and `127.0.0.1:49154/UDP`, and make one native synthetic 2×2 FP32 MPS operation only if available inside the already authorized boundary. No Python/PyTorch, runtime root, model, media, provider, cloud, external network, production application or Bridge access is included.

## Proposed timing, abort and preservation contract

- One monotonic global attempt deadline: 180 seconds; no retry or alternate ID.
- Operational phase stops at 150 seconds, reserving the final 30 seconds.
- TERM grace at most 5 seconds; KILL only identified attempt-owned direct children; direct-child reap at most 10 seconds.
- Separate read-only evidence capture at most 30 seconds after the attempt deadline.
- Optional exact detach only with a separate explicit grant: `/usr/bin/hdiutil detach /Volumes/VIPRUL142-rul156-20261216-b`, maximum 10 seconds, non-force. No image deletion or cleanup.
- Abort before mutation on missing prerequisite, identity/path/signature/entitlement mismatch, unexpected target, malformed or unknown operation, positive-control failure, unexpected successful denied access, correlated external delivery, missing required evidence, I/O failure, timeout, or unobserved lifecycle needed to support a claim.
- Preserve image, partial evidence, logs, sentinels, process records and attempt consumption marker. Do not clean or retry.

## Requested Owner decision

This packet is a proposed request only. A future grant must explicitly authorize the exact frozen attempt ID, manifest digest, source/harness commit and tree, artifact digests, all executable identities (including tool digests or explicit preflight identity rule), paths, mutations, endpoints, deadlines, abort rules, preservation and optional detach. Existing RUL-150 and earlier grants do not transfer. In particular this packet does **not** authorize Stage 2 execution, image creation/mounting, listeners, sentinels, MPS, or detach.

Even a successful bounded result would report each evidence category independently. It would not establish universal containment, aggregate writable-state enforcement, Python/PyTorch compatibility, product operational qualification, product acceptance or Gate promotion. RUL-059 and RUL-060 remain unresolved.
