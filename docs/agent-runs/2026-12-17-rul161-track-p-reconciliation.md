# VIP-RUL-161 Track P — Publication and Baseline Reconciliation

**Authority:** RUL-161 single-use verifier integrity check and additive reporting correction
**Worktree:** `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline`
**Branch:** `codex/vip-rul145-sandbox-qualification-stage1-20261216`

## Verifier integrity check

The accepted RUL-160 `/usr/bin/shasum` identity was revalidated using an in-process Swift/CryptoKit read-only pass restricted to that one path. `lstat`, no-follow open, descriptor identity checks before/after hashing, and bounded streaming produced:

- Path: `/usr/bin/shasum`
- Device/inode: `16777229` / `1152921500312608709`
- Owner/group: `0:0`; mode `0100755`; size `9,979` bytes
- SHA-256: `0812595f981a26f813d98dc380af14d4af427626c9339eda29eb849ae13de1e`
- Before/after identity: identical

`docs/audits/AUTHORITATIVE_REPORT_INTEGRITY.sha256` and `Video_Intelligence_Pipeline_Raporu_v1.0.md` are tracked files. The manifest has one entry, naming only the tracked authoritative report. With `PATH=/usr/bin:/bin`, shell resolution selected `/usr/bin/shasum`. The exact authorized check was invoked once:

```text
/usr/bin/shasum -a 256 -c docs/audits/AUTHORITATIVE_REPORT_INTEGRITY.sha256
Video_Intelligence_Pipeline_Raporu_v1.0.md: OK
exit status: 0
```

The first attempt to use the environment's `swift -e` wrapper failed before inspecting the path because the Swiftly wrapper passed unsupported `-target-arch-variant` arguments. No protected path was opened by that attempt. The approved Xcode toolchain invocation via `/usr/bin/xcrun swift -e` then completed the single-path identity revalidation above.

## Engineering baseline correction

The previous RUL-160 report's engineering SHA `9be8dfe6eb1f2346290d889a79c28e45b3fb9d45` was incorrectly attributed as the current remote. The Architect's fresh readback is authoritative:

- Engineering branch `codex/vip-ui-04-native-visual-media-20261215`: `f0f2238a063a93f9da214907b0abcf28aef00896`.
- Canonical `main` and `origin/main`: `8b726fdb38835b808deddf6a654b22575abb3889`.
- Qualification remote at turn start: `aea21c80365b2c0576dbe278f8c77058a4d55230`.

No engineering or canonical-main ref was changed to reconcile this reporting error.

## Publication status and remaining gate

The RUL-160 signed commits remain an existing local chain; their historical publication-blocker record is preserved unchanged. The exact RUL-160 static identity record is accepted by the Architect. This receipt does not claim publication or remote readback.

The repository's `AGENTS.md` requires the full workspace verifier and secret audit before push. A full `scripts/verify-workspace.sh` invocation would execute its shasum integrity check again and also performs a live `gh repo view` request. RUL-161 grants only one use of the exact report-integrity invocation and directs a fresh full verifier invocation that repeats it to be separately authorized. Therefore the RUL-160 commit chain is not pushed pending a narrowly bounded Architect ruling authorizing either a full verifier invocation (including its declared GitHub metadata check) or an approved alternative that satisfies the governing publication prerequisite without repeating the single-use shasum invocation.

`INDEPENDENT_REPRODUCTION_SOURCE_EQUIVALENCE`: `VERIFIED` per RUL-161 Architect adjudication. No regression suite was repeated.

`STAGE2_OPERATIONAL_EXECUTION`: `NOT_AUTHORIZED`.
`rul147-20261216-a`: consumed and preserved.
`rul156-20261216-b`: unused and unauthorized; no real admission marker was read or written.
