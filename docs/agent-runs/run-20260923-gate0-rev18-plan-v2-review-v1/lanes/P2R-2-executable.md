# P2R-2 — Gate-0 Revision-18 Plan v2 Executability / TDD / Repository-Fit Review

Date: 2026-09-23

## Review identity

- Lane: `P2R-2`
- Role: `PLAN_V2_EXECUTABILITY_TDD_REPO_FIT`
- Review subject: `9062eb3309fd6286088731aa91dbf2fe05f639b8`
- Plan: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v2.md`
- Plan blob: `e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2`
- Failed v1 subject: `483baf4bdb055111b9ff8e6f57b1a24106314a7e`
- Failed v1 plan blob: `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`
- Binding convergence: `6628877f406dce17faf6c55bdf9069822b8a148e`
- Convergence blob: `aa1c5c52086a1841dbbca49e5a4da36990091365`
- Moderator intake: `fbf094a990a3a32657805403dfcc28f8a981a05e`
- Moderator intake blob: `f2807d309ffb3b88ccba21fba362940e630da06f`
- Branch: `review/gate0-rev18-plan-v2-r2-executable-v1`
- Review mode: strict review-only; no implementation, remediation, plan/code/test/schema edit, dependency install, build/sign, profile-freeze measurement, Generation B or live Stage B.

## Executive verdict

`LANE_VERDICT=BLOCKED`

The v2 plan is materially improved over failed v1. Its declared 16-task dependency graph is acyclic; the repaired Task-4→Task-5 and Task-7→Task-9 edges are present; Task 12 no longer consumes the Task-13 evaluator; Task 14 is the first declared wiring point for the actual Task-13 result into Task-12 S11 serialization; path ownership is mechanically unique; all Create paths inspected are absent and all Modify paths exist at the frozen subject.

It is nevertheless not executable by a fresh implementation agent without invention. The blocking defects are plan-level / repository-fit / verification-contract defects inside the already approved Revision-18 architecture. No architecture decision is required by this lane.

## Repository-fit verification

Verified at exact subject `9062eb...`:

- every Task-1..Task-16 Create target inspected is absent;
- `tests/gate0/conftest.py` exists at blob `8ffc1a82a6809250141148bfa8e1f279744d653d`;
- `scripts/stage-b-build-app.sh` exists at blob `09060add4a3ae609ae4e9b95c14c83f558346263`;
- root `.gitignore` exists at blob `048cea2463295818e7fc5df96dda382f5f4f1f6e`;
- `requirements/gate0.lock` exists at blob `d89d16fd6e68f7f516b2d43fda45e1e66b9e19ff` and pins exactly `pytest==8.3.3`;
- the current build script has the exact Task-15 starting behaviors described by the plan: discovery, entitlement re-rendering, `STAGE_B_DISCOVERY`, `STAGE_B_ENTITLEMENTS`, `STAGE_B_OUTPUT_ROOT`, build/sign, entitlement extraction and designated-requirement scratch output;
- root `.gitignore` does not yet contain `.stage-b-build/`;
- preserved v1/v2/v3 unit/integration test surfaces, `schemas/gate0/**`, `macos/stage_b/**`, and the named preserved production files exist;
- failed v1 plan remains blob `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`;
- Revision-18 spec remains blob `21e651503bff6dc2b369ad45923d16a3af8adf1c`;
- Revision-18 ruling remains blob `97c8c7e0ebddad715bf1002a44d71720965735d9`;
- separately pinned owner approval resolves to blob `3f6230e8663e4267eddf7cada1608ea5396708b2`;
- binding convergence and moderator intake resolve to their declared blobs.

Mechanical ownership parsing found 42 planned write paths and zero duplicate task owners. The declared dependency graph topologically sorts exactly as `1..16`.

## Material findings

### P2R2-F01 — existing `verifier_identity` pytest fixture is collided by the new plan contract

- **Class:** MATERIAL — REPOSITORY_FIT / TEST_FIXTURE_CONTRACT_COLLISION
- **Exact task/line:** Task 3 owns the only modification to `tests/gate0/conftest.py` (plan lines 120–139 / Task-3 file declaration); §5.9 lines 606–625 requires that conftest append `def verifier_identity() -> VerifierOwnedSigningIdentity`.
- **Repository evidence:** at the frozen subject, `tests/gate0/conftest.py` already defines `@pytest.fixture def verifier_identity()` at line 249, returning a Stage-B v3 execution-source identity mapping. The same existing file's `full_v3_evidence(..., verifier_identity, ...)` fixture consumes that contract and places it under `"verifier_identity"`.
- **Why a fresh implementation agent can diverge/fail:** following the v2 name literally redefines an existing globally visible pytest fixture with an incompatible return contract. Preserving the old fixture requires a rename, compatibility layer, alternate ownership, or fixture scoping rule that the plan does not authorize or specify. Task-3 focused GREEN can miss this because it runs only the new runtime test, while later FV2 may break historical v3 tests.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision identified.

### P2R2-F02 — test-helper closure is asserted but not actually defined

- **Class:** MATERIAL — TDD / TEST_HELPER_DEFINITION
- **Exact task/line:** §5.9 lines 606–631; Task 2 line 1091; Task 5 line 1267; Task 7 lines 1391–1401; Task 9 lines 1522–1534; Task 13 lines 1827–1832; Task 14 lines 1875–1883; Task 15 lines 1931–1947.
- **Repository/plan evidence:** mechanical plan scan found no definition for `build_minimal_command_fixture`, `exercise_command_fixture`, or `mutate_lower_hex` even though §5.9 says task-local helpers are defined before first use. The RED snippets also consume fixture/helper contracts with no definition/owner sufficient to construct them, including `anchor_mutation_fixture`, `s7_anchor`, `n4a_result_with_synthetic_application`, `synthetic_signed_image`, `normative_matrix_rows`, `executable_mapping`, `orchestrator_fixture`, `cli_parser`, `script_text`, and `repo_root`. Several §5.9 fixture-return helper types are likewise only names: `SyntheticCensusFS`, `TmpGitRepo`, `SnapshotFixture`, `RetentionFixture`, `ResultBuilder`, and `RetainedRow21Fixture`.
- **Why a fresh implementation agent can diverge/fail:** the displayed RED tests are not runnable as written until the implementer invents fixture implementations, placement, construction semantics, and in some cases types. Generic prose that a helper “may share builders” is not an executable helper definition.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision identified.

### P2R2-F03 — load-bearing interface/type closure remains incomplete

- **Class:** MATERIAL — CROSS_TASK_INTERFACE / TYPE_CLOSURE
- **Exact task/line:** §5.5 lines 321–354; §5.8 lines 493–535; Task 1 / Tasks 3 and 6.
- **Repository/plan evidence:** `Tier1EvaluationInputs` declares all nine load-bearing fields as `object` rather than exact cross-task types. Mechanical plan scan found no definitions for `EvidenceFailureCode`, `NativeCandidateClassification`, `CanonicalizationResult`, `CensusFS`, `VerifierSnapshotInputs`, or `ProducerSnapshotInputs`. `ReferenceClass` and `RetentionMode` have closed prose value sets but no exact declared enum type in the shared-contract section. Several cross-task result fields are also `object` / `tuple[object, ...]`.
- **Why a fresh implementation agent can diverge/fail:** the agent must invent constructor shapes, field compatibility and the exact object passed between snapshot, boundary, gate and serializer layers. Name existence for the minimum listed functions is therefore not sufficient to establish type compatibility.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision identified.

### P2R2-F04 — the N4a Python→shell environment is not deterministically sanitized

- **Class:** MATERIAL — BUILD_ADAPTER / ENVIRONMENT_ORIGIN_CONTROL
- **Exact task/line:** §5.6 lines 429–443; Task 8.
- **Repository/spec evidence:** the plan's exact rule begins with `dict(os.environ)`, deletes only keys whose names start with `GATE0_STAGE_B_` or `STAGE_B_`, then reintroduces three Stage-B variables. All unrelated inherited environment remains. The approved Revision-18 spec §8.1 explicitly includes environment and build/runtime-adapter configuration in the mandatory negative-inspection domain and forbids post-measurement branching on environment/build/runtime-adapter discriminators. At the frozen subject, `scripts/stage-b-build-app.sh` invokes `swift`, `mkdir`, `cp`, `dirname`, and `pwd` through ambient command resolution, so inherited environment is operational rather than inert.
- **Why a fresh implementation agent can diverge/fail:** two otherwise identical invocations can inherit different non-Stage-B variables or command-resolution state. The user-required “deterministic environment sanitization / only exact allowed keys reintroduced” property is therefore not met by the exact v2 adapter contract.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision identified by this lane.

### P2R2-F05 — N4a does not mechanically close the exact S1 renderer handoff and exact S2 role

- **Class:** MATERIAL — BUILD_ADAPTER / ORIGIN_PRESERVING_HANDOFF
- **Exact task/line:** §5.6 lines 413–428; Task 8 lines 1430 onward; Task 15 lines 1954 onward.
- **Repository/spec evidence:** approved Revision-18 §8.1 requires one production measure-and-handoff boundary to own both exact S1 and S2 handoffs, with the same immutable object proceeding onward. In v2, `measure_and_handoff_n4a(s1, s2, ...)` accepts both objects, but the only specified downstream adapter writes/passes `s2.data` to the shell. Task 15 explicitly removes shell-side entitlement rendering. The plan does not specify the production renderer consumer to which the exact S1 object is handed, nor an exact operation binding S1 to the already-supplied S2 at N4a. In addition, `FrozenArtifact.role` permits S1/S2/S3/S4, while the adapter has no explicit wrong-role rejection contract/test for the parameter merely named `s2`.
- **Why a fresh implementation agent can diverge/fail:** an implementation can hash S1 for the retained primitive without demonstrating that the renderer consumed that same S1, and can accept a wrong-role FrozenArtifact while still satisfying the named Python signature. The implementer must invent where the renderer handoff occurs and how exact S2-role identity is enforced.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; this lane does not identify a new architecture choice because the approved spec already fixes the handoff law.

### P2R2-F06 — Task-15 static tests do not prove the shell boundary they claim to freeze

- **Class:** MATERIAL — TDD / STATIC_BOUNDARY_PROOF
- **Exact task/line:** Task 15 RED tests lines 1931–1947; minimal implementation lines 1954–1964.
- **Repository/plan evidence:** the RED tests prove only that two required variable-name strings occur, several forbidden strings do not occur, and `.stage-b-build/` exists in `.gitignore`. They do not prove that either verifier-owned variable is required non-empty, that the codesign entitlement argument actually consumes the frozen-S2 path, that build/copy output is exactly the sealed destination, that the transient signing identity is the one used, or that the required strings are executable rather than comments/dead assignments. `bash -n` proves syntax only.
- **Why a fresh implementation agent can diverge/fail:** multiple shell implementations can satisfy the exact GREEN tests while retaining a fallback path or failing to consume one of the verifier-owned values in the required operation. This is a load-bearing build-boundary contract, not a cosmetic test gap.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision identified.

### P2R2-F07 — FV1 and FV2 do not prove their stated test-suite semantics

- **Class:** MATERIAL — TASK16_VERIFICATION / TEST_RESULT_CLOSURE
- **Exact task/line:** Task 16 FV1 lines 2008–2030; FV2 lines 2031–2033; expected semantics after the block.
- **Repository evidence:** FV1 is a plain `pytest ... -q` invocation, yet the plan says it proves “zero skipped tests in the new synthetic suite.” At the frozen subject there is no `pytest.ini`, `pyproject.toml`, `setup.cfg`, or `tox.ini` that converts skips into failure. Pytest exit success therefore does not prove zero skips. FV2 is a plain `pytest tests/gate0 -q`; it does not compare count/collection/result against the pre-change baseline recorded under §3. The existing single `tests/gate0/conftest.py` contains collection/deselection behavior, and Task 3 modifies that global file.
- **Why a fresh implementation agent can diverge/fail:** FV1 can exit zero with skipped new cases; FV2 can exit zero after altered collection/deselection and still not prove “no regression relative to the pre-change recorded baseline.”
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision identified.

### P2R2-F08 — FV3 is not a closed forbidden-side-effect proof

- **Class:** MATERIAL — TASK16_VERIFICATION / SIDE_EFFECT_SCAN
- **Exact task/line:** Task 16 FV3 lines 2034–2099.
- **Repository/plan evidence:** the AST visitor recognizes only calls whose function is an attribute on a name literally equal to `subprocess`. It does not recognize equivalent process-launch spellings such as imported aliases/direct imports or other process/network APIs. The literal scan covers only a small fixed set of strings. The shell scan checks several old behavior substrings but does not establish a complete no-live-build/no-live-sign/no-network execution surface.
- **Why a fresh implementation agent can diverge/fail:** a semantically equivalent forbidden side-effect call can be introduced using a syntax the verifier does not recognize while FV3 still prints `STATIC_SIDE_EFFECT_SCAN=PASS`. Therefore the exact command block does not prove the broader property it labels as verified.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision identified.

### P2R2-F09 — FV8 verifies only a subset of interfaces and only parameter names

- **Class:** MATERIAL — TASK16_VERIFICATION / INTERFACE_SIGNATURE_PROOF
- **Exact task/line:** Task 16 FV8 lines 2219–2255.
- **Repository/plan evidence:** the `expected` mapping checks parameter-name lists for the M1R classifier, S7 create/verify, two N4a functions, S8 extractor, P19, P20 and three Tier-1 evaluators. It omits load-bearing interfaces/types explicitly required elsewhere in the plan/review, including Git-plumbing callables, `FrozenSnapshotSet`, `render_s2_from_s1`, `SealResult`, `S8Capture`, `ResultArtifacts`, `PackageResult`, `serialize_s11`, `build_result_artifacts`, and `create_s13_package`. It also does not verify parameter annotations, return annotations, dataclass field shapes, enum closure, or error representation.
- **Why a fresh implementation agent can diverge/fail:** incompatible cross-task types/returns can pass FV8 as long as a checked function retains the expected parameter names. This is especially material because F03 shows that several types are already underdefined at plan level.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision identified.

## Confirmed closures / non-findings

- Exact review subject and plan blob: verified.
- Failed-v1 blob preservation: verified.
- Moderator convergence and intake blobs: verified.
- Create/Modify repository paths: valid as paths.
- Path writer ownership: unique; no duplicate writer path found.
- Declared 16-task graph: acyclic.
- Task 4 precedes Task 5: yes.
- Task 7 precedes Task 9: yes.
- Task 12 does not depend on Task 13: yes.
- Task 13 depends on Task 12: yes.
- Task 14 is the declared first actual Task-13→Task-12 S11 wiring point: yes.
- Task 15 has the declared/transitive producers it names: yes.
- Test environment precondition: closed as a policy precondition — already-present `GATE0_PY`, exact pytest 8.3.3, no venv/install/download, pre-change Gate-0 baseline before edits, fail-closed stop token, and no A2R-evidence upgrade.
- Literal `TODO` / `TBD` / `FIXME` / `XXX` scan of the exact plan: zero hits.
- Ellipses found in the plan are Python tuple variadics or deliberate falsifier notation, not load-bearing signature placeholders.
- Task 16 does require the complete verification block before review, after accepted review remediation, and after the receipt commit.
- FV5 changed-path set includes all planned implementation/test/receipt paths and no historical v1 plan path.
- FV6 pins the Revision-18 spec/ruling, owner approval record, failed v1 plan and v2 plan blob and diffs the named protected production/schema surfaces.
- Task 15 is static-only by plan text; no review action executed the script, Swift, codesign, profile-freeze measurement, Generation B or live Stage B.

## Status matrix

- `BASE_VERIFIED=YES`
- `REPOSITORY_PATHS_VALID=YES`
- `FILE_OWNERSHIP_CLOSED=YES`
- `TASK_GRAPH_ACYCLIC=YES`
- `ROLLING_FRONTIER_SAFE=NO`
- `INTERFACES_DEFINED=NO`
- `TEST_HELPERS_DEFINED=NO`
- `TASKS_1_15_TDD_CLOSED=NO`
- `TEST_ENV_PRECONDITION_CLOSED=YES`
- `BUILD_ADAPTER_CLOSED=NO`
- `TASK15_STATIC_BOUNDARY_CLOSED=NO`
- `TASK16_FV1_FV8_CLOSED=NO`
- `PLACEHOLDER_SCAN_CLEAN=NO`
- `FAILED_V1_UNCHANGED=YES`
- `ARCHITECTURE_DECISION_FINDINGS=NONE`
- `PLAN_MUTATED=NO`
- `IMPLEMENTATION_EXECUTED=NO`

`PLACEHOLDER_SCAN_CLEAN=NO` is due to unresolved/undefined load-bearing enum/type/helper contracts in F02/F03, not literal TODO/TBD/FIXME/XXX markers.

`ROLLING_FRONTIER_SAFE=NO` is conservative: the numerical dependency graph is acyclic, but Task 3 is the sole writer of the repository-wide conftest and is instructed to introduce a fixture name that already has an incompatible historical contract, while also predeclaring future-task fixture factories whose concrete helper/type contracts are not closed. A fresh rolling-frontier executor therefore cannot safely integrate Task 3 as written without an extra compatibility/invention decision.

## Strict handoff

`LANE=P2R-2`

`ROLE=PLAN_V2_EXECUTABILITY_TDD_REPO_FIT`

`PLAN_REVIEW_SUBJECT_SHA=9062eb3309fd6286088731aa91dbf2fe05f639b8`

`PLAN_BLOB=e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2`

`BRANCH=review/gate0-rev18-plan-v2-r2-executable-v1`

`BASE_VERIFIED=YES`

`LANE_VERDICT=BLOCKED`

`MATERIAL_FINDINGS=P2R2-F01,P2R2-F02,P2R2-F03,P2R2-F04,P2R2-F05,P2R2-F06,P2R2-F07,P2R2-F08,P2R2-F09`

`NONBLOCKING_FINDINGS=NONE`

`ARCHITECTURE_DECISION_FINDINGS=NONE`

`REPOSITORY_PATHS_VALID=YES`

`FILE_OWNERSHIP_CLOSED=YES`

`TASK_GRAPH_ACYCLIC=YES`

`ROLLING_FRONTIER_SAFE=NO`

`INTERFACES_DEFINED=NO`

`TEST_HELPERS_DEFINED=NO`

`TASKS_1_15_TDD_CLOSED=NO`

`TEST_ENV_PRECONDITION_CLOSED=YES`

`BUILD_ADAPTER_CLOSED=NO`

`TASK15_STATIC_BOUNDARY_CLOSED=NO`

`TASK16_FV1_FV8_CLOSED=NO`

`PLACEHOLDER_SCAN_CLEAN=NO`

`FAILED_V1_UNCHANGED=YES`

`MEMO_PATH=docs/agent-runs/run-20260923-gate0-rev18-plan-v2-review-v1/lanes/P2R-2-executable.md`

`PLAN_MUTATED=NO`

`IMPLEMENTATION_EXECUTED=NO`
