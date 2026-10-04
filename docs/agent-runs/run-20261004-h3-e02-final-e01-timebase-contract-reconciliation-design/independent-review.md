# Independent Review — H3-E02 Timebase Contract Design and Plan

**Review lane:** `H3-E02-DESIGN-REVIEW-001`
**Reviewer model:** `gpt-6-luna`, reasoning `medium`
**Initial reviewed range:** `6e8f4ce4b51ec7a0ee369126603129f48bf6679..ec65b80b55676d4591f0d7d378bd9185cf9e075d`
**Final reviewed range:** `6e8f4ce4b51ec7a0ee369126603129f48bf6679..07c44da17e429ab2a917a623c970014558a6e547`
**Review mode:** read-only
**Final disposition:** `APPROVED`

## Initial findings and disposition

1. **Important — no explicit E01-bound discriminator.** The initial draft scoped the canonical numerator rule to E01-bound records without making the scope observable, although the public payload had no discriminator. **Resolution:** the design now makes the v2 ReviewBundle record/schema version the explicit canonical source-native representation contract. All v2 timebases must have numerator 1; v1 retains its old structural validation. This structural representation rule does not grant byte authority; producer and downstream authority paths still revalidate the exact E01 evidence.
2. **Important — denominator authority was too abstract.** The initial plan risked implying that probe agreement proved a byte-measured denominator. **Resolution:** the design and plan now require the producer to call E01 `gate3.refinement.is_binding_eligible()` on the complete record with named-byte/resolved measurement-artifact authority, then check the record denominator against the binding evidence `media_timescale`. Adapter booleans and probe agreement alone are explicitly insufficient.
3. **Important — v1/v2 mechanics underspecified.** **Resolution:** the design and plan define `create()` as v2-only, version-dispatched `from_record()` with unchanged v1 validation/digest behavior and canonical v2 validation, version-preserving `to_record()`, and v2-only `save_review_bundle()`.
4. **Important — E03 compatibility incomplete.** **Resolution:** the design and plan require v1 bundle/plan readback and existing single-selection `build_real_edit_plan` behavior to remain for canonical v1 bundles that pass current E01 validation; v2 is supported on that path. Noncanonical v1 remains readable as historical evidence but cannot gain new decision/plan authority. Any broken readback requires separate versioned migration authorization.
5. **Minor — plan goal implied one authorization.** **Resolution:** goal wording now describes the separately authorized sequence and intended end state.
6. **Important — “read-only v1” conflicted with canonical-v1 eligibility.** **Resolution:** read-only now means preserving an immutable sealed v1 record without re-saving or republishing it. Canonical v1 bundles may still be consumed by new decisions/plans after exact current E01 evidence revalidation; noncanonical v1 is historical-display-only. The design, plan, and intended core delta now state this consistently.

## Final independent assessment

On the final reviewed range, the reviewer found no Critical, Important, or Minor issues. The reviewer confirmed the previous findings remain resolved and approved the design and plan. Review scope was document and source-context inspection only; no product tests were run or claimed.
