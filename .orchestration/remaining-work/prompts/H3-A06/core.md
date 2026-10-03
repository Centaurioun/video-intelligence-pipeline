# H3-A06 — Frozen Core h3-a06-core-v1.0.0

This is the launch-stable H1-A task contract. It is **not launch-complete by itself**. The controller must combine it with a Launch Overlay containing the current exact BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact governing sources below

Repository/Git evidence wins over chat memory. The projection-dataflow successor spec/plan named here govern successor Task numbering; do **not** substitute the old 25k-line V7 Task 4–12 numbering.

## Goal

Complete successor Tasks 9 and 10 as parallel H4 lanes: end-to-end replay/lifetime/concurrency falsification plus downstream interface/inventory compatibility proof.

## Required deliverables

- Task-9 adversarial suite proves copy/value-equal/dead/stale/cross-context/cross-invocation/slot-poisoning cases refuse without consuming the valid original and only one racing claim succeeds.
- Task-10 interface/inventory assertions prove downstream Task-10 transient-app subject, Task-11 P19/P20/two digest-only keys, exact eight-member Tasks12/13/14/16 inventory, and unchanged Task15 behavior.
- This H3 is test/support-first. Product edits are allowed only when a genuine defect is exposed and must be routed to the owning earlier contract with a new candidate generation.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-A05

## Consumed contract fingerprints

- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- gate0_rev18_plan_v7: `aad90adfedd616eee25b8302ce4f937130462bd6`
- gate0_projection_successor_spec: `d3d7a4611e375317e651049bceb345fe0d879744`
- gate0_projection_successor_plan: `5770a349b2b052e201d9c49b78092cb41bb38d39`
- gate0_task4_successor_amendment: `bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96`

If any consumed fingerprint differs at launch or during work, mark this packet `DIRTY_BY_CONTRACT_DELTA` and stop/reconcile instead of silently adapting the Frozen Core.

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml
- docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md@planning/g0-v7-task9-successor-spec-plan-v1#blob=d3d7a4611e375317e651049bceb345fe0d879744
- docs/superpowers/plans/2026-09-27-g0-v7-task9-projection-dataflow-successor-implementation-plan.md@planning/g0-v7-task9-successor-spec-plan-v1#blob=5770a349b2b052e201d9c49b78092cb41bb38d39
- docs/superpowers/specs/2026-10-02-g0-task4-post-task3-successor-amendment.md#blob=bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96
- tests/gate0/unit/test_evidence_boundary.py
- tests/gate0/unit/test_evidence_projection.py
- tests/gate0/unit/test_evidence_seal.py
- tests/gate0/unit/evidence_dag_fixtures.py
- tests/gate0/unit/evidence_dag_interface_manifest.py
- src/gate0/feasibility/

## Exclusive write domain

- src/gate0/feasibility/
- tests/gate0/unit/
- .orchestration/remaining-work/runs/H3-A06/

The task-specific `.orchestration/remaining-work/runs/H3-A06/` directory is for high-volume worker findings, compact state, exact test evidence, Problems, and terminal handoff so the root context stays small.

## Mandatory parallel execution contract

- `DISPATCH_INDEPENDENT_H4_CONCURRENTLY`: identify every dependency-safe independent H4 lane and dispatch them in the same wave.
- `ROOT_IS_CONTROL_PLANE`: root schedules, integrates, verifies, and adjudicates; delegate substantive work when boundaries are clean.
- `RECYCLE_TERMINAL_CHILD_SLOTS`: close completed children and refill useful capacity immediately.
- `EXCLUSIVE_WRITER_OWNERSHIP`: no two active workers write the same path; read-only workers may inspect shared immutable state.
- `NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT`: do not invoke the stock reviewer-after-every-inner-task workflow merely because subagents are used.
- Behavior changes use Superpowers TDD. Unexpected failures use systematic-debugging. Completion claims use verification-before-completion.
- `ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER`: when this H3 reaches BUILD_GREEN, persist exact candidate generation and enqueue one feature-level requesting-code-review job on VERIFY.
- `VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD`: that review may block this candidate's convergence/integration but must not block unrelated BUILD elsewhere in the Atlas.

## H4 decomposition guidance

- Immediately dispatch successor Task-9 and Task-10 as two concurrent H4 lanes; they are explicitly independent after Task 8.
- Within Task 9, split read-only falsifier design by lifetime/replay, context/invocation, and concurrency/slot-poisoning. Use exclusive writers for the specific test files they own.
- Task 10 owns evidence_dag_interface_manifest.py and its named seal assertions; it must not redesign Tasks 10–16 product behavior.
- If Task-9 finds a product defect, stop only that defect path, create a Problem, assign an exclusive repair worker to the owning earlier H3 surface, and let Task-10 continue.

## Task-specific frozen contract

- Do not rely on numeric Python id reuse; exact registered referent identity is the acceptance invariant.
- Task-9 test-only work must not casually alter product behavior.
- Task-10 pins inventory/compatibility only; no downstream redesign.
- Task-9 and Task-10 may commit independently inside the H3 branch if write ownership is disjoint; root verifies combined GREEN afterward.

## Focused TDD / verification hooks

- Task 9 named falsifiers from successor plan: copied_handoff, reconstructed_value_equal, dead_registered_handoff, stale_handoff, unrelated_value_equal, registered_ref_is_handoff, no_projection_or_primitive_byte_fallback, cross_context_application, other_n4a_invocation, legacy_then_seal/seal_then_legacy, concurrent_claim_race, slot_poisoning.
- Task 10: test_downstream_task10_subject_remains_transient_application; test_task11_p19_p20_and_measurement_only_keys_are_unchanged; test_tasks12_13_14_16_s9_inventory_is_exact; test_task15_has_no_successor_behavior_delta.
- PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py
- git diff --check

For every actual behavior change: add/identify a meaningful failing behavioral test first, confirm RED is caused by the missing/broken behavior rather than collection/environment failure, make the smallest authorized change, then run focused GREEN. Do not weaken tests to manufacture GREEN.

## Failure policy

- Routine local prerequisite recovery is allowed only if it does not violate this narrower successor authority; this H1-A authority forbids dependency/package installation or download.
- Unexpected failures: systematic-debugging before a fix.
- Maximum three evidence-supported failed remediation generations for one load-bearing root-cause family.
- After bounded exhaustion, PARK only affected descendants and continue unrelated READY work.
- Authority, provenance, evidence-integrity, or destructive-safety failures fail closed.
- Do not ask the owner for ordinary bug/test decisions already inside this Frozen Core.

## Prohibited scope

- canonical-main integration or merge
- protected/archive media
- provider/cloud calls or provider transport
- model/checkpoint download or model-family change
- build/sign/codesign execution or live Stage-B execution
- profile-freeze measurement or Generation-B live runtime
- Gate promotion or maturity promotion
- destructive Git: hard reset, git clean, force push, reflog/prune/destructive worktree cleanup
- dependency/package download or installation for this narrower H1-A authority
- using rejected historical candidates as a patch source
- silently substituting old V7 Task-4..12 numbering for the projection-dataflow successor Tasks 4..12

## Terminal state and receipt

Persist detailed state under `.orchestration/remaining-work/runs/H3-A06/`.

Return a compact receipt containing exactly these scheduler/integration fields:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. A success message is not evidence by itself; bind every completion claim to exact Git identity and test evidence.
