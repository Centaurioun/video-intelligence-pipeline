# Goal-Oriented Codex Orchestration — Direction Decision

**Date:** 2026-10-05  
**Status:** PILOT EXECUTION AUTHORIZED; ORCHESTRATION PROCEDURAL GATES PRE-APPROVED  
**Branch:** `planning/goal-oriented-codex-orchestration-pilot-20261005`

## Decision

Replace the current human-routed execution loop:

`ChatGPT orchestrator -> Yusuf -> Codex worker -> Yusuf -> ChatGPT orchestrator`

with a goal-oriented controller model in which Yusuf supplies owner decisions while Codex performs routine routing, dispatch, verification, and reconciliation.

Target shape:

```text
Yusuf
  |
  | owner decisions only
  v
Goal Controller (persistent Codex thread)
  |
  +-- peer worker thread(s), isolated by task/worktree
  +-- peer verifier/reviewer thread(s)
  +-- optional read-only child agents inside workers
  |
  v
Git-backed receipts / ledgers / candidate SHAs
```

The controller is primarily a scheduler, reconciler, verifier, and decision router. It is not the ordinary product-code writer.

## Why

The current workflow is technically functional but uses Yusuf as a manual message bus:
- copying long prompts from ChatGPT to Codex;
- waiting for independent tasks;
- copying large receipts back to ChatGPT;
- receiving the next frontier;
- redispatching work manually.

This creates avoidable wall-clock latency, repetitive prompt boilerplate, context churn, and human attention cost.

The project already contains most of the required durable control-plane concepts:
- Remaining Work Atlas;
- immutable candidate SHA/tree identities;
- Git-backed receipts and Problems;
- exclusive writer ownership;
- dependency-safe rolling-frontier scheduling;
- controller reconciliation;
- Frozen Cores and launch packets.

The new design should reuse those mechanisms rather than invent a second state system.

## Completion metric policy

Do not report informal project-completion percentages.

The authoritative current-scope progress metric is the repository Remaining Work progress file.

At the decision baseline:
- `baseline_total_weight = 100`
- `build_green_weight = 54`
- `verified_weight = 52`
- `ready_weight = 3`
- `ready_h3_ids = ["H3-E02"]`

Therefore current-scope completion should be reported as:
- **54% BUILD_GREEN**
- **52% VERIFIED**

This denominator covers the currently authorized local-first implementation-and-verification finish line only. Protected/archive execution, production export, provider/cloud work, Gate promotion, and other separately authorized future scope are outside this denominator until rebaselined.

## Controller responsibilities

The Goal Controller may:
- read current repository/controller state;
- compute dependency-safe frontier;
- create focused task packets;
- dispatch independent workers;
- dispatch verification/review lanes;
- inspect structured receipts;
- reconcile results;
- continue independent work while blocked lanes wait;
- pause the Goal only at explicit owner gates.

The Goal Controller should not normally:
- write product code;
- edit worker-owned product paths;
- silently widen authority;
- merge canonical main;
- perform protected/archive execution;
- download/change models;
- make provider/cloud calls;
- perform production render/export;
- promote Gates;
- perform destructive Git operations.

## Worker model

A peer worker owns one bounded task and, when writing, one isolated worktree/write domain.

Initial rule:
- **peer worker may be a writer;**
- **nested child agents are read-only specialists by default.**

Nested writer trees are deferred until evidence shows they are needed. This avoids worktree ownership ambiguity and write conflicts.

## Reporting model

Long conversational reports are not the primary state transport.

Preferred path:

```text
worker -> receipt file / commit -> Git -> controller
```

Worker conversational return should be compact:
- status;
- candidate/evidence commit;
- receipt path;
- one-line tests;
- concerns/blockers.

The controller reads full evidence from Git only when needed.

## Custom-agent roles

Project-level role definitions are intended after the orchestration capability spike validates the underlying execution mechanics.

Planned minimum role set:
- orchestrator
- explorer
- implementer
- verifier
- reviewer
- reconciler

Role files should eventually be repository-versioned where supported, while machine-level Codex configuration should contain only feature/model defaults.

Persistent role definitions are deliberately deferred until after the first no-product-code spike so capability uncertainty is not mixed with role-policy uncertainty.

## Owner pause conditions

Routine technical rulings should not interrupt the user.

The controller must pause with `OWNER_ACTION_REQUIRED` for at least:
- architecture/spec changes;
- authority widening;
- protected/archive media;
- model acquisition/change;
- provider/cloud activity;
- production render/export;
- Gate promotion;
- destructive Git;
- unresolved shared-writer authority conflict;
- a plan defect for which every forward path is speculative.

A pause is not Goal completion.

## Six-cycle refinement summary

### Cycle 1 — Reframe
The bottleneck is control-plane overhead, not primarily implementation throughput.

### Cycle 2 — Reject single giant session
One long Codex session with many writing subagents risks context growth, write conflicts, and weak restartability.

### Cycle 3 — Add persistent peer workers
Use isolated worker threads/tasks for durable bounded work and keep the main controller clean.

### Cycle 4 — Move state transport to Git
Use receipts, immutable candidate identities, and ledgers rather than repeated transcript copying.

### Cycle 5 — Constrain nested agents
Start with one writer per task; nested agents are read-only. Expand only when measured evidence justifies it.

### Cycle 6 — Validate before formalizing
Run a small no-product-code orchestration capability spike before freezing the permanent role/configuration architecture.

## Execution model policy

The approved default execution policy is:

- **Main Goal Controller:** Luna, **High** reasoning.
- **Peer worker threads/tasks:** Luna, **Medium** reasoning.
- **Native subagents:** Luna, **Medium** reasoning.
- **Nested read-only helper agents:** Luna, **Medium** reasoning unless a later approved role policy explicitly says otherwise.

The controller must request or configure workers at Luna Medium where the active Codex harness exposes per-worker model/reasoning controls.

If a worker cannot be forced to Luna Medium because the harness only inherits the parent model/reasoning configuration:
- record the actual observed behavior;
- do not misreport it as compliant;
- continue the capability pilot if otherwise safe;
- classify the model-routing capability separately in the final evidence.

The pilot's PASS/PARTIAL/FAIL classification continues to follow the approved pilot spec. A model-routing mismatch is an architecture finding and must be reported; it does not authorize hidden model substitution.

## Superpowers approval policy

For the **Goal-Oriented Codex Orchestration initiative**, the owner pre-approves routine Superpowers process gates that do not widen project authority, including:
- brainstorming/design refinement;
- spec drafting/refinement;
- writing-plans;
- execution of an already-approved bounded orchestration plan;
- read-only capability experiments;
- custom-agent role design after the pilot;
- task-packet/receipt-schema design;
- verification/review iterations;
- bounded remediation of findings inside already-approved orchestration scope.

The assistant/controller should not repeatedly stop merely to ask whether to continue from one Superpowers methodology stage to the next.

This pre-approval does **not** authorize or imply:
- protected/archive media execution;
- model download/acquisition/change;
- provider/cloud calls or new network egress;
- production promotion;
- real-media editing/export;
- Gate promotion;
- destructive Git;
- canonical-main merge when separate approval is required;
- widening a Frozen Core, governing specification, task write domain, or other project authority beyond what is already authorized.

Those remain explicit current-authorization boundaries.

## Relationship to B-Minimal+ P0a

B-Minimal+ P0a is currently blocked by a separate controller-authority problem.

Latest disposition:
`B_MINIMAL_PLUS_PLAN_BLOCKED_ON_CONTROLLER_AUTHORITY`

The active-writer blocker is no longer the issue.

Current technical blocker:
- disposable local CAS/race tests pass;
- the approved design requires a real remote update bound to a previously recorded exact expected-old SHA;
- ordinary non-force GitHub push was not proven to provide that exact separate binding;
- `--force-with-lease` could provide client-specified expected-old semantics but is forbidden by the approved P0a design;
- accepted-root uniqueness inventory was also judged incomplete.

No authoritative Remaining-Work ref was created.
P0b and P1 remain locked.

This blocker is independent of the Goal-Oriented Codex Orchestration spike and must not be silently changed by it.

## Next design gate

Run the bounded orchestration capability spike defined in:

`docs/superpowers/specs/2026-10-05-goal-oriented-codex-orchestration-pilot-design.md`

No permanent orchestration implementation is authorized by this decision alone.