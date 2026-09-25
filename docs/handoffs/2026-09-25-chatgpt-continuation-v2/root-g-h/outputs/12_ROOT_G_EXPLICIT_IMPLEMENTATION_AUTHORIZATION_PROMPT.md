# DeepSeek Prompt — Root G Explicit Owner Implementation Authorization

## TARGET SESSION

Send this to the **same existing DeepSeek Root-G session**.

Root:
`root-real-source-editorial-contract-closure`

Branch:
`execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure`

**Important:** when the owner sends this prompt directly, that act is the explicit owner implementation authorization required by the approved plan and by the Root-G admin allocation.

This turn authorizes implementation of the already-approved Root-G plan only.

No architecture redesign.
No spec rewrite.
No plan rewrite.
No admin rewrite.
No merge.
No Gate promotion.

---

CONTINUE AS THE EXISTING DEEPSEEK ROOT-G CONTROLLER / IMPLEMENTER.

The owner now explicitly authorizes implementation of the approved Root-G temporal/revision closure plan, subject to the exact frozen anchors and write scope below.

Use Superpowers methodology:

- using-git-worktrees / existing isolated Root-G worktree;
- test-driven-development for every behavior change;
- systematic-debugging before proposing any fix for unexpected failures;
- requesting-code-review before completion;
- verification-before-completion before any success claim.

If the local untracked `.agents/skills` mirror exists, read those skills as guidance only. Do not track or commit `.agents/**`.

## 1. EXACT OWNER-AUTHORIZED IMPLEMENTATION ANCHORS

Before any product/test write, fetch and verify:

```
AUTHORIZED_IMPLEMENTATION_START_SHA=7296248c432441acba05c0a41dc558603052f768
APPROVED_SPEC_BLOB_SHA=899a40a5fbf4d8195e883bf9b686fab596e80d4e
APPROVED_PLAN_BLOB_SHA=c02cc0f70975b50dab8fee9e168a3011bc5359d9
EXPECTED_ADMIN_HEAD=41b5db6e677787ec88e0355dd70ea8fff10177db
ROOT_BASE_SHA=d3b477db97541d7cd2775e7c42381eb4875de519
```

Approved spec:

`docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md`

Approved plan:

`docs/superpowers/plans/2026-09-25-root-g-real-source-temporal-revision-closure-implementation-plan.md`

Plan approval record:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_G_FINAL_IMPLEMENTATION_PLAN_OWNER_APPROVAL.md`

on:

`handoff/chatgpt-continuation-20260925-v2`

At authorization time, frozen product baselines are:

```
src/vip_fvs/real_source_service.py
  blob=7840268a5cd7775aeb7c64d09cbdd9a1cfe66058

src/vip_fvs/real_plan.py
  blob=02a5798d97b4133f82b69183137fd052f9717bc6
```

Root-G five-test-path admin amendment:

`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-g-test-path-scope-amendment-20260925-v1.json`

expected blob:

`6e214c304d68eb1a6ce22a0907a3bfa62efbaee3`

## 2. TASK-0 PRECONDITION — FAIL CLOSED ON STALENESS

Before writing anything, independently verify all of the following:

1. current Root-G HEAD equals exactly
   `7296248c432441acba05c0a41dc558603052f768`;
2. `d3b477db97541d7cd2775e7c42381eb4875de519` is an ancestor;
3. current spec blob equals exactly
   `899a40a5fbf4d8195e883bf9b686fab596e80d4e`;
4. current plan blob equals exactly
   `c02cc0f70975b50dab8fee9e168a3011bc5359d9`;
5. both product target blobs equal the frozen baselines above;
6. Root-G admin amendment remains remotely durable with the expected blob;
7. worktree is clean;
8. no unauthorized path change is present.

If any item fails, do not rebase/reset/cherry-pick/rewrite history to force a match.

Return:

`STATUS=ROOT_G_IMPLEMENTATION_BLOCKED_STALE_PRECONDITION`

with exact observed SHAs/blobs and STOP.

This prompt itself is the explicit owner implementation authorization required by Task 0.

## 3. EXACT WRITE AUTHORITY GRANTED NOW

This owner authorization grants Root G implementation writes to exactly these seven paths, and nothing else.

### Product

1. `src/vip_fvs/real_source_service.py`
2. `src/vip_fvs/real_plan.py`

### New tests

3. `tests/vip_fvs/unit/test_real_source_temporal_authority.py`
4. `tests/vip_fvs/unit/test_real_plan_revision_binding.py`

### Purpose-limited existing fixture edits

5. `tests/vip_fvs/integration/test_real_source_prepare.py`
6. `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`
7. `tests/vip_fvs/integration/test_real_preview_cli.py`

The existing three fixture paths may be edited only for the exact approved purposes in the plan/admin amendment:

- add/fix the real `SearchHit` temporal locator timebase fields;
- replace successful exact-boundary dependence on top-level `pts_ticks` with explicit frame-presentation evidence where needed;
- update assertions only insofar as they verify the frozen D-PROV-1 behavior.

No refactor, cleanup, unrelated formatting, rename, split, or assertion churn.

## 4. ALL OTHER WRITES REMAIN FORBIDDEN

Do not write:

- any other `src/**`;
- any other `tests/**`;
- `src/gate3/**`;
- `src/vip_fvs/cli.py`;
- `src/vip_fvs/human_decision.py`;
- `src/vip_fvs/editorial_plan.py`;
- `src/vip_fvs/refinement_adapter.py`;
- schemas;
- config;
- requirements;
- scripts;
- docs/spec/plan/handoff/approval files;
- admin/portfolio metadata;
- README files;
- canonical main.

No helper file outside the seven exact paths.

## 5. NON-CODE SCOPE BOUNDARIES

Still prohibited:

- provider/cloud/model activity;
- network egress for model/provider work;
- dependency downloads/installs;
- Homebrew/pip;
- protected/archive media;
- real protected-media editing;
- source-media mutation;
- production render/export;
- profile-freeze measurement;
- Generation B;
- live Stage B;
- runtime-policy approval;
- Gate promotion;
- merge to `main`;
- sibling branch mutation;
- force push;
- destructive Git cleanup.

Generated/synthetic local fixtures are allowed exactly as required by the approved plan.

## 6. EXECUTE THE APPROVED PLAN, DO NOT REDESIGN IT

Execute the approved implementation plan Tasks 0→7 in order.

Do not substitute a different architecture.

Frozen behaviors include:

### Temporal closure

- exact rational locator/probe timebase equivalence before interpreting locator PTS;
- invalid locator timebase -> fail closed;
- selected-stream frame presentation records are the only exact endpoint authority;
- alias order:
  `best_effort_timestamp -> pts -> pkt_pts`;
- first valid lossless integer alias wins;
- bool/float coercion forbidden;
- one tick per qualifying frame;
- duplicate frame ticks preserved in projection;
- packet PTS corroborative only;
- top-level `pts_ticks` not exact endpoint authority;
- no nominal-FPS / seconds×FPS inference;
- authoritative measured refinement timebase must be present/valid and exactly match the probe tuple before ReviewBundle publication;
- published source/refinement timebase must be sourced from the validated authoritative measured record after equality is proven;
- no second parser.

### Revision closure

- exact `decision.target_plan_revision == plan_revision`;
- public extension is exactly:
  `prior_revision: EditPlanRevision | None = None`;
- revision 1 has no prior;
- revision N>1 requires immediate same-plan N−1 predecessor;
- prior scope must be compatible;
- N>1 construction routes through existing `gate3.plan.new_revision`;
- loaded revision N may be passed as `load_real_plan(path).plan` to build N+1;
- raw sealed lineage is classified before `_construct_real_plan` and before `plan_digest`;
- revision 1 raw lineage: no supersedes, derived list empty;
- revision >1 raw lineage: lowercase-hex supersedes and
  `derived_from_refs == [supersedes]` exactly;
- malformed/missing lineage -> `REAL_PLAN_LINEAGE_READBACK_MISMATCH`;
- do not catch/relabel arbitrary Gate-3 constructor failures;
- CLI remains unchanged;
- no export authority is created.

## 7. TDD IS MANDATORY

Follow the approved RED → GREEN structure.

### Temporal tests

Create:

`tests/vip_fvs/unit/test_real_source_temporal_authority.py`

Run the exact RED command from the plan and record the actual failures.

Do not weaken tests to make them pass.

Then make the minimal product change in:

`src/vip_fvs/real_source_service.py`

Run focused GREEN and unchanged regression tests.

### Three fixture alignment paths

Edit only the three approved fixture files and only for the approved purpose.

Run the exact focused command.

### Revision tests

Create:

`tests/vip_fvs/unit/test_real_plan_revision_binding.py`

Run RED and record actual failures.

Then make the minimal product change in:

`src/vip_fvs/real_plan.py`

Run focused GREEN and unchanged revision-1 regression tests.

If any RED/GREEN behavior differs unexpectedly from the approved plan, invoke systematic-debugging. Do not improvise a fix or widen scope.

## 8. COMMIT DISCIPLINE

Use bounded commits following the approved task structure.

Before each commit:

- focused tests for that task;
- `git diff --check`;
- changed-path check;
- no unauthorized path.

Never amend/rewrite the approved spec/plan commits.

Never reset/rebase to the root base.

Never force push.

## 9. TASK 6 FULL VERIFICATION

Run the exact approved Task-6 commands, including:

```
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs -q -p no:cacheprovider
PYTHONPATH="src:experiments" $PY -m pytest tests/gate3 -q -p no:cacheprovider
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs/integration/test_real_preview_cli.py -q -p no:cacheprovider
bash scripts/verify-workspace.sh
```

Treat `verify-workspace.sh` independently.

Do not modify it.

Any pre-existing unrelated failure is reported as observed; never engineer EXIT 0.

Run exact changed-path audit relative to the approved root base and confirm that, apart from the already-approved spec/plan docs in branch history, implementation changed only the seven authorized paths.

## 10. MANDATORY CODE REVIEW BEFORE COMPLETION

Use requesting-code-review before any completion claim.

The reviewer must inspect at least:

1. locator timebase validation and rational equality;
2. frame-only endpoint authority;
3. duplicate multiplicity;
4. no packet/top-level `pts_ticks` endpoint authority;
5. no second parser;
6. authoritative measured-timebase validation before publication;
7. **publication provenance:** published `tb` is assigned from the validated measured record, not probe declarations;
8. exact decision/revision binding;
9. immediate-prior lineage;
10. use of `gate3.plan.new_revision`;
11. raw-lineage validation before Gate-3 construction;
12. raw-lineage validation before plan-digest comparison;
13. load/readback preservation and load→extend;
14. no unauthorized path;
15. no external interface change beyond
    `G-REALPLAN-LINEAGE-INPUT-1`.

If review finds a problem, use receiving-code-review and systematic-debugging as appropriate. Do not blindly patch.

## 11. VERIFICATION BEFORE COMPLETION

After code review disposition is closed, use verification-before-completion.

Freshly rerun the Task-6 verification commands.

Do not rely on earlier output.

No success/completion claim unless fresh output supports it.

## 12. REMOTE DURABILITY

After all authorized implementation commits and verification:

- fetch;
- confirm normal fast-forward-safe push;
- push Root-G branch;
- independently read back the remote Root-G ref;
- independently read back changed blobs;
- confirm canonical main is unchanged;
- confirm no sibling branch mutation;
- confirm no force push.

No merge.

No Gate promotion.

## 13. REQUIRED TERMINAL OUTPUT

Return a factual terminal report containing at least:

```
STATUS=

OWNER_IMPLEMENTATION_AUTHORIZATION_SOURCE=THIS_OWNER_PROMPT

AUTHORIZED_IMPLEMENTATION_START_SHA=7296248c432441acba05c0a41dc558603052f768
APPROVED_SPEC_BLOB_SHA=899a40a5fbf4d8195e883bf9b686fab596e80d4e
APPROVED_PLAN_BLOB_SHA=c02cc0f70975b50dab8fee9e168a3011bc5359d9

START_ROOT_G_SHA=
FINAL_REMOTE_ROOT_G_SHA=
CURRENT_MAIN_SHA=
CURRENT_ADMIN_SHA=

IMPLEMENTATION_CHANGED_PATHS=
TEMPORAL_TEST_RESULT=
REVISION_TEST_RESULT=
VIP_FVS_SUITE_RESULT=
GATE3_SUITE_RESULT=
REAL_PREVIEW_CLI_RESULT=
WORKSPACE_VERIFIER_RESULT=

CODE_REVIEW_STATUS=
VERIFICATION_BEFORE_COMPLETION_STATUS=

G_REALPLAN_LINEAGE_INPUT_1_STATUS=
REMOTE_DURABILITY_VERIFIED=
MAIN_MUTATED=
SIBLING_BRANCH_MUTATED=
FORCE_PUSH_USED=
GATE_PROMOTION=

OPEN_PROBLEMS=
NEXT_SAFE_ACTION=
```

If implementation is correct but `scripts/verify-workspace.sh` retains unrelated pre-existing failures, report them truthfully; they do not authorize Root G to repair Root H scope.

The implementation terminal status must not imply merge, Gate promotion, or protected-media execution.

STOP after remote durability verification and terminal report.
