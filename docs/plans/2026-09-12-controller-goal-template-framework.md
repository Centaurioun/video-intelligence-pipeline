# Future Codex Controller Goal Template Framework

**Status:** DRAFT / planning-only. This is not a prompt to execute now. Exact Goals are generated only after Issue #12 is terminal, the planning branch is reconciled, the user approves the final design, and controller task catalogs are rewritten against actual canonical state.

## 1. Purpose

Future controller Goals should be short enough to keep context clean but explicit enough that each Codex instance knows:

- its authority and branch;
- its task catalog and maturity target;
- which Superpowers skill applies at which phase;
- how to use children in a rolling frontier;
- how to report immutable milestones;
- what must stop the controller;
- what it may never integrate itself.

The detailed implementation requirements live in task files, not repeated verbatim in every child prompt.

## 2. Controller Goal sections

Every Goal uses the following order.

### Section A — identity and authority

```text
CONTROLLER_ID=<id>
SCOPE=<gate/domain>
CONTROLLER_BRANCH=<branch>
EXPECTED_BASE_MAIN_SHA=<sha>
TASK_CATALOG=<path>
SHARED_CONTRACT_REGISTRY=<path>
MAX_LOCAL_CHILD_BUDGET=<n>
GLOBAL_PILOT_STAGE=P0|P1|P2
```

State exact authorized maturity ceiling and forbidden work.

### Section B — start/recovery gate

Controller must:

1. verify it is in the assigned independent clone/workspace and never canonical main;
2. fetch without force/destructive reset;
3. verify exact base SHA/branch;
4. verify toolchain/environment receipt;
5. recover existing controller ledger if resuming;
6. read only governing authority/task/shared-contract files needed for this controller;
7. record startup receipt before spawning children.

### Section C — Superpowers skill routing

Use a trigger block rather than a flat list:

```text
Begin with superpowers:using-superpowers.

Use superpowers:brainstorming ONLY when a task requires a new architecture/shared interface/behavior not already approved. If triggered, stop that implementation path at the design approval gate; continue unrelated authorized work if safe.

Use superpowers:writing-plans only when an approved design lacks an executable task plan.

Use superpowers:dispatching-parallel-agents for 2+ independent ready ownership domains. This plus the repository rolling-frontier contract is the controller-level scheduler.

Do not use superpowers:subagent-driven-development as the controller-level scheduler when multiple independent candidate writers are ready. It may govern an explicitly serial subplan only.

Use superpowers:test-driven-development for every behavior change.

Use superpowers:systematic-debugging before proposing fixes for unexpected failures.

Use superpowers:requesting-code-review when a task/milestone slice is reviewable. Process findings with superpowers:receiving-code-review.

Use superpowers:verification-before-completion before any COMPLETE/PASS/maturity/milestone claim.
```

Repository child model policy overrides generic SDD model-routing advice unless the user changes it: verified Luna Medium for every delegated child.

### Section D — rolling frontier

```text
loop:
  ingest completed child handoffs
  verify durable evidence
  disposition + close/inactivate child
  integrate controller-local candidates when safe
  run focused verification
  publish reviewable slice/reviewer
  recompute task DAG
  apply backpressure/resource limits
  refill every useful ready slot
```

Never wait for a nominal wave if completed work safely unlocks another task.

### Section E — task dispatch contract

Each child receives only:

- one task/brief path;
- exact base SHA;
- explicit worktree/branch;
- dependency paths;
- exclusive write paths or REVIEW_ONLY;
- shared contract epochs consumed;
- exact test/toolchain command context;
- lane report path;
- compact handoff contract.

Do not paste controller history into child prompts.

### Section F — controller-local integration

Controller may integrate accepted child work only to its own controller branch. Before accepting a stale-base child candidate:

1. compare controller-branch changes since child base against its dependency/write paths;
2. compare consumed shared-contract epochs;
3. if relevant intersection/epoch change exists, mark `STALE_REVALIDATION_REQUIRED` rather than blind cherry-pick.

### Section G — milestone publication

Publish milestone when a coherent task set/maturity transition is verified.

Milestone receipt:

```text
CONTROLLER_ID
CONTROLLER_BRANCH
BASE_MAIN_SHA
MILESTONE_SHA
MILESTONE_NAME
MATURITY_STATE
TASKS_COMPLETE
TASKS_BLOCKED
AUTHORIZATION_GATED
OUTCOME_GATED
SHARED_CONTRACT_EPOCHS
CHANGED_PATHS
VERIFICATION_EVIDENCE
REVIEW_EVIDENCE
LEDGER_PATH
```

Push controller branch normally if remote milestone durability is required. Never force-push a published milestone behind history.

### Section H — stop rules

Stop only the affected frontier/task when:

- explicit authorization missing;
- outcome evidence missing;
- destructive/security/external side effect needs user decision;
- shared contract design ambiguity requires brainstorming/approval;
- exact toolchain prerequisite unavailable;
- bounded remediation exhausted.

Continue unrelated authorized ready work when safe.

The entire controller ends when:

- target maturity ceiling reached;
- all remaining work is authorization/outcome gated;
- no safe ready work remains;
- unrecoverable systemic blocker affects the full controller.

### Section I — final controller handoff

Controller never claims canonical integration. End with:

```text
CONTROLLER_VERDICT=<MILESTONE_READY | PARTIAL_READY | NEEDS_WORK | BLOCKED>
MILESTONE_SHA=<sha or NONE>
MATURITY_REACHED=<state>
LEDGER=<path>
PORTFOLIO_INTEGRATION_REQUIRED=YES
```

## 3. Child-lane Goal skill block

Child tasks do not need every Superpowers skill loaded. Use minimum applicable set.

### Mechanical implementation child

```text
using-superpowers
test-driven-development
systematic-debugging if failure occurs
verification-before-completion
```

Review is performed by a separate reviewer dispatched by controller.

### Review-only child

```text
using-superpowers
requesting-code-review reviewer contract / review rubric as supplied
```

When its findings return to controller, controller uses `receiving-code-review` discipline.

### Architecture/design child

Normally not a candidate-code lane. If a genuine design gap is discovered:

```text
brainstorming
```

with the approval gate preserved.

### Serial complex subplan

May explicitly use:

```text
subagent-driven-development
```

only after controller records why parallel candidate writers are not safe for that subplan.

## 4. Portfolio Integrator Goal differs from controllers

Portfolio Integrator is not another gate writer. Its Goal emphasizes:

- canonical sync;
- controller milestone fetch;
- receipts/shared epochs/authorization validation;
- stale-base checks;
- independent verification;
- portfolio review/certification;
- canonical integration only after acceptance;
- global pilot metrics/backpressure;
- backup/freeze integrity.

If integration exposes a substantive implementation defect, route a new remediation task to a controller. Do not turn main into a patch scratchpad.

## 5. Goal-generation rule

Do not manually compose future Goals from memory. Once task catalogs are finalized, generate each Goal from:

```text
controller identity
approved maturity ceiling
task catalog paths
shared-contract registry
current canonical SHA
toolchain receipt
pilot concurrency stage
current authorization matrix
```

Then self-review for:

- stale SHA/path references;
- accidental Gate 1–3 authorization;
- skill conflicts;
- duplicated task requirements;
- missing stop conditions;
- missing controller/portfolio separation.

## 6. Not ready for use yet

This framework intentionally contains placeholders such as `<sha>` because it is a **template design**, not an executable implementation plan. The final controller Goals must contain literal values and no placeholders before execution.
