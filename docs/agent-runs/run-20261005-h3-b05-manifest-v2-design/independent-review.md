# Independent review — protected model release manifest v2 design

**Task:** `H3-B05-PROTECTED-MODEL-RELEASE-MANIFEST-V2-DESIGN`  
**Reviewed candidate:** `66d31a143b600b4fb0eba8ba5a25d145276e5e38`  
**Reviewer:** independent GPT-6 Luna Medium review lane, read-only  
**Disposition:** `READY`; the one nonblocking clarification was addressed in follow-up commit `2c78908a`.

## Review summary

The reviewer found no critical issues and no blockers after the review corrections. The review confirmed that the final candidate represents source and release sets separately with canonical digests; binds role, set, and transformation identities through independently verified authority; distinguishes the frozen v1 manifest's aggregate `weights_sha256` from the historical `SemanticSpace.weights_sha256` projection using the raw one-file digest; fails closed for multi-file semantic identity absent a separately authorized rule; and uses one canonical role enum.

The design retains the nine-file evidence-preserving default, preserves v1 readability and immutability, separates runtime inputs from auxiliary evidence, and defines 22 concrete attack refusal oracles. The reviewer confirmed the design-only boundary: no schema/verifier implementation, model execution, controller/Atlas mutation, protected-byte operation, acquisition, egress, or release publication was performed or authorized.

## Finding and resolution

**Minor:** The first final review noted that the path rules rejected Unicode-equivalent and case-fold aliases without defining the collision procedure. Commit `2c78908a` resolves this by specifying collision key `NFC(full_default_casefold(NFC(path)))`, requiring a pinned Unicode Character Database version in verifier identity, preserving the original path string, and failing closed if the pinned operation/version is unavailable. The same procedure is recorded in the field map and attack oracle A06.

No behavior was set aside. The reviewer assessed the design as ready with that nonblocking clarification; the root applied and checked the clarification before marking this design candidate ready for owner review.
