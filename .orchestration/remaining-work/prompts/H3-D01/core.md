# H3-D01 — Frozen Core h3-d01-core-v1.0.0

This is the launch-stable H1-D task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The retained Gate-1 controller/candidate is reference evidence only where the current handoff says reimplement; never import stale eligibility/maturity state by inertia.

## Goal

Reimplement the Gate-1 protocol foundation against current contracts: closed schemas/types, capability descriptors, common benchmark envelope, one-axis/pinned-control validation, source-disjointness, label firewall, and fail-closed current authority semantics.

## Required deliverables

- Create current src/gate1 package foundation, canonical JSON/JSONL helpers, contracts/types.py and contracts/validator.py, plus closed schemas/gate1.
- Preserve canonical space_id/representation_id meanings; CapabilityDescriptor projects capability/space identity and operation/input-mode support but never creates a rival compatibility identity.
- Keep operation payload separate from BenchmarkEnvelope. Envelope owns run/attempt/arm/input coverage, omission/error, requested/resolved runtime provenance, config/policy references, resource observations, validity/outcome references.
- Validate exactly one declared material changed axis and all pinned controls; reject silent compound comparisons, duplicate/missing arm descriptors, incompatible representation use, source-partition overlap, policy ineligibility, malformed provenance, and labels/judgments in candidate-production inputs.
- Current H0 synthetic/generated mode is executable. REAL mode is structurally representable for future extension but must fail closed with current-authority-not-granted; do not encode the old continuation-base or old terminal-eligibility controller rule as current authority.
- Synthetic descriptors/results must use NOT_OBSERVED for unmeasured backend/runtime claims and cannot invent provider/resource evidence.

## Dependencies

- None inside the Frozen Atlas; launch overlay still supplies exact base/reconciliation state.

Reconcile every predecessor head at launch. If its actual interface materially contradicts this Frozen Core, mark `DIRTY_BY_CONTRACT_DELTA` rather than adding hidden shims.

## Consumed contract fingerprints

- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- gate1_synthetic_candidate: `2db80cdc666ef28e00e078db53d107b00a2bd41c`
- execution_portfolio_design: `ab92ab94584978e4c5d71450724b5b932ac80188`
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
- src/gate1/contracts/types.py@2db80cdc666ef28e00e078db53d107b00a2bd41c
- src/gate1/contracts/validator.py@controller/gate1/portfolio-v1
- schemas/gate1/@controller/gate1/portfolio-v1

## Exclusive write domain

- src/gate1/__init__.py
- src/gate1/canonical_json.py
- src/gate1/contracts/
- schemas/gate1/
- tests/gate1/unit/test_canonical_json.py
- tests/gate1/unit/test_schemas.py
- tests/gate1/unit/test_contract_validator.py
- .orchestration/remaining-work/runs/H3-D01/

Persist detailed worker findings under `.orchestration/remaining-work/runs/H3-D01/`; return compact summaries to root.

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

- Dispatch concurrent lanes for canonical serialization/schema closure, type/envelope design, one-axis+pinned-control validation, source-disjointness/label-firewall validation, and stale-real-eligibility adversarial review.
- Use exclusive writers for canonical_json.py, contracts package, and schema/tests. Schemas and validator must converge on one closed field set before BUILD_GREEN.
- Reference the certified candidate for proven invariants, but rewrite current authority checks rather than porting old controller state.
- A critic lane must prove no fixture label/judgment field can enter candidate-production/ranking input declarations and that REAL cannot become executable merely by supplying a historical Gate-0 SHA.

## Task-specific frozen contract

- Current bootstrap disposition is authoritative: useful Gate-1 concepts are reimplemented; retained controller is not integrated as-is.
- The scientific primitive is question + estimand + one changed axis + pinned controls.
- Capability/provider family never implies supported operation/modality.
- Provider PARTIAL is provider status only, not benchmark validity/outcome.
- Gold/judgment inputs are structurally unavailable to candidate production.
- Current real-benchmark eligibility is NOT AUTHORIZED/NOT OBSERVED; do not revive stale controller assumptions.

## Focused TDD / verification hooks

- RED/GREEN canonical JSON/JSONL determinism, finite-number rules, sorted unique record IDs and SHA-256 helpers.
- RED/GREEN closed schema registry and separate envelope/payload schemas.
- RED: exactly one changed axis; missing/different pinned controls; source partition overlap; judgments in ranking inputs; duplicate/missing arms; incompatible space use; denied/expired/revoked policy; fabricated backend observation.
- RED: REAL mode refuses under current H0 authority regardless of historical continuation/candidate SHA; SYNTHETIC/generated mode remains admissible.
- RED: validator has no implicit provider/model/network side effect and no winner/promotion status namespace.
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/gate1/unit/test_canonical_json.py tests/gate1/unit/test_schemas.py tests/gate1/unit/test_contract_validator.py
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-D01/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Success messages are not evidence without exact Git/candidate/test bindings.
