# Video Intelligence Pipeline — Gate-0 Fresh-Chat Continuation Handoff

Date: 2026-09-23  
Purpose: transfer ChatGPT-side Gate-0 Revision-18 implementation-plan coordination to a fresh ChatGPT session without carrying the very long prior chat.

## 1. Read this first

This file is a **continuation handoff**, not a new authority document.

The GitHub repository remains the technical source of truth. Before making current-state claims, independently verify the repository and read the normal project bootstrap/handoff files on the current canonical repository state:

- `AGENTS.md`
- `docs/INDEX.md`
- `docs/project/00_PROJECT_CHARTER.md`
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`

Then read the exact Gate-0 artifacts named below.

Do not trust this handoff, an author success message, or a reviewer success message by itself. Independently verify SHA/blob/path/change-surface claims before conclusions.

## 2. User intent and coordination style

The user wants ChatGPT to finish the remaining Gate-0 architecture/spec/implementation-plan coordination and then transition implementation work to Codex.

Do **not** create an endless review loop.

Current intended transition:

1. finish the narrowly scoped V6 independent plan review;
2. if the review is clean, create moderator convergence;
3. ask the user for **final implementation-plan approval**;
4. only after that approval, produce the implementation handoff/prompt for Codex;
5. implementation authorization remains separate and explicit;
6. ChatGPT later returns as reviewer/certifier as needed.

If V6 has a real blocker, perform only the narrowest necessary plan remediation under already approved Revision-18 authority. Do **not** reopen settled architecture or launch another general design audit unless evidence actually requires it.

The user prefers:
- Turkish for coordination/explanation;
- English for worker/reviewer/Codex prompts;
- parallel execution when tasks are genuinely independent;
- one prompt per worker;
- when multiple workers are requested, return each complete prompt in a **separate writing block**;
- no implementation claims without independent verification.

## 3. Superpowers discipline

Use Superpowers as trigger-based workflows.

Relevant routing:

- receiving reviewer feedback → `receiving-code-review`
- architecture/design only if truly reopened → `brainstorming`
- approved implementation plan creation/remediation → `writing-plans`
- implementation isolation → `using-git-worktrees`
- 2+ independent lanes → `dispatching-parallel-agents`
- feature/bugfix/behavior change → `test-driven-development`
- unexpected test/integration failure → `systematic-debugging` **before proposing a fix**
- completed implementation before integration → `requesting-code-review`
- review feedback → `receiving-code-review`
- any completion/success claim → `verification-before-completion`

Never combine author + independent certifier.

## 4. Improved Six-Cycle iterative refinement

Use this six-cycle method for substantial prompts, remediation plans, review adjudication, and especially the eventual Codex implementation prompt.

### Cycle 1 — Authority / Facts
- verify current repo state;
- freeze exact subject SHA/blob/path;
- identify governing spec/ruling/owner approval;
- distinguish VERIFIED / PENDING / NOT_OBSERVED / BLOCKED;
- verify scope and authorization boundaries.

### Cycle 2 — Internal Consistency
- detect contradictions, stale references, count mismatches, duplicate ownership, ambiguous terminology, impossible ordering;
- compare prose, tables, machine-readable blocks and terminal handoff claims;
- preserve historical artifacts rather than rewriting them.

### Cycle 3 — Mechanical Contract Closure
- make interfaces, enums, manifests, fixture ownership, task dependencies, failure codes and test mappings single-valued and machine-checkable;
- eliminate implicit selectors, undefined helpers and implementation-author discretion where the plan is supposed to be authoritative.

### Cycle 4 — Executability / TDD / Adversarial Falsification
- confirm RED → minimal GREEN → regression flow is actually executable;
- reconstruct the real dependency graph, not only declared dependencies;
- try no-op, expectation-echo, stale-handle, wrong-generation, path-retarget, skipped-test, and equivalent adversarial substitutions appropriate to the surface.

### Cycle 5 — Security / Evidence / Provenance / No Widening
- preserve evidence classes and NOT_OBSERVED discipline;
- preserve source-native temporal/evidence semantics;
- prevent authority widening, provider/cloud activity, protected-media access, runtime-policy approval, build/sign, or Gate promotion without explicit authorization;
- verify provenance/origin and retention boundaries fail closed.

### Cycle 6 — Convergence / Minimal Next Action
- separate material blockers from nonblocking/editorial findings;
- deduplicate root causes;
- decide whether architecture really needs reopening;
- choose the **smallest next authorized step**;
- produce durable Git-backed handoff;
- before any PASS/completion claim, invoke `verification-before-completion`.

This Six-Cycle method is a refinement discipline, not permission to endlessly invent new review scope.

## 5. Approved Revision-18 authority

Final approved design authority remains:

- Revision-18 subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`
- final owner approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`
- final owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`

Approved owner-level design tokens remain:

- `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`
- `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`
- `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`

`C2_AMENDMENT_REQUIRED=NO`

Current evidence/authorization state:

```
PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED
GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

IMPLEMENTATION_AUTHORIZED = NO
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED = NO
BUILD_SIGN_AUTHORIZED = NO
GENERATION_B_AUTHORIZED = NO
LIVE_STAGE_B_AUTHORIZED = NO
PROVIDER_MODEL_ACTIVITY_AUTHORIZED = NO
PROTECTED_MEDIA_AUTHORIZED = NO
```

## 6. Why V6 exists

V5 review converged to only four remaining material plan-level blockers.

Binding V5 moderator convergence:

- commit: `35fcf85b8a3c4858b6613d2d2ab6516de2e61a90`
- path: `docs/agent-runs/run-20260923-gate0-rev18-plan-v5-review-v1/moderator-convergence-and-v6-remediation-direction.md`
- blob: `50cdb498c1646e7d6a4a0d09a64f031345534c17`

The four accepted blockers were:

1. V6-01 — strict XPASS classification under pinned pytest 8.3.3;
2. V6-02 — effect policy must be one machine truth with default-deny process-capable calls;
3. V6-03 — controlled command ledger must bind stdin-driven Python bodies;
4. V6-04 — row160/source-form mutation must be concretely defined through a closed source-form registry.

No architecture decision was required.

## 7. What the previous ChatGPT asked the V6 author to do

The preceding worker prompt was a narrow V6 implementation-plan remediation request.

Its binding intent was:

- create one v6 successor from exact V5 review subject;
- do not mutate v1–v5;
- close only V6-01 through V6-04;
- preserve every already accepted V5 closure;
- recompute the test inventory rather than reusing 916;
- recompute/check PRE/POST writer sets;
- perform Six-Cycle self-refinement;
- do no implementation/runtime/restricted activity;
- stop at `READY_FOR_INDEPENDENT_PLAN_REVIEW`.

The full remediation authority is durably captured by the V5 moderator convergence above. Do not rely on reconstruction of the old giant chat prompt when GitHub authority is sufficient.

## 8. Exact V6 author return

The user supplied this terminal handoff:

```text
ROLE=G0_REV18_PLAN_V6_REMEDIATION_AUTHOR
BRANCH=planning/gate0-rev18-implementation-plan-v6
BASE_SHA=66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d
FAILED_V5_PLAN_BLOB=7df69992b520def485eb4a1cda6b7f0fe8982fdd
MODERATOR_CONVERGENCE_COMMIT=35fcf85b8a3c4858b6613d2d2ab6516de2e61a90
MODERATOR_CONVERGENCE_BLOB=50cdb498c1646e7d6a4a0d09a64f031345534c17
REV18_SPEC_BLOB=21e651503bff6dc2b369ad45923d16a3af8adf1c
FINAL_OWNER_APPROVAL_BLOB=3f6230e8663e4267eddf7cada1608ea5396708b2
NEW_PLAN_PATH=docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v6.md
NEW_REVIEW_SUBJECT_SHA=290f09b6363d963ce5b2b8cb699100f3a1ad78ba
NEW_PLAN_BLOB=8f324fe3951b307b4f634346cff37552d2ef38d8
AUTHOR_VERIFICATION_MEMO_PATH=docs/agent-runs/run-20260923-gate0-rev18-plan-remediation-v6/author-final-verification.md
AUTHOR_VERIFICATION_MEMO_BLOB=896ae51ffa82200cdb54de22438347d54367f37b
FREEZE_RECORD_COMMIT=9a2be99a81eb25dbcd36f5b359cf2dfc1eb0727d
FREEZE_RECORD_PATH=docs/agent-runs/run-20260923-gate0-rev18-plan-remediation-v6/candidate-freeze-record.md
FREEZE_RECORD_BLOB=03d7d11c5912e921efd455b1f470802a24e81a13
V6_01_V6_04_STATUS=CLOSED_IN_CANDIDATE
PYTEST_STRICT_XPASS_CLOSED=YES
EFFECT_POLICY_SINGLE_MACHINE_TRUTH=CLOSED
EFFECT_DEFAULT_DENY_CLOSED=YES
COMMAND_STDIN_BINDING_CLOSED=YES
SOURCE_FORM_REGISTRY_CLOSED=YES
ROW160_MEASURER_MUTATION_CLOSED=YES
EXPECTED_SINGLETON_COUNT=200
EXPECTED_PARAMETER_FAMILY_COUNT=24
EXPECTED_PARAMETERIZED_COUNT=742
EXPECTED_NEW_TEST_COUNT=942
EXPECTED_TEST_DUPLICATES=0
PRE_RECEIPT_CHANGED_PATH_COUNT=44
POST_RECEIPT_CHANGED_PATH_COUNT=45
TASK_GRAPH_ACYCLIC=YES
DUPLICATE_WRITER_PATHS=0
PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED
GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE
IMPLEMENTATION_AUTHORIZED=NO
IMPLEMENTATION_EXECUTED=NO
PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO
VENV_PROVISIONING_EXECUTED=NO
DEPENDENCY_INSTALL_EXECUTED=NO
BUILD_SIGN_EXECUTED=NO
GENERATION_B_EXECUTED=NO
LIVE_STAGE_B_EXECUTED=NO
PROVIDER_MODEL_ACTIVITY=NO
PROTECTED_MEDIA_TOUCHED=NO
INDEPENDENT_CERTIFICATION_CLAIMED=NO
TERMINAL_STATE=READY_FOR_INDEPENDENT_PLAN_REVIEW
```

## 9. Independent preflight already completed before the old chat timed out

The preceding ChatGPT DID NOT trust the author return.

It independently verified:

### Structure / lineage
- V6 author branch resolves exactly to freeze commit:
  `9a2be99a81eb25dbcd36f5b359cf2dfc1eb0727d`
- V5 subject → V6 review subject is ahead-only with merge base exactly:
  `66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d`
- V6 review subject is four author commits ahead, but cumulative changed tracked paths are ONLY:
  - V6 plan;
  - V6 author verification memo.
- review subject → freeze is one metadata-only commit adding only the freeze record.
- v1–v5 plan blobs remain byte-identical.
- canonical main and Gate-0 controller were unchanged.

### Exact verified V6 identities
- review subject: `290f09b6363d963ce5b2b8cb699100f3a1ad78ba`
- plan blob: `8f324fe3951b307b4f634346cff37552d2ef38d8`
- author memo blob: `896ae51ffa82200cdb54de22438347d54367f37b`
- freeze commit: `9a2be99a81eb25dbcd36f5b359cf2dfc1eb0727d`
- freeze blob: `03d7d11c5912e921efd455b1f470802a24e81a13`

### Test inventory
Independently parsed/recomputed from the frozen V6 plan:

- singleton = 200
- parameter families = 24
- parameterized = 742
- total = 942
- unique = 942
- duplicate = 0

### Effect-policy machine truth
Independently verified:
- `EffectPolicy` dataclass field names/order exactly equal the single serialized V6 effect-policy object's fields/order;
- `os_harmless_call_allowlist = []`;
- `asyncio_harmless_call_allowlist = []`;
- `multiprocessing_policy = FAIL_CLOSED_IMPORT_OR_CALL`;
- `security_relevant_unlisted_call_policy = EFFECT_UNKNOWN_FAIL_CLOSED`;
- process rules explicitly include `os.posix_spawn`, `os.posix_spawnp`, `os.fork`, `os.forkpty`, `os.system`, `os.popen`, `os.spawn*`, `os.exec*`, subprocess and asyncio-subprocess surfaces.

### Exact stdin binding
The frozen allowed-command manifest has 70 unique task-step records.

Exactly three are `EXACT_BYTES`:

- `PRETASK_BASELINE_PY`
- `FV1_PY`
- `FV_DRIVER_PY`

The preceding ChatGPT independently re-extracted the actual three frozen here-doc bodies from the V6 plan and recomputed:

- PRETASK_BASELINE_PY:
  - 3741 octets
  - SHA-256 `988f93f310ff698872539012a0f60cc2516a4dc82a380fda425832170ef9d9b5`
- FV1_PY:
  - 1183 octets
  - SHA-256 `71c2dc7755156b008b639c9805bc3487c4958bd9be66e0d049265055d031f39b`
- FV_DRIVER_PY:
  - 916 octets
  - SHA-256 `e95cac418661c273caab9157bdf17d51f8e9a952f386122dd47bcad25edd69d4`

All three exactly matched the plan-owned command manifest.

### Source-form registry / row160
Independently verified:
- registry = 13 unique source-form records;
- 316 construction manifest uses exactly 13 unique `INSERT_SOURCE_FORM` ids;
- used-id set == registry-id set exactly;
- row160 retains normative hash:
  `6b5133644514246d1d83ec6a1fd8edf88e0c5c2a354a93b24fb2e35afc1a688d`
- row160 uses `CALLABLE_MEASURER_PARAMETER`;
- its registry entry freezes exact Python source bytes and AST observation requiring a callable `measurer` parameter and call.

### Writer sets
Independently verified:
- PRE list = 44 unique paths;
- POST list = 45 unique paths;
- POST-only path is exactly:
  `docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md`

These are preflight findings, NOT independent certification.

## 10. Durable V6 independent-review intake already exists

The old chat timed out while trying to deliver the three reviewer prompts to the user.

Before that timeout, it successfully wrote the durable review intake:

- commit: `3b7fc3157419e3c34d69c8b6553c842b594c9b39`
- path: `docs/agent-runs/run-20260923-gate0-rev18-plan-v6-review-v1/moderator-intake.md`
- blob: `e9819950d80532641617083ae729956295539280`

Read this intake completely.

It defines three concurrent independent lanes:

### V6R-1
Pytest recorder + exact-stdin controlled-run verification:
- V6-01
- V6-03
- FV1/FV2/FV4 interaction
- 942-node recomputation
- V5-06/V5-09 regression

Intended branch:
`review/gate0-rev18-plan-v6-r1-recorder-stdin-v1`

### V6R-2
Single machine effect policy / default deny:
- V6-02
- EffectPolicy type/serialized equality
- process/network/traversal/local-wrapper falsifiers
- no scanner-author widening

Intended branch:
`review/gate0-rev18-plan-v6-r2-effects-v1`

### V6R-3
Closed source-form registry / row160:
- V6-04
- 13-entry registry
- row160 callable-measurer mutation
- used-id/registry equality
- normative hash/outcome preservation
- adversarial/provenance/M1R/Mach-O/P20/row21/capability-event regression

Intended branch:
`review/gate0-rev18-plan-v6-r3-sourceform-v1`

At the time of intake creation, none of these three reviewer branches existed.

## 11. EXACT next action for the fresh ChatGPT

The old chat timed out BEFORE the user received the three V6 reviewer prompts.

Therefore the fresh ChatGPT should:

1. independently verify current repository state and all exact V6 identities above;
2. read the V5 convergence and V6 moderator intake;
3. use Superpowers `receiving-code-review`, `dispatching-parallel-agents`, and `verification-before-completion` as appropriate;
4. do a quick Six-Cycle sanity pass over the reviewer portfolio;
5. produce **THREE complete English reviewer prompts**:
   - V6R-1
   - V6R-2
   - V6R-3
6. put each prompt in its **own writing block** in one answer;
7. tell the user to run all three fresh ChatGPT reviewers concurrently;
8. do not create a fourth/general reviewer;
9. do not reopen architecture.

The fresh ChatGPT may improve the exact wording, but the scope must remain the three lane definitions frozen in the moderator intake.

## 12. What happens after V6 review

### If all three V6 lanes PASS with no material findings
Do NOT invent V7.

Instead:

1. independently verify the reviewer branches/memos;
2. create durable V6 moderator convergence;
3. declare the plan independently reviewed only after verification;
4. ask the user for **final implementation-plan approval**.

The owner approval at this point is plan approval, not implementation authorization.

### After final implementation-plan approval
Prepare the implementation prompt for **Codex**.

Codex has Superpowers access.

Before producing that Codex prompt, use the improved Six-Cycle refinement above.

The Codex implementation prompt should explicitly invoke/route:

- `using-git-worktrees` for isolated implementation;
- `test-driven-development` for every behavior change;
- `dispatching-parallel-agents` only for genuinely independent tasks/frontier work;
- `systematic-debugging` before fixes when unexpected tests/integration fail;
- `requesting-code-review` when implementation tasks/features complete;
- `receiving-code-review` for feedback;
- `verification-before-completion` before any success/completion claim.

It should preserve exclusive writer ownership and the approved plan task graph.

When the user needs multiple Codex/worker prompts, return **each prompt in a separate writing block**, exactly as this ChatGPT workflow has done.

Do not authorize:
- profile freeze;
- real build/sign;
- Generation B;
- live Stage B;
- provider/model calls;
- protected media;
- runtime policy;
- Gate promotion

unless the user gives the separately required current authorization.

## 13. How close is ChatGPT-side planning to completion?

The architecture/spec portion is already owner-approved.

The implementation-plan review has narrowed from many findings to **four** at V5, and V6 was authored solely to close those four.

Therefore, if the three V6 reviewers all PASS, the remaining ChatGPT-side pre-Codex work should be only:

1. reviewer integrity verification + moderator convergence;
2. final implementation-plan approval from the user;
3. one carefully refined Codex implementation prompt/handoff.

If V6 still has a real blocker, do one narrow remediation cycle only for that blocker.

Do not turn “independent review” into an unbounded search for ever-new stylistic perfection.

## 14. User-facing output convention

For reusable worker/Codex prompts:
- English;
- complete;
- self-contained;
- one worker per prompt;
- separate writing block per prompt.

For coordination:
- Turkish;
- concise;
- say exactly what the user should run next.

The user specifically does not want to reconstruct context manually.
