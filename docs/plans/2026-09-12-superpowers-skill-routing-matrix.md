# Superpowers Skill Routing Matrix for Controller Tasks

**Status:** planning-only process contract draft.  
**Branch:** `planning/superpowers-orchestration-v2`  
**Parent audit:** `docs/audits/2026-09-12-superpowers-brainstorming-six-cycle-refinement.md`

This document defines **when** each Superpowers skill belongs in future controller/task execution. It intentionally avoids the anti-pattern of putting every skill at the top of every Goal.

The rule is: **invoke the skill whose trigger matches the current phase.** Project-specific authority remains in repository specs/instructions/task packets.

---

## 1. Global entry rule

Every fresh Codex controller session begins with:

**REQUIRED:** `superpowers:using-superpowers`

The controller then routes by task state rather than loading an indiscriminate stack of skills.

Task packet fields controlling routing:

```text
design_state = APPROVED | NEEDS_BRAINSTORMING
plan_state = READY | NEEDS_WRITING_PLAN
execution_topology = PARALLEL_FRONTIER | SINGLE_PACKET_SDD | INLINE_PLAN
authorization_state = AUTHORIZED | PLANNING_ONLY | OUTCOME_GATED | FORBIDDEN
behavior_change = true | false
```

---

## 2. Planning/design skills

| Situation | Required skill | Output | Hard stop |
|---|---|---|---|
| New subsystem, changed architecture, new shared interface, changed gate semantics | `superpowers:brainstorming` | approved design/spec | no implementation before design approval |
| Approved design but no executable implementation plan | `superpowers:writing-plans` | exact plan with files/interfaces/tests | no code in the planning run |
| Feasibility probe only, no retained code | `superpowers:brainstorming` Spike path | recommendation | throwaway probe only |
| Existing narrow flow, bounded change | `superpowers:brainstorming` Bounded path | short approved design | implementation only after approval |

### Project rule

Do **not** rerun brainstorming for a mechanical implementation task whose design is already frozen by an approved spec/plan. Reopen brainstorming only when implementation reveals an actual design ambiguity or architecture defect.

---

## 3. Execution workspace skill

Before any controller or candidate writer changes code:

**REQUIRED:** `superpowers:using-git-worktrees`

Project-specific additions:

- Portfolio Integrator prepares/assigns controller worktrees before multi-controller execution.
- Controllers prepare isolated child worktrees/branches according to the repository lane protocol.
- No controller or child may perform implementation directly on canonical `main`.
- Controller and child mutable temp/cache/output roots must also be isolated; Git isolation alone is insufficient.

---

## 4. Scheduler choice — mutually exclusive primary execution modes

The controller must select one primary topology for a work unit.

### A. `PARALLEL_FRONTIER`

Use **`superpowers:dispatching-parallel-agents`** when:

- two or more task packets are independently understandable;
- their candidate write paths do not overlap;
- their required mutable resources are disjoint or separately leased;
- no task requires output from another unfinished task;
- a shared interface they consume is already frozen.

This is the default for the user's desired rolling-frontier high-throughput mode.

Project protocol adds:

- continuous refill rather than one coarse wave;
- exact base SHA/epoch for every lane;
- `dependency_paths` + `write_paths` + resource leases;
- stale-base intersection checks;
- integration backpressure;
- immediate durable handoff + closure.

### B. `SINGLE_PACKET_SDD`

Use **`superpowers:subagent-driven-development`** when:

- the controller currently has one implementation packet worth executing;
- the packet benefits from fresh implementer + task reviewer iterations;
- its tasks are sufficiently coupled that concurrent candidate writers would create conflicts;
- the goal is high-quality focused execution rather than frontier saturation.

Important: do **not** invoke SDD as the global scheduler while also telling it to dispatch multiple implementation writers in parallel. Its native implementation loop is serial at the writer level.

Repository rules may reuse SDD's task-brief/report/ledger/review principles without claiming to run the SDD workflow itself.

### C. `INLINE_PLAN`

Use **`superpowers:executing-plans`** only when:

- subagents are unavailable or intentionally not used;
- the plan is executed in one isolated session;
- human checkpoint semantics are acceptable.

This is a fallback, not the preferred mode for the current project.

---

## 5. Behavior-changing implementation skill

For every new feature, bug fix, refactor, or behavior change:

**REQUIRED:** `superpowers:test-driven-development`

Controller task packets must contain actual executable evidence slots:

```text
RED_COMMAND
EXPECTED_RED_REASON
GREEN_COMMAND
REGRESSION_COMMAND
TDD_RECEIPT_PATH
```

Rules:

- observed RED must precede production behavior;
- RED must fail for the intended missing/incorrect behavior, not for setup mistakes;
- minimal GREEN implementation only;
- refactor only after GREEN;
- every behavior-changing lane persists the exact commands/results in its durable memo.

Pure documentation/planning records do not require implementation TDD. New custom skills do require the separate skill-TDD process from `writing-skills`.

---

## 6. Failure/debugging skill

On any unexpected test failure, build failure, integration failure, runtime mismatch, performance anomaly, or unexplained behavior:

**REQUIRED before proposing a fix:** `superpowers:systematic-debugging`

Task/controller ledger must capture:

```text
symptom
reproduction
recent_relevant_changes
evidence_at_boundaries
root_cause_hypothesis
minimal_hypothesis_test
confirmed_root_cause
```

No speculative fix stacking. After three failed fix hypotheses, treat the issue as a possible architecture defect and route back to brainstorming/design review rather than trying a fourth blind patch.

---

## 7. Review skills

### Requesting review

After an independently reviewable candidate slice is integrated into a controller branch:

**REQUIRED:** `superpowers:requesting-code-review`

The reviewer receives precise requirements + immutable base/head SHAs, not session history.

Under rolling frontier, review may start while unrelated writers continue.

### Receiving review

Before implementing reviewer suggestions:

**REQUIRED:** `superpowers:receiving-code-review`

Rules:

- verify feedback against actual code/spec;
- do not blindly implement external reviewer suggestions;
- resolve ambiguity before partial implementation;
- prioritize security/blocking findings;
- test fixes individually;
- preserve reasoned rejection when feedback conflicts with authority or is technically wrong.

### Review generation budget

Repository bounded-convergence rules continue to control total review/remediation generations. Superpowers review does not authorize infinite review loops.

---

## 8. Completion/verification skill

Before any claim such as:

- task complete;
- tests pass;
- controller milestone ready;
- gate maturity reached;
- backup verified;
- repository synchronized;

**REQUIRED:** `superpowers:verification-before-completion`

Every claim must name and freshly execute the command/check that proves it.

Controller milestone receipts must distinguish:

```text
OBSERVED_PASS
OBSERVED_FAIL
NOT_OBSERVED
BLOCKED_AUTHORIZATION
BLOCKED_OUTCOME_GATE
```

No positive status is inferred from a child report alone.

---

## 9. Branch completion skill

`superpowers:finishing-a-development-branch` is **not automatically invoked by every Gate controller**.

Reason: that skill correctly treats branch integration as a human decision, but in the multi-controller topology a Gate controller is not allowed to decide whether its branch enters canonical `main`.

Use it only when the actor actually owns the integration choice, for example:

- a human-directed final feature branch;
- a Portfolio Integrator session at a user-approved final integration boundary;
- a standalone non-controller task whose branch is ready for merge/PR/keep decision.

Gate controllers instead publish an immutable milestone SHA and receipt to the Portfolio Integrator.

---

## 10. Skill-authoring route

If a future orchestration failure suggests a new custom skill:

1. **REQUIRED:** `superpowers:brainstorming` — confirm the skill is actually a reusable technique/pattern and not project-specific convention.
2. **REQUIRED BACKGROUND:** `superpowers:test-driven-development`.
3. **REQUIRED:** `superpowers:writing-skills`.
4. Run baseline pressure scenarios **without** the skill.
5. Record exact failures/rationalizations.
6. Write the minimal skill.
7. Run the same scenarios **with** the skill.
8. Refactor only to close observed loopholes.
9. Do not author the next skill until the current one is tested and deployed or rejected.

No Gate-specific custom skill is currently approved for creation.

---

## 11. Phase-to-skill quick map

| Phase | Primary skill(s) | Notes |
|---|---|---|
| Architectural design | `using-superpowers` → `brainstorming` | approval gate before implementation |
| Implementation-plan authoring | `writing-plans` | after design approval |
| Workspace isolation | `using-git-worktrees` | controller + child isolation |
| Multiple independent packets | `dispatching-parallel-agents` | rolling frontier primary scheduler |
| One focused packet | `subagent-driven-development` | serial writer/reviewer loop |
| No-subagent plan execution | `executing-plans` | fallback |
| Feature/bug/refactor | `test-driven-development` | RED→GREEN→REFACTOR |
| Unexpected failure | `systematic-debugging` | root cause before fix |
| Candidate slice ready | `requesting-code-review` | fresh scoped reviewer |
| Review received | `receiving-code-review` | verify before change |
| Any success/completion claim | `verification-before-completion` | fresh evidence |
| Final branch integration owned by actor | `finishing-a-development-branch` | not controller auto-merge |
| Creating/editing a reusable skill | `writing-skills` (+ TDD background) | pressure-test first |

---

## 12. Explicit anti-patterns

Future controller Goals must not:

- paste every Superpowers skill into the first paragraph “just in case”;
- tell `subagent-driven-development` both to follow its serial writer loop and to run many concurrent candidate writers;
- invoke brainstorming for already-frozen mechanical work solely as ceremony;
- use a skill to override repository authorization;
- encode Gate-specific architecture in a skill when a spec/task packet is the actual authority;
- claim completion because an agent said “done”;
- create a new custom skill without baseline failure evidence;
- use `finishing-a-development-branch` to let a controller merge itself into canonical `main`.

---

## 13. Final routing rule

The controller prompt should be compact:

> Read the task packet. Invoke `using-superpowers`. Route into only the Superpowers skills whose trigger applies to the packet's current lifecycle state. Repository authority and task-packet fields control scope; skills control method. When two or more authorized task packets are independent and ownership-safe, `dispatching-parallel-agents` plus the repository rolling-frontier protocol is the concurrency engine. When work is one focused coupled packet, use `subagent-driven-development`. Never bypass design, TDD, debugging, review, or verification gates merely to increase agent utilization.
