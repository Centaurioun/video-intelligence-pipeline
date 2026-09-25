# DeepSeek Prompt — Root H Frozen Spec → Detailed TDD Implementation Plan

## TARGET SESSION

Send this to the **same existing DeepSeek Root-H session**.

Root:
`root-workspace-verifier-authorization`

Branch:
`execution/execution-portfolio-20260924-v1/workspace-verifier-authorization`

This turn is:

SPEC APPROVED
→ WRITE DETAILED TDD IMPLEMENTATION PLAN ONLY
→ SELF-REVIEW PLAN
→ COMMIT/PUSH PLAN ONLY
→ STOP FOR OWNER/COORDINATOR PLAN REVIEW

NO PRODUCT CODE.
NO TEST CREATION.
NO `scripts/verify-workspace.sh` EDIT.
NO README EDIT.
NO CONFIG/SCHEMA/GOVERNANCE EDIT.
NO MAIN MUTATION.
NO MERGE.
NO PROVIDER/MODEL ACTIVITY.
NO PROTECTED/ARCHIVE MEDIA.
NO GATE PROMOTION.
NO FORCE PUSH.
NO DESTRUCTIVE GIT.

## 1. OWNER/COORDINATOR SPEC REVIEW PASSED

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Continuation branch:
`handoff/chatgpt-continuation-20260925-v2`

Read:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_H_FROZEN_SPEC_OWNER_REVIEW_ADJUDICATION.md`

The frozen spec approved for plan writing is:

`docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md`

Expected reviewed blob:

`14a0419091a88282059b7e4fa345a13f2e91e0d8`

At coordinator review time:

- `main=d3b477db97541d7cd2775e7c42381eb4875de519`
- Root H `=c87dcbeb598ed8df6f1e8f964e5bd42781073a9c`
- admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`
- script blob `=7b681fd60408b39b48f15f148e4247a142865b20`
- Root-H test allocation blob `=2359336adb2e4b0f434a206edc16bcfd1897595f`.

Freshly fetch and verify all of these.

If the spec or script target changed materially, return:

`STATUS=ROOT_H_PLAN_BLOCKED_STALE_TARGET`

and STOP without writing.

## 2. METHOD

Use Superpowers writing-plans methodology.

DeepSeek does not have the ChatGPT plugin. If the local untracked `.agents/skills` mirror exists, read as guidance:

- `using-superpowers`
- `writing-plans`
- `test-driven-development`
- `systematic-debugging`
- `requesting-code-review`
- `verification-before-completion`

Do not track or commit `.agents/**`.

The plan must be detailed enough for a fresh engineer with no hidden context.

Every behavior change must follow:

RED
→ verify RED for intended reason
→ minimal GREEN
→ focused verification
→ bounded commit

No TODOs, no placeholders, no “write tests for the above”.

## 3. PLAN ARTIFACT

Create exactly:

`docs/superpowers/plans/2026-09-25-root-h-workspace-source-authorization-implementation-plan.md`

No other file.

The plan must begin with:

```markdown
# Root H Workspace Source Authorization Implementation Plan

> For agentic workers: REQUIRED SUB-SKILL: use subagent-driven-development or executing-plans; all behavior changes use TDD.

Goal:
Architecture:
Tech Stack:
Spec:
Global Constraints:
Review Focus:
```

The plan itself must state:

```
PLAN_APPROVAL_DOES_NOT_AUTHORIZE_IMPLEMENTATION.
A separate explicit owner implementation authorization is mandatory.
The exact Root-H test-path allocation is ownership only, not write authority.
```

## 4. EXACT FUTURE WRITE SURFACES

Product:

`scripts/verify-workspace.sh`

Test:

`tests/scripts/test_verify_workspace_source_authorization.py`

Nothing else.

The plan may read any needed authority metadata, but implementation steps may write only those two paths.

Do not create:

- helper Python product files;
- new schemas;
- new config;
- new manifests;
- README edits;
- governance files;
- any other test file.

## 5. REQUIRED IMPLEMENTATION ARCHITECTURE

Choose one concrete implementation structure inside the plan.

Preferred bounded structure:

- keep `scripts/verify-workspace.sh` as the single product artifact;
- use small shell functions and/or one embedded Python authority/classification block inside that script;
- use Git plumbing with explicit argv, never shell-evaluated dynamic commands;
- use NUL-delimited path enumeration for tracked/untracked path transport;
- preserve the existing operational CLI exactly:
  `verify-workspace.sh [--require-pushed]`;
- add no authority/ref/root/manifest/freshness CLI option;
- add no environment variable that can change those authority inputs.

### Strong preference: no alternate authority-ref seam

Do **not** add a test-selectable alternate authority ref unless absolutely necessary.

Tests should preferably create temporary Git repositories in which the canonical ref itself exists at:

`execution/execution-portfolio-20260924-v1/bootstrap`

This exercises the same trust-root name used operationally.

If an internal alternate-ref seam is proposed anyway, the plan must justify it and include explicit tests proving argv and environment cannot reach it.

## 6. CLASSIFICATION ORDER MUST BE EXPLICIT

The plan must mechanically freeze this order:

### 6.1 Enumerate separately

Obtain:

- tracked `src` paths;
- non-ignored untracked `src` paths.

Use NUL-safe Git enumeration.

### 6.2 Untracked has absolute precedence

For every untracked path:

```
classification = UNAUTHORIZED
```

immediately.

Do not evaluate baseline membership, post-baseline historical membership, or current write domains for an untracked path.

An untracked path cannot be rescued by:

- having the same string as a baseline path;
- falling in an old/current domain;
- being listed in an observed historical set;
- branch/root identity.

### 6.3 Tracked paths

For tracked paths evaluate:

1. exact frozen baseline historical membership;
2. exact post-baseline observed-path + cited-preimage historical membership;
3. positive CURRENT write authorization for the uniquely resolved current root.

Admitted tracked path:

`AUTHORIZED_HISTORICAL` if historical predicate is true.

Otherwise:

`AUTHORIZED_CURRENT` only if positive current write authority is independently proven.

Otherwise:

`UNAUTHORIZED`.

Do not allow historical presence to create current write authority.

## 7. CURRENT WRITE AUTHORITY RULE

The implementation plan must not invent current authorization.

A current write result requires all of:

1. current branch maps to exactly one root entry;
2. current authority chain positively proves implementation/write authorization for that root **now**;
3. the exact candidate path is inside the positively authorized exact path/domain;
4. no explicit current denial applies.

Explicit:

`implementation_authorized=false`

is a hard denial.

Absent `implementation_authorized` is:

- not false for historical interpretation;
- **not true for current write authority**.

Historical schema-evolution evidence may prove old work was legitimate, but does not grant current writes.

Reservation/allocation/domain strings alone are never enough.

If positive current evidence is insufficient:

no `AUTHORIZED_CURRENT`.

## 8. REQUIRED PLAN TASK DECOMPOSITION

At minimum use these independently reviewable TDD tasks.

### Task 0 — Read-only execution preflight

No files written.

Must check:

- future explicit implementation authorization exists;
- future authorization names exact `AUTHORIZED_IMPLEMENTATION_START_SHA`;
- current Root-H HEAD equals that SHA;
- historical root base `d3b477db...` remains an ancestor;
- approved spec blob equals `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- approved implementation-plan blob equals the later owner-approved plan blob;
- script target blob is still the plan-reviewed baseline unless owner approval explicitly names a later reviewed blob;
- exact test allocation is remotely durable;
- worktree clean;
- no unauthorized path writes present.

The future implementation authorization will name the exact final plan blob and start SHA. Do not invent them now.

### Task 1 — RED operational trust-root / authority integrity tests

Create the single test file.

Use temporary Git repositories and generated synthetic authority records only.

Must include concrete test bodies/skeletons for:

- canonical bootstrap/admin ref missing -> DENY;
- caller passes `--authority-ref` -> usage failure / no such surface;
- forged environment variables such as `AUTHORITY_REF`, `ROOT_ID`, `AUTHORITY_MANIFEST`, `REMOTE_FRESHNESS` cannot redirect authority;
- base-normalization record blob mismatch -> DENY;
- amendment blob mismatch -> DENY;
- amendment-to-base link mismatch -> DENY;
- unsupported schema or record type -> DENY;
- empty derived authority set -> DENY;
- exact resolved local admin commit is reported;
- `REMOTE_FRESHNESS=NOT_OBSERVED` is reported.

No network.

Temporary repositories should create the literal canonical ref rather than injecting another ref.

### Task 2 — Minimal authority resolver GREEN

Modify only `scripts/verify-workspace.sh`.

Plan concrete implementation for:

- frozen canonical admin ref name;
- local `rev-parse <ref>^{commit}`;
- manifest resolution from that exact commit;
- manifest-declared base record path/blob verification;
- manifest-listed amendment path/blob verification;
- amendment/base-link verification;
- supported schema/type gates;
- exact consumed digest reporting.

Do not embed mutable authorization facts or a manually maintained grant table.

No network/fetch inside the verifier.

### Task 3 — RED baseline and historical-presence tests

Add to the same test file.

Concrete cases:

- exact frozen baseline tracked path -> `AUTHORIZED_HISTORICAL`;
- tracked path absent from baseline/observed sources -> not historical;
- exact post-baseline observed path + valid cited blob/pointer/domain -> `AUTHORIZED_HISTORICAL`;
- tracked file inside old broad domain but absent from exact observed set -> `UNAUTHORIZED` unless independently current-authorized;
- cited exact blob remains valid while branch-relative path has advanced -> exact cited blob is consumed;
- cited blob missing -> DENY;
- JSON pointer/value mismatch -> DENY;
- baseline subtree missing -> DENY;
- baseline path count mismatch -> DENY;
- tree-relative listing digest mismatch -> DENY;
- repo-relative listing digest mismatch -> DENY;
- unsupported baseline membership semantics / wildcard future grant -> DENY.

### Task 4 — RED untracked + current-root/current-write tests

Add to same test file.

Concrete cases:

- untracked path with a baseline path name -> `UNAUTHORIZED`;
- untracked path inside historically cited domain -> `UNAUTHORIZED`;
- untracked path inside currently authorized domain -> `UNAUTHORIZED`;
- unique branch→root mapping + explicit positive current authorization + matching path/domain -> `AUTHORIZED_CURRENT`;
- explicit `implementation_authorized=false` -> no current authority;
- absent implementation-authorized field without a separate positive current preimage -> no current authority;
- reservation-only path -> no current authority;
- allocation-only path -> no current authority;
- zero root match -> no current authority;
- ambiguous root match -> no current authority;
- canonical `main` -> no active current-root authority.

Use synthetic owner/admin records shaped like the real supported records; do not invent a permissive schema.

### Task 5 — Minimal classifier/enumeration GREEN

Modify only the script.

Must concretely implement:

- tracked enumeration using NUL-safe Git output;
- untracked non-ignored enumeration using NUL-safe Git output;
- deterministic ordering;
- untracked-denial precedence;
- exact baseline membership;
- exact observed historical membership;
- positive cited-domain verification;
- unique branch/root mapping;
- positive current-write chain;
- per-path classifications;
- aggregate PASS/FAIL;
- report every unauthorized path, not first only.

Do not use `find ... -print -quit`.

### Task 6 — RED deterministic complete-scan / hostile-name tests

Same test file.

Must include:

- two unauthorized paths -> both reported in deterministic order;
- filenames containing spaces;
- newline;
- glob metacharacters;
- leading dash;
- tracked deletion/index case;
- mixed tracked + untracked paths;
- no shell word splitting/glob bypass;
- no silent truncation.

Require a stable safe representation in output for hostile filenames, for example a quoted/escaped representation that is deterministic and unambiguous.

### Task 7 — Operational CLI and unrelated-check preservation

Tests plus focused verification.

Must prove:

- accepted CLI remains only no args or `--require-pushed`;
- arbitrary new authority/root/freshness flags are rejected;
- source-boundary implementation does not change semantics of branch/main, reference-pack, env, secret, gh/network, lifecycle, or other independent checks;
- running the real current verifier after implementation may still fail for unrelated pre-existing reasons;
- no task attempts to engineer overall EXIT 0;
- no network is required by the source-authority resolver.

Use current script blob `7b681fd6...` as the read-only semantic baseline for unrelated sections.

### Task 8 — Full verification, code review, completion gates

No new product/test files.

Require:

- focused new test file;
- shell syntax check;
- full relevant test suite;
- real `bash scripts/verify-workspace.sh` execution with exact observed output;
- exact changed-path audit;
- no network/provider/model/protected media;
- requesting-code-review before integration;
- verification-before-completion;
- remote durability verification;
- no merge to main;
- no Gate promotion.

## 9. TEMPORARY-REPOSITORY TEST HARNESS REQUIREMENTS

The plan must show actual helper code or sufficiently concrete executable skeletons for a Python pytest harness that can:

- initialize a temp Git repository;
- configure local author identity;
- create/commit synthetic `src` trees;
- create synthetic admin authority JSON;
- create the canonical bootstrap ref locally;
- create root branches with controlled names;
- create tracked and untracked paths;
- copy the current script-under-test into `scripts/verify-workspace.sh`;
- invoke the operational script without adding authority CLI/env switches;
- prevent real `gh` network activity, e.g. with a local deterministic shim or controlled PATH;
- capture stdout/stderr and parse only stable source-authorization report lines;
- preserve unrelated failures as unrelated rather than requiring exit 0.

The harness must not require dependency downloads.

## 10. REPORTING CONTRACT IN THE PLAN

Freeze stable source-boundary report content sufficient for tests and audit.

At minimum include:

- resolved admin commit SHA;
- consumed base record blob SHA;
- each consumed amendment blob SHA;
- frozen tree identity;
- `CURRENT_ROOT_IDENTITY=<...>`;
- `REMOTE_FRESHNESS=NOT_OBSERVED`;
- one deterministic per-path classification line;
- aggregate source-boundary PASS/FAIL and unauthorized count.

Choose a safe deterministic escaping/encoding for path text so newline/leading-dash/glob names cannot corrupt report structure.

Do not create a new JSON artifact or schema.

## 11. REVIEW FOCUS

The plan's Review Focus must explicitly cover at least:

1. forged local trust input;
2. stale/mismatched digest chain;
3. broad historical-domain future grant;
4. untracked path accidentally rescued by another predicate;
5. absent current-authorization field misread as allow;
6. ambiguous root mapping;
7. hostile filename output/parsing;
8. first-hit truncation;
9. unsupported future authority schema;
10. unrelated verifier behavior accidentally changed.

Each Review Focus item must map to a concrete task/test.

## 12. SELF-REVIEW

Before commit, mechanically verify:

- every frozen spec §17 adversarial case maps to a named test or justified verification step;
- untracked precedence is explicit;
- current authority is positive-proof only;
- no authority-ref/root-id/freshness injection input exists;
- no helper product file is proposed;
- only two implementation paths appear as writable;
- exact test allocation is cited;
- future unknown schema fails closed;
- no implementation authority is inferred;
- no placeholder/TODO remains;
- all shell/Python skeletons parse where applicable;
- `git diff --check`;
- changed path is exactly the plan file.

## 13. COMMIT / PUSH

If the plan passes self-review:

- commit only the plan file on Root H;
- push normally;
- never force push;
- re-read remote plan and spec blobs;
- verify spec blob remains `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- verify script/product/test/main are untouched.

STOP after plan writing.

## 14. REQUIRED TERMINAL OUTPUT

Return:

```
STATUS=ROOT_H_IMPLEMENTATION_PLAN_READY_FOR_OWNER_REVIEW

CURRENT_MAIN_SHA=
START_ROOT_H_SHA=
FINAL_REMOTE_ROOT_H_SHA=
CURRENT_ADMIN_SHA=
CURRENT_SCRIPT_BLOB=

SPEC_BLOB_SHA=14a0419091a88282059b7e4fa345a13f2e91e0d8

PLAN_PATH=docs/superpowers/plans/2026-09-25-root-h-workspace-source-authorization-implementation-plan.md
PLAN_BLOB_SHA=

UNTRACKED_PRECEDENCE=EXPLICIT
CURRENT_WRITE_POSITIVE_PROOF_ONLY=YES
ALTERNATE_AUTHORITY_REF_SEAM=
EXACT_IMPLEMENTATION_PATHS=2

SPEC_STATUS=APPROVED
PLAN_STATUS=READY_FOR_OWNER_REVIEW
IMPLEMENTATION_AUTHORIZED=false

PLAN_SELF_REVIEW_COVERAGE=
CODE_BLOCK_PARSE_CHECK=
CHANGED_PATHS=
REMOTE_DURABILITY_VERIFIED=YES/NO

PRODUCT_OR_TEST_PATHS_MUTATED=NO
SPEC_MUTATED=NO
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
GATE_PROMOTION=NONE

OPEN_PROBLEMS=
NEXT_SAFE_ACTION=
```

Expected next safe action:

- owner/coordinator reviews the detailed plan;
- only after plan approval may a separate explicit implementation authorization name:
  - exact final Root-H start SHA;
  - exact approved spec blob;
  - exact approved plan blob;
  - exact authorized product/test write surfaces.

STOP.
