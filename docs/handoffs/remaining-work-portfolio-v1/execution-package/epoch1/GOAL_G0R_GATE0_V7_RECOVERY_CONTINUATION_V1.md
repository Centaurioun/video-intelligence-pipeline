# Epoch 1 — Goal G0-R: Gate-0 V7 Recovery Continuation V1

**Activation:** RUNNABLE_AFTER_FRESH_PREFLIGHT  
**Goal class:** Writer / existing-lineage continuation  
**Do not create a sibling Gate-0 implementation root.**

Read first:
- `docs/handoffs/remaining-work-portfolio-v1/execution-package/COMMON_GOAL_RUNTIME_CONTRACT_V1.md`
- `docs/handoffs/remaining-work-portfolio-v1/execution-package/EPOCH_REFINEMENT_MATRIX_V1.md`
- `docs/superpowers/specs/2026-09-27-remaining-work-rolling-frontier-design.md`

Use Superpowers and a flat multi-agent swarm.

## Mission

Continue the existing Gate-0 Revision-18/V7 recovery Goal from current branch reality.

First reconcile Task-3 implementation/state drift. Then continue all remaining CURRENTLY AUTHORIZED READY V7 tasks without returning after each ordinary task.

Do not reactivate Pilot 1, live signed Stage-B, provider/model work, protected media, model download, Gate promotion, or any other authority-gated phase merely because implementation tasks finish.

## Expected current lineage

Freshly verify:

Branch:
`execution/execution-portfolio-20260924-v1/g0-rev18-recovery-v2`

Expected current head:
`84117b6892f9dfa8ec22cd16538c5cdb2f2971ca`

Authorized implementation base:
`bd8ddce2eb024d927b2c8715d8545105479ae01c`

Successor start:
`fbe5b0ca6670aae527ec2fa120eee929ca17ef4d`

Accepted Task-1 head:
`e4ba2d393c586237a7b798cf4642f9a91aefbcc8`

Accepted Task-2 head:
`2aade5f5de490a126264cdf593d594e301140f9d`

Frozen plan blob:
`aad90adfedd616eee25b8302ce4f937130462bd6`

Frozen spec blob:
`21e651503bff6dc2b369ad45923d16a3af8adf1c`

Locate the exact frozen V7 plan/spec in Git and mechanically verify these blob identities before using them.

Current durable state paths:

`.orchestration/goals/goal-20260924-g0-rev18/state.json`

`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-g0-rev18/handoff.json`

## Known reconciliation issue

The durable handoff at the current branch says Tasks 1–2 are accepted and Task 3 is READY/not started.

But the current branch tip contains Task-3-looking implementation including:

- `src/gate0/feasibility/macos_stage_b_evidence_runtime.py`
- `tests/gate0/unit/test_evidence_runtime.py`
- related constants/fixtures/interface-manifest changes.

The tip commit describes:
- M1R one-argument classifier;
- PATH_CANONICALIZATION_V1 resolver;
- stable Census A/B;
- native manifest serialization;
- 48 plan-owned Task-3 nodes;
- reported 1191 full Gate-0 unit passes.

These are recorded claims, not accepted truth until freshly reproduced/adjudicated.

## Phase 1 — Reconcile Task-3 reality

Use independent read-only subagents to inspect:

A. exact `2aade5... -> 84117b...` commit/path delta;

B. frozen V7 Task-3 requirements and exact node inventory;

C. current Task-3 implementation/spec compliance;

D. current durable state/handoff mismatch;

E. test efficacy/false-green risk.

The root adjudicates all findings.

Do not discard current Task-3 code merely because the handoff is stale.

Do not accept it merely because the commit message reports green tests.

## Phase 2 — Reproduce Task-3 verification

Use the sanctioned Gate-0 Python/environment from the current project authority.

Run:
- the exact Task-3 focused test target from the frozen V7 plan;
- `tests/gate0/unit/test_evidence_runtime.py` directly where consistent with the plan;
- full `tests/gate0/unit` regression;
- any plan-required inventory/node-identity checks;
- `git diff --check`;
- relevant static/secret/scope checks.

Verify that the executed node set matches the frozen Task-3 contract, including the plan-owned 36 singletons + 3 parameter families where that remains the governing inventory.

If behavior fails:
- use systematic debugging;
- establish a real behavioral RED;
- fix minimally within frozen V7 authority;
- rerun focused/full verification;
- request fresh review.

If the defect requires a path outside current authority, record a durable Problem and classify the dependent node blocked. Continue unrelated READY work if any.

## Phase 3 — Independent Task-3 review

Use fresh flat subagents to review:
- canonicalization totality;
- symlink hop/cycle semantics;
- bounded traversal;
- no directory-symlink traversal;
- Census A/B independent enumeration;
- native-member identity/digest stability;
- serialization exactness;
- expectation-free/falsifier behavior;
- `python -O`/assertion assumptions where load-bearing;
- spec/plan exactness;
- test oracle independence.

Verify every review finding before change.

If Task 3 passes, update durable state/handoff truthfully to ACCEPTED at the exact accepted head.

## Phase 4 — Continue the remaining authorized V7 frontier

Read the frozen V7 plan and current authority to determine the next READY task after Task 3.

Then continue task-by-task WITHOUT returning to the owner after each ordinary success/failure.

For each task:
- assign useful flat subagents;
- one writer owns each path;
- use TDD;
- review;
- verify;
- commit/push non-force after remote freshness;
- update durable state/handoff.

If a task is blocked but non-goal-blocking:
- record a durable Problem;
- park only dependent descendants;
- continue unaffected READY tasks.

Do not manufacture work beyond the frozen V7 authority.

## Explicit stop boundaries

This Goal may NOT infer activation for:
- Pilot 1;
- live/signed Stage-B;
- profile-freeze measurement not already authorized;
- provider/model calls;
- model downloads;
- protected/archive media;
- production use;
- Gate promotion;
- canonical-main integration.

When the V7 implementation frontier reaches such a boundary, stop truthfully rather than crossing it.

## Six-cycle execution refinement

Before terminalizing:

1. **Authority/freshness:** re-fetch branch and frozen plan/spec/authority; prove no silent scope widening.
2. **Task-state truth:** reconcile every completed task against actual commits/tests/reviews, not stale prose.
3. **Behavioral falsification:** challenge current load-bearing task behaviors and test oracles.
4. **Problem/dependency:** ensure deferred Problems park only affected descendants and carry triggers.
5. **Throughput/resource:** verify the Goal continued all safe READY work and respected heavy max-one.
6. **Durability:** verify remote branch head, state/handoff consistency, changed-path authority, and no hidden local-only success.

## Terminal states

Preferred success when the currently authorized V7 implementation frontier is truthfully exhausted:

`G0_V7_AUTHORIZED_FRONTIER_COMPLETE`

Permitted truthful partial completion:

`GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS`

only if no deferred Problem invalidates the declared completed capability.

Hard blockers:
- `G0_V7_BLOCKED_AUTHORITY`
- `G0_V7_BLOCKED_REMOTE_DIVERGENCE`
- `G0_V7_BLOCKED_LOAD_BEARING_DEFECT`

Do not create a new Gate-0 root as a workaround.

## Final response

Return only:
- terminal state;
- branch/head;
- accepted task range and exact accepted heads;
- current next boundary/task;
- test/review summary;
- open/deferred Problem IDs;
- produced contract deltas;
- whether Pilot/live work remains unactivated.
