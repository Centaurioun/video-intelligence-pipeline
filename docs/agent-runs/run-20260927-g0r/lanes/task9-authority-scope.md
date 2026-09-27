# Task 9 authority-scope review

Run/lane: `run-20260927-g0r/task9-authority-scope`
Base/head reviewed: `bdb0d89c07d2e44059599eae0b3b7c164a12e182`
Mode: read-only review; no product, test, schema, or configuration edits.

## Verdict

The narrow v1.1.1 erratum does not authorize any of the proposed Task 9
interface/schema changes. It changes only the discovery-authorization /
processing-policy boundary and directly dependent policy-decision envelope
interfaces. The overlay explicitly preserves the 13-file inventory and all
unrelated Gate-0 architecture (`docs/implementation-spec-v1.1.1-erratum.md:5-15`).
The repository authorization likewise limits implementation to the
plan-bounded local/synthetic T00-T11 surface and says unrelated architecture
changes require separate explicit approval (`AGENTS.md:45-53`).

## Frozen Task 9 evidence

The immutable V7 plan is
`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md`
with blob `aad90adfedd616eee25b8302ce4f937130462bd6`; its Task 9 owns exactly
the two new implementation modules and their two tests (V7 lines 25249-25257).
Its required public calls are `project_signed_image(image) ->
SignedImageProjection` and `seal_n4b(s7, capability) -> SealResult` (V7
lines 5197-5223), matching the frozen interface manifest at
`tests/gate0/unit/evidence_dag_interface_manifest.py:1037-1104,3492-3537`.

The frozen `SignedImageProjection` has exactly nine fields: the five retained
byte blobs, optional Requirements/CMS bytes, measurement digests, and special
slot state (`tests/gate0/unit/evidence_dag_interface_manifest.py:1037-1077`).
The frozen `SyntheticSignedImage` has exactly eight fixture fields, including
`executable_region` but no superblob-index or identity field
(`.../evidence_dag_interface_manifest.py:1948-1984`). The V7 plan also says
the projection callable/signatures are exact and that Requirements/CMS are
elided while their digests remain in `measurement_digests`
(`V7:6649-6653`).

## Scope classification

* **Adding executable-region, superblob-index, or identity members to
  `SignedImageProjection`: OUTSIDE current authority.** This changes a frozen
  dataclass and the FV8 interface manifest, and is not a policy-decision
  envelope or discovery-authorization dependency. It requires a separately
  approved V7 plan/spec/interface amendment.
* **Revising `SyntheticSignedImage` with new fields: OUTSIDE current
  authority.** It changes a frozen test fixture manifest and the fixture
  contract; the erratum does not address signed-image projection or fixture
  shape.
* **Adding a projection argument to `seal_n4b`: OUTSIDE current authority.**
  It breaks the exact two-argument public callable and the frozen Task 9 RED
  example (`V7:25261-25264`), requiring an explicit contract amendment.
* **Adding a capability-to-projection association: CONDITIONAL, but only as
  a private implementation detail if it preserves the exact public interface,
  exact-instance provenance, and no caller selector/recomputation.** The V7
  plan explicitly preserves exact-instance handles and lifecycle/registration
  validation (`V7:76-84,6640`), and the N4a production result already carries
  both the measured primitive and the seal capability (`V7:2697-2716`). A
  capability-keyed, invocation-private binding can therefore be a narrow
  implementation mechanism for the existing interface, but it is not an
  authorization for changing the frozen dataclass/manifest or introducing a
  public side channel. It must be rejected if it permits caller-selected
  projections, recomputation from S1/S2, stale/copy capability use, or retained
  complete-app bytes.

## Disposition

Task 9 may continue only within the existing V7 four-path write packet and
frozen signatures. If the existing interfaces cannot carry the required
projection bytes and provenance without a frozen schema/signature change or
an unsafe side channel, record a durable load-bearing Problem and park Task 9
and its dependents. Do not silently widen the v1.1.1 erratum or alter the
shared manifest.

