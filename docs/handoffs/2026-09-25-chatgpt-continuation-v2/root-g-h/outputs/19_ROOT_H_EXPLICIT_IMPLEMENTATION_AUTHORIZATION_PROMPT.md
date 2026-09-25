# DeepSeek Prompt — Root H Explicit Owner Implementation Authorization

## TARGET SESSION

Send this to the **same existing DeepSeek Root-H session**.

Root:
`root-workspace-verifier-authorization`

Branch:
`execution/execution-portfolio-20260924-v1/workspace-verifier-authorization`

**Important:** when the owner sends this prompt directly, that act is the explicit owner implementation authorization required by the approved Root-H plan and by the Root-H admin allocation.

This turn authorizes implementation of the already-approved Root-H plan only.

NO architecture redesign.
NO spec rewrite.
NO implementation-plan rewrite.
NO admin rewrite.
NO README edit.
NO new helper product file.
NO new schema/config/manifest.
NO merge.
NO Gate promotion.
NO provider/model activity.
NO protected/archive media.
NO force push.
NO destructive Git.

## 1. EXACT OWNER-AUTHORIZED IMPLEMENTATION ANCHORS

Before any product/test write, fetch and verify:

```
AUTHORIZED_IMPLEMENTATION_START_SHA=bb7a408fee14793f75e838283b15a3d4bdcc89be
APPROVED_SPEC_BLOB_SHA=14a0419091a88282059b7e4fa345a13f2e91e0d8
APPROVED_PLAN_BLOB_SHA=daa6ae659f7ed13c5af598e02474221a131cc65e
EXPECTED_ADMIN_HEAD=41b5db6e677787ec88e0355dd70ea8fff10177db
ROOT_BASE_SHA=d3b477db97541d7cd2775e7c42381eb4875de519

SCRIPT_BASELINE_BLOB=7b681fd60408b39b48f15f148e4247a142865b20
ROOT_H_TEST_ALLOCATION_BLOB=2359336adb2e4b0f434a206edc16bcfd1897595f
```

Approved spec:

`docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md`

Approved plan:

`docs/superpowers/plans/2026-09-25-root-h-workspace-source-authorization-implementation-plan.md`

Plan approval record:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_H_FINAL_IMPLEMENTATION_PLAN_OWNER_APPROVAL.md`

on:

`handoff/chatgpt-continuation-20260925-v2`

## 2. TASK-0 PRECONDITION — FAIL CLOSED ON STALENESS

Before writing anything, independently verify all of the following:

1. current Root-H HEAD equals exactly
   `bb7a408fee14793f75e838283b15a3d4bdcc89be`;
2. `d3b477db97541d7cd2775e7c42381eb4875de519` remains an ancestor;
3. current spec blob equals exactly
   `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
4. current plan blob equals exactly
   `daa6ae659f7ed13c5af598e02474221a131cc65e`;
5. `scripts/verify-workspace.sh` equals exactly
   `7b681fd60408b39b48f15f148e4247a142865b20`;
6. the Root-H exact test-path allocation remains remotely durable at blob
   `2359336adb2e4b0f434a206edc16bcfd1897595f`;
7. canonical bootstrap/admin resolves to the expected current admin head;
8. worktree is clean;
9. no unauthorized path change is present.

If any item fails, do not reset/rebase/cherry-pick/rewrite history to force a match.

Return:

`STATUS=ROOT_H_IMPLEMENTATION_BLOCKED_STALE_PRECONDITION`

with exact observed SHAs/blobs and STOP.

This prompt itself is the separate explicit owner implementation authorization required by Task 0.

## 3. EXACT WRITE AUTHORITY GRANTED NOW

This owner authorization grants Root H implementation writes to exactly two paths:

1. `scripts/verify-workspace.sh`
2. `tests/scripts/test_verify_workspace_source_authorization.py`

Nothing else.

The test-path allocation record was ownership-only; this prompt is the positive authorization that permits creating the test file now.

The product-path reservation was likewise not write authority by itself; this prompt authorizes the exact script edit now.

## 4. ALL OTHER WRITES REMAIN FORBIDDEN

Do not write:

- any `src/**`;
- any other `tests/**`;
- any other `scripts/**`;
- README files;
- config;
- schemas;
- requirements;
- docs/spec/plan/handoff files;
- admin/portfolio/governance metadata;
- canonical main;
- sibling branches/worktrees.

No helper Python product file.

No second authority manifest.

No root-level config file.

## 5. NON-CODE SCOPE BOUNDARIES

Still prohibited:

- provider/cloud/model activity;
- network egress for model/provider work;
- dependency downloads/installs;
- Homebrew/pip;
- protected/archive media;
- real protected-media editing;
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

The verifier itself must remain local/offline for authority resolution.

Tests must never invoke real `gh`; use the deterministic fake `gh` shim exactly as planned.

Generated temporary Git repositories and synthetic authority fixtures are allowed exactly as required by the approved plan.

## 6. EXECUTE THE APPROVED PLAN, DO NOT REDESIGN IT

Execute the approved Root-H implementation plan task-by-task.

Do not substitute a different architecture.

Frozen implementation architecture:

- keep `scripts/verify-workspace.sh` as the single product artifact;
- replace only the stale source-boundary block with the planned embedded Python source-authorization resolver/classifier;
- preserve the operational CLI exactly:
  `verify-workspace.sh [--require-pushed]`;
- introduce no authority/ref/root/manifest/freshness CLI or environment seam;
- use the literal canonical bootstrap/admin ref;
- use local Git only for authority resolution;
- keep remote freshness internally:
  `NOT_OBSERVED`;
- preserve every unrelated verifier check semantically.

## 7. AUTHORITY SEMANTICS TO IMPLEMENT

### Historical presence

Implement exactly:

1. exact frozen `src` subtree membership;
2. dynamic baseline path-count/listing digest validation;
3. post-baseline exact observed-path membership;
4. exact cited blob object lookup;
5. JSON-pointer/value validation on the exact cited blob;
6. source-local observed-path/domain pairing;
7. no broad historical-domain future grant;
8. unsupported future authority shape fails closed.

### Untracked precedence

Any non-ignored untracked path under `src` is immediately:

`UNAUTHORIZED`.

Do not rescue it through:

- baseline membership;
- historical observed set;
- old/current domain;
- root identity.

### Current write authority

Current write authority requires:

1. actual checked-out branch;
2. exactly one root-slot mapping;
3. validated same-root/same-branch task packet;
4. positive supported owner authority witness;
5. exact candidate path inside the validated task-packet write domains;
6. no explicit current hard denial.

Absence is not authorization.

Reservation/allocation is not authorization.

Historical presence is not authorization.

### Positive authority archetypes

Support only the real shapes frozen by the approved plan:

- Gate-0 owner implementation authorization blob + process-index role, bound through the specific trusted root slot and validated same-root task packet;
- supported owner root-expansion authorization record with an entry matching the exact current root + branch (+ compatible goal when present), plus validated same-root task packet.

Do not invent a permissive normalization field shape.

## 8. TDD IS MANDATORY

Use the exact RED → minimal GREEN structure in the approved plan.

If a claimed RED unexpectedly passes, classify it honestly and use systematic-debugging before proceeding.

If a GUARD fails, stop and debug; do not relabel it RED.

Do not weaken tests to reach GREEN.

Use the plan's stdlib-only test module.

`pytest` may be used if already available, but no dependency installation is allowed.

The file must remain runnable directly with Python as planned.

## 9. TEST HARNESS RULES

Implement the exact corrected harness contract:

- one `write_tree_from_files`;
- one `json_text`;
- one `write_json_blob`;
- file/blob JSON serialization byte-identical;
- `hash-object -w` when an object must exist;
- `cat-file -e ...` absent-object probes use non-raising execution;
- frozen baseline SHA is the actual `src` subtree tree;
- missing exact cited blob uses a genuinely absent object ID;
- changed/removed provenance path is a positive exact-blob guard;
- path removal is dropped from isolated-commit path lists;
- fake `gh` is first in PATH for every temp-repo script execution;
- fixture blobs remain repository-local;
- temp indexes are cleaned on success/failure.

Do not replace these with a new harness design.

## 10. REPORTING CONTRACT

Preserve the approved stable lines, including at minimum:

```
SOURCE-AUTH admin-commit=<sha>
SOURCE-AUTH base-record=<sha>
SOURCE-AUTH amendment<n>=<sha>
SOURCE-AUTH amendment<n>-record=<sha>
SOURCE-AUTH frozen-tree=<sha>
SOURCE-AUTH baseline-paths=<n>
SOURCE-AUTH post-baseline-paths=<n>
SOURCE-AUTH current-root-identity=<...>
SOURCE-AUTH current-write-root=<...>
SOURCE-AUTH remote-freshness=NOT_OBSERVED
SOURCE-AUTH unauthorized-count=<n>
SOURCE-AUTH path=<json-escaped-path> class=<...>
```

Every unauthorized path must be reported deterministically.

Hostile filenames must remain structurally safe.

## 11. UNRELATED VERIFIER CHECKS

Preserve the semantics of all unrelated checks, including:

- branch/main;
- reference-pack integrity/materialization;
- prototype `.env.local`;
- secret handling;
- GitHub/network/auth checks;
- required-path presence;
- memo counts;
- report-integrity hash;
- spec lifecycle;
- evidence taxonomy;
- sampling arithmetic;
- decision register.

Do not engineer overall EXIT 0.

Pre-existing unrelated failures are reported truthfully.

## 12. CODE REVIEW BEFORE COMPLETION

Use requesting-code-review before any completion claim.

The reviewer must attempt to falsify at least:

1. caller/env can redirect authority;
2. stale/mismatched base or amendment digest passes;
3. exact cited blob is replaced by mutable path authority;
4. cross-source historical pairing creates a union/cross-product grant;
5. an untracked path is rescued;
6. absent current authority becomes true;
7. unrelated-root expansion record grants current write;
8. task packet with wrong root/branch grants domains;
9. hostile filenames corrupt reporting;
10. scan truncates after first unauthorized path;
11. unsupported future schema is accepted;
12. unrelated verifier behavior changes;
13. real `gh` or network is reached by tests;
14. a third path is modified.

If review finds a defect, use receiving-code-review/systematic-debugging and remediate only inside the two authorized paths.

## 13. VERIFICATION BEFORE COMPLETION

After review remediation is closed, freshly run the exact approved Task-7 verification sequence, including:

- direct stdlib test-file execution;
- pytest variant if available and already installed;
- `bash -n scripts/verify-workspace.sh`;
- embedded Python extraction/compile check;
- real `bash scripts/verify-workspace.sh`;
- exact unrelated-failure reporting;
- implementation-only changed-path audit from
  `AUTHORIZED_IMPLEMENTATION_START_SHA`;
- cumulative audit from the historical root base;
- `git diff --check`.

Do not rely on the earlier 8/8 documentation-stage harness execution.

That execution validated the plan text; implementation must be verified fresh.

## 14. IMPLEMENTATION-ONLY CHANGED-PATH AUDIT

Relative to:

`bb7a408fee14793f75e838283b15a3d4bdcc89be`

the final implementation delta must contain exactly:

```
scripts/verify-workspace.sh
tests/scripts/test_verify_workspace_source_authorization.py
```

No third path.

The cumulative diff from `d3b477...` may additionally contain the approved Root-H spec and plan documents.

## 15. COMMIT / PUSH / DURABILITY

Use bounded commits consistent with the approved TDD task structure.

Before every commit:

- focused tests;
- `git diff --check`;
- exact changed-path check.

Final order:

1. request code review;
2. adjudicate review;
3. make only authorized two-path remediation if needed;
4. commit remediation;
5. fresh focused/full verification;
6. implementation-only path audit;
7. normal non-force push of the Root-H branch;
8. fetch;
9. verify local HEAD == remote Root-H HEAD;
10. independently read back final script/test blobs;
11. verify main/admin/spec/plan unchanged;
12. only then make a completion claim.

No commit after final remote durability verification.

## 16. REQUIRED TERMINAL OUTPUT

Return:

```
STATUS=ROOT_H_IMPLEMENTATION_COMPLETE_FOR_OWNER_REVIEW

OWNER_IMPLEMENTATION_AUTHORIZATION_SOURCE=THIS_OWNER_PROMPT

AUTHORIZED_IMPLEMENTATION_START_SHA=bb7a408fee14793f75e838283b15a3d4bdcc89be
APPROVED_SPEC_BLOB_SHA=14a0419091a88282059b7e4fa345a13f2e91e0d8
APPROVED_PLAN_BLOB_SHA=daa6ae659f7ed13c5af598e02474221a131cc65e

START_ROOT_H_SHA=
FINAL_REMOTE_ROOT_H_SHA=
CURRENT_MAIN_SHA=
CURRENT_ADMIN_SHA=

IMPLEMENTATION_CHANGED_PATHS=

DIRECT_TEST_RESULT=
PYTEST_RESULT=
BASH_SYNTAX_RESULT=
EMBEDDED_PYTHON_COMPILE_RESULT=
REAL_WORKSPACE_VERIFIER_RESULT=

CODE_REVIEW_STATUS=
VERIFICATION_BEFORE_COMPLETION_STATUS=

SOURCE_AUTH_ADMIN_COMMIT=
SOURCE_AUTH_BASE_RECORD=
SOURCE_AUTH_AMENDMENTS=
SOURCE_AUTH_CURRENT_ROOT_IDENTITY=
SOURCE_AUTH_REMOTE_FRESHNESS=
SOURCE_AUTH_UNAUTHORIZED_COUNT=

REMOTE_DURABILITY_VERIFIED=
WORKTREE_CLEAN=
MAIN_MUTATED=NO
ADMIN_MUTATED=NO
OTHER_PATHS_MUTATED=NO
FORCE_PUSH_USED=NO
GATE_PROMOTION=NONE

OPEN_PROBLEMS=
NEXT_SAFE_ACTION=
```

If the real workspace verifier retains unrelated pre-existing failures, report them exactly; do not repair outside Root-H scope.

Expected next safe action if implementation is clean:

- owner/coordinator performs final Root-H implementation review;
- Root H may then be considered integration-ready at the workspace-authority-verifier level only;
- merge and Gate promotion remain separate owner decisions.

STOP after remote durability verification and terminal report.
