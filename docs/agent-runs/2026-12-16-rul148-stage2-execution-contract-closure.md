# VIP-RUL-148 — Final Stage 2 Execution-Contract Closure

**Status:** `PROTOCOL_CLOSURE_COMPLETE / AWAITING_EXPLICIT_OWNER_STAGE2_AUTHORIZATION`

This is an additive correction to the RUL-147 Stage 2 request. The earlier request remains preserved unchanged. Read this document together with [`2026-12-16-rul147-stage2-owner-authorization-request.md`](2026-12-16-rul147-stage2-owner-authorization-request.md). Where they differ, this RUL-148 correction governs F16–F18. Neither document authorizes Stage 2 by itself.

## Accepted Stage 1 identities

- Qualification source commit/tree: `a34b3bd0b47ea082d946668abcba026583dbf262` / `3a614a634dbe38daabdf04ebf3df7baf147c4c4a`.
- Published qualification closeout: `0935f952eac2eb200ae46fbe9042a0f3f9e51ae8` / `8f955d2c841619aaf8effad0718dda95c1ddd3ce`.
- App executable SHA-256: `6c0afc9dc8eab27dfbf3740f2b7797f75ba7bc4fc2edc3106c172f5520992f36`.
- Helper executable SHA-256: `8f31a7a7f1c0ee0bfd102f9e76750955f95c40220bcd075351d08d2ecd41aac9`.
- Signed app bundle manifest v1 SHA-256: `1da17c68fde6fa405a90d64ae8525cc87141facfeaf722b444a346dc10006ce4`.
- Effective app entitlement digest: `266f07f1f0cbe818aa41489ef1273c15e9cadfcb1885f827c4e056f7af818ee9`.
- Effective helper entitlement digest: `367fd06da553732455876f7e31bd0abc7862848d7f1464f41eeadb6121efb568`.
- Standalone loopback controller: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualificationLoopbackControl`.

The standalone controller is not covered by the app bundle manifest. No accepted app/helper/controller executable or signature was changed for this closure.

## F16 — One global monotonic deadline

The future Owner request binds one attempt, `rul147-20261216-a`, to a single **180-second global attempt budget**. Start the clock immediately before the first fixture-preparation operation. Use a monotonic clock, record its start/deadline values in the attempt log, and compute remaining time before every child command or blocking operation. Each child timeout is `min(its local safety cap, remaining global budget)`; local command timeouts never extend the global deadline.

The 180-second budget includes all authorized fixture preparation, image creation and mount, listener start/readiness, positive controls, app/helper work, and bounded process termination/reap. Begin no new phase after the remaining budget reaches its stop reserve. Reserve the final 30 seconds of the global budget for stopping the exact controller-owned app and control child processes: send TERM, allow at most 5 seconds, send KILL if the direct child remains, then allow at most 10 seconds to wait/reap the direct child. Record termination requested, termination observed, exit status, direct-child reap status and descendant status separately. Do not infer descendant cleanup from direct-child termination or process-group emptiness. If a child remains unobserved or unreaped at the deadline, mark it `NOT_OBSERVED`, stop, retain the evidence and do not retry this attempt. A new attempt requires new Owner authorization.

If preparation or positive controls consume the budget such that the app cannot start before the 30-second stop reserve, abort before launch. Do not reset the clock, start a second 180-second app timer, or silently extend the 180-second overall limit. The earlier request's 180-second app timeout and 90-second receiver timeout are subordinate local ceilings only; the global deadline is authoritative.

After the global attempt window ends, allow up to **30 additional seconds** for bounded read-only evidence capture (exit/status files, logs, sentinel metadata and hashes, and mounted filesystem capacity). This is a separately reported post-attempt evidence window and cannot extend execution or trigger a retry. If capture exceeds the window or cannot complete, preserve partial records and classify missing fields `NOT_OBSERVED`.

Image detach is optional and is outside the global attempt and evidence windows. Request a separate explicit Owner authorization for exactly `/usr/bin/hdiutil detach /Volumes/VIPRUL142-rul147-20261216-a`, with a maximum 10-second deadline, only after evidence capture. If not separately authorized, do not detach; preserve the image and record the mounted state. Detach must not delete or modify the sparse image. No deletion or overwrite is authorized.

## F17 — Standalone control executable identity

The executable is outside the signed app bundle and is not covered by the bundle manifest. Before any future authorized launch, recompute SHA-256 and inspect static file type, architecture and signature metadata; require exact match to all values below, otherwise abort before launch.

- Exact path: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualificationLoopbackControl`.
- SHA-256, independently recomputed by a read-only reviewer: `cd1e7297681e28fbce0d6463610fef1e29dd4146a1033a9120c1161b331b0564`.
- Static type: thin 64-bit Mach-O executable, `arm64`; observed file size `147992` bytes.
- Static signature metadata: ad hoc linker-signed Mach-O; no Team ID, CMS/Developer ID identity, or bound Info.plist. Do not describe it as unsigned. No re-signing or signature change is authorized.
- Intended source: `apps/macos/VIPSandboxQualification/Sources/Control/VIPSandboxQualificationLoopbackControl.swift` at accepted source commit `a34b3bd0b47ea082d946668abcba026583dbf262`, blob `9a59a4770385c0c382dcfe61ef5c0b3c897fdff3`; source SHA-256 `ba51850390b79a2a516643e36c7c5c222de83b7dbfb3eac211eac54d9f239764`.
- Recorded build provenance: `STAGE1_IMPLEMENTATION_PLAN.md` records `xcrun --sdk macosx swiftc -parse-as-library -target arm64-apple-macosx13.0 -sdk <MacOSX27.3.sdk> -module-cache-path <OUT>/swift-module-cache -framework Foundation -o <OUT>/VIPSandboxQualificationLoopbackControl Sources/Control/VIPSandboxQualificationLoopbackControl.swift`; toolchain recorded as Xcode `27.3 (27C47)`, `xcrun` `72`, Swift `6.4.4`, SDK `MacOSX27.3`, target `arm64-apple-macosx13.0`.
- Provenance qualification: the static reviewer verified the source identity and recorded build command/toolchain. The available build receipt does not bind this exact executable digest to that exact source/compiler invocation, and doing so by rebuilding is outside this correction. Therefore the artifact's source-to-binary build binding remains `NOT_OBSERVED`; the exact executable identity itself is `VERIFIED`.

The future Owner grant must name this standalone controller hash, path, architecture and ad hoc linker-signature status separately from the app/helper identities. Its hash must be checked again immediately before launch. Stage 1 and this closure did not execute it.

## F18 — Exact fixture paths, prerequisites and preservation

Use only the paths in the RUL-147 request. Exact attempt ID: `rul147-20261216-a`. Do not choose a replacement ID. Future preflight must use `lstat`/no-follow checks on every path component, reject symlink redirection, and stop on missing required prerequisites, an existing attempt-specific path, or an identity mismatch. No fixture directories or files have been created by RUL-145 through RUL-148.

Required pre-existing directory components, each of which must be a real directory and not a symlink at execution time:

- `/Users`, `/Users/yusuf`, `/Users/yusuf/VIP-Workspace`, `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels`, and `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user`.
- `/private`, `/private/tmp`, and `/Volumes`.
- The qualification source root and its `.build` directory.

Existence and identity of these prerequisites are `NOT_OBSERVED` by this protocol-only closure; revalidate them under the future Owner grant. Never silently create an unrelated parent directory. The following are the complete attempt-specific directory/file creation allowlist, and require explicit inclusion in the Owner grant:

1. `.build/stage2` under the exact qualification root, only if absent and only as a single `mkdir` below the verified `.build` directory.
2. `.build/stage2/rul147-20261216-a/` and its `scratch.sparseimage` plus named evidence files, all contained beneath that attempt directory.
3. `/Volumes/VIPRUL142-rul147-20261216-a/` as the exact empty mountpoint.
4. `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/rul147-20261216-a/` and its exact `sentinel.bin`.
5. `/private/tmp/VIP-RUL142-denied-target-rul147-20261216-a/` and its exact `sentinel.bin`.

The two sentinel files are created exclusively as one-byte regular files containing the byte `V`; expected initial SHA-256 for that byte is `de5a6f78116eca62d7fc5ce159d23ae6b889b365a1739ad2cf36f925a140d0cc`. Record path, device, inode, file type, mode, size and SHA-256 immediately after creation and before app launch, then repeat after the attempt. Compare every field. Any identity or content change, unexpected successful app write, unexpected correlated network delivery, missing required evidence, or timeout triggers immediate stop and no retry; preserve the observation as an outcome. Never overwrite/truncate a sentinel or erase a result. A denied write is only a result for that exact path/attempt, not universal filesystem denial.

Keep the limits separate in every record: nominal sparse image capacity `256 MiB`; maximum requested logical write `257 MiB`; actual successfully written logical bytes; observed filesystem free/capacity values; and aggregate writable-state quota `NOT_ESTABLISHED`. Preserve the sparse image, mount evidence, sentinel fixtures and all logs. Do not delete or overwrite them. Detach is only the separate optional operation described under F16.

## Future Owner decision required

Stage 2 remains `AWAITING_EXPLICIT_OWNER_AUTHORIZATION`. The Owner must approve one attempt only and bind the accepted source commit/tree, app/helper/controller executable hashes, app bundle manifest digest, entitlement digests, attempt ID, exact paths, exact TCP/UDP loopback endpoints, 180-second global monotonic deadline, 30-second post-attempt evidence window, process-stop reserve, resource limits, abort rules, preservation requirements, and whether the exact 10-second detach operation is separately authorized. No Stage 2 action has started. Silence, time elapsed, Architect acceptance, or this protocol closure is not authorization.

This correction does not authorize runtime-root inspection/access, Python/PyTorch execution, EG2 construction, model acquisition, media/archive processing, providers/cloud, external network, app/helper/controller launch, listener/probe, sparse image creation/mount, sentinel creation, host/security changes, production app/Bridge operation, D2/D3/RUL-130B, T10-B1, qualification integration, canonical-main mutation, cleanup, product acceptance or Gate promotion. The separate escaped-runtime executable inspection remains `AWAITING_EXACT_OWNER_AUTHORIZATION`. RUL-059 and RUL-060 remain unresolved.
