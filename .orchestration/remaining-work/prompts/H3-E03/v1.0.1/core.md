# H3-E03 — Frozen Core h3-e03-core-v1.0.1

This is the launch-stable H1-E task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved tool/model identity where applicable, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The already-verified FVS chain is the regression baseline; generalize it without upgrading its non-production authority.

## Goal

Generalize edit-plan assembly from the accepted single-placement path to deterministic versioned plan revisions that can pin one or more accepted measured selections with exact source/refinement/decision provenance.

## Required deliverables

- Preserve the existing single-selection build_real_edit_plan behavior and add a generalized assembly path for one or more accepted selections; do not break sealed v1 readback without an explicit versioned migration.
- Each plan selection must bind one sealed ReviewBundle, one current ACCEPT HumanDecisionArtifact, one binding-eligible MEASURED refinement/evidence digest, exact source revision/digest, selected stream/timebase, and one deterministic TimelinePlacement/SourceTimelineMapping.
- Support multiple source revisions/placements in one plan revision when their Gate-3 timeline domains are compatible. Every placement carries source interval ref, decision ref, mapping ref, track, and exact half-open timeline interval; same-track overlap remains impossible.
- Plan revision 1 has no supersedes. Revision N>1 requires the immediate prior revision, same plan_id/scope, supersedes=prior digest, and derived_from_refs containing the prior digest exactly as required by Gate-3.
- A newly supplied decision must target the exact plan revision being built. Inherited prior-revision decisions remain historical lineage only and are not silently re-used as new authority for a changed selection.
- Plan digest/placement/mapping digests are deterministic and source/refinement/decision pinned. No policy_decision_ref or principal authority is fabricated. export_eligible stays false absent the separate evidence-backed principal authority capability.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-E01
- HARD_BUILD_DEPENDENCY: H3-E02

Reconcile exact dependency heads at launch. A material consumed-contract/interface delta yields `DIRTY_BY_CONTRACT_DELTA`; do not silently bypass the predecessor or create a parallel truth model.

## Consumed contract fingerprints

Versioned successor authority records the exact E01 and E02 accepted dependency closure; prior frozen authority remains unchanged.

- gate3_plan: `b2d92277e8d433d738055787fd8fa73a3e86092f`
- vip_fvs_editorial_plan: `5471eebcbf817d5f0bf0bde28355356154ea74f1`
- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- vip_fvs_review_bundle: `a9864ca780cf0fb1022a4af66dffdd05fb0fba67`
- vip_fvs_human_decision: `ab57eede1c435d8d209f3a6160338876152199e0`
- vip_fvs_real_plan: `117d78eec5f01c315ba06a92e72ade8e4a917b9f`

- gate3_refinement: `78d6c3b26ee877e11cfadc94a4ba0643a4ad8044`

- vip_fvs_refinement_adapter: `e9b83ef1550ad4e57e1ce07479c58be675178fb6`

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
- docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md#blob=ce96d0cead988a48fa3b3387fac029309f8baf62
- docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md
- docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md#blob=18f4817073e24a24661bdb8e8f49fb0c5fdf2d22
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml
- src/gate3/plan.py#blob=b2d92277e8d433d738055787fd8fa73a3e86092f
- src/gate3/placement.py
- src/gate3/editorial.py
- src/vip_fvs/editorial_plan.py#blob=5471eebcbf817d5f0bf0bde28355356154ea74f1
- src/vip_fvs/real_plan.py#blob=117d78eec5f01c315ba06a92e72ade8e4a917b9f
- H3-E01 and H3-E02 exact dependency heads at launch

## Exclusive write domain

- src/gate3/plan.py
- src/vip_fvs/editorial_plan.py
- src/vip_fvs/real_plan.py
- tests/vip_fvs/unit/test_editorial_plan.py
- tests/vip_fvs/unit/test_real_plan.py
- .orchestration/remaining-work/runs/H3-E03/

Persist detailed child findings under `.orchestration/remaining-work/runs/H3-E03/`; root context receives compact synthesis only.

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

- Dispatch lanes for generalized selection type/validation, multi-placement deterministic mapping, revision-chain/supersedes, same-track overlap/ordering, sealed readback, and export-authority firewall.
- Use exclusive writers for gate3/plan.py, editorial_plan.py, real_plan.py and disjoint tests. Prefer product-layer assembly changes; touch Gate-3 core only for a proven generalization defect.
- Keep single-selection compatibility tests as independent regression oracle while adding two-source/two-placement generated tests.
- A falsifier lane mutates one source revision, source digest, evidence digest, decision digest/revision, placement interval, mapping digest, supersedes, or plan_id and requires refusal.

## Task-specific frozen contract

- Only binding-eligible MEASURED refinements and explicit ACCEPT decisions may authorize placements.
- Plan revision lineage is content/digest bound and append-only.
- Path, content digest, source revision, refinement identity, decision identity, and plan revision remain distinct.
- A structurally valid REAL-scoped plan is still not production/export eligible without separate principal/policy authority.
- No renderer behavior is introduced in E03.

## Focused TDD / verification hooks

- RED: one-selection legacy path remains valid and deterministic.
- RED: two accepted selections from distinct source revisions produce two correctly pinned placements/mappings and deterministic plan digest.
- RED: missing/nonbinding refinement, non-ACCEPT decision, decision/refinement/source mismatch, evidence digest mismatch, or wrong target revision refuses.
- RED: same-track overlap refuses; compatible nonoverlap/multi-track placement set succeeds according to Gate-3 placement contract.
- RED: revision 1 cannot supersede; revision N requires exact immediate prior digest/plan id/scope and sealed readback verifies lineage.
- RED: source_revision_ids equals the plan's actual pinned source revisions without path/digest substitution.
- RED: export_plan_structurally_valid may be true while export_eligible remains false under current authority.
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_editorial_plan.py tests/vip_fvs/unit/test_real_plan.py
- Run focused gate3 plan/placement/editorial regressions.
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-E03/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Every completion claim requires exact candidate Git identity plus observed verification evidence.
