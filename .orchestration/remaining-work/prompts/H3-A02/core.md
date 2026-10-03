# H3-A02 — Frozen Core h3-a02-core-v1.0.0

This is the launch-stable H1-A task contract. It is **not launch-complete by itself**. The controller must combine it with a Launch Overlay containing the current exact BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact governing sources below

Repository/Git evidence wins over chat memory. The projection-dataflow successor spec/plan named here govern successor Task numbering; do **not** substitute the old 25k-line V7 Task 4–12 numbering.

## Goal

Implement the amended successor Task-4 parsed-value handoff on top of the accepted Task-3 capture/parser, without reopening files or duplicating Mach-O/superblob/CodeDirectory parsing.

## Required deliverables

- Private _ParsedSignedImageProjection representation and _parse_signed_image_projection_source(source, measured_primitive).
- Exact type/shape/cross-field validation of retained Task-3 values, exact source alias preservation, and measured_primitive object identity preservation.
- No filesystem I/O, no source recapture, no parser-entry invocation, no primitive recomputation, and no Requirements/CMS preimage reconstruction.
- Focused RED/GREEN tests for the amended retained-value contract; historical raw-corruption tests remain regression/precondition coverage rather than new RED.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-A01

## Consumed contract fingerprints

- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- gate0_task3_frozen_candidate: `a7075eb1bf8b7e7344f937e72d96cf573b3174a9`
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
- src/gate0/feasibility/macos_stage_b_evidence_projection.py
- src/gate0/feasibility/macos_stage_b_evidence_boundary.py
- tests/gate0/unit/evidence_dag_fixtures.py
- tests/gate0/unit/test_evidence_projection.py

## Exclusive write domain

- src/gate0/feasibility/macos_stage_b_evidence_projection.py
- tests/gate0/unit/evidence_dag_fixtures.py
- tests/gate0/unit/test_evidence_projection.py
- .orchestration/remaining-work/runs/H3-A02/

The task-specific `.orchestration/remaining-work/runs/H3-A02/` directory is for high-volume worker findings, compact state, exact test evidence, Problems, and terminal handoff so the root context stays small.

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

- Dispatch three concurrent read-only/design lanes: amendment semantics and owner rulings; retained-value invariant/test matrix; forbidden filesystem/parser/recompute path audit.
- Assign exactly one active product writer for macos_stage_b_evidence_projection.py. A separate exclusive test writer may own test_evidence_projection.py/evidence_dag_fixtures.py if file ownership is non-overlapping.
- Do not let a worker 'improve' Task-3 raw parsing. Task-3 permanently owns capture and structural parsing established by the accepted candidate.

## Task-specific frozen contract

- Consumes exact VerifiedSignedImageProjectionSource + exact N4ABoundaryPrimitive and preserves both exact objects/retained values.
- Closed blob coverage means pairwise non-overlap inside declared bounds; it does NOT require gap-free tiling. Gaps/trailing bytes within declared superblob bounds are allowed.
- Task-4 does not authenticate arbitrary source↔primitive same-invocation pairing. It preserves exact source and primitive; same-flow association belongs to successor Task-6/H3-A04.
- parsed.measured_primitive is measured_primitive is mandatory.
- No alternate provenance token, side map, public token, or second capture/parser path.

## Focused TDD / verification hooks

- New behavioral RED must cover wrong source/primitive types, missing/duplicate/reordered -1..-7 special-slot labels, malformed retained-value shapes/cross-field relations, source alias breakage, and primitive identity substitution.
- Add/retain a guard proving no filesystem I/O, no capture reopen, and no Task-3 raw parser entry is called by the amended Task-4 helper.
- Historical tests test_superblob_index_relationship_corruptions_refuse, test_code_directory_and_special_slot_relationships_refuse, and test_slots_minus_four_and_minus_six_are_structural_zero_state_only are regression/precondition evidence; do not manufacture RED by weakening them.
- PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-A02/`.

Return a compact receipt containing exactly these scheduler/integration fields:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. A success message is not evidence by itself; bind every completion claim to exact Git identity and test evidence.
