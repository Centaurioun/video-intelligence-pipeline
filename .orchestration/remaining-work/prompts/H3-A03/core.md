# H3-A03 — Frozen Core h3-a03-core-v1.0.0

This is the launch-stable H1-A task contract. It is **not launch-complete by itself**. The controller must combine it with a Launch Overlay containing the current exact BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact governing sources below

Repository/Git evidence wins over chat memory. The projection-dataflow successor spec/plan named here govern successor Task numbering; do **not** substitute the old 25k-line V7 Task 4–12 numbering.

## Goal

Implement successor Task-5 public SignedImageProjection materialization and closed canonical identity.json serialization from the amended Task-4 parsed handoff.

## Required deliverables

- project_signed_image(source, measured_primitive) -> SignedImageProjection using only the validated parsed handoff.
- All seven byte-exact retained source members preserved; Requirements and CMS preimage bytes absent while lawful digests remain.
- Canonical identity.json bytes exactly match the frozen successor fixture: 2110 bytes and SHA-256 44391c8f9e0bde48dd2a5738526428f993056e7bf1a3a211f2f9def8b78ec310.
- Closed-schema serialization rejects missing/extra/duplicate/wrong-type fields and excludes prohibited personal/post-B identity values.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-A02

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
- src/gate0/feasibility/macos_stage_b_evidence_projection.py
- tests/gate0/unit/test_evidence_projection.py

## Exclusive write domain

- src/gate0/feasibility/macos_stage_b_evidence_projection.py
- tests/gate0/unit/evidence_dag_fixtures.py
- tests/gate0/unit/test_evidence_projection.py
- .orchestration/remaining-work/runs/H3-A03/

The task-specific `.orchestration/remaining-work/runs/H3-A03/` directory is for high-volume worker findings, compact state, exact test evidence, Problems, and terminal handoff so the root context stays small.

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

- Dispatch concurrent lanes for: literal identity fixture/hash oracle; retained-member/privacy-elision tests; canonical serializer determinism/closed-schema audit.
- Only one active product writer owns macos_stage_b_evidence_projection.py; test writers must have explicit exclusive file ownership.
- Keep expected fixture bytes independent from production serialization logic so the test cannot echo the implementation.

## Task-specific frozen contract

- Use the Task-4 private parsed value; do not reparse raw bytes or recapture source.
- Bytewise UTF-8 key sorting, compact JSON, exact array order, no BOM, no final LF.
- Special slots -4 and -6 remain structural zero state, not evidence values.
- No standalone team-identifier field; do not falsely claim structural residual is absent.

## Focused TDD / verification hooks

- test_projected_members_match_retained_source_bytes
- test_projected_requirements_and_cms_preimages_are_elided
- test_identity_json_literal_fixture_bytes_and_sha256
- test_identity_json_repeat_serialization_is_identical
- test_identity_json_rejects_missing_extra_duplicate_and_wrong_type_fields
- test_identity_json_contains_primitive_exactly_once
- test_identity_json_excludes_prohibited_values_and_post_b_identity
- PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py -k 'identity_json_ or projected_members or projected_requirements_and_cms_preimages'
- PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py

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

Persist detailed state under `.orchestration/remaining-work/runs/H3-A03/`.

Return a compact receipt containing exactly these scheduler/integration fields:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. A success message is not evidence by itself; bind every completion claim to exact Git identity and test evidence.
