# H3-E02 Final E01 Timebase Contract Reconciliation Plan

> **For agentic workers:** Use the repository's `dispatching-parallel-agents` workflow for independent read-only shards and TDD for behavior changes. Each milestone A–F below requires separate authorization. Do not treat this plan as execution permission.

**Goal:** Define a separately authorized sequence that reconciles H3-E02's ReviewBundle contract to final E01 byte-backed timebase authority and reaches exact E02 verification plus E03 handoff.

**Architecture:** Keep generic rational shape validation broad and add a refinement-specific canonical representation rule. Validate the stored denominator against the exact byte-measured E01 refinement at the producer seam, retain historical v1 readback without granting it new binding authority, and version newly written bundles. Reconcile the frozen-core contract and controller overlay before product changes.

**Tech Stack:** Python, pytest, JSON Schema, Git object fingerprints, repository Remaining Work controller/Atlas tooling.

**Spec:** `docs/superpowers/specs/2026-10-04-h3-e02-final-e01-timebase-contract-reconciliation-design.md`

## Global Constraints

- E01 binding timebase must be `num == 1` and `den ==` byte-measured `media_timescale`.
- E02 validates and preserves E01 producer evidence; it never rationally normalizes or rewrites it.
- Preserve `source.timebase == refinement.timebase` for exact E01-bound ReviewBundles.
- Keep generic `_timebase()` as positive-integer shape validation; implement the canonical rule in refinement-context validation.
- Preserve immutable ReviewBundle v1 readback without v1 re-save/republish. A canonical v1 bundle may be consumed by a new decision/plan only after exact current E01 evidence revalidation; noncanonical v1 data is historical-display-only.
- E02 is a consumer and successor producer of `vip_fvs_review_bundle`; record both fingerprints and the self-transition.
- Explicitly consume `gate3_refinement @ 78d6c3b26ee877e11cfadc94a4ba0643a4ad8044` in the successor Frozen Core and retain the hard dependency on exact E01 candidate head.
- No automatic source mutation, rational normalization, external provider activity, model downloads, cloud egress, or Gate promotion.
- Do not change canonical `main`; push only the authorized milestone execution branch, non-force, after required checks.
- Product implementation, Frozen Core creation, Atlas/controller reconciliation, overlay generation, candidate verification, and E03 adoption are all outside this design-only task and require separate authorization.

## Review Focus

- A positive but noncanonical `2/50` refinement must not be stored as `1/25`; reject it for new binding authority and preserve exact stored producer evidence.
- A `num == 1` denominator that differs from byte-measured `media_timescale` must fail at the E01-bound producer seam, even when source and refinement fields agree.
- A non-E01 rational helper context must retain its existing broad positive-integer acceptance; test that `_timebase()` itself was not globally narrowed.
- A historical sealed v1 bundle must remain readable as historical evidence while failing new-decision/new-plan binding checks if current E01 validation rejects it.
- Changes to source/refinement timebase values must continue changing the dependency digest, and valid canonical records must retain stable digests across create, save, load, and replay.

---

## Milestone A — Successor contract and Frozen Core preparation

**Requires:** separate authorization for successor contract/core preparation. No product implementation.

**Files:**
- Modify in this future milestone: `.orchestration/remaining-work/prompts/H3-E02/core.md`
- Modify in this future milestone: `.orchestration/remaining-work/prompts/H3-E02/core.json`
- Create in this future milestone: `.orchestration/remaining-work/prompts/H3-E02/<successor-collision-check>.json`
- Create in this future milestone: `.orchestration/remaining-work/runs/H3-E02/reconciliation/<successor-preparation-receipt>.json`

- [ ] Re-fetch and verify the exact final E01 commit/tree and `src/gate3/refinement.py` blob; record the E02 base/head and existing frozen-core hashes.
- [ ] Search all reachable refs and prompt history for the candidate core label. Use `h3-e02-core-v1.0.1` only if the collision check is clear; otherwise record a non-colliding successor version before writing.
- [ ] Update the core in one scoped delta: add the four exact contract requirements from the design, add `gate3_refinement` at the exact supplied fingerprint to `consumed_contracts`, record that E02 produces a successor `vip_fvs_review_bundle` fingerprint, and preserve all unrelated v1.0.0 fields.
- [ ] Update the machine-readable core metadata in lockstep, compute the new SHA-256, and verify all unchanged fields against v1.0.0.
- [ ] Record the old consumed fingerprint, expected produced contract ID, exact E01 binding, version collision result, and no-implementation boundary. Do not update the Atlas or overlay in A.
- [ ] Run the deterministic Frozen Core/metadata hash verifier and JSON parse/schema checks; expected result: core bytes match declared SHA-256 and metadata JSON parses.

## Milestone B — Controller/Atlas reconciliation and fresh overlay

**Requires:** separate authorization for controller/Atlas reconciliation and overlay generation; milestone A must be accepted.

**Files:**
- Modify in this future milestone: `.orchestration/remaining-work/atlas/contract-registry.json`
- Modify in this future milestone: `.orchestration/remaining-work/atlas/atlas.json`
- Modify in this future milestone: `.orchestration/remaining-work/prompts/index.json`
- Modify in this future milestone: `.orchestration/remaining-work/controller-state.json`
- Create in this future milestone: `.orchestration/remaining-work/prompts/H3-E02/overlay-after-final-e01-timebase-001.json`
- Create in this future milestone: `.orchestration/remaining-work/runs/H3-E02/reconciliation/controller-reconciliation.json`

- [ ] Reconcile only the E01→E02 `gate3_refinement` delta and E02 `vip_fvs_review_bundle` self-transition. Keep unrelated Atlas nodes and contract entries byte-identical.
- [ ] Record E02 old consumed fingerprint and new produced fingerprint as separate facts; do not predict the product source blob hash.
- [ ] Keep `H3-E02-BOOTSTRAP-001` open until the new overlay validates and records the exact base SHA, exact E01 dependency head, successor core/hash, branch/worktree, open Problems, resource leases, model identity, and reconciliation head.
- [ ] Leave E03 dirty and unlaunched; record its old ReviewBundle consumer fingerprint, hard dependency on E02, and required later reconciliation.
- [ ] Run controller/Atlas consistency verifiers, prompt/core fingerprint verifier, launch-overlay validator, and `git diff --check`; expected result: overlay READY for E02 only, E03 DIRTY, no registry/Atlas inconsistency.

## Milestone C — TDD product repair in ReviewBundle

**Requires:** separate authorization for product implementation; milestone B fresh overlay must be READY. Use a single exclusive writer for `review_bundle.py` and one for the producer seam only if the exact write ownership is recorded.

**Files:**
- Modify: `src/vip_fvs/review_bundle.py`
- Modify: `src/vip_fvs/real_source_service.py`
- Modify: `src/vip_fvs/human_decision.py` to require current exact E01 validation before accepting historical v1 evidence for a new decision
- Modify: `schemas/vip_fvs/review_bundle.json`
- Test: `tests/vip_fvs/unit/test_review_bundle.py`
- Test: `tests/vip_fvs/integration/test_review_bundle_persistence.py`
- Test: producer/refinement adapter tests that exercise `prepare_real_source`
- Test: `tests/vip_fvs/unit/test_human_decision.py` and `tests/vip_fvs/unit/test_real_plan.py` where authority-boundary behavior changes

**Interfaces:** `ReviewBundle.create(payload, *, run_id, bundle_id, created_at)` creates a v2 record only. `_timebase(value, name)` continues validating exact integer numerator/denominator keys and positive values. The v2 refinement-context validator requires numerator 1 in both source/refinement contexts and exact timebase equality; v1 `from_record()` uses the unchanged v1 validator and digest rules. `to_record()` preserves record version. `save_review_bundle()` writes v2 objects only. At preparation, call `gate3.refinement.is_binding_eligible(authoritative_record)` with its named-byte or resolved measurement-artifact authority; require the evidence digest and source scope to match, then confirm the record's `time_base.den` equals its `media_timescale` binding evidence. Probe agreement and an adapter boolean alone do not establish byte-measured denominator authority. No code path normalizes a rational.

- [ ] Add failing tests for new E01-bound bundle rejection when numerator is 2, and for source/refinement timebase mismatch.
- [ ] Add a passing control test proving generic `_timebase()` still accepts a positive integer rational such as `2/50` in its own shape-only context.
- [ ] Add a failing producer-seam test where an adapter returns `binding_eligible=True` for a self-consistent `1/50` record but exact named-byte E01 revalidation measures media timescale 25; require named refusal before bundle publication.
- [ ] Add a positive producer test for `{num: 1, den: 25}` whose den matches measured media timescale; assert byte-identical values in both bundle contexts and evidence artifact.
- [ ] Add dependency-digest tests showing each stored timebase change changes the dependency digest; add tests proving no rational normalization occurs.
- [ ] Introduce a distinct v2 schema `$id` and envelope version for newly created canonical records. Add per-version tests: v1 `from_record()` keeps the unchanged v1 structural and digest checks; v2 `from_record()` enforces contextual canonical timebases; `to_record()` preserves each version; `save_review_bundle()` refuses v1 republishing and writes v2 only.
- [ ] Add tests that an old sealed v1 `2/50` record still parses for read/display but cannot enter new human-decision or E03 plan authority when current E01 binding rejects it. Add a canonical v1 fixture that passes current E01 revalidation and can still be consumed without mutating or republishing the sealed bundle.
- [ ] Run each focused test RED before implementation, implement the smallest change, then rerun to GREEN. Do not record chronological RED if environment/import setup failed before behavior executed.
- [ ] Run review-bundle persistence tests and schema/runtime parity checks; verify valid canonical create/save/load preserves exact record and dependency digests.

## Milestone D — Full E02 BUILD

**Requires:** separate authorization for full E02 BUILD after C is green.

**Files:** E02 core exclusive write domain only: `src/vip_fvs/review_bundle.py`, `src/vip_fvs/real_source_service.py`, `src/vip_fvs/human_decision.py`, `src/gate3/editorial.py`, `schemas/vip_fvs/review_bundle.json`, the named E02 tests, and `.orchestration/remaining-work/runs/H3-E02/`. Do not modify E03 or Atlas in BUILD.

- [ ] Dispatch independently READY E02 H4 tasks concurrently with exclusive writers, exact base SHA, model `gpt-6-luna` / medium, read/write scopes, and lane IDs. Keep the root as sole integrator.
- [ ] Preserve existing H3-E02 behaviors from v1.0.0: sealed bundle dependency digest, human-only real decisions, ACCEPT/REJECT/MODIFY distinctions, deterministic append-only resume lineage, and exact plan-revision binding.
- [ ] Add explicit legacy-v1 readback behavior: `from_record()` and `to_record()` preserve the sealed v1 record, but saving/republishing v1 is refused. A canonical v1 bundle may still feed a new decision after exact E01 revalidation; noncanonical v1 remains historical-display-only.
- [ ] Build full E02 across its frozen deliverables, including required refusal and lineage fixtures, without widening provider/archive/Gate authority.
- [ ] Run the full E02 focused suite listed by the accepted successor core and `git diff --check`; expected result: complete BUILD evidence and a recorded candidate SHA/tree, with feature review queued asynchronously on VERIFY.

## Milestone E — Exact candidate VERIFY

**Requires:** separate authorization for exact-candidate verification after D produces a candidate.

**Files:**
- Read-only review of the exact candidate source/tests/schema and contract changes.
- Create: `.orchestration/remaining-work/runs/H3-E02/verification/<candidate-sha>-timebase-contract-review.json`

- [ ] Bind verification to the exact candidate commit and tree, exact E01 commit and refinement blob, and successor Frozen Core digest.
- [ ] Independently challenge generic helper breadth, numerator/denominator authority, no-normalization guarantee, dependency digest stability, v1 readback, producer self-transition, and all ReviewBundle consumers.
- [ ] Run the complete exact-candidate E02 test suite and deterministic schema/core/registry checks; do not substitute a sibling or later tree.
- [ ] Record findings and disposition. A failed candidate remains unadopted and triggers bounded repair under its own authorization; do not run a review-remediation loop for unrelated work.

## Milestone F — Controller adoption and E03 reconciliation

**Requires:** separate authorization for controller adoption and E03 reconciliation after E02 exact candidate VERIFY is accepted.

**Files:**
- Modify: `.orchestration/remaining-work/atlas/contract-registry.json`
- Modify: `.orchestration/remaining-work/atlas/atlas.json`
- Modify: `.orchestration/remaining-work/prompts/H3-E03/core.md` or E03 successor only if its consumer contract changes
- Modify: `.orchestration/remaining-work/prompts/H3-E03/core.json` only in lockstep if versioned
- Create: E02 adoption and E03 reconciliation/overlay evidence under their run paths

- [ ] Adopt the verified E02 candidate and exact produced `vip_fvs_review_bundle` fingerprint in controller state; close `H3-E02-BOOTSTRAP-001` only after the fresh overlay and full reconciliation invariants pass.
- [ ] Reconcile E03 from the old ReviewBundle fingerprint to the E02 successor and preserve its hard E02 dependency. Test that sealed v1 ReviewBundles/plans remain readable and immutable, existing single-selection `build_real_edit_plan` behavior remains compatible for canonical v1 bundles that pass current E01 validation, v2 bundles work on the same path, and noncanonical v1 records remain historical-display-only when E01 binding rejects them.
- [ ] If any pre-existing sealed-v1 readback behavior must be broken, stop E03 adoption and request a separate, explicitly versioned migration authorization; do not fold that break into ordinary reconciliation.
- [ ] Keep E03 dirty until its own exact contract/core/overlay reconciliation completes; do not dispatch E03 from E02 adoption alone.
- [ ] Run controller/Atlas consistency, contract fingerprint, E03 overlay readiness, and full E02 verification checks; record E02 adoption and E03 disposition separately.

## Cross-milestone acceptance conditions

- No new E02 bundle with a noncanonical stored numerator is accepted as current E01-bound evidence.
- The stored denominator equals the media timescale measured from the exact named bytes; the producer owns this evidence and E02 never normalizes it.
- `source.timebase` and `refinement.timebase` remain exactly equal, and both remain covered by `dependency_digest`.
- Generic timebase shape validation remains capable of representing equivalent positive integer rationals where its context permits them.
- v1 bundles remain immutable and are never re-saved or republished. Canonical v1 inputs may retain current decision/plan behavior only after exact E01 evidence revalidation; noncanonical v1 inputs remain historical-display-only.
- E02 publishes a new contract fingerprint under the existing `vip_fvs_review_bundle` ID and records the self-transition; E03 consumes the successor before becoming READY.
- Each milestone A–F has its own explicit authorization, exact base/head, branch, checks, and durable receipt. This plan itself is not execution authority.
