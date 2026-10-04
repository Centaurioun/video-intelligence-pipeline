# Task 9 lawful dataflow audit

- Run/lane: `G0R-20260927-T9-LAWFUL-DATAFLOW-AUDIT`
- Base: `d46ce5244808604813f5e7d7d1b2349b4ca59d0d`
- Disposition: `BLOCKED`
- Scope: read-only audit of the immutable V7 Task 8/9 contract and the current
  Task 8/Task 9 implementation; no product edits.

## Decision

No compliant Task 9 implementation path exists under the frozen interfaces.
Capability-keyed private lifecycle state is lawful for validating an exact
`N4ASealCapability` instance, but it cannot supply the missing projection
bytes without introducing an unapproved selector, a new public/private input
contract, or an unauthorized reconstruction/parser path.

## Evidence

1. The V7 plan's FV8 manifest fixes `N4ASealCapability` to four opaque fields
   (`_generation_identity`, `_repository_context_token`, `_lifecycle_token`,
   `_registration_token`) and fixes `N4AProductionResult` to exactly four
   outputs: `primitive`, `seal_capability`, `transient_application`, and
   `renderer_output_s2` (plan lines 2621-2648 and 2698-2711). The current
   constants mirror those shapes at `src/gate0/feasibility/macos_stage_b_evidence_constants.py:100-104`.
2. The frozen public callables are
   `project_signed_image(image: SyntheticSignedImage) -> SignedImageProjection`
   and `seal_n4b(s7: S7AnchorCreateResult, capability: N4ASealCapability)
   -> SealResult` (plan lines 5197-5224). `seal_n4b` receives no image,
   projection, application, or projection token.
3. `SyntheticSignedImage` is frozen to eight byte fields and contains no
   superblob index or other application handle (plan lines 3632-3670). The
   frozen `SignedImageProjection` contains nine fields and likewise contains
   no executable-region or superblob-index member (plan lines 2721-2784).
   Therefore a seal cannot obtain the Task 9 S9 members from either frozen
   public type. Adding either field changes the FV8 shared interface.
4. The plan explicitly says the projection API is exact and that requirements
   and CMS preimages are omitted while only their lawful digests remain in
   `measurement_digests` (plan lines 6649-6651). The Task 9 contract requires
   exact projection paths, privacy elision, and an additive S9 seal without
   complete-app retention (plan lines 25249-25296).
5. The accepted Task 8 implementation creates the capability and registers
   only the measured five-field primitive, then returns the transient app as a
   separate `N4AProductionResult` field (`src/gate0/feasibility/macos_stage_b_evidence_boundary.py:285-310`).
   A private registry association of `capability -> transient_application`
   could preserve exact-instance lifecycle continuity, but it still carries
   no signed-image component bytes. The primitive has only S1 digest/octets
   and signer-entitlement digest/octets, so it cannot reconstruct the missing
   members.
6. The transient application cannot lawfully close the gap in this Goal:
   `_run_stage_b_build_process` is explicitly deferred and fails closed in
   `src/gate0/feasibility/macos_stage_b_evidence_boundary.py:209-218`.
   Reading/parsing an application from that handle would therefore require a
   new authorized build/output contract and a new source-to-projection
   mapping. It would also turn the private registry into a hidden selector for
   projection data, because no frozen API associates a `SyntheticSignedImage`
   call with the capability.

## Rejected apparent paths

- Storing the projection in the capability registry: `project_signed_image`
  has no capability argument, so a “latest projection” or ID-based lookup is
  a selector/alternate source and is not exact invocation continuity.
- Adding a projection or app field to `N4ASealCapability` or
  `N4AProductionResult`: FV8 manifest change; outside the narrow erratum.
- Extending `SyntheticSignedImage` or `SignedImageProjection` with
  `superblob_index` / executable bytes: same FV8 violation. The candidate
  implementation's `getattr(..., default)` and fabricated 52-byte fallback
  would be non-evidence and fails the contract.
- Recomputing S9 members from S7/S1/S2 or from the five-field primitive:
  the required source bytes are absent; this would violate the exact source
  and measured-provenance rules.
- Reading the deferred transient app during `seal_n4b`: no authorized build
  output exists in this Goal, and it adds an unmanifested source path.

## Required disposition

Keep `P-G0R-T9-PROJECTION-DATAFLOW` open/load-bearing and park Task 9 and its
descendants. Completion requires an explicit owner-approved interface/spec
amendment that defines the byte source and exact capability association (or a
new authorized task that supplies those bytes), followed by FV8 and TDD
updates. No Task 8 primitive or accepted Tasks 1-2 work needs to be reverted.
