# Epoch 2 — Frontier Recompute Goal V1

**Activation:** DORMANT_CONDITIONAL / PLANNING_ONLY

Read the common runtime contract, epoch refinement matrix, survey synthesis, rolling-frontier design, and all available Epoch-1 terminal handoffs.

## Entry condition

At least one Epoch-1 Goal has reached a durable milestone/terminal state OR a load-bearing authority/contract change requires frontier recomputation.

Do not run this merely because time passed.

## Mission

Recompute the real execution frontier from current GitHub evidence.

This Goal does NOT implement product code and does NOT launch the next wave.

It produces an owner-reviewable frontier classification.

## Inputs

Freshly resolve:
- canonical main;
- current admin/authority refs;
- Root-O current terminal/milestone state;
- Gate-0 V7 current terminal/milestone state;
- Goal C convergence artifacts when available;
- all new durable Problems/contract deltas;
- successor catalog S1–S6;
- any newly discovered candidate capability not present in the catalog.

Treat missing Epoch-1 outputs as NOT_OBSERVED, not success.

## Classification

Every candidate Goal must be classified exactly one of:

- READY
- SOFT_WAIT
- HARD_WAIT
- PARKED_OWNER_DIRECTION
- PARKED_RESOURCE
- SUPERSEDED
- NOT_OBSERVED

For every READY item record:
- exact capability outcome;
- exact base SHA/anchor semantics;
- exact authority source;
- expected write domains;
- shared contracts;
- known overlap;
- heavy-resource needs;
- required subagent decomposition;
- acceptance evidence;
- deferred-Problem policy;
- convergence implications.

Do not infer authority from technical readiness.

## Planning branch and artifacts

Create/reuse:

`planning/remaining-work-frontier-recompute-v1`

Write only planning artifacts:

1. `docs/surveys/remaining-work-portfolio-v1/recompute/FRONTIER_RECOMPUTE.md`
2. `docs/surveys/remaining-work-portfolio-v1/recompute/PORTFOLIO_FRONTIER_V2.json`
3. `docs/surveys/remaining-work-portfolio-v1/recompute/LAUNCH_RECOMMENDATIONS.json`
4. `docs/surveys/remaining-work-portfolio-v1/recompute/HANDOFF.json`

## Parallel survey strategy

Use flat read-only subagents for:
- live refs/authority;
- Root-O disposition;
- Gate-0 disposition;
- convergence-map ingestion;
- shared contracts;
- Problems;
- resources;
- successor readiness;
- stale/superseded detection;
- throughput/convergence-cost challenge.

No product writer subagent.

## Six-cycle refinement

1. **Freshness:** fetch every ref cited by a READY/WAIT conclusion.
2. **Coverage:** challenge missing candidate Goals and newly created Problems.
3. **Dependency:** falsify every READY classification; separate overlap from hard dependency.
4. **Authority:** prove a current authority source for every proposed writer Goal.
5. **Throughput:** compare expected wall-clock gain with convergence/resource cost.
6. **Adversarial owner-review:** challenge unnecessary serialization, speculative work, and hidden Gate/promotion claims.

## Output rule

Recommend approximately 3–6 simultaneous top-level Goals only if that many are genuinely READY. One or two is acceptable. More than six is acceptable only with strong evidence and path/resource isolation.

Do not force a count.

## Terminal

Success:

`EPOCH2_FRONTIER_RECOMPUTED`

Return only:
- branch/head;
- READY count and names;
- WAIT/PARKED names;
- high-risk shared surfaces;
- artifact paths;
- whether any dormant Epoch-3 launcher/template needs revision before activation.
