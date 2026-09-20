# Functional Vertical Slice Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build one local/synthetic command that carries a named video from Gate-0 inventory through deterministic semantic retrieval, source-native PTS refinement, explicit editorial review, synthetic rendering, QC, and a digest-bound receipt.

**Architecture:** Add a thin `vip_fvs` coordinator and five bounded implementation units. Reuse Gate-0 directly, import the persistent-index engine from its pinned experimental ref, and bring in the complete Gate-3 dependency closure from the accepted functional ref; adapters preserve each boundary instead of copying or unifying contracts. `run_vertical_slice(...)` and `PYTHONPATH=src python -m vip_fvs.cli run ...` share the same synchronous, fail-closed orchestration.

**Tech Stack:** Python 3, `argparse`, `pytest`, NumPy, SQLite-backed persistent local index, existing Gate-0 contracts, existing Gate-3 timing/render/QC/receipt modules, and deterministic synthetic fixture generation. No network, model download, provider, protected media, or production export.

**Spec:** `docs/superpowers/specs/2026-09-20-functional-vertical-slice-integration-design.md` at `fa4faddbbc1e579fba516259ac5c61709046b331`; immutable component refs are Gate-0 `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`, persistent index `93f5d362091555937bf00ed221bb8dc24d656573`, and accepted Gate-3 functional code `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` as identified by handoff `d02186627ddb48113b79ddd97022dfc5062200bf`.

## Global Constraints

- Keep the workflow local-only and synchronous; fake embeddings are test orchestration and remain `NOT_OBSERVED` model evidence.
- Preserve source bytes, observed SHA-256, logical revision mapping, policy/custody evidence, run/attempt identity, generation/model-space identity, and artifact digests.
- Treat a `SearchHit` as a non-binding locator; only measured integer source PTS with its source time base can authorize refinement.
- Keep Gate-0 and Gate-3 rational/time-base classes distinct and convert only at adapter boundaries; never use seconds × nominal FPS.
- Synthetic plans may be structurally valid but must remain `export_eligible=false`; receipts fail closed on verifier/QC disagreement.
- Gate 1, Gate 2, certification/recertification, providers, real archive/protected media, model acquisition, scheduler, and product export are deferred.

## Review Focus

- Stale or replaced source path after indexing: Task 3 rehashes the path and rejects a digest mismatch before refinement.
- Digest-identical bytes with ambiguous logical revision: Task 1 retains the explicit `RevisionRef` plus separate digest/revision mapping in the manifest.
- VFR/nonuniform PTS: Task 3 tests exact PTS membership and demonstrates that nominal-FPS arithmetic selects the wrong endpoint.
- Synthetic editorial authority leaking into export eligibility: Task 4 tests `SYNTHETIC_HUMAN` and `SYNTHETIC_FIXTURE` remain non-exportable.
- Receipt success despite disagreement: Task 5 tests verifier `AGREE`, technical QC `PASS`, digest equality, and fail-closed receipt derivation as a single gate.

## File Map

- Create `src/vip_fvs/__init__.py`, `source_adapter.py`, `retrieval_adapter.py`, `refinement_adapter.py`, `editorial_plan.py`, `coordinator.py`, and `cli.py`; these are the five units plus the shared coordinator/CLI.
- Import the complete pinned `experiments/persistent_local_index/` tree and complete accepted `src/gate3/` dependency closure during implementation; do not cherry-pick isolated Gate-3 files.
- Create `tests/vip_fvs/unit/test_source_adapter.py`, `test_retrieval_adapter.py`, `test_refinement_adapter.py`, `test_editorial_plan.py`, and `test_coordinator.py`.
- Create `tests/vip_fvs/integration/test_vertical_slice.py` and tiny recipe metadata `tests/vip_fvs/fixtures/README.md`, `cfr_4s_shape.json`, and `vfr_nonuniform.json`; materialize media and index databases only under `tmp_path`.

## Task 1: Local source and Gate-0 inventory runner

**Files:** Create `src/vip_fvs/source_adapter.py`, `tests/vip_fvs/unit/test_source_adapter.py`; modify only the integration dependency import surface needed to expose Gate-0 modules.

**Interfaces:** Consume `gate0.inventory.RevisionRef`, `SourceOccurrence`, `ProbeEvidence`, `build_inventory`; `gate0.identity.digest_bytes`; `gate0.contracts.types.ArtifactEnvelope`; and `gate0.policy.PolicyDecision`. Produce `SourceBinding(revision_ref, source_path, source_sha256, inventory, policy_decision_ref, custody_state)` plus `inventory_source(path, run_dir, policy) -> SourceBinding`.

- [ ] **Step 1: Write the failing tests.** Create a small synthetic byte source and assert `inventory_source` returns a byte digest equal to `hashlib.sha256`, retains the original path and a non-empty `RevisionRef`, preserves policy/custody/inventory envelope fields, and leaves bytes unchanged. Add a second test proving the digest is stored separately from the logical revision identifier.
- [ ] **Step 2: Run the focused test.** Run `PYTHONPATH=src pytest tests/vip_fvs/unit/test_source_adapter.py -q`; Expected: exit 1 because `vip_fvs.source_adapter` is absent.
- [ ] **Step 3: Implement the minimal adapter.** Call Gate-0 `build_inventory` for the supplied local/synthetic occurrence, use `digest_bytes` for observed bytes, serialize the inventory envelope into the run directory, and never mutate the source. Keep `RevisionRef` as a source handle rather than adding digest fields to it.
- [ ] **Step 4: Run GREEN and regression tests.** Run the focused test, then `PYTHONPATH=src pytest tests/gate0/unit/test_identity.py tests/gate0/integration/test_inventory_policy.py -q`; Expected: exit 0; selected tests PASS.
- [ ] **Step 5: Commit.** `git add src/vip_fvs/source_adapter.py tests/vip_fvs/unit/test_source_adapter.py && git commit -m "feat: add vertical slice source inventory adapter"`.

## Task 2: Persistent-index retrieval adapter

**Files:** Create `src/vip_fvs/retrieval_adapter.py`, `tests/vip_fvs/unit/test_retrieval_adapter.py`; import the pinned `experiments/persistent_local_index/` package and its tests/fixtures only as implementation dependencies.

**Interfaces:** Consume Task 1 `SourceBinding`; `model_space.build_generation_spec`, `semantic_space_id`, `generation_id_for`; `storage.open_or_create_generation`; `indexer.index_inputs`; and `search.query_generation` returning `SearchHit`. Produce `RetrievalResult(generation_id, space_id, hits, invocation_ref, fake_embedder_used)` while preserving every raw hit field.

- [ ] **Step 1: Write the failing tests.** Use a temporary recipe-generated source and deterministic fake image/text embedders. Assert two identical queries return identical rank/tie order; each hit retains source path/SHA, integer `pts`, integer time-base numerator/denominator, row ID, score, rank, and generation/space identity; assert no network or model path is consulted.
- [ ] **Step 2: Run the focused test.** Run `PYTHONPATH=src:. pytest tests/vip_fvs/unit/test_retrieval_adapter.py -q`; Expected: exit 1 because the adapter is absent.
- [ ] **Step 3: Implement the adapter.** Validate/open the generation before embedding, call `index_inputs` once, then read-only `query_generation`. Preserve engine ordering: descending score, UTF-8 source SHA, exact `Fraction(pts*timebase_num, timebase_den)`, row ID. Persist raw hits and fake-embedder status as invocation provenance, never as measured evidence.
- [ ] **Step 4: Run GREEN and regression tests.** Run the focused test, then `PYTHONPATH=src:. pytest experiments/persistent_local_index/tests/test_model_space.py experiments/persistent_local_index/tests/test_search.py experiments/persistent_local_index/tests/test_search_materialization.py -q`; Expected: exit 0; selected tests PASS.
- [ ] **Step 5: Commit.** `git add src/vip_fvs/retrieval_adapter.py tests/vip_fvs/unit/test_retrieval_adapter.py` and commit `feat: adapt persistent semantic retrieval for fvs`.

## Task 3: Candidate ingress and measured source-PTS refinement

**Files:** Create `src/vip_fvs/refinement_adapter.py`, `tests/vip_fvs/unit/test_refinement_adapter.py`; add the complete accepted Gate-3 dependency closure under `src/gate3/` and its narrowly required fixture-generation support.

**Interfaces:** Consume Task 2 `RetrievalResult`; `gate3.ingress.validate_candidate`; `gate3.refinement.refine`, `is_binding_eligible`; `gate3.pts.PtsTable`; `gate3.container.parse_iso_bmff_timing`; and Gate-3 `Rational/TimeBase` at the conversion seam. Produce `RefinementResult(candidate, measured_refinement, binding_eligible, source_digest_before, source_digest_after)`.

- [ ] **Step 1: Write failing tests.** Assert an admitted semantic hit has `binding_eligible=False`; mutate or replace the indexed path and assert rehash refusal; pass a VFR table with nonuniform integer PTS and assert exact source-PTS endpoints are accepted while a seconds/FPS-derived endpoint is rejected. Assert the refinement carries `MEASURED`, source SHA, stream identity, integer PTS, and time base.
- [ ] **Step 2: Run the focused test.** Run `PYTHONPATH=src:. pytest tests/vip_fvs/unit/test_refinement_adapter.py -q`; Expected: exit 1 because the adapter is absent.
- [ ] **Step 3: Implement the adapter.** Build the constrained A.1 raw record, call `validate_candidate(..., stage_idempotency_key=...)`, rehash the named path, map it to an explicit local revision, parse measured timing, and call `refine` with `time_domain="source_pts"` and `precision="source-pts"`. Return named non-binding refusal records; never sort/convert PTS through nominal FPS.
- [ ] **Step 4: Run GREEN and regression tests.** Run the focused test, then `PYTHONPATH=src:. pytest tests/gate3/test_ingress.py tests/gate3/test_refinement.py tests/gate3/test_temporal_vfr.py tests/gate3/test_fr01_source_authority.py -q`; Expected: exit 0; selected tests PASS.
- [ ] **Step 5: Commit.** `git add src/gate3 src/vip_fvs/refinement_adapter.py tests/vip_fvs/unit/test_refinement_adapter.py && git commit -m "feat: bind fvs candidates only to measured source pts"`.

## Task 4: Explicit editorial decision and versioned edit plan

**Files:** Create `src/vip_fvs/editorial_plan.py`, `tests/vip_fvs/unit/test_editorial_plan.py`; consume the Gate-3 plan/placement/editorial modules brought in by Task 3.

**Interfaces:** Consume `RefinementResult`; `gate3.editorial.EditorialDecision`; `gate3.plan.EditPlanRevision`, `new_revision`; `gate3.placement.TimelinePlacement`, `validate_placement_set`. Produce `EditPlanRevision` with pinned refinement/decision/source/policy/evidence digests.

- [ ] **Step 1: Write failing tests.** Construct a `SYNTHETIC_HUMAN` decision with rationale and assert it is required before planning. Assert the resulting `SYNTHETIC_FIXTURE` plan pins refinement and decision digests, rejects overlapping same-track placements, is structurally valid for non-overlap, and reports `export_eligible=False`.
- [ ] **Step 2: Run the focused test.** Run `PYTHONPATH=src:. pytest tests/vip_fvs/unit/test_editorial_plan.py -q`; Expected: exit 1 because the bridge is absent.
- [ ] **Step 3: Implement the bridge.** Require `principal_kind` `human` or `SYNTHETIC_HUMAN`, `ACCEPT|REJECT|MODIFY`, rationale, and fixture scope for synthetic decisions. Construct complete placement records, create the immutable revision, and pin the refinement `evidence_digest`, source revision, decision record, policy reference, and immutable component refs.
- [ ] **Step 4: Run GREEN and regression tests.** Run the focused test, then `PYTHONPATH=src:. pytest tests/gate3/test_editorial.py tests/gate3/test_plan.py tests/gate3/test_placement.py tests/gate3/test_fr11_plan_chain.py -q`; Expected: exit 0; selected tests PASS.
- [ ] **Step 5: Commit.** `git add src/vip_fvs/editorial_plan.py tests/vip_fvs/unit/test_editorial_plan.py && git commit -m "feat: pin synthetic editorial decisions into edit plans"`.

## Task 5: Render, QC, receipt, coordinator, and CLI

**Files:** Create `src/vip_fvs/coordinator.py`, `src/vip_fvs/cli.py`, `src/vip_fvs/__init__.py`, `tests/vip_fvs/unit/test_coordinator.py`, `tests/vip_fvs/integration/test_vertical_slice.py`, and the three fixture recipe files.

**Interfaces:** Consume Task 4 `EditPlanRevision`; `gate3.render_adapter.SyntheticRenderAdapter`/`verify_rendered_output`; `gate3.verify.run_verification`; `gate3.qc.QCReport`; `gate3.runmanifest.build_run_manifest`/`persist_run_manifest`; and `gate3.receipt.build_receipt`. Produce `run_vertical_slice(source, query, index_root, *, fake_embedder=True, scenario="cfr_4s_shape", run_dir=None) -> dict` and CLI `main(argv)`.

- [ ] **Step 1: Write failing tests.** Unit-test fail-closed behavior when verifier disagrees or QC is not `PASS`, and digest equality before/after. Integration-test `run_vertical_slice(...)` on CFR and VFR recipes, asserting exact render attribution/reverse mapping, verifier `AGREE`, technical QC `PASS`, receipt artifact digests, fresh-process readback, and retained `NOT_OBSERVED` claims. Invoke the CLI subprocess and assert JSON summary fields and exit 0.
- [ ] **Step 2: Run the focused test.** Run `PYTHONPATH=src:. pytest tests/vip_fvs/unit/test_coordinator.py tests/vip_fvs/integration/test_vertical_slice.py -q`; Expected: exit 1 because the coordinator and CLI are absent.
- [ ] **Step 3: Implement the minimal coordinator.** Materialize only synthetic recipes under `tmp_path`, execute Tasks 1–4 in dependency order, render with `SyntheticRenderAdapter`, run independent verification and technical QC, persist manifest/artifacts/receipt, and print a compact JSON summary. Add only a thin `vip-fvs` wrapper if the repository owner requires that spelling; the supported baseline is `python -m vip_fvs.cli`.
- [ ] **Step 4: Run GREEN and the whole slice.** Run `PYTHONPATH=src:. pytest tests/vip_fvs -q`; then run `PYTHONPATH=src:. python -m vip_fvs.cli run --source <fixture> --query "target phrase" --index-root <tmp-index> --fake-embedder --scenario cfr_4s_shape`; Expected: exit 0; selected tests PASS and CLI emits `all_checks_passed`, `export_plan_structurally_valid`, `export_eligible`, artifact paths, and blockers.
- [ ] **Step 5: Commit.** `git add src/vip_fvs tests/vip_fvs && git commit -m "feat: connect functional vertical slice end to end"`.

## Dependency Order and Final Verification

Implement and review Tasks 1 through 5 in order: source identity precedes indexing; retrieval precedes ingress/refinement; measured refinement precedes editorial planning; planning precedes rendering/QC/receipt. Before handoff, run `git diff --check`, `PYTHONPATH=src:. pytest tests/vip_fvs -q`, the relevant Gate-0/persistent-index/Gate-3 regression subsets named above, and the CLI command from Task 5. Confirm no provider/model/network access, no generated media or databases are committed, and that `git status --short` contains only authorized implementation files. Gate 1 and Gate 2 remain explicitly deferred.
