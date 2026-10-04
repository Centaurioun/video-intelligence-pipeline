# H3-D05 generated fixture packet: independent review

**Run:** `run-20261005-h3-d05-generated-fixture-packet`  
**Lane:** `review-h3d05-fixture-packet-01`  
**Base:** `6f1ccc188e9bae07d7a7d0ee8cec4c15a577eef9`  
**Reviewed candidate:** `f9bfce235711d06a67c6b3b22986a1c2f303602d`  
**Review disposition:** two small findings accepted and addressed in the packet follow-up; no critical findings. The reviewer assessed the candidate SHA above, not the post-correction tree.

## Strengths

- The packet contained six valid cases and eight isolated invalid cases matching the accepted audit matrix.
- Fixed vectors and literal rankings agreed under independent dot-product calculation, including the V02 tie order and V03 null score/rank coverage rows.
- Fixed judgments agreed with the stated one-query `macro_hit_at_1` arm values and deltas.
- The cases fixed `occurred_at` to `SYNTHETIC_FIXED`, `wall_time_ms` to `null`, and backend/runtime/resource observations to `NOT_OBSERVED`; provider/model/media identity claims were absent.
- All 22 stored canonical JSON bodies matched their SHA-256 values and corresponding source objects.
- The packet stayed in documentation evidence and did not depend on an in-progress D04 repair candidate.

## Findings and dispositions

### Critical

None.

### Important

1. **V03 omitted vector lacked a declared omission reason.** The initial candidate had `vector: null` and `failure_reason: null` but expected `OMITTED` coverage. This could leave the omission unexplained. **Disposition:** added fixture-level `fixture_outcome_reason: DECLARED_SYNTHETIC_OMISSION_NO_VECTOR_REQUESTED` to the V03 baseline candidate. The separate fixture annotation preserves the D03 `OMITTED` classification rather than populating a failure field that would mean `FAILED`.
2. **V02 “neutral” wording could be read as a passing outcome.** Its equal scores produce delta `0.0`, below `min_delta=0.5`, so the literal report remains a valid synthetic `QUALITY` threshold failure. **Disposition:** clarified that “neutral” means equal arm values and no superiority/winner claim; the expected threshold failure remains explicit.

### Minor

None.

## Recommendations

Retain the fixture-level reason separate from D03 failure status and keep the V02 distinction between neutral comparison and threshold disposition visible to future harness authors.

## Behavior set aside

- Harness implementation and runtime behavior: outside this prebuild packet.
- Side-effect instrumentation execution: outside this docs-only data/oracle task.
- D02/D03/D04 candidate reconciliation: retained as future execution gates in the frozen core and accepted audit.
- Gate promotion and winner selection: prohibited by the bounded packet authority.

## Assessment

The independent review returned **Needs small corrections** for the reviewed candidate. Both findings were addressed in the follow-up packet. The root then rechecked the revised case counts, fixed observation fields, unique comparison/attempt IDs, and all canonical-body digests. The review agent did not inspect the post-correction commit.
