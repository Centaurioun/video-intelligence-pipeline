# H3-E03 sealed per-placement lineage successor design

**Status:** Design draft under owner authorization recorded in the current Area E controller ref. This document freezes the consumer-visible design only; it is not implementation evidence or Gate promotion.

## Decision

Add a separately named `vip_fvs.real_plan.v3` artifact envelope for plans whose source lineage must be rebound by E04. Keep `vip_fvs.real_plan.v1` and `.v2` serialization, digest preimages, readers, and builder behavior unchanged. Never infer missing lineage from plan projections. A loaded v1/v2 artifact is explicitly lineage-unavailable and lineage rebind refuses it.

The v3 envelope adds a canonical `lineage` array. Its order is exactly the order of `placements`, `mappings`, and `projected_decisions` in the sealed v2 multi-placement envelope. Each item is a closed record with: `placement_id`, `order_index`, `refinement_id`, `decision_id`, `review_bundle_record_digest`, `review_bundle_dependency_digest`, and `human_decision_record_digest`. Those values are derived from the constructed placement and the actual validated `RealPlanSelection.bundle` and `.decision` typed objects only after `_validate_pins` succeeds. No caller-supplied digest or lineage object is trusted.

The outer v3 record retains the v2 fields and adds only `lineage`; `record_digest` is SHA-256 over the existing canonical JSON encoding (UTF-8, sorted keys, compact separators, no NaN) of the complete record with only `record_digest` omitted. `plan_digest`, placement digests, and mapping digests retain their current definitions. In particular, Gate-3 `EditPlanRevision` and `plan_digest` semantics do not change.

## Minimal API and representation change

Keep `RealPlanArtifacts` positional fields and existing builder names/outputs compatible. Add an optional immutable `lineage` tuple at the end of the dataclass, defaulting to empty for v1/v2 artifacts. Add a typed immutable `RealPlanLineage` record. Add explicit opt-in builders `build_real_edit_plan_with_lineage(...)` and `build_real_edit_plan_from_selections_with_lineage(...)`; these share the existing validated construction path and produce v3-capable artifacts. Existing `build_real_edit_plan(...)` remains v1 and existing `build_real_edit_plan_from_selections(...)` remains v2. `save_real_plan` emits v3 only when the artifact carries a complete valid lineage tuple; it must never silently upgrade legacy artifacts. `load_real_plan` dispatches by exact schema version and preserves existing v1/v2 parsing and digest checks.

Expose `rebind_real_plan_selections(artifacts, selections) -> tuple[RealPlanSelection, ...]`. It accepts only a verified v3 artifact with complete lineage and an ordered list/tuple of the same cardinality. Array position is authoritative: at position `i`, `order_index=None` means `i`; an explicit value must equal `i`. Reject an explicit mismatch before plan/artifact construction or rebind; never sort, normalize, or otherwise repair caller order. For each index, rerun `_validate_pins` and derive all compared values from the typed selection and artifact. Require exact placement/order/refinement/decision and both bundle digests plus decision record digest equality. Return the validated ordered typed selections only after every item succeeds; otherwise raise a stable `ValueError` and return nothing. For v1/v2, missing lineage, unknown format/version, bad artifact digest, or any mismatch, fail closed.

## Invariants

- Cardinality: `len(lineage) == len(placements) == len(mappings) == len(projected_decisions)`; none may be empty in v3.
- Order: array position `i` binds placement `i`; `order_index == i`, and the placement's `order_index` equals `i`. For input selections, `None` means sequence position `i`; a supplied value must equal `i` or be rejected before plan/artifact creation or rebind. Input selections are never silently sorted or normalized to repair a mismatch.
- Uniqueness: placement IDs, refinement IDs, and decision IDs are unique within the artifact; bundle record digests may repeat only if the existing source contracts permit it, but the linked refinement and decision identities remain unique.
- Binding: every lineage ID equals the same-position placement/projected decision identity; refinement also equals the mapping's `source_refinement_id`; decision identity equals the plan's projected decision. Digests must be lowercase 64-character SHA-256 values.
- Readback: reject unknown keys, unknown schema versions, malformed values, reordered/duplicated/omitted/extra lineage, cross-link mismatch, or any canonical `record_digest` mismatch. Recompute the digest before constructing a trusted artifact.
- Rebind: recompute source digests from the sealed typed inputs after `_validate_pins`; do not accept projected-field equality as a substitute for exact record/dependency digests.
- Compatibility: keep v1 and accepted v2 records readable under their frozen exact field sets and digest preimages. Their lineage state is unavailable, and rebind refuses. Do not synthesize a lineage tuple from projections.
- Consumer: E04 must verify/load the accepted v3 artifact, then call the E03 rebind API on its exact ordered selections before authorization/pinning. It retains its own preview authorization, timeline, tool, source, output-safety, and generated-fixture checks. The E04 consumer authorization/evidence must bind the loaded v3 envelope `record_digest` as a distinct identity alongside the unchanged Gate-3 `plan_digest`; it must not treat the plan digest as covering lineage. Because main/base E04 code is the older single-selection snapshot, E04 must be newly scoped against the accepted E03 v3 dependency and its exact consumer base before product work. E03 lineage does not complete E04 or authorize preview/render work.

## Construction and serialization shape

The v3 JSON record is the exact v2 multi-record shape plus:

```json
"lineage": [
  {
    "placement_id": "...",
    "order_index": 0,
    "refinement_id": "...",
    "decision_id": "...",
    "review_bundle_record_digest": "<64 lowercase hex>",
    "review_bundle_dependency_digest": "<64 lowercase hex>",
    "human_decision_record_digest": "<64 lowercase hex>"
  }
]
```

Array order is authoritative and canonical. No separate lineage sidecar is permitted. The canonical envelope digest covers lineage together with the existing v2 content.

## Focused implementation verification contract

Future writer verification must cover one- and multi-placement v3 construction plus save/load round-trip; record digest sensitivity to lineage; fail-closed mutations for every lineage identity/digest, order, cardinality, duplication, omission, extra entry, unknown version, and envelope digest; explicit nonsequential `order_index` rejection before plan/artifact creation or rebind; ordered rebind preserving caller sequence without sorting; alternate sealed bundle/decision records with matching projections but different exact digest(s); v1/v2 fixture readability without synthesized lineage and rebind refusal; unchanged Gate-3 plan digest behavior; relevant ReviewBundle/HumanDecision compatibility tests; and `git diff --check`.

## Scope and limits

The successor writer may own only `src/vip_fvs/real_plan.py`, `tests/vip_fvs/unit/test_real_plan.py`, and `.orchestration/remaining-work/runs/H3-E03-LINEAGE-PROVENANCE-SUCCESSOR/`. This design task generation writes only this specification and the versioned proposal package (`core-v1.0.0.json`, sibling `core.md`, `overlay-v1.0.0.json`, and `contract-identity.json`), plus its unique g03 terminal receipt. The g01 and g02 terminal receipts are historical records and are preserved unchanged. No schemas, registry/shared canonical contracts, Atlas/controller authority, Gate-3 plan code, ReviewBundle/HumanDecision formats, implementation code/tests, or implementation plan are part of this task. Gate-3 plan digests remain unchanged. E04 remains generated/synthetic and non-production. No protected/archive media, provider/cloud, model changes/downloads, preview/render execution, export, Gate promotion, canonical-main integration, or shared Atlas changes are authorized.

## Source basis

The design package base is `main@9f95b25f93cf6e5011b966209d882bc0fb2e60e6` (tree `45205440b31209afbf3498b793e6a6c7075c7a4e`); this is not the future product launch base. The future product task is bound to accepted E03 `execution/h3-e03-integrated-20261006-g01@9258dfcbb033e63d5658da49532879a28f3bec91` (tree `346564f5bdf145d5d40fa3ef1c51e2bed2140761`, `src/vip_fvs/real_plan.py` blob `dbeb2e9b0d86065dd4d30f3fee150d016d0d4dc3`). An exact descendant may replace this base only after its commit, tree, and source blob are verified and recorded; the later implementation plan and task packet must name the same exact SHA/tree/source blob. The overlay remains design-only and does not authorize implementation. The broader evidence basis includes proposal candidate `0b19a2861ddc05f8ce4364fe2e125dfdabe61859`, accepted E03 and its acceptance receipt, Area E owner authorization on `controller/area/E`, E04 g11 terminal receipt commit `22d1bdebb0565e0afc20ce102fc0b088ae87f3dc`, and the frozen contracts identified in `contract-identity.json`. A read-only Area E compatibility audit at controller commit `a472017f554e6d3403cfd74bb396bbdce19cf558` independently confirms the separation between `plan.digest` and envelope `record_digest`, the older main E04 consumer snapshot, and absence of a governing real-plan JSON schema; its audit path/blob are pinned in `contract-identity.json`. These are evidence inputs, not mutable task outputs.
