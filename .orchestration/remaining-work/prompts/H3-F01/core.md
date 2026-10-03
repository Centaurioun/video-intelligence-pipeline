# H3-F01 - Frozen Core h3-f01-core-v1.0.0

This is the launch-stable H1-F task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, current resource leases, resolved model identity where applicable, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The preserved Gate-2 certified candidate is mechanism evidence only; current pipeline contracts and exact launch dependency heads control implementation.

## Goal

Rebuild Gate-2 measurement, preregistration, and evidence-contract mechanics against the current local-first pipeline without importing stale controller/runtime state or preselecting infrastructure.

## Required deliverables

- Create a minimal current src/gate2 package seam plus typed measurement objects that preserve the canonical evidence taxonomy; NOT_OBSERVED remains a status/value marker with no evidence class.
- Create a fail-closed preregistration contract binding workload/configuration identity, exact dependency generations, deterministic fault schedule, metrics, numeric bounds, classification rules, evidence declarations, run/attempt identity, policy authority, and current resource-policy identity into a canonical freeze digest.
- Reject nulls/placeholders, unknown closed-schema keys, stale consumed-contract fingerprints, and requested outcome/mechanism/adoption preselection before sealing.
- Correct the historical mechanism-token firewall: descriptive baseline implementation identity such as the current SQLite-backed index/storage is allowed; only desired mechanism/adoption/disposition preselection is rejected.
- Bind requested resource class/concurrency to supplied resource-policy-v5 semantics; do not resurrect the historical static Gate-2 concurrency ceiling.
- Add closed JSON schemas for preregistration and measurement records with deterministic digest-bearing serialization. F01 does not execute workloads or choose mechanisms.

## Dependencies

- None; H3-F01 is independently READY in the frozen Atlas.

Reconcile every HARD dependency head at launch. If a predecessor changes a consumed interface/semantic assumption, mark this packet `DIRTY_BY_CONTRACT_DELTA`; do not silently port stale Gate-2 controller state or fork a second truth model.

## Consumed contract fingerprints

- gate2_synthetic_candidate: `88bff2e1be00bf3717a48c00a3529cabce3d16b5`
- gate2_reconciliation: `063ae16e9ae6122bd5a460e80a4b167aa0d60a4e`
- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- resource_policy_v5: `4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9`
- gate2_protocol_candidate: `04ea5cd54eada4ac0d0610f8f4628a7c871987b7`
- gate2_measure_candidate: `07588fc7c721068b678f41023f7358b53c275c0b`
- gate2_preregistration_schema_candidate: `3530190eabd6efccfae0cb090423c310c6e12c02`
- gate2_measurement_schema_candidate: `0bf2b12cd75a0d72e815e82089f180a7d5e04070`

A changed consumed fingerprint invalidates this core until reconciled.

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml#blob=4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9
- docs/audits/2026-09-13-portfolio-state-reconciliation-after-gate2-m3.md#blob=063ae16e9ae6122bd5a460e80a4b167aa0d60a4e
- src/gate2/protocol.py@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=04ea5cd54eada4ac0d0610f8f4628a7c871987b7
- src/gate2/measure.py@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=07588fc7c721068b678f41023f7358b53c275c0b
- schemas/gate2/preregistration.json@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=3530190eabd6efccfae0cb090423c310c6e12c02
- schemas/gate2/measurement.json@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=0bf2b12cd75a0d72e815e82089f180a7d5e04070

## Exclusive write domain

- src/gate2/__init__.py
- src/gate2/measure.py
- src/gate2/preregistration.py
- schemas/gate2/measurement.json
- schemas/gate2/preregistration.json
- tests/gate2/unit/test_measure.py
- tests/gate2/unit/test_preregistration.py
- tests/gate2/integration/test_preregistration_contract.py
- .orchestration/remaining-work/runs/H3-F01/

Persist high-volume worker evidence under `.orchestration/remaining-work/runs/H3-F01/`; root context receives compact summaries.

## Mandatory parallel execution contract

- `DISPATCH_INDEPENDENT_H4_CONCURRENTLY`: launch all genuinely independent dependency-safe H4 lanes in the same wave.
- `ROOT_IS_CONTROL_PLANE`: root schedules, integrates, verifies, and adjudicates; delegable substantive work belongs in children.
- `RECYCLE_TERMINAL_CHILD_SLOTS`: refill useful capacity as soon as children terminate.
- `EXCLUSIVE_WRITER_OWNERSHIP`: no two active writers own the same path; read-only workers may inspect shared immutable state.
- `NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT`: do not impose reviewer-after-every-inner-task sequencing.
- Use TDD for behavior changes, systematic-debugging for unexpected failures, and verification-before-completion for success claims.
- `ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER`: BUILD_GREEN enqueues one feature-level requesting-code-review job bound to the exact candidate generation.
- `VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD`: review/repair may block this candidate's convergence but not unrelated READY BUILD.

## H4 decomposition guidance

- Dispatch independent lanes for measurement/evidence semantics, preregistration/sealing, JSON-schema design, and adversarial mechanism-preselection/stale-fingerprint tests.
- Give source/schema/test files exclusive writers and integrate only after their interfaces agree.
- Use a read-only critic to identify stale Gate-2 runtime/controller assumptions instead of porting them.
- Do not implement workload execution, restart harnesses, dispositions, or mechanism comparison in F01.

## Task-specific frozen contract

- The certified Gate-2 candidate is a mechanism reference, not current runtime/controller authority.
- Real reliability/scale deficit remains NOT_OBSERVED at prompt freeze; mechanism justified remains NONE.
- F01 may establish protocol readiness only; it cannot create real Gate-2 outcome evidence or M4/Gate-promotion eligibility.

## Focused TDD / verification hooks

- RED: measured values require a canonical evidence class and derivation; NOT_OBSERVED has no evidence_class and requires a non-decision reason.
- RED: a decision/disposition label cannot stand in for measurement and a single sample cannot silently claim distribution evidence.
- RED: preregistration bytes/freeze digest are deterministic and change on identity/bound/fault/dependency mutation.
- RED: null/placeholder/stale fingerprint/open-key inputs fail closed.
- RED: requested mechanism/adoption/disposition preselection is rejected while descriptive current baseline storage/index identity is accepted.
- RED: resource-class/concurrency inputs use supplied resource-policy-v5 semantics rather than a historical hard-coded ceiling.
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/gate2/unit/test_measure.py tests/gate2/unit/test_preregistration.py tests/gate2/integration/test_preregistration_contract.py
- python -m compileall -q src/gate2
- git diff --check

For each behavior change: establish a meaningful RED caused by missing/broken behavior, not environment/collection failure; implement the smallest authorized change; run focused GREEN; then run stated regressions. Never weaken an oracle merely to pass.

## Failure policy

- Routine local prerequisite recovery follows resource-policy-v5 within this task's narrower authority.
- Unexpected behavioral/test/integration failure uses systematic-debugging before repair.
- Maximum three evidence-supported failed remediation generations per load-bearing root-cause family.
- After bounded exhaustion, PARK only affected descendants; continue unrelated READY work.
- Authority/provenance/evidence-integrity failures fail closed.
- Never widen authority or preselect infrastructure to force GREEN.
- If a consumed-contract fingerprint differs from this Frozen Core, stop as `DIRTY_BY_CONTRACT_DELTA`.

## Prohibited scope

- canonical-main integration or merge
- protected/archive-media traversal, decode, indexing, retrieval, editing, or QC without separate exact authorization
- provider/cloud inference, provider transport, or unrelated network egress
- model/checkpoint/weights download or silent model/runtime substitution
- production render/export/publication/distribution
- real Gate-2 workload outcome, M4 readiness, Gate promotion, or archive-scale readiness claims
- mechanism adoption or preselection of ANN/vector database, cache service, durable queue, daemon, distributed scheduler, or proxy infrastructure
- semantic/model timestamps promoted to exact edit boundaries
- seconds-times-nominal-FPS inference for VFR/source-frame work
- source mutation, rewrite, canonicalization, deletion, or destructive cleanup
- destructive Git: hard reset, git clean, force push, reflog/prune/destructive worktree cleanup

## Terminal receipt

Persist detailed state under `.orchestration/remaining-work/runs/H3-F01/`.

Return only:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. A success message is not completion evidence; bind every completion claim to exact Git/candidate identity and freshly observed verification.
