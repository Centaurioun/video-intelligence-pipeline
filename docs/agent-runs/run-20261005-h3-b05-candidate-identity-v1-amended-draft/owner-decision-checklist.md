# Owner Decision Checklist — H3-B05 Candidate Identity v1

**Status:** `DRAFT_BLOCKED_ON_UNRESOLVED_ARCHITECTURE`
**No item below is marked approved.** The attached schema and contract text are proposals only.

## Proposed decisions for owner review

- [ ] Approve the identity boundary: frozen artifact/semantic/runtime identity, with `purpose` outside the hash.
- [ ] Approve the exact payload member list in `amended-contract-draft.md`, including `processor_binding_digest` and excluding `space_id`, complete-manifest digest, transformation-manifest digest, authority/provenance, publication/network metadata, and outcomes.
- [ ] Approve the exact semantic-space cross-check: recompute `space_id` from the nine governed fields and require equality with the separately observed value before identity construction.
- [ ] Approve the v1 single-runtime-weight policy and refusal `MULTI_WEIGHT_SEMANTIC_IDENTITY_UNSUPPORTED` when `raw_weights_content_sha256` is null.
- [ ] Approve the exact domain-separated serialization rule: existing canonical JSON UTF-8 bytes preceded by ASCII `h3-b05:candidate-identity:v1` and one literal NUL byte, with lowercase SHA-256 output.
- [ ] Approve the stated SHOULD-change / SHOULD-not-change semantics and the preserved rejection rationale for alternatives.
- [ ] Direct an explicit versioned amendment to T1, related gate/trust/license/owner schema references, and the applicable T4 implementation plan before any T4 construction work.

## Unresolved prerequisites that block a complete contract

- [ ] **External required dependency — `PROCESSOR_BINDING_DIGEST_CONTRACT`.** A separately authorized contract must define the exact closed processor-binding payload, field types, canonicalization, domain/version prefix, digest formula, provenance/evidence source, and validation rules. The current review indicates processor class/identity/revision, tokenizer identity/revision, invocation arguments, preprocessing implementation/code identity, and candidate-affecting settings are not all bound by the existing asset/config digests.
- [ ] Decide whether frozen runtime and library versions belong inside that processor-binding projection or in another separately required identity binding. They cannot remain unbound if the benchmark freezes them.
- [ ] Establish complete observed processor-binding evidence. A non-null digest string alone does not prove a correct or complete binding.
- [ ] Point the adopted `text_preprocessing_contract`, `dtype`, and `normalization` constraints to exact governed vocabularies or constants. The proposal schema deliberately uses nonempty strings because this packet does not establish their normative values.
- [ ] Confirm the exact Manifest-v2 field-to-projection mapping and verification authority for each included digest; ensure transformation-manifest and full-manifest digests remain independently checked by their own gate despite exclusion here.
- [ ] Freeze refusal-code vocabulary and behavior for all invalid/missing/unobserved preconditions, not only the proposed multi-weight failure.
- [ ] Define T1 record compatibility and migration: every gate result, trust record, license disposition, owner disposition, and aggregate request must carry the same candidate hash and exact separately bound purpose.
- [ ] After approval only, add independent byte-level golden vectors and validation tests as T4 implementation obligations. This packet deliberately creates no vector and computes no candidate digest.

## Owner disposition

- [ ] Approve the amended identity direction, subject to the listed external dependency and follow-up contract work.
- [ ] Request changes (record exact field/semantic changes before any contract adoption).
- [ ] Decline this proposal.

**Current disposition:** `PENDING_OWNER_DECISION`
**Current architecture status:** `DRAFT_BLOCKED_ON_UNRESOLVED_ARCHITECTURE` because the required processor-binding digest contract and associated runtime-version scope remain undefined.
