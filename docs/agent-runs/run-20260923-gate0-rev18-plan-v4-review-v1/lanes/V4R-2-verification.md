# Gate-0 Revision-18 Plan v4 — V4R-2 Final Verification Review

Date: 2026-09-23  
Lane: `V4R-2`  
Role: `PLAN_V4_FINAL_VERIFICATION_FV1_FV2_FV3`  
Review mode: strict review-only; no implementation, remediation, runtime measurement, build/sign, Generation B, or live Stage B.

## 1. Frozen review subject

- subject: `3eda880caf261569c5bb2cad385ec0b9cda481a2`
- plan: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v4.md`
- plan blob: `fc5599caeaabe32878e1b56de75207265bad3b59`
- binding v3 convergence: `637d0c6b219ca3c1ab2fbde5b96d923357be4589`
- convergence blob: `138e1ac64839d76a1177baae6f05ac39523d27ba`
- moderator intake: `93ad8b2b75d428ff4efb97a69597c62c5cee1f22`
- moderator intake blob: `3722c6b8a1cf7072f3a898eb611461f14cf75bb6`

The v4 subject is exactly one commit ahead of the failed-v3 review subject `753a98f59e9f1e7ca3f3772de1b6b6dee80e410b`, zero behind, with that exact merge base. The subject adds only the v4 plan and its author-verification memo. No implementation/test/schema path is changed by the reviewed subject.

`BASE_VERIFIED=YES`.

## 2. Independent V4-04 inventory recomputation

I parsed only the frozen §7 JSON expansion grammar; no implementation-authored expected-ID registry was used.

Recomputed inventory:

| Component | Count |
|---|---:|
| Singleton literals | 139 |
| Parameter-family nodes | 659 |
| Total pre-deduplication | 798 |
| Unique expanded node IDs | 798 |
| Duplicate node IDs | 0 |
| Distinct test files | 20 |

Parameter-family counts independently recomputed:

- accepted numeric load-command policy rows: 43;
- rejected numeric load-command policy rows: 11;
- load-command structural variants: 144 across 43 structural families, including 15 applicable fourth `NONZERO_RESERVED_OR_PADDING` falsifiers;
- Header64 rows: 8;
- FAT cases: 12;
- RR18-2-N01: exact ids `0,1,2,3`;
- generation-identity mutation rows: 4;
- P2 invalid-precondition rows: 10;
- anchor-mutation rows: 4;
- exact-handle forgery/provenance matrix: 56;
- oracle records: 30;
- prohibited network-entitlement rows: 4;
- P19 reference classes: 4;
- normative adversarial rows: 316;
- adversarial executor-replacement meta-cases: 4;
- descriptor single-field mutation cases: 5.

The singleton inventory independently contains exactly 21 stable-census tests and exactly 21 Tier-1 row tests. Every concrete `def test_...` body shown in Tasks 1–15 is represented by a §7 singleton or parameter-family prefix. The expansion law is deterministic and implementation-independent.

Disposition: `V4_04_PLAN_TEST_INVENTORY_CLOSED=YES`; `EXPECTED_NEW_TEST_COUNT=798`.

## 3. Material findings

### V4R2-F01

- **class:** MATERIAL
- **exact v4 evidence:** §4 defines the recorder outcome law as setup/call/teardown `report.failed => FAILED`, with no runtime `ERROR` outcome. §10.1 simultaneously requires separate `failed=0` and `errors=0`, and Task 16 says only “run with recorder”; no exact plan-owned executable recorder/command is frozen in §11.
- **exact convergence requirement:** V4-04 requires the runtime report to prove the exact executed-node set, `passed == expected_count`, and failed/errors/skipped/xfailed/xpassed/deselected all zero. The review contract additionally requires the recorder to distinguish collection, execution, deselection, skip, xfail/xpass and error, with a collected-but-never-executed node failing.
- **adversarial example:** a fixture/setup exception produces a failed setup report that pytest treats as an execution error; the declared recorder collapses it into `FAILED`. A later implementer must invent a second classification/counting rule to emit `errors`, so two nominal FV1 runs need not be the same verifier.
- **consequence:** the 798-node plan set is closed, but the exact execution proof and repeatable fail-closed state accounting are not mechanically closed by v4.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

Disposition: `V4_04_EXECUTION_PROOF_CLOSED=NO`.

### V4R2-F02

- **class:** MATERIAL
- **exact v4 evidence:** §4 says `pytest_collection_modifyitems` records every collected node “before deselection”, but it does not freeze hook priority/order. The frozen historical `tests/gate0/conftest.py` already implements `pytest_collection_modifyitems`, removes `requires_signed_app` items, and explicitly calls `pytest_deselected`. The proposed recorder is passed as an in-process plugin, but no `tryfirst`/wrapper ordering or ordering-independent collection mechanism is specified.
- **exact convergence requirement:** V4-05 requires deterministic pre-change collection metadata plus exact `historical node_id -> outcome`, exact historical collection/deselection semantics, and no compensating status changes.
- **adversarial example:** if the historical conftest's collection-modification hook runs before the recorder's hook, the recorder sees the already-filtered `items` list while still receiving `pytest_deselected` callbacks. The resulting `collected_node_ids` no longer means the plan-declared pre-deselection collection set.
- **consequence:** baseline-v2 capture is hook-order-dependent at an already-existing repository hook boundary; therefore exact historical collection equivalence is not mechanically reproducible from the plan as written.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

Disposition: `V4_05_PER_NODE_BASELINE_CLOSED=NO`.

### V4R2-F03

- **class:** MATERIAL
- **exact v4 evidence:** §10.3 says to “run one stdlib AST scanner” and refers to a “closed stdlib/module allowlist”, but the allowlist is never enumerated elsewhere in the plan, no scanner source/command is frozen, and no scanner artifact is a §11 writer path. The prohibited families include “equivalent” process/traversal wrappers without a plan-owned mechanical equivalence table.
- **exact convergence requirement:** V4-06 requires an exact closed production-effect allowlist, equivalent host-traversal/process/network surfaces, transitive local wrapper resolution, and fail-closed unknown/unresolved effect-bearing edges, without installing a dependency.
- **adversarial example:** new Evidence-DAG code calls an existing local helper; that helper invokes a stdlib process facility not literally enumerated (for example a `multiprocessing` process primitive). The call graph may reach the helper, yet whether the leaf is effect-bearing depends on the later scanner author's unstated stdlib/equivalence table. A permissive scanner can therefore classify the path clean while still satisfying the prose instruction to use “a stdlib AST scanner”.
- **consequence:** the intended transitive policy is clear, but the verifier oracle itself is not frozen and the referenced closed module/effect taxonomy does not exist as plan-owned data; V4-06 is not independently mechanically closed.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

Disposition: `V4_06_TRANSITIVE_EFFECT_GRAPH_CLOSED=NO`.

### V4R2-F04

- **class:** MATERIAL
- **exact v4 evidence:** §10.4 defines FV4 solely as checking exact activity-honesty fields in the implementation receipt. §10.9 requires FV1–FV8 before independent code review, while Task 16 creates the receipt only at Step 10, after the Step-9 independent code review; only then does Step 11 repeat FV1–FV8.
- **exact convergence requirement:** Task-16 repetition must run FV1–FV8 before review, after accepted remediation, and after the receipt commit, while preserving `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED` and proving prohibited runtime actions remain NO. A receipt must not be able to make a lying runtime claim pass FV4.
- **adversarial example:** a forbidden build/sign action occurs, then the receipt states `BUILD_SIGN_EXECUTED=NO`. A checker that implements §10.4 literally sees the expected string and passes. In the pre-review run there is not yet a Task-16 receipt to inspect at all.
- **consequence:** FV4 is self-attestation rather than independent runtime-activity verification, and the first mandated Task-16 repetition is temporally undefined for FV4.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

Disposition: `FV4_RUNTIME_HONESTY_CLOSED=NO`.

### V4R2-F05

- **class:** MATERIAL
- **exact v4 evidence:** §10.5 requires only that the candidate diff “may contain only §11 writer paths”; this is a subset test. The exact §11 table independently expands to 45 unique writer paths with zero duplicates. Task 16 also runs verification both before and after the receipt is created.
- **exact convergence requirement:** FV5 in this review must prove the changed-path set equals the exact applicable writer allowlist, not merely that every changed path is allowed; Task-16 repetition must define the phase-correct exact set.
- **adversarial example:** omit one required writer path entirely while changing only a proper subset of §11. FV5 as written passes because no forbidden path appears. Conversely, a literal all-45 equality check cannot pass the pre-review phase because the Task-16 receipt does not yet exist.
- **consequence:** FV5 neither proves complete writer-set realization nor defines phase-correct equality across Task-16 repetitions.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

Disposition: `FV5_CHANGED_PATHS_CLOSED=NO`.

## 4. Other final-verification dispositions

### FV6 — protected surfaces

§10.6 carries exact immutable blob requirements for Revision-18 spec/ruling, owner record and v1/v2/v3, and additionally forbids diffs to historical `tests/gate0/conftest.py`, other historical code/tests/schemas outside §11, C² contracts and named protected surfaces. The v4 review subject itself is one documentation-only successor commit over the frozen v3 base.

Disposition: `FV6_PROTECTED_SURFACES_CLOSED=YES`.

### FV7 — shell verification

§8.10 is static-only and fail-closed over a bounded grammar; §10.7 and Task 15 specify pytest static parser tests plus `bash -n scripts/stage-b-build-app.sh`, with no build/sign execution.

Disposition: `FV7_SHELL_VERIFICATION_CLOSED=YES`.

### FV8 — plan-owned truth

§§5.1–5.3 are explicitly normative plan-owned JSON manifests; §5.10 forbids the implementation-side mirror from becoming the FV8 oracle; §10.8 requires extraction from the frozen plan and exact runtime-shape comparison.

Disposition: `FV8_PLAN_OWNED_TRUTH_CLOSED=YES`.

## 5. Task-16 repetition and current-state honesty

Task 16 is not repeatably closed because V4R2-F01, F03 and F04 leave verifier execution/runtime-honesty mechanics unfrozen or temporally undefined, and V4R2-F05 does not define an exact phase-correct changed-path equality set.

Current review state remains:

`PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

`IMPLEMENTATION_AUTHORIZED=NO`

This review executed no profile-freeze measurement, venv provisioning, dependency installation, build/sign, Generation B, live Stage B, provider/model activity or protected-media operation.

## 6. Lane verdict

`LANE_VERDICT=BLOCKED`

Material findings:

`V4R2-F01,V4R2-F02,V4R2-F03,V4R2-F04,V4R2-F05`

Nonblocking findings: `NONE`.

Architecture-decision findings: `NONE`.

All five material findings are plan-verification/remediation defects within the already-approved Revision-18 architecture. No architecture decision is requested or implied.
