# Six-Cycle Refinement — Multi-Controller / Multi-Codex Execution

**Status:** planning-only process proposal; not active for the currently running Issue #12 and not an authorization for Gate 1–3 execution.  
**Planning branch:** `planning/continuous-parallelism-v1`  
**Parent process proposal:** `docs/audits/2026-09-12-six-cycle-continuous-parallelism-refinement.md`  
**User intent:** after the current Codex task reaches a terminal state, reduce wall-clock time further by running more than one top-level Codex controller concurrently, each with its own useful Luna Medium subagent pool, while preserving durable GitHub-backed evidence, branch isolation, gate semantics, and recoverability.

## Executive verdict

**ACCEPT WITH ARCHITECTURAL MODIFICATION.**

Running multiple Codex instances concurrently can shorten the project substantially, but only if the project changes from "many main agents touching the same canonical branch" to a **portfolio controller topology**:

- each top-level Codex instance is a **controller** with its own controller branch/worktree and explicit gate/subsystem scope;
- children remain isolated subagent lanes under that controller;
- controllers never write directly to canonical `main`;
- exactly one **portfolio integrator** is allowed to write/advance canonical `main`;
- controller candidate milestones are immutable SHAs, not moving-branch assumptions;
- shared interfaces/contracts have one owner and are frozen before dependent controllers consume them;
- cross-gate work is limited by authorization and outcome/evidence gates;
- global concurrency is increased adaptively from measured throughput, not by blindly multiplying `24 × number_of_controllers`.

This preserves the user's intended speedup while preventing race conditions, merge debt, stale-base integration, and silent evidence-gate bypass.

---

## Cycle 1 — Correct the top-level concurrency topology

### Raw idea

Run two, three, or four Codex instances at the same time; each may itself run up to roughly 24 subagents.

### Hidden failure mode

The current repository process says the main agent is the sole canonical integrator. If four independent top-level Codex instances all believe they are "the main agent" and each fetches/pushes `main`, the system creates race conditions:

- controller A advances `main` while controller B is still integrating from an older base;
- two controllers may write shared contracts or process docs;
- end-of-turn synchronization can turn into repeated behind/diverged states;
- one controller may validate against a SHA another controller has already superseded;
- child evidence can be valid locally but integrated under incompatible assumptions.

### Refinement

Introduce two levels:

```text
PORTFOLIO INTEGRATOR  (sole canonical main writer)
        │
        ├── Controller G0   → controller/gate0/... branch
        ├── Controller G1   → controller/gate1/... branch
        ├── Controller G2   → controller/gate2/... branch
        └── Controller G3   → controller/gate3/... branch
              │
              └── isolated Luna Medium child lanes
```

A controller is "main" only inside its controller branch domain. It is **not** a canonical-main integrator.

Every controller milestone publishes:

- `controller_id`;
- `base_main_sha`;
- `controller_branch`;
- immutable `candidate_sha`;
- declared read/dependency surface;
- declared write surface;
- test/verifier evidence;
- durable controller ledger;
- blockers and gate/maturity state.

Only the portfolio integrator may accept/reject/cherry-pick/merge that exact candidate into canonical `main`.

### Result

Multiple Codex instances become safe because they are parallel **branch controllers**, not competing canonical integrators.

---

## Cycle 2 — Preserve real gate semantics while allowing overlap

### Raw idea

Give Gate 0, Gate 1, Gate 2, and Gate 3 to separate Codex instances and let each finish as much as possible.

### Hidden failure mode

The four gates are not symmetric.

- Gate 1 actual benchmark/promotion requires a valid Gate-0 result plus preregistration.
- Gate 2 actual scale/resume mechanism adoption requires measured capacity/recovery evidence.
- Gate 3 editing/QC is architecturally independent of archive scale, but real editing/rendering on protected media is separately gated.
- Current authorization remains Gate-0 local/synthetic only; planning future work is allowed, execution is not.

Therefore "finish Gate 1" before Gate 0 evidence exists would silently invent a result or preselect a model/provider. "Finish Gate 2" before measuring a deficit would build infrastructure the architecture explicitly rejected.

### Refinement

Each controller receives a **maturity target**, not a vague percentage:

- `M1_CONTRACTED`
- `M2_SCAFFOLDED`
- `M3_SYNTHETIC_READY`
- `M4_OUTCOME_GATED_READY`
- `M5_GATE_EVIDENCE_COMPLETE`

Before predecessor evidence exists, Gate 1/2/3 controllers may only advance reversible/preparatory nodes to the highest separately authorized maturity state. Outcome-gated nodes are marked `BLOCKED_OUTCOME_GATE`, not guessed.

Controller goals therefore become:

- Gate 0 controller: advance real-run readiness or residual implementation as authorized; actual protected-media execution still requires explicit authorization.
- Gate 1 controller: prepare protocol/interfaces/fixtures/harness/preregistration to M4; no actual benchmark/winner selection before valid Gate 0 + authorization.
- Gate 2 controller: prepare capacity/fault/resume measurement harness to M4; do not adopt queue/cache/vector infrastructure before measured need.
- Gate 3 controller: prepare typed edit/refinement/render/QC synthetic contracts to M3/M4; no protected-media render/export or production tool promotion without authorization.

### Result

All four controllers can make progress without violating evidence gates, but their stop lines are explicit.

---

## Cycle 3 — Make backup/freeze a real recovery control, not just a branch copy

### Raw idea

Take a backup before the multi-controller experiment and keep it immutable.

### Hidden failure mode

A normal backup branch is movable and therefore not truly immutable. It also may omit local recovery branches/worktrees that contain useful candidate history.

### Refinement

Immediately **after the current Issue #12 reaches a terminal state and canonical sync is verified**, create a three-layer freeze before activating multi-controller execution:

### Layer A — canonical content-addressed freeze

Record exact canonical SHA in:

`docs/backups/pre-multicontroller-<timestamp>-manifest.md`

The SHA itself is immutable by Git design.

### Layer B — human-readable annotated tag

Create an annotated tag such as:

`freeze/pre-multicontroller-20260912-<shortsha>`

The operating rule is: never force-move or delete a `freeze/*` tag. Prefer a signed tag if the local signing setup is already available; lack of signing is recorded rather than improvised.

### Layer C — off-repository Git bundle

Create a local/off-repo bundle containing all relevant refs:

`git bundle create <safe-backup-path>/video-intelligence-pre-multicontroller-<timestamp>.bundle --all`

Then compute SHA-256 of the bundle and record the path/hash in the backup manifest. The bundle must not be committed into the repo.

Before declaring the freeze valid, verify the bundle:

`git bundle verify <bundle>`

and record the output.

### Additional preservation rule

Do not delete historical Issue #9/#10 recovery branches/worktrees merely to make the repository tidy before backup. The freeze manifest lists which refs were included and which local-only surfaces intentionally remain outside the canonical branch.

### Result

The project has a recoverable canonical SHA, a named freeze point, and an independent full Git bundle before high-concurrency experimentation.

---

## Cycle 4 — Replace naive `24 × N` scaling with adaptive global concurrency

### Raw idea

Raise each Codex instance to 24–25 subagents; with two instances this becomes ~50, and perhaps later four instances.

### Hidden failure mode

The useful limit is not only the per-session subagent setting. Real bottlenecks include:

- account/harness global thread quotas;
- worktree creation and Git metadata contention;
- local CPU/RAM/IO from test/FFmpeg/Python processes;
- controller integration throughput;
- shared interface review latency;
- duplicate review/test work;
- stale-base rework when canonical state advances quickly.

Blindly starting 4 × 24 children can produce more rework than speed.

### Refinement

Use a **global concurrency budget** controlled by a portfolio manifest. Per-controller limits are allocations inside that budget.

Recommended rollout:

1. **Pilot A:** 2 controllers, target total 16–24 active useful children; usually 8–12 per controller.
2. Measure for one bounded run:
   - useful saturation;
   - child completion→controller disposition latency;
   - controller milestone→portfolio integration latency;
   - stale/revalidation rate;
   - test-resource contention;
   - Git/worktree failure rate;
   - account/harness throttling.
3. If stable, **Pilot B:** raise global target to 32–36 useful children across 3 controllers.
4. If still stable and useful frontier exists, allow **48-ish total useful children** across 4 controllers.
5. Do not increase further merely because configuration permits it.

Per-controller capacity remains a ceiling, not a quota. A controller with only six ready safe lanes runs six.

### Controller backpressure

Each controller retains its local integration-backlog throttle. In addition, the portfolio integrator maintains:

`controller_candidate_backlog_limit = 2 × active_controller_count`

When too many controller milestones await portfolio integration, controllers may continue review/tests/planning but should stop creating large new shared-interface candidates until backlog drains.

### Result

The project can reach 40–50 concurrent children when evidence says it helps, without assuming that 50 is inherently faster than 20.

---

## Cycle 5 — Solve cross-controller ownership, stale-base, and shared-contract races

### Raw idea

Each gate/controller and its subagents work on their own branches, so they should not interfere.

### Hidden failure mode

Branches prevent Git write collisions, but not semantic collisions. Gate controllers may independently modify:

- shared identity/evidence contracts;
- typed time-domain interfaces;
- policy schemas;
- adapter abstractions;
- common test utilities;
- process documents.

Two branches can merge cleanly while implementing incompatible interfaces.

### Refinement

Create a **Portfolio Controller Manifest** that assigns every planned node:

```text
node_id
gate
controller_id
maturity_target
authorization_state
outcome_gate
base_main_sha
write_paths
dependency_paths
shared_contracts_consumed
shared_contract_owner
acceptance_tests
critical_path_weight
```

Rules:

1. Every shared contract has exactly one controller owner for a given epoch.
2. Consumer controllers may read frozen shared-contract SHAs but may not edit them.
3. If the shared-contract owner changes a consumed contract, dependent controller work becomes `STALE_REVALIDATION_REQUIRED`.
4. Controller candidate integration uses the same intersection logic already designed for subagent epochs, but at controller scale.
5. The portfolio integrator verifies exact `candidate_sha`; it never integrates "whatever the branch currently points to".
6. Controller branches are long-lived work surfaces, but **milestones are immutable commit SHAs**.
7. A controller may continue after publishing a milestone; later commits do not retroactively alter the milestone under review.

### Result

Multi-controller execution becomes compositional rather than four isolated teams silently redesigning the same contracts.

---

## Cycle 6 — Turn the idea into a bounded experiment with stop conditions

### Problem

A new orchestration system can itself become a source of complexity. Starting four controllers and ~50 children immediately would make diagnosis difficult if something goes wrong.

### Refinement

Activate in a staged experiment after Issue #12 terminal closeout and backup freeze.

### Phase 0 — reconciliation

- fetch actual Issue #12 final state;
- rebase/recreate planning docs onto latest canonical main;
- determine Gate-0 residual state;
- do not assume COMPLETE;
- prepare explicit future authorization boundaries.

### Phase 1 — two-controller pilot

Choose two controllers whose write surfaces are substantially disjoint. Preferred order after authorization:

- one Gate-0 residual/real-run-readiness controller if Gate 0 still has authorized work;
- one Gate-3 synthetic-preparation controller **or** Gate-1 preparatory controller depending on what has been authorized and which shared interfaces are stable.

Run total target 16–24 useful child lanes.

Pilot succeeds only if:

- no controller writes canonical main;
- one portfolio integrator remains sole main writer;
- no shared-path ownership violation occurs;
- stale/revalidation rate remains low enough that net wall-clock time improves;
- all durable ledgers/memos survive controller closure;
- sync and verification remain clean.

### Phase 2 — three/four-controller expansion

Only after successful pilot, add Gate-1/Gate-2/Gate-3 preparatory controllers as authorization permits. Raise global concurrency only when measured ready work exists.

### Stop conditions

Immediately stop spawning new writers and preserve all work if any of these occur:

- canonical main divergence caused by competing controllers;
- shared-contract ownership conflict;
- repeated stale-base rework above a chosen threshold;
- uncontrolled integration backlog;
- harness/account throttling that causes high failure/retry rates;
- local test resource exhaustion;
- unclear authorization boundary;
- security/no-egress violation;
- controller cannot persist a durable milestone/ledger.

### Metrics for deciding whether the experiment is worth keeping

At minimum compare against the prior single-controller baseline:

- end-to-end wall-clock time per accepted milestone;
- useful saturation;
- controller and subagent rework rate;
- stale-base rate;
- merge/integration latency;
- failed/blocked lane rate;
- test runtime contention;
- number of user interventions required.

### Result

The multi-controller architecture is treated as an optimization experiment, not a permanent assumption. We keep it only if it actually reduces elapsed time without unacceptable rework or governance failures.

---

## Final refined operating model

```text
                          CANONICAL MAIN
                               ▲
                               │
                    PORTFOLIO INTEGRATOR
                       (sole main writer)
        ┌──────────────────────┼──────────────────────┐
        │                      │                      │
  Controller G0         Controller G1         Controller G2/G3 ...
  integration branch    integration branch    integration branch
        │                      │                      │
  rolling-frontier       rolling-frontier       rolling-frontier
  Luna Medium pool       Luna Medium pool       Luna Medium pool
        │                      │                      │
  durable lane memos     durable lane memos     durable lane memos
        │                      │                      │
        └──── candidate milestone SHAs + controller receipts ────┘
```

The key optimization is therefore **hierarchical continuous parallelism**:

1. parallel subagents within each controller;
2. parallel controllers across disjoint authorized project surfaces;
3. one serialized canonical integration point;
4. hard authorization/evidence gates preserved;
5. adaptive rather than blindly maximal global concurrency.

## Six-cycle verdict

**ACCEPT WITH ARCHITECTURAL MODIFICATION AND PILOT FIRST.**

The user's multi-Codex idea is technically sound and can produce a larger wall-clock reduction than subagent parallelism alone. The critical correction is that top-level Codex instances must not all act as canonical main agents. They should be controller-branch orchestrators feeding immutable candidate milestones to one portfolio integrator. Start with two controllers and roughly 16–24 useful children total, measure actual throughput/rework, then scale toward 32–48 only if the measured frontier and system capacity justify it. Before the experiment, freeze the terminal post-Issue-12 state with an exact SHA, an annotated `freeze/*` tag, and a verified off-repository `git bundle` backup.