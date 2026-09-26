# Epoch 3 — Parallel Capability Wave Activator V1

**Activation:** DORMANT_CONDITIONAL / PLANNING_ONLY

## Hard entry predicate

Require:
1. a durable `EPOCH2_FRONTIER_RECOMPUTED` artifact set;
2. fresh verification of its cited refs;
3. explicit owner approval of the selected READY wave.

Without all three, terminalize:

`EPOCH3_WAVE_NOT_AUTHORIZED`

## Mission

Materialize exact launchers/task packets for the owner-approved READY capability wave.

Do NOT implement product code.

Use the prepared S1/S2/generic templates as starting points, but bind all activation-time facts:
- GOAL_ID;
- BASE_SHA;
- EXECUTION_BRANCH;
- AUTHORITY_REF;
- exact write paths/globs;
- exact capability outcome;
- prerequisites;
- shared-contract surfaces;
- heavy-resource class;
- acceptance evidence;
- terminal states.

Do not activate PARKED/SOFT_WAIT/HARD_WAIT work.

## Wave size

Use the number approved by the recomputed frontier.

Typical target: 3–6 top-level Goals when genuinely useful.
Do not manufacture roots to reach a number.

## Overlap policy

Same-file overlap across isolated worktrees may be accepted only when:
- capability outcomes are independently valuable;
- there is no hidden unfrozen contract dependency;
- convergence cost is recorded;
- no root writes into another root's worktree.

If one Goal consumes another's unfrozen API, classify it HARD_WAIT instead of parallelizing.

## Output branch

Create/reuse:

`planning/remaining-work-epoch3-wave-v1`

Write:
- one exact launcher per approved Goal;
- one machine-readable wave manifest;
- one overlap/shared-contract matrix;
- one handoff.

No product/test/schema/config changes.

## Flat subagent strategy

Use parallel read-only lanes for:
- each proposed root's authority;
- write-domain ownership;
- dependency falsification;
- overlap cost;
- resource class;
- test/acceptance surface;
- stale-base detection.

Then one root synthesis.

## Six-cycle refinement

1. **Freshness:** verify every base/authority/branch pin.
2. **Coverage:** ensure every approved READY capability has a launcher and no WAIT item slipped in.
3. **Dependency:** falsify parallel classification.
4. **Authority/write ownership:** exact paths and hard denials for each root.
5. **Throughput:** compare parallel gain with convergence/resource cost.
6. **Adversarial launch review:** challenge each launcher for accidental authority widening, duplicate work, and owner-return on ordinary failures.

## Terminal

Success:

`EPOCH3_WAVE_LAUNCHERS_READY`

Return:
- planning branch/head;
- number/names of launchers;
- parallel groups;
- heavy-resource serialization order;
- overlap matrix path;
- any item demoted from READY.
