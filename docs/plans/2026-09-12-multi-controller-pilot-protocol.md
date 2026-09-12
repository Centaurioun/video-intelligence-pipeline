# Multi-Controller Pilot Protocol

**Status:** DRAFT / planning-only. Activation waits for current Issue #12 terminal state, planning-branch reconciliation, user approval of the final design, and pre-pilot backup/freeze completion.

## 1. Objective

Determine whether multiple concurrent Codex controllers reduce project wall-clock time **without** unacceptable increases in stale work, merge/review debt, test contention, authorization mistakes, or recovery complexity.

The pilot is an orchestration experiment, not a product Gate result.

## 2. Preconditions

All must be true before the pilot begins:

1. Issue #12 has a terminal verdict and canonical `main` is synchronized.
2. Planning branch is reconciled against the terminal canonical SHA.
3. User has approved the reconciled architectural design.
4. Any later-gate preparatory work used by the pilot has explicit authorization.
5. Exact recovery boundary exists:
   - canonical SHA;
   - annotated freeze tag governed as immutable;
   - off-repo `git bundle --all`;
   - `git bundle verify` result;
   - SHA-256 digest;
   - backup manifest.
6. Shared-contract registry and controller task catalog exist.
7. Each controller has a dedicated branch/workspace/run ledger.
8. Existing local `video-intel-orchestrator` skill has either been evaluated and accepted unchanged or is not made a dependency of the pilot.

## 3. Recommended controller pair

Select two scopes with high independence and low shared-write overlap.

Preferred after Gate-0 synthetic completion, subject to authorization:

- **Controller A:** Gate-0 residual/readiness/closeout or next authorized Gate-0-bound work.
- **Controller B:** Gate-3 reversible synthetic preparation, because Gate 3 is architecturally independent of archive-scale Gate 2 and can often use synthetic timing/edit/QC contracts without claiming a real editing result.

Alternative if Gate-3 preparation is not authorized:

- Controller A: Gate-0 residual/readiness.
- Controller B: Gate-1 **planning/reversible preparation only** up to the explicitly authorized maturity state.

Never manufacture a second controller by splitting tightly coupled files or bypassing an outcome gate.

## 4. Initial concurrency budget

Start conservatively enough to diagnose behavior while still testing meaningful concurrency:

```text
2 controller roots
per-controller target: ~8–12 useful child lanes
aggregate target: ~16–24 useful children
```

The configured session ceiling may be higher, but the controller should fill only useful ready work.

Do not change the machine/user Codex concurrency configuration before measuring whether current settings constrain the pilot. If a config increase is later needed, record exact before/after settings and rerun a bounded canary before relying on it.

## 5. Controller branch rules

Example branch namespaces:

```text
controller/g0/<run_id>
controller/g3/<run_id>
```

Child branches/worktrees remain subordinate to the controller and use unique lane IDs.

Controllers:

- never write canonical `main`;
- never mutate another controller branch;
- never push a moving “ready” claim without an immutable milestone SHA;
- persist all detailed work to their controller ledger/lane memos;
- may continue after publishing a milestone.

## 6. Portfolio Integrator role during pilot

The Portfolio Integrator may run as a separate Codex/session or be performed deliberately between controller milestones, but it must remain the **only** canonical acceptance authority.

Responsibilities:

- observe/fetch controller milestone SHAs;
- verify receipts and tests;
- check stale-base dependency/shared-contract intersections;
- integrate only accepted candidate milestones;
- update canonical registries;
- avoid implementing controller-owned scope itself unless a separately defined portfolio task requires it;
- preserve rejected/parked controller evidence.

No controller assumes its milestone is accepted merely because it is pushed.

## 7. Shared-contract pilot rule

Before start, record a shared-contract epoch map, at minimum for:

- identity/revision/provenance;
- evidence classes/status semantics;
- typed time domains/refinement eligibility;
- policy/authorization;
- source-preservation invariants;
- common artifact/reference envelope interfaces used across controllers.

A controller that needs to modify one of these surfaces stops that dependent task and creates a shared-contract change request. It does not silently edit its local interpretation.

If a shared-contract epoch changes, all affected outstanding milestones are marked `STALE_REVALIDATION_REQUIRED`.

## 8. Skill routing during pilot

Controller Goals use the Superpowers matrix:

- `using-superpowers` at start;
- `brainstorming` only for new architecture/interface decisions;
- `writing-plans` only when an approved design lacks executable decomposition;
- `dispatching-parallel-agents` as the controller-level parallel primitive;
- TDD on every behavior change;
- systematic debugging on unexpected failures;
- request/reception code-review discipline for reviewable slices;
- verification-before-completion before milestone claims.

Do not use `subagent-driven-development` as the controller-level scheduler when multiple non-overlapping writers are ready. It may run inside an intentionally serial subplan.

## 9. Telemetry windows

Record pilot metrics at controller milestones and at least once per substantial execution interval. Exact timing window can be selected after observing lane durations; do not create a background monitoring service for this first pilot.

Required metrics:

```text
controller_id
elapsed_wall_clock
active_child_count_by_role
ready_frontier_size
useful_saturation
integration_backlog
review_backlog
child_handoff_to_disposition_latency
controller_milestone_to_portfolio_disposition_latency
stale_revalidation_count
candidate_rejection_count
shared_contract_collision_count
test_wall_time
baseline_test_wall_time
unexpected_child_failure_count
idle_capacity_by_reason
```

Also record qualitative blockers and any recovery from session/context loss.

## 10. Useful saturation

Per controller:

```text
useful_saturation = active_useful_lanes /
                    min(controller_child_budget,
                        ready_authorized_nonconflicting_work)
```

Aggregate useful saturation must not be interpreted as a requirement to create work. `AUTHORIZATION_GATED`, `OUTCOME_GATED`, `WRITE_CONFLICT`, and `INTEGRATION_BACKPRESSURE` are valid idle reasons.

`UNDER_DECOMPOSED` requires one further decomposition attempt.

## 11. Success criteria for moving from 2 to 3 controllers

The two-controller pilot may expand only if all are true over a meaningful completed milestone set:

- no authorization or gate-boundary violation;
- no canonical-main race or force-push;
- all controller milestones recoverable from Git/ledgers after context loss simulation or equivalent state reconstruction check;
- no unresolved shared-contract collision;
- stale-base revalidation is manageable and does not dominate completed milestones;
- integration backlog returns to baseline rather than monotonically growing;
- test wall time/resource contention does not erase the wall-clock benefit;
- observed project critical-path progress is materially faster than the closest comparable single-controller pattern;
- final verification remains green after accepted milestone integration.

Do not set a fabricated percentage threshold before measurements exist. Record baseline and pilot measurements, then choose a justified quantitative expansion threshold for the next stage.

## 12. Stop/scale-down conditions

Stop the affected controller or scale down aggregate concurrency when:

- authorization state becomes ambiguous;
- same shared contract receives incompatible proposals from active controllers;
- repeated stale-base invalidation causes significant rework;
- integration backlog grows across two successive milestone windows without draining;
- host/test resource contention makes aggregate throughput worse;
- controller cannot reconstruct its state from durable Git artifacts;
- branch/worktree isolation fails;
- a controller attempts to alter canonical `main` directly;
- remediation caps are exhausted;
- security/destructive/external-side-effect approval is required.

Preserve already valid unrelated controller work when one controller stops.

## 13. Expansion stages

### Stage P0 — 2 controllers

Target aggregate useful children: approximately 16–24.

### Stage P1 — 3 controllers

Only after P0 review. Target approximately 24–36 useful children if enough ready work exists.

### Stage P2 — 4 controllers

Only after P1. Target approximately 32–48 useful children; controller budgets can be asymmetric based on frontier sizes.

The number 48 is not a performance objective. It is an upper experimental band for useful work under current thinking.

## 14. Concurrency configuration experiment

If a controller repeatedly records `NO_CAPACITY`/ready-work starvation due solely to its configured subagent ceiling while integration/resources remain healthy, then conduct a separate configuration canary:

1. record current config and actual exposed tool behavior;
2. change only the relevant per-session multi-agent ceiling;
3. restart/reload as required by Codex;
4. verify strict configuration loading;
5. spawn a bounded set of harmless isolated test children;
6. record observed maximum and root/child counting semantics;
7. roll back if instability appears.

Do not infer aggregate service/account capacity from the config schema alone.

## 15. Pilot closeout

The pilot ends with a durable postmortem:

```text
PILOT_VERDICT = EXPAND | HOLD | SCALE_DOWN | ABANDON
canonical_start_sha
canonical_end_sha
controller milestone list
accepted/rejected/parked milestones
metrics summary
observed bottleneck
shared-contract incidents
stale/rework summary
skill-routing failures
recommended next aggregate budget
configuration change recommendation
backup/recovery status
```

Only after this verdict should the project decide whether to add controllers or raise concurrency ceilings.
