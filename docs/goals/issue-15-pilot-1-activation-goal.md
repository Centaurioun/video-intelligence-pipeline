# Goal — Issue #15 (tentative): Execute Pilot 1 Two-Controller Experiment

**STATUS: PREPARED — DO NOT EXECUTE UNTIL THE USER EXPLICITLY ACTIVATES THIS GOAL.**

This is an execution contract for a future, separately activated Pilot 1. It is not activated by being committed, by Gate 0 reaching `M3_SYNTHETIC_READY`, or by the existence of a tracker label. No GitHub Issue #15 is assumed.

## Approved plan

Use exactly `docs/superpowers/plans/2026-09-13-pilot-1-activation.md`. At activation, freshly fetch and verify current `main`; do not assume the planning anchor or any SHA in this Goal is still current. If the authorized scope, shared contracts, or Gate-0 state drift materially, stop and request a new plan.

## Mission

Measure whether exactly two top-level rolling-frontier controllers improve accepted, certified local/synthetic milestone throughput while preserving authorization, exclusive ownership, immutable dependency bindings, recoverability, and whole-state correctness. Pilot 1 is not a Gate-0 real-corpus run and does not promote production architecture.

## Strict boundary

Authorized only after explicit user activation and only for local/synthetic work described in the plan. Forbidden: real/protected archive execution; model downloads; provider/cloud calls; external network egress; real-media editing/render/export; Gate 1–3 execution; production promotion; destructive cleanup; silent contract changes; controller writes to canonical `main`.

Actual Linux `/usr/bin/bwrap` + `/usr/bin/python3.11` execution remains `NOT_OBSERVED` unless separately observed under explicit authorization.

## Required topology

1. Bootstrap run ledger, backup, bundle verification, immutable freeze, and `PILOT_BASE_SHA`.
2. Characterize bounded concurrency before heavy parallel work.
3. Freeze shared-contract registry and authorization matrix.
4. Start exactly Controller A and Controller B from the same immutable base with disjoint ownership cones.
5. Dispatch only durable packets whose READY semantics are satisfied.
6. Run rolling frontiers inside each controller; do not create work merely to fill slots.
7. Publish immutable controller milestones and defer portfolio integration.
8. Integrate on an isolated portfolio branch, then run three parallel certifiers on one immutable integration SHA.
9. Permit at most one bounded remediation and one fresh recertification generation.
10. Record measured disposition and do not activate a 3–4-controller expansion automatically.

## Required durable outputs

`docs/portfolio-runs/<run_id>/manifest.md`, backup/freeze/recovery records, shared-contract registry, authorization matrix, controller ledgers and packet/memo trees, candidate receipts/SHAs, portfolio integration ledger, certifier memos, measurement table, disposition, and explicit `CERTIFIED_CANDIDATE_SHA`, `CLOSEOUT_HEAD_SHA`, and independently observed `REMOTE_DURABILITY`.

## Terminal verdicts

Allowed: `PILOT_1_COMPLETE`, `PILOT_1_NEEDS_WORK`, or `PILOT_1_BLOCKED_<reason>`. A passing synthetic run must not be reported as real Gate-0 outcome evidence. The final response must state whether expansion to three or four controllers is justified by measured accepted throughput and guardrails; otherwise state `KEEP_2_CONTROLLERS` or `ROLL_BACK_TO_SINGLE_CONTROLLER`.

## Activation sentence

Do not execute this Goal until the user sends a new explicit instruction equivalent to: “Activate and execute the prepared Pilot‑1 Goal under its plan.”
