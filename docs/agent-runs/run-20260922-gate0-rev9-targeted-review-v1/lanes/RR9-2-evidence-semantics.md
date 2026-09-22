# RR9-2 — Independent Evidence-Semantics Review — IN PROGRESS

**Lane:** `RR9-2`  
**Role:** `N4A_N4B_N5_S8_EVIDENCE_SEMANTICS`  
**Review subject:** `44efd6276193590f21ad17620ed8e33111ee579a`  
**Review subject spec blob:** `b241a73a80a51ab2bc477dae0730e62beaf8c65f`  
**Branch:** `review/gate0-rev9-r2-evidence-semantics-v1`  
**Status:** `IN_PROGRESS_AFTER_SUBSTANTIVE_FALSIFICATION`

This lane is static review only. It performs no implementation, remediation, build/sign, Generation B,
live Stage B, provider/model call, or protected-media processing.

## Verified review identity

- Subject commit resolves exactly to `44efd6276193590f21ad17620ed8e33111ee579a`.
- Governed specification resolves at that subject to blob
  `b241a73a80a51ab2bc477dae0730e62beaf8c65f`.
- Convergence ruling resolves to blob
  `9570052f5b3af5a180f13bbdcd1dc246566e2c1d`.
- Owner-delegated architecture direction resolves to blob
  `8f1120cca42e3391219b0f221f540823f2a90700`.
- Historical B+D1 ruling path
  `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`
  resolves to blob `82f035fbe45f4af99a72174b7af7bdb54609789e`.

## RR9-2-F01 — CR-01 continuity capability does not yet mechanically prove measurement-origin continuity

**Proposed class:** `MATERIAL_BLOCKER`

**Challenged claim:** CR-01 is closed by
`N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` and Tier-1 row 5.

**Repository evidence:**

- Convergence ruling §4 requires the successor to “mechanically prove same-invocation
  N4a-measurement → N4b-serialization continuity,” rejecting recomputation, prior-generation replay,
  matching-value injection, and alternate producer/build/runtime sources.
- Specification §4.2 and §8.1 say N4a measures the exact immutable S1/S2 handoff objects and places
  exactly those four results in one verifier-private, opaque, single-use current-invocation handle.
- Tier-1 row 5 requires N4b to accept only that handle, rejects scalar/metadata alternate input, and
  adversarially tests recomputation from S7 **in N4b**, prior-generation handle replay, matching scalar /
  forged-handle injection, and producer/build/runtime-adapter sourcing.
- Tier-1 rows 2 and 4 separately prove that the verifier-owned N4a renderer/signer handoff boundaries
  exist and measure the exact consumed objects, but they do not mechanically bind the scalar results of
  those measurement operations to the values used to construct the row-5 handle.

**Conforming adversarial implementation:**

1. N4a correctly measures the exact immutable S1 and S2 handoff objects, satisfying rows 2 and 4.
2. N4a discards those four measured scalar results.
3. Still inside the same N4a invocation, a helper re-reads parent-S7 S1/S2 (or a prior generation's
   matching primitive when the preimages are identical), recomputes/copies the same four scalar values,
   and constructs a fresh current-invocation opaque handle from those replacement values.
4. N4b has no scalar API, performs no S7 recomputation itself, rejects prior handle objects and forged
   external handles, consumes the fresh handle once, and serializes its four values.
5. On equal preimages, the retained primitive equals the correct hashes/octet counts, so later rows 2/4
   retained-evidence comparisons also pass.

This implementation satisfies the stated handle shape/lifetime and N4b-source tests while violating the
required historical source law: the serialized values are not the same measurement results produced by
the actual handoff measurement operations.

**Consequence:** The named capability currently proves “fresh opaque handle consumed once by N4b” plus
value equality, not the historical causal origin of the four values. Therefore the written Tier-1 gate
does not yet distinguish a fake current-invocation wrapper around recomputed/replayed scalars from actual
N4a-measurement → N4b-serialization continuity.

**Repair authority:** Appears inside current convergence authority. CR-01 itself expressly requires this
mechanical provenance closure and authorizes no new DAG node. This memo does not propose remediation.

## Review still in progress

Pending targeted checks:

- N5/S8 two-surface event-time subject and durable exact-S8 joins;
- P3a/P3b/P4 and P5a/P5b/P6/P7/P8 truth preservation;
- Tier-1 rows 2/4/5/6/7/19/21 phase semantics;
- independent graph consequence / edge count;
- retained-event evidence versus historical event observation;
- final changed-path and blob verification.
