# H3-E03 lineage provenance successor implementation core

## Goal and authority

Add an opt-in, separately versioned `vip_fvs.real_plan.v3` envelope with exact per-placement source-record lineage and a fail-closed ordered rebind API. Preserve `vip_fvs.real_plan.v1` and `.v2` fields, readers, builder behavior, and digest preimages. Preserve Gate-3 `EditPlanRevision` and `plan_digest` semantics and ReviewBundle/HumanDecisionArtifact formats. This core is design authority only; it does not authorize implementation, implementation planning, E04 work, preview/render, or Gate promotion. A separate future implementation task and plan must consume the exact product launch base below.

## Exact future product launch base

Use accepted E03 `execution/h3-e03-integrated-20261006-g01@9258dfcbb033e63d5658da49532879a28f3bec91`, tree `346564f5bdf145d5d40fa3ef1c51e2bed2140761`, with `src/vip_fvs/real_plan.py` git blob `dbeb2e9b0d86065dd4d30f3fee150d016d0d4dc3`. The future implementation plan and task packet must bind this exact commit, tree, and source blob. A descendant is permitted only if it is named exactly in both later artifacts and its commit, tree, and source blob are verified to preserve the accepted dependency. The design package base `main@9f95b25f93cf6e5011b966209d882bc0fb2e60e6` is not a product launch base.

## Required behavior

- Add immutable `RealPlanLineage` and an optional immutable `lineage` tuple at the end of `RealPlanArtifacts`; leave legacy builders and outputs unchanged.
- Add opt-in v3 builders. Derive lineage only from constructed placements and validated typed `RealPlanSelection.bundle` and `.decision` objects after `_validate_pins` succeeds. Do not trust caller-supplied lineage or digests.
- Keep the exact v2 multi-record shape plus the lineage array in v3. The canonical envelope `record_digest` is SHA-256 of canonical UTF-8 JSON for the full record omitting only `record_digest`; preserve `plan_digest`, placement digest, and mapping digest definitions.
- `order_index` is bound to sequence position. For selection at array position `i`, `None` means `i`; any explicitly supplied value must equal `i`. Reject a mismatch before plan/artifact creation or rebind. Never silently sort or normalize a mismatch. A nonsequential explicit value such as `[0, 2]` must fail; a valid ordered rebind returns selections in supplied array order without sorting.
- Rebind only a verified complete v3 artifact and an ordered list/tuple of equal cardinality. Re-run `_validate_pins`; require exact placement/order/refinement/decision identities and ReviewBundle record/dependency and HumanDecision record digests. Fail closed and return no partial result.
- Readback rejects unknown fields/versions, malformed or incomplete lineage, duplicates, cross-link mismatches, ordering/cardinality errors, and digest mismatches. v1/v2 stay readable without synthesized lineage; rebind refuses them.
- E04 must bind v3 envelope `record_digest` separately from unchanged Gate-3 `plan_digest`, and keep its independent preview/source/output checks. This does not complete or authorize E04.

## Focused implementation verification

Cover one- and multi-placement build plus save/load; envelope digest sensitivity to ordered lineage; fail-closed mutation of each identity/digest, order, cardinality, duplicates, omissions, extras, unknown version, and record digest; explicit nonsequential `order_index` rejection before construction/rebind; ordered rebind returning selections in input array order without sorting; alternate sealed source records with matching projections but different exact digests; v1/v2 readability without synthesized lineage and rebind refusal; unchanged Gate-3 plan digest; ReviewBundle/HumanDecision compatibility; and `git diff --check`.

## Scope and limits

Future writer paths: `src/vip_fvs/real_plan.py`, `tests/vip_fvs/unit/test_real_plan.py`, and `.orchestration/remaining-work/runs/H3-E03-LINEAGE-PROVENANCE-SUCCESSOR/`. This design task generation writes only its specification and versioned package files (`core-v1.0.0.json`, sibling `core.md`, `overlay-v1.0.0.json`, and `contract-identity.json`), plus its unique g03 terminal receipt; g01 and g02 terminal receipts remain unchanged historical records. Do not edit schemas, registry/shared canonical contracts, Atlas/controller authority, Gate-3 plan code, ReviewBundle/HumanDecision formats, E04 implementation, or an implementation plan in this design task. No protected/archive media, provider/cloud, model changes/downloads, preview/render execution, export, Gate promotion, or canonical-main integration.
