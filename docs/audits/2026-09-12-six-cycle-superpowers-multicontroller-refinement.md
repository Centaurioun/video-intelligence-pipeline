# Six-Cycle Refinement — Superpowers-Aware Multi-Controller Execution

**Status:** planning-only audit. This refines the existing continuous-parallelism and multi-controller proposals; it does not authorize activation, later-gate execution, concurrency changes, or skill modification.

## Cycle 1 — Skill-rule compatibility audit

### Weakness discovered

The prior plan said to combine Superpowers skills broadly, but did not account for conflicts between generic skill assumptions and repository-specific policy.

The most important conflict is `subagent-driven-development`: its current process explicitly serializes implementers, while this repository intentionally allows concurrent independent candidate writers with non-overlapping ownership. Generic SDD also recommends role-based model escalation, while the repo currently requires verified Luna Medium for every child.

### Refinement

Define a precedence/routing model:

1. user authorization and repository contracts;
2. phase-appropriate Superpowers process skill;
3. task-specific implementation guidance.

Use `dispatching-parallel-agents` + repository rolling frontier at controller level. Use SDD only for intentionally serial subplans, while borrowing its artifact/brief/review patterns elsewhere.

### Result

No future Goal should say merely “use all Superpowers skills.” It must state trigger-specific routing and known overrides.

---

## Cycle 2 — Controller compartmentalization and task ownership

### Weakness discovered

“Gate controller” is still too coarse. A whole gate can contain shared contracts, independent synthetic scaffolding, outcome-gated execution, and final certification. Giving one Codex a gate name without an internal task contract invites scope creep or idle capacity.

### Refinement

Every controller uses a typed task catalog. Each task node carries:

```text
task_id
gate/domain
maturity_target
authority
outcome_gate
dependencies
dependency_paths
write_paths
shared_contracts_consumed
shared_contracts_proposed
required_skills
TDD commands/review evidence
stop conditions
receipt path
```

Each node must be independently dispositionable (`COMPLETE`, `BLOCKED`, `PARKED`, `REJECTED`, `AUTHORIZATION_GATED`, `OUTCOME_GATED`).

### Result

Controllers can continuously refill useful work without treating an entire gate as one indivisible job.

---

## Cycle 3 — Multi-controller consistency and integration safety

### Weakness discovered

Branch isolation prevents textual races but not semantic drift. Gate controllers can independently change assumptions about identity, timing, policy, evidence, or interfaces and still produce mergeable Git diffs.

### Refinement

Add three controls:

1. **shared-contract epochs** — each shared interface has one owner and immutable epoch digest;
2. **milestone SHA handoff** — portfolio integration evaluates exact candidate SHA, never moving branch head;
3. **controller stale-base validation** — compare canonical changes since controller base against declared dependency paths and shared contract epochs.

If relevant surfaces changed, controller milestone becomes `STALE_REVALIDATION_REQUIRED` even when Git reports no merge conflict.

### Result

Multiple Codex instances can progress concurrently without assuming branch separation alone proves semantic independence.

---

## Cycle 4 — Skill architecture and custom-skill restraint

### Weakness discovered

The idea of creating a skill per gate sounds useful but would mix project facts with reusable process knowledge, increase trigger ambiguity, and create a testing/deployment burden. `superpowers:writing-skills` explicitly advises putting project-specific conventions in instructions and requires RED→GREEN→REFACTOR testing for every skill change.

### Refinement

Use three layers:

- **Superpowers skills:** reusable generic process behavior;
- **project orchestration skill (optional):** only if pressure tests prove a reusable behavioral failure worth encoding;
- **gate playbooks/task files:** versioned project-specific facts, dependencies, commands, acceptance evidence.

Do not create Gate-0/Gate-1/Gate-2/Gate-3 skills simply to store their plans.

Before touching the existing local `video-intel-orchestrator`, require live inspection + plugin-eval + baseline pressure tests.

### Result

Skill system stays discoverable and testable instead of becoming another copy of the project documentation tree.

---

## Cycle 5 — Throughput, resource contention, and aggregate concurrency

### Weakness discovered

The earlier plan emphasized controller and child parallelism but treated aggregate concurrency mainly as an integration problem. Four controllers can also contend for CPU, RAM, disk, Git object operations, test environments, and model/service-side session resources.

### Refinement

Introduce a **global concurrency governor**, even though Codex configuration is per session.

The governor is a planning/operational contract, not necessarily a daemon. It records intended aggregate budget and observed saturation.

Pilot ramp:

```text
Stage P0: 2 controllers, aggregate target 16–24 useful children
Stage P1: 3 controllers, aggregate target 24–36
Stage P2: 4 controllers, aggregate target 32–48
```

Do not raise per-session caps merely because slots exist. Increase only when telemetry shows ready work is blocked by child capacity rather than integration or host-resource contention.

Add host-level metrics when available:

- test wall time relative to single-controller baseline;
- load/RAM pressure;
- disk/checkout contention;
- child failure/eviction rate;
- controller mailbox/integration latency.

### Result

“More agents” becomes an experimentally tuned throughput parameter, not a fixed ideology.

---

## Cycle 6 — Recovery, observability, and decision memory

### Weakness discovered

The plan stores successful artifacts well, but discarded approaches, failed skill ideas, and controller-level rulings could still be lost. That creates the exact loop the user wants to avoid: months later rediscovering why an approach was rejected.

### Refinement

Create durable records for both accepted and rejected work:

- brainstorming records;
- decision/rejected/deferred ledger;
- controller run ledgers;
- task receipts;
- shared-contract epoch registry;
- backup manifest before the pilot;
- pilot metrics + postmortem;
- skill evaluation reports when skill changes are considered.

Each rejected/deferred item records:

```text
idea
status = REJECTED | DEFERRED | SUPERSEDED
reason
evidence/trigger
reconsideration_condition
superseded_by
```

No rejected idea is deleted merely because the preferred plan changed.

### Result

Git becomes the durable planning memory surface, not just the code history.

---

# Consolidated refined architecture

```text
                         USER / AUTHORIZATION
                                 │
                                 ▼
                         PORTFOLIO INTEGRATOR
                    canonical main + global registry
                                 │
        ┌────────────────────────┼────────────────────────┐
        │                        │                        │
        ▼                        ▼                        ▼
 CONTROLLER A               CONTROLLER B             CONTROLLER C/D
 isolated branch            isolated branch          isolated branch
 rolling frontier           rolling frontier         rolling frontier
        │                        │                        │
   independent                 independent               independent
   Luna Medium lanes           Luna Medium lanes         Luna Medium lanes
        │                        │                        │
        └──── exact milestone SHAs + receipts ──────────┘
                                 │
                                 ▼
                   stale/shared-contract validation
                                 │
                                 ▼
                   deterministic verification/review
                                 │
                                 ▼
                         canonical integration
```

## Final six-cycle verdict

**ACCEPT WITH FURTHER STRUCTURING; NOT YET READY TO ACTIVATE.**

The multi-controller concept remains sound and is strengthened by Superpowers, but only if skills are routed by trigger rather than invoked indiscriminately, SDD is not allowed to re-serialize the controller frontier, shared contracts are epoch-owned, task nodes are explicit, aggregate concurrency is experimentally governed, and rejected ideas are preserved as first-class project memory.

The next design pass should finalize:

1. controller task-definition standard;
2. shared-contract/epoch registry shape;
3. two-controller pilot protocol and quantitative expansion/rollback criteria;
4. exact backup/freeze procedure;
5. live evaluation strategy for the existing `video-intel-orchestrator` skill;
6. reconciled task catalogs only after Issue #12 reaches terminal state.
