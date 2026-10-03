# H3-A07 — Frozen Core h3-a07-core-v1.0.0

This is the launch-stable H1-A task contract. It is **not launch-complete by itself**. The controller must combine it with a Launch Overlay containing the current exact BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact governing sources below

Repository/Git evidence wins over chat memory. The projection-dataflow successor spec/plan named here govern successor Task numbering; do **not** substitute the old 25k-line V7 Task 4–12 numbering.

## Goal

Complete successor Tasks 11→12: false-green acceptance hardening, broad local/synthetic Gate-0 verification, exact candidate freeze, and compact durable handoff.

## Required deliverables

- Independent false-green tests prove old seal signature, expectation-fed fixtures, non-independent manifest bytes, and empty default-member fallbacks cannot pass.
- Focused successor suites, interface-manifest tests, and broad tests/gate0/unit regression pass on one exact immutable product/test candidate.
- Freeze exact candidate SHA/tree only after all required verification; any later product/test byte change invalidates the candidate and requires rerun.
- Persist compact H3-A07 verification/candidate/handoff state under the task run directory; enqueue asynchronous feature review on VERIFY rather than performing a reviewer-after-every-inner-task loop.
- No canonical integration or Gate promotion.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-A06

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
- tests/gate0/unit/test_evidence_constants.py
- tests/gate0/unit/evidence_dag_interface_manifest.py
- scripts/verify-gate0.py
- docs/agent-runs/run-20260927-g0r/ledger.md
- .orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-g0-rev18/handoff.json
- .orchestration/goals/goal-20260924-g0-rev18/state.json

## Exclusive write domain

- src/gate0/feasibility/
- tests/gate0/unit/
- scripts/verify-gate0.py
- .orchestration/remaining-work/runs/H3-A07/

The task-specific `.orchestration/remaining-work/runs/H3-A07/` directory is for high-volume worker findings, compact state, exact test evidence, Problems, and terminal handoff so the root context stays small.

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

- Task 11 false-green test design may use concurrent read-only lanes for seal-signature, expectation independence, literal identity fixture, and missing-member/default-path challenges; one test writer integrates them.
- After Task 11 GREEN, shard verification concurrently where isolation permits: focused boundary/projection/seal suite; exact interface-manifest named tests; static diff/path checks. Do not run multiple writers.
- Run the final broad tests/gate0/unit regression once against the exact candidate generation after all product/test bytes are frozen; sharded earlier runs do not substitute for this final binding run.
- A separate VERIFY-frontier reviewer is queued after BUILD_GREEN; do not embed a long review loop inside this BUILD root.

## Task-specific frozen contract

- Historical broad baseline counts are evidence context, not a hard-coded future pass count; record actual collected/pass/fail/error/skip/xfail counts.
- Any new or unexplained skip/xfail blocks BUILD_GREEN.
- Candidate SHA and later evidence/handoff state are distinct. Never let a docs/state commit float verification to changed product/test bytes.
- Post-freeze product/test mutation invalidates the candidate; create a new candidate generation and rerun required verification.
- No dependency install/download, build/sign/codesign, profile measurement, live Stage-B, provider/model/cloud, protected/archive media, or Gate promotion.

## Focused TDD / verification hooks

- Task 11: test_old_frozen_seal_signature_cannot_accept_new_handoff_contract; test_projection_fixture_does_not_supply_expected_values_to_verifier; test_manifest_expected_bytes_are_independent_literal; test_missing_member_cannot_be_hidden_by_empty_fixture_default.
- PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py
- PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_constants.py::test_plan_owned_interface_manifest_is_unique_and_complete tests/gate0/unit/test_evidence_boundary.py::test_successor_interface_manifest_matches_frozen_spec
- PYTHONPATH=.:src .venv-gate0/bin/pytest -q -ra tests/gate0/unit
- git diff --check
- exact changed-path audit against this H3 write domain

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

Persist detailed state under `.orchestration/remaining-work/runs/H3-A07/`.

Return a compact receipt containing exactly these scheduler/integration fields:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. A success message is not evidence by itself; bind every completion claim to exact Git identity and test evidence.
