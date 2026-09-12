# Project-Wide Continuous Parallelism Roadmap

**Status:** DRAFT / future orchestration plan.  
**Activation:** only after the currently running Issue #12 reaches a terminal state and the user explicitly activates the next phase.  
**Branch:** `planning/continuous-parallelism-v1`  
**Base:** `0c557d38723d953c6ef6091d1b141d18ab669d89`  
**Refinement basis:** `docs/audits/2026-09-12-six-cycle-continuous-parallelism-refinement.md`.

This document changes **process topology**, not product architecture. It does not authorize Gate 1–3 implementation, provider/cloud access, model downloads, real-archive processing, or any other scope currently prohibited by `AGENTS.md` and the governing issues.

## 1. Goal

Minimize end-to-end wall-clock time by treating the project as a continuously updated dependency graph rather than a sequence of coarse agent waves or fully serial gates.

The operating principle is:

> Keep every available subagent slot occupied with useful, authorized, dependency-safe work whenever such work exists; close and replace completed children immediately; serialize only true dependencies, canonical integration, and required certification barriers.

Concurrency is a capacity, not a target. The process never creates duplicate or conflicting work merely to display 24 active agents.

## 2. What changes from the current process

Current repository policy is already parallel-first, but its dominant topology is wave-oriented. This roadmap replaces the global-wave assumption with a **rolling frontier**.

Old default:

```text
freeze → spawn wave → wait for whole wave → integrate → review → next wave
```

Future default:

```text
ready frontier → fill useful slots
      ↓
child finishes → verify/persist/close → integrate if safe
      ↓
recompute DAG immediately → spawn newly ready work
      ↓
unrelated older children continue running
```

A full barrier is used only when a downstream node has a real all-of dependency, when a shared canonical state must be frozen, or when certification requires one immutable review SHA.

## 3. Maturity model: replace vague cross-gate percentages

The user's intended strategy is to move several parts of the project to high maturity before forcing every predecessor to 100%. Percentages such as 70% or 85% are useful intuition but poor execution contracts. Use these states instead:

| State | Meaning | May overlap with predecessor gate? |
|---|---|---|
| `M0_NOT_STARTED` | no accepted work | yes, if authorized |
| `M1_CONTRACTED` | question, interfaces, authority, success/failure rules frozen | often yes |
| `M2_SCAFFOLDED` | provider-neutral/local skeletons, fake seams, fixtures, test harnesses exist | yes when separately authorized |
| `M3_SYNTHETIC_READY` | reversible synthetic implementation and deterministic tests pass | yes when outcome-independent and separately authorized |
| `M4_OUTCOME_GATED_READY` | all preparatory work complete; only predecessor evidence/promotion decision blocks execution | yes; then wait |
| `M5_GATE_EVIDENCE_COMPLETE` | actual gate question executed/validated under its governing protocol | no substitute; requires gate-specific evidence |

The portfolio objective is to advance every authorized independent surface toward `M4_OUTCOME_GATED_READY` as early as possible, while preserving hard evidence gates for promotion to `M5`.

## 4. Gate overlap policy

### Gate 0

Current implementation/closeout remains governed by the active Gate-0 issues. Do not change Issue #12 while it is running.

If Issue #12 ends `COMPLETE`, Gate 0 synthetic implementation is the stable base for later planning. If it ends `NEEDS_WORK`, apply the rolling-frontier method first to the residual Gate-0 blocker set; do not bypass those blockers with later outcome-dependent work.

### Gate 1 — representation/capability benchmark

Architecture rule: actual Gate-1 benchmark promotion requires a **valid Gate-0 result plus preregistration**.

Before that evidence exists, and only after separate user approval, Gate 1 may advance through reversible preparation such as:

- benchmark protocol drafting;
- arm/capability interface contracts;
- source-disjoint fixture generators;
- fake/local provider-neutral adapters;
- metric/evaluation harness scaffolding;
- policy/retention/egress test matrices;
- benchmark result schemas and synthetic oracles;
- preregistration template preparation.

Do **not** execute a real Gate-1 benchmark, select a winner, access providers, download models, or convert hypotheses into production decisions before the actual Gate-1 authorization/promotion conditions are met.

### Gate 2 — reliability/scale

Architecture rule: actual scale/resume infrastructure is justified only by a **measured workload or recovery deficit**.

Before such evidence exists, and only after separate approval, prepare reversible evidence tooling:

- capacity/fault test protocol;
- synthetic fault-injection fixtures;
- resume/retry acceptance matrices;
- measurement harnesses;
- queue/cache/vector-store decision templates;
- interface boundaries that do not instantiate a durable queue/vector service prematurely.

Do not build/adopt scale infrastructure just because future archive size is large. `M4_OUTCOME_GATED_READY` means the fault/capacity experiment is ready to run, not that the infrastructure has already been selected.

### Gate 3 — editing/QC

Architecture rule: Gate 3 is an **independent editing/QC branch** and is not dependent on archive scale.

After separate authorization, substantial synthetic preparation may overlap earlier than Gate 2, provided the typed timing/evidence boundary remains intact:

`candidate → source-native refinement → measured source PTS/frame → human decision → edit plan → render → QC`.

Preparatory work may include:

- typed edit-plan/interface schema;
- synthetic source-native timing fixtures;
- timeline round-trip fixtures;
- fake human-decision records;
- render/QC acceptance test design;
- OTIO/Premiere/FFmpeg adapter contract comparisons without selecting a production winner.

Actual editing/export/render execution on protected/real media and any production tool promotion remain separately gated.

## 5. Scheduler data model

Every substantial future multi-agent run maintains these process records in its main-owned ledger:

```text
run_id
canonical_sha
max_concurrency
active_lanes[]
ready_frontier[]
integration_backlog[]
review_backlog[]
authorization_gated[]
outcome_gated[]
```

Each active lane additionally records:

```text
lane_id
role = writer | test_oracle | reviewer | planner | certifier
base_epoch
base_sha
dependency_paths[]
write_paths[]
status
handoff_commit
```

Candidate writers have exclusive `write_paths`. Review lanes can overlap read surfaces but must have distinct questions.

## 6. Continuous rolling-frontier algorithm

The main agent repeatedly performs this control loop without waiting for a coarse wave to finish:

```text
1. Consume any completed child handoffs.
2. Verify durable memo + candidate commit + declared write scope.
3. Record disposition and close/inactivate completed child immediately.
4. Integrate any candidate whose dependencies are satisfied and whose stale-base check passes.
5. Run the smallest deterministic/focused checks needed by that integration.
6. Launch fresh review as soon as an integrated slice is reviewable.
7. Recompute the task DAG and ready frontier.
8. Apply writer backpressure if canonical integration is falling behind.
9. Fill every remaining useful slot with the highest-priority ready work.
10. Continue while older unrelated lanes remain active.
```

The loop stops only when:

- the governing task is complete;
- all remaining work is authorization-gated or outcome-gated;
- a required destructive/security/user decision is unresolved;
- or a bounded remediation/certification limit requires a `NEEDS_WORK` closeout.

## 7. Multi-epoch execution and stale-base safety

A rolling frontier cannot require every active child to share one global SHA, because newly unblocked tasks should start immediately from newer canonical state while unrelated older work is still active.

Therefore implementation uses **epochs**:

- each lane starts from one exact immutable `base_sha`;
- a set of related review/certification lanes still uses the same frozen SHA;
- a newly unblocked implementation lane may start from a newer canonical SHA even if older unrelated lanes are still running.

Before integrating a candidate based on an older epoch, main compares canonical changes since its base with:

1. the candidate's `write_paths`;
2. its declared `dependency_paths`.

Disposition:

- no intersection → candidate may be integrated after normal tests;
- dependency/write intersection → `STALE_REVALIDATION_REQUIRED`; rebase/retest or respawn before acceptance;
- ambiguous dependency declaration → reject/park rather than guessing.

This rule is what permits continuous parallelism without sacrificing correctness.

## 8. Decomposition rules for one large task

Never split a shared implementation file among multiple writable children merely to increase concurrency.

Instead expose parallel ownership surfaces, for example:

```text
core implementation A
core implementation B (disjoint path)
fixture family 1
fixture family 2
negative/error oracles
property/determinism tests
security/policy tests
schema/static consistency
review: correctness
review: failure semantics
review: provenance/security
documentation/receipt
next-frontier preparation
```

A test/oracle lane may start early only when the interface it targets is frozen. If the expected interface is still being designed, that lane remains blocked rather than speculating.

## 9. Pool saturation and priority

Configured ceiling should remain whatever the current trusted Codex configuration exposes (currently designed around approximately 24 child slots). The scheduler uses the maximum useful subset.

Priority order:

1. **critical-path unlockers** — nodes whose completion unlocks the longest/largest downstream chain;
2. **current blockers** — security, contract, test, or integration defects preventing downstream work;
3. **independent implementation** — authorized non-conflicting production/synthetic work;
4. **imminent tests/reviews/oracles** — work that shortens integration/certification latency;
5. **reversible future preparation** — only when separately authorized and not stealing capacity from a more critical ready node.

A free slot with ready work is acceptable only for a recorded reason.

## 10. Idle-slot taxonomy

Every idle slot observed during a substantial run is explained as one of:

- `NO_READY_WORK`
- `WRITE_CONFLICT`
- `AUTHORIZATION_GATED`
- `OUTCOME_GATED`
- `INTEGRATION_BACKPRESSURE`
- `UNDER_DECOMPOSED`

If `UNDER_DECOMPOSED`, main must attempt one further safe partition of the task before accepting the idle capacity.

This makes "why are only two agents active?" answerable from durable process evidence rather than intuition.

## 11. Integration backpressure

The main agent remains the sole canonical integrator, so uncontrolled writer concurrency can create an integration queue larger than the work it saves.

Default process threshold:

```text
integration_backlog_limit = min(6, ceil(max_concurrency / 4))
```

At a 24-child ceiling, six completed candidate handoffs awaiting integration trigger backpressure.

While backpressure is active:

- do not spawn more candidate writers;
- continue safe reviewers, deterministic checks, test/oracle work, and next-frontier preparation;
- main drains integration/backlog;
- writer slots reopen as soon as backlog falls below threshold.

The threshold is intentionally tunable from measured throughput and is not a product architecture decision.

## 12. Review and certification topology

Review also becomes rolling.

As soon as an integrated slice is stable enough to review:

- launch its fresh scoped reviewer(s);
- do not wait for unrelated writers;
- persist findings independently;
- collect remediation at the next necessary integration boundary.

Do not let rolling review become an unbounded reviewer→patch loop. Existing bounded-convergence rules remain:

- deterministic/static checks before another reviewer generation;
- union justified blockers;
- bounded remediation generations;
- final whole-state certification from one frozen canonical SHA.

Final certification remains a barrier because all certifiers must inspect one immutable integrated state.

## 13. Process metrics

Primary metric:

```text
useful_saturation = active_useful_lanes /
                    min(max_concurrency, ready_authorized_nonconflicting_work)
```

Track also:

- critical-path elapsed time;
- child completion → disposition latency;
- integration backlog high-water mark;
- idle-slot time by reason;
- number of stale-base revalidations;
- candidate rejection/rework rate;
- reviewer/remediation generations;
- mean and p95 lane duration by role.

The target is high useful saturation **without increasing rework or invalid integration**.

## 14. Activation plan after Issue #12

### Step A — observe actual terminal state

Do not assume Issue #12 will finish `COMPLETE`. Fetch final canonical SHA, ledger, implementation receipt, open blockers, and all subagent dispositions.

### Step B — reconcile this planning branch

This plan was intentionally authored from pre-Issue-12 main so it could not interfere with the running Codex task.

After Issue #12 ends:

1. fetch latest main;
2. compare this planning branch with current process docs;
3. revise only where actual Issue-12 evidence changed assumptions;
4. rebase/cherry-pick these new planning documents or recreate them on latest main without rewriting Issue-12 history.

### Step C — activate process contract

Only after review, update the live process documents (`AGENTS.md` and `SUBAGENT_LANE_PROTOCOL.md`) to add:

- rolling frontier as default;
- multi-epoch lane rules;
- dependency/write-path stale-base checks;
- integration backpressure;
- idle-slot taxonomy and saturation metric;
- rolling review behavior.

Do not modify historical run ledgers.

### Step D — decide scope of future authorization

If Gate 0 is complete, request/record a separate user authorization that explicitly distinguishes:

- allowed reversible/preparatory Gate-1/2/3 work;
- forbidden outcome-gated execution until promotion criteria are met;
- provider/model/network/real-media permissions, which remain denied unless separately granted.

### Step E — create a project-wide DAG

Create a durable roadmap where each node carries:

```text
gate
maturity_target (M1–M5)
dependencies
authorization_state
outcome_gate
write_ownership
dependency_paths
expected tests/reviews
critical_path_weight
```

Then execute the rolling-frontier scheduler across every authorized node rather than completing each gate in a monolithic sequence.

## 15. Expected practical behavior

With this policy, a future session should look like this:

```text
24 available child slots

Gate-X critical writer A ───────────────┐
Gate-X writer B ───────────────┐        │
fixtures 1 ───────┐            │        │
fixtures 2 ──────────┐          │        │
negative oracle ───────┐        │        │
security test ────────────┐     │        │
review previous slice ───────┐  │        │
future authorized prep ────────┐│        │
...                              │        │
                                 ▼        │
                         durable handoff   │
                                 ▼        │
                         close child       │
                                 ▼        │
                         integrate/check   │
                                 ▼        │
                         DAG recompute     │
                                 ▼        │
                         refill slot       │
                                          ▼
                                 unrelated lanes continue
```

The desired behavior is therefore not "20 agents once." It is **a continuously refilled pool** across the entire authorized project frontier.

## 16. Non-negotiable safeguards

Continuous parallelism never overrides:

- exact user authorization;
- gate promotion/evidence requirements;
- Luna Medium child policy unless user later changes it;
- main-agent-only canonical integration;
- isolated worktrees/branches and durable lane memos;
- exclusive writer ownership;
- strict TDD for behavior changes;
- evidence/provenance/time-domain contracts;
- no-egress/provider/media restrictions;
- bounded remediation/certification;
- safe non-force synchronization.

## 17. Final planning decision

**Adopt after current-task closeout, subject to reconciliation with actual Issue #12 results.**

The project should move from coarse parallel waves to a rolling, continuously saturated DAG scheduler. Later gates should be advanced concurrently to the highest reversible maturity state allowed by evidence and explicit user authorization, while true outcome gates remain hard barriers. This gives the user the desired "do the broad bulk in parallel, leave only irreducibly serial closure work" strategy without turning concurrency into speculative implementation or merge debt.
