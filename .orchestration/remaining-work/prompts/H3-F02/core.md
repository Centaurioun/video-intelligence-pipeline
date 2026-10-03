# H3-F02 - Frozen Core h3-f02-core-v1.0.0

This is the launch-stable H1-F task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, current resource leases, resolved model identity where applicable, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The preserved Gate-2 certified candidate is mechanism evidence only; current pipeline contracts and exact launch dependency heads control implementation.

## Goal

Build a bounded deterministic generated/synthetic workload, fault, restart, and recovery apparatus against the exact current index and FVS dependency heads, without introducing external reliability infrastructure.

## Required deliverables

- Create deterministic generated/synthetic workload fixtures with explicit seed and bounded dimensions that exercise current semantic-index, multi-source recovery, and non-production FVS verification surfaces without protected/archive media, provider calls, model downloads, or production output.
- Port useful deterministic Gate-2 fault taxonomy semantics, explicitly separating HARNESSED, NOT_YET_HARNESSED, and UNREACHABLE; unavailable injectors can never be scored PASS.
- Create a recovery harness binding exact F01/C04/E05 generations plus workload/configuration digests, attempts/checkpoints, and pre/post state digests; it tests restart/replay/idempotent convergence without becoming a second product journal or provenance store.
- Exercise current H1-B/C index lifecycle and FVS verification seams through adapters/fakes/generated fixtures while preserving SQLite-authoritative tail recovery and C04 journal authority.
- Emit deterministic fault/restart/work measurements and explicit NOT_OBSERVED carriers for F03; do not classify deficits, select mechanisms, or adopt infrastructure.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-F01
- HARD_BUILD_DEPENDENCY: H3-C04
- HARD_BUILD_DEPENDENCY: H3-E05

Reconcile every HARD dependency head at launch. If a predecessor changes a consumed interface/semantic assumption, mark this packet `DIRTY_BY_CONTRACT_DELTA`; do not silently port stale Gate-2 controller state or fork a second truth model.

## Consumed contract fingerprints

- gate2_synthetic_candidate: `88bff2e1be00bf3717a48c00a3529cabce3d16b5`
- persistent_index_attempt4: `279c585d62becee5d369077c063d634fe54524a5`
- real_source_fvs_reconciliation: `18f4817073e24a24661bdb8e8f49fb0c5fdf2d22`
- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- resource_policy_v5: `4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9`
- gate2_faults_candidate: `5fe858a9087e8c2a7bc8eb1cff4bb6590d06d2f1`
- gate2_workload_candidate: `07a009b09890f7bede1087874e9242e064d8aacb`
- gate2_model_candidate: `b3808a664c4e78a504d642c734277bbf833bdb3d`
- gate2_experiments_candidate: `0a4e1f57274ea1b7575ac6e0b96327fd1e515a9c`

A changed consumed fingerprint invalidates this core until reconciled.

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml#blob=4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9
- docs/audits/2026-09-13-portfolio-state-reconciliation-after-gate2-m3.md#blob=063ae16e9ae6122bd5a460e80a4b167aa0d60a4e
- docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md#blob=279c585d62becee5d369077c063d634fe54524a5
- docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md#blob=18f4817073e24a24661bdb8e8f49fb0c5fdf2d22
- src/gate2/workload.py@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=07a009b09890f7bede1087874e9242e064d8aacb
- src/gate2/faults.py@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=5fe858a9087e8c2a7bc8eb1cff4bb6590d06d2f1
- src/gate2/model.py@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=b3808a664c4e78a504d642c734277bbf833bdb3d
- src/gate2/experiments.py@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=0a4e1f57274ea1b7575ac6e0b96327fd1e515a9c
- H3-F01 exact BUILD_GREEN head and Frozen Core at launch
- H3-C04 exact BUILD_GREEN head and recovery/journal contracts at launch
- H3-E05 exact BUILD_GREEN head and independent verification/receipt contracts at launch

## Exclusive write domain

- src/gate2/workload.py
- src/gate2/faults.py
- src/gate2/recovery.py
- tests/gate2/unit/test_workload.py
- tests/gate2/unit/test_faults.py
- tests/gate2/integration/test_recovery_apparatus.py
- .orchestration/remaining-work/runs/H3-F02/

Persist high-volume worker evidence under `.orchestration/remaining-work/runs/H3-F02/`; root context receives compact summaries.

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

- After all HARD_BUILD dependencies are green, dispatch independent lanes for generated workload construction, fault injectors, restart/recovery harness, and dependency-bound integration/falsification tests.
- Keep workload/fault identity deterministic and isolate wall-clock/resource observations from deterministic identity.
- Use one writer per source/test file; C04/E05 product surfaces are read-only unless their own REPAIR frontier is activated.
- Unsupported fault classes remain explicit NOT_YET_HARNESSED/UNREACHABLE rather than triggering speculative infrastructure.

## Task-specific frozen contract

- F02 consumes exact current product dependency heads at launch; preserved Gate-2 code supplies mechanism ideas only.
- Generated/synthetic evidence may establish apparatus behavior but never a real archive reliability/scale outcome.
- The harness is not a daemon, queue, scheduler service, source of truth, or replacement for product recovery/provenance.

## Focused TDD / verification hooks

- RED: same seed and exact dependency/config identities produce identical fixture bytes/digests/fault schedule; changed identity changes generation.
- RED: recovery harness refuses stale F01/C04/E05 heads, changed manifest/generation/space/receipt identity, and corrupt/partial harness state.
- RED: crash-before-action, post-side-effect/pre-completion crash, and restart reconstruction converge through current idempotent semantics without duplicate canonical writes.
- RED: harnessed duplicate/concurrent/referential faults are detected; NOT_YET_HARNESSED/UNREACHABLE cannot report PASS.
- RED: harness never opens protected/archive media, performs provider/network/model activity, adopts a mechanism, or mutates product provenance authority.
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/gate2/unit/test_workload.py tests/gate2/unit/test_faults.py tests/gate2/integration/test_recovery_apparatus.py
- Run focused H3-C04 recovery and H3-E05 verifier/receipt regressions against exact dependency candidates.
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-F02/`.

Return only:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. A success message is not completion evidence; bind every completion claim to exact Git/candidate identity and freshly observed verification.
