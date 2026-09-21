# ChatGPT E — Summary

## Outcome

Lane E is ready for cold review with one explicit limitation: exact repository runtime execution in the ChatGPT Linux shell is `NOT_OBSERVED` because the shell could not materialize the exact GitHub snapshot. Static exact-ref review and standalone FFmpeg measurements were completed.

No source/test/architecture changes were made. No real/private media, provider/model inference, model download, Gate promotion, production/export or canonical-main mutation occurred.

## Most useful findings

1. Canonical main remained `12e3b199591511f46c9e885008ad69237f462fb7`; lane branch was created from it.
2. Both uploaded archive hashes matched expected values.
3. Uploaded Linux GPL FFmpeg is `n9.0.2-3-ga5923073bf-20260921`, not exact 9.0.1.
4. Exact 9.0.1 + libx264 source build is not dependency-clean here: nasm and x264 development discovery are missing.
5. The exact-interval generated-media assertion is version-sensitive: Debian FFmpeg 7.1.5 produced `duration_ts=1`, uploaded n9.0.2 produced `duration_ts=10`.
6. Many Gate-0/Gate-3/VIP-FVS tests are intrinsically portable. Two load-bearing generated-media tests are Mac-sensitive as authored chiefly because they hardcode Homebrew paths; exact tool identity still matters.
7. Mocked subprocess/probe seams are legitimate targeted tests but cannot alone prove real-tool/filesystem behavior. Existing real-tool generated-media coverage closes part of that gap on Mac.
8. Receipt digest mismatch coverage recomputes artifact bytes; no trust-the-claimed-digest false-GREEN was found in that path.
9. `scripts/verify-workspace.sh` has a legacy Gate-0-only source check inconsistent with current main's Gate-3/VIP-FVS source trees; this is a stale/false-RED verifier seam.

## Final six-cycle self-check

### Cycle 1 — factual/current accuracy
Planning ref, current main, archive hashes, binary versions/hashes, Linux OS/Python and FFmpeg identities were measured/fetched from exact authority.

### Cycle 2 — cross-evidence consistency
Classifications follow observed imports, hardcoded paths and repository authority. FFmpeg behavior used the same timing shape as the checked-in test.

### Cycle 3 — contract integrity
Every runtime result remains Linux-qualified; no macOS PASS is inferred.

### Cycle 4 — experimental validity
Standalone FFmpeg claims were executed on identified binaries. Repository pytest is explicitly `NOT_OBSERVED`; no partial snapshot was called verification.

### Cycle 5 — provenance/safety
Hashes retained; no archive/binary committed; no secrets/private media/model weights/venvs/caches added.

### Cycle 6 — handoff readiness
The Mac bundle isolates exact Homebrew/macOS, filesystem, codesign/App Sandbox and MPS evidence. Pure-Python work remains `CHATGPT_PORTABLE_EXECUTABLE`.

## Cold-review focus

Challenge whether any PORTABLE surface hides a Mac dependency; whether the measured FFmpeg version difference changes residual scope; whether executable-path test injection preserves explicit tool identity; and whether the legacy workspace verifier must be reconciled before future bundle collection.
