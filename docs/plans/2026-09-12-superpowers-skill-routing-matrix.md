# Superpowers Skill Routing Matrix

**Status:** DRAFT / planning-only.  
**Purpose:** make future Codex controller/task prompts invoke Superpowers skills at the correct phase rather than listing every skill indiscriminately.

## Governing rule

A skill is invoked because its trigger is true, not because it appeared in a generic prompt template.

## Phase matrix

| Phase / trigger | Required skill(s) | Do not invoke yet | Output / gate |
|---|---|---|---|
| New architecture/subsystem/process design | `using-superpowers`, then `brainstorming` | implementation skills | approved design/spec or explicit user revision |
| Approved design needs detailed multi-step implementation plan | `writing-plans` | execution skills | exact task plan with files/interfaces/tests/commands |
| Starting implementation in repo | `using-git-worktrees` | branch-finishing | isolated workspace + clean baseline |
| Implementing behavior | `test-driven-development` | completion claims | observed RED → GREEN → REFACTOR evidence |
| Several independent domains exist | `dispatching-parallel-agents` | SDD label if multiple implementation writers run concurrently in one controller | focused independent lanes |
| Sequential task plan fits one-implementer loop | `subagent-driven-development` | parallel implementers inside that exact SDD loop | task implementation + task review + bounded fix loop |
| No subagent execution chosen but plan exists | `executing-plans` | SDD | direct plan execution with checkpoints |
| Unexpected failure/test/build/integration issue | `systematic-debugging` | speculative fixes | root cause + minimal hypothesis-tested fix path |
| Task/milestone ready for review | `requesting-code-review` | blind merge | scoped reviewer findings |
| Reviewer findings received | `receiving-code-review` | blind acceptance/rejection | technically verified disposition per finding |
| About to claim pass/complete/fixed/integrated | `verification-before-completion` | success language | fresh command evidence for exact tree |
| Completed branch needs integration decision | `finishing-a-development-branch` | implicit merge/delete | explicit integration/PR/keep choice |
| Creating/editing a reusable skill | `writing-skills` + prior `test-driven-development` knowledge | deploying the skill before pressure tests | RED/GREEN skill pressure-test evidence |

## Controller startup sequence

A controller Goal should not contain ten skill links at the top. It should contain a concise routing block:

```text
SKILL ROUTING

- If this Goal changes architecture/interfaces not already frozen:
  use using-superpowers → brainstorming; stop at approval before implementation.
- For an already approved packet plan:
  use using-git-worktrees and test-driven-development.
- If 2+ packet domains are genuinely independent and isolated:
  use dispatching-parallel-agents.
- If a packet is a sequential task series that matches the SDD contract:
  use subagent-driven-development for that packet only.
- On unexpected failures:
  use systematic-debugging before proposing fixes.
- At task/controller milestones:
  use requesting-code-review, receiving-code-review as needed, then verification-before-completion.
- When a completed controller branch is ready for disposition:
  use finishing-a-development-branch only after portfolio rules permit it.
```

## Packet-level required skill fields

Every activated controller packet includes:

```text
planning_skill_trigger
execution_mode = PARALLEL_DOMAINS | SDD | INLINE_PLAN
required_execution_skills
conditional_debug_skill
review_skill
verification_skill
branch_finish_skill
```

Example:

```text
packet_id = G3-10
planning_skill_trigger = none (approved contract already frozen)
execution_mode = PARALLEL_DOMAINS
required_execution_skills = using-git-worktrees, test-driven-development, dispatching-parallel-agents
conditional_debug_skill = systematic-debugging
review_skill = requesting-code-review + receiving-code-review
verification_skill = verification-before-completion
branch_finish_skill = finishing-a-development-branch at controller milestone only
```

## Brainstorming trigger rule

Do **not** automatically invoke `brainstorming` inside every implementation packet. It is required when the packet discovers a genuine architecture/interface/design choice that the approved spec/plan does not settle.

When triggered mid-execution:

1. stop affected implementation surface;
2. classify the design issue;
3. use `brainstorming` on that design decision;
4. record the resulting ruling/spec revision;
5. use `writing-plans` if the change requires a new multi-step implementation plan;
6. resume only after the design approval gate.

Unrelated packet work may continue if dependencies do not intersect.

## `dispatching-parallel-agents` vs `subagent-driven-development`

Use this decision rule:

```text
Multiple tasks/domains?
  ├─ no → normal single-task execution
  └─ yes
      ├─ shared mutable implementation state / same branch / sequential interfaces?
      │    └─ yes → SDD or sequential plan execution
      └─ genuinely independent + isolated worktrees/write/resource claims?
           └─ yes → dispatching-parallel-agents at that frontier
```

Do not call parallel independent writers "SDD" merely because they also use fresh agents and reviews.

## Review topology

### Independent-domain mode

For each accepted candidate slice:

1. implementer self-review/report;
2. scoped fresh task reviewer;
3. technically disposition findings;
4. bounded remediation;
5. focused re-review;
6. controller-wide review at milestone;
7. portfolio review at canonical integration when risk warrants it.

### SDD mode

Follow upstream SDD's own task/review/fix-loop/final-review process without parallel implementation writers inside that exact loop.

## Verification topology

`verification-before-completion` applies at several boundaries:

- child says DONE → controller verifies diff/test evidence before accepting;
- controller says milestone READY → controller runs fresh milestone verification;
- Portfolio Integrator accepts milestone → portfolio runs required integration tests/checks on the candidate context;
- canonical main closeout → final fresh repository verification.

Agent reports are evidence pointers, never the final proof.

## Skill-authoring rule

Do not create Gate-specific skills merely to avoid long packet files. Gate task content belongs in specs/plans.

A reusable orchestration skill is considered only if pressure testing proves existing skills + repository docs fail repeatedly in the same generalizable way.
