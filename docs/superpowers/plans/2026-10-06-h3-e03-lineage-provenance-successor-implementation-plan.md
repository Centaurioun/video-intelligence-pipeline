# H3-E03 Lineage Provenance Successor Implementation Plan

> **For agentic workers:** This is a product implementation plan, not dispatch authority by itself. Do not dispatch a product writer until both pre-execution gates in this plan have durable passing receipts. After those gates pass, implementation uses one exclusive PEER_THREAD Luna Medium product-writer lane. Do not dispatch implementation subtasks to native subagents.

**Goal:** Add an opt-in `vip_fvs.real_plan.v3` artifact with exact sealed per-placement source-record lineage and fail-closed ordered rebind, preserving v1/v2 compatibility and Gate-3 plan digest semantics.

**Architecture:** Extend `RealPlanArtifacts` with an optional immutable lineage tuple and add an immutable `RealPlanLineage` record. Keep existing v1/v2 builders and readers unchanged; add explicit lineage builders that reuse validated construction, serialize all existing v2 multi-placement fields plus lineage, and bind the complete record with a canonical envelope digest. Rebind validates each exact typed source selection and its placement-position identity without sorting or synthesizing legacy lineage.

**Tech Stack:** Python, frozen dataclasses, existing `ReviewBundle`, `HumanDecisionArtifact`, Gate-3 plan/placement types, canonical JSON/SHA-256 helpers, pytest.

**Spec:** `docs/superpowers/specs/2026-10-06-h3-e03-lineage-provenance-successor-design.md` at accepted design candidate `5d923fa80938becea31a6db3370364f6f3a86b74`, tree `faa1d837b45724c24df89e0620d692df2d0c7bfb`; core JSON blob `62b0a0118172cb26b62091c86888c6b4d4f76451`; core Markdown SHA-256 `3d1844cd843efb11fbc01de9378fa347b7f7b2f942c832fa91e36793307c5515`; overlay blob `943ae7f4be1210570af425472d6c8e3469e8551f`; contract identity blob `277f65fbfe443af6e539609895bbf9bc5e670c8c`. The accepted design receipt is `.orchestration/area-control/E/receipts/H3-E03-lineage-successor-design-acceptance-20261006.json`.

## Authority and Required Pre-Execution Gates

- Product implementation authority comes from the user authorization recorded in `.orchestration/area-control/E/receipts/E03-lineage-successor-owner-authorization-20261006.json`, authorization `AUTHORIZE_VERSIONED_E03_SUCCESSOR`. That receipt authorizes a versioned E03 successor subject to its listed scope and constraints, including independent review and exact verification before product execution and again after implementation.
- The frozen overlay `.orchestration/area-control/E/proposals/H3-E03-LINEAGE-PROVENANCE-SUCCESSOR/overlay-v1.0.0.json` is design-only. Its `implementation_authorized`, `implementation_plan_authorized`, and `dispatch_writer_authorized` values are all `false`. It is not implementation authority and does not authorize writer dispatch. The owner authorization above is the authority for the bounded successor work; this plan does not expand it.
- Before dispatching the product writer, obtain (1) an independent plan/contract review receipt concluding `APPROVE`, and (2) a separate exact plan verification receipt concluding `VERIFIED_PASS`. Both receipts must bind to the exact repaired plan content and repository state: record the plan's Git blob SHA, repaired-plan commit SHA and tree SHA, and accepted core/overlay/contract-identity pins listed below. The verifier must check the owner authorization, the overlay's design-only status, all scope and compatibility constraints, product launch base, and required pre/post gates. A receipt for an earlier plan revision or different pins does not pass this gate.
- Product writer dispatch is permitted only after both pre-execution receipts are durable and their exact plan commit/tree and pin bindings match. If either gate does not pass, do not dispatch; return the plan for repair or preserve the blocker.

## Global Constraints

- Product task: `H3-E03-LINEAGE-PROVENANCE-SUCCESSOR`; frozen core `h3-e03-lineage-provenance-successor-core-v1.0.0`; frozen overlay `h3-e03-lineage-provenance-successor-overlay-v1.0.0`.
- Launch only from `execution/h3-e03-integrated-20261006-g01` at SHA `9258dfcbb033e63d5658da49532879a28f3bec91`, tree `346564f5bdf145d5d40fa3ef1c51e2bed2140761`, with `src/vip_fvs/real_plan.py` blob `dbeb2e9b0d86065dd4d30f3fee150d016d0d4dc3`. A descendant is admissible only after recording its exact commit, tree, and preserved source blob. The design-package base is not the product launch base.
- Product writes are restricted to `src/vip_fvs/real_plan.py`, `tests/vip_fvs/unit/test_real_plan.py`, and `.orchestration/remaining-work/runs/H3-E03-LINEAGE-PROVENANCE-SUCCESSOR/`; the unique immutable terminal receipt is owned by the task controller.
- V3 is `vip_fvs.real_plan.v3`; the outer record is exactly the v2 multi-placement shape plus `lineage`. Each closed lineage entry contains `placement_id`, `order_index`, `refinement_id`, `decision_id`, `review_bundle_record_digest`, `review_bundle_dependency_digest`, and `human_decision_record_digest`.
- The v3 `record_digest` is SHA-256 of canonical UTF-8 JSON using sorted object keys, compact separators, `allow_nan=false`, omitting only `record_digest`. Its coverage includes the ordered lineage array. `plan_digest`, placement digests, and mapping digests keep their existing definitions; Gate-3 `EditPlanRevision`/`plan_digest` semantics do not change.
- Derive lineage only from each validated typed `RealPlanSelection.bundle` and `.decision` after `_validate_pins` succeeds. Never accept caller-supplied lineage/digests or infer lineage from projections.
- Preserve exact v1/v2 field sets, builders, readers, and digest preimages. Legacy lineage remains unavailable; v1/v2 rebind refuses; no silent v1/v2 upgrade.
- Require nonempty equal cardinality for placements, mappings, projected decisions, and v3 lineage; position `i` is authoritative, `order_index == i`, and placement order index equals `i`. `None` selection order means its sequence position; an explicit nonsequential value fails before construction/rebind. Never sort or repair input order.
- Enforce unique placement/refinement/decision IDs; exact links among lineage, placement, mapping, projected decision and plan; lowercase 64-character SHA-256 values; reject unknown keys/versions, malformed values, cross-link mismatch, reordered/duplicated/omitted/extra lineage, and record-digest mismatch before constructing a trusted artifact.
- Rebind accepts only verified v3 artifacts and ordered list/tuple selections of equal cardinality. Re-run `_validate_pins`, compare all exact IDs/order and both ReviewBundle digests plus HumanDecision record digest, and return the validated input order only after all checks pass; otherwise raise stable `ValueError` and return nothing.
- Do not change ReviewBundle/HumanDecision formats, schemas/registry/shared canonical contracts, Atlas/controller authority, Gate-3 plan code, or E04 implementation. No protected/archive media, provider/cloud, model changes/downloads, preview/render, export, Gate promotion, or canonical-main integration.
- Execution requires a single exclusive top-level PEER_THREAD Luna Medium writer from the exact accepted E03 product base. No native subagents may perform substantial product work. Writer uses TDD, makes reviewable commits/checkpoints, and non-force pushes after required repository verifier and secret audit.
- After writer completion, require a fresh independent Luna Medium code/contract review with `APPROVE`, then a separate exact verification lane with `VERIFIED_PASS`, both tied to the exact candidate commit/tree and receipt. E03 successor acceptance waits for both durable gates; no chat response substitutes for receipts.
- This planning task performs no implementation and runs no product tests.

## Review Focus

- Input selection order differs from caller intent: test that explicit nonsequential `order_index` is rejected before plan/artifact construction and before rebind, while `None` maps to the given array position.
- Equal projected identities conceal alternate sealed inputs: test that changed ReviewBundle record digest, dependency digest, or HumanDecision record digest prevents rebind even when projections match.
- V3 cardinality or cross-links are corrupted: test omitted, extra, duplicated, reordered entries and every identity/order/digest mutation; all fail readback/rebind.
- Legacy artifact appears rebindable from its projections: test v1/v2 readability with empty/unavailable lineage and explicit rebind refusal, without synthesizing entries.
- Lineage accidentally alters plan identity or legacy digest preimages: assert unchanged Gate-3 plan digest and v1/v2 exact fixture compatibility.

## Files and ownership

- `src/vip_fvs/real_plan.py`: sole production implementation. Preserve old APIs and add `RealPlanLineage`, the final optional `RealPlanArtifacts.lineage` field, `build_real_edit_plan_with_lineage(bundle: ReviewBundle, decision: HumanDecisionArtifact, *, plan_id: str, plan_revision: int, pinned_evidence_digests: Mapping[str, str] | None = None, policy_decision_ref: str | None = None, prior_revision: EditPlanRevision | None = None) -> RealPlanArtifacts`, `build_real_edit_plan_from_selections_with_lineage(selections: list[RealPlanSelection] | tuple[RealPlanSelection, ...], *, plan_id: str, plan_revision: int, prior_revision: EditPlanRevision | None = None) -> RealPlanArtifacts`, and `rebind_real_plan_selections(artifacts: RealPlanArtifacts, selections: list[RealPlanSelection] | tuple[RealPlanSelection, ...]) -> tuple[RealPlanSelection, ...]`. `save_real_plan(artifacts: RealPlanArtifacts, path: str | os.PathLike[str]) -> Path` emits v3 only for complete valid lineage; `load_real_plan(path: str | os.PathLike[str]) -> RealPlanArtifacts` dispatches exact schema version and keeps legacy branches unchanged.
- `tests/vip_fvs/unit/test_real_plan.py`: exclusive owner of new regression tests and fixtures for construction, serialization/readback, mutations, exact rebind, compatibility, and unchanged Gate-3 digests.
- `.orchestration/remaining-work/runs/H3-E03-LINEAGE-PROVENANCE-SUCCESSOR/`: product writer's durable run/verification handoff only, within the exact product write allowlist.
- Independent review and verification lanes write their respective unique receipt paths assigned by the controller, never these product files. No second product writer or overlapping implementation ownership.

## Implementation Tasks

### Task 1: Freeze selection order before any construction

**Files:** Modify and test only the two product paths above.

**Interfaces:** Consume `RealPlanSelection` and the existing multi-selection builder. Preserve all existing builder outputs.

- [ ] **Step 1: Add failing order tests.** Cover list and tuple inputs with `order_index=None` resolving to positions `0, 1`; explicit matching indices succeeding; an explicit `order_index=1` at position `0` rejected before any plan/artifact is returned; rebind has the same rejection rule.
- [ ] **Step 2: Run the targeted tests and confirm red.** Run: `PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan.py -k 'order_index or ordered'`. Expected: new assertions fail against the current builder behavior.
- [ ] **Step 3: Add minimal position validation in `build_real_edit_plan_from_selections` and a shared order validator callable by the future rebind path.** Do not sort or normalize. Keep the existing `RealPlanSelection.order_index` type and validation.
- [ ] **Step 4: Run the targeted tests, then the complete real-plan module.** Run the focused command above, then `PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan.py`. Expected: both pass.
- [ ] **Step 5: Commit this coherent TDD slice.** `git add src/vip_fvs/real_plan.py tests/vip_fvs/unit/test_real_plan.py && git commit -m "fix: reject nonsequential real plan order"`.

### Task 2: Add immutable lineage types and explicit validated builders

**Files:** `src/vip_fvs/real_plan.py`, `tests/vip_fvs/unit/test_real_plan.py`.

**Interfaces:** Add frozen `RealPlanLineage(placement_id: str, order_index: int, refinement_id: str, decision_id: str, review_bundle_record_digest: str, review_bundle_dependency_digest: str, human_decision_record_digest: str)`. Add `lineage: tuple[RealPlanLineage, ...] = ()` at the end of `RealPlanArtifacts`, preserving positional compatibility. Implement both explicit builder signatures listed in Files and derive entries after `_validate_pins` from their typed selections. Single-selection lineage builder produces a one-element tuple; multi builder preserves exact sequence order. Existing builder names and outputs remain v1/v2.

- [ ] **Step 1: Write failing tests** for frozen/type validation and one/multi lineage construction, including all exact IDs/digests sourced from typed bundle/decision objects and no mutation of legacy builder outputs.
- [ ] **Step 2: Run red:** `PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan.py -k 'lineage_type or builds_lineage'`. Expected: new symbols/tests fail.
- [ ] **Step 3: Implement the immutable type and opt-in builders.** Share existing validated construction internals to avoid duplicate authority rules; do not broaden old builder behavior except Task 1's order rejection.
- [ ] **Step 4: Run focused then full real-plan tests.** Run the `-k 'lineage_type or builds_lineage'` command above, then `PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan.py`. Expected: pass.
- [ ] **Step 5: Commit:** `git add src/vip_fvs/real_plan.py tests/vip_fvs/unit/test_real_plan.py && git commit -m "feat: build typed real plan lineage"`.

### Task 3: Seal and read back the v3 envelope

**Files:** `src/vip_fvs/real_plan.py`, `tests/vip_fvs/unit/test_real_plan.py`.

**Interfaces:** Extend `save_real_plan` and `load_real_plan` as specified. V3 top-level keys are the v2 multi-placement keys plus `lineage`; v1 and v2 retain exact existing keys and canonical digest preimages.

- [ ] **Step 1: Add failing round-trip and boundary tests.** Assert one/multi v3 schema version, exact lineage array shape/order, save/load equality, canonical record digest covering every lineage field, and unchanged `plan_digest`, placement digests, mapping digests. Assert legacy artifacts still save v1/v2.
- [ ] **Step 2: Confirm red:** `PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan.py -k 'v3_round_trip or digest_covers_lineage or legacy_save'`.
- [ ] **Step 3: Implement v3 save/read dispatch.** Validate exact closed entry keys, lowercase digest format, cardinality, uniqueness and same-position identity/order/mapping/decision/plan links; recompute outer record digest before trusted object construction. Preserve the old v1/v2 read and digest paths.
- [ ] **Step 4: Run focused and module tests.** Run the `-k` command above and `PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan.py`. Expected: pass.
- [ ] **Step 5: Commit:** `git add src/vip_fvs/real_plan.py tests/vip_fvs/unit/test_real_plan.py && git commit -m "feat: seal v3 real plan lineage"`.

### Task 4: Reject every malformed, reordered, or substituted lineage record

**Files:** `src/vip_fvs/real_plan.py`, `tests/vip_fvs/unit/test_real_plan.py`.

**Interfaces:** V3 loader rejects malformed/cross-linked inputs before returning `RealPlanArtifacts`. Keep error handling as stable `ValueError`; no partial trusted artifact escapes.

- [ ] **Step 1: Add parameterized failing mutation tests** for each lineage ID/digest field, invalid order, duplicate IDs, missing/extra/duplicate/reordered entries, mismatched cardinality across each array, unknown lineage key, unknown schema version, invalid digest casing/length, placement/mapping/projected-decision/plan cross-link mismatch, and record digest mismatch. Recompute outer digests for mutations where the goal is inner-contract refusal rather than envelope digest refusal.
- [ ] **Step 2: Confirm red:** `PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan.py -k 'lineage_rejects or malformed_v3 or cross_link'`.
- [ ] **Step 3: Complete minimal loader validation.** Enforce nonempty equal cardinality and every frozen invariant; reject before trusting reconstructed artifacts.
- [ ] **Step 4: Run focused and full module tests.** Run the `-k` command above and `PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan.py`. Expected: pass.
- [ ] **Step 5: Commit:** `git add src/vip_fvs/real_plan.py tests/vip_fvs/unit/test_real_plan.py && git commit -m "test: reject malformed real plan lineage"`.

### Task 5: Implement exact ordered fail-closed rebind

**Files:** `src/vip_fvs/real_plan.py`, `tests/vip_fvs/unit/test_real_plan.py`.

**Interfaces:** Implement `rebind_real_plan_selections(artifacts: RealPlanArtifacts, selections: list[RealPlanSelection] | tuple[RealPlanSelection, ...]) -> tuple[RealPlanSelection, ...]`. Return validated original-order typed selections only after every position succeeds.

- [ ] **Step 1: Add failing rebind tests** for exact one/multi success, order preservation (no sorting), empty/wrong input types and cardinality, non-v3/legacy refusal, missing/incomplete lineage, every identity/order/digest mismatch, and all-or-nothing refusal.
- [ ] **Step 2: Confirm red:** `PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan.py -k 'rebind'`.
- [ ] **Step 3: Implement rebind.** Require verified v3 record identity and complete lineage; run `_validate_pins` per input; derive and compare placement/order/refinement/decision IDs, ReviewBundle record and dependency digests, and HumanDecision record digest exactly; reject explicit index mismatch before construction/rebind; do not treat matching projections as a substitute for matching exact source digests.
- [ ] **Step 4: Run focused and full module tests.** Run the `-k 'rebind'` command above and `PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan.py`. Expected: pass.
- [ ] **Step 5: Commit:** `git add src/vip_fvs/real_plan.py tests/vip_fvs/unit/test_real_plan.py && git commit -m "feat: rebind sealed plan selections"`.

### Task 6: Lock backward compatibility and run independent contract suite

**Files:** Modify/test only product allowlist paths; compatibility test files are read-only.

**Interfaces:** No changes to ReviewBundle, HumanDecisionArtifact, Gate-3 plan, or placement APIs. Keep existing frozen source blobs/contract semantics intact outside the allowed `real_plan.py` change.

- [ ] **Step 1: Add explicit fixture/regression assertions** that v1/v2 fixtures remain readable with `lineage == ()`, v1/v2 digest preimages and serialized fields are unchanged, v1/v2 rebind refuses without synthesizing lineage, and Gate-3 `EditPlanRevision.digest` remains exactly the pre-v3 digest for the same plan inputs.
- [ ] **Step 2: Confirm red** for newly added compatibility assertions using the focused real-plan module command.
- [ ] **Step 3: Adjust only the allowed implementation/tests** until the new assertions pass; never alter compatibility modules, test files outside the allowlist, Gate-3 code, or frozen contracts.
- [ ] **Step 4: Run exact required commands:**

```bash
PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan.py
PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_review_bundle.py
PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_human_decision.py
PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_plan_revision_binding.py
git diff --check
```

Expected: all pytest commands pass and `git diff --check` has no output and exits zero. These are product-writer verification commands, not part of plan authoring.

- [ ] **Step 5: Commit final compatibility slice** with only allowlisted product paths, then record each exact command and result in the durable run handoff.

### Task 7: Independent gates, durable completion, and push

**Files:** Product writer owns only its three-path allowlist; controller owns the unique task terminal receipt; reviewers own only their unique assigned review receipts.

- [ ] **Step 1: Product writer checks ownership and diff boundaries.** Confirm exact launch base, changed paths restricted to allowlist, no consumed contract delta outside approved `real_plan.py` evolution, and `git diff --check` clean.
- [ ] **Step 2: Run required repository workspace verifier and secret audit, fetch the target branch, and ensure the push is fast-forward safe.** Never force-push or amend a durable receipt. Record results and any blocker in the run handoff.
- [ ] **Step 3: Commit and non-force push the product candidate and its unique immutable terminal receipt**; receipt records base/head SHA/tree, changed paths, exact test results, contract deltas, problems, durable handoff, unlocks, and push status.
- [ ] **Step 4: Post-implementation independent code/contract review.** A fresh independent Luna Medium reviewer receives the exact candidate SHA/tree, accepted pins, owner authorization receipt, and terminal receipt. It writes only its assigned unique review receipt and must conclude `APPROVE`; findings return the candidate to the sole writer for repair.
- [ ] **Step 5: Separate exact verification.** A verifier checks out the exact approved candidate SHA/tree, validates changed-path bounds and design/core/overlay/identity/base fingerprints, reruns the exact focused and compatibility command set above plus `git diff --check`, and writes `VERIFIED_PASS` only when every check passes. The receipt must bind to that same exact candidate SHA/tree and terminal receipt.
- [ ] **Step 6: Acceptance gate.** Record E03 successor acceptance only after both independent durable post-implementation gates pass, bound to the same exact candidate commit/tree and terminal receipt. Keep E04 blocked until accepted E03 v3 and newly scoped against its exact consumer base; this E03 work does not authorize preview/render or E04 promotion.

## Execution Handoff

The implementation task is authorized by the owner receipt `.orchestration/area-control/E/receipts/E03-lineage-successor-owner-authorization-20261006.json`, not by the bounded successor overlay. The overlay is design-only and explicitly sets implementation, implementation-plan, and writer-dispatch authorization to false. Before dispatching the single top-level PEER_THREAD Luna Medium product writer on the exact product launch base above, require an independent plan/contract review `APPROVE` and a separate exact plan verification `VERIFIED_PASS`, each bound to the repaired plan blob, commit/tree, and accepted core/overlay/identity pins. The writer then follows the implementation sequence and requires a separate post-implementation independent code/contract review `APPROVE` and exact verification `VERIFIED_PASS` bound to the same exact candidate SHA/tree and receipt before acceptance. E04 remains blocked until accepted E03 v3 and newly scoped. This plan does not authorize any prohibited scope. Do not ask the owner to return for ordinary implementation choices covered by the owner receipt. The implementation-plan author must not edit implementation/tests or run any product test commands.
