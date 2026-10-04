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

## Final review — 2026-10-05

**Base:** `262bbe556ab60fafb8b269a59c65666fccf83df9`
**Head reviewed:** `d4d304562c9891efb9c54f6d3852124ce7720c83`
**Status:** `NEEDS_WORK`

### Finding

🔴 **F1 remains open — source-view authorization is not bound end-to-end.**

**Anchors:** design §§4.1, 4.3, 4.4, 6; plan Tasks 2, 4, 5.

The revision now defines immutable scope-definition and source-view digests, requires stable-view enumeration, binds both values into the attempt, artifact, and receipt, and fails closed when a stable view is unavailable. However, `ScopePolicyDecision` contains `source_scope_id` and `scope_definition_digest` but no source-view reference/digest, so its ALLOW does not authorize the exact enumerated view as requested. The verifier signature likewise takes expected scope ID, revision, entry-set digest, and count, but not expected scope-definition digest or source-view ref/digest. It compares linked records internally, but cannot enforce the caller/service’s expected view tuple. A receipt and its internally consistent records could therefore refer to a different stable view than the one selected for the requested operation.

**Required correction:** bind the exact source-view reference/digest into the policy authorization (or define an equally explicit policy-issued authorization that is cryptographically/transactionally tied to that exact view), carry scope-definition and source-view expectations through the verifier and service admission contract, and add mismatch or replay oracles for a different view under the same scope definition. Preserve `NOT_OBSERVED` and no receipt where no stable view can be obtained.

### Initial finding dispositions

- **F1:** Not resolved; narrowed by stable-view fields and fail-closed behavior, but the policy and verifier expectation gaps above remain load-bearing.
- **F2:** Resolved at this design level. The revised trust boundary names the reviewed release/composition root, in-scope caller/artifact threats, trusted-store writer principal enforcement, execution-derived producer identity, separate receipt authority, and out-of-scope trusted-principal compromise. It also requires `NOT_OBSERVED`/deny if deployment cannot enforce the principal boundary. This remains a bounded local process attestation, not cryptographic independence from the trusted application.
- **F3:** Resolved at this design level. A serializable authority snapshot, monotonic generation, atomic compare-and-admit, and before/after admission revocation semantics provide a testable freshness linearization; inability to provide it fails closed. Plan oracles cover mutation after resolution before build and reconciliation admission.

### Requirement check

- Source-authority inventory classifications are present and scoped to suitability for this C03 proof.
- Attempt fields and terminal/exhaustion/error semantics are explicit, including immutable terminal attempts and no implicit completion.
- Populated digest preserves the existing manifest preimage; EMPTY gives its exact canonical JSON preimage and SHA-256. Scope fields are separately bound, though policy lacks the view binding noted in F1.
- Scope-policy purpose, exact scope/definition, decision, issuer, expiry, revocation reference, and configuration digest are defined.
- Durable receipt, trusted-store provenance boundary, C03-specific artifact envelope, and verifier/service boundary are specified without widening Gate-0.
- Producer implementation/configuration registration, issuer roles, registry digest pin, revocation/effective-at-use checks, and caller-injection rejection are specified.
- Populated and EMPTY share the same proof path; no empty manifest is introduced. The fail-closed matrix is broad and covers the listed spoofing, mismatch, freshness, and source-view cases, subject to F1’s missing expected-view/policy binding.
- No product implementation, schema, Frozen Core, Atlas, or controller changes are included in the reviewed change.
- Exact task-supplied C03 core v1.0.2 bytes remain `NOT_OBSERVED`; no prior version was substituted.

### Declined scope and limits

No implementation, schema, core, Atlas, or controller review/change was performed. No tests were run because the reviewed delta is documentation-only. This review does not authorize implementation or constitute acceptance. The design remains bounded by its trusted local application/store principal and honest registered producer/source adapter assumptions.

## Final review — 2026-10-05 (independent review 2)

**Run/lane:** `run-20261005-h3-c03-enumeration-authority-design` / `final-review-2-h3-c03-enumeration-authority`
**Base:** `262bbe556ab60fafb8b269a59c65666fccf83df9`
**Head reviewed:** `5d22911bdefeef515adbc0625e4f9f8787f13dac`
**Status:** `READY`

### Disposition

The full base-to-head design and plan revision resolves the prior load-bearing source-view authorization finding. No remaining load-bearing inconsistency was found for this design-only contract. This is a review disposition, not implementation or successor-contract approval.

- **Policy/view authorization and sequencing:** design §4.3 makes `source_view_ref` and `source_view_digest` required paired fields in `ScopePolicyDecision`, alongside exact scope and definition. It explicitly requires acquiring the stable view first and durably issuing/resolving the view-bound ALLOW before member enumeration. Plan Task 4 independently asserts no members are enumerated before that decision.
- **End-to-end expected tuple:** design §6 includes expected definition digest and source-view ref/digest in `verify_source_scope_enumeration(...)`; verification requires equality across policy, attempt, artifact, receipt, registry evidence, and caller-expected tuple. The successor snapshot envelope is explicitly required to carry `scope_definition_digest`, `source_view_ref`, and `source_view_digest` for both variants and use-time re-verification. Plan Task 7 covers mismatch at each link.
- **Artifact binding:** design §4.1.1 lists the closed result-artifact body fields, including attempt, scope, definition, view ref/digest, revision, status, count, entry-set digest, producer/configuration, and policy decision ref/digest. The envelope binds body digest, artifact type/schema, and producer attempt. Verifier step 2 requires all listed fields and their binding; a digest alone is not treated as issuer authentication.
- **No stable view / mutable source:** design §4.1, §9 and matrix §10, plus plan constraints/Tasks 4–5, deny COMPLETE/receipt/snapshot authority and retain completeness as `NOT_OBSERVED` when a stable view or equivalent no-mutation guarantee is unavailable. Mutation during scan is explicitly covered. The assurance remains appropriately limited to the accepted producer against its bound stable view; a compromised producer or dishonest adapter is outside the stated trust boundary.
- **Identity and freshness:** execution-derived producer identity, store-authenticated receipt issuer principal, distinct policy issuer, and denial when deployment cannot enforce the trusted principal boundary are explicit. Registry/revocation state is read at one serializable monotonic authority generation and compare-and-admitted immediately before use; a changed generation forces re-resolution/denial.
- **Inventory and case coverage:** the current-authority inventory preserves assertion-level classifications and gaps. The fail-closed matrix covers source-view, policy, identity, replay, mutation, revocation/generation race, and empty-after-error cases; the plan maps rows to future focused tests.
- **Accepted populated/EMPTY contract:** the exact existing populated `MultiSourceManifest.manifest_digest` preimage and non-empty invariant remain unchanged. EMPTY uses only the fixed canonical zero-entry commitment, with no empty `MultiSourceManifest` constructed. Both variants use the same proof path.
- **Exact C03 v1.0.2:** remains `NOT_OBSERVED`; no fallback to earlier core evidence was used.
- **Scope:** no implementation, schema, core, Atlas, controller, tests, or product changes were made or authorized by this review. No tests were run for this documentation-only review.

### Remaining limits

The design intentionally does not independently observe source membership. Its `COMPLETE` claim depends on the trusted registered producer and stable-view adapter operating correctly. Same-principal compromise, trusted release/store rewrite, compromised producer, and dishonest adapter remain outside its guarantee, as stated in the design. Those bounds are internally consistent with the proposed local process trust model.
