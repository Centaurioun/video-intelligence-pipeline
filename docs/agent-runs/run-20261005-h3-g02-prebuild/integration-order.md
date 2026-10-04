# H3-G02 future integration order — prebuild procedure

**Status:** `G02_PREBUILD_MAP_READY`
**Authority:** `h3-g02-core-v1.0.1`, SHA-256 `fbd90ff50a02e3f5cc4d82385502823293164676514c07837cc8d4e58bf62783`
**Snapshot base:** `4b00d687042961729fe8f8360a0fb52c35875dd0`
**G01 matrix:** not yet available, per task authority. No root candidate SHA, tree, generation, or matrix row has been created or inferred.

## Binding gate before mutation

The future G02 controller first verifies the supplied launch overlay and freezes a run manifest containing the exact integration `BASE_SHA`, G01 matrix digest, six selected root handoffs and candidate commit/tree/generation identities, current root-ledger/checkpoint evidence, consumed contract fingerprints, and G01's deterministic order. Missing, ambiguous, stale, superseded, or mismatched identity fails closed before a merge begins. Resolve the actual base at launch; this prebuild snapshot SHA is not a future launch overlay.

## Deterministic mutation procedure

1. Use one integration worktree and one writer. Keep the source root branches immutable.
2. Consume the six roots in the exact deterministic total order supplied by the validated G01 matrix. Do not replace or reorder that order using this prebuild graph. If the selected G01 artifact does not define a unique total order for the six roots, stop and request a corrected/complete G01 order; this prebuild does not add a tie-break rule.
3. Before each root, revalidate its pinned handoff, generation, candidate tree, and matrix membership against the current integration attempt. Record the prior integration head and the exact resulting head after the root is applied.
4. Recompute changed-path overlap from the two exact candidate diffs and the current integration head. The frozen write-domain graph is only an advance warning; it is not proof of actual overlap or contract independence.
5. Apply a mechanical merge only when Git can apply it without human semantic editing and the matching G01 row explicitly licenses that action. For any semantic/shared-contract ambiguity or unlicensed conflict, stop at that root, preserve all prior integration commits, record a bounded Problem/contract delta, and route the owning root to REPAIR. Do not choose a side, synthesize a cross-root patch, or continue past the blocked dependency.
6. After all six authorized candidates are present, freeze the exact integration commit/tree and merged-root identity vector. Only then start future-candidate READ-ONLY regression shards.

The declared write domains show one potential shared file: `B05` and `C05` both own `src/vip_fvs/cli.py`. This is tagged `LIKELY_MECHANICAL`, `CONTRACT_SENSITIVE`, and `SERIAL_ONLY`; the actual hunk/contract relation and any action remain `UNKNOWN_UNTIL_CANDIDATE`. All other root pairs have no declared path intersection at this snapshot, but their candidate-level contract relation remains unknown.

## Read-only verification scheduling

Run independent regression shards against the same immutable integration commit/tree. Keep them read-only, isolate temporary directories/databases/ports/caches, and apply resource-policy-v5 leases. Serialize shards only when a measured shared resource, global test state, or non-isolated fixture requires it. A failure blocks the candidate's verification receipt; it does not authorize product edits inside a read-only shard. Route repair through the owning root or a newly authorized bounded repair lane, then rerun affected verification against the new exact candidate generation.

## Prohibited conclusions at prebuild

This document does not pick a conflict winner, approve semantic changes, certify a merge, assert the G01 matrix or root candidates exist, authorize canonical-main integration, or promote any Gate/production scope.
