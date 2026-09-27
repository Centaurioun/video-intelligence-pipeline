# Task 9 data-flow feasibility review

Run/lane: `run-20260927-g0r/task9-dataflow-feasibility`

Base reviewed: `bdb0d89c07d2e44059599eae0b3b7c164a12e182`

Scope: review only. No product source, shared schema, or test files were changed.

## Disposition

**NO under the stated constraints.** A compliant N4A primitive plus exact §8.3
projection cannot reach `seal_n4b` without either an invocation-private binding
side channel keyed by the capability, a public/schema/call-signature change, or
forbidden reconstruction/recomputation. Directly reading the verifier-owned
transient application would be a lawful source in the eventual design, but the
frozen interfaces provide no route from that application to N4b.

## Evidence

1. The frozen public N4b signature is exactly
   `seal_n4b(s7: S7AnchorCreateResult, capability: N4ASealCapability) -> SealResult`
   (V7 plan lines 5210–5224). `N4AProductionResult` does contain separate
   `primitive`, `seal_capability`, and `transient_application` fields, but that
   result is not accepted by N4b (current shared type manifest lines 100–105).
   `N4ASealCapability` itself contains only generation/context/lifecycle/
   registration tokens (line 100); it carries neither the primitive nor an
   application reference.

2. The frozen primitive is closed to five fields and explicitly forbids a
   capability token, path, sixth field, or alternate source (spec blob
   `21e651503bff6dc2b369ad45923d16a3af8adf1c`, §8.2 lines 767–788). N4b must
   serialize the measured values once; it may not recompute them from S7 or
   obtain them from a cached/prior handle. S7 only contains prebuild S1–S4, so
   its bytes can at most produce an equal-value recomputation, not the N4a
   measurement return.

3. The verifier-owned transient app is the correct eventual source for the
   projection: `N4ATransientApplication` has a verifier-derived subject path
   (shared type line 101), and N5 is explicitly bound to that current N4a
   transient subject (frozen spec §8.3/N5 contract). However, neither the
   capability nor the frozen N4b argument exposes that application. Adding an
   app/primitive field to the capability or passing the `N4AProductionResult`
   would alter the frozen schema/signature. Looking up the application and
   primitive through the mutable `id(capability)` registry is precisely the
   id-keyed invocation side channel excluded by this review question; it is not
   direct data flow through the frozen contract.

4. The required projection is not only the eight fields currently visible in
   `SignedImageProjection` (shared type line 104). §8.3 requires byte-exact
   executable code region, Info.plist, CodeResources, superblob structural
   index, CodeDirectory, Entitlements, DER-Entitlements, and identity.json
   (frozen spec lines 790–828). The frozen `SignedImageProjection` has no
   executable-region, superblob-index, or identity-manifest member. The
   separate synthetic fixture manifest includes `executable_region`, but the
   fixture is test-only and has no app/projection handoff to production N4b.
   Storing these missing bytes in `measurement_digests`, a module global, an
   object-id map, or test-only state would either change the field semantics or
   violate the excluded side-channel constraint.

5. The task plan confirms the split: `project_signed_image(image:
   SyntheticSignedImage) -> SignedImageProjection` and `seal_n4b(s7,
   capability)` are separate public callables (V7 plan lines 5197–5224), while
   the minimal implementation must build the projection and seal B from the
   N4a handoff (lines 25249–25296). A test that separately constructs a
   synthetic projection can prove projection logic, but cannot prove the
   production N4a-to-N4b origin/data flow.

## Consequence

Task 9 remains blocked by a contract/interface mismatch, not by a missing
filesystem read. A lawful continuation needs a separately authorized
spec/plan/interface amendment that chooses one explicit data-flow design, such
as (a) an approved opaque capability carrying the measured primitive and a
verifier-owned projection source, with its exact schema recorded, or (b) an
approved N4b input contract that receives the exact N4A result/application.
Until then, do not accept Task 9 on the basis of synthetic tests, global or
id-keyed projection maps, primitive recomputation from S1/S2, or a caller/path
selector. No Pilot/live/model/protected-media/Gate-promotion authority is
implied by this review.

