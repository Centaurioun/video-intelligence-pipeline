# Gate-0 N4a Option B+D1 — Owner Approval Record

Date: 2026-09-22

## Explicit owner authorization

The owner explicitly approved:

> G0-N4A-OPTION-B-D1’i onaylıyorum. Revision-7 successor specification revision hazırlanabilir.

## Authorized design decision

Approved architecture candidate:

`G0-N4A-OPTION-B-D1`

Meaning:

- retain the N4a boundary primitive inside existing verifier-owned `S9/identity.json`;
- retain only verifier-measured SHA-256 + byte-count commitments for:
  - the exact S1 renderer handoff;
  - the exact S2 signer-entitlement handoff;
- use parent `S7` as the durable exact-preimage source for S1/S2/S3;
- add the required S9-to-S1 dependency relation;
- preserve P3a/P3b/P4 truth conditions;
- revise Tier-1 rows 2 and 4 to distinguish entry-time capability enforcement from generation-specific / later repository-only re-verification;
- preserve existing privacy rules and the complete-signed-app retention prohibition;
- later repository-only verification must recompute from retained primitive evidence rather than trust S11 predicate results.

## Authority granted now

This owner act authorizes preparation of a **Revision-7 successor specification revision** implementing the approved B+D1 architecture at specification/design level.

It also authorizes creation of the corresponding durable successor design-ruling record needed by that specification revision.

## Authority NOT granted

This approval does **not** authorize:

- Gate-0 implementation;
- modification of the current implementation plan before the successor spec is independently reviewed and owner-approved;
- actual target-Mac build/sign execution;
- Generation-B execution;
- live Stage-B execution;
- provider/model calls;
- dependency/model downloads;
- protected/archive media processing;
- runtime policy approval;
- Gate promotion;
- canonical-main integration;
- destructive Git operations.

## Verified authority subjects

- Gate-0 controller: `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Certified Revision-7 spec: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- Revision-7 spec blob: `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`
- N4a architecture review: `review/gate0-n4a-retention-architecture-v1@87397176cea1c33d0bf4b1a48743dde0f1f6b74e`
- Coordinator owner-decision surface: `planning/chatgpt-first-remaining-work-v1@1a96a956428651beb82d79aee3cd8ba1c35c7b7f`

The successor specification revision must preserve all Revision-7 authority and safety boundaries except for the explicitly owner-approved B+D1 design delta above.
