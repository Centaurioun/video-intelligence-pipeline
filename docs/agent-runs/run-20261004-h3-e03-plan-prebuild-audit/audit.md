# H3-E03 Versioned Edit-Plan Prebuild Audit

**Task:** `H3-E03-VERSIONED-EDIT-PLAN-PREBUILD-AUDIT`
**Status:** `E03_PREBUILD_ORACLES_READY`
**Mode:** read-only code/contract audit; only the three requested audit artifacts are authored by this task.
**Frozen core:** `h3-e03-core-v1.0.0`
**Frozen core SHA-256:** `fe93a32a7e4eb7b97cae2f79ae631324c85a8f841667a0240629a7af7b6c0a2f` (verified against `.orchestration/remaining-work/prompts/H3-E03/core.md`).
**Audit base:** `9095573c3090700859a8c7f445b545f2daa9a358` on `repair/h3-c02-batch008-findings-20261004`. The requested audit branch is based on this exact state.
**Canonical-main observation at start:** `main == origin/main == 0f5b2c22965870578a4f57bd5fdcf84569c07a89`. Active repair branch matched its `origin/repair/...` counterpart after fetch.
**Dependency status:** H3-E01 and H3-E02 remain hard-build dependencies for execution. E03 is currently marked `DIRTY_BY_CONTRACT_DELTA`; this audit does not make either dependency READY.

## Executive map

The current real-source plan path is a single-selection vertical slice. `build_real_edit_plan` takes one sealed `ReviewBundle` and one `HumanDecisionArtifact`, validates their pins, reloads the authoritative refinement, creates one `SourceTimelineMapping`, one `TimelinePlacement`, and a one-entry plan. `build_edit_plan` in `editorial_plan.py` likewise builds singleton pin maps. The Gate-3 plan model is already a suitable invariant boundary for some requirements, but it does not supply a multi-selection assembly API or ensure `source_revision_ids` is exactly the set of pinned placement sources.

The future E03 path should accept a deterministic ordered collection of selection inputs, resolve every input through the version-aware ReviewBundle reader and current human-decision artifact, load and validate each authoritative refinement, construct one mapping and placement per selection in one shared compatible plan timeline domain, and then construct one revision with exact source IDs, refinement/evidence pins, and decision pins. Every supplied decision must target the revision being created. For revision N>1, require the exact immediate prior plan, same plan ID and REAL scope, and preserve `supersedes == prior.digest` plus `derived_from_refs == [prior.digest]`. Keep persistence/readback version-aware and sealed.

The current core fingerprints are historical frozen inputs, not future candidate identities. The exact future H3-E02 v2 `vip_fvs_review_bundle` fingerprint is **NOT_OBSERVED** and is intentionally not guessed. E03 launch must consume a fresh E02 candidate receipt and reconciled overlay before BUILD.

## Current implementation and consumer map

| Surface | Observed behavior | E03 implication |
|---|---|---|
| `src/gate3/plan.py:51-108` | `EditPlanRevision` freezes plan content, calls placement-set validation, requires binding-eligible refinement records, exact refinement keys, decision objects, source membership for REAL plans, and matching evidence digest pins. | Preserve these checks. Add/adjust a Gate-3 invariant only if a focused test shows the current generalized constructor cannot express the approved multi-placement contract. |
| `src/gate3/plan.py:112-160` | `export_plan_structurally_valid` is a structural predicate. `export_eligible` separately requires a policy-decision reference mapped to decision principal-authority evidence; current `EditorialDecision.principal_authority_evidence` returns `None`. | Assert structural validity can be true while actual export eligibility is false. Do not fabricate either authority reference. |
| `src/gate3/placement.py:5-46` | Placement requires source interval, decision, mapping refs, track/order, positive half-open interval. Same-track placements are compared by timeline-domain identity; overlap rejects; adjacent half-open intervals pass. | Multi-track placements may overlap in ticks; same-track overlap or incomparable domains on one track must reject. |
| `src/vip_fvs/editorial_plan.py:52-124` | The generic bridge accepts one refinement and one decision; emits singleton refinement/decision/evidence maps. It can accept caller-supplied source IDs and does not build source timeline mappings. | Generalize at the product bridge only if needed; establish per-selection identities and exact source-ID equality before constructing Gate-3 plan. |
| `src/vip_fvs/real_plan.py:119-138` | `_validate_pins` requires an undecided sealed bundle, ACCEPT disposition/action, and exact decision pins for bundle record/dependency, refinement ID/evidence digest, source revision and source SHA. | Retain as a per-selection validator and add the bundle-format-specific validation route. |
| `src/vip_fvs/real_plan.py:168-197` | `_load_authoritative_refinement` reloads the byte-bound evidence record, recomputes its digest, checks source-probe identity/digest, binding eligibility, refinement/source/stream/interval/timebase identity. | Each placement must be backed by its own independently resolved authoritative record. Do not trust summary fields or `MEASURED` label alone. |
| `src/vip_fvs/real_plan.py:200-282` | Current builder accepts one bundle/decision; enforces revision/plan-ID/scope rules, exact decision target revision, constructs one mapping and placement, and calls `new_revision` for later revisions. | Replace/extend with a multi-selection assembly path while preserving the one-selection public behavior and return/readback compatibility. |
| `src/vip_fvs/real_plan.py:321-397` | v1 real-plan loader verifies canonical envelope, schema, lineage shape, stored digests, plan reconstruction, and placement/mapping/decision links. | Preserve historical sealed-plan readback. Multi-placement serialization needs explicit versioned representation and complete per-placement mapping links. |
| `src/vip_fvs/review_bundle.py:21-23,247-292,330+` | Current loader uses a closed v1 envelope/schema (`vip_fvs.review_bundle.v1`) and validates record digest plus dependency digest. It does not dispatch another schema version. | Introduce explicit schema dispatch only after E02 v2 contract is finalized; never silently parse v2 as v1 or rewrite v1 digests. |
| `src/vip_fvs/human_decision.py:21-30,52-98,130-154` | Human decision v1 pins bundle digests, refinement/evidence, source revision/SHA, target plan revision, and `EDITORIAL_INFERENCE`; ACCEPT/REJECT/MODIFY have distinct plan actions. | Validate each decision against its paired bundle and exact target plan revision. Only ACCEPT is an assembly input. |
| `src/vip_fvs/human_decision.py:157-202` | Decision saving is append-only and supersession is same-lineage; it does not implement an E02 current-head resolver. | Do not infer currentness from file order or `supersedes` presence. Consume E02-resolved current lineage output once available. |

### Legacy v1 consumer

The current consumer chain is:

1. `load_review_bundle` reads one sealed `vip_fvs.review_bundle.v1` artifact.
2. `create_human_decision` creates one decision against that bundle and copies the bundle/refinement/source digests into the artifact.
3. `build_real_edit_plan` validates the bundle/decision pins, loads the authoritative refinement artifact named by the bundle summary, and constructs exactly one mapping and placement.
4. `save_real_plan` / `load_real_plan` persist and revalidate the sealed v1 plan record.

`src/vip_fvs/cli.py:235` is the current CLI call site for `build_real_edit_plan`. The core lists `src/vip_fvs/editorial_plan.py`, `src/vip_fvs/real_plan.py`, and `src/gate3/plan.py` as E03 write-domain paths; focused tests are `tests/vip_fvs/unit/test_editorial_plan.py` and `tests/vip_fvs/unit/test_real_plan.py`. The core says to prefer product-layer assembly and touch Gate-3 core only for a demonstrated generalization defect.

## E02 transition and bundle consumption

### Future E02 v2

Consume only after E02 has an exact candidate SHA/tree, durable run receipt, final dependency disposition, and refreshed E03 launch overlay binding both hard dependency heads. Recompute/record the actual `vip_fvs_review_bundle` contract fingerprint from that candidate; the currently unknown future value remains `NOT_OBSERVED` until then. E03's existing `7224d355e885f7bcedaf82b095e9b3c51f44657d` value is a frozen historical/base fingerprint and is not a placeholder for v2.

At consumption, route by the bundle's explicit schema/version and validate the full closed envelope and all relevant digests. The v2 contract should provide an E02-resolved current ACCEPT decision lineage head (or its exact immutable artifact reference/digest) with the selected bundle. Check its bundle record/dependency pins, refinement/evidence pins, source revision/content digest, `EDITORIAL_INFERENCE` class, and `target_plan_revision == plan_revision`. Then independently resolve the binding-eligible measured refinement from its authoritative artifact and verify its source, stream, timebase, interval, and evidence digest before placement construction. E02 v2 preparation is not itself a candidate artifact and does not satisfy the E02 hard-build dependency.

### Historical revalidated v1

Treat a historical v1 artifact as its own schema/versioned record. Read it through the frozen v1 validator and preserve its original canonical bytes, record digest, dependency digest, source/refinement/decision pins, and lineage references. A historical revalidation result may establish that this v1 record still passes its v1 invariants; it does not upgrade it to v2, silently inject new fields, or rewrite its digest. Apply the v1-specific compatible consumer adapter and retain an explicit historical-v1 provenance tag in the plan's source refs/receipt. Any current-plan ACCEPT still has to target the exact plan revision and satisfy all current E03 placement invariants. This is a compatibility disposition, not a claim that a historical v1 artifact satisfies future v2-only fields.

**Contract limitation:** current code evidence shows only the v1 loader and single-bundle consumer. The exact v2 payload/schema and the mechanics/authority for historical revalidation are not present as a completed E02 candidate at this audit base. Therefore the above adapter behavior is an E03 oracle/implementation requirement inferred from the frozen cores and compatibility rule; the exact v2 schema fields, fingerprint, and revalidation proof shape remain unresolved until E02's candidate is delivered.

## Exact oracle inventory

The machine-readable oracle matrix is `oracles.json`. Core-required cases are explicit, with existing baseline coverage distinguished from the new acceptance gap. The highest-priority behavior set is:

- preserve the legacy one-selection deterministic plan and sealed readback;
- accept two independently accepted selections from distinct source revisions and emit two pinned placements/mappings;
- bind each placement to exactly its source interval/refinement, decision, mapping, source revision/digest, stream/timebase, and evidence digest;
- refuse nonbinding/non-`MEASURED` refinement, non-ACCEPT decision, source/refinement/decision mismatch, evidence digest mismatch, or wrong target revision;
- refuse same-track overlap and permit valid non-overlap/multi-track placement;
- prohibit revision 1 supersession and require revision N to use exact immediate prior plan identity/digest/scope;
- require `source_revision_ids` to equal exactly the distinct set of revisions on pinned placements (no missing, extra, duplicate, or path/digest substitution);
- show `export_plan_structurally_valid == true` while `export_eligible == false` for a structurally valid REAL plan absent authority capability.

## Future core delta and write boundaries

Do not create or modify an E03 successor core in this audit. When the E02 exact candidate is available, compare it to the frozen E03 core and propose a bounded versioned core/overlay delta only for consumed-contract fields and directly dependent text. At minimum reconcile:

- exact E01 and E02 candidate heads and receipts;
- future v2 bundle contract fingerprint, with v1 historical adapter/revalidation semantics;
- version-aware bundle/decision consumer API;
- multi-selection data model and deterministic ordering/digests;
- exact source ID set equality and placement-level provenance;
- explicit error/refusal oracles for each falsifier;
- tests and durable handoff paths.

Frozen-core exclusive E03 paths are `src/gate3/plan.py`, `src/vip_fvs/editorial_plan.py`, `src/vip_fvs/real_plan.py`, `tests/vip_fvs/unit/test_editorial_plan.py`, `tests/vip_fvs/unit/test_real_plan.py`, and `.orchestration/remaining-work/runs/H3-E03/`. This audit's only output paths are the three user-requested files under `docs/agent-runs/run-20261004-h3-e03-plan-prebuild-audit/`; no product or core path is changed.

## Problems and execution gate

- **H3-E03-CD-001 — future ReviewBundle contract unresolved.** Exact future E02 v2 fingerprint/schema is `NOT_OBSERVED`. E03 remains `DIRTY_BY_CONTRACT_DELTA` until E02's exact candidate and E01/E02 dependency reconciliation are available.
- **H3-E03-ORACLE-001 — current source ID set is weaker than requested oracle.** Gate-3 checks that each REAL pinned refinement's source revision appears in `source_revision_ids`; it does not establish exact equality or reject extraneous/duplicate source IDs. Add an assembly-level set-equality check and negative tests.
- **H3-E03-MODEL-001 — current assembly is singleton.** Current bridge and real-plan artifact model return one placement/mapping. Define stable selection ordering, per-item artifacts, and aggregate serialization/readback without breaking existing v1 calls.
- **H3-E03-V1V2-001 — version migration boundary is not implemented.** Current ReviewBundle loader is v1-only. Do not add a speculative v2 parser before E02 establishes the exact schema.

No behavioral tests were run because this task is a read-only prebuild audit. Verification here is limited to exact core-hash check, source/contract inspection, review, JSON parsing, and scoped diff checks for these documentation artifacts.
