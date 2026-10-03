# H3-D03 — Frozen Core h3-d03-core-v1.0.0

This is the launch-stable H1-D task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The retained Gate-1 controller/candidate is reference evidence only where the current handoff says reimplement; never import stale eligibility/maturity state by inertia.

## Goal

Reimplement deterministic arm-local ranking and post-production comparison evaluation with strict one-axis interpretation, validity/outcome separation, and explicit omission/failure accounting.

## Required deliverables

- Create deterministic src/gate1/ranking.py for arm-local compatible-space ranking with stable tie order and explicit FAILED/OMITTED coverage rows rather than silent dropping.
- Create src/gate1/evaluation.py that consumes rankings + judgments only after candidate production and never imports/calls retrieval/model/provider adapters.
- Implement query-macro Hit@k as the minimal current primary metric primitive while keeping metric configuration explicit/versioned; do not freeze it as the universal future Gate-1 metric.
- Separate protocol validity from outcome: invalid protocol yields no outcome claim; valid quality/resource/coverage failure remains valid negative evidence.
- Preserve failure precedence and attributable omission counts; report per-arm coverage, primary estimand, delta, failure class, and neutral synthetic/generated conclusion without real-winner language.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-D01

Reconcile every predecessor head at launch. If its actual interface materially contradicts this Frozen Core, mark `DIRTY_BY_CONTRACT_DELTA` rather than adding hidden shims.

## Consumed contract fingerprints

- gate1_synthetic_candidate: `2db80cdc666ef28e00e078db53d107b00a2bd41c`
- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- gate1_benchmark_spec: `0ee6fee4851a8087f63aba12f626b513c5563915`
- gate1_synthetic_plan: `6910b3c74278255b533f74ebc0af413e44ea63e5`
- execution_bootstrap_handoff: `ce96d0cead988a48fa3b3387fac029309f8baf62`

A fingerprint delta invalidates this core until reconciled.

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md#blob=ce96d0cead988a48fa3b3387fac029309f8baf62
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
- docs/superpowers/specs/2026-09-13-gate1-representation-capability-benchmark-design.md@d39fad8412b904d7d79cad8e15688bd4b348991f#blob=0ee6fee4851a8087f63aba12f626b513c5563915
- docs/superpowers/plans/2026-09-13-gate1-synthetic-benchmark-scaffolding-v2.md@6071ff37028a7bf8e79fce39f77db4edb380cd6b#blob=6910b3c74278255b533f74ebc0af413e44ea63e5
- certified synthetic reference commit 2db80cdc666ef28e00e078db53d107b00a2bd41c (reference/reimplementation source only; do not wholesale merge)
- src/gate1/ranking.py@2db80cdc666ef28e00e078db53d107b00a2bd41c
- src/gate1/evaluation.py@2db80cdc666ef28e00e078db53d107b00a2bd41c
- src/gate1/contracts/ (H3-D01 dependency output at launch)

## Exclusive write domain

- src/gate1/ranking.py
- src/gate1/evaluation.py
- tests/gate1/unit/test_ranking.py
- tests/gate1/unit/test_evaluation.py
- .orchestration/remaining-work/runs/H3-D03/

Persist detailed worker findings under `.orchestration/remaining-work/runs/H3-D03/`; return compact summaries to root.

## Mandatory parallel execution contract

- `DISPATCH_INDEPENDENT_H4_CONCURRENTLY`.
- `ROOT_IS_CONTROL_PLANE`.
- `RECYCLE_TERMINAL_CHILD_SLOTS`.
- `EXCLUSIVE_WRITER_OWNERSHIP`.
- `NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT`.
- Behavior changes use TDD; unexpected failures use systematic-debugging; completion uses verification-before-completion.
- `ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER`: BUILD_GREEN queues one feature-level requesting-code-review bound to exact candidate generation.
- `VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD`: review/repair blocks only affected convergence descendants.

## H4 decomposition guidance

- Dispatch independent lanes for rank admissibility/ties, omission/failure rows, evaluation metric math, validity/outcome precedence, and label-firewall static inspection.
- Use separate exclusive writers for ranking.py and evaluation.py with disjoint test files; root integrates against the exact D01 contract head.
- Keep an independent oracle in tests for tie ordering and metric calculation; do not derive expected values by calling production helpers.
- If D01 contract fields materially differ from assumptions here, reconcile core rather than adding hidden compatibility shims.

## Task-specific frozen contract

- Vectors are never cross-scored merely because dimensions match; canonical space compatibility governs.
- Ranking/candidate production cannot read judgments/labels.
- Coverage omissions and failures are first-class outputs.
- Validity is protocol truth; PASS/FAIL-like outcome is meaningful only for valid protocol.
- Generated fixture superiority is not a real model/provider winner.

## Focused TDD / verification hooks

- RED: arm mismatch/space incompatibility/nonfinite/zero/non-normalized vectors refuse where applicable; stable tie key is deterministic.
- RED: explicit failed/omitted candidates remain coverage rows and never acquire fabricated rank/score.
- RED: evaluator signature/path has no adapter/model/provider invocation and judgments enter only evaluation.
- RED: invalid protocol => INVALID_PROTOCOL/no outcome; valid quality/resource/required-coverage failures remain valid negative evidence.
- RED: deterministic query-macro Hit@k, tie/no-advantage case, positive synthetic delta, complete/incomplete coverage accounting.
- RED: benchmark status namespace contains no WINNER/PROMOTED/SELECTED semantic.
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/gate1/unit/test_ranking.py tests/gate1/unit/test_evaluation.py
- git diff --check

For behavior changes: meaningful behavioral RED first, minimal authorized GREEN, then focused regression. Environment/collection failure is not TDD RED. Keep test oracles independent from production logic.

## Failure policy

- Unexpected failures use systematic-debugging before repair.
- Maximum three evidence-supported failed remediation generations per load-bearing root-cause family.
- PARK only affected descendants after bounded exhaustion; unrelated READY work continues.
- Authority/provenance/label-leakage/evidence-integrity failures fail closed.
- Do not widen to real benchmark/provider/model/media authority to rescue a generated fixture.

## Prohibited scope

- wholesale merge/cherry-pick of controller/gate1/portfolio-v1 or the certified synthetic branch
- copying stale real-mode eligibility/controller maturity state into current main
- real Gate-1 benchmark execution, winner selection, or arm recommendation based on generated fixtures
- provider/cloud inference, credentials, network egress, provider transport
- model/checkpoint download/change
- protected/archive-media execution
- persistent vector service, ANN adoption, queue/scheduler/daemon/service infrastructure
- Gate promotion or current-main integration
- editing/render/export/QC work
- semantic timestamps treated as deterministic edit boundaries
- shared canonical-contract mutation
- destructive Git operations

## Terminal receipt

Persist detailed state under `.orchestration/remaining-work/runs/H3-D03/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Success messages are not evidence without exact Git/candidate/test bindings.
