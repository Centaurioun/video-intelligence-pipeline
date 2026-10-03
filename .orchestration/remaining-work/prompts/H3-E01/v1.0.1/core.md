# H3-E01 — Frozen Core h3-e01-core-v1.0.1

This is the launch-stable H1-E task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved tool/model identity where applicable, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The already-verified FVS chain is the regression baseline; generalize it without upgrading its non-production authority.

## Goal

Generalize the accepted FVS temporal boundary into an explicit refinement-request contract that converts non-binding retrieval candidates into byte-bound, source-native MEASURED refinements without inventing edit authority.

## Required deliverables

- Create src/gate3/refinement_request.py with a frozen, closed RefinementRequest carrying request_id, candidate/assertion reference, source_revision_id, exact source locator, expected source SHA-256, selected stream index, requested half-open integer source-PTS endpoints, producer attempt/idempotency identity, and any declared expected timebase only as a consistency check—not as measurement.
- Refactor src/vip_fvs/refinement_adapter.py so the primary path consumes a RefinementRequest plus candidate provenance; preserve refine_retrieval_candidate/refine_candidate compatibility as a thin wrapper where possible.
- Before measurement: require named local regular-file source, hash it, require digest match, retain the incoming semantic candidate as MATCHED/binding_eligible=False, and never treat semantic seconds/rank/score as temporal authority.
- Measure the source-native stream from the named bytes, build the integer PTS table, and require requested endpoints to be justified by the measured source-native table/tail contract. No nominal-FPS arithmetic or seconds-to-frame inference.
- Bind the emitted refinement to source_revision_id, source digest, selected stream, exact timebase, evidence artifact/digest, producer attempt, and request identity. Result is MEASURED only if gate3.refinement.is_binding_eligible(...) passes.
- Hash the source again after refinement and refuse if bytes changed. A failed refinement never mutates source, candidate, or previously sealed evidence.

## Dependencies

- None inside the Frozen Atlas; launch overlay still supplies exact base/reconciliation state.

Reconcile exact dependency heads at launch. A material consumed-contract/interface delta yields `DIRTY_BY_CONTRACT_DELTA`; do not silently bypass the predecessor or create a parallel truth model. Batch-003 version 1.0.1 reconciles the consumed `gate3_refinement` binding to the exact H3-E01 repaired candidate; build evidence remains bound to core v1.0.0.

## Consumed contract fingerprints

- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- gate3_refinement: `a27f0081a94900ad3abc37f09e04d26345428062`
- real_source_fvs_reconciliation: `18f4817073e24a24661bdb8e8f49fb0c5fdf2d22`
- vip_fvs_refinement_adapter: `7f6bccdfbb1e8903a579f8560661e5a9c2455ac3`

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
- docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md#blob=ce96d0cead988a48fa3b3387fac029309f8baf62
- docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md
- docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md#blob=18f4817073e24a24661bdb8e8f49fb0c5fdf2d22
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml
- src/gate3/refinement.py#blob=a27f0081a94900ad3abc37f09e04d26345428062
- src/gate3/ingress.py
- src/gate3/container.py
- src/gate3/pts.py
- src/vip_fvs/refinement_adapter.py#blob=7f6bccdfbb1e8903a579f8560661e5a9c2455ac3
- tests/vip_fvs/adversarial/test_temporal_authority.py
- tests/vip_fvs/unit/test_real_source_temporal_authority.py

## Exclusive write domain

- src/gate3/refinement.py
- src/gate3/refinement_request.py
- src/vip_fvs/refinement_adapter.py
- tests/vip_fvs/adversarial/test_temporal_authority.py
- tests/vip_fvs/unit/test_real_source_temporal_authority.py
- .orchestration/remaining-work/runs/H3-E01/

Persist detailed child findings under `.orchestration/remaining-work/runs/H3-E01/`; root context receives compact synthesis only.

## Mandatory parallel execution contract

- `DISPATCH_INDEPENDENT_H4_CONCURRENTLY`.
- `ROOT_IS_CONTROL_PLANE`.
- `RECYCLE_TERMINAL_CHILD_SLOTS`.
- `EXCLUSIVE_WRITER_OWNERSHIP`.
- `NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT`.
- Behavior changes use TDD; unexpected failures use systematic-debugging; success uses verification-before-completion.
- `ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER`: BUILD_GREEN queues one feature-level review against the exact candidate generation.
- `VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD`: verification/repair blocks only dependent convergence, not unrelated READY BUILD.

## H4 decomposition guidance

- Dispatch concurrent read-only lanes for request schema/identity, semantic-candidate non-binding firewall, byte/stream/timebase binding, endpoint/tail cases, and source-mutation adversarial tests.
- Use exclusive writers for refinement_request.py, refinement_adapter.py, and gate3/refinement.py only if a focused predecessor defect is proven. Prefer adapter/request changes over rewriting accepted Gate-3 measurement mechanics.
- Shard tests into CFR, VFR/nonuniform PTS, wrong digest/path replacement, stream mismatch, timebase mismatch, endpoint-not-measured, tail handling, and source-changed-during-refinement.
- A critic lane must search for any seconds×fps or nominal frame arithmetic and any path where MATCHED becomes binding without fresh source-native measurement.

## Task-specific frozen contract

- RefinementRequest is a request/control object, not MEASURED evidence.
- Semantic/model/provider timing is candidate evidence only.
- Exact temporal authority begins at measured source-native PTS/timebase evidence from the named immutable bytes.
- Source revision identity and source content digest are both required and remain distinct concepts.
- A successful request never grants editorial acceptance, plan authority, render authority, or production/export authority.

## Focused TDD / verification hooks

- RED: closed RefinementRequest rejects booleans/floats for PTS, nonpositive/empty interval, malformed digest, missing revision/source/stream, and undeclared fields.
- RED: semantic candidate remains MATCHED + binding_eligible=False before refinement regardless of rank/score/provider timestamp.
- RED: digest mismatch, symlink/non-file/unavailable path, changed bytes during run, stream mismatch, and timebase contradiction refuse.
- RED: requested integer PTS endpoints must be source-native measured endpoints (or accepted tail extent under existing Gate-3 tail authority); no seconds/FPS conversion.
- RED: successful refinement is MEASURED, byte/source/stream/timebase/evidence bound, and is_binding_eligible=True.
- RED: repeated identical request/evidence yields deterministic authority identity where the existing Gate-3 contract defines it; changed request/source identity does not alias.
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/adversarial/test_temporal_authority.py tests/vip_fvs/unit/test_real_source_temporal_authority.py
- Run focused Gate-3 refinement/PTS/container unit regressions.
- git diff --check

Meaningful behavioral RED first; environment/tool absence is not a behavioral RED. Run disjoint lightweight test shards concurrently. Heavy FFmpeg work must use the task's declared resource lease and must not serialize unrelated lightweight work.

## Failure policy

- Unexpected failures use systematic-debugging before repair.
- Maximum three evidence-supported failed remediation generations per load-bearing root-cause family.
- PARK only affected descendants after bounded exhaustion; unrelated READY work continues.
- Temporal authority, source integrity, human-decision lineage, evidence-class, and receipt-integrity failures fail closed.
- Do not widen to protected media/production/provider/model authority to rescue a test.

## Prohibited scope

- production export, publication, distribution, or any production_eligible/export_eligible grant
- protected/archive-media execution without separate current exact-source authorization
- provider/cloud inference or transport
- model/checkpoint download/change
- semantic/model timestamps used as exact edit boundaries
- seconds × nominal FPS conversion for VFR/frame authority
- source mutation, rewrite, replacement, deletion, or cleanup
- automatic editorial ACCEPT/PASS by model/tool
- fabricated principal authority, policy authority, visual/audio observation, or Gate promotion
- canonical-main integration
- destructive Git operations

## Terminal receipt

Persist detailed state under `.orchestration/remaining-work/runs/H3-E01/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Every completion claim requires exact candidate Git identity plus observed verification evidence.
