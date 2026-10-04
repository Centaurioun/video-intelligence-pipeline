# Independent review — H3-G02 prebuild conflict and regression map

**Status:** `G02_PREBUILD_MAP_READY`
**Review lane:** `REVIEW-G02-PREBUILD-MAP-01`
**Model policy:** `gpt-6-luna`, medium reasoning
**Pinned base:** `4b00d687042961729fe8f8360a0fb52c35875dd0`
**Scope:** read-only artifact review; no candidate SHAs, G01 matrix, tests, product files, or integration were inspected/run/performed.

## Initial review findings and disposition

1. The initial regression map incorrectly rooted persistent-index recovery tests at `tests/`. Exact-base files are under `experiments/persistent_local_index/tests/`. **Fixed:** source/test scope and all nine named recovery entrypoints now use the exact path.
2. The initial mutation-order draft proposed a lexical tie-break when G01 provided only a partial order. G02 requires the G01 deterministic order; this prebuild has no authority to add a tie-break. **Fixed:** G02 now requires one unique deterministic total order from G01 and fails closed if it is absent.
3. The five requested outputs include this review record. It was created after both review passes; the review lane itself remained read-only.

## Second review result

The reviewer verified the corrections against the pinned worktree and found no remaining actionable issues. Checks confirmed:

- the H3-G02 authority core SHA and six selected root core JSON hashes match their referenced files;
- the six declared root write domains match between the conflict graph and ownership map;
- all 15 unordered root pairs are present, with only B05/C05 sharing `src/vip_fvs/cli.py`;
- the shared-file edge remains potential/unknown and does not select a conflict resolution;
- existing file/test entrypoints resolve at the pinned base, including the corrected persistent-index paths, while planned/absent paths are explicitly labeled;
- G01 ordering must be total and exact before any future mutation, and no candidate identity or matrix claim was fabricated.

No tests were run in this prebuild. The future regression shards remain designs bound to the exact future G02 integration candidate, not current verification receipts.
