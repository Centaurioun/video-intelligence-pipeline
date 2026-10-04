# Independent Review — H3-C03 Enumeration Authority

**Run/lane:** `run-20261005-h3-c03-enumeration-authority-design` / `review-h3-c03-enumeration-authority`
**Base:** `262bbe556ab60fafb8b269a59c65666fccf83df9`
**Head reviewed:** `c3693e97712988f4bdaa80b7cc4fddf75f9b8b0d`
**Status:** `NEEDS_WORK`

## Reviewed paths

- `docs/superpowers/specs/2026-10-05-h3-c03-source-scope-enumeration-authority-design.md`
- `docs/superpowers/plans/2026-10-05-h3-c03-source-scope-enumeration-authority-plan.md`

Brief current-artifact check: `src/vip_fvs/source_adapter.py` builds and loads a canonical non-empty manifest (including duplicate and digest checks), but has no source-scope completeness service. `src/gate0/policy.py` is revision-scoped and has no scope-enumeration purpose. Existing `src/vip_fvs/real_receipt.py` and `src/gate3/receipt.py` provide receipt/persisted-evidence patterns, not trusted scope enumeration or authenticated issuer resolution. This supports the design's `NOT_OBSERVED` inventory; no existing artifact found supplies the missing authority.

## Findings

### F1 — Blocker: exact scope and normal exhaustion do not establish a consistent source view

**Anchors:** design §§4.1, 4.4, 6, 8, 10; plan Tasks 2–6.

`source_scope_id` names a scope and `snapshot_revision_id` names the produced result, but neither is defined as an immutable scope-definition version nor as a source-side point-in-time view token. An adapter can enumerate while the underlying folder/catalog changes, report normal exhaustion, and produce a digest over a mixed-time set. The receipt then proves what the producer emitted, not that the result represents one complete view of the named scope. This affects populated and EMPTY equally.

**Action:** bind an immutable scope-definition/version and, where the source supports it, a source snapshot/view token (or equivalent stable generation) through policy decision, attempt, result artifact, receipt, and verifier expectations. Require the adapter to enumerate against that view. If it cannot provide a stable view or prove no relevant mutation during enumeration, completeness must be `NOT_OBSERVED` and no snapshot authority may issue; do not upgrade normal exhaustion alone to consistent-view completeness. Add mutation-during-scan and unsupported-snapshot-source cases to the future fail-closed matrix and plan oracles.

### F2 — Major: issuer and producer identity are asserted through a trusted store whose authentication mechanism is deferred

**Anchors:** design §§4.4, 5, 6, 9, 12; plan precondition 5 and Task 3.

The receipt check equates store-recorded `writer identity` to `receipt_issuer_ref`, and the policy decision carries `issuer_ref`; the design does not say how either identity is authenticated at write/issue time or how the producer process is prevented from selecting another accepted issuer identity. A matching string in mutable local metadata is not issuer proof. The document correctly bounds same-host store/release rewriting out of scope, but the store API, OS/process identity binding, permitted writer principals, and receipt-authority separation remain deferred to a successor contract. A trusted producer's `COMPLETE` label is also an attestation by that producer, not independent observation of source exhaustion.

**Action:** before calling this an independent authority, state the in-scope adversary and define the trusted-store write principal and issuance boundary concretely (or explicitly declare the trusted application process itself as the trust root and narrow the claim to process-local attestation). Specify that producer identity is resolved from execution context/registry, never selected from a request or self-declared record. Add forged writer metadata, producer-selected issuer, and compromised-producer disposition cases. The plan's owner approval gate is useful but does not itself close these design semantics.

### F3 — Major: registry and revocation freshness checks leave a use-time race/consistency contract open

**Anchors:** design §§5–7, especially §5 line 124 and §7; plan Tasks 3 and 5.

The design allows recomputing a mutable registry digest at each boundary or using a loaded snapshot plus an “unchanged-generation check,” and requires current revocation resolution. It does not define an atomic generation/read contract tying registry, revocation, receipt resolution, and snapshot admission together. A change between verification and admission can make the asserted use-time freshness stale. Plan tests mention drift/stale status but not mutation between resolution and use.

**Action:** define a stable read transaction/generation token (or immutable release-loaded registry plus atomic revocation generation snapshot) and require it remain current through admission; otherwise deny/retry. Add race-injection tests for registry/revocation change after resolution and before both build and reconciliation.

## Requested checks and dispositions

- **Self-attestation/trusted store:** bounded but under-specified; see F2. The receipt is a digest-sealed assertion whose authenticity depends on trusted writer provenance.
- **Scope/snapshot revision confusion and policy substitution:** explicit separation and exact equality are well handled (§§4.1, 4.3, 6, 10). F1 remains because neither identifier fixes the source view's temporal consistency.
- **Empty-means-failure:** explicit exhaustion, fatal diagnostics, and zero-count commitment are clearly distinguished (§§4.1–4.2, 8, 10); future plan includes failure injection.
- **Producer/issuer spoofing:** role checks and registry mapping are specified, but identity authentication and issuer selection boundary are not (§§4.4–5); F2.
- **Registry pin/drift:** exact pin and deny-on-drift are specified; atomic freshness at use is not; F3.
- **Caller resolver/clock/result injection:** service-owned composition root, trusted clock, and private ephemeral capability are well specified (§§4.5, 6); plan includes caller-injection tests.
- **Scope versus revision policy substitution:** explicitly denied by type/purpose/exact scope; no finding.
- **Expiry/revocation:** fields, half-open expiry interval, and no-cache re-resolution are specified (§§4.3, 7), subject to F3's atomic freshness gap.
- **Entry-set digest/count:** populated manifest digest and exact canonical EMPTY preimage/count rules are specified (§4.2); count is correctly described as corroborating, not completeness evidence.
- **Same artifact ID with changed bytes:** explicit mismatch rejection (§§4.4, 6, 10); plan includes changed-payload test.
- **Architecture sizing:** the design is extensive for a local-only trust boundary and has many linked authorities/record digests, but it does name separate responsibilities and bars PKI/network service. I do not find overbuilding alone a blocker; F2/F3 identify where complexity lacks operational semantics.
- **Core v1.0.2:** exact task-supplied bytes were unavailable in this checkout. Treat as `NOT_OBSERVED`; no substitution with earlier core evidence and no opinion on its exact wording.
- **Declined scope:** no implementation/schema/core/Atlas/controller changes reviewed or created. This review does not accept the design or authorize successor implementation.

## Remaining risk / limitation

This is a design/plan review plus a brief inspection of current relevant code, not runtime verification. The main unresolved correctness risk is whether the source can furnish a stable complete view; absent that guarantee, the receipt can certify a mixed or stale scope. Store authentication and freshness transaction mechanics also require concrete follow-on contracts. No tests were run because this change is documentation-only.
