# H3-D04 — Frozen Core h3-d04-core-v1.0.0

This is the launch-stable H1-D task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The retained Gate-1 controller/candidate is reference evidence only where the current handoff says reimplement; never import stale eligibility/maturity state by inertia.

## Goal

Reimplement the Gate-1 artifact/control/verifier layer against D01/D03 current contracts, preserving deterministic closure and independent recomputation while excluding stale controller eligibility/maturity semantics.

## Required deliverables

- Create canonical Gate-1 artifact serializers/loaders and a closed artifact registry rooted in schemas/gate1; use the historical ten-file closure as the default proven minimum unless D01 current schemas require a clearly versioned equivalent extension.
- Freeze protocol identity over comparison contract, ordered descriptors/policies, source partitions, ranking-input declarations, tie/retry/resource controls, and generated-fault controls; exclude volatile execution path/time/PID observations from scientific identity.
- Verifier validates schema closure, digests/references, envelope/payload firewall, source-disjointness/label firewall consequences, synthetic evidence boundary, explicit failure ledger, and current real-execution refusal.
- Verifier independently recomputes deterministic rankings from retained generated harness inputs when those inputs are present and always recomputes evaluation/report from retained rankings+judgments; forged rank/order/score/report/coverage must fail closed.
- No verifier path may infer authority from old Gate-1 coordinator state, old maturity labels, or the old Gate-0 continuation base. Current synthetic/generated receipt explicitly states no real benchmark, provider call, protected media, model change, winner, or Gate promotion.

## Dependencies

- SOFT_BUILD_DEPENDENCY: H3-D01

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
- src/gate1/artifacts.py@2db80cdc666ef28e00e078db53d107b00a2bd41c
- src/gate1/verify.py@2db80cdc666ef28e00e078db53d107b00a2bd41c
- tests/gate1/unit/test_artifact_verifier.py@2db80cdc666ef28e00e078db53d107b00a2bd41c
- src/gate1/contracts/ (D01 output)
- src/gate1/ranking.py (D03 output)
- src/gate1/evaluation.py (D03 output)

## Exclusive write domain

- src/gate1/artifacts.py
- src/gate1/verify.py
- scripts/verify-gate1.py
- schemas/gate1/
- tests/gate1/unit/test_artifacts_verifier.py
- .orchestration/remaining-work/runs/H3-D04/

Persist detailed worker findings under `.orchestration/remaining-work/runs/H3-D04/`; return compact summaries to root.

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

- Dispatch lanes for canonical artifact closure/digests, reference graph/envelope firewall, independent outcome recomputation, receipt/authority boundary, schema verifier, and forgery/adversarial tests.
- Use exclusive writers for artifacts.py, verify.py, scripts/verify-gate1.py, schemas adjustments, and verifier tests.
- Port mechanisms, not stale state: every historical eligibility/maturity field encountered is reviewed against current handoff before use.
- A dedicated falsifier lane mutates arm values, primary value, conclusion/status, rank order, score, coverage, frozen controls and receipt claims and requires rejection.

## Task-specific frozen contract

- Historical candidate 2db80cdc is a mechanism reference, not a current controller-state authority.
- Outcome artifacts must be anchored by independent recomputation, not self-consistent digests alone.
- Synthetic/generated evidence cannot upgrade NOT_OBSERVED runtime/provider claims.
- Exact rebuildability must be stated unavailable if required retained input bytes are absent/tombstoned.
- No real benchmark or Gate maturity promotion is emitted by verifier success.

## Focused TDD / verification hooks

- RED: exact artifact closure; missing/extra/unsorted/noncanonical records refuse.
- RED: contract/descriptor/policy/frozen-protocol digest mutation refuses; run identity derives deterministically from frozen protocol.
- RED: dangling representation/query/candidate/policy refs and envelope-owned payload fields refuse.
- RED: forged report arm values/primary value/conclusion/status and forged rank order/score/coverage refuse through independent recomputation.
- RED: invalid protocol cannot claim outcome; generated receipt cannot claim real benchmark/provider/network/protected-media/model/winner/Gate promotion.
- RED: any REAL execution artifact under current H0 authority refuses rather than accepting historical Gate-0/controller eligibility.
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/gate1/unit/test_artifacts_verifier.py
- Run D01+D03 unit regressions with verifier tests.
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-D04/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Success messages are not evidence without exact Git/candidate/test bindings.
