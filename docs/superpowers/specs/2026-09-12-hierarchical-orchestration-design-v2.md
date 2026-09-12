# Hierarchical Continuous-Parallelism Orchestration Design v2

**Status:** DRAFT FOR USER REVIEW — planning only; no controller execution authorization.  
**Date:** 2026-09-12  
**Branch:** `planning/superpowers-orchestration-v2`  
**Consolidates:**
- `docs/superpowers/specs/2026-09-12-hierarchical-orchestration-design.md`
- `docs/audits/2026-09-12-hierarchical-orchestration-refinement-pass2.md`
- earlier rolling-frontier and multi-controller planning on `planning/continuous-parallelism-v1`

This v2 document is the preferred current design draft. Earlier documents remain durable planning history and should not be deleted.

---

## 1. Design goal

Minimize end-to-end wall-clock time while preserving correctness, provenance, Gate semantics, user authorization, and recoverability.

The design combines five layers:

1. **Gate/task decomposition** into independently reviewable task packets;
2. **rolling-frontier subagent scheduling** inside each Codex controller;
3. **parallel top-level Codex controllers** over disjoint authorized scopes;
4. **deferred portfolio integration** into one dedicated integration branch during the first pilot;
5. **final whole-portfolio certification and explicit promotion** to canonical `main`.

Success is measured by faster **accepted milestone throughput**, not by maximizing visible agent count.

---

## 2. Pilot topology

The first multi-controller experiment uses a frozen canonical base and no live writes to `main`.

```text
                 terminal verified main SHA
                         │
                freeze tag + git bundle
                         │
        ┌────────────────┴────────────────┐
        │                                 │
        ▼                                 ▼
 Controller A                         Controller B
 controller branch                   controller branch
 rolling frontier                    rolling frontier
 isolated children                   isolated children
        │                                 │
 immutable milestone A              immutable milestone B
        │                                 │
        └────────────────┬────────────────┘
                         ▼
               Portfolio Integrator
          portfolio/integration/<run_id>
                         │
             portfolio tests/certifiers
                         │
                 integration receipt
                         │
                 user integration gate
                         │
                       main
```

### Why deferred integration for Pilot 1

- prevents the experiment from continuously mutating the stable branch;
- reduces stale-base churn while controllers are active;
- makes rollback equivalent to abandoning the integration branch;
- avoids adding a permanently running third Codex before multi-controller value is demonstrated;
- gives a clean comparison against the existing single-controller workflow.

A continuously active Portfolio Integrator may be introduced in a later phase only if measured controller-to-controller dependencies make deferred integration a wall-clock bottleneck.

---

## 3. Canonical branch policy

During Pilot 1:

- canonical `main` is frozen at the verified pre-pilot SHA;
- controllers never write `main`;
- controller milestones are integrated only into `portfolio/integration/<run_id>`;
- final promotion to `main` occurs only after whole-portfolio verification and a user-owned integration decision;
- if external work advances `main` during the pilot, the run records `BASE_MAIN_ADVANCED` and does not silently rebase the experiment.

The Portfolio Integrator remains the sole actor that may prepare the candidate integrated state; the user still owns the final merge/promotion decision.

---

## 4. Authority hierarchy

```text
explicit user authorization
  > frozen architecture decisions
  > versioned Gate spec / erratum
  > approved design
  > implementation plan
  > controller task packet
  > controller ruling
  > child implementation choice
```

No process skill, controller, or child widens higher authority.

Every packet declares:

```text
design_state
plan_state
authorization_state
outcome_gate
maturity_target
```

If a packet lacks authority for behavior-changing work, it remains planning-only or blocked regardless of spare agent capacity.

---

## 5. Gate maturity model

```text
M0_NOT_STARTED
M1_CONTRACTED
M2_SCAFFOLDED
M3_SYNTHETIC_READY
M4_OUTCOME_GATED_READY
M5_GATE_EVIDENCE_COMPLETE
```

The portfolio strategy is to move every separately authorized reversible surface toward `M4` early, while preserving evidence-dependent `M5` barriers.

This replaces vague percentages as the execution contract while retaining percentages as informal progress summaries if useful.

---

## 6. Gate overlap semantics

### Gate 0

Current Issue #12 remains authoritative until terminal. Future work depends on its actual result.

- residual synthetic closure may continue if `NEEDS_WORK`;
- real-run readiness may advance to `M4` under separate authorization;
- scored real Gate-0 execution remains separately gated.

### Gate 1

Preparatory work can reach `M4` after explicit authorization:

- preregistration;
- source-disjoint benchmark protocol;
- capability/representation interfaces;
- fake/provider-neutral seams;
- synthetic benchmark harness and policy tests.

Actual benchmark execution/winner selection waits for valid Gate-0 evidence, frozen preregistration, and named execution authorization.

### Gate 2

Preparatory work can reach `M4`:

- capacity/fault questions;
- fault injection;
- resume/retry measurement harness;
- evidence-to-mechanism decision rules.

Actual queue/cache/vector/scheduler adoption waits for measured deficit evidence.

### Gate 3

Synthetic preparation is architecturally independent of archive scale and may overlap when explicitly authorized:

`candidate → source-native refinement → measured source PTS/frame → human decision → edit plan → render → QC`

Real/protected-media editing and production tool promotion remain separately gated.

---

## 7. Task packet authority

A controller receives READY task packet files, not a giant prompt containing the whole project history.

The normative packet format is:

`docs/plans/2026-09-12-controller-task-packet-contract.md`

Each packet contains:

- exact authority references;
- objective/non-objectives;
- hard/soft/shared-contract dependencies;
- path ownership;
- non-file resource leases;
- Superpowers routing;
- RED/GREEN/regression commands;
- debugging/review/completion rules;
- durable evidence paths;
- stop verdicts;
- immutable candidate handoff.

A controller Goal is only a scheduler directive pointing to assigned packets.

---

## 8. Superpowers method routing

Use skills by trigger, not as a decorative bundle.

Current normative routing draft:

`docs/plans/2026-09-12-superpowers-skill-routing-matrix.md`

Core routing:

```text
new architecture/interface → brainstorming
approved design but no exact plan → writing-plans
implementation isolation → using-git-worktrees
2+ independent ready packets → dispatching-parallel-agents + rolling frontier
one focused/coupled packet → subagent-driven-development
no-subagent execution → executing-plans
behavior change → test-driven-development
unexpected failure → systematic-debugging
candidate ready → requesting-code-review
review feedback → receiving-code-review
success/completion claim → verification-before-completion
human-owned final integration → finishing-a-development-branch
```

### Important incompatibility resolved

`subagent-driven-development` is not the global multi-writer scheduler because its current workflow assumes one implementation writer at a time. It remains useful for one focused/coupled packet. Independent packet parallelism uses `dispatching-parallel-agents` plus repository ownership rules.

---

## 9. Controller rolling-frontier loop

Each controller continuously executes:

```text
1. consume completed handoffs
2. verify durable memo/candidate/write scope
3. disposition + close child
4. integrate dependency-safe candidate into controller branch
5. run smallest required focused checks
6. launch fresh scoped review when slice is reviewable
7. recompute DAG ready frontier
8. apply stale-base/shared-contract/resource/backpressure gates
9. fill all useful available slots
10. continue while unrelated older lanes remain active
```

Barrier only for:

- true `ALL_OF` dependency;
- shared-contract update/freeze;
- controller final certification snapshot;
- portfolio final integration/certification.

---

## 10. Child lane state and stale-base safety

Every candidate child declares:

```text
base_sha
dependency_paths
write_paths
shared_contract_bindings
resource_leases
```

Before controller integration:

1. compare controller-branch changes since `base_sha`;
2. intersect with `write_paths`;
3. intersect with `dependency_paths`;
4. verify all shared-contract epochs remain current;
5. verify resource-side effects remained inside lease;
6. rerun exact task checks.

Outcomes:

```text
SAFE_TO_INTEGRATE
STALE_REVALIDATION_REQUIRED
STALE_REIMPLEMENTATION_REQUIRED
REJECTED_SCOPE_VIOLATION
```

No blind cherry-pick based solely on clean Git merge.

---

## 11. Shared-contract epochs

Normative draft:

`docs/plans/2026-09-12-shared-contract-epoch-protocol.md`

Rule: any semantic contract consumed by more than one active/near-term controller has exactly one owner per portfolio epoch.

Consumers are read-only and bind to `contract_id@epoch` plus exact frozen SHA.

Contract changes route through a durable request, owner implementation/review, Portfolio disposition, and consumer revalidation/reimplementation.

Do not promote single-controller internals to shared contracts prematurely.

---

## 12. Controller branch and mailbox ownership

Each controller owns exactly:

- its remote controller branch;
- its own GitHub controller issue;
- its controller ledger/receipts;
- assigned packet implementation paths;
- local child branches/worktrees.

Controllers do **not** edit Portfolio-owned manifest/registry/integration files.

Portfolio Integrator owns:

- portfolio issue;
- `portfolio/integration/<run_id>` branch;
- portfolio manifest;
- integration ledger;
- shared-contract registry;
- controller candidate disposition.

This mailbox-style separation prevents a shared coordination file from becoming a write hot spot.

---

## 13. Controller milestone contract

A controller publishes an immutable commit, never “whatever the branch points to now.”

Required handoff:

```text
STATUS
CONTROLLER
GATE/SCOPE
BASE_FROZEN_SHA
CONTROLLER_BRANCH
CANDIDATE_SHA
PACKETS_INCLUDED
RECEIPT
WRITE_PATHS
DEPENDENCY_PATHS
SHARED_CONTRACT_BINDINGS
RESOURCE_LEASE_SUMMARY
TESTS
REVIEWS
MATURITY_REACHED
BLOCKERS
DETAILS_PERSISTED=YES
```

A controller may continue working after publishing a milestone; later commits are not part of the submitted milestone.

---

## 14. Remote durability policy

### Controller branches

Push controller branches remotely because they are top-level long-lived execution surfaces and must survive controller/session loss.

### Child branches

Remain local by default. Their durable memo/candidate evidence is integrated into the controller branch before safe cleanup. Push a child branch only when a specific unresolved candidate must be preserved independently.

### Planning branches

Preserve full research/brainstorming/rejected alternatives without forcing raw planning into canonical `main`.

---

## 15. Worktree protection and cleanup

Controller worktrees are long-lived for the pilot and may be protected with Git worktree locking when supported.

Rules:

- create worktrees in approved ignored/out-of-tree locations;
- record all controller/child worktrees in manifests/ledgers;
- no controller prunes/removes another controller's worktree;
- no aggressive gc/reflog expiry/cleanup during active pilot;
- child worktrees close after durable disposition;
- controller worktrees remain until portfolio disposition and user integration decision.

---

## 16. Multi-dimensional concurrency budget

Do not use one integer for all parallelism.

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

A packet also has a resource class and explicit mutable resource leases.

Remote agent capacity may be high while heavy local test/media concurrency remains low.

---

## 17. Static leases for Pilot 1

The first pilot uses fixed per-controller allocations rather than dynamic borrowing.

Example categories:

```text
max child slots
max candidate writers
heavy-test slots
ffmpeg slots
temp root
output root
cache root
port range if required
```

Dynamic borrowing is deferred until the static pilot is understood. This makes performance failures attributable.

---

## 18. Backpressure

### Controller level

When completed candidate handoffs accumulate faster than the controller can integrate/review, stop spawning new candidate writers. Continue safe read-only review/test/planning work until backlog drains.

### Portfolio level

In Pilot 1 portfolio integration is deferred, so candidate milestone count is naturally bounded by the two controller deliverables. In later live-integration phases, introduce portfolio-level milestone backpressure before adding more controllers.

---

## 19. Backup/freeze activation gate

Before any multi-controller execution:

1. Issue #12 terminal state observed;
2. `main == origin/main` verified;
3. exact SHA recorded;
4. annotated `freeze/*` tag created/pushed non-force;
5. off-repository `git bundle --all` created;
6. `git bundle verify` passes;
7. bundle SHA-256 recorded;
8. recovery refs/worktrees preserved until separately dispositioned.

This freeze is the recovery anchor and Pilot 1 base.

---

## 20. Concurrency characterization before limit changes

Normative draft:

`docs/plans/2026-09-12-concurrency-characterization-protocol.md`

Do not change controller count and per-session child limit at the same time.

Characterize:

- effective one-session child capacity;
- two-session aggregate behavior;
- throttling/failures;
- local light/heavy test budget;
- FFmpeg synthetic budget;
- Git/worktree contention;
- integration throughput.

Use observed budgets for the pilot.

---

## 21. Pilot rollout

### Pilot 1

- exactly two top-level controllers;
- maximally disjoint authorized scopes;
- same frozen canonical base;
- roughly 8–12 useful children each **only if characterization supports it**;
- static local resource leases;
- no live Portfolio Integrator;
- immutable controller milestone at bounded target;
- deferred Portfolio integration/certification afterward.

### Expansion

Only if Pilot 1 shows net accepted-milestone wall-clock improvement with bounded rework:

- optionally add continuous Portfolio Integrator;
- move to 3 controllers / measured ~24–36 useful children;
- then 4 controllers / measured ~32–48 useful children if beneficial;
- increase per-session ceiling only if it is a proven bottleneck.

---

## 22. Custom skill strategy

Current decision: **do not create Gate-specific skills and do not create a rolling-frontier skill yet.**

Rationale and pressure-test plan:

`docs/plans/2026-09-12-custom-skill-candidate-evaluation.md`

A reusable `rolling-frontier-orchestration` skill may be created only if fresh agents without it exhibit repeatable baseline failures that repository instructions/current Superpowers do not prevent.

If created, it must follow `superpowers:writing-skills` RED/GREEN/REFACTOR and contain no Gate-specific project authority.

---

## 23. GitHub persistence tiers

### Tier A — canonical authority eventually merged to `main`

Only accepted current process contracts and concise decision summaries.

### Tier B — planning history on `planning/*`

Full brainstorming, six-cycle audits, research notes, rejected alternatives, superseded design drafts.

### Tier C — run evidence

Controller branches/issues, integration branch, portfolio manifests, receipts, metrics, lane memos.

Preserve rejected ideas with reconsideration triggers; do not delete them simply because a later design wins.

---

## 24. Failure handling

Stop new writers and preserve state on:

- authorization ambiguity;
- destructive/irreversible action requiring approval;
- security/no-egress violation;
- shared-contract ownership conflict;
- repeated stale/rework indicating wrong decomposition;
- host resource exhaustion;
- account/harness throttling that invalidates characterization;
- missing durable handoff;
- bounded remediation exhaustion;
- plan so broken that every forward path is guesswork.

Unexpected technical failures route through systematic debugging before fixes. Three failed fix hypotheses trigger architecture/design reconsideration.

---

## 25. Orchestration pressure tests

Before production pilot, validate at least:

- slow sibling does not create a global barrier;
- free slot is refilled immediately when new work becomes ready;
- same-path candidate writers are blocked;
- dependency-path change marks stale candidate even without write overlap;
- shared-contract epoch change invalidates consumers correctly;
- integration backlog activates writer backpressure;
- authorization/outcome-gated nodes never start merely to fill capacity;
- local heavy-execution budget is enforced independently of reasoning agents;
- lost/late child can be recovered from Git-backed ledger;
- controller milestone is exact immutable SHA;
- controller cannot self-merge into `main`.

These may begin as no-code simulations/canaries.

---

## 26. Pilot success criteria

Retain/expand the topology only if:

- accepted milestone wall-clock time improves materially versus single-controller baseline;
- zero competing canonical-main writers;
- zero undeclared shared-contract writer conflicts;
- no lost durable work;
- stale/revalidation/rework rates remain bounded;
- integration/certification remains tractable;
- local heavy-process contention does not erase gains;
- no authorization/evidence-gate bypass;
- Git operations remain non-force/recoverable;
- user intervention frequency does not increase materially.

Otherwise reduce controller/concurrency count while keeping durable packet evidence.

---

## 27. Rejected alternatives

Durable rejected ideas and reconsideration triggers are maintained at:

`docs/decisions/2026-09-12-orchestration-rejected-alternatives.md`

This prevents repeated rediscovery of previously rejected designs without new evidence.

---

## 28. Activation sequence after Issue #12

1. Observe and independently verify terminal Issue #12 state.
2. Reconcile this v2 planning branch against terminal `main`.
3. Self-review/revise any assumptions changed by actual Gate-0 implementation.
4. User reviews/approves the reconciled v2 design.
5. Use `superpowers:writing-plans` to create the exact implementation/process-activation plan.
6. Freeze/backup terminal `main`.
7. Characterize actual concurrency without production changes.
8. Record exact future authorization matrix for Gate preparatory/outcome work.
9. Materialize READY task packets with exact paths/tests from terminal repository state.
10. Run orchestration pressure tests; decide whether a custom skill is warranted.
11. Launch two-controller Pilot 1.
12. Run deferred Portfolio integration/certification.
13. Present final integration choice to user.
14. Decide whether to scale controllers/limits or fall back.

---

## 29. Current design verdict

**DESIGN_READY_FOR_USER_REVIEW, BUT EXECUTION MUST WAIT FOR ISSUE #12 TERMINAL RECONCILIATION.**

Further abstract brainstorming has diminishing returns. The next high-value inputs are empirical:

- Issue #12 terminal repository state;
- runtime concurrency characterization;
- orchestration pressure-test behavior;
- Pilot 1 throughput/rework metrics.

Until those inputs exist, do not generate final Codex controller Goals, do not raise concurrency limits, and do not create custom skills.
