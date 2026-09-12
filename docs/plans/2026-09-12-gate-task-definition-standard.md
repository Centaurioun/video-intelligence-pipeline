# Future Gate Controller Task Definition Standard

**Status:** planning-only template. No Gate 1–3 authorization is implied. This standard exists so future Codex controllers receive precise, durable, reviewable jobs instead of broad prose Goals.

## 1. Why a task standard is needed

A controller Goal such as “finish Gate 1 as far as possible” is useful as a mission but insufficient as an execution contract. Continuous parallelism needs nodes small enough to schedule safely, review independently, and persist without forcing every child to reread the entire gate specification.

Every future controller therefore consumes a **task catalog** whose nodes use the contract below.

## 2. Required task record

Each task file/section must define these fields explicitly:

```yaml
task_id: Gx-NN
name: <short descriptive name>
gate_or_domain: G0 | G1 | G2 | G3 | SHARED | PORTFOLIO
maturity_from: M0 | M1 | M2 | M3 | M4 | M5
maturity_target: M1 | M2 | M3 | M4 | M5
authorization_state: AUTHORIZED | AUTHORIZATION_GATED
outcome_state: READY | OUTCOME_GATED
priority_class: CRITICAL_PATH | BLOCKER | IMPLEMENTATION | TEST_REVIEW | PREPARATORY
base_requirements:
  - <spec/plan/decision paths>
depends_on:
  - <task ids or shared-contract epochs>
dependency_paths:
  - <exact repo paths read as binding inputs>
write_paths:
  - <exclusive exact paths or path prefixes>
shared_contracts_consumed:
  - <contract>@<epoch>
shared_contracts_proposed:
  - <contract change request, normally empty>
required_skills:
  - <triggered Superpowers skill names>
review_scope:
  - <questions a fresh reviewer must answer>
verification_commands:
  - <exact command + expected result>
stop_conditions:
  - <named blockers>
receipt_path: <durable repo path>
```

`write_paths` are exclusive among active candidate writers. `dependency_paths` may overlap but make stale-base revalidation possible.

## 3. Task body sections

After metadata, every task contains these sections.

### A. Goal

One sentence describing the independently testable deliverable.

### B. Authority and non-goals

State exactly what authorizes the task and what the task may not do. Later-gate tasks must explicitly say whether they are reversible preparation or actual gate execution.

### C. Interfaces

List exact consumed/produced interfaces, types, artifact paths, schema versions, and shared-contract epochs. Do not use “same as above” or “appropriate fields.”

### D. Files and ownership

List exact create/modify/test paths. If two files are always changed as one invariant, keep them in the same task rather than manufacturing parallelism.

### E. Skill routing

Do not paste all Superpowers skill names indiscriminately. Use phase triggers, for example:

```text
- using-superpowers: controller/session start
- brainstorming: only if this task needs a new shared interface or design not frozen by authority
- writing-plans: only if this approved design still needs implementation decomposition
- dispatching-parallel-agents: when 2+ independent ownership domains inside this controller become ready
- test-driven-development: every behavior change
- systematic-debugging: unexpected failure before remediation
- requesting-code-review: task/milestone review
- receiving-code-review: before accepting reviewer suggestions
- verification-before-completion: before COMPLETE/PASS claim
```

If `subagent-driven-development` is used, the task must state that it is an intentionally serial subplan. It must never silently become the controller scheduler for independent writers.

### F. TDD steps

Every behavior-changing task must contain literal RED/GREEN/REFACTOR commands. Example shape:

```text
RED
1. Add <exact test>.
2. Run <exact command>.
3. Expected failure: <specific reason tied to missing behavior>.

GREEN
4. Implement only <bounded behavior>.
5. Run <exact focused command>; expected PASS.

REFACTOR/REGRESSION
6. Perform only behavior-preserving cleanup required by the task.
7. Run <focused + relevant regression commands>; expected PASS.
```

Tests written in another parallel lane are allowed only if the interface they assert is already frozen.

### G. Handoff/receipt contract

A completed task publishes a compact durable receipt:

```text
TASK_ID
STATUS
BASE_SHA
HEAD_SHA
BASE_SHARED_CONTRACT_EPOCHS
CHANGED_PATHS
DEPENDENCY_PATHS
RED_EVIDENCE
GREEN_EVIDENCE
REGRESSION_EVIDENCE
REVIEW_VERDICT
OPEN_FINDINGS
BLOCKERS
RECEIPT_PATH
```

A chat message is not the durable receipt.

## 4. Task-size rule

A task is the smallest unit that:

- has one coherent ownership surface;
- can run its own test cycle;
- can be accepted/rejected without invalidating unrelated neighbor tasks;
- deserves a fresh review gate;
- is large enough that a commit/receipt is meaningful.

Do not create tasks merely to increase task count.

### Too large

“Build the Gate-1 benchmark system.”

### Too small

“Add one import,” followed by a separate task to call it.

### Appropriate

“Implement provider-neutral benchmark-arm descriptor validation and its valid/invalid synthetic oracles.”

## 5. Controller-level DAG rule

The controller must derive a DAG from exact task records. A node is ready only when:

```text
authorization_state == AUTHORIZED
AND outcome_state == READY
AND all depends_on nodes/epochs satisfied
AND write_paths do not conflict with an active writer
AND required shared-contract epochs match
```

A ready node should be scheduled immediately unless integration backpressure/resource governance says otherwise.

## 6. Controller milestone rule

Controllers do not need to wait for an entire gate to complete before publishing a milestone. Publish after any coherent maturity transition or integration boundary that is useful to the portfolio.

Examples:

- `Gate1 M1_CONTRACTED`
- `Gate3 M3_SYNTHETIC_READY`
- `Gate0 residual blockers closed`

Milestones are immutable SHAs with receipts. A moving branch head is never a milestone identity.

## 7. Stop conditions

A controller stops its affected frontier, preserving completed unrelated work, when:

- work requires authorization not granted;
- work requires predecessor empirical evidence not yet available;
- an irreversible/destructive/security-sensitive action requires human approval;
- a shared-contract ambiguity makes all forward paths speculative;
- bounded remediation/certification budget is exhausted;
- exact environment/tool prerequisite cannot be satisfied within authority.

It does **not** stop merely because one unrelated child is blocked.

## 8. Reporting states

Every task/controller uses explicit states:

```text
PLANNED
READY
ACTIVE
HANDOFF_READY
INTEGRATED
COMPLETE
BLOCKED
AUTHORIZATION_GATED
OUTCOME_GATED
STALE_REVALIDATION_REQUIRED
PARKED
REJECTED
```

No vague “mostly done” state is used as an execution dependency.

## 9. Design rule for later task catalog finalization

The existing preliminary Gate 0/1/2/3 task catalog on the planning branch is intentionally coarse. After Issue #12 is terminal, each retained task must be rewritten to this standard against actual canonical code, paths, tests, and remaining blockers before it is handed to a Codex controller.
