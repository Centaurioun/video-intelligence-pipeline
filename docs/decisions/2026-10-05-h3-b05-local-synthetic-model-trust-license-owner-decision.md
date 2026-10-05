# H3-B05 Local Synthetic Model Trust and License Owner Decision

**Decision ID:** `H3-B05-LOCAL-SYNTHETIC-MODEL-TRUST-LICENSE-2026-10-05`
**Status:** `APPROVED_BOUNDED_PROJECT_EVIDENCE_POLICY`
**Design authority:** `docs/superpowers/specs/2026-10-05-h3-b05-public-model-source-trust-license-design.md` at approved Design HEAD `232989409126152fb076e9516b01be693607353f` (spec introduced by `99bac3810f88e521574a9a37c9644183e02bbc11`)
**Scope:** evidence/authority policy for admission of an already-present public model candidate to a local synthetic benchmark only. This is not a legal conclusion.

## Owner decision

Adopt source trust model **B + D** for `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION`. Model B evidence may combine an official platform repository identity, exact immutable revision, revision-bound retained metadata, retained acquisition receipt/chain of custody, and exact artifact byte hashes. Model D is an explicit, immutable, candidate-specific owner trust-root decision binding the platform, exact repository, exact revision, artifact identity/digests, evidence references, and permitted use scope.

This combination establishes a bounded project evidence basis. It does not claim cryptographic publisher attestation, publisher intent, legal rights, benignness, or a general platform guarantee. C, independent publisher-controlled corroboration, is optional supporting evidence when available. A, verifiable signed publisher release, is optional higher assurance and may become mandatory only under a separately approved higher-risk policy.

## Scope and authority limits

The trust-root decision must be immutable and candidate-specific. It does not extend to other repositories, revisions, future models, production deployment, or redistribution. For the present bounded scope, record:

| Authority | Required value |
|---|---|
| Purpose | `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION` |
| Download/acquisition of absent bytes | `false` (decision is for already-present bytes) |
| Protected media | `false` |
| Deployment | `false` |
| Redistribution | `false` |

The trust-root record must bind at least: decision ID and owner/time; platform host; canonical repository; exact immutable revision; exact model identity and artifact/semantic digests; source metadata, acquisition receipt and file-manifest evidence references/digests; permitted purpose; the four authority values above; platform and account compromise assumptions; validity/review status; revocation and supersession links. Revocation or review triggers include credible platform/account compromise, ownership transfer, identity/revision/metadata/byte mismatch, a material terms change, source dispute/takedown, invalidated corroboration, or evidence that the receipt is incomplete or misbound. Revocation is scoped to the record, blocks future admissions under it, preserves bytes and evidence, and never silently edits/deletes the prior decision. A successor record supersedes by explicit immutable reference.

This decision approves the trust model, not a trust root for the 224 candidate. Its exact candidate record remains a planned artifact and must not be backfilled as though already approved.

## License/use scope decision

For local synthetic benchmark execution, the evidence/disposition record must keep separate:

- observed terms and license evidence, with source/revision/date, covered paths/components and content digests;
- unresolved evidence and explicit `NOT_OBSERVED` items;
- owner disposition for this exact local synthetic purpose;
- known restrictions and applicable execution/use/output conditions;
- required notices, attribution or other obligations and their fulfillment state;
- training-data provenance/terms status;
- runtime dependencies, model/runtime assets, tokenizer assets, and implementation/code actually used.

Evidence is required for applicable model-artifact terms; runtime assets/tokenizer terms; implementation/code terms where code is copied, installed, or executed; runtime dependency licenses; and required notices/restrictions. A model-card identifier or badge alone is not clearance. A license label such as `Apache-2.0` is never a magic global clearance and does not imply that all artifact files, assets, code, or dependencies are covered.

Unknown or incomplete training-data provenance/terms alone are **not** an automatic blocker for this local synthetic scope. They block only where an applicable known restriction prohibits the proposed use or governing policy explicitly requires the missing evidence. Preserve unknowns as `NOT_OBSERVED`; do not treat absence as permission. This is a project evidence/authority rule, not legal advice.

Production deployment and redistribution each require fresh, stricter scope-specific evidence review and a new owner disposition. Neither this trust decision nor any local-scope license disposition is sufficient for those uses.

## 224 case boundary

Planning reference: `google/siglip-base-patch16-224` at `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`. Existing repository evidence includes historical immutable acquisition records, historical exact artifact digests, model-card evidence, retained Big Vision license bytes/digest, license-integrity reconciliation, and a prior narrow use-authority record. Those remain evidence inputs only. This decision does **not** make the final 224 source-trust, license/use, byte-admission, processor, manifest, or candidate-admission decision; it does not authorize download, model loading/execution, external lookup, or benchmark execution.

## Independent blocker handling

Source trust, license/use, processor binding, and manifest-v2/closed-byte-set status remain distinct gates. Each may close or remain blocked independently, with its own evidence and state. Final candidate admission is an aggregation over those independently verified states; closing one gate must neither set nor imply another gate's state.

## Implementation authority

The companion plan may implement the B+D and local-scope license evidence policy, records, and fail-closed verifier wiring for local synthetic candidate admission only. It does not authorize an admission override, Atlas/controller mutation, acquisition/download, external lookup, model execution, protected-media use, production deployment, redistribution, or later-gate work. Any broader policy or authority change needs a separate owner decision.
