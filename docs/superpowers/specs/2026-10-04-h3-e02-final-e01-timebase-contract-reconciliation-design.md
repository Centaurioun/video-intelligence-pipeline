# H3-E02 Final E01 Timebase Contract Reconciliation Design

**Status:** Design for review; no product or Atlas changes made by this task.

## Purpose and constraints

H3-E02 must reconcile its ReviewBundle boundary with the exact final H3-E01 byte-backed refinement contract at `fe8bb575866522939d93a535ff1dab132bd25c4f` (tree `63688e31fb063509ad23c64551dee519e2997b14`). For binding eligibility, final E01 requires `time_base.num == 1` and `time_base.den ==` the media timescale measured from the named bytes. E02 currently accepts any positive integer numerator and denominator and requires `source.timebase == refinement.timebase`; it can therefore seal a timebase that final E01 will not accept as byte-backed authority.

This is design and planning only. No product source, tests, schemas, frozen core, Atlas, controller state, or overlay are changed here. Each future milestone below requires separate authorization. E02 remains `DIRTY_BY_CONTRACT_DELTA`; `H3-E02-BOOTSTRAP-001` remains open until contract reconciliation and a fresh overlay succeed. E03 remains dirty.

## Evidence and caller inventory

The inspected controller is `6e8f4ce4b51ec7a0ee369126603129f48bf6679`, on the synchronized `integration/h3-frontier-a05-e02-ready-20261004` line. Its `vip_fvs_review_bundle` fingerprint is `7224d355e885f7bcedaf82b095e9b3c51f44657d`, the blob for `src/vip_fvs/review_bundle.py`. The exact final E01 source fingerprint is the supplied Gate-3 refinement blob `78d6c3b26ee877e11cfadc94a4ba0643a4ad8044`.

At the exact final E01 candidate:

- The sole production constructor is `src/vip_fvs/real_source_service.py::prepare_real_source`, which receives the authoritative measured refinement, requires its adapter result to claim `binding_eligible`, checks source/revision/stream/interval identity, validates its timebase against the probe, checks the Gate-3 evidence digest, and copies the same `tb` into both `source.timebase` and `refinement.timebase` before `ReviewBundle.create()`.
- `ReviewBundle.create()` is also called directly by tests and adversarial fixtures (`tests/vip_fvs/unit/test_review_bundle.py`, `test_human_decision.py`, `test_real_plan.py`, `test_v5_semantic_identity.py`, `test_real_plan_authority.py`, `test_local_preview_real_tools_generated.py`). Those are synthetic structural fixtures, not independent production constructors or proof of byte authority.
- Bundle readers/consumers include `src/vip_fvs/cli.py`, `human_decision.py`, `real_preview_receipt.py`, and `real_plan.py`; persistence helpers reside in `review_bundle.py`. These callers must be classified by whether they only display/read a sealed record or grant downstream decision/plan authority.
- `schemas/vip_fvs/review_bundle.json` has a shared positive-integer `$defs.timebase` used by source and refinement. There is no separate timebase schema or checked-in generated schema for these fields.
- E03's core directly consumes `vip_fvs_review_bundle` at `7224d355e885f7bcedaf82b095e9b3c51f44657d` and says not to break sealed v1 readback without an explicit versioned migration. E03 also has a hard build dependency on E02 and is currently dirty.

Thus, every production constructor is E01-bound, while direct test/adversarial constructors may only create synthetic structural fixtures and do not independently prove byte authority. The new ReviewBundle v2 record schema is the explicit source-native/E01 representation contract: a v2 bundle must store numerator 1 in both timebase contexts. This structural rule applies to v2 bundles regardless of whether a caller has proven byte authority; it does not itself confer binding authority. Generic `_timebase()` remains broad and does not change the acceptance of any other future rational context.

## Recommended validation seam

Keep `_timebase()` as a shape/type helper: an object with exact `num` and `den` keys, each a positive integer. Do not change its generic meaning or rewrite a rational into lowest terms.

Add a v2 refinement-context validator invoked from payload validation. It must:

1. require both stored source and refinement timebases to have numerator exactly `1`;
2. retain the current exact equality requirement between `source.timebase` and `refinement.timebase`;
3. preserve the supplied denominator byte-for-byte as an integer, with no rational normalization;
4. require the real-source producer seam to validate the full measured E01 record against its named-byte authority and confirm `time_base == {"num": 1, "den": byte_measured_media_timescale}` before sealing. The producer must not infer or promote this from a wrapper boolean alone.

The bundle layer can enforce canonical stored representation and identity equality. At preparation, `real_source_service` must call the existing E01 `gate3.refinement.is_binding_eligible(authoritative_record)` predicate on the complete refinement record and its named-byte/measurement-artifact authority, then require the exact record timebase denominator to equal the `media_timescale` carried in that record's binding evidence. The E01 predicate remeasures/resolves the named bytes and checks that denominator; matching a probe value or trusting the adapter's `binding_eligible` boolean alone is insufficient. Keep the byte-backed verifier as the authority owner. Downstream operations that grant human-decision or plan authority must revalidate the pinned full E01 refinement/evidence identity through that predicate; read/display paths do not gain authority from a sealed bundle alone.

This is narrower than changing `_timebase()` globally and stricter than merely trusting `source.timebase == refinement.timebase`. The denominator remains producer evidence, is persisted in both contexts, and remains covered by the existing dependency digest. Equivalent request-side rationals do not affect this stored producer evidence.

## Record and compatibility policy

The E01 requirement changes accepted bundle semantics and therefore changes the `vip_fvs_review_bundle` contract fingerprint when `review_bundle.py` changes. E02 is both a consumer of the existing fingerprint and a producer of the successor fingerprint because its authorized write domain includes `src/vip_fvs/review_bundle.py`; this is a self-transition and must be explicit in the successor core and later controller reconciliation.

Use a versioned ReviewBundle successor for newly written canonical records, while preserving readback of already sealed v1 records. `ReviewBundle.create()` emits v2 only. `from_record()` dispatches on `record_schema_version`: v1 uses the unchanged v1 structural validator and digest rules; v2 uses the canonical source/refinement validator. `to_record()` preserves the version and exact stored values for either object. `save_review_bundle()` accepts only newly created v2 objects so v1 artifacts cannot be silently republished. The v2 JSON Schema has its own `$id` and contextually requires numerator 1 for source and refinement timebases; the generic timebase definition remains positive-integer rational shape. “Read-only v1” means the sealed v1 bundle is immutable and is not re-saved or republished. A noncanonical v1 bundle may be read for historical display but must not be used as current binding authority or accepted for a new decision/plan. A canonical v1 bundle that passes exact current E01 evidence revalidation may continue as an input to existing decision/plan behavior; that use does not mutate the bundle. No persisted schema fields are added for a redundant normalized rational.

The successor keeps the dependency-digest projection unchanged; source and refinement timebases remain included. The envelope record digest remains the canonical hash of the record fields (including its version string). For valid canonical v2 values, create/save/load/replay must preserve exact values and digests. A noncanonical v1 identity is not transformed into a canonical one; it remains a distinct historical digest and has no new E01 binding authority. Version dispatch must preserve the old v1 digest computation when reading an existing envelope.

## Frozen Core successor and E01 binding choice

The collision check across current local and remote-tracking Git refs found no prior `h3-e02-core-v1.0.1` use; the controller has `h3-e02-core-v1.0.0`. Recommend `h3-e02-core-v1.0.1`, with a repeat collision check when milestone A is authorized in case another branch advances first.

The successor should explicitly consume `gate3_refinement @ 78d6c3b26ee877e11cfadc94a4ba0643a4ad8044` in addition to retaining the hard dependency on exact H3-E01 head. This is a new, explicit consumed-contract edge because the new validation directly relies on E01's byte-backed predicate and measured-timescale semantics. The exact E01 head remains a broader provenance/dependency pin. The tradeoff is deliberate: the direct contract pin makes the consumed interface auditable and isolates semantic drift, while the exact head can cause broader descendant invalidation when unrelated E01 code changes. Do not add this edge to the current Atlas/registry in this task.

Exact intended `core.md` text delta (the future successor only):

```text
- For a byte-backed MEASURED E01 refinement, preserve the canonical source-native timebase exactly: num is 1 and den is the byte-measured media_timescale. Require source.timebase to equal refinement.timebase. Keep generic rational shape checks separate from this refinement-specific rule; validate the denominator against the full E01 evidence at the producer binding seam. Never normalize an equivalent rational into persisted producer evidence.
- Consumed E01 contract: gate3_refinement @ 78d6c3b26ee877e11cfadc94a4ba0643a4ad8044; retain HARD_BUILD_DEPENDENCY on the exact H3-E01 candidate head.
- This task consumes the current vip_fvs_review_bundle fingerprint and produces its explicit successor fingerprint by changing the contract-owning review_bundle.py and schema. Record the self-transition and both fingerprints in the later reconciliation receipt.
- Preserve immutable v1 bundle readback without saving or republishing v1 artifacts. A canonical v1 bundle may enter a new decision or E03 plan only after exact current E01 evidence revalidation; a noncanonical bundle that fails that validation remains historical-display-only. Do not rewrite it.
```

The JSON core successor must mirror these four requirements, add `gate3_refinement` at the stated fingerprint to `consumed_contracts`, and retain all other v1.0.0 fields and values unless a path/fingerprint changes are mechanically required by the new contract. In particular retain the Goal, all unrelated required deliverables, exclusive write-domain boundaries, parallel execution contract, resource class, and receipt shape. Freeze/hash the successor only in authorized milestone A; do not write the core here.

## Downstream effect

E03 is directly affected because its frozen core consumes the old ReviewBundle fingerprint, promises sealed v1 readback compatibility, and preserves the single-selection `build_real_edit_plan` behavior. E03 must remain `DIRTY_BY_CONTRACT_DELTA` until it is reconciled to the successor ReviewBundle contract and an exact E02 candidate. It must preserve readback of existing sealed v1 bundles and plans and the existing single-selection build behavior for v1 bundles that still pass current E01 binding validation; it must also support new v2 bundles. “Read-only v1” means the sealed bundle is not mutated, re-saved, or republished; a canonical v1 bundle may be consumed by a new decision/plan only after exact current E01 revalidation. A noncanonical v1 bundle remains readable as historical evidence but cannot authorize a new decision or plan when current E01 validation rejects it. If any existing v1 readback behavior must be broken, that requires an explicit versioned migration and separate authorization. E03 must not normalize legacy data or infer authority from its old sealed bundle digest. No E03 prompt or registry entry is modified in this task.

## Future milestone boundaries

The implementation plan separates six future authorizations: (A) prepare/hash-check the successor core and contract proposal; (B) reconcile controller/Atlas state and generate a fresh H3-E02 overlay; (C) TDD repair of the ReviewBundle validation and producer seam; (D) full E02 BUILD; (E) exact-candidate VERIFY; and (F) controller adoption plus E03 reconciliation. Completion of one milestone does not authorize the next.
