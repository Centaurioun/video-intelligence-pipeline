# H3-A04 — Frozen Core h3-a04-core-v1.0.1

This is the launch-stable H1-A task contract. It is **not launch-complete by itself**. The controller must combine it with a Launch Overlay containing the current exact BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact governing sources below

Repository/Git evidence wins over chat memory. The projection-dataflow successor spec/plan named here govern successor Task numbering; do **not** substitute the old 25k-line V7 Task 4–12 numbering.


## Owner-adopted Option B — fixed signer-observation leaf and single boundary constructor (2026-10-26)

**ADOPTED as a governing interpretation, not a Task-6 source-write authorization.** The original v1.0.0 Frozen Core remains immutable; Owner chose Option B from the reviewed PR #220 ruling. This successor clarifies the one-shot *measurement-and-primitive-production flow* while preserving the former result/handoff/lifecycle constraints.

- `_run_codesign_entitlements(application)` is the **sole fixed signer-observation subleaf** and must be invoked **exactly once**. It returns a successful `subprocess.CompletedProcess[bytes]`, never `N4ABoundaryPrimitive`. The existing boundary verifies its return code and byte-valued stdout; no retry, alternate observation route, compatibility shim or duplicate producer.
- `measure_and_handoff_n4a` derives accepted S1 renderer digest/byte length from exactly accepted S1 bytes, derives signer-entitlements digest/length from exactly observed successful signer stdout and constructs **exactly one** five-field `N4ABoundaryPrimitive` inside the boundary: `format`, `renderer_input_sha256`, `renderer_input_octets`, `signer_entitlements_sha256`, `signer_entitlements_octets`.
- That **same Python object** (`is`, not merely equal field values) propagates through registration, successor Task-4 input, Task-5 projection, `N4ASealHandoff.measured_primitive` and `N4AProductionResult.primitive`. Maintain `result.seal_capability is handoff.capability` and `result.transient_application is handoff.source_application`. Preserve accepted Task-3 descriptor-anchored, write-free lifecycle, source-to-primitive same-flow binding, all refusal and cleanup semantics.
- No second primitive constructor, optional/default handoff, alternate measurement, unmeasured digest fabrication, or reopening of Task-3 architecture. No real codesign/signing/build/host operation is authorized by this **contract-only** adoption; later synthetic tests and implementation require separately evaluated path-bound authority.
- The former sentence “fixed measurement leaf remains sole primitive producer” means the **single in-boundary measurement-and-primitive-production flow**, not that the subprocess observation helper returns a primitive. This replaces that ambiguous interpretation only in v1.0.1; never rewrite the v1.0.0 historical Core.

## Goal

Implement successor Task-6 verifier-controlled same-flow association and atomic N4A handoff wiring while preserving the accepted Task-3 source lifecycle.

## Required deliverables

- Atomically transition N4AProductionResult to the exact five-field successor shape with mandatory n4b_handoff.
- measure_and_handoff_n4a calls the fixed signer-observation subleaf exactly once, validates the successful CompletedProcess[bytes], constructs one primitive in the boundary from accepted S1 bytes and exact signer stdout, then uses accepted Task-3 capture + amended Task-4 + Task-5 projection.
- Construct/register one complete N4ASealHandoff with exact identity aliases: result.primitive is handoff.measured_primitive; result.seal_capability is handoff.capability; result.transient_application is handoff.source_application.
- Task-6 owns same-flow association; no optional/default handoff, compatibility shim, second primitive constructor, or second measurement path.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-A03

## Consumed contract fingerprints

- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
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
- src/gate0/feasibility/macos_stage_b_evidence_boundary.py
- src/gate0/feasibility/macos_stage_b_evidence_projection.py
- src/gate0/feasibility/macos_stage_b_evidence_constants.py
- tests/gate0/unit/evidence_dag_fixtures.py
- tests/gate0/unit/evidence_dag_interface_manifest.py
- tests/gate0/unit/test_evidence_boundary.py
- tests/gate0/unit/test_evidence_projection.py

## Exclusive write domain

- src/gate0/feasibility/macos_stage_b_evidence_boundary.py
- src/gate0/feasibility/macos_stage_b_evidence_projection.py
- tests/gate0/unit/test_evidence_boundary.py
- tests/gate0/unit/test_evidence_projection.py
- .orchestration/remaining-work/runs/H3-A04/

The task-specific `.orchestration/remaining-work/runs/H3-A04/` directory is for high-volume worker findings, compact state, exact test evidence, Problems, and terminal handoff so the root context stays small.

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

- Dispatch concurrent read-only/test-design lanes for result/interface shape, exact-object aliases and lifecycle token, measurement-leaf call-count/duplicate-path audit, and Task-3 regression preservation.
- Use one product writer for boundary/constants changes at a time; if projection.py must change for a genuine Task-6 defect, give it exclusive ownership and record the contract delta.
- Root integrates tests and implementation only after each independent lane reports exact findings.

## Task-specific frozen contract

- This H3 is the owner of source↔primitive same-flow binding; H3-A02 intentionally did not authenticate arbitrary pairings.
- The fixed signer-observation subleaf executes exactly once and returns CompletedProcess[bytes]; the one boundary flow constructs exactly one primitive, the same object used by every consumer. No separate primitive-return helper is authorized.
- Retain accepted descriptor-anchored capture and verifier-owned write-free lifecycle; do not reopen Task-3 architecture.
- All existing constructors transition atomically with the five-field result contract.

## Focused TDD / verification hooks

- test_n4a_result_legacy_fields_and_additive_handoff_are_exact
- test_successor_interface_manifest_matches_frozen_spec
- test_n4a_boundary_returns_exact_primitive_capability_application_aliases
- test_n4a_measurement_leaf_runs_once_and_same_object_enters_handoff
- test_n4a_boundary_has_no_second_primitive_constructor_or_measurement_path
- PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py -k 'n4a_result_legacy_fields_and_additive_handoff_are_exact or successor_interface_manifest_matches_frozen_spec or n4a_boundary_returns_exact_primitive_capability_application_aliases or n4a_measurement_leaf_runs_once_and_same_object_enters_handoff or n4a_boundary_has_no_second_primitive_constructor_or_measurement_path'
- PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-A04/`.

Return a compact receipt containing exactly these scheduler/integration fields:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. A success message is not evidence by itself; bind every completion claim to exact Git identity and test evidence.
