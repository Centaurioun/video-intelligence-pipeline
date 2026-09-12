# Multi-Controller Execution Topology

**Status:** DRAFT / planning-only.  
**Activation:** only after the currently running Issue #12 reaches a terminal state, the post-Issue-12 repository is frozen/backed up, and the user explicitly authorizes the next execution scope.  
**Parent roadmap:** `docs/plans/2026-09-12-project-wide-continuous-parallelism-roadmap.md`  
**Refinement:** `docs/audits/2026-09-12-six-cycle-multi-controller-refinement.md`

## 1. Purpose

Extend the rolling-frontier subagent model from one Codex controller to multiple concurrent Codex controllers without allowing multiple writers to race on canonical `main`.

The topology separates:

- **portfolio integration** — one sole canonical-main writer;
- **controller integration** — one Codex instance per gate/subsystem branch;
- **subagent execution** — each controller runs its own rolling-frontier Luna Medium pool;
- **gate evidence** — authorization and outcome gates remain independent of process parallelism.

## 2. Controller roles

### Portfolio Integrator

Only this role may advance canonical `main` during a multi-controller execution period.

Responsibilities:

- own the portfolio manifest and global authorization state;
- freeze controller epochs/base SHAs;
- verify immutable controller candidate SHAs;
- check shared-contract and stale-base intersections;
- integrate accepted controller milestones;
- run repository-wide deterministic/static checks;
- record accepted/rejected/parked controller dispositions;
- maintain canonical `main == origin/main` synchronization;
- never perform broad implementation that should belong to a controller.

### Gate/Subsystem Controller

A top-level Codex instance working on an isolated controller branch/worktree.

Responsibilities:

- never write canonical `main`;
- own one explicit gate/subsystem maturity target and write surface;
- run rolling-frontier Luna Medium subagents under the repository lane protocol;
- integrate child candidates only into its controller branch;
- publish immutable milestone SHAs plus a durable controller receipt;
- stop at authorization/outcome gates instead of inferring missing evidence;
- continue from a newer portfolio base only after explicit stale-base reconciliation.

## 3. Recommended controller branch naming

```text
controller/gate0/<run_id>
controller/gate1-prep/<run_id>
controller/gate2-prep/<run_id>
controller/gate3-prep/<run_id>
controller/shared-contracts/<run_id>   # only when a dedicated shared-contract owner is needed
```

Subagent branches remain nested/local in the existing style:

```text
agent/<controller_run_id>/<lane_id>
```

## 4. Portfolio Controller Manifest

Before spawning more than one controller, create a durable manifest under:

`docs/portfolio-runs/<portfolio_run_id>/manifest.md`

Minimum fields:

```text
portfolio_run_id
frozen_main_sha
backup_manifest_path
active_controller_budget
global_child_budget
portfolio_integrator_id
```

Per controller:

```text
controller_id
gate
branch
base_main_sha
maturity_target
authorization_state
outcome_gate
write_paths
dependency_paths
shared_contracts_consumed
shared_contract_owner
max_child_budget
candidate_backlog_limit
status
latest_milestone_sha
receipt_path
```

The portfolio integrator owns the manifest. Controllers may write only their own receipts/ledgers and assigned candidate paths.

## 5. Shared-contract ownership

A controller can be branch-isolated yet semantically incompatible with another controller. Therefore every cross-controller contract must have one owner per portfolio epoch.

Examples of likely shared contracts:

- occurrence/revision/artifact identity;
- assertion/evidence envelopes;
- typed intervals/time domains;
- policy decision and authorization records;
- provider-neutral capability interfaces;
- shared test utilities or fixture schemas.

Rules:

1. exactly one controller owns changes to a shared contract for an epoch;
2. all consumer controllers receive the exact owner commit/SHA they consume;
3. consumers treat shared-contract paths as read-only;
4. owner change after consumer start triggers stale-base revalidation;
5. if two controllers both need to redesign the same contract, stop parallel implementation and resolve the contract first.

## 6. Controller milestone contract

A controller does not hand off a moving branch. It hands off one exact milestone:

```text
STATUS: READY | BLOCKED | NEEDS_WORK
CONTROLLER: <controller_id>
GATE: <gate>
BASE_MAIN_SHA: <sha>
CONTROLLER_BRANCH: <branch>
CANDIDATE_SHA: <immutable sha>
RECEIPT: <repo-relative path>
WRITE_PATHS: <declared list>
DEPENDENCY_PATHS: <declared list>
TESTS: <summary>
MATURITY_REACHED: <M1-M5>
OUTCOME_GATE: <none or description>
AUTHORIZATION_BLOCKERS: <none or description>
DETAILS_PERSISTED: YES
```

The portfolio integrator verifies `CANDIDATE_SHA` directly. Commits added to the branch after milestone publication are not part of that milestone.

## 7. Controller-scale stale-base algorithm

For candidate controller milestone `C` based on `base_main_sha=B` and current canonical main `M`:

1. compute changed canonical paths in `B..M`;
2. intersect with controller `write_paths`;
3. intersect with controller `dependency_paths` and consumed shared-contract paths;
4. if no relevant intersection, candidate may proceed to normal integration verification;
5. if intersection exists, set `STALE_REVALIDATION_REQUIRED`;
6. controller must rebase/retest or respawn only affected nodes; do not blindly merge/cherry-pick;
7. ambiguous/missing dependency declarations are treated as stale, not as safe.

This is the top-level analogue of the rolling-frontier child stale-base check.

## 8. Global concurrency policy

Do not set every controller to its maximum child limit by default.

Use a global budget:

```text
GLOBAL_CHILD_BUDGET
```

allocated across active controllers.

Suggested staged defaults:

```text
Pilot A: 2 controllers, global target 16–24 useful children
Pilot B: 3 controllers, global target 24–36 useful children
Pilot C: 4 controllers, global target 32–48 useful children
```

The exact number is adaptive. The budget is reduced if there is:

- account/harness throttling;
- local test/FFmpeg resource contention;
- high stale/revalidation rate;
- controller or portfolio integration backlog;
- low ready-frontier size.

The budget may increase only when there is measured useful ready work and the previous level shows net wall-clock improvement.

## 9. Backup/freeze activation gate

Multi-controller execution does not start until the current single-controller Issue #12 is terminal and the repository is frozen.

Required freeze sequence:

1. verify local canonical `main == origin/main`;
2. record exact terminal SHA;
3. create backup manifest `docs/backups/pre-multicontroller-<timestamp>-manifest.md`;
4. create annotated `freeze/pre-multicontroller-<timestamp>-<shortsha>` tag and push it without force;
5. create off-repo `git bundle --all` backup;
6. `git bundle verify` succeeds;
7. record bundle SHA-256 and safe path in the backup manifest;
8. do not delete historical recovery refs/worktrees until the backup and later disposition are complete.

The SHA is the true immutable identity. The tag is a human-readable pointer and is policy-immutable: never move/delete it.

## 10. Gate controller targets

### Gate 0 controller

Possible future goals depend on Issue #12 outcome:

- if Issue #12 `NEEDS_WORK`: resolve residual synthetic blockers to M3/M4 using rolling-frontier execution;
- if synthetic implementation is complete: prepare actual Gate-0 run readiness to M4 without touching protected/real media unless separately authorized;
- actual scored Gate-0 run is M5 and requires its own explicit corpus/reviewer/policy authorization.

### Gate 1 preparatory controller

Target before Gate-0 evidence: `M4_OUTCOME_GATED_READY`, if separately authorized.

May prepare:

- preregistration package;
- source-disjoint benchmark protocol;
- provider-neutral capability interfaces;
- synthetic benchmark fixtures;
- result schemas;
- fake/offline seams;
- evaluation and policy harnesses.

Must not:

- execute actual benchmark;
- select winner;
- call cloud/provider APIs;
- download models;
- claim Gate-1 evidence complete.

### Gate 2 preparatory controller

Target before measured capacity deficit: `M4_OUTCOME_GATED_READY`, if separately authorized.

May prepare:

- capacity/fault protocol;
- fault-injection fixtures;
- restart/resume acceptance tests;
- measurement harness;
- decision matrix for queue/cache/vector/index mechanisms.

Must not instantiate scale infrastructure as a production choice before measured need.

### Gate 3 preparatory controller

Target: `M3_SYNTHETIC_READY` or `M4_OUTCOME_GATED_READY`, if separately authorized.

May prepare:

- typed refinement/edit-plan contracts;
- synthetic source-PTS/frame fixtures;
- timeline round-trip fixtures;
- fake human decision records;
- render/QC acceptance harnesses;
- adapter comparison contracts.

Must not process protected real media or promote Premiere/OTIO/FFmpeg architecture without gate evidence/authorization.

## 11. Suggested first multi-controller pilot

Do **not** start with four controllers and 48–96 children.

After current task closeout, backup, reconciliation, and explicit authorization:

### Preferred Pilot A

Run two controllers whose scopes are maximally disjoint.

Candidate pairing:

```text
Controller A: Gate-0 residual or actual-run-readiness preparation
Controller B: Gate-3 synthetic preparation
```

If Gate-3 preparation is not yet authorized or shared timing contracts are unstable, use Gate-1 preparatory work instead.

Allocate roughly 8–12 useful child slots to each controller, with a global target 16–24.

Run one bounded milestone and compare against the single-controller baseline.

## 12. Pilot success criteria

Promote to 3–4 controllers only if all are true:

- zero competing writes to canonical main;
- zero undeclared cross-controller write ownership conflicts;
- durable controller receipts and child ledgers complete;
- canonical portfolio integration remains non-force and reproducible;
- stale/revalidation rate is acceptably low;
- controller milestone backlog stays bounded;
- local tests are not materially slowed by resource contention;
- harness/account throttling is not causing substantial retries;
- wall-clock time per accepted milestone improves materially.

## 13. Portfolio-level backpressure

The portfolio integrator tracks:

```text
controller_candidate_backlog
shared_contract_backlog
canonical_verification_backlog
```

Default controller candidate threshold:

```text
controller_candidate_backlog_limit = 2 * active_controller_count
```

When reached:

- controllers stop spawning large new shared-interface writers;
- they may continue local review, tests, documentation, and outcome-gated planning;
- portfolio integrator drains accepted/rejected milestone decisions;
- controller writer capacity reopens when backlog falls.

## 14. Persistent reporting

Each controller owns:

```text
docs/portfolio-runs/<portfolio_run_id>/controllers/<controller_id>/ledger.md
docs/portfolio-runs/<portfolio_run_id>/controllers/<controller_id>/lanes/*.md
```

Portfolio integrator owns:

```text
docs/portfolio-runs/<portfolio_run_id>/manifest.md
docs/portfolio-runs/<portfolio_run_id>/integration-ledger.md
```

Every controller completion must report only a compact handoff; detailed reasoning lives in Git-backed receipts/memos.

## 15. Activation sequence after Issue #12

1. Wait for Issue #12 terminal response.
2. Independently verify final `main`, ledger, tests, and sync state.
3. Reconcile this planning branch against the actual terminal SHA.
4. Create and verify pre-multicontroller backup/freeze.
5. Decide and record exact user authorization for Gate-0/1/2/3 preparatory vs outcome-gated work.
6. Update live `AGENTS.md` and `SUBAGENT_LANE_PROTOCOL.md` with rolling-frontier + controller topology only after reconciliation.
7. Create the portfolio manifest and controller task packets.
8. Start with the two-controller pilot.
9. Measure throughput/rework.
10. Expand to 3–4 controllers and 32–48 useful children only if the pilot is clearly beneficial.

## 16. Final planning decision

Use **hierarchical rolling-frontier parallelism** for the rest of the project:

- many useful subagents inside each controller;
- multiple controllers across disjoint authorized gates/subsystems;
- one sole canonical portfolio integrator;
- immutable milestone SHAs;
- explicit shared-contract ownership;
- adaptive global concurrency;
- backup/freeze before activation;
- authorization and outcome gates never bypassed.

This topology matches the user's goal of pushing the broad bulk of the project forward in parallel while leaving only irreducibly serial evidence-dependent closure work for later.