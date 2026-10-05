# Owner Decision Checklist — Processor Binding Digest v1

**Status:** pending owner/design authority review
**Proposal:** `h3-b05-processor-binding.v1`
**Effect of this checklist:** decisions below do not become effective until captured in the appropriate approved, versioned contract.

## Decisions requested

- [ ] Approve the separation of `processor_binding_digest` from the existing six-file `processor_digest` and `preprocessor_config.json`-byte `image_preprocessing_digest`; require equality cross-checks without redefining either.
- [ ] Approve the proposed model/revision, configured/runtime class, complete tokenizer-call, image-call, feature-interface, and implementation-code field groups in `schema.proposal.json`, or return an exact revised field set.
- [ ] Decide whether runtime/library identity belongs in `processor_binding_digest` or a separate mandatory frozen runtime binding. This proposal places narrowly scoped compatibility identifiers here and requires code digests for behavior-bearing dependencies.
- [ ] Approve or replace the major/minor runtime-line policy for Python, Transformers, Torch, Pillow, Tokenizers, and SentencePiece; confirm that exact patch versions and full OS/host details are evidence only where implementation digests close over behavior.
- [ ] Approve the required implementation digest closure: adapter, preprocessing, normalization/postprocessing, Transformers processor/image processor/tokenizer implementation, Tokenizers, SentencePiece, Pillow transformation, and Torch tensor conversion. Define how dynamically loaded/native code is included and how a complete file set is established.
- [ ] Confirm optional-component representation (`PRESENT` plus digest or explicit `ABSENT`/`NOT_APPLICABLE`); prohibit omission and ambiguous nulls.
- [ ] Confirm output semantics placement: dimension, final dtype, and normalization descriptor remain in SemanticSpace; observed output values/shapes/repeatability remain external candidate-specific smoke evidence; code digest for normalization remains in processor binding.
- [ ] Approve or replace the proposed canonicalization and domain-separated digest formula. The formula remains proposed and must not be computed for candidate 224 under the current task.
- [ ] Decide the evidence sufficiency route for candidate 224: whether preserved immutable package/source artifacts can establish missing implementation digests without a model rerun, or whether new candidate-specific execution evidence is required under a separate authorization.
- [ ] Confirm that the T1 PROCESSOR_BINDING gate remains `STILL_VERIFIED`; this proposal does not reopen it or alter candidate admission.

## Required follow-on after decisions

If approved, issue a separately versioned candidate-identity/T1 contract amendment that normatively adopts the exact schema, null/absence rules, cross-checks, digest byte formula, implementation closure, and version policy. Then assess immutable evidence completeness under that approved contract. Any implementation plan, test/golden-vector generation, or candidate digest computation requires separate task authority. No T1 gate status should change solely because a future identity binding is introduced.

## Preserved rejected alternatives

- Hash all machine/environment/version/evidence details: rejected for irrelevant churn and inclusion of mutable/non-semantic bookkeeping.
- Hash invocation settings alone: rejected because code/library drift can preserve kwargs while changing behavior.
- Reuse `processor_digest`: rejected because its existing six-asset projection does not include runtime class, calls, or implementation behavior.

## Reconsideration triggers

Reconsider v1 if implementation digests cannot close over behavior-bearing native/dynamic code, package version lines fail to predict compatibility, a materially different class/call path is adopted, preprocessing semantics move between components, or SemanticSpace/Manifest contracts assign runtime identity elsewhere. Resolve by an explicit versioned amendment; do not reinterpret v1 silently.
