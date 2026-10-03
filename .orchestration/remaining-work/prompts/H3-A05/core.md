# H3-A05 — Frozen Core h3-a05-core-v1.0.0

This is the launch-stable H1-A task contract. It is **not launch-complete by itself**. The controller must combine it with a Launch Overlay containing the current exact BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact governing sources below

Repository/Git evidence wins over chat memory. The projection-dataflow successor spec/plan named here govern successor Task numbering; do **not** substitute the old 25k-line V7 Task 4–12 numbering.

## Goal

Complete successor Tasks 7→8: explicit-handoff-only N4B sealing followed by exact additive B-tree creation, preserving one shared claim and byte-exact projection semantics.

## Required deliverables

- Task-7 seal_n4b(s7, handoff) uses only handoff.measured_primitive and handoff.projection after exact handoff claim; it never reads compatibility primitive storage or recomputes primitive members.
- Legacy primitive consumer and N4B atomically compete for the same one-shot claim; at most one succeeds including concurrent race.
- Task-8 commits B only after validation, with exact S7 parent, inherited S7 entries unchanged, exactly eight fixed projection paths, committed blobs byte-equal to handoff projection, and no B self-reference.
- Every refusal leaves no partial B.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-A04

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
- src/gate0/feasibility/macos_stage_b_evidence_boundary.py
- src/gate0/feasibility/macos_stage_b_evidence_seal.py
- src/gate0/feasibility/macos_stage_b_evidence_projection.py
- tests/gate0/unit/test_evidence_boundary.py
- tests/gate0/unit/test_evidence_seal.py

## Exclusive write domain

- src/gate0/feasibility/
- tests/gate0/unit/
- .orchestration/remaining-work/runs/H3-A05/

The task-specific `.orchestration/remaining-work/runs/H3-A05/` directory is for high-volume worker findings, compact state, exact test evidence, Problems, and terminal handoff so the root context stays small.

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

- Preserve the internal hard order: successor Task 7 must reach GREEN before behavior-changing Task 8 work starts.
- While Task 7 implementation is active, dispatch concurrent read-only/test-design lanes for claim race/slot access, alias/refusal paths, and seal API inventory.
- After Task 7 GREEN, dispatch independent Task-8 lanes for tree/path-set oracle, committed-byte reread, and partial-B refusal tests while one product writer owns seal.py.
- Do not split the one shared lifecycle claim into independent implementations just to increase agent count.

## Task-specific frozen contract

- N4B primitive source is exclusively handoff.measured_primitive.
- No registry fallback for projection/primitive bytes.
- B adds exactly eight files: executable-code-region.bin, Info.plist, CodeResources, superblob-index.bin, CodeDirectory, Entitlements.blob, DER-Entitlements.blob, identity.json.
- Requirements/CMS preimages remain absent; digests only.
- No complete-app retention and no commit/tree/post-B identity inside B.

## Focused TDD / verification hooks

- Task 7: test_legacy_primitive_claim_first_blocks_n4b; test_n4b_claim_first_blocks_legacy_primitive_consume; test_concurrent_legacy_and_n4b_claims_allow_at_most_one; compatibility-slot read/recompute/alias/claim-order negatives.
- Task 8: test_b_parent_is_exact_s7; test_b_adds_exact_eight_fixed_projection_paths; test_inherited_s7_entries_are_unchanged; test_committed_blobs_match_handoff_projection_bytes; test_b_contains_no_commit_tree_or_post_b_self_reference; test_refused_seal_leaves_no_partial_b.
- PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_seal.py tests/gate0/unit/test_evidence_boundary.py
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-A05/`.

Return a compact receipt containing exactly these scheduler/integration fields:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. A success message is not evidence by itself; bind every completion claim to exact Git identity and test evidence.
