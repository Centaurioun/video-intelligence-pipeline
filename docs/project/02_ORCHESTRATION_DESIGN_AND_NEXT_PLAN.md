# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration design  
**Update frequency:** only after material orchestration/design changes  
**Execution authority:** none created by this document

---

## 1. Current Preferred Architecture

The current preferred direction is:

# Hierarchical Continuous Parallelism

The objective is minimum wall-clock time to accepted/certified portfolio milestones while preserving correctness, evidence discipline, Git recoverability, and authorization boundaries.

Core concepts:

- explicit task/Gate decomposition;
- continuous rolling-frontier scheduling;
- multiple top-level controllers only for genuinely disjoint scopes;
- exclusive writer ownership;
- immutable dependency/candidate bindings;
- immutable first-pilot shared-contract SHAs;
- adaptive rather than blindly maximal concurrency;
- durable Git-backed receipts/ledgers;
- controlled deferred portfolio integration;
- whole-state certification before canonical promotion.

Optimize accepted milestone throughput, not visible agent count.

---

## 2. Rolling-Frontier Scheduling

Avoid unnecessary coarse waves of:

`spawn whole wave → wait for slowest child → integrate → next wave`

Preferred behavior:

`completed handoff`
→ `verify/disposition`
→ `integrate when dependency-safe`
→ `recompute READY frontier`
→ `immediately dispatch newly unblocked useful work`

Unrelated older work may continue.

A barrier exists only for a real dependency, shared-contract freeze, canonical-state requirement, or certification boundary.

READY is dependency-materialized, not merely path-nonconflicting. For behavior-changing work, required RED evidence is a hard prerequisite.

---

## 3. Superpowers Routing

Use Superpowers skills by trigger:

- architecture/interface design → `brainstorming`
- approved design → `writing-plans`
- isolated implementation → `using-git-worktrees`
- genuinely independent packets → `dispatching-parallel-agents`
- focused/coupled plan execution → `subagent-driven-development` when appropriate
- behavior change → `test-driven-development`
- unexpected failure → `systematic-debugging`
- candidate completion → `requesting-code-review`
- incoming review feedback → `receiving-code-review`
- completion claim → `verification-before-completion`
- skill creation/editing → `writing-skills`

Do not stack every skill into every prompt.

Do not create Gate-specific skills merely to store project rules.

A reusable `rolling-frontier-orchestration` skill remains only a candidate and should be authored only if baseline pressure tests demonstrate repeated failure without it.

---

## 4. First Multi-Controller Pilot

Pilot 1 is a controlled experiment, not the final topology.

Preferred first-pilot shape:

```text
immutable PILOT_BASE_SHA
        │
   ┌────┴────┐
   │         │
Controller A Controller B
   │         │
immutable   immutable
candidate   candidate
   └────┬────┘
        │
portfolio/integration/<run>
        │
whole-state verification
        │
user promotion gate
        │
       main
```

Controllers do not write canonical `main` directly.

Pilot 1 uses exactly two top-level controllers unless a later approved plan says otherwise.

Long-term north star remains measured expansion toward 3–4 controllers and broader authorized cross-Gate reversible work if accepted-milestone throughput justifies the complexity.

---

## 5. Pilot-1 Shared Contracts

Cross-controller shared contracts are frozen at exact SHAs for Pilot 1.

If one must change:

- persist a change request;
- park only the affected dependency cone;
- continue unrelated work;
- do not silently advance the shared contract in-run;
- explicitly rebaseline affected work after approval.

Mutable contract epochs are a later-phase mechanism only if measured evidence justifies them.

---

## 6. Concurrency Strategy

Do not equate reasoning-agent concurrency with heavy local execution concurrency.

Characterize separately:

- effective Codex child-thread capacity;
- aggregate capacity of simultaneous top-level sessions;
- candidate-writer capacity;
- pytest/heavy local-process contention;
- FFmpeg contention;
- Git/worktree contention;
- integration throughput;
- stale/rework rate.

Do not increase configured limits from 24 to a larger number merely because the value exists.

Possible rollout:

`single-controller canary`
→ `two-controller pilot`
→ `measure`
→ `3-controller expansion if beneficial`
→ `4-controller expansion if beneficial`

Higher aggregate concurrency is a measured optimization target, not a quota.

---

## 7. Task Packets

Future execution work should be defined in durable task packets rather than giant conversational prompts.

Packets should bind at least:

- packet ID / Gate / objective / non-objectives;
- design/plan/authorization state;
- maturity target;
- hard/soft dependencies;
- exact immutable dependency receipts/candidate SHAs at activation;
- shared-contract bindings;
- exclusive write paths;
- dependency paths;
- resource leases;
- Superpowers routing;
- RED expectation and command;
- GREEN/regression commands;
- review scopes;
- forbidden side-effect checks;
- evidence paths;
- immutable handoff format;
- stop verdicts.

Role labels do not determine READY priority. Dependency state, TDD legality, critical-path impact, and blocking status do.

---

## 8. Portfolio Integration

For Pilot 1, integration is deferred until bounded controller milestones are produced.

Portfolio Integrator responsibilities include:

- verify exact candidate SHAs and receipts;
- reconcile against current canonical state if base advanced;
- integrate only dependency-compatible candidates;
- run whole-state tests/static/security checks;
- run bounded certification;
- produce a certified integration candidate;
- never silently rebase/merge through semantic conflicts.

Continuous live Portfolio Integration remains deferred unless Pilot 1 shows deferred integration itself is the dominant bottleneck.

---

## 9. Evidence / Closeout Semantics

Future controller/run closeout should distinguish:

- `CERTIFIED_CANDIDATE_SHA`;
- `CLOSEOUT_HEAD_SHA`;
- `REMOTE_DURABILITY` observation.

A bookkeeping commit cannot truthfully self-attest its own final SHA from inside itself.

READY records should likewise bind exact upstream candidate/receipt evidence rather than retroactively describing blocked work as READY.

---

## 10. Current Sequencing Amendment

Known Gate-0 residual synthetic-certification blockers will be closed **before** Pilot 1.

Reason: Pilot 1 should measure multi-controller orchestration rather than confound that experiment with known Gate-0 conformance remediation.

Immediate sequence:

`narrow Gate-0 residual closure`
→ `fresh COMPLETE synthetic certification`
→ `Pilot-1 activation plan`
→ `bootstrap/freeze/backup`
→ `concurrency characterization`
→ `exact packets + authorization matrix`
→ `two-controller Pilot 1`
→ `measured disposition`
→ `possible 3–4 controller expansion`

For the exact current residual blockers and next planning target, read `01_CURRENT_STATE_AND_HANDOFF.md`.

---

## 11. Planning History

Detailed orchestration planning history is preserved primarily on:

`planning/superpowers-orchestration-v2`

Important planning/audit artifacts include the v2 design, independent v3 review, user clarification/consistency pass, and post-Issue-12 terminal reconciliation.

Do not rewrite or delete rejected alternatives merely because a newer design exists.

Current repository-level handoff files summarize the preferred interpretation; detailed historical reasoning remains in planning history.
