# Root L Owner/Coordinator Review — Bounded Operational-Substrate Remediation Required

**Date:** 2026-09-25
**Reviewed remote head:** `076d3ee3a3d4fb5831bb0281e7cbf7e6fb36504d`
**Reported product terminal:** `a951a5b8525928098198fac944eae9c5c63fd762`
**Base:** `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`

```
STATUS=ROOT_L_BOUNDED_SUBSTRATE_REMEDIATION_REQUIRED
ROOT_L_ACCEPTED_TERMINAL=NO
MAIN_INTEGRATION_READY=NO
```

## Independently verified clean facts

- canonical main remains `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Root-L remote head is exactly `076d3ee3a3d4fb5831bb0281e7cbf7e6fb36504d`;
- Root-L is 11 ordinary commits ahead of the frozen K durable handoff head;
- the base-to-head diff contains 125 paths and matches the declared Root-L ownership family plus the original narrow DEF-4 amendment;
- `a951a5b8...` is the last source/schema/test-changing commit;
- `076d3ee3...` is a durable-state-only handoff child;
- K's public-interface digest tool includes `persistent_local_index.storage` and `persistent_local_index.indexer` public signatures plus persisted wire identifiers; the reported digest remained unchanged across the original Root-L product state;
- Root-L's Gate-2 Tasks 6–10 implementation and independent-verifier work are substantial and internally coherent on the evidence reviewed;
- the reported runtime test counts remain Root-L local execution evidence; this coordinator did not rerun those suites.

## Accepted Root-L closures

The following are accepted and must not be reopened without a regression:

```
F_TASKS_1_5_COMPATIBILITY=PASS
K_DEF_4_SINGLE_WRITER_INIT=PASS
TASK_6_FAULT_RECOVERY=PASS
TASK_7_DECISION_REDUCER=PASS
TASK_8_EVIDENCE_BUNDLE=PASS
TASK_9_INDEPENDENT_VERIFIER=PASS
TASK_10_SYNTHETIC_PROTOCOL=PASS
ROOT_G_REVIEW_BUNDLE_FAIL_CLOSED_ANALYSIS=ACCEPTED
```

The DEF-4 repair is accepted: generation open now occurs only after the generation-specific writer lock is acquired, and the K public interface signature/schema digest remained unchanged.

## Why Root L is not yet terminal

Root L's mission is not merely to add Gate-2 schemas. It is the reliability/recovery software completion root for the actual K operational substrate.

Several findings recorded as deferred are load-bearing reliability or path-integrity defects in that substrate. They were legitimately outside the *original* DEF-4 purpose amendment, but they cannot be left as ordinary N/O debt if Root L is to claim reliability software completion.

The owner now grants a bounded continuation for these exact defects.

## L2-R0 — machine-readable handoff syntax

```
SOURCE=.orchestration/.../root-l/problems/produced_contract_deltas.json
DISPOSITION=MANDATORY_DURABLE_STATE_REPAIR
```

The reviewed file is not valid JSON: the `DELTA-L-4` object is followed directly by the `DELTA-L-5` object without a separating comma.

This does not alter product behavior, but it breaks machine-readable handoff consumption by N/O.

Required closure:

- make every Root-L `.json` durable-state artifact parse successfully with the Python stdlib JSON parser;
- preserve all existing delta content and provenance;
- add a small machine-readable-state parse check to Root-L final proof.

## L2-R1 — stale strict-xfail pin

```
SOURCE=DELTA-L-1
DISPOSITION=MANDATORY_TEST_CONVERGENCE_REPAIR
```

The only reported whole-tree failure is a strict XPASS whose test body already asserts the repaired DEF-4 behavior.

The owner now explicitly authorizes editing:

`tests/vip_fvs/adversarial/test_k_resume_determinism.py`

only to convert this fixed-defect xfail pin into a mandatory assertion.

Do not weaken or delete the test body.

Required result:

- the test runs normally and passes;
- the whole repository no longer has this artificial failure.

## L2-R2 — short-vector append can overcommit authority

```
SOURCE=PROB-L-K-SHORT-VECTOR-APPEND / DELTA-L-2
DISPOSITION=CONFIRMED_LOAD_BEARING_RELIABILITY_BLOCKER
```

Current `append_source_segment` advances SQLite `committed_vector_bytes` from the intended payload length without proving the achieved physical vector-file size after append.

A silent short append can therefore:

1. report the source INDEXED / commit rows;
2. leave physical bytes shorter than committed authority;
3. make reader and writer recovery refuse permanently;
4. provide no legal repair path because truncation cannot extend missing vector data.

Required closure:

- physical achieved vector length must be independently checked before authoritative DB counts advance;
- a short/partial append must fail before provenance/count commit;
- any uncommitted physical tail/partial write must be restored/truncated to the prior committed byte boundary;
- no vector bytes may be fabricated or zero-extended as recovery;
- the next writer must remain able to reopen from the prior committed state.

Do not trust the return value of a mocked/write call as authority; verify actual file size.

## L2-R3 — post-commit manifest-mirror failure misreports durable success as FAILED

```
SOURCE=PROB-L-K-MIRROR-FAILURE-ASYMMETRY / DELTA-L-2
DISPOSITION=CONFIRMED_LOAD_BEARING_ACCOUNTING_BLOCKER
```

Rows/vectors/SQLite authority are durably COMPLETE before the informational manifest-mirror refresh. If that refresh fails, the current exception path causes `index_one_source` to report FAILED even though the source is already committed and searchable.

This creates false retry/cleanup semantics.

Required closure:

- a post-commit mirror-refresh failure must not reclassify a durably COMPLETE source as FAILED;
- preserve the stale-lower mirror recovery rule;
- report INDEXED with a deterministic non-fatal detail, analogous to the already accepted thumbnail-publication treatment;
- do not hide a pre-commit failure as success.

Prefer preserving existing public function signatures. If a private typed post-commit condition is needed between storage/indexer, keep it internal unless evidence proves a public contract change is unavoidable.

## L2-R4 — sibling-generation check-then-act TOCTOU

```
SOURCE=PROB-L-K-SIBLING-GUARD-TOCTOU / DELTA-L-5
DISPOSITION=CONFIRMED_LOAD_BEARING_SINGLE_WRITER_BLOCKER
```

Two concurrent writers using different generation IDs in the same index root can both pass the sibling-manifest check before either publishes its manifest, creating two resumable generations despite the v1 one-generation-per-root invariant.

This is directly within Root L's single-writer/reliability charter.

Required invariant:

> The index-root one-generation compatibility decision and first publication must be serialized/atomically claimed across different generation IDs.

The exact implementation mechanism is not preselected.

Use Superpowers brainstorming if the repair requires a new internal locking/claim design.

Constraints:

- preserve the accepted DEF-4 property that a writer refused by the generation writer lock does not create generation state;
- do not silently adopt multi-generation-per-root behavior;
- do not introduce distributed leases/external infrastructure;
- avoid deadlock between any index-root guard and generation-specific writer lock;
- lock/claim acquisition order must be deterministic and covered by adversarial concurrent tests.

## L2-R5 — late refusal can rewrite/bricks an existing generation

```
SOURCE=PROB-L-K-LATE-REFUSAL-BRICKS-GENERATION / DELTA-L-5
DISPOSITION=CONFIRMED_LOAD_BEARING_RECOVERY_BLOCKER
```

When manifest state is missing/inconsistent but SQLite `generation_state` exists, the current open path may write/rewrite manifest state before `_ensure_generation_state` discovers an incompatible persisted identity. The refusal can therefore mutate the very generation it rejects and leave it unreopenable.

Required closure:

- identity compatibility that can be checked from existing authoritative persisted state must be checked before rewriting identity-bearing manifest state;
- a refused resume/open must not rewrite an existing valid identity into the requested incompatible form;
- refusal must preserve the last known recoverable committed state;
- WAL/SHM creation or incidental SQLite side effects must not be mistaken for a successful identity migration;
- no automatic migration is authorized.

Use a read-only/preflight observation of existing state where feasible before any identity-bearing write.

## L2-R6 — generation_id path confinement

```
SOURCE=PROB-L-K-GENERATION-ID-UNVALIDATED / DELTA-L-5
DISPOSITION=CONFIRMED_PUBLIC_API_PATH_INTEGRITY_BLOCKER
```

The prior handoff labeled this LOW because the current CLI derives a 64-hex generation id. That is insufficient.

`GenerationSpec` and `index_inputs` are part of K's public-interface digest. A direct API caller can construct a GenerationSpec, and `open_or_create_generation` currently joins `spec.generation_id` as a filesystem component without validating confinement.

Required closure:

- generation_id must be a single safe relative path component;
- reject absolute paths, empty/dot/dot-dot forms, slash/backslash traversal, NUL and any form that resolves outside `index_root/generations/<one component>`;
- do not require an arbitrary new scientific identity format if simple confinement validation is sufficient;
- derived normal 64-hex generation IDs must remain valid;
- the rejected call must create no out-of-root artifact.

If the safest validation lives in `model_space.py`, the owner grants that exact surface below.

## Residuals that may remain routed to N/O

### DELTA-L-3 — workspace verifier subtree grant

```
ROUTE=ROOT_N_CONVERGENCE
ROOT_L_BLOCKER=NO
```

This is the same shared observed-path-vs-authorized-domain resolver family seen in I/J. Root L must not edit `scripts/verify-workspace.sh`.

### DELTA-L-4 — Root-G review-bundle residual

```
ROUTE=ROOT_N/O
ROOT_L_BLOCKER=NO
```

The orphaned validated refinement artifact and bare ValueError remain fail-closed: no evidence is upgraded, no source media is mutated, the conflicting sealed bundle is preserved, and the orphan is not reachable as accepted evidence without a sealed bundle.

Root L's Gate-2-side restart/recovery analysis is accepted. Do not modify Root-G product in this continuation.

### DEF-8

```
ROUTE=ROOT_N_CONVERGENCE
ROOT_L_BLOCKER=NO
```

Do not invent a G→K bridge here.

### Empirical scale/model items

Remain NOT_OBSERVED and outside software closure.

## Explicit widened write authority for this continuation

In addition to Root-L's existing Gate-2/durable-state authority, the owner now grants writes **only as required for L2-R0..L2-R6** to:

- `experiments/persistent_local_index/storage.py`
- `experiments/persistent_local_index/indexer.py`
- `experiments/persistent_local_index/model_space.py`
- `experiments/persistent_local_index/tests/test_storage.py`
- `experiments/persistent_local_index/tests/test_indexer.py`
- `experiments/persistent_local_index/tests/test_model_space.py`
- `tests/vip_fvs/adversarial/test_k_resume_determinism.py`
- directly relevant new/extended Root-L reliability tests under `tests/gate2/**`
- Root-L durable state under `.orchestration/software-architecture-completion-20260925-v1/goals/root-l/**`

This is not general Root-K ownership.

`search.py`, K coordinator/adapters, Root-G, Root-H, other sibling roots and canonical main remain read-only.

## K public-interface digest rule

Run the frozen Root-K interface-digest tool before and after remediation.

Preferred result:

```
K_PUBLIC_INTERFACE_DIGEST_AT_TERMINAL
=
ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18
```

Behavior may be hardened without changing public signatures/dataclass fields/wire identifiers.

If the digest must change to close a load-bearing defect:

- do not conceal it;
- record old/new digest and exact descriptor delta;
- treat the new digest as a produced contract delta for N;
- rerun K/J/L consumers as applicable.

## Required fresh falsification

Fresh lanes that did not author the fixes must attack at least:

1. short physical vector append with actual on-disk size below intended bytes;
2. DB commit failure after a successful physical append;
3. post-commit manifest mirror failure;
4. restart after stale-lower mirror;
5. concurrent different-generation writers in one index root;
6. concurrent same-generation writers / original DEF-4 lock-refusal case;
7. manifest-missing + existing generation-state incompatible identity;
8. generation_id `../escape`, absolute path, slash/backslash, dot/dot-dot, NUL;
9. honest derived generation id;
10. stale strict-xfail removal still leaves the assertion green.

## Required terminal conditions

A new Root-L terminal claim is acceptable only when:

```
ROOT_L_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

DEF4_SINGLE_WRITER_INIT=PASS
SHORT_VECTOR_APPEND_FAIL_CLOSED=PASS
POST_COMMIT_MIRROR_DISPOSITION=PASS
CROSS_GENERATION_ROOT_SERIALIZATION=PASS
LATE_REFUSAL_PRESERVES_RECOVERABLE_STATE=PASS
GENERATION_ID_PATH_CONFINEMENT=PASS

STALE_DEF4_XFAIL_REMOVED=PASS
ROOT_L_MACHINE_READABLE_STATE=PASS

TASK_6_FAULT_RECOVERY=PASS
TASK_7_DECISION_REDUCER=PASS
TASK_8_EVIDENCE_BUNDLE=PASS
TASK_9_INDEPENDENT_VERIFIER=PASS
TASK_10_SYNTHETIC_PROTOCOL=PASS
TASK_11_FINAL_PROOF=PASS

K_PUBLIC_INTERFACE_DIGEST_REPORTED=PASS

WHOLE_REPOSITORY_NO_UNEXPLAINED_FAILURE=PASS

INFRASTRUCTURE_ADOPTION=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
REAL_WORKLOAD_RUN=NO
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
```

No merge to main is authorized.
