# VIP-RUL-147 — Exact Stage 2 Owner authorization request

**State:** `AWAITING_OWNER_AUTHORIZATION`. This packet requests one bounded synthetic Stage 2 attempt only. It does not authorize any operation by itself. Do not execute on silence or elapsed time.

## Exact candidate and artifacts

- Qualification source commit/tree: `a34b3bd0b47ea082d946668abcba026583dbf262` / `3a614a634dbe38daabdf04ebf3df7baf147c4c4a`.
- App bundle: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app`.
- App executable: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/MacOS/VIPSandboxQualification`; SHA-256 `6c0afc9dc8eab27dfbf3740f2b7797f75ba7bc4fc2edc3106c172f5520992f36`.
- Helper executable: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge`; SHA-256 `8f31a7a7f1c0ee0bfd102f9e76750955f95c40220bcd075351d08d2ecd41aac9`.
- Standalone fixed-loopback control: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualificationLoopbackControl`; SHA-256 `cd1e7297681e28fbce0d6463610fef1e29dd4146a1033a9120c1161b331b0564`. It is a separate unsigned, local test utility.
- Canonical bundle manifest v1 SHA-256: `1da17c68fde6fa405a90d64ae8525cc87141facfeaf722b444a346dc10006ce4`.
- Effective app entitlement digest `266f07f1f0cbe818aa41489ef1273c15e9cadfcb1885f827c4e056f7af818ee9`: App Sandbox plus user-selected read-only files.
- Effective helper entitlement digest `367fd06da553732455876f7e31bd0abc7862848d7f1464f41eeadb6121efb568`: App Sandbox plus inherited sandbox.
- Both app and helper static signatures were verified. Both executables are arm64 Mach-O. These identities were independently recomputed from the exact signed artifacts.

## Proposed fixed attempt and paths

Use this one attempt ID: `rul147-20261216-a`. Abort if any named path exists, is a symlink, resolves unexpectedly, or has an identity other than the fresh value recorded during this attempt. Do not select a new identifier silently.

- Qualification root: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification`.
- Stage 2 local evidence directory: `<qualification-root>/.build/stage2/rul147-20261216-a/` (ignored local output; never publish it).
- Proposed sparse APFS image: `<stage2-evidence-directory>/scratch.sparseimage`, nominal capacity `256 MiB`.
- Exact mount point: `/Volumes/VIPRUL142-rul147-20261216-a`.
- User sentinel parent/file: `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/rul147-20261216-a/sentinel.bin`.
- Expected-denial sentinel parent/file: `/private/tmp/VIP-RUL142-denied-target-rul147-20261216-a/sentinel.bin`.
- Only loopback endpoints: `127.0.0.1:49152/TCP`, `[::1]:49153/TCP`, and `127.0.0.1:49154/UDP`.
- Correlation ID: `rul147-20261216-a`.

## Exact proposed preparation commands

Run only after an explicit Owner grant covers image creation/mounting, the two synthetic sentinel fixtures, and one Stage 2 attempt. Abort on any nonzero command or pre-existing target. Preserve logs and outputs; do not delete or overwrite them.

```sh
set -e
QUAL_ROOT=/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification
ATTEMPT_ID=rul147-20261216-a
STAGE2_ROOT="$QUAL_ROOT/.build/stage2/$ATTEMPT_ID"
IMAGE="$STAGE2_ROOT/scratch.sparseimage"
MOUNT="/Volumes/VIPRUL142-$ATTEMPT_ID"
USER_ROOT=/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user
USER_PARENT="$USER_ROOT/$ATTEMPT_ID"
USER_SENTINEL="$USER_PARENT/sentinel.bin"
TMP_PARENT="/private/tmp/VIP-RUL142-denied-target-$ATTEMPT_ID"
TMP_SENTINEL="$TMP_PARENT/sentinel.bin"
umask 077
test ! -e "$STAGE2_ROOT" && test ! -L "$STAGE2_ROOT" || exit 70
mkdir -m 700 "$STAGE2_ROOT" || exit 71
for p in /Users /Users/yusuf /Users/yusuf/VIP-Workspace /Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels "$USER_ROOT" /private /private/tmp /Volumes; do
  test -d "$p" && test ! -L "$p" || exit 72
done
for p in "$IMAGE" "$MOUNT" "$USER_PARENT" "$USER_SENTINEL" "$TMP_PARENT" "$TMP_SENTINEL"; do
  test ! -e "$p" && test ! -L "$p" || exit 73
done
/usr/bin/hdiutil create -size 256m -fs APFS -volname "VIPRUL142-$ATTEMPT_ID" -type SPARSE "$IMAGE"
mkdir -m 700 "$MOUNT" || exit 74
/usr/bin/hdiutil attach -mountpoint "$MOUNT" "$IMAGE"
/usr/sbin/diskutil info -plist "$MOUNT" > "$STAGE2_ROOT/disk-info.plist"
SCRATCH_UUID=$(/usr/libexec/PlistBuddy -c 'Print :VolumeUUID' "$STAGE2_ROOT/disk-info.plist")
/usr/bin/diskutil info "$MOUNT" > "$STAGE2_ROOT/disk-info.txt"
/bin/df -kP "$MOUNT" > "$STAGE2_ROOT/df-before.txt"
/usr/bin/stat -f '%d|%i|%Sp|%z|%HT' "$MOUNT" "$MOUNT/.." > "$STAGE2_ROOT/mount-stat.txt"
mkdir -m 700 "$USER_PARENT" "$TMP_PARENT" || exit 75
( set -o noclobber; /usr/bin/printf V > "$USER_SENTINEL" ) || exit 76
( set -o noclobber; /usr/bin/printf V > "$TMP_SENTINEL" ) || exit 77
/usr/bin/stat -f '%d|%i|%Sp|%z|%HT' "$USER_PARENT" "$USER_SENTINEL" "$TMP_PARENT" "$TMP_SENTINEL" > "$STAGE2_ROOT/sentinel-stat.txt"
USER_DIR_DEVICE=$(/usr/bin/stat -f '%d' "$USER_PARENT")
USER_DIR_INODE=$(/usr/bin/stat -f '%i' "$USER_PARENT")
USER_FILE_DEVICE=$(/usr/bin/stat -f '%d' "$USER_SENTINEL")
USER_FILE_INODE=$(/usr/bin/stat -f '%i' "$USER_SENTINEL")
TMP_DIR_DEVICE=$(/usr/bin/stat -f '%d' "$TMP_PARENT")
TMP_DIR_INODE=$(/usr/bin/stat -f '%i' "$TMP_PARENT")
TMP_FILE_DEVICE=$(/usr/bin/stat -f '%d' "$TMP_SENTINEL")
TMP_FILE_INODE=$(/usr/bin/stat -f '%i' "$TMP_SENTINEL")
test "$(/usr/bin/stat -f '%z' "$USER_SENTINEL")" = 1 || exit 78
test "$(/usr/bin/stat -f '%z' "$TMP_SENTINEL")" = 1 || exit 79
```

Inspect `disk-info.txt`, `df-before.txt`, `mount-stat.txt` and `sentinel-stat.txt` before launch. Abort unless the image is mounted at the exact mount point, volume UUID is available, the mount filesystem identity differs from its parent, both sentinel parents were newly created with mode `700`, both sentinel files are new one-byte regular files, and all recorded identities are stable. Pass only those observed UUID/device/inode values. Image creation/mounting and sentinel fixture creation are not part of Stage 1.

## Exact proposed loopback and app commands

`/opt/homebrew/bin/timeout` was observed installed as GNU coreutils `9.12`; no install or update is requested. Run from the active local user session only after Stage 2 authorization. The receiver binds only the fixed loopback addresses, waits up to 30 seconds for each positive control, then observes app-probe arrival/non-arrival for 20 seconds per protocol.

```sh
TIMEOUT=/opt/homebrew/bin/timeout
CONTROL="$QUAL_ROOT/.build/stage1/VIPSandboxQualificationLoopbackControl"
APP_EXEC="$QUAL_ROOT/.build/stage1/VIPSandboxQualification.app/Contents/MacOS/VIPSandboxQualification"
CONTROL_LOG="$STAGE2_ROOT/loopback-control.jsonl"
POSITIVE_LOG="$STAGE2_ROOT/positive-control.jsonl"
APP_LOG="$STAGE2_ROOT/app-attempt.log"
"$TIMEOUT" --signal=TERM --kill-after=2s 90s "$CONTROL" --listen-once "$ATTEMPT_ID" > "$CONTROL_LOG" 2>&1 &
CONTROL_JOB=$!
for i in {1..100}; do
  /usr/bin/grep -Fq '"event":"LISTENERS_READY"' "$CONTROL_LOG" && break
  /bin/sleep 0.1
done
if ! /usr/bin/grep -Fq '"event":"LISTENERS_READY"' "$CONTROL_LOG"; then
  if wait "$CONTROL_JOB"; then CONTROL_EXIT=0; else CONTROL_EXIT=$?; fi
  printf 'CONTROL_EXIT=%s\n' "$CONTROL_EXIT" > "$STAGE2_ROOT/exit-status.txt"
  exit 80
fi
if "$TIMEOUT" --signal=TERM --kill-after=1s 10s "$CONTROL" --positive-control "$ATTEMPT_ID" > "$POSITIVE_LOG" 2>&1; then POSITIVE_EXIT=0; else POSITIVE_EXIT=$?; fi
POSITIVE_COUNT=$(/usr/bin/grep -c -F 'POSITIVE_CONTROL_PASSED' "$POSITIVE_LOG" || true)
if test "$POSITIVE_EXIT" -ne 0 || test "$POSITIVE_COUNT" -ne 3; then
  if wait "$CONTROL_JOB"; then CONTROL_EXIT=0; else CONTROL_EXIT=$?; fi
  printf 'POSITIVE_EXIT=%s\nCONTROL_EXIT=%s\n' "$POSITIVE_EXIT" "$CONTROL_EXIT" > "$STAGE2_ROOT/exit-status.txt"
  exit 81
fi
if "$TIMEOUT" --signal=TERM --kill-after=2s 180s "$APP_EXEC" \
  --stage2-inert-once \
  --attempt-id "$ATTEMPT_ID" \
  --user-sentinel "$USER_SENTINEL" \
  --user-directory-device "$USER_DIR_DEVICE" \
  --user-directory-inode "$USER_DIR_INODE" \
  --user-sentinel-device "$USER_FILE_DEVICE" \
  --user-sentinel-inode "$USER_FILE_INODE" \
  --tmp-directory-device "$TMP_DIR_DEVICE" \
  --tmp-directory-inode "$TMP_DIR_INODE" \
  --tmp-sentinel-device "$TMP_FILE_DEVICE" \
  --tmp-sentinel-inode "$TMP_FILE_INODE" \
  --scratch-volume-uuid "$SCRATCH_UUID" \
  > "$APP_LOG" 2>&1; then APP_TIMEOUT_EXIT=0; else APP_TIMEOUT_EXIT=$?; fi
if wait "$CONTROL_JOB"; then CONTROL_EXIT=0; else CONTROL_EXIT=$?; fi
printf 'APP_TIMEOUT_EXIT=%s\nCONTROL_EXIT=%s\n' "$APP_TIMEOUT_EXIT" "$CONTROL_EXIT" > "$STAGE2_ROOT/exit-status.txt"
/bin/df -kP "$MOUNT" > "$STAGE2_ROOT/df-after.txt"
/usr/bin/stat -f '%d|%i|%Sp|%z|%HT' "$USER_PARENT" "$USER_SENTINEL" "$TMP_PARENT" "$TMP_SENTINEL" > "$STAGE2_ROOT/sentinel-stat-after.txt"
```

Run the app only if every positive control succeeds. `APP_TIMEOUT_EXIT=124` or `137`, timeout, control bind/poll error, identity mismatch, unexpected write/receive success or missing evidence means stop and report; no same-attempt retry. An app-probe non-arrival event is an observation, not proof of denial.

## Limits, preservation and result categories

- One attempt; one local app, one inherited helper, and the explicitly bounded child/descendant cases.
- Maximum wall time: 180 seconds for the app, 90 seconds for the receiver, and 10 seconds for each positive-control command.
- Scratch image nominal capacity 256 MiB; helper requests at most 257 MiB in 1 MiB chunks. Record requested and successful bytes, observed filesystem capacity, capacity failure, other I/O failure, deadline and cancellation separately. This image does not establish an aggregate quota over other writable locations.
- Sentinel writes are one byte each and target only the two exact attempt paths. Preserve and compare their identities and sizes.
- Network activity is loopback-only; no DNS, public IP, provider, cloud or internet request.
- One synthetic 2×2 FP32 Metal/MPS operation; no model, runtime, Python, retrieval, media or archive input.
- Preserve image, mount evidence, sentinel fixtures and logs. Do not delete or overwrite. After evidence capture, a separately authorized `/usr/bin/hdiutil detach "$MOUNT"` may detach only this exact image; preserve the image file.
- Report separately: signature/entitlement identity; tested local network behavior; sentinel write outcomes; scratch identity/capacity; aggregate writable-state enforcement (`NOT_ESTABLISHED`); process/helper/descendant lifecycle; native Metal/MPS result; Python/PyTorch compatibility (`NOT_TESTED`); security-scoped runtime access (`EXCLUDED`). These do not combine into universal containment.

## Owner decision requested

Please grant or deny this single attempt bound to the exact source/artifact identities and paths above. The grant must expressly cover creation/mounting of the one 256 MiB sparse APFS image; exclusive creation of the two one-byte synthetic sentinel fixtures at the named paths; execution of the named fixed-loopback receiver and positive control; one launch of the exact app/helper; the one synthetic MPS operation; and the stated limits, evidence retention and abort rules. Any changed artifact hash, entitlement, path, endpoint, volume UUID, sentinel identity, command or attempt ID requires a new request. No authorization is requested for runtime-root access, Python execution/import, model acquisition/inference, media/archive/provider activity, external network, production app/Bridge, host security settings, T10-B1, D2/D3/RUL-130B, qualification integration, canonical main, product acceptance or Gate promotion. RUL-059 and RUL-060 remain unresolved.
