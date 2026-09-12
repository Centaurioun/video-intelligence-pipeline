# Hierarchical Continuous-Parallelism Orchestration Design

**Status:** DRAFT FOR USER REVIEW — planning only; not execution-approved.  
**Date:** 2026-09-12  
**Branch:** `planning/superpowers-orchestration-v2`  
**Supersedes as design synthesis:** none; earlier planning documents remain historical inputs.

## 1. Purpose

Reduce project wall-clock time by combining:

- continuous rolling-frontier subagent scheduling within each Codex controller;
- multiple concurrent top-level controller instances over disjoint authorized project surfaces;
- one serialized Portfolio Integrator for canonical `main`;
- explicit shared-contract epochs;
- separate remote-agent and local-execution resource budgets;
- Gate maturity states that permit reversible preparation without bypassing evidence-dependent promotion;
- Superpowers skills routed by lifecycle trigger rather than invoked indiscriminately.

The design optimizes **accepted work throughput**, not raw agent count.

---

## 2. Core architecture

```text
                              USER / AUTHORITY
                                    │
                                    ▼
                           PORTFOLIO INTEGRATOR
                         sole canonical-main writer
                                    │
             ┌──────────────────────┼──────────────────────┐
             │                      │                      │
             ▼                      ▼                      ▼
      Controller Gate 0      Controller Gate 1      Controller Gate 2
      controller branch      controller branch      controller branch
             │                      │                      │
       rolling frontier       rolling frontier       rolling frontier
       Luna Medium pool       Luna Medium pool       Luna Medium pool
             │                      │                      │
             └──────────────┐       │       ┌──────────────┘
                            ▼       ▼       ▼
                         Controller Gate 3
                         controller branch
                                │
                         rolling frontier
                         Luna Medium pool
```

Controllers never write canonical `main`. They publish immutable candidate milestone SHAs and receipts. Portfolio Integrator verifies/integrates exact SHAs only.

---

## 3. Authority model

Precedence:

```text
explicit user authorization
  > architecture decisions
  > versioned spec / erratum
  > approved design
  > implementation plan
  > controller task packet
  > controller ruling
  > child-lane implementation choice
```

No lower layer widens a higher layer.

A task packet explicitly declares:

- `design_state`;
- `plan_state`;
- `authorization_state`;
- `outcome_gate`;
- `maturity_target`.

This prevents process parallelism from becoming scope authorization.

---

## 4. Gate maturity model

```text
M0_NOT_STARTED
M1_CONTRACTED
M2_SCAFFOLDED
M3_SYNTHETIC_READY
M4_OUTCOME_GATED_READY
M5_GATE_EVIDENCE_COMPLETE
```

Portfolio objective: move every separately authorized, reversible surface toward `M4` as early as possible while preserving hard promotion gates for `M5`.

Examples:

- Gate 1 can prepare preregistration/harness/fixtures before actual benchmark evidence.
- Gate 2 can prepare capacity/fault measurement before adopting scale infrastructure.
- Gate 3 can prepare synthetic timing/edit/QC contracts independently of archive scale.
- Actual real-media/provider/model/outcome execution remains separately authorized.

---

## 5. Task packet model

Execution authority lives in durable Git-backed packet files.

Each packet carries:

- objective/non-objectives;
- exact authority references;
- hard/soft dependencies;
- shared-contract bindings;
- `write_paths` / `dependency_paths`;
- non-file resource leases;
- Superpowers routing;
- RED/GREEN/regression commands;
- review scopes;
- completion checks;
- evidence paths;
- stop verdicts;
- immutable candidate handoff contract.

Controllers schedule packet files; prompts are only lightweight launch instructions.

---

## 6. Rolling-frontier controller scheduler

A controller continuously runs:

```text
consume completed handoffs
→ verify/persist/disposition/close child
→ integrate dependency-safe candidates into controller branch
→ focused checks
→ launch review when slice is reviewable
→ recompute ready DAG frontier
→ apply path/resource/backpressure constraints
→ fill every useful available slot
→ repeat while unrelated active lanes continue
```

A barrier is allowed only for:

- true ALL_OF dependency;
- shared-contract freeze/update;
- canonical Portfolio integration condition;
- final certification on one frozen SHA.

---

## 7. Scheduler skill routing

Primary topology selection:

### Independent ready packets

Use `superpowers:dispatching-parallel-agents` plus repository rolling-frontier protocol.

### One focused/coupled packet

Use `superpowers:subagent-driven-development` if its fresh implementer/reviewer loop fits the packet.

### No-subagent execution

Use `superpowers:executing-plans` only as fallback.

Do not combine contradictory scheduler instructions in one Goal.

---

## 8. Superpowers lifecycle

```text
architecture/interface unresolved
    → brainstorming
approved design, multi-step implementation unspecified
    → writing-plans
implementation workspace
    → using-git-worktrees
behavior change
    → test-driven-development
unexpected failure
    → systematic-debugging
reviewable candidate
    → requesting-code-review
review feedback
    → receiving-code-review
success/completion claim
    → verification-before-completion
actual human-owned final branch integration
    → finishing-a-development-branch
```

Custom skill creation follows `writing-skills` and is not part of normal controller execution.

---

## 9. Multi-epoch child safety

Continuous refill means child lanes can start from different controller-branch SHAs.

Each candidate lane records:

```text
base_sha
dependency_paths
write_paths
shared_contract_bindings
resource_leases
```

Before integration, controller compares changes since `base_sha`.

Acceptance requires:

- no relevant write/dependency intersection, or successful revalidation;
- all shared-contract bindings current;
- resource-side effects isolated;
- exact tests/reviews green.

Otherwise state becomes `STALE_REVALIDATION_REQUIRED` or `STALE_REIMPLEMENTATION_REQUIRED`.

---

## 10. Shared contract epochs

Every semantic contract consumed by more than one active controller has one owner per portfolio epoch.

Consumers are read-only.

A consumer requesting change writes a durable change request. Contract owner designs/implements one candidate; Portfolio Integrator accepts/rejects the next contract epoch. Dependent controller work is revalidated or reimplemented as required.

This prevents merge-clean semantic divergence.

---

## 11. Controller milestones

Controllers push their own remote controller branches for durability, but hand off immutable commits.

Milestone includes:

```text
controller_id
gate
base_main_sha
candidate_sha
controller_branch
packet set
maturity reached
write/dependency paths
shared contract bindings
tests/reviews
receipt path
blockers
```

Portfolio Integrator never accepts “latest branch head” as a handoff.

Controllers may continue beyond a published milestone; later commits are separate future candidates.

---

## 12. GitHub as durable coordination memory

### Canonical main

Contains only accepted implementation/process authority and concise decision history.

### Controller branches

Remote-durable active work and controller receipts.

### Child branches

Local by default; candidate/evidence is integrated into controller branch before cleanup. Push child branches only for a specific unresolved preservation need.

### Planning branches

Preserve raw brainstorming/research/rejected alternatives without polluting canonical main.

### Issues

One issue per controller/pilot/major execution unit. Controllers update only their own issue/branch. Portfolio Integrator owns the portfolio issue/manifest.

---

## 13. Resource model

Do not use one “concurrency number.”

Track:

```text
controller_budget
agent_thread_budget_global
agent_thread_budget_per_controller
candidate_writer_budget
heavy_local_exec_budget
ffmpeg_exec_budget
git_worktree_creation_burst
canonical_integration_budget = 1
network_budget
```

A high remote reasoning budget can coexist with a much lower heavy-local-execution budget.

Each controller/packet receives unique mutable temp/output/cache resources unless an explicit lease allows sharing.

---

## 14. Backpressure

Two levels:

### Controller backpressure

When child candidate integration backlog becomes too large, stop spawning new writers and use capacity for review/testing/planning until backlog drains.

### Portfolio backpressure

When too many controller milestones await canonical disposition, controllers stop producing large new shared-interface candidates while continuing safe local validation/planning.

Backpressure thresholds are process tuning values learned from pilot metrics, not permanent architecture constants.

---

## 15. Backup/freeze before multi-controller activation

After Issue #12 terminal closeout and canonical sync:

1. record exact canonical SHA;
2. create policy-immutable `freeze/*` annotated tag;
3. create verified off-repository `git bundle --all`;
4. compute and record bundle SHA-256;
5. preserve historical recovery refs/worktrees until explicitly dispositioned.

No multi-controller execution before this freeze.

---

## 16. Concurrency rollout

Do not change per-session limit and controller count simultaneously at first.

Sequence:

1. characterize current effective one-session capacity;
2. characterize two simultaneous top-level sessions with read-only canaries;
3. measure local heavy-process budget;
4. run two-controller pilot with roughly 16–24 useful total child lanes or lower if measured capacity dictates;
5. compare accepted-milestone wall-clock speed/rework;
6. expand to 3 controllers / ~24–36 useful children only if net benefit is observed;
7. expand toward 4 controllers / ~32–48 useful children only if still beneficial;
8. increase per-session config limit only if existing ceilings are a measured bottleneck.

---

## 17. Custom skill strategy

Do not create Gate-specific skills.

Potential reusable candidate: `rolling-frontier-orchestration`.

Creation condition:

- fresh agents without the skill repeatedly fail a cross-project-style pressure scenario despite repository instructions;
- baseline RED is documented;
- skill is authored/tested with `superpowers:writing-skills` RED/GREEN/REFACTOR;
- one skill is completed before considering a second.

If existing Superpowers + repo protocol already work, do not create the skill.

---

## 18. Error handling and stop conditions

Controller stops new writers and preserves state on:

- authorization ambiguity;
- destructive/irreversible action needing approval;
- security/no-egress violation;
- shared-contract ownership conflict;
- repeated stale/rework that invalidates the current approach;
- environment/resource exhaustion;
- missing durable handoff;
- bounded remediation exhaustion;
- plan so broken that every path forward is guesswork.

Unexpected technical failures route through systematic debugging before fixes.

---

## 19. Testing the orchestration itself

Before production use, test process behavior with read-only/synthetic canaries:

- rolling refill under a slow sibling;
- same-file conflict prevention;
- stale dependency detection;
- shared-contract epoch invalidation;
- integration backpressure;
- authorization gate enforcement;
- local heavy-exec throttling;
- lost/late handoff recovery from Git-backed ledger;
- multi-controller immutable milestone acceptance.

If a reusable skill is later created, these scenarios become its pressure-test suite.

---

## 20. Success criteria for the orchestration design

The topology is retained only if pilot evidence shows:

- lower accepted-milestone wall-clock time than comparable single-controller execution;
- no competing canonical-main writers;
- no lost durable work;
- bounded stale/rework rate;
- bounded integration backlog;
- no authorization/evidence-gate bypass;
- clean non-force Git synchronization;
- local resource contention does not erase concurrency gains;
- user intervention is reduced rather than increased.

If not, fall back to fewer controllers without discarding the task-packet/branch evidence.

---

## 21. Design disposition

**Recommended design for user review:** hierarchical continuous parallelism with one Portfolio Integrator, 2→4 measured controller rollout, trigger-based Superpowers routing, task-packet authority, shared-contract epochs, multi-dimensional resource budgets, and no new custom skill until baseline pressure tests justify it.

This design remains a draft until the user accepts it after Issue #12 or asks for further refinement. No controller execution Goal should be issued from this spec while it remains draft/unreconciled with the terminal Issue #12 state.
