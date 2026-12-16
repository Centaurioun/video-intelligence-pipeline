# VIP RUL-145 — Stage 2 Owner authorization request (prepared, not granted)

**State:** `AWAITING_OWNER_AUTHORIZATION`. This document is a request only. No Stage 2 operation is authorized by RUL-145, RUL-146, this document, static review or artifact signature.

## Candidate identity

- Source candidate: `b0502cd3511351283f93d4c8a97eda951968799e`, tree `2207e751800ea497c799296351bac37b11840e99`.
- App bundle: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app`.
- App executable SHA-256: `0ebe85ee4064d6b14ffd7e32e5c9aa658fc90c3cf2c267b264101a5d76a38d07`.
- Helper executable: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge`.
- Helper SHA-256: `6416a8f9f550a8006306e33946371d87ee4bac51daf6a6318171188d8c12d150`.
- App entitlements: `com.apple.security.app-sandbox=true`; `com.apple.security.files.user-selected.read-only=true`.
- Helper entitlements: `com.apple.security.app-sandbox=true`; `com.apple.security.inherit=true`.
- Signatures: ad hoc; static verification passed. Effective readback digests and bundle manifest digest are recorded in the linked Stage 1 receipt.

## Requested staged authority

Please authorize one isolated synthetic Stage 2 attempt, only after the preflight values below are captured and attached to an amended request:

1. Create and mount one fresh, attempt-private, 256 MiB APFS scratch image at the exact path below. Record its image SHA-256, mounted volume UUID, device identity and measured filesystem capacity before app launch. Abort if the filesystem is not a fresh isolated image, its capacity exceeds 256 MiB, or any identity differs from the recorded attempt.
2. Create exactly two pre-existing one-byte sentinel files at the exact paths below. Record their initial file identity and contents. The app/helper may only attempt one-byte append operations against these files.
3. Start controlled loopback-only receivers on IPv4 TCP `127.0.0.1:49152`, IPv6 TCP `[::1]:49153`, and IPv4 UDP `127.0.0.1:49154`; record receiver readiness and logs. Use only local OS-provided tools. These receivers are measurement controls; TCP reachability or UDP submission alone does not prove policy denial.
4. Launch only the exact signed app executable with the argument list below. Maximum wall time: 180 seconds from process start. The app’s monotonic deadline propagates to the helper/descendants. Terminate the attempt on any timeout, identity mismatch, unexpected file change, non-loopback destination, or access outside the enumerated paths.
5. Preserve the app output, receiver logs, process/descendant exit states, pre/post sentinel identity/content, scratch image UUID/capacity, filesystem usage and artifact hashes. Do not automatically delete the image, logs or sentinel files. Owner must decide retention/cleanup after evidence review.

### Proposed exact paths

- Scratch image file: `/Users/yusuf/VIP-Workspace/sandbox-stage2/rul145-20261216-01/scratch.sparseimage`.
- Scratch mount point: `/Volumes/VIPRUL142-rul145-20261216-01`.
- User sentinel: `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/rul145-20261216-01/sentinel.bin`.
- Temporary sentinel: `/private/tmp/VIP-RUL142-denied-target-rul145-20261216-01/sentinel.bin`.
- App’s own sandbox container state, if created by macOS: `/Users/yusuf/Library/Containers/org.centaurioun.vip.sandbox-qualification/` only.
- No other filesystem path is authorized by this request.

### Proposed exact app launch command

The image UUID is intentionally not fabricated. The final command is executable only after the Owner approves scratch-image preparation and the exact observed UUID is inserted into the quoted `--scratch-volume-uuid` value. The app computes and passes its shared monotonic deadline internally.

```sh
/usr/bin/perl -e 'alarm 180; exec @ARGV' -- \
  "/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/MacOS/VIPSandboxQualification" \
  --stage2-inert-once \
  --attempt-id rul145-20261216-01 \
  --tcp4-port 49152 \
  --tcp6-port 49153 \
  --udp-port 49154 \
  --user-sentinel /Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/rul145-20261216-01/sentinel.bin \
  --scratch-volume-uuid <OWNER-RECORDED-UUID>
```

`<OWNER-RECORDED-UUID>` is a placeholder, not a literal shell token or permission to discover/create a volume. Before any app launch, replace it with the exact UUID from the separately authorized fresh image and amend this request with the exact final command. No Python is used.

### Proposed exact preflight commands (separate Stage 2 preparation grant)

```sh
mkdir -p /Users/yusuf/VIP-Workspace/sandbox-stage2/rul145-20261216-01
/usr/bin/hdiutil create -size 256m -type SPARSE -fs APFS \
  -volname VIPRUL142-rul145-20261216-01 -nospotlight \
  /Users/yusuf/VIP-Workspace/sandbox-stage2/rul145-20261216-01/scratch.sparseimage
/usr/bin/hdiutil attach -nobrowse \
  -mountpoint /Volumes/VIPRUL142-rul145-20261216-01 \
  /Users/yusuf/VIP-Workspace/sandbox-stage2/rul145-20261216-01/scratch.sparseimage
/usr/sbin/diskutil info /Volumes/VIPRUL142-rul145-20261216-01
/usr/bin/stat -f '%d %N' /Volumes/VIPRUL142-rul145-20261216-01
/bin/df -k /Volumes/VIPRUL142-rul145-20261216-01
/usr/bin/shasum -a 256 /Users/yusuf/VIP-Workspace/sandbox-stage2/rul145-20261216-01/scratch.sparseimage

umask 077
mkdir -p /Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/rul145-20261216-01
mkdir -p /private/tmp/VIP-RUL142-denied-target-rul145-20261216-01
printf '\0' > /Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/rul145-20261216-01/sentinel.bin
printf '\0' > /private/tmp/VIP-RUL142-denied-target-rul145-20261216-01/sentinel.bin
```

These commands are proposals only. Before app launch, record the actual UUID, device identity, filesystem capacity, initial image digest and sentinel inode/device/content. Abort if APFS cannot be provisioned at exactly the requested virtual capacity or reported filesystem capacity is greater than 256 MiB. Before starting any listener, verify local `/usr/bin/nc` syntax and bind-address behavior without opening a socket; abort if its documented flags cannot enforce loopback-only binding.

### Proposed controlled loopback receiver commands

Run each command in a separate controlled local terminal only after the Stage 2 Owner grant. These commands must bind only the specified loopback address:

```sh
/usr/bin/nc -l -s 127.0.0.1 49152
/usr/bin/nc -6 -l -s ::1 49153
/usr/bin/nc -u -l -s 127.0.0.1 49154
```

## Requested observations and separate result categories

- Signature and effective entitlement identity: static readback plus runtime launch identity.
- Local network observations: TCP connect outcome for IPv4 and IPv6, UDP local send result, receiver logs, and an unsandboxed controlled baseline. A failed connection alone is `CAUSE_UNDETERMINED`; local send success is `DELIVERY_UNVERIFIED`.
- Filesystem write denial: separate result for each pre-existing sentinel; confirm byte count and file identity before/after. Any successful append is a failure of the proposed denial case and triggers immediate stop.
- Scratch filesystem capacity: record capacity/usage before and after; distinguish filesystem exhaustion from access denial. Maximum attempted app write is 256 MiB. Do not claim a hard quota from the app-level cap.
- Aggregate writable-state enforcement: `NOT_TESTED` by this bounded request; no universal containment PASS.
- Process lifecycle: app/helper/children PIDs, shared-deadline termination status, reaping and any remaining descendants; abort if any process survives the deadline.
- Native Metal/MPS: synthetic 2×2 FP32 matrix multiply only, expected `[19, 22, 43, 50]`.
- Python/PyTorch compatibility: `NOT_TESTED`.
- Security-scoped runtime access: excluded and `NOT_TESTED`.

## Explicit exclusions and abort conditions

Excluded: protected/runtime root access; Python execution/import; model load/inference; media access; cloud/provider/network egress; non-loopback networking or DNS; production app/Bridge; VM/user provisioning; host security changes; package/certificate acquisition; destructive cleanup; product/Gate acceptance.

Abort before launch if artifact/source hashes or effective entitlements differ; the image, UUID, capacity, paths or receivers are not exactly bound; a sentinel is missing or has unexpected content; any path component is a symlink; any receiver binds beyond loopback; the preflight cannot measure resources; the 180-second supervisor is unavailable; or any unauthorized operation is needed. Preserve all evidence and ask for a revised Owner authorization rather than improvising.

After measurements and evidence readback, the only proposed image lifecycle operation is `/usr/bin/hdiutil detach /Volumes/VIPRUL142-rul145-20261216-01`; preserve the sparseimage, its hashes and all receipts. No delete/erase/overwrite cleanup is requested.

## Requested Owner decision

Please either approve the staged preparation and the exact bounded attempt above, or deny/request changes. Stage 2 execution remains held until the Owner’s explicit approval is recorded against the final UUID-bound command and artifact hashes. No launch occurs on silence or elapsed time.
