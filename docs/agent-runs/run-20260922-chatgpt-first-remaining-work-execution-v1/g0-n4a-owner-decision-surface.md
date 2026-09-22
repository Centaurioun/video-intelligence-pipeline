# G0 N4a Architecture Review — Coordinator Verification and Owner Decision Surface

Date: 2026-09-22

## Verified review subject

- Review branch: `review/gate0-n4a-retention-architecture-v1@87397176cea1c33d0bf4b1a48743dde0f1f6b74e`
- Gate-0 controller base: `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Review branch is exactly one commit ahead of the controller base.
- The only changed path is:
  `docs/agent-runs/run-20260922-gate0-n4a-architecture-review-v1/n4a-retention-options.md`
- Canonical main remains `12e3b199591511f46c9e885008ad69237f462fb7`.
- No Revision-7 spec, implementation plan, controller state, source, tests, schema, or runtime file changed.

## Technical adjudication

The review correctly distinguishes three classes:

- **A:** technically viable dedicated retained N4a primitive node, but structurally heavier and contrary to the prior zero-new-node/A′ direction unless explicitly superseded.
- **B:** extend existing verifier-owned `S9/identity.json` with a minimal `n4a_boundary_primitive`; preserves node topology and gives later repository-only verification a content-addressed contemporaneous event measurement.
- **D1:** valid verification model, not a standalone storage architecture; it requires A or B as the durable home.

The review also correctly rejects:
- post-seal/output equivalence as proof of historical N4a input handoff;
- boolean/predicate result attestation as self-referential evidence;
- scratch/untracked paths;
- whole-app retention;
- producer-selected paths;
- capability token retention;
- duplicate S1/S2 bytes without verifier-owned event capture;
- silent weakening of P3a/P3b/P4.

## Recommended owner decision

Recommend **Option B using D1 semantics**:

- verifier measures the exact S1 bytes actually handed to the renderer and exact S2 bytes actually handed to the signer at N4a;
- retain only SHA-256 + octet count commitments in a closed `n4a_boundary_primitive` nested inside existing verifier-owned `S9/identity.json`;
- use parent `S7` as the exact retained preimage source for S1/S2/S3;
- add at least the `S9 ⟸ S1 / RECORDS_IDENTITY` dependency edge;
- keep the existing S9⟸S2 binding;
- preserve P3a/P3b/P4 truth conditions;
- revise Tier-1 rows 2 and 4 to distinguish entry-time capability enforcement from generation-specific/later repository-only re-verification;
- preserve privacy rules and complete-app prohibition;
- do not use S11 results as primitive evidence.

## Required authority if owner approves

A new durable owner/design ruling and a Revision-7 successor specification revision are required before the implementation plan may be edited further.

For the recommended option:
- new node: NO
- node-table amendment: S9 purpose/schema only
- edge-table change: YES
- schema change: YES
- P3a/P3b/P4 semantic weakening: NO
- Tier-1 rows 2/4 evidence-source/phase revision: YES
- privacy-rule widening: NO
- implementation authorization: NO
- build/sign runtime authorization: NO
- live Stage-B authorization: NO

## Owner decision requested

Accept or reject:

**G0-N4A-OPTION-B-D1** — absorb the privacy-minimal N4a event primitive into existing verifier-owned S9/identity.json, using verifier-measured SHA-256 + byte-count commitments over the exact S1 renderer handoff and exact S2 signer handoff, with later repository-only re-verification against parent S7 and explicit Tier-1 phase semantics.

No spec revision should begin until explicit owner approval is recorded.
