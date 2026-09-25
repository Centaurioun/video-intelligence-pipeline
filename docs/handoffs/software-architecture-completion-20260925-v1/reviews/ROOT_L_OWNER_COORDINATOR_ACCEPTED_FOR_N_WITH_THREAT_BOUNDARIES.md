# Root L Owner/Coordinator Final Review — Accepted for Root N with Explicit Threat Boundaries

**Date:** 2026-09-25  
**Reviewed Root-L remote head:** `10d496d723fcee601fe6e274e5325a3591fb74a9`  
**Product terminal:** `a04daad5a6494328d06561c8984fcb28a841d220`  
**Symlink-continuation start:** `07f0f16b4bf66c55135c21ddfbb2e2c7789d2368`  
**Canonical main:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=ROOT_L_ACCEPTED_FOR_N
ROOT_L_ACCEPTED_TERMINAL=YES
MAIN_INTEGRATION_READY=NO
```

## Independently verified repository facts

- canonical main remains exactly `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Root-L remote points exactly to `10d496d723fcee601fe6e274e5325a3591fb74a9`;
- the symlink continuation is six commits ahead of `07f0f16b...` and zero behind;
- `a04daad5...` is the final source/test-changing commit for the symlink continuation;
- `e34ca971...` and `10d496d7...` are durable handoff/documentation children;
- the corrected pre-symlink product terminal is exactly `7255e14cbc31b45d1eece7081fa2329f2d0ebaa6`;
- the previously reported fabricated full SHA is not accepted as evidence;
- K public-interface digest remains `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`;
- product changes remain inside the Root-L authorized persistent-index reliability surfaces.

Reported test counts are Root-L execution evidence and were not independently rerun by this coordinator.

## Accepted L2-R6b closure

The owner-required symlink/filesystem-redirection class is materially closed for the frozen bounded contract.

```
GENERATION_ID_LEXICAL_CONFINEMENT=PASS
GENERATION_FILESYSTEM_INDIRECTION_CONFINEMENT=PASS
PRELOCK_SYMLINK_ESCAPE=REFUSED
DIRECT_OPEN_SYMLINK_ESCAPE=REFUSED
GENERATIONS_DIR_SYMLINK_ESCAPE=REFUSED
GENERATION_SIBLING_ALIAS=REFUSED
OUT_OF_ROOT_ARTIFACTS_ON_REFUSAL=NONE
```

The shared `validate_confined_generation_root()` now composes:

1. portable lexical single-component validation;
2. managed `generations` directory symlink refusal;
3. selected generation-child symlink refusal;
4. fixed managed-descendant symlink refusal, including SQLite-owned database sidecar names.

Both public filesystem join paths reassert the rule:

- `indexer.index_inputs` before writer-lock derivation/acquisition;
- `storage.open_or_create_generation` before identity-bearing generation writes.

The fresh falsification discoveries FL2R6B-D1 and FL2R6B-D2 were repaired before the product terminal.

## Prior Root-L closures preserved

The following remain accepted unless Root N integration itself regresses them:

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

## Owner threat-boundary ruling — U1/U3 hard-link indirection

```
ID=U1_U3_HARD_LINK_INDIRECTION
DISPOSITION=REAL_BUT_OUTSIDE_BOUNDED_L2_R6B_THREAT_MODEL
ROOT_L_BLOCKER=NO
ROUTE=ROOT_O_COLD_REVIEW / FUTURE_HOSTILE_FILESYSTEM_ARCHITECTURE_IF_REQUIRED
```

Fresh falsification proves a pre-existing hard link at a managed file path can cause writes through the in-root pathname to mutate the same inode reachable from an external pathname.

Example evidence includes `vectors.f32` causing an external hard-linked file to grow from 21 bytes to 3072 bytes.

This is real and must not be described away.

It does not, however, violate the frozen L2-R6b **symlink/path-resolution** contract:

- a hard link does not cause the managed pathname to resolve outside `index_root`;
- no symlink is followed;
- the path is still the intended in-root directory entry;
- detecting/forbidding all pre-existing hard-link aliasing requires a broader hostile/pre-populated-filesystem trust policy (for example link-count/inode policy and its false-positive semantics), which was not part of the bounded remediation.

Owner ruling:

> Root-L software closure assumes the managed index root is not pre-populated by an adversary using hard-link inode aliasing. The current system is not certified against hostile-at-rest hard-link attacks.

Root O must re-test this classification cold.

Root N is not authorized to invent a general hard-link security policy as an integration patch.

## Owner threat-boundary ruling — U5 random staging-child symlink

```
ID=U5_RANDOM_STAGING_CHILD_SYMLINK
DISPOSITION=REAL_LOW_SCOPE_HOSTILE_PREPOPULATION_RESIDUAL
ROOT_L_BLOCKER=NO
ROUTE=ROOT_O_COLD_REVIEW
```

Fresh falsification can force/predict the writer's random staging suffix and pre-create a symlink at the eventual dynamic staging child, causing writes through that dynamic child.

This is not the deterministic fixed managed-entry class frozen in L2-R6b and requires hostile prepopulation/prediction of a writer-generated staging name.

The fixed managed staging root itself is covered and a symlink at `staging` is refused.

Owner ruling:

> Dynamic random staging-child prepopulation remains outside the bounded fixed-descendant symlink contract. Do not claim general hostile-filesystem symlink immunity.

Root O must re-test whether integration creates any ordinary/non-hostile path to this condition.

## Existing explicit race boundary

FL2R6B-S1 remains an owner-approved scope limitation.

The bounded implementation uses read-before-use filesystem checks. A hostile concurrent process can still replace a validated path after validation and before use.

Race-free protection would require a different dirfd/openat-style filesystem architecture.

That architecture was explicitly excluded from this bounded continuation.

Do not describe Root L as race-free against a hostile local process.

## Integrity corrections

CORR-L-1 and CORR-L-2 are accepted as durable corrections:

- CORR-L-1 records the previously fabricated terminal SHA and the correct exact commit;
- CORR-L-2 records the prior commit-prose overclaim and the falsification that exposed the missing descendant-symlink rule.

Historical pushed commits are not rewritten.

The corrections do not alter product/test evidence.

## Non-blocking Root-N/O residuals

The following remain explicit:

- DELTA-L-3 Root-H workspace-verifier current-root grant mismatch -> Root N;
- DELTA-L-4 Root-G review-bundle residual -> Root N/O;
- DEF-8 G-to-K bridge -> Root N;
- U1/U3 hard-link hostile-prepopulation boundary -> Root O/future architecture if required;
- U5 dynamic random staging-child symlink -> Root O;
- FL2R6B-S1 hostile concurrent filesystem race -> explicit scope limitation;
- RES-L2-1/2/4 low/info reliability/cleanup debt.

## Root-N immutable input

Root N may consume:

```
ROOT_L_TERMINAL_SHA=10d496d723fcee601fe6e274e5325a3591fb74a9
ROOT_L_PRODUCT_TERMINAL_SHA=a04daad5a6494328d06561c8984fcb28a841d220
ROOT_K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18
```

Root N must preserve K-before-L semantics and must not weaken any accepted L2-R0..R6 / Tasks 6..11 behavior.

Root N owns only actual cross-root convergence defects and the already-routed DELTA-L-3 / DEF-8 / relevant DELTA-L-4 convergence work.

## Final disposition

```
ROOT_L_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE
ROOT_L_ACCEPTED_FOR_N=YES
DO_NOT_MERGE_MAIN
```

This acceptance is software-architecture acceptance under the current charter, not archive-scale reliability evidence, hostile-filesystem security certification, infrastructure adoption, empirical Gate-2 completion, provider/model authorization, or Gate promotion.
