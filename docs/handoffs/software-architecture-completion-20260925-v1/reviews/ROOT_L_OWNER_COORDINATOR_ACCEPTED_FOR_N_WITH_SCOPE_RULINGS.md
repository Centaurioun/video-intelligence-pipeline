# Root L Owner/Coordinator Final Review — Accepted for Root N with Scope Rulings

**Date:** 2026-09-25  
**Reviewed Root-L remote head:** `10d496d723fcee601fe6e274e5325a3591fb74a9`  
**Product terminal:** `a04daad5a6494328d06561c8984fcb28a841d220`  
**Symlink-continuation start:** `07f0f16b4bf66c55135c21ddfbb2e2c7789d2368`  
**Pre-symlink product terminal:** `7255e14cbc31b45d1eece7081fa2329f2d0ebaa6`  
**Canonical main:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=ROOT_L_ACCEPTED_FOR_N
ROOT_L_ACCEPTED_TERMINAL=YES
MAIN_INTEGRATION_READY=NO
```

## Independently verified repository facts

- canonical main remains exactly `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Root-L remote points exactly to `10d496d723fcee601fe6e274e5325a3591fb74a9`;
- the final symlink continuation is six commits ahead of `07f0f16b...` and zero behind;
- `a04daad5...` is the last product/test-changing commit;
- the two commits after `a04daad5...` contain only Root-L orchestration/handoff/falsification evidence;
- the final product changes are confined to the authorized persistent-local-index surfaces and their focused tests;
- the K public-interface digest remains recorded unchanged:
  `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`.

Reported test counts are Root-L execution evidence and were not independently rerun by this coordinator.

## Accepted L2-R6b closure

The previously confirmed symlink/path-resolution defect is closed under the approved bounded threat model.

The shared `model_space.validate_confined_generation_root()` composes:

```
SAFE_GENERATION_JOIN
=
LEXICAL_SINGLE_COMPONENT
AND
FILESYSTEM_INDIRECTION_CONFINED
```

and is consumed by both:

- `indexer.index_inputs` before lock-path derivation/acquisition;
- `storage.open_or_create_generation` before generation identity writes.

The implementation refuses:

- a symlinked managed `generations` directory;
- a live or dangling symlink at `generations/<generation_id>`;
- a generation child symlink aliasing another sibling;
- symlinks at fixed managed descendants;
- symlinks at SQLite-managed sidecars:
  - `index.sqlite-wal`;
  - `index.sqlite-shm`;
  - `index.sqlite-journal`.

The fixed descendant name set is now pinned by non-self-referential coverage tests.

Accepted terminal conditions:

```
GENERATION_ID_LEXICAL_CONFINEMENT=PASS
GENERATION_FILESYSTEM_INDIRECTION_CONFINEMENT=PASS
PRELOCK_SYMLINK_ESCAPE=REFUSED
DIRECT_OPEN_SYMLINK_ESCAPE=REFUSED
GENERATIONS_DIR_SYMLINK_ESCAPE=REFUSED
GENERATION_SIBLING_ALIAS=REFUSED
OUT_OF_ROOT_ARTIFACTS_ON_REFUSAL=NONE
```

## Prior Root-L closures preserved

The earlier bounded-remediation closures remain accepted:

```
L2_R0_MACHINE_READABLE_STATE=PASS
L2_R1_STALE_XFAIL=PASS
L2_R2_SHORT_VECTOR_APPEND=PASS
L2_R3_POST_COMMIT_MIRROR=PASS
L2_R4_CROSS_GENERATION_SERIALIZATION=PASS
L2_R5_LATE_REFUSAL=PASS
L2_R6_GENERATION_ID_CONFINEMENT=PASS

DEF4_SINGLE_WRITER_INIT=PASS
TASK_6_FAULT_RECOVERY=PASS
TASK_7_DECISION_REDUCER=PASS
TASK_8_EVIDENCE_BUNDLE=PASS
TASK_9_INDEPENDENT_VERIFIER=PASS
TASK_10_SYNTHETIC_PROTOCOL=PASS
TASK_11_FINAL_PROOF=PASS
```

## Scope ruling 1 — U1/U3 hard-link aliasing

```
ID=U1_U3_HARD_LINK_INDIRECTION
DISPOSITION=ACCEPTED_DISTINCT_THREAT_CLASS
ROOT_L_BLOCKER=NO
ROUTE=ROOT_O_COLD_REVIEW / FUTURE_HOSTILE_FILESYSTEM_HARDENING_IF_REQUIRED
```

The finding is real:

- a pre-existing hard link at a fixed managed file such as `vectors.f32` can share an inode with a pathname outside the managed tree;
- a normal in-root write can therefore mutate the same inode as observed through that external pathname.

However, this is not a failure of the frozen path-resolution invariant.

A hard link does not cause:

`generations/<id>/vectors.f32`

to resolve outside the generation tree. The managed pathname remains lexically and resolution-wise inside the tree; the file inode simply has another name elsewhere.

Closing this class requires a new policy such as:

- rejecting multi-linked managed regular files using link-count/inode policy; or
- stronger hostile-filesystem ownership/creation guarantees.

Those policies were not part of the approved L2-R6b symlink/path-resolution contract and can reject otherwise valid pre-existing multi-linked files.

Owner ruling:

> Root-L path/symlink confinement does not claim hostile pre-existing inode-alias protection. U1/U3 is a separate local-filesystem integrity threat class, not a current Root-L terminal blocker.

Root O must re-test whether integration makes this class reachable without hostile/pre-seeded managed artifacts. If it does, the classification must be reopened.

## Scope ruling 2 — U5 random staging child symlink

```
ID=U5_RANDOM_STAGING_CHILD_SYMLINK
DISPOSITION=NON_LOAD_BEARING_LOW_PROBABILITY_PRESEEDING_CLASS
ROOT_L_BLOCKER=NO
ROUTE=ROOT_O_COLD_REVIEW
```

The fixed managed staging directory itself is protected by rule 3.

The remaining case requires a pre-existing symlink at the writer's own random-suffixed staging child.

Closing it robustly would require either:

- rejecting/preflighting arbitrary pre-existing staging children; or
- per-child no-follow/openat-style creation semantics.

That is outside the bounded fixed-name symlink repair.

Do not interpret this ruling as production-grade hostile-directory security.

## Scope ruling 3 — FL2R6B-S1 check-then-use race

```
ID=FL2R6B_S1
DISPOSITION=EXPLICIT_APPROVED_SCOPE_LIMITATION
ROOT_L_BLOCKER=NO
```

The continuation prompt explicitly excluded a hostile concurrent-filesystem redesign.

A second OS process can still replace a validated path with a symlink between check and first use.

Race-free closure requires a dirfd/openat-style architecture or equivalent handle-based confinement and therefore remains outside the approved bounded repair.

## Bookkeeping ruling

The Root-L handoff contains historical top-level fields from older continuations, including an old top-level `PRODUCT_TERMINAL_SHA`.

For the final accepted Root-L input, those historical fields are superseded by the latest `SYMLINK_CONTINUATION` section and this owner/coordinator acceptance.

Root N must pin:

```
ROOT_L_TERMINAL_SHA=10d496d723fcee601fe6e274e5325a3591fb74a9
ROOT_L_PRODUCT_TERMINAL_SHA=a04daad5a6494328d06561c8984fcb28a841d220
```

and must not infer the accepted product SHA from an older top-level historical field.

The earlier fabricated chat-only SHA is explicitly rejected and never authoritative.

## Mandatory Root-N residuals

Root N must carry forward and adjudicate the already-routed convergence items:

- `DELTA-L-3` — Root-H/shared workspace source-authority resolver must admit the owner-authorized `src/gate2/**` subtree without weakening historical authority;
- `DEF-8` — G-to-K source-binding bridge;
- `DELTA-L-4` — Root-G ReviewBundle residual, routed N/O as applicable.

Root N must not opportunistically solve U1/U3, U5 or the hostile-filesystem race unless they become directly load-bearing to integration and the owner expands scope.

## Other non-blocking residuals

Remain explicit:

- RES-L2-1 sparse/right-sized append content limitation;
- RES-L2-2 restore exception masking;
- RES-L2-4 dead defensive shim;
- historical stale xfail reason-text debt where still applicable.

## Final disposition

```
ROOT_L_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE
ROOT_L_ACCEPTED_FOR_N=YES
DO_NOT_MERGE_MAIN
```

This acceptance is reliability-software acceptance under the current charter. It is not archive-scale empirical proof, hostile-filesystem security certification, infrastructure adoption, provider/model authorization, real workload execution or Gate promotion.
