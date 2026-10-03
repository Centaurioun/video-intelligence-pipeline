# H3-F03 - Frozen Core h3-f03-core-v1.0.0

This is the launch-stable H1-F task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, current resource leases, resolved model identity where applicable, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The preserved Gate-2 certified candidate is mechanism evidence only; current pipeline contracts and exact launch dependency heads control implementation.

## Goal

Produce bounded generated/synthetic scale, restart, and performance evidence and a fail-closed evidence-to-mechanism disposition without preselecting ANN, queue, cache, daemon, or other infrastructure.

## Required deliverables

- Run only bounded generated/synthetic/non-protected workload arms through F01/F02 and exact current dependency heads, freezing workload/configuration/fault/bounds before observations; obey HEAVY_CPU resource-policy-v5 lease.
- Measure only quantities with real carriers, including supported latency/throughput/startup-open/restart-recovery/repeated-work/duplicate-work/materialization/memory metrics; absent carriers are explicit NOT_OBSERVED, never fabricated MEASURED values.
- Port/update BR-1..BR-9 and C1..C7 evidence-to-mechanism logic so a clean negative remains reachable; every mechanism row has adoption=false and may at most become eligible for separately authorized later comparison after a reproduced measured deficit.
- Treat persistent-index Attempt-4 320k measurements as historical context/oracle constraints only, never as fresh current-pipeline outcome evidence.
- Add a deterministic verifier binding exact preregistration digest, dependency/candidate heads, metric definitions/units, repetitions, bounds, fault schedule, evidence classes, and decision digest; stale/incomplete evidence fails closed.
- Add machine-readable CLI operations and closed disposition schema; outputs state synthetic/generated scope, production_eligible=false, gate_promotion=false, mechanism_adopted=false.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-F02

Reconcile every HARD dependency head at launch. If a predecessor changes a consumed interface/semantic assumption, mark this packet `DIRTY_BY_CONTRACT_DELTA`; do not silently port stale Gate-2 controller state or fork a second truth model.

## Consumed contract fingerprints

- gate2_synthetic_candidate: `88bff2e1be00bf3717a48c00a3529cabce3d16b5`
- persistent_index_attempt4: `279c585d62becee5d369077c063d634fe54524a5`
- resource_policy_v5: `4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9`
- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- gate2_reconciliation: `063ae16e9ae6122bd5a460e80a4b167aa0d60a4e`
- gate2_decision_candidate: `061d8b9bf2c32c3d7ba68cb7e70c6c99478a045e`
- gate2_verify_candidate: `a692e5036a8d5c75251b1c2416bbafda5ead2368`
- gate2_cli_candidate: `ce1004bca5a5912dc08abc29f2ea4609fda58d87`
- gate2_experiments_candidate: `0a4e1f57274ea1b7575ac6e0b96327fd1e515a9c`
- gate2_discrimination_candidate: `c78ad0b63693d73d22ed4faacf0858a8cfdc03d3`
- gate2_disposition_schema_candidate: `c2052f28b8bd6e9e12eae0903269cc095d264e9e`

A changed consumed fingerprint invalidates this core until reconciled.

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml#blob=4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9
- docs/audits/2026-09-13-portfolio-state-reconciliation-after-gate2-m3.md#blob=063ae16e9ae6122bd5a460e80a4b167aa0d60a4e
- docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md#blob=279c585d62becee5d369077c063d634fe54524a5
- src/gate2/decision.py@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=061d8b9bf2c32c3d7ba68cb7e70c6c99478a045e
- src/gate2/verify.py@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=a692e5036a8d5c75251b1c2416bbafda5ead2368
- src/gate2/cli.py@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=ce1004bca5a5912dc08abc29f2ea4609fda58d87
- src/gate2/experiments.py@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=0a4e1f57274ea1b7575ac6e0b96327fd1e515a9c
- src/gate2/discrimination.py@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=c78ad0b63693d73d22ed4faacf0858a8cfdc03d3
- schemas/gate2/disposition.json@88bff2e1be00bf3717a48c00a3529cabce3d16b5#blob=c2052f28b8bd6e9e12eae0903269cc095d264e9e
- H3-F01 and H3-F02 exact BUILD_GREEN heads and Frozen Cores at launch

## Exclusive write domain

- src/gate2/decision.py
- src/gate2/verify.py
- src/gate2/cli.py
- schemas/gate2/disposition.json
- tests/gate2/unit/test_decision.py
- tests/gate2/unit/test_verify.py
- tests/gate2/integration/test_cli.py
- tests/gate2/integration/test_scale_restart_decision.py
- .orchestration/remaining-work/runs/H3-F03/

Persist high-volume worker evidence under `.orchestration/remaining-work/runs/H3-F03/`; root context receives compact summaries.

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

- Dispatch independent lanes for metric-carrier/performance measurement, decision/discrimination, verifier/schema, CLI/integration, and an adversarial critic attempting to force mechanism adoption or upgrade NOT_OBSERVED.
- Use exclusive writers for source/schema/test files; root reconciles shared result schema after lane completion.
- A falsifier lane tests clean-negative reachability, unreproduced crossings, ambiguous classes, observability gaps, stale identities, and adoption=false for every mechanism row.
- Keep historical Attempt-4 timing separate from current generated measurements; do not compare infrastructure candidates unless a current measured trigger exists.

## Task-specific frozen contract

- No ANN/vector database, cache service, queue, daemon, distributed scheduler, proxy service, or other reliability mechanism is selected by this task.
- A measured deficit can make the smallest mapped mechanism eligible for later evaluation only; adoption requires a separate comparison and authority.
- F03 creates bounded synthetic/generated evidence only and cannot claim real Gate-2 outcome, M4 readiness, production readiness, or Gate promotion.

## Focused TDD / verification hooks

- RED: no bound crossing with complete observations yields BR-1; missing carrier yields observability disposition rather than fabricated clean negative.
- RED: invalid policy/identity, invalid protocol, unreproduced crossing, ambiguous class, no mapped mechanism, insufficient observability, mechanism-eligible-later, and unmet-precondition map deterministically to fail-closed branches.
- RED: every mechanism record has adoption=false; no CLI/request field can preselect ANN/vector DB/cache/queue/scheduler/daemon or turn eligibility into adoption.
- RED: verifier rejects changed freeze digest, dependency head, workload/config/fault identity, metric unit/bound/repetition, evidence class, or decision digest.
- RED: historical Attempt-4 values cannot satisfy a current measurement carrier without newly recorded current-run observation.
- RED: CLI deterministic identity fields and outputs always record synthetic/generated scope, production_eligible=false, gate_promotion=false, mechanism_adopted=false.
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/gate2/unit/test_decision.py tests/gate2/unit/test_verify.py tests/gate2/integration/test_cli.py tests/gate2/integration/test_scale_restart_decision.py
- Run full tests/gate2 plus focused current persistent-index/recovery regressions required by F02.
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-F03/`.

Return only:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. A success message is not completion evidence; bind every completion claim to exact Git/candidate identity and freshly observed verification.
