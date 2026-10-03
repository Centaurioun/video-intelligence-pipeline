# H3-A01 — Frozen Core h3-a01-core-v1.0.0

This is the launch-stable H1-A task contract. It is **not launch-complete by itself**. The controller must combine it with a Launch Overlay containing the current exact BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact governing sources below

Repository/Git evidence wins over chat memory. The projection-dataflow successor spec/plan named here govern successor Task numbering; do **not** substitute the old 25k-line V7 Task 4–12 numbering.

## Goal

Reconcile the owner-accepted Task-3 implementation lineage and exact local Task-4 successor amendment into one executable H1-A base without changing accepted product semantics.

## Required deliverables

- Verify frozen Task-3 candidate a7075eb1bf8b7e7344f937e72d96cf573b3174a9 and tree a27c26bb9ca3eab2f711418a5364fb93dfe75c01 against available local Git objects.
- Verify final Task-3 evidence head 06b86219f8f5a73d158f83d8a4453425ac58a35c is evidence-only over the frozen product/test candidate.
- Materialize the exact Task-4 amendment bytes with Git blob bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96 onto the H1-A execution lineage.
- Persist a compact lineage record naming the exact execution-base SHA, predecessor/candidate/tree/evidence identities, amendment blob, and any nontrivial reconciliation finding.
- Do not implement amended Task-4 behavior; unlock H3-A02 only after the executable base and exact amendment are mechanically verified.

## Dependencies

- None inside the Frozen Atlas; launch overlay still supplies exact base/reconciliation state.

## Consumed contract fingerprints

- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- gate0_rev18_plan_v7: `aad90adfedd616eee25b8302ce4f937130462bd6`
- gate0_task3_frozen_candidate: `a7075eb1bf8b7e7344f937e72d96cf573b3174a9`
- gate0_task3_frozen_tree: `a27c26bb9ca3eab2f711418a5364fb93dfe75c01`
- gate0_task4_successor_amendment: `bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96`
- gate0_projection_successor_spec: `d3d7a4611e375317e651049bceb345fe0d879744`
- gate0_projection_successor_plan: `5770a349b2b052e201d9c49b78092cb41bb38d39`

If any consumed fingerprint differs at launch or during work, mark this packet `DIRTY_BY_CONTRACT_DELTA` and stop/reconcile instead of silently adapting the Frozen Core.

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml
- docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md@planning/g0-v7-task9-successor-spec-plan-v1#blob=d3d7a4611e375317e651049bceb345fe0d879744
- docs/superpowers/plans/2026-09-27-g0-v7-task9-projection-dataflow-successor-implementation-plan.md@planning/g0-v7-task9-successor-spec-plan-v1#blob=5770a349b2b052e201d9c49b78092cb41bb38d39
- docs/superpowers/specs/2026-10-02-g0-task4-post-task3-successor-amendment.md#blob=bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96
- .orchestration/remaining-work/bootstrap/known-local-lineage-20261003.json
- /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g0-task4-post-task3-successor-spec-20261002 (local lineage source only; never assume presence without verifying)
- tests/gate0/unit/test_evidence_boundary.py
- tests/gate0/unit/test_evidence_projection.py

## Exclusive write domain

- .orchestration/remaining-work/gate0-lineage/
- docs/superpowers/specs/2026-10-02-g0-task4-post-task3-successor-amendment.md
- .orchestration/remaining-work/runs/H3-A01/

The task-specific `.orchestration/remaining-work/runs/H3-A01/` directory is for high-volume worker findings, compact state, exact test evidence, Problems, and terminal handoff so the root context stays small.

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

- Spawn concurrent read-only lanes for: Task-3 object/ancestry verification; frozen-tree/product-test path audit; Task-4 amendment blob verification; and focused regression baseline inspection.
- Use one root-owned integration/state lane for the exact amendment materialization and lineage record; read-only children do not mutate product/test bytes.
- If the accepted Task-3 object is unavailable or a non-mechanical conflict would require reimplementation, record a Problem and PARK H3-A01 rather than recreating Task-3 from memory.

## Task-specific frozen contract

- The accepted Task-3 architecture is DESCRIPTOR_ANCHORED_CAPTURE + VERIFIER_OWNED_WRITE_FREE_LIFECYCLE; do not reopen it.
- Historical network caveat remains durable: external GitHub metadata access was NOT_OBSERVED, caveat nonblocking, and must be preserved.
- The post-Task3 amendment is local/unpushed historical authority until this task materializes its exact blob; do not replace it with a paraphrase.

## Focused TDD / verification hooks

- git cat-file/object verification for a7075eb1..., a27c26bb..., 06b86219..., and amendment blob bb2a6ccb...
- git diff/check demonstrating no semantic product/test delta relative to the accepted Task-3 frozen candidate during lineage reconciliation
- PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py tests/gate0/unit/test_evidence_projection.py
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-A01/`.

Return a compact receipt containing exactly these scheduler/integration fields:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. A success message is not evidence by itself; bind every completion claim to exact Git identity and test evidence.
