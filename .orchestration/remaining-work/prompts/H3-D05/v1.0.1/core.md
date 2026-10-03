# H3-D05 — Frozen Core h3-d05-core-v1.0.1

This is the launch-stable H1-D task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The retained Gate-1 controller/candidate is reference evidence only where the current handoff says reimplement; never import stale eligibility/maturity state by inertia.

## Goal

Build a benchmark-ready local Gate-1 harness on generated fixtures only, exercising D01-D04 end to end without real corpus/model/provider execution or any winner claim.

## Required deliverables

- Create src/gate1/harness.py and src/gate1/cli.py plus generated fixture set/tests. Harness builds deterministic comparison inputs, executes two synthetic/local fake arms under one declared changed axis, ranks before opening judgments, evaluates, writes artifact closure, and verifies it.
- Fixture catalog includes positive valid, tied, partial/omission, valid quality failure, valid resource failure, invalid multi-axis, invalid pinned-control, source-overlap, label-leakage declaration, incompatible-space, policy-ineligible, fabricated-backend, and frozen-protocol mutation cases.
- Use only generated vectors/metadata and deterministic fake capability runners. No current local model, media file, provider, network, credential, ffmpeg, or protected source is required.
- CLI exposes generate-fixtures/run-generated/verify-generated (or equivalently explicit names) and refuses REAL execution in current H0.
- Repeated identical generated runs produce identical scientific/artifact identities after documented normalization. Harness output and receipt clearly say this is protocol readiness only: no real benchmark, no winner, no Gate promotion.
- D02 modality seams may be represented in fixture contracts, but image/video-reference execution remains unsupported unless separately implemented; generated harness must not pretend support.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-D02
- HARD_BUILD_DEPENDENCY: H3-D03
- HARD_BUILD_DEPENDENCY: H3-D04

Reconcile every predecessor head at launch. If its actual interface materially contradicts this Frozen Core, mark `DIRTY_BY_CONTRACT_DELTA` rather than adding hidden shims.

## Consumed contract fingerprints

- gate1_synthetic_candidate: `2db80cdc666ef28e00e078db53d107b00a2bd41c`
- vip_fvs_retrieval_adapter: `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6`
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
- src/gate1/contracts/ (D01 output)
- src/gate1/ranking.py (D03 output)
- src/gate1/evaluation.py (D03 output)
- src/gate1/artifacts.py (D04 output)
- src/gate1/verify.py (D04 output)
- src/vip_fvs/query_modality.py (D02 output)
- src/gate1/synthetic.py@2db80cdc666ef28e00e078db53d107b00a2bd41c

## Exclusive write domain

- src/gate1/cli.py
- src/gate1/harness.py
- tests/gate1/fixtures/
- tests/gate1/integration/
- .orchestration/remaining-work/runs/H3-D05/

Persist detailed worker findings under `.orchestration/remaining-work/runs/H3-D05/`; return compact summaries to root.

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

- At launch reconcile exact D01-D04/D02 dependency heads. Any material contract mismatch makes this core DIRTY_BY_CONTRACT_DELTA.
- Dispatch concurrent lanes for fixture generator/input-oracle separation, harness execution, CLI, valid-case integration tests, invalid-case tests, determinism/rebuild tests, and no-side-effect sentinels.
- Expected rankings/reports are independent test oracles and must not feed candidate production. Judgments are not opened until all arm outputs/rankings are complete.
- Shard valid/invalid/determinism integration tests across agents; root runs one final focused combined suite against the exact candidate.

## Task-specific frozen contract

- This is benchmark-ready protocol machinery, not a real benchmark.
- Generated fixture outcomes cannot select a model/provider/representation for production or broader study.
- No corpus authority/reviewer assignment is manufactured.
- No real model/provider cost/latency/quality claim is made.
- No image/video-reference capability is claimed merely because D02 defines a seam.
- Success may unlock later convergence work but not Gate promotion.

## Focused TDD / verification hooks

- Generated valid cases: one-axis positive, tie/no fabricated superiority, explicit partial coverage, valid quality failure, valid resource failure, deterministic rebuild.
- Generated invalid cases: multi-axis, pinned-control mismatch, source overlap, label leakage, incompatible space, policy ineligibility, fabricated runtime/backend observation, post-freeze mutation.
- No-side-effect sentinels prove zero provider/network/model download/protected media/ffmpeg and no source mutation.
- Two identical generated runs must match all identity-relevant output/report digests.
- Verifier must accept controls and reject adversarially mutated copies.
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/gate1/integration
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/gate1/unit tests/gate1/integration
- python -m compileall -q src/gate1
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-D05/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Success messages are not evidence without exact Git/candidate/test bindings.
