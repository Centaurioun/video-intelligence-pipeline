# PR18-2 — Gate-0 Revision-18 Implementation-Plan Executability / TDD / Repository-Fit Review

Date: 2026-09-23  
Lane: `PR18-2`  
Role: `PLAN_EXECUTABILITY_TDD_REPO_FIT`  
Review mode: independent, review-only

## Frozen review identity

- Repository: `Centaurioun/video-intelligence-pipeline`
- Review subject: `483baf4bdb055111b9ff8e6f57b1a24106314a7e`
- Plan: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan.md`
- Plan blob observed at the review subject: `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`
- Approved Revision-18 spec subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- Approved spec blob observed at that subject: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- Moderator intake: `64c0b1155bbfd7ae93fd094dfc1fad25d808e673`
- Moderator intake blob observed: `3b0ba0c7cadb6af62743463f2261fe3af097b924`
- Review branch: `review/gate0-rev18-plan-r2-executable-v1`
- Branch-base verification before this memo: compare against the subject was `identical`, ahead 0 / behind 0, merge base exactly the subject SHA.

No implementation, plan remediation, code/test/schema edit, dependency installation, build/sign, profile-freeze measurement, Generation B, or live Stage B was performed.

## Executive disposition

`LANE_VERDICT = BLOCKED`

The frozen plan fits the repository at the path level and has exclusive file ownership, a valid no-install test-environment precondition, and a correctly immutable spec-count check. It is **not yet executable by a fresh implementation agent without invention**, because the semantic dependency graph contains missing producer edges and a Task-12/Task-13 cycle, several load-bearing interfaces/test helpers are undefined, task-local RED/GREEN commands are not closed, the N4a-to-shell handoff is not concretely specified, and Task 16 leaves mandatory final checks without exact commands.

No finding below requires changing the frozen Revision-18 architecture/specification on the evidence observed here. They are implementation-plan closure defects.

## Target A — current repository fit

### Verified

Every path marked `Create` for the new Evidence-DAG runtime, tests, CLI, and implementation receipt was absent at the frozen subject. No unexpected pre-existing create target was found.

All paths marked `Modify` exist:

- `tests/gate0/conftest.py` — blob `8ffc1a82a6809250141148bfa8e1f279744d653d`
- `scripts/stage-b-build-app.sh` — blob `09060add4a3ae609ae4e9b95c14c83f558346263`
- `.gitignore` — blob `048cea2463295818e7fc5df96dda382f5f4f1f6e`

The historical/current surfaces explicitly preserved by the plan exist, including:

- `src/gate0/feasibility/macos_stage_b_contract.py`
- `src/gate0/feasibility/macos_stage_b_v3_schema.py`
- `src/gate0/feasibility/macos_stage_b_v3_predicates.py`
- `src/gate0/feasibility/macos_stage_b_verdict.py`
- `src/gate0/feasibility/macos_stage_b_worker.py`
- `scripts/stage-b-signed-controller.py`
- `macos/stage_b/Package.swift`
- existing `schemas/gate0/**`
- historical frozen plan `docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`, observed blob `827ad4e19f56812562dc93376a36f33204800a8d`

`requirements/gate0.lock` is blob `d89d16fd6e68f7f516b2d43fda45e1e66b9e19ff` and contains exactly the required pytest pin `pytest==8.3.3`.

Current `scripts/stage-b-build-app.sh` matches the plan's stated modification point: lines 7–12 derive mutable discovery/entitlement paths and invoke `stage-b-discover-host.py` and `stage-b-render-entitlements.py` inline; line 9 fixes the app under `$BUILD_ROOT`; line 19 signs with the derived `$ENTITLEMENTS`.

Disposition: `REPOSITORY_PATHS_VALID = YES`.

## Target B — file ownership

Mechanical task ownership is exclusive:

| Task | Owned write paths |
|---|---|
| 1 | constants module + constants test |
| 2 | Mach-O module + Mach-O test |
| 3 | runtime module + runtime test + `tests/gate0/conftest.py` |
| 4 | authority module + authority test |
| 5 | Git module + Git test |
| 6 | snapshot module + snapshot test |
| 7 | anchor module + anchor test |
| 8 | boundary module + boundary test |
| 9 | projection/seal modules + their tests |
| 10 | S8 module + S8 test |
| 11 | references/retention modules + their tests |
| 12 | results/package modules + their tests |
| 13 | gate module + gate/adversarial tests |
| 14 | orchestrator + CLI + their tests |
| 15 | `scripts/stage-b-build-app.sh` + build-boundary test + conditional `.gitignore` |
| 16 | exact implementation receipt path |

`tests/gate0/conftest.py` has one explicit owner (Task 3). `scripts/stage-b-build-app.sh` has one explicit owner (Task 15). The final receipt path is exact: `docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md`.

Disposition: `FILE_OWNERSHIP_CLOSED = YES`.

## Target C — reconstructed dependency graph

The plan declares:

```text
1 -> 2,4,5
1+2 -> 3
3+4+5 -> 6
5+6 -> 7
1+6 -> 8
2+5+8 -> 9
6+9 -> 10
4+5+9 -> 11
7+10+11 -> 12
1..12 -> 13
7..13 -> 14,15
14+15 -> 16
```

That declared graph is syntactically acyclic, but it is not the actual dependency graph implied by the task bodies. Findings F02–F04 add load-bearing dependencies omitted from the map; F04 creates a cycle.

Disposition:

- `TASK_GRAPH_ACYCLIC = NO`
- `ROLLING_FRONTIER_SAFE = NO`

## Material findings

### PR18-2-F01 — undefined RED-test helper

**Class:** `TEST_HELPER_CLOSURE_BLOCKER`

**Exact plan location:** Task 2, lines 255–266; specifically line 259 calls `make_thin_arm64(ncmds=0, commands=b"")`. Task 2 line 297 explicitly defines where/how `build_minimal_command_fixture` and `exercise_command_fixture` are to be created, but gives no corresponding definition or ownership for `make_thin_arm64`.

**Repository evidence:** `tests/gate0/unit/test_evidence_macho.py` is correctly absent at the frozen subject, so no pre-existing helper can be inherited from that file. A repository code search also returned no existing `make_thin_arm64` definition. Mechanical scan of the 895-line frozen plan found the call at line 259 and no helper-definition instruction for it.

**Why a fresh implementation agent could fail/diverge:** after the production module exists, the stated RED example can fail with an undefined helper rather than for the intended parser behavior. The agent must invent a binary fixture constructor and its byte law, which is exactly the kind of hidden test contract Target E forbids.

**Repair-authority assessment:** `PLAN_REPAIR_ONLY`; no Revision-18 architecture/spec decision is indicated.

---

### PR18-2-F02 — Task 4 consumes Task 5 Git primitives while both are declared parallel

**Class:** `UNDECLARED_DEPENDENCY_BLOCKER`

**Exact plan location:** Task 4 lines 411–417 versus Task 5 lines 433–447; dependency map lines 821–824.

**Repository/plan evidence:**

- Task 4 line 413 requires reuse detection against **committed prior S10 manifests**.
- Task 4 line 417 requires resolving exact `base_controller_commit:repository_path` bytes and strict ancestry.
- Task 5 line 434 says it is the **only** Evidence-DAG module permitted to shell out to Git.
- Task 5 line 435 is the producer of exact `commit:path` reads and strict ancestry.
- The rolling map nevertheless places Tasks 4 and 5 on the same initial frontier after Task 1.

**Why a fresh implementation agent could fail/diverge:** Task 4 cannot satisfy its stated authority/reuse checks at its scheduled frontier without either consuming an uncommitted Task-5 interface, violating the plan's sole-Git-module rule, or inventing a new repository adapter that the plan never defines.

**Repair-authority assessment:** `PLAN_REPAIR_ONLY`; the frozen authority model need not change.

---

### PR18-2-F03 — Task 9 requires S7 but does not depend on its producer

**Class:** `UNDECLARED_DEPENDENCY_BLOCKER`

**Exact plan location:** Task 7 lines 489–499; Task 9 lines 547–569; dependency map lines 838–839.

**Repository/spec evidence:**

- Task 7 produces the S7 anchor.
- Task 9 line 569 requires `parent(B)=S7` and defines B's tree as S7 plus exact projection paths.
- Task 9's declared interface consumes only Tasks 2, 5, and 8.
- The dependency map likewise schedules Task 9 from Tasks 2+5+8, omitting Task 7.
- Approved Revision-18 spec line 466 independently fixes P5a as `parent(B)=S7`; this is not optional implementation detail.

**Why a fresh implementation agent could fail/diverge:** a rolling scheduler may legally dispatch Task 9 while Task 7 is unfinished, leaving no committed S7 identity/tree to parent and verify B. The implementation agent must either stall outside the declared graph or consume a later/uncommitted artifact.

**Repair-authority assessment:** `PLAN_REPAIR_ONLY`; the required S7→S9 relation is already frozen by the spec.

---

### PR18-2-F04 — Task 12 consumes Tier-1 gate state from Task 13, while Task 13 depends on Task 12

**Class:** `TASK_GRAPH_CYCLE_BLOCKER`

**Exact plan location:** Task 12 lines 644–653; Task 13 lines 667–689; dependency map lines 847–851.

**Repository/spec evidence:**

- Task 12 line 653 requires S11 to record the **Tier-1 gate state**.
- Task 13 lines 675–676 are the first task interfaces that produce the Tier-1 evaluators.
- The dependency map requires Task 12 before Task 13 (`Tasks 1–12 -> Task 13`).
- Approved spec lines 2239–2242 state that the Tier-1 gate is evaluated by the verifier and its result is recorded as `tier1_gate_state` in S11.

**Why a fresh implementation agent could fail/diverge:** the task decomposition requires Task 12 to serialize a value whose evaluator does not exist until Task 13, while Task 13 is forbidden to start until Task 12 is complete. Without an explicitly staged/provisional S11 contract, this is a real producer/consumer cycle rather than a safe rolling frontier.

**Repair-authority assessment:** `PLAN_REPAIR_ONLY` on current evidence; the frozen spec already states both requirements, so the implementation plan must stage their realization without changing them.

---

### PR18-2-F05 — downstream Tier-1 wiring lacks exact P19/P20/S7/result-type interfaces

**Class:** `INTERFACE_COMPLETENESS_BLOCKER`

**Exact plan location:** Task 7 lines 489–491; Task 11 lines 612–630; Task 13 lines 674–689.

**Repository/spec evidence:**

- Task 7 names `create_s7_anchor(...)` and `verify_anchor_bytes(...)` but leaves their arguments/returns unspecified.
- Task 11's entire interface declaration is only “Four P19 reference classes/arms only” and “Two P20 modes only”; it names no callable/type/signature.
- Task 13 requires `evaluate_tier1_preentry(...) -> Tier1GateResult`, `evaluate_tier1_generation(...) -> Tier1GateResult`, and says every gate row references a **named callable** and expected result.
- The plan never declares `Tier1GateResult`'s structure.
- Approved spec Tier-1 rows 15 and 16 are P19 and P20 respectively, so these are mandatory gate call sites, not optional internals.

**Why a fresh implementation agent could fail/diverge:** Task 13 has no exact P19/P20 functions to import or call and no result schema to compose. Parallel agents can make incompatible choices for parameter objects, return types, failure signaling, and reference/retention result representation while each appears locally compliant.

**Repair-authority assessment:** `PLAN_REPAIR_ONLY`; no new predicate, retention mode, or reference class is needed.

---

### PR18-2-F06 — N4a-to-build-script handoff is not an executable interface

**Class:** `BUILD_BOUNDARY_INTERFACE_BLOCKER`

**Exact plan location:** Task 8 lines 515–525; Task 14 lines 711–729; Task 15 lines 742–760.

**Repository evidence:**

Current `scripts/stage-b-build-app.sh` at the frozen subject:

- line 4: derives `STAGE_B_BUILD_ROOT` with default `$ROOT/.stage-b-build`;
- line 5: reads `STAGE_B_SIGN_IDENTITY`;
- lines 7–9: independently derive discovery, entitlements, and app paths;
- lines 11–12: execute inline host discovery and entitlement rendering;
- line 19: runs `codesign` with the independently derived entitlement path.

The plan correctly tells Task 15 to remove the two inline discovery/render calls and require `GATE0_STAGE_B_FROZEN_S2` and `GATE0_STAGE_B_SEALED_DESTINATION`. However:

- Task 8 line 521 refers only to an unnamed “build/sign adapter”;
- no producing task specifies the adapter function/type, argv, environment construction, return value, or error contract;
- Task 15 says the boundary/orchestrator “owns” the two values and existing signing identity, while Task 14 explicitly provides only a non-live state machine/CLI and no build/sign adapter interface;
- Tasks 14 and 15 are declared parallel.

**Why a fresh implementation agent could fail/diverge:** the shell-side variables are named, but the Python-side origin-preserving invocation is not. An agent must invent where the adapter lives, how exact S2 bytes become the referenced file, how the sealed destination is created/passed, how signing identity is conveyed as verifier-owned input, and what object/path returns to N4a. Static shell tests alone cannot close an undefined caller contract.

**Repair-authority assessment:** `PLAN_REPAIR_ONLY` on current evidence; the Revision-18 spec already fixes the N4a ownership law.

---

### PR18-2-F07 — task-local RED/GREEN command closure is absent for most behavior-changing tasks

**Class:** `TDD_EXECUTABILITY_BLOCKER`

**Exact plan location:** Tasks 2–15, especially Task 2 lines 271–310, Task 3 lines 336–391, Tasks 4–14 ending only in “GREEN + commit,” and Task 15 line 760.

**Repository/plan evidence:** a mechanical command scan of the frozen 895-line plan found task-local pytest commands only at:

- line 183 — Task 1 targeted command;
- line 310 — Task 2 targeted command, used only at final GREEN;
- line 391 — Task 3 targeted command, used only at final GREEN;
- line 777 — Task 16 aggregate new-suite command;
- line 785 — Task 16 full Gate-0 regression.

Task 15 line 760 says “Run the unit test” without the exact pytest command, plus `bash -n scripts/stage-b-build-app.sh`. Tasks 4–14 contain no task-local executable test command at all. Task 2's RED step gives an expected reason (“module missing”) but no RED command; most later tasks do not state a concrete expected RED failure reason.

**Why a fresh implementation agent could fail/diverge:** the plan cannot be executed literally under its own strict TDD rule. Agents must infer commands, decide when the same test is supposed to be run RED versus GREEN, and infer expected failure causes. This weakens RED verification and makes independent task receipts non-reproducible.

**Repair-authority assessment:** `PLAN_REPAIR_ONLY`.

---

### PR18-2-F08 — Task 16 leaves mandatory static/finality checks without exact commands

**Class:** `FINAL_VERIFICATION_FLOW_BLOCKER`

**Exact plan location:** Task 16 lines 790–808.

**Repository/plan evidence:**

- Step 1 has an exact new-suite command.
- Step 2 has an exact full Gate-0 regression command.
- Step 3 requires a forbidden-side-effect search but defines no executable command or exact path/pattern allowlist mechanism.
- Step 4 requires proving runtime evidence remains `NOT_OBSERVED` but defines no command/query.
- Step 5 requires exact changed-path/frozen-surface verification but defines no Git command/base comparison.
- Step 7 says to run “the complete commands” fresh, but Steps 3–5 never defined commands to rerun.

Task 16 does correctly require code review, verification-before-completion, the exact receipt path, and the receipt's non-execution/NOT_OBSERVED fields.

**Why a fresh implementation agent could fail/diverge:** two agents can perform materially different final side-effect and changed-surface checks and still claim to have followed the plan. The required final handoff is therefore not mechanically reproducible even if the test suites pass.

**Repair-authority assessment:** `PLAN_REPAIR_ONLY`.

## Nonblocking finding

### PR18-2-N01 — Task 15 marks a repository-resolved `.gitignore` write as conditional

**Class:** `REPOSITORY_FIT_AMBIGUITY`

**Exact plan location:** Task 15 line 740.

**Repository evidence:** current `scripts/stage-b-build-app.sh` line 4 defaults `BUILD_ROOT` to `$ROOT/.stage-b-build`. The frozen `.gitignore` lines 1–47 include generic `output/`, `outputs/`, `temp/`, `tmp/`, `.worktrees/`, and `.gate0-bootstrap/`, but no rule covering root-level `.stage-b-build/`.

**Why a fresh implementation agent could fail/diverge:** the condition “only if the transient scratch path is not already covered” is already resolved as true for the current default scratch path, yet the plan leaves the write conditional and gives no exact ignore entry. This is a small but real branch-specific ambiguity in changed-path planning.

**Repair-authority assessment:** `PLAN_REPAIR_ONLY`; no architecture decision.

## Target D/E — interface and helper closure

Checked minimum named interfaces:

- `parse_native_container` — producer Task 2 identified.
- `m1r_native_candidate_classifier_v1` — producer Task 3 identified.
- `capture_stable_census` — producer Task 3 identified.
- `serialize_native_manifest` — producer Task 3 identified.
- `derive_python_base_runtime_root` — producer Task 3 identified, but exact signature remains ellipsized.
- `derive_run_scoped_venv_root` — producer Task 3 identified.
- `derive_ffmpeg_keg_root` — producer Task 3 identified.
- `derive_authority_tuple` — producer Task 4 identified.
- `derive_generation_identity` — producer Task 4 identified, exact signature ellipsized.
- `render_s2_from_s1` — producer Task 6 identified with exact bytes→bytes signature.
- S7 anchor APIs — names present, signatures incomplete (F05).
- `N4ABoundaryPrimitive` — named producer present, but exact type schema and build-adapter handoff incomplete (F06).
- P19/P20 interfaces — no named callable/type surface (F05).
- `evaluate_tier1_preentry` / `evaluate_tier1_generation` — names present; `Tier1GateResult` is not structurally defined and Task 12 consumes its state before Task 13 exists (F04/F05).
- test helper `make_thin_arm64` — undefined (F01).
- `build_minimal_command_fixture` / `exercise_command_fixture` — explicitly defined as test-only helpers in Task 2 line 297.

Disposition:

- `INTERFACES_DEFINED = NO`
- `TEST_HELPERS_DEFINED = NO`

## Target F — TDD quality

Behavior-first prose is generally present and commit boundaries are stated, but the required executable RED/GREEN discipline is not closed. F07 is material.

Disposition: `TDD_STEPS_EXECUTABLE = NO`.

## Target G — test environment

The plan correctly separates the implementation test interpreter from the frozen A2R runtime subject:

- lines 25 and 44–45 require an already-present `GATE0_PY` and `pytest 8.3.3`;
- line 47 forbids installation and stops with `GATE0_REV18_IMPLEMENTATION_BLOCKED_LOCAL_TEST_ENV` if the environment is absent;
- line 46 requires the complete pre-change `tests/gate0` baseline before code edits;
- line 49 explicitly says the baseline is regression evidence only and does not change `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`;
- repository lockfile confirms `pytest==8.3.3`.

Disposition: `TEST_ENV_PRECONDITION_CLOSED = YES`.

## Target H — build-boundary static integration

The current script state matches the modification target, and Task 15 correctly prohibits running Swift build/codesign in tests and calls for static test plus `bash -n`. The shell-side desired mutations are concrete. The Python-side verifier-owned handoff is not an executable interface, per F06, and the exact unit-test command is absent per F07.

Disposition: `BUILD_BOUNDARY_PLAN_CLOSED = NO`.

## Target I — immutable static spec check

Task 13 line 697 requires reading:

`b4619eb4a9ea37d63ed3f1e459a690648a4c52cb:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`

and requires the resolved blob to equal:

`21e651503bff6dc2b369ad45923d16a3af8adf1c`

before evaluating static count echoes. Independent repository read verified that exact commit/path resolves to that exact blob.

Disposition: `IMMUTABLE_SPEC_STATIC_CHECK_CLOSED = YES`.

## Target J — placeholder / ambiguity scan

Literal scan result over the frozen plan:

- `TODO`: none
- `TBD`: none
- `FIXME`: none
- `XXX`: none
- angle-bracket placeholder: none
- “similar to”: none
- “as appropriate”: none
- “etc.”: none
- “implement similarly”: none

The broader ambiguity scan is not clean because F01, F05, F06, F07, F08 and N01 leave required helper/interface/command/conditional behavior undefined.

Disposition: `PLACEHOLDER_SCAN_CLEAN = NO` (literal placeholder tokens are clean; substantive executability ambiguity is not).

## Target K — final task / review flow

Task 16 does include:

- all new Evidence-DAG tests;
- existing Gate-0 regression;
- prohibited-side-effect checking intent;
- explicit `NOT_OBSERVED` honesty;
- changed-path surface intent;
- `superpowers:requesting-code-review`;
- verification-before-completion;
- the exact implementation receipt path and required receipt fields;
- no statement that plan review itself authorizes implementation.

However, mandatory Steps 3–5 are not command-closed and therefore cannot satisfy a strict fresh-agent executable handoff without invention (F08).

Disposition: `FINAL_REGRESSION_FLOW_CLOSED = NO`.

## Final lane matrix

```text
LANE=PR18-2
ROLE=PLAN_EXECUTABILITY_TDD_REPO_FIT
PLAN_REVIEW_SUBJECT_SHA=483baf4bdb055111b9ff8e6f57b1a24106314a7e
PLAN_BLOB=18ba38319aa67ed0995cb2cc3f8d04937f188dcc
BRANCH=review/gate0-rev18-plan-r2-executable-v1
BASE_VERIFIED=YES
LANE_VERDICT=BLOCKED
MATERIAL_FINDINGS=PR18-2-F01,PR18-2-F02,PR18-2-F03,PR18-2-F04,PR18-2-F05,PR18-2-F06,PR18-2-F07,PR18-2-F08
NONBLOCKING_FINDINGS=PR18-2-N01
ARCHITECTURE_DECISION_FINDINGS=NONE
REPOSITORY_PATHS_VALID=YES
FILE_OWNERSHIP_CLOSED=YES
TASK_GRAPH_ACYCLIC=NO
ROLLING_FRONTIER_SAFE=NO
INTERFACES_DEFINED=NO
TEST_HELPERS_DEFINED=NO
TDD_STEPS_EXECUTABLE=NO
TEST_ENV_PRECONDITION_CLOSED=YES
BUILD_BOUNDARY_PLAN_CLOSED=NO
IMMUTABLE_SPEC_STATIC_CHECK_CLOSED=YES
PLACEHOLDER_SCAN_CLEAN=NO
FINAL_REGRESSION_FLOW_CLOSED=NO
PLAN_MUTATED=NO
IMPLEMENTATION_CODE_MUTATED=NO
IMPLEMENTATION_EXECUTED=NO
```

Passing this review lane would not itself authorize implementation. This lane is blocked on plan closure only; the final owner/portfolio authorization boundary remains unchanged.
