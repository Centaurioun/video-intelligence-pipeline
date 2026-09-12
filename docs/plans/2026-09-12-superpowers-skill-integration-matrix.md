# Superpowers Skill Integration Matrix for Future Controllers

**Status:** planning-only. This document defines how future Codex controller prompts should route work through Superpowers skills without accidentally re-serializing the project or reopening settled architecture.

## 1. Governing principle

Superpowers skills are not a flat checklist to invoke all at once. Each skill has a trigger and a phase. Future controller prompts should state **when** a skill becomes mandatory and when it is deliberately not the governing primitive.

User/project instructions remain authoritative. Current repository policy requires verified Luna Medium children and permits independent parallel lanes with exclusive ownership; where a generic skill assumes a different topology, the project contract controls and the conflict must be explicit rather than hidden.

## 2. Skill-by-phase matrix

| Phase / trigger | Skill | Required behavior | Controller note |
|---|---|---|---|
| Start of a controller/session | `superpowers:using-superpowers` | inspect applicable skills before action | always first process check |
| New architecture, new subsystem, shared-interface change, or behavior not already approved | `superpowers:brainstorming` | classify, understand context, compare approaches, obtain design approval before implementation | **not** for routine execution of an already approved task plan |
| Approved architectural design needs executable tasks | `superpowers:writing-plans` | produce bite-sized, exact-file, interface-explicit, TDD-shaped tasks | one plan per coherent subsystem/controller scope |
| Implementation workspace needs isolation | `superpowers:using-git-worktrees` | detect existing isolation first; create only when needed; verify clean baseline | do not create phantom/nested worktrees if Codex already isolated the controller |
| Two or more independent ownership/problem domains exist | `superpowers:dispatching-parallel-agents` | dispatch one focused agent per genuinely independent domain concurrently | **primary concurrency skill at controller level** |
| One intentionally serial plan/task is executed through fresh implementer/reviewer loops | `superpowers:subagent-driven-development` | use briefs, report files, ledgers, reviews, bounded fixes | do not use as top-level scheduler when multiple independent candidate writers should run concurrently; current skill explicitly serializes implementers |
| Any new feature, bug fix, refactor, behavior change | `superpowers:test-driven-development` | RED → verify RED → minimal GREEN → verify GREEN → REFACTOR/regression | exact test evidence belongs in lane/controller receipts |
| Unexpected bug/test/build/integration/performance behavior | `superpowers:systematic-debugging` | root-cause investigation before fix; one hypothesis/change at a time | invoked before remediation, not after speculative fixes accumulate |
| Task/milestone implementation is reviewable | `superpowers:requesting-code-review` | fresh scoped reviewer with exact requirements and diff/review package | rolling review may overlap unrelated work |
| Reviewer returns findings | `superpowers:receiving-code-review` | verify technical correctness against code/spec before acting; push back when wrong | prevents blind reviewer-driven drift |
| About to claim task/milestone/gate completion or pass | `superpowers:verification-before-completion` | fresh commands/evidence before status claims | required at child, controller, and portfolio acceptance levels |
| Implementation branch is truly at final human integration decision | `superpowers:finishing-a-development-branch` | full verification then user chooses merge/PR/keep | normally Portfolio Integrator/final project boundary, not routine controller milestone handoff |
| No subagent execution path is available but a written plan exists | `superpowers:executing-plans` | execute written plan directly with checkpoints | fallback only; subagents are available in this project |
| Creating/editing a reusable skill | `superpowers:writing-skills` | pressure-test baseline failure first; skill TDD; minimal reusable guidance | project-specific conventions usually stay in instructions/playbooks instead |

## 3. Critical conflict: SDD vs repository parallel writers

The current `subagent-driven-development` skill includes a hard instruction to **never dispatch multiple implementation subagents in parallel**. That is appropriate for its own serial task loop, but incompatible with this repository's deliberate parallel-first candidate writers when ownership is disjoint.

Future Goals must avoid ambiguous wording such as:

```text
Use subagent-driven-development and maximize parallel implementation.
```

because the skill contains mutually constraining instructions.

Use this routing instead:

```text
CONTROLLER LEVEL
  dispatching-parallel-agents
  + repository rolling-frontier protocol
  + exclusive write ownership

TASK/LANE LEVEL
  TDD
  systematic-debugging when needed
  scoped review

OPTIONAL SERIAL SUBPLAN
  subagent-driven-development
  only when the subplan is intentionally one-implementer-at-a-time
```

Useful SDD mechanics may be reused by the repository process without declaring SDD as the scheduler: task briefs, report files, review packages, durable progress ledgers, scoped fix reports, and final broad review.

## 4. Brainstorming trigger matrix

Use `brainstorming` only when at least one predicate is true:

- the task introduces a new subsystem;
- it changes an interface consumed by another gate/controller;
- it changes product behavior not already frozen in the governing spec;
- multiple technically valid architecture approaches remain;
- three debugging attempts point to an architectural defect;
- the governing plan is so incomplete that implementation would require guessing.

Do **not** invoke brainstorming merely because:

- a mechanical task is about to start;
- a failing test has a reproducible root cause;
- an approved exact interface needs implementation;
- a reviewer found a bounded bug;
- a controller needs to choose the next ready DAG node.

This keeps design rigor without turning every task into a new architecture ceremony.

## 5. Review topology

Future task definitions should distinguish three review layers:

### Layer A — lane self-evidence

Implementer runs its required RED/GREEN/regression checks and writes a compact durable report.

### Layer B — task/milestone review

Fresh reviewer receives:

- task requirements/brief path;
- exact base/head milestone SHAs;
- review package/diff artifact;
- binding global constraints;
- lane report paths.

Use `requesting-code-review`; process findings with `receiving-code-review`.

### Layer C — whole-controller / whole-project certification

A frozen SHA barrier. Distinct certifiers inspect architecture/spec compliance, tests/determinism, and policy/security/provenance. No controller continues to mutate the certified candidate during that certification snapshot.

## 6. Debug routing

When a controller sees unexpected behavior:

```text
unexpected failure
    ↓
systematic-debugging Phase 1–3
    ↓
confirmed root cause
    ↓
TDD failing regression test
    ↓
minimal fix
    ↓
verification + review
```

Never route directly from failure to “fixer agent” without root-cause evidence.

Independent failures may be investigated by separate parallel debugging lanes when they do not share state/root cause.

## 7. TDD and parallelism

TDD does not mean all work must be serial globally. The unit of serialization is the **behavior being implemented**:

```text
Behavior A: RED_A → GREEN_A → REFACTOR_A
Behavior B: RED_B → GREEN_B → REFACTOR_B
Behavior C: RED_C → GREEN_C → REFACTOR_C
```

If A/B/C have frozen interfaces and disjoint ownership, these three TDD cycles may run concurrently in three worktrees.

A test-only lane may precede a writer only if the expected interface/behavior is frozen. If the test author would have to invent API details, the lane is `INTERFACE_GATED` and must wait.

## 8. Future Goal prompt skill block

Every controller Goal should contain a **skill routing block**, not just a list of skill links:

```text
SKILL ROUTING

Always begin with superpowers:using-superpowers.

If this controller must make a new architectural/interface decision:
  use superpowers:brainstorming and stop implementation until the design is approved.

If an approved design lacks an executable task plan:
  use superpowers:writing-plans.

For independent ready ownership domains:
  use superpowers:dispatching-parallel-agents under the repository rolling-frontier protocol.

For every behavior change:
  use superpowers:test-driven-development.

For any unexpected failure:
  use superpowers:systematic-debugging before proposing fixes.

For reviewable task/milestone slices:
  use superpowers:requesting-code-review;
  process findings with superpowers:receiving-code-review.

Before every completion/pass claim:
  use superpowers:verification-before-completion.

Do not use superpowers:subagent-driven-development as the controller-level scheduler when multiple disjoint candidate writers are ready. It may govern an intentionally serial subplan only.
```

## 9. Skill model-routing conflict

Generic SDD recommends varying model capability by task. Repository policy currently requires every child to be verified effective `gpt-5.6-luna` with `medium` reasoning. The project rule is more specific and therefore controls until the user explicitly changes it.

Future prompts should say this explicitly so a child is not silently routed to a different model in the name of generic skill optimization.

## 10. Future skill work

Do not create new gate-specific skills yet. First:

1. finish/reconcile the current Gate-0 task;
2. inspect the real local `video-intel-orchestrator` skill;
3. run plugin-eval analysis;
4. run pressure scenarios without any new guidance;
5. identify recurring controller failure modes;
6. modify/create only the smallest reusable skill that changes the observed failure;
7. rerun pressure tests and plugin-eval.

Until then, gate-specific content lives in gate plans/playbooks/task definitions and shared process rules live in `AGENTS.md`/orchestration protocol.
