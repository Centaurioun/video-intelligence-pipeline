# Independent Review: B05 Layered Candidate Identity Proposal (G03)

**Task:** `B-AUX-B05-IDENTITY-LAYERED-DESIGN-REVIEW-20261006-G03`
**Worker mode:** `PEER_THREAD`
**Routing:** requested `gpt-6-luna` / `medium`; observed `NOT_OBSERVED` / `NOT_OBSERVED`
**Disposition:** `APPROVE_WITH_AMENDMENTS`

## Scope and provenance

Reviewed the exact proposal memo at `e3a6612e2c7d99749350c49f8d75b45a6dbc2bfa` / tree `a11baa773a79ab225d2483e4eac3c3825f0fca11` and the G03 writer receipt at base `35251d767c92c29608301870142ec9d15e10b0e1` / tree `170c2e4cdc6f49fb6aa2d95fd830e8872af27409`. The review packet was read at B-AUX coordination HEAD `2ef562b59631fc58de0cf7f29baf5c82fd33fe06`. The memo blob is identical in the candidate and base; `git diff --check` on the specified subject range passed. The exact T3 v1 schema, G02 proposal/review, approved T1/benchmark authority, owner decision, processor Gen3 evidence, T5 identity-impact preflight, and cited B-AUX/F4R authority refs were inspected at their specified immutable commits.

This review changes only this memo and its unique terminal receipt. No candidate, product, test, schema, implementation, owner-authority, Atlas, contract-registry, main, or area-coordination files were changed.

## Findings

### [P2] Owner packet omits a direct conflict with the prior identity recommendation

G03 proposes that final admission identity hash both the exact purpose and the subject digest. The subject object also includes `space_id`, so those values are transitively identity-bound. However, the cited T5 identity-impact preflight (`b7e08d26d88218788c4cefa38ec97f35efad5a15`, `.../preflight.md`, `IDENTITY_FIELD_SEPARATION`) recommends excluding purpose and `space_id` from candidate identity and checking purpose adjacent across records. G03 states that the composite identity is unsettled and asks the owner to decide payload fields, but does not identify this specific conflict in its owner decision packet.

**Amendment:** state this disagreement explicitly in the owner packet and ask whether purpose and `space_id` are direct/transitive identity inputs or adjacent equality checks. Treat the T5 review as a recommendation, not authority; no consumed contract settles this choice. The same owner decision should confirm treatment of the remaining inherited subject fields if they conflict with that recommendation. This finding does not invalidate the non-circular graph, but the omission prevents an informed owner decision on identity semantics.

## G02 finding closure

- **G02 P1, embedded T3 owner-disposition cycle: resolved in proposal, adoption pending.** The current integrated `h3-b05-license-disposition.v1` schema at `2ed1f1446987142a3fec6690f5ecc6a60cee6825` requires an embedded `owner_disposition` containing `candidate_identity_sha256` and exact purpose. G03 accurately identifies that field placement and proposes a new T3 v2 evidence/disposition record without final identity or owner attestation, followed by a separate immutable owner attestation referencing the exact license-record digest and binding final identity plus purpose. The predecessor records bind subject plus purpose; final identity hashes their exact record bytes/digests; no predecessor contains final identity. Thus the proposed graph removes the cycle without reinterpreting or mutating v1. Whether the exact digest must include the moved owner attestation is an explicit owner decision in G03; this reviewer cannot infer approval of the split or of that interpretation from the existing policy.
- **G02 P2, explicit G01-to-G02 delta: resolved.** G03 directly contrasts G01's evidence aggregate, G02's subject/final split with the unresolved embedded-owner cycle, and G03's proposed versioned two-record split.
- **G02 P2, trailing whitespace: resolved.** No whitespace errors were reported by `git diff --check` on the exact candidate range.
- **Owner boundary: preserved.** The proposal repeatedly marks new schemas and formulas as proposed, preserves v1 as historical, leaves candidate 224 identity uncomputed and admission unmade, and keeps T5 locked pending authority and separate execution authorization.

## Technical review

The proposed dependency order is non-circular: freeze and hash subject inputs; finalize immutable trust and license evidence/disposition records against subject and purpose; digest their exact canonical bytes; hash a final identity object containing those digests, subject, and purpose; then create an owner attestation and four independent gate results against that final identity and purpose. Gate outcomes, aggregation, and owner attestation stay outside the identity payload. The described cross-checks require matching the record digests and their subject/purpose back-references and checking that the owner attestation's final identity, purpose, and license digest match the final identity and exact referenced record. A record correction therefore creates a new digest and downstream identity rather than mutating bytes in place.

The G03 core digest claim is valid only under the proposed meaning: the exact bytes of the new v2 license evidence/disposition record, excluding the later owner attestation, are what final identity hashes. The current v1 record combines those concepts, so this is a versioned interface and meaning change. The owner must decide whether that still satisfies “exact license disposition record digest”; if the owner requires the existing combined record's entire bytes, the proposed arrangement does not satisfy that requirement without a different authorized construction.

The memo's listed T1/T2/T3/T4/T5 and verifier consequences appropriately remain future contract/plan work. It preserves the four independent gates and does not hash results into identity. It keeps `processor_binding_digest` unapproved and distinct from Manifest-v2 processor/preprocessing digests, states relevant implementation/invocation/runtime coverage still needs authority, and preserves the single-weight fail-closed boundary. F4R remains limited to its accepted four-path publication-integrity scope. Processor Gen3 remains evidence, not a formula. No T4/T5 authority, model execution, identity computation, or admission is inferred.

## Disposition and effect

`APPROVE_WITH_AMENDMENTS` — add the direct identity-field conflict described in the P2 finding to the owner decision packet. This disposition means the non-authoritative proposal is suitable for owner review after that amendment; it does **not** adopt the proposal, approve the T3 split or digest semantics, approve an identity formula, or authorize implementation, identity computation, admission, T4, or T5.
