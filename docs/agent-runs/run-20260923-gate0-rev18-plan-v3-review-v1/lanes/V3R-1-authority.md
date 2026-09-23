# Gate-0 Revision-18 Implementation Plan v3 — V3R-1 Independent Review

Date: 2026-09-23

## Frozen subject

LANE=V3R-1  
ROLE=PLAN_V3_AUTHORITY_P2_P6_ROW21_TRACEABILITY  
PLAN_REVIEW_SUBJECT_SHA=753a98f59e9f1e7ca3f3772de1b6b6dee80e410b  
PLAN_BLOB=aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6  
BRANCH=review/gate0-rev18-plan-v3-r1-authority-v1

This lane is review-only. The later metadata-only freeze commit was not used as the review subject.

## Authority / successor verification

At the frozen subject, failed v1 remains blob `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`, failed v2 remains blob `e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2`, v3 is the added successor blob `aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6`, Revision-18 spec remains `21e651503bff6dc2b369ad45923d16a3af8adf1c`, and Revision-18 ruling remains `97c8c7e0ebddad715bf1002a44d71720965735d9`.

The separately pinned owner approval resolves at `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1` to blob `3f6230e8663e4267eddf7cada1608ea5396708b2`. The separately pinned v2 convergence resolves at `7737e5ea00b587edfe6bb8d46f00cf72a182e334` to blob `f95b61637c80cb6048016ac35285e83417355a05`. These are not substituted for candidate-lineage or future-controller authority.

Comparison from failed-v2 subject `9062eb3309fd6286088731aa91dbf2fe05f639b8` to the frozen v3 subject is ahead-only with that exact merge base; only the v3 plan and author-verification memo are added. v1/v2 are not mutated.

The three final owner-approved architecture families remain exact, `C2_AMENDMENT_REQUIRED=NO`, future controller authority remains verifier-derived at the future evaluation point, and implementation remains separately unauthorized.

## V3-01 — P2

CLOSED.

The H contract has exactly four semantic members: `base_controller_commit`, `applicable_spec_blob`, `applicable_plan_blob`, and `generation_ordinal`. No fifth semantic input is added.

Executable negatives cover repository identity empty, uppercase, non-hex, wrong Git object-id width and encoded-length >u16, plus ordinal 0, negative, non-integer, `2**64`, and >u64. Every malformed case must fail with `GENERATION_IDENTITY_COLLISION` before the private hash primitive; the test monkeypatches `_sha256_generation_identity_payload` to a forbidden callable and requires invocation count zero. No generation identity is returned on that exception path.

Independent lawful four-input mutation tests remain. Committed identity reuse remains independently fail-closed.

## V3-02 — P6/N5

CLOSED.

Production API remains one selector-free argument: `extract_s8_from_n4a_application(application:N4ATransientApplication)->bytes`.

Exact-type negative fixtures cover wrong generation, stale lifecycle, consumed handle, replayed copy, exact-type hand construction without lawful verifier provenance, exact-type substituted private subject, and commit-B subject encoded in the transient handle. Every case must fail before the private codesign leaf with `SIGNED_BYTES_NOT_VERIFIER_DERIVED` and leaf count zero.

The lawful positive test substitutes only the private leaf, requires exactly one leaf invocation, and returns exact stdout bytes without decode/trim/re-serialization. No real codesign executes.

## V3-03 — row 21

CLOSED.

The plan names and patches production module attributes for host dependency derivation, stable-census observation, host native-image re-read, live build, and N5 codesign extraction. The dedicated row-21 test invokes the real `evaluate_row21_retained_reverification(...)` and requires forbidden production-call count zero.

The row-21 contract additionally requires exact retained B, exact S8 from S13, exact S1 from B parent S7, §10.3 expected-policy reconstruction only from retained S1/frozen semantics, P7 rerun, P8 rerun, retained event-time S11 RESULT provenance loaded/asserted as RESULT rather than primitive evidence, historical B1 metadata-only, B never a codesign subject, and no historical N5 re-observation claim. The retained fixture contains repository-retained subjects only, with no host path or transient-application path.

## P1–P25 and Tier-1 1–21 regression

Fresh mechanical extraction of v3 §9.1 contains every base predicate P1 through P25, including split P3a/P3b, P5a/P5b and P18a/P18b/P18c. Every predicate has an implementation task owner and an executable named test owner. No predicate is lost.

Exactly 21 unique Tier-1 test contracts are present and their numeric ids are exactly 1..21. Task 13 requires rows 1–18 CAPABILITY, row 19 AGGREGATE/P22, row 20 CLOSURE/P23, and row 21 REVERIFICATION with no predicate id and outside P22. Rows 2 and 4 remain phase-aware. Synthetic fixtures are capability data only and cannot prove historical N4a or Generation-B execution.

## State / authorization / widening

`PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED` and `GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE` are preserved.

No implementation, profile-freeze measurement, venv provisioning, dependency install/download, build/sign, Generation B, live Stage B, provider/model activity, protected media, runtime-policy approval or Gate promotion is authorized by this plan/review.

No architecture widening was found: no new evidence class, DAG node, sixth N4a retained field, P19 class, third P20 mode, optional seed, parser selector, target-safety predicate or new authority semantic.

## Finding V3R1-N01

CLASS=NONBLOCKING  
CHALLENGED_CLOSURE=TIER1_ROWS_1_21_MECHANICAL_NAMING

Exact v3 evidence: §9.1 lists `test_tier1_row01_...`, then `test_tier1_row03_generation_identity_tuple_and_reuse`, then `test_tier1_row02_phase_aware_s1_binding`; §9.2 says the names are in row order.

Exact Revision-18 evidence: TABLE-TIER1-GATE orders row 1=P1, row 2=P3a/P3b, row 3=P2.

Consequence: the phrase “in row order” is literally false. It does not lose or mis-map a row: all 21 row ids are unique and complete, the test names themselves encode the correct row ids, and Task 13 independently fixes row kinds/indices. This is therefore nonblocking.

Repair authority: future plan-only editorial clarification within approved Revision 18 if desired; no architecture decision. This lane does not remediate the frozen subject.

## Verdict

LANE_VERDICT=PASS  
MATERIAL_FINDINGS=NONE  
NONBLOCKING_FINDINGS=V3R1-N01  
ARCHITECTURE_DECISION_FINDINGS=NONE  
FINAL_REV18_AUTHORITY_BOUND=YES  
V1_V2_PRESERVED=YES  
V3_01_P2_CLOSED=YES  
V3_02_P6_N5_CLOSED=YES  
V3_03_ROW21_CLOSED=YES  
P1_P25_TRACEABILITY_CLOSED=YES  
TIER1_ROWS_1_21_CLOSED=YES  
BASELINE_NOT_OBSERVED_PRESERVED=YES  
AUTHORIZATION_BOUNDARIES_PRESERVED=YES  
ARCHITECTURE_WIDENING=NO  
PLAN_MUTATED=NO  
SPEC_MUTATED=NO  
IMPLEMENTATION_AUTHORIZED=NO
