# VIP T2b Native Temporal Interval Candidate Plan

**Base:** `137fb38de6527ddfda81a7fef52f3676560322a2`  
**Workspace:** isolated source snapshot `the isolated candidate source snapshot`; not a Git worktree.

## Contract implemented

`NativeTemporalEvidence` binds integer start PTS and end-exclusive PTS, a positive rational timebase, explicit `RETRIEVAL_WINDOW` or `EDITORIAL_BOUNDARY` provenance, source revision and digest, verified occurrence and stream, generation, and semantic space. Retrieval promotes a candidate to `INTERVAL` only when every identity matches the exact manifest-bound result. Otherwise it preserves the original point and reports interval evidence unavailable. No nominal-FPS arithmetic or point-centered interval is used.

The interval fields are projected through the shared path-free discovery candidate and SDK-independent MCP handler; the CLI discovery response includes the same fields.

## Evidence

- Synthetic integration cases cover valid non-integer timebase PTS, reversed boundaries, invalid timebase, stale revision and generation, source-digest mismatch, occurrence mismatch or absence, stream mismatch, and semantic-space mismatch.
- Projection tests cover shared discovery and MCP interval output.
- Focused VIP suite: 85 passed, 13 subtests passed.
- Persistent-index suite: 134 passed.
- `compileall -q src experiments tests/vip_fvs` passed.
- Independent read-only review found no actionable correctness issue and did not execute tests.

## Limitations

The current persistent `SearchHit` and index-storage path does not produce or persist `NativeTemporalEvidence`. This is a verified synthetic adapter and public contract, not end-to-end indexed-source interval retrieval. Real archive qualification, source-derived interval accuracy, and hosted CI remain untested. Continue by designing an evidence-bearing source record/API that preserves the same identities without synthesizing intervals from point samples.
