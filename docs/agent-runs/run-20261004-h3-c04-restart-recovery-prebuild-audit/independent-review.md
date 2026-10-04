# Independent Review — H3-C04 Restart / Recovery Prebuild Oracle Audit

**Task:** H3-C04-RESTART-RECOVERY-PREBUILD-ORACLE-AUDIT
**Review lane:** `review-independent-001`
**Base SHA:** `9095573c3090700859a8c7f445b545f2daa9a358`
**Final corrected candidate reviewed:** `afd35be232f48a3e76d7e838049ee181408f49b5`
**Review worktree HEAD before disposition update:** `571c1ec8ee003f8fb62d4340c2f296e81bfbfa84`
**Scope:** Read-only review of `audit.md` and `crash-matrix.json` against the current persistence implementation, C03 core, and locator contract.

## Summary

The audit accurately describes SQLite as the commit authority, vector bytes as an append-only file with a recoverable uncommitted tail, and exact stored locators as observation keys. The crash matrix names injection seams, durable preconditions, restart behavior, and refusal conditions. The corrected `ADDED` golden fixture is consistent with C03. Both findings from the initial review are resolved in candidate `afd35be`.

## Findings

### Resolved — C04-R13 size setup

The corrected case changes only the path mtime while preserving file bytes and digest, and explicitly rejects a fixture that changes size while claiming identical bytes. Its expected result asserts the stored size, original mtime, and observation timestamp remain unchanged.

### Resolved — durable `RUNNING` recovery semantics

The audit now defines `PENDING -> RUNNING -> COMPLETE|FAILED|DEFERRED`, persists RUNNING and increments attempts before invocation, specifies that attempts count durably started calls, and requires same-ID retry after SQLite reconciliation when the effect is absent. C04-R05 exercises a crash after that durable RUNNING write; C04-R06 covers a committed SQLite effect while the journal remains RUNNING.

## Strengths and accuracy checks

- Confirmed C03’s frozen action names are `ADDED`, `CHANGED`, and `REMOVED`; the updated matrix enum and fixture use `ADDED`.
- Recomputed the fixture SHA-256 values from the checked-in preimage, plan, and journal bytes: operation ID `77d51ace…f3acaa`, plan digest `49eb8d9a…fe368`, and journal digest `e4fe6cf7…137650` all match.
- The audit’s cited transaction boundary matches `append_source_segment()`: vector payload is fsynced first, then object/sample/count metadata commit in SQLite; manifest committed-row state is refreshed afterward as a mirror.
- `reconcile_vector_tail()` supports the specified SQLite-first ordering and fails closed for row/byte mismatch, mirror-ahead, and a short vector file; excess tail is truncated and fsynced.
- `_upsert_location()` refreshes size, mtime, and observation time, while exact-path removal commits the location and last-reference deactivation transactionally. The stated locator-observation replay seam is real.
- The core provenance mismatch and absent C03 lifecycle implementation/BUILD_GREEN are clearly identified as blockers/limitations rather than being treated as verified dependencies.
- `git diff --check` on the corrected candidate range was clean. No implementation or runtime tests were performed for this read-only review.

## Assessment

**Accept.** Both prior suggestions are resolved. No blocker was found in the architecture summary, corrected golden fixture, or revised crash oracles. C04 build remains gated on the exact v1.0.1 core provenance and the C03 HARD_BUILD output.

**Tests not run:** No tests were run. Read-only checks included source inspection, parsing the JSON matrix, recomputing the three fixture digests, and `git diff --check`.
