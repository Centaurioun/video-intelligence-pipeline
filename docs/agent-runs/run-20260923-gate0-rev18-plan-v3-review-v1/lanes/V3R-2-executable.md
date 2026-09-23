# V3R-2 — Gate-0 Revision-18 Implementation-Plan v3 Executability / Types / TDD / Verification Review

## Review identity

LANE: V3R-2  
ROLE: PLAN_V3_EXECUTABILITY_TYPES_TDD_VERIFICATION  
Review subject: 753a98f59e9f1e7ca3f3772de1b6b6dee80e410b  
Plan path: docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v3.md  
Plan blob: aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6  
Binding v2 convergence: 7737e5ea00b587edfe6bb8d46f00cf72a182e334 / f95b61637c80cb6048016ac35285e83417355a05  
Moderator v3 intake: 6c47cf928c6f6939d897bbfd242d5f00a55cfc6e / b0c45050e4cbe9f1a0485478ef74fa0cab14559f

Review-only. No implementation, remediation, dependency provisioning, build/sign, profile-freeze measurement, Generation B, live Stage B, provider/model activity, protected-media access, runtime-policy approval, or Gate promotion was performed.

## Terminal review verdict

LANE_VERDICT = BLOCKED.

The plan closes V3-04 at the repository-fit level and its declared task graph is acyclic with zero duplicate writer paths. It does not, however, close V3-05, V3-06, V3-11, V3-12, V3-13, V3-14 or V3-15 mechanically. These are plan-executability / verification-closure defects inside the already approved Revision-18 architecture. I found no requirement to reopen Option-A, A2R, M1R or C² and no architecture-decision finding.

Material findings: V3R2-F01, V3R2-F02, V3R2-F03, V3R2-F04, V3R2-F05, V3R2-F06, V3R2-F07.

## A. Frozen-base and repository-fit verification

The exact branch base was independently resolved to 753a98f59e9f1e7ca3f3772de1b6b6dee80e410b.

Predecessor preservation at the exact subject:
- v1 plan blob = 18ba38319aa67ed0995cb2cc3f8d04937f188dcc.
- v2 plan blob = e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2.
- v3 plan blob = aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6.
- author memo blob = 6b5d7c70c3200dc9800a6c425e3f224005abaae7.

The v2 review subject 9062eb3309fd6286088731aa91dbf2fe05f639b8 is an ancestor of the v3 subject; the v3 lineage adds only the v3 plan and its author-verification memo across that comparison.

Repository path fit:
- all 43 paths described by the plan as new Create paths are absent at the frozen subject;
- both intended Modify paths, scripts/stage-b-build-app.sh and .gitignore, exist;
- tests/gate0/conftest.py exists at blob 8ffc1a82a6809250141148bfa8e1f279744d653d and still defines the historical verifier_identity fixture;
- tests/gate0/conftest.py is not in the §11 write set;
- an exact-subject scan of all 74 existing tests/gate0/**/*.py files found zero occurrences of the evidence_dag_ prefix.

Conclusion: V3-04_FIXTURE_COLLISION_CLOSED = YES.

## B. V3-05 helper / fixture closure

The following predecessor examples are adequately shaped in §7: chain_fs / cycle_fs / competing_hop_cycle_fs; make_thin_arm64; evidence_dag_tmp_git_repo; evidence_dag_frozen_s1 / evidence_dag_frozen_s2 / evidence_dag_snapshot; evidence_dag_s7_anchor; anchor_mutation_fixture; evidence_dag_build_context / evidence_dag_n4a_result / evidence_dag_synthetic_n4a_result / evidence_dag_signed_image; evidence_dag_retention; evidence_dag_result_builder; evidence_dag_retained_row21; evidence_dag_cli_parser; evidence_dag_script_text; evidence_dag_repo_root. Their signatures and minimum construction intent are substantially stated.

Closure is nevertheless incomplete:
- Task 5 RED consumes an unprefixed pytest fixture named authority. §6 requires all new Evidence-DAG fixtures to begin evidence_dag_, and §7 defines no authority fixture at all.
- Task 11 RED calls build_reference_case(reference_class), but the plan gives no owning file, signature, return type or minimum construction semantics for that helper.
- Task 13 RED consumes NORMATIVE_ADVERSARIAL_ROWS and calls descriptor_for(...) and execute_descriptor(...); the plan gives no exact helper signatures/return contracts for the latter two and no typed construction contract for the normative-row collection.
- P2_INVALID_CASES is described as a list of cases but has no exact case type/owner/construction contract.
- §7.2 says the Mach-O helper trio is “owned by test_evidence_macho.py”, while Task 1 simultaneously says evidence_dag_fixtures.py is to contain every §7 helper/fixture. That leaves an implementation-location choice.
- mutate_lower_hex has a signature and semantics but no explicit owning file.
- evidence_dag_orchestrator has a fixture signature, but its return type EvidenceDagOrchestrator is itself undefined (see F02).

A fresh executor therefore has to invent test-support ownership or shape before multiple GREEN states are attainable.

Conclusion: V3_05_HELPER_CLOSURE = NO.

## C. V3-06 production type closure

Most of the types specifically called out by the review are now exact: EvidenceFailureCode, NativeCandidateClassification, CanonicalizationResult, CanonicalizationFailureReason, EntryKind, CensusNamespaceRow, NativeManifestRow, CensusFS, StableCensusResult, VerifierSnapshotInputs, ProducerSnapshotInputs, ReferenceClass, RetentionMode, Tier-1 input/result types, Git/S7 types, opaque N4a handle types, S8/result/package types.

Load-bearing holes remain:
- ParsedLoadCommand.disposition is annotated as LoadCommandDisposition, but LoadCommandDisposition is never defined in the v3 plan. The frozen Revision-18 spec also contains no symbol by that name.
- derive_generation_identity is a Task-5 production callable used by RED tests without an exact production signature/return contract.
- project_signed_image is a Task-9 production callable used by RED tests without a production signature or a defined projection-result type.
- EvidenceDagOrchestrator is used as a fixture return type but is not defined as a production type.
- TIER1_ROW_DEFINITIONS is load-bearing Task-13 production structure but no exact row-definition type is supplied.
- evaluate_row21_retained_reverification is specified as taking RetainedRow21Fixture, while RetainedRow21Fixture is defined in §7 as test-support data. This leaves production/test type ownership unresolved.
- ExpectedInterface / ExpectedEnum / ExpectedDataclass are said to be frozen records, but their exact fields/types are not defined.

These are undefined production/test boundary shapes rather than harmless prose uses of “object”.

Conclusion: V3_06_TYPE_CLOSURE = NO.

## D. Task graph / writer ownership

Mechanical §11 writer-table reconstruction:
- 16 task rows;
- duplicate writer paths = 0.

Mechanical §13 dependency reconstruction:
- all declared dependencies point to an earlier task;
- explicit topological order 1..16 is valid;
- no declared cycle exists.

The missing helper/type contracts above block deterministic execution, but they do not create a demonstrated backward dependency in the declared production DAG. With the stated predecessor barriers and disjoint write paths, the rolling-frontier ownership topology itself is safe.

Conclusion:
- TASK_GRAPH_ACYCLIC = YES.
- ROLLING_FRONTIER_SAFE = YES.
- DUPLICATE_WRITER_PATHS = 0.

## E. Tasks 1–15 TDD regression

All Tasks 1–15 contain a RED command, an expected RED condition, a minimal-implementation paragraph, GREEN command/result, git add and git commit command. The import-failure RED reasons are temporally plausible because the corresponding production modules do not exist at the frozen subject.

The TDD chain is not closed because multiple GREEN states require invention:
- Task 5: undefined authority fixture / P2 case shape / derive_generation_identity contract.
- Task 9: undefined project_signed_image interface/result.
- Task 11: undefined build_reference_case helper.
- Task 13: undefined descriptor_for / execute_descriptor / normative-row construction contract and underdefined Tier-1 row-definition shape.
- Task 14: undefined EvidenceDagOrchestrator type.
- Task 15: structural proof contract remains underdefined as described in F03.

Conclusion: TASKS_1_15_TDD_CLOSED = NO.

## F. Targeted final-verification review

### V3-11 — Task-15 shell static proof

The frozen shell demonstrates why a structural proof is necessary: it currently routes through BUILD_ROOT, IDENTITY, DISCOVERY, ENTITLEMENTS, APP, BIN_PATH and PRODUCT aliases, runs discovery and entitlement rendering, and performs N5-like codesign extraction.

The v3 parser type exposes required_nonempty_variables, argv_tokens and referenced_variables and says it tokenizes simple governed commands. It does not define an assignment/alias/data-flow representation or an exact governed grammar that ties an alias-derived copy destination/product path back to GATE0_STAGE_B_SEALED_DESTINATION. The concrete RED snippet proves the codesign argument binding, but the “sealed destination actually receives build/copy output / no alternate output” assertions are left as prose-only additional nodes. A fresh executor can choose either direct use or aliases and can choose how much data-flow the parser understands.

Conclusion: V3_11_SHELL_STATIC_PROOF = NO.

### V3-12 — FV1 exact collection / zero-skip proof

EXPECTED_NEW_TEST_NODE_IDS is created by the future Task-1 implementer; the frozen v3 plan does not itself enumerate the exact node-id set. The same implementation that writes tests can therefore also write the expected inventory.

Additionally, the stated FV1 run check requires exit 0 plus failed/skipped/xfailed/xpassed == 0 but does not require deselected == 0 and does not require passed == len(EXPECTED_NEW_TEST_NODE_IDS). Exact collect-only equality therefore does not prove every collected expected node actually ran.

Conclusion: V3_12_FV1_CLOSED = NO.

### V3-13 — FV2 historical baseline equivalence

§4 freezes collected node ids plus aggregate counts only. It does not freeze a node-id -> outcome map.

FV2 later compares the historical node-id set and aggregate skipped/deselected/xfailed/xpassed counts. Two historical nodes can exchange PASS/SKIP or PASS/XFAIL semantics while preserving the exact historical node set and all aggregate counts. That satisfies the proposed comparison while violating the required per-historical-node semantics.

Conclusion: V3_13_FV2_CLOSED = NO.

### V3-14 — FV3 side-effect / call-site allowlist

The prose says “host-wide traversal APIs” are rejected, but Task 16 concretely names only os.walk, Path.glob and Path.rglob. It does not close equivalent traversal surfaces such as os.scandir, os.listdir, os.fwalk, pathlib.Path.iterdir or glob.glob/iglob.

The scanner is also scoped to the new Evidence-DAG modules and stage-b-evidence-dag.py. No transitive local-call closure is specified. Exact repository evidence shows existing repository code can wrap process execution outside that scan surface; for example src/gate0/stages/preflight.py contains subprocess.run. A new scanned module could call an imported local wrapper unless the scanner models that transitive effect. The plan does not specify such modeling.

Conclusion: V3_14_FV3_CLOSED = NO.

### V3-15 — FV8 complete interface shape

FV8 says the expected manifest covers every load-bearing API/type in §5, but several load-bearing production surfaces used by later tasks are not in §5 with exact shapes: derive_generation_identity, project_signed_image and its result, EvidenceDagOrchestrator, Tier-1 row-definition structure, and the Task-13 descriptor dispatch surfaces. Security-sensitive private leaves are likewise not uniformly specified through the manifest contract.

Therefore an exact comparison against the manifest can be internally exact while still omitting load-bearing interfaces.

Conclusion: V3_15_FV8_CLOSED = NO.

## G. Task-16 repetition and restricted-runtime boundary

The repetition schedule itself is explicit:
1. FV1–FV8 before independent code review;
2. FV1–FV8 after every accepted review remediation;
3. FV1–FV8 after the receipt commit.

The final-verification commands are static/test commands; Task 15 uses bash -n rather than shell execution. Historical signed-app integration nodes are explicitly deselected unless the separate --run-signed-app flag is supplied. The full Gate-0 suite can exercise synthetic/local subprocess tests (for example a synthetic FFmpeg fixture when tools are present), but the plan's Task-16 commands do not themselves request build/sign, live signed-app execution, provider/model activity, protected media or dependency installation.

The repetition scheduling requirement is therefore closed even though FV1/FV2/FV3/FV8 are not sound enough for acceptance.

Conclusion: TASK16_REPEATABILITY_CLOSED = YES.

## Findings

### V3R2-F01
Class: MATERIAL — HELPER_FIXTURE_CLOSURE  
Exact v3 surface: §6, §7, Tasks 1, 5, 11, 13, 14  
Repository/plan evidence: historical verifier_identity remains in tests/gate0/conftest.py; no pre-existing evidence_dag_ prefix exists; v3 nevertheless uses undefined authority, build_reference_case, descriptor_for and execute_descriptor surfaces and conflicting helper ownership wording.  
Why a fresh executor can diverge: it must invent helper location, fixture naming, case types or construction semantics to reach GREEN.  
Repair authority: plan-level closure within already approved Revision-18 authority; no architecture decision required.

### V3R2-F02
Class: MATERIAL — PRODUCTION_TYPE_INTERFACE_CLOSURE  
Exact v3 surface: §5.4, §5.9, §7.8, §8.8, Tasks 5, 9, 13, 14  
Repository/plan evidence: LoadCommandDisposition is referenced but undefined; it is also absent from the frozen Revision-18 spec. derive_generation_identity, project_signed_image, EvidenceDagOrchestrator and the Tier-1 row-definition shape lack exact production contracts; row-21 production signature is tied to a test-support fixture type.  
Why a fresh executor can diverge: incompatible enums, function returns and production/test boundary types can all satisfy the prose differently.  
Repair authority: plan-level closure within approved Revision-18; no architecture decision required.

### V3R2-F03
Class: MATERIAL — SHELL_STATIC_PROOF  
Exact v3 surface: §8.10, Task 15, V3-11  
Repository/plan evidence: current script blob 09060add4a3ae609ae4e9b95c14c83f558346263 uses alias/data-flow variables; proposed ShellContract has no assignment/data-flow model and the concrete RED snippet only directly proves codesign argument bindings.  
Why a fresh executor can diverge: parser strength and alias handling can vary while satisfying the stated data classes and prose.  
Repair authority: plan-level verification closure within approved Revision-18; no architecture decision required.

### V3R2-F04
Class: MATERIAL — FV1_EXACT_EXECUTION_PROOF  
Exact v3 surface: §10.1 and Task 16 FV1, V3-12  
Repository/plan evidence: the frozen plan delegates EXPECTED_NEW_TEST_NODE_IDS creation to Task 1 instead of pinning the exact set; run acceptance omits deselected==0 and passed==expected-count.  
Why a fresh executor can diverge: test inventory and expected inventory can co-vary, and collected-but-deselected nodes can escape the claimed “all expected ran” proof.  
Repair authority: plan-level verification closure within approved Revision-18; no architecture decision required.

### V3R2-F05
Class: MATERIAL — FV2_BASELINE_EQUIVALENCE  
Exact v3 surface: §4, §10.2 and Task 16 FV2, V3-13  
Repository/plan evidence: baseline JSON stores node ids plus only aggregate outcome counts.  
Why a fresh executor can diverge: per-node historical outcome drift can be hidden by compensating swaps with unchanged totals.  
Repair authority: plan-level verification closure within approved Revision-18; no architecture decision required.

### V3R2-F06
Class: MATERIAL — FV3_SIDE_EFFECT_ALLOWLIST  
Exact v3 surface: §10.3 and Task 16 FV3, V3-14  
Repository/plan evidence: concrete traversal rejection names only os.walk / Path.glob / Path.rglob; equivalent traversal APIs are unspecified, and no transitive local-wrapper effect analysis is defined. Existing src/gate0/stages/preflight.py contains subprocess.run outside the scan target set.  
Why a fresh executor can diverge: equivalent host traversal or an imported repository wrapper can create the same forbidden side effect without matching the stated scanner rules.  
Repair authority: plan-level static-verification closure within approved Revision-18; no architecture decision required.

### V3R2-F07
Class: MATERIAL — FV8_INTERFACE_MANIFEST_COMPLETENESS  
Exact v3 surface: §5.9, §10.8 and Task 16 FV8, V3-15  
Repository/plan evidence: manifest coverage is defined primarily by §5 while later load-bearing callables/types lack exact §5 entries, including derive_generation_identity, project_signed_image/result, EvidenceDagOrchestrator and Tier-1/descriptor dispatch structures.  
Why a fresh executor can diverge: the expected manifest may be internally self-consistent yet omit interfaces that downstream tasks actually consume.  
Repair authority: plan-level interface-verification closure within approved Revision-18; no architecture decision required.

## Closure matrix

BASE_VERIFIED = YES  
LANE_VERDICT = BLOCKED  
MATERIAL_FINDINGS = V3R2-F01,V3R2-F02,V3R2-F03,V3R2-F04,V3R2-F05,V3R2-F06,V3R2-F07  
NONBLOCKING_FINDINGS = NONE  
ARCHITECTURE_DECISION_FINDINGS = NONE  
V3_04_FIXTURE_COLLISION_CLOSED = YES  
V3_05_HELPER_CLOSURE = NO  
V3_06_TYPE_CLOSURE = NO  
TASK_GRAPH_ACYCLIC = YES  
ROLLING_FRONTIER_SAFE = YES  
DUPLICATE_WRITER_PATHS = 0  
TASKS_1_15_TDD_CLOSED = NO  
V3_11_SHELL_STATIC_PROOF = NO  
V3_12_FV1_CLOSED = NO  
V3_13_FV2_CLOSED = NO  
V3_14_FV3_CLOSED = NO  
V3_15_FV8_CLOSED = NO  
TASK16_REPEATABILITY_CLOSED = YES  
V1_V2_UNCHANGED = YES  
PLAN_MUTATED = NO  
IMPLEMENTATION_EXECUTED = NO
