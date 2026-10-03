# H3-D02 — Frozen Core h3-d02-core-v1.0.0

This is the launch-stable H1-D task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The retained Gate-1 controller/candidate is reference evidence only where the current handoff says reimplement; never import stale eligibility/maturity state by inertia.

## Goal

Add a typed retrieval query-modality envelope that supports current text queries and future image/video-reference seams without claiming or executing unsupported modality/model/provider capability.

## Required deliverables

- Create src/vip_fvs/query_modality.py with closed frozen QueryEnvelope/ReferenceQuery types and modality enum TEXT, IMAGE_REFERENCE, VIDEO_REFERENCE.
- TEXT carries normalized non-empty query text. IMAGE_REFERENCE and VIDEO_REFERENCE carry opaque reference IDs plus provenance/source-revision references and optional typed coarse interval metadata; they do not embed media bytes in the envelope.
- Add capability/availability fields that distinguish DECLARED seam from EXECUTABLE support. Current product execution supports TEXT only unless the launch-time C05/B04 capability contract explicitly proves another local implementation.
- Update retrieval_adapter/CLI parsing to accept a QueryEnvelope. Existing text-query behavior remains compatible; unsupported reference modalities refuse before model/provider/index mutation instead of falling back to text or another modality.
- No automatic query decomposition/fusion/routing/LLM use. No assumption that equal vector dimensions imply cross-modality compatibility.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-C05

Reconcile every predecessor head at launch. If its actual interface materially contradicts this Frozen Core, mark `DIRTY_BY_CONTRACT_DELTA` rather than adding hidden shims.

## Consumed contract fingerprints

- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- vip_fvs_retrieval_adapter: `473948ce43ecc41f1b5e68a0208f58b217457fd0`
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
- src/vip_fvs/retrieval_adapter.py
- src/vip_fvs/cli.py
- src/vip_fvs/multi_source_retrieval.py (H3-C05 dependency output at launch)
- docs/research/pre-astra/04-multimodal-retrieval.md

## Exclusive write domain

- src/vip_fvs/retrieval_adapter.py
- src/vip_fvs/query_modality.py
- src/vip_fvs/cli.py
- tests/vip_fvs/unit/test_query_modality.py
- .orchestration/remaining-work/runs/H3-D02/

Persist detailed worker findings under `.orchestration/remaining-work/runs/H3-D02/`; return compact summaries to root.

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

- At launch reconcile exact H3-C05 output and current retrieval adapter/CLI heads; material interface drift marks DIRTY_BY_CONTRACT_DELTA.
- Dispatch lanes for typed envelope/schema semantics, backward-compatible text adapter, CLI parsing, and unsupported-modality fail-closed tests.
- One critic lane checks semantic/reference timing fields cannot be interpreted as source-native exact edit boundaries and that reference IDs are provenance locators, not source identity.
- Do not implement image/video encoders, provider clients, fusion, uploads, media decode, or query-aware routing.

## Task-specific frozen contract

- This H3 creates extension seams, not image/video retrieval capability.
- Current executable modality is TEXT unless an exact launch-time local contract proves otherwise.
- No silent fallback across modalities.
- Reference-query timing is candidate/reference provenance only; exact temporal refinement remains downstream.
- No provider/model expansion.

## Focused TDD / verification hooks

- RED: text QueryEnvelope round-trip and existing text retrieval compatibility.
- RED: image/video reference envelopes require explicit reference/provenance fields and reject embedded bytes/path-as-identity shortcuts.
- RED: unsupported IMAGE_REFERENCE/VIDEO_REFERENCE execution refuses before embed/query/provider/network/index mutation.
- RED: modality support is capability-declared, never inferred from provider family/model name/vector dimension.
- RED: coarse reference intervals remain non-binding and cannot claim MEASURED/source_pts edit authority.
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_query_modality.py
- Run current retrieval-adapter/CLI regressions against text mode.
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-D02/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Success messages are not evidence without exact Git/candidate/test bindings.
