# Independent Six-Cycle Orchestration Review v3

**Status:** DRAFT FOR USER REVIEW — planning history only; no execution authorization.  
**Date:** 2026-09-12  
**Branch:** `planning/superpowers-orchestration-v2`  
**Temporal rule:** GitHub Issue #12 is explicitly NON-TERMINAL and MOVING. No observation from its in-progress branch/commits/ledgers is treated as terminal evidence. No post-Issue-12 reconciliation is performed here.

## 1. Scope and evidence basis

This review independently re-evaluates the current preferred orchestration design using:

- `docs/superpowers/specs/2026-09-12-hierarchical-orchestration-design-v2.md`;
- its task-packet, lifecycle/mailbox, shared-contract, concurrency, Portfolio Integrator, skill-routing, and custom-skill protocols;
- prior rolling-frontier and multi-controller six-cycle history;
- current Superpowers `brainstorming` and `writing-skills` methodology;
- current planning branch state.

The objective remains minimum wall-clock time to **accepted, certified portfolio milestones**, not maximum visible agent count.

---

# 2. Approach comparison

## Approach A — One controller, rolling frontier only

**Strengths:** minimum coordination overhead; simplest Git/recovery model; easiest authorization reasoning.  
**Weaknesses:** one controller can become scheduling/integration/context bottleneck; cannot exploit disjoint top-level work if the ready frontier exceeds one controller's useful capacity.

**Use when:** measured single-controller capacity is not saturated or controller integration/review is already the bottleneck.

## Approach B — Two controllers from one immutable pilot base, deferred integration

**Strengths:** tests multi-controller value with the fewest new moving parts; controllers cannot race on canonical `main`; rollback is simple; integration cost is measurable.  
**Weaknesses:** end-of-pilot semantic conflicts can still appear; shared-contract changes during the pilot would create avoidable complexity.

**Disposition:** **CURRENT-BEST PILOT ARCHITECTURE**, with simplifications below.

## Approach C — Multiple controllers + continuously active Portfolio Integrator + mutable contract epochs

**Strengths:** potentially lower latency when controllers must consume each other's accepted outputs continuously.  
**Weaknesses:** moving-base churn, revalidation cascades, integration backpressure, more coordination actors, harder causal attribution during the first experiment.

**Disposition:** **DEFER.** Reconsider only if Pilot 1 demonstrates that deferred integration or immutable contracts are the dominant wall-clock bottleneck.

---

# 3. Six-Cycle Iterative Refinement

## Cycle 1 — Objective, authority, and minimum topology

### What survives review

- hierarchical continuous parallelism is directionally correct;
- task decomposition and rolling frontier should precede adding controllers;
- two controllers are a sensible maximum for the first topology experiment;
- controllers must never self-promote to canonical `main`;
- later-Gate preparatory execution is not implied by spare capacity.

### Refinement

Treat Pilot 1 as a **minimum viable orchestration experiment**, not the first version of the eventual full orchestration platform.

Pilot 1 should contain only:

1. immutable `PILOT_BASE_SHA`;
2. exactly two maximally disjoint controller scopes;
3. exclusive write scopes and static resource leases;
4. immutable controller milestone SHAs;
5. durable controller ledgers/receipts;
6. one bounded deferred integration/certification phase;
7. explicit user promotion gate.

Do not activate live Portfolio integration, dynamic resource borrowing, mutable shared-contract epochs, custom orchestration skills, or 3–4 controllers in Pilot 1.

### Terminology correction

Use **immutable pilot base** rather than saying global `main` is literally frozen. External/user-directed work may advance `main`; controllers remain pinned to `PILOT_BASE_SHA`. Main drift is a separate portfolio disposition problem.

---

## Cycle 2 — Rolling-frontier scheduler and task packets

### Strengths

Current design correctly rejects global waves, same-path concurrent writers, and agent-count quotas. Task packets already include dependency classes, ownership, maturity, authorization, resource class, tests, reviews, stop verdicts, and immutable handoff.

### Gap A — READY-task priority is under-specified

The current packet has `critical_path_class`, but the v2 scheduler loop says only to refill useful slots. It does not normatively specify which READY node wins when slots are scarce.

### Refinement A — simple deterministic priority

Avoid a complex optimizer. Default ordering should be:

1. work that unblocks the current critical path / largest downstream dependency set;
2. integration/review required to release blocked candidates;
3. independent authorized candidate work;
4. deterministic tests/oracles/supporting evidence;
5. reversible future preparation.

Tie-break deterministically by packet ID unless a recorded controller ruling changes priority.

### Gap B — packet dependency binding is too symbolic

`hard_dependencies: packet_id` says *which* packet matters but not the exact accepted artifact/receipt that satisfied it.

### Refinement B

At dispatch, materialize dependency bindings to immutable evidence, e.g. `packet_id@candidate_sha` or `packet_id@receipt_sha`, plus required terminal/maturity state. This prevents a rerun/newer packet revision from silently changing a consumer's semantic base.

### Gap C — packet schema itself is mutable

Add a small `packet_schema_version` plus immutable packet revision/reference at activation. Do not invent a registry service; Git SHA is sufficient.

### YAGNI simplification

The packet contract is comprehensive but heavy. Define a **small mandatory core** and conditional blocks (network, FFmpeg, shared contract, irreversible side effects, etc.) so trivial read-only/review packets do not carry irrelevant ceremony.

---

## Cycle 3 — Shared contracts, stale-base safety, and portfolio drift

### Strengths

Path-only stale checks are correctly rejected. Current design adds dependency paths and shared-contract bindings.

### Gap A — dynamic contract epochs are over-engineered for Pilot 1

Allowing a contract owner to advance epochs while two pilot controllers are active creates exactly the revalidation cascade the frozen-base/deferred-integration pilot is intended to avoid.

### Refinement A — immutable shared contracts during Pilot 1

For Pilot 1, every cross-controller shared contract consumed by both controllers is frozen at exact SHA and **cannot change in-run**.

If a required shared-contract change is discovered:

- persist a change request;
- stop/park affected dependent packets;
- classify the pilot milestone as blocked/needs-work as appropriate;
- redesign/rebaseline in a later controller epoch after approval.

Keep the existing mutable epoch protocol as a **Phase-2 mechanism**, activated only if evidence shows in-run contract evolution is worth its cost.

### Gap B — portfolio-level base drift needs an explicit disposition

The Portfolio Integrator records `BASE_MAIN_ADVANCED`, but the architecture should make the post-pilot states explicit.

Suggested states:

- `PORTFOLIO_BASE_UNCHANGED`;
- `PORTFOLIO_BASE_ADVANCED_RECONCILIATION_REQUIRED`;
- `PORTFOLIO_BASE_RECONCILED_GREEN`;
- `PORTFOLIO_BASE_RECONCILIATION_NEEDS_WORK`.

No silent rebase, and no claim that a candidate is promotable until reconciliation against current canonical state is freshly verified.

### Gap C — dependency paths are not the whole semantic graph

For load-bearing non-file inputs (upstream candidate receipts, configuration/environment contract, generated normative artifacts), bind exact immutable refs where practical instead of attempting a generalized semantic dependency engine. Do not build a content-addressed orchestration database for Pilot 1.

---

## Cycle 4 — Local resources, Git/worktrees, durability, and recovery

### Gap A — session-loss recovery and host-loss recovery are conflated

Controller branches are remote-durable, but child branches remain local by default. A committed-but-not-integrated local child can survive context/session loss on the same machine, but not necessarily machine/storage loss.

### Refinement A — name the failure model

Pilot 1 should explicitly support:

- **session/context loss:** REQUIRED recovery from Git/controller ledger/local committed lane state;
- **controller-process loss:** REQUIRED recovery from remote controller branch + ledger/receipts;
- **host/storage loss:** either explicitly OUT OF SCOPE for in-flight child work, or require remote child checkpointing for work whose loss exceeds a defined threshold.

Do not claim generic “Git-backed recovery” without naming which failure class is covered.

### Gap B — host CPU/RAM/IO guardrails are measured but not fully represented in derived budgets

Current capacity record separates heavy tests and FFmpeg but should also preserve host-pressure evidence. Do not hard-code universal percentages now.

### Refinement B

Pilot capacity characterization should predeclare a host safety envelope derived from observed runs: memory pressure, p95 test/FFmpeg latency degradation, IO saturation/responsiveness, and failure rates. Runtime scheduling still uses simple semaphores/classes rather than per-process micromanagement.

### Gap C — Git administrative mutation needs a first-pilot safety rule

Worktree creation/removal, pruning, freeze/tag/bootstrap operations, and some shared repository administration can contend even when ordinary file writes are isolated.

### Refinement C

For Pilot 1 serialize **Git administrative mutations** (worktree add/remove/lock/unlock, prune, freeze/tag/bootstrap). Ordinary read operations and controller-local commits need not be globally serialized unless characterization demonstrates a problem. Separate clones are a fallback only if linked-worktree contention is measured.

### Gap D — backup manifest bootstrap paradox

A repo-internal `docs/backups/pre-multicontroller-...-manifest.md` committed to canonical `main` after recording the frozen SHA changes `main` and therefore destroys the simple claim that the recorded SHA is the current frozen main state. Leaving it uncommitted defeats durable Git-backed persistence.

### Refinement D

Do **not** mutate canonical `main` to record the freeze. Store bootstrap/freeze metadata on a non-canonical planning/run-evidence/bootstrap branch and/or beside the off-repository bundle, with checksum and exact `PILOT_BASE_SHA`. The portfolio integration branch can later carry accepted operational records if desired. The recovery anchor remains the immutable SHA + protected policy tag + verified bundle, not a manifest commit on `main`.

---

## Cycle 5 — Review/remediation, durable coordination, Superpowers, and custom skills

### Strengths

- trigger-based Superpowers routing is correct;
- SDD is correctly excluded as the global parallel-writer scheduler;
- TDD/debugging/review/verification boundaries are well chosen;
- Gate-specific skills are correctly rejected;
- a rolling-frontier custom skill is correctly deferred pending baseline failure evidence;
- repository bounded-convergence policy already prevents infinite reviewer loops.

### Gap A — ledger vs GitHub issue authority can diverge

Controller issue comments and controller ledger both carry state. Recovery currently reads both, but precedence is not explicit.

### Refinement A

Use:

- controller branch + committed ledger/receipts = **authoritative execution evidence**;
- GitHub issue = **mailbox/index/checkpoint convenience**;
- immutable milestone comment = pointer to exact candidate/receipt, not the source of truth.

If issue and ledger disagree, committed candidate/receipt evidence wins unless a higher authority explicitly supersedes it.

### Gap B — authorization is represented as state, but activation/revocation evidence is not yet strongly bound

Before future execution, each activated packet should bind to an exact authorization record/reference specifying scope and forbidden effects. Controllers re-check it at dispatch and before any newly side-effecting boundary. User stop/revocation immediately quiesces new dispatch and preserves current state.

No new authorization layer is required now; the future authorization matrix can supply these immutable references after Issue #12 terminal reconciliation.

### Custom skill conclusion

Do not create a skill now. `writing-skills` requires baseline RED: fresh agents must demonstrably fail the reusable rolling-frontier behavior without the skill. If repository protocol/task-packet validation is sufficient, there is no skill to create.

---

## Cycle 6 — Measurement validity, over-engineering, and promotion criteria

### Gap A — “single-controller baseline comparator” is not sufficiently defined

A unique implementation workload cannot be replayed perfectly without doing duplicate work, so a historical baseline may not be apples-to-apples.

### Refinement A — separate two evidence types

1. **Controlled orchestration canary baseline:** same synthetic/read-only workload under one-controller vs two-controller scheduling, used to estimate orchestration overhead/capacity.
2. **Real pilot portfolio makespan:** elapsed time from authorized start of the fixed two-controller packet set to one certified integration candidate. Compare against the sum of isolated controller service times only as an estimated sequential counterfactual, clearly labeled as such.

Do not claim experimental speedup from a non-equivalent historical workload.

### Gap B — integration/certification can erase controller speedup

Make the primary pilot metric:

> **fixed-packet-set portfolio makespan to certified integration candidate**

Secondary metrics: stale/rework count, handoff→disposition latency, integration/certification share of makespan, host contention, Git failures, user interventions, and lost-work incidents.

### Over-engineering cuts

Do not activate during Pilot 1:

- mutable shared-contract epochs;
- live Portfolio Integrator;
- dynamic lease borrowing;
- 3–4 controllers;
- custom orchestration skills;
- generalized semantic dependency database;
- distributed scheduler/service/queue;
- automatic Gate-overlap just to occupy slots.

Retain them only as reconsideration candidates with empirical triggers.

---

# 4. Current-best architecture after this review

```text
CURRENT ISSUE #12 (non-terminal, untouched)
        │
        └── later terminal reconciliation required before activation

POST-TERMINAL / ONLY AFTER USER APPROVAL + AUTHORIZATION

immutable PILOT_BASE_SHA
+ freeze tag
+ verified off-repo bundle
+ bootstrap metadata outside canonical main
             │
      ┌──────┴──────┐
      │             │
Controller A     Controller B
isolated branch  isolated branch
+ worktree       + worktree
rolling frontier rolling frontier
static leases    static leases
frozen shared    frozen shared
contracts        contracts
      │             │
immutable SHA   immutable SHA
+ receipt        + receipt
      └──────┬──────┘
             │
   deferred integration phase
 portfolio/integration/<run>
             │
      whole-state checks
      bounded certifiers
             │
 current-main drift check/reconciliation if needed
             │
       USER PROMOTION GATE
             │
            main
```

Within each controller:

`READY packets → deterministic priority → dispatch disjoint work → durable handoff → verify/disposition → close child → integrate to controller branch → recompute frontier → refill`, subject to authorization, immutable shared contracts, stale dependency bindings, static resource leases, and integration backpressure.

---

# 5. Rejected/deferred ideas from this review

1. **Dynamic shared-contract epoch bumps during Pilot 1** — defer; too much churn for the first experiment. Reconsider if immutable-contract blocking is a measured bottleneck.
2. **Live Portfolio Integrator during Pilot 1** — defer; activate only if deferred integration materially increases makespan.
3. **Global literal “main freeze”** — reject terminology; freeze the pilot base SHA instead.
4. **Repo-internal backup manifest commit on frozen canonical main** — reject; creates a bootstrap contradiction.
5. **General semantic dependency engine** — reject for now; immutable upstream refs + dependency paths/contracts are sufficient until proven otherwise.
6. **Separate clone per controller** — defer; linked worktrees are simpler. Reconsider on measured Git administrative contention or isolation failure.
7. **Dynamic resource borrowing** — defer during first pilot for attribution; reconsider after stable static run.
8. **Gate-specific custom skills** — reject; project authority belongs in specs/plans/task packets.
9. **Rolling-frontier custom skill now** — defer pending baseline RED under `writing-skills`.
10. **More than two controllers before a measured pilot** — reject for initial rollout.

---

# 6. Empirical questions that planning cannot answer

Do not manufacture answers before the relevant evidence exists:

1. terminal Issue #12 state and exact final canonical SHA;
2. whether post-#12 repository layout changes packet/write-boundary assumptions;
3. actual one-session and two-session child capacity/throttling;
4. host-specific CPU/RAM/IO/test/FFmpeg safe envelope;
5. linked-worktree/Git administrative contention rate;
6. integration/certification share of total makespan;
7. stale/revalidation rate under two controllers;
8. frequency with which a pilot genuinely needs an in-run shared-contract change;
9. whether active child host-loss durability is required or session/controller recovery is sufficient;
10. baseline agent failure rate on rolling-frontier pressure tests without a custom skill;
11. exact future Gate 0/1/2/3 preparatory/outcome authorization matrix.

---

# 7. Maturity verdict and approval gate

**Verdict:** `DESIGN_MATURE_ENOUGH_FOR USER ARCHITECTURE DECISION, NOT FOR IMPLEMENTATION PLANNING OR EXECUTION.`

The core architecture is now stable enough that additional abstract layers are more likely to over-engineer than improve it. The highest-value remaining actions are empirical, but they must wait for Issue #12 terminal evidence and subsequent explicit authorization.

Before any transition to `writing-plans`, the user should approve/reject the architectural deltas in this review, especially:

1. immutable shared contracts during Pilot 1 instead of live epoch bumps;
2. `PILOT_BASE_SHA` terminology and explicit portfolio base-drift states;
3. backup/bootstrap metadata outside canonical main;
4. authoritative ledger vs issue-mailbox precedence;
5. deterministic READY priority rule;
6. named session/controller/host-loss recovery scope;
7. controlled-canary + real-portfolio makespan measurement model.

Until then, this document remains planning history only.