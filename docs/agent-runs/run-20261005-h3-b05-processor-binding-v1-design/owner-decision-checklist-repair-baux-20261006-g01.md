# Owner Decision Checklist — Processor Binding v2 Repair Proposal

**Status:** pending owner/design review
**Proposal:** `h3-b05-processor-binding.v2-proposal`
**Effect:** none of these choices is adopted by this checklist. Historical v1 files remain unchanged.

## PB-01: implementation closure and fallback

- [ ] Approve or replace the component inventory and explicit treatment of repository code, Transformers processor/image processor/tokenizer, Tokenizers, SentencePiece, Pillow, NumPy, Torch, and torchvision.
- [ ] Approve or replace the capture rule for loaded Python and native artifacts, transitive shared libraries, dynamic dispatch, runtime executables, exact byte hashes, and binding to the exact execution.
- [ ] Decide the `runtime_processor_tokenizer_implementation` projection's canonical source and exact equality of `name`, `version`, `revision`, and `implementation_digest` to its selected component record.
- [ ] Approve or replace the normative fail-closed fallback: exact version plus distribution/build identity only when authenticated to the execution; no major/minor or single-run compatibility inference; missing authentication means no admissible binding.
- [ ] Decide whether existing immutable Gen3 artifacts can establish the future closure without model execution. Gen3 remains sufficient for T1 regardless of this future decision.

## PB-02: nulls and parsing

- [ ] Approve or replace each conditional rule for enabled/disabled truncation, resize, crop, padding, rescale, and normalization.
- [ ] Approve the meanings of effective value, JSON `null`, and `NOT_APPLICABLE`; specify whether any further call argument needs an explicit conditional.
- [ ] Approve strict raw UTF-8 parsing that rejects duplicate keys at every level and rejects NaN/Infinity before schema validation and canonicalization.
- [ ] Approve order: parse strictly, validate the closed schema/conditional invariants, materialize approved defaults, cross-check authority projections, then canonicalize.

## PB-03: identity placement and cross-checks

- [ ] Approve or replace `subject_identity.processor_binding_digest` as a distinct subject-level input, matching the exact G03 candidate memo at `e3a6612e2c7d99749350c49f8d75b45a6dbc2bfa` only if separately reviewed/adopted.
- [ ] Require equality checks against Manifest-v2 `runtime_processor_tokenizer_implementation`, `processor_digest`, and `image_preprocessing_digest`, without aliasing or redefining those projections.
- [ ] Confirm SemanticSpace remains the source for dimension, final output dtype, and final normalization settings; smoke/output results remain evidence outside identity.
- [ ] Explicitly decide G03 purpose/final-identity/T3 questions in its own review/adoption path; this packet does not settle them.

## Remaining contract decisions

- [ ] Approve or replace exact fields, version, canonical JSON behavior, digest domain, and digest algorithm; no formula is approved by this proposal.
- [ ] Decide the compatible T1/Manifest-v2/SemanticSpace authority changes required before implementation.
- [ ] Issue separate authority for implementation, tests/golden vectors, candidate evidence reconstruction, digesting, T4, or T5. This proposal authorizes none of these.
