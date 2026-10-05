# H3-B05 Candidate Identity Contract Resolution

**Task:** `H3-B05-224-CANDIDATE-IDENTITY-CONTRACT-RESOLUTION`
**Status:** `ARCHITECTURE_GAP_REQUIRES_APPROVAL`
**Mode:** read-only authority audit plus a non-authoritative, minimal design proposal
**Contract/product changes:** none
**T4 implementation or candidate hash computation:** none

## Finding

The approved H3-B05 T1 contract requires one frozen `candidate_identity_sha256` to be repeated by all four independent gate results and the exact-purpose owner disposition. It defines equality against an exact candidate identity and closed artifact/semantic digest set, but does not define the composite digest's canonical payload or derivation. The approved model-space contract defines `space_id`, and Manifest v2 defines its own digest projections; neither is the composite candidate identity. Therefore no exact formula can be recovered from current approved authority, and T4 must not compute or accept a four-gate PASS under a locally invented formula.

## Searched authorities and authority status

The source refs below are exact commit refs in the fetched repository lineage. Paths are at those commits. The four-gate preflight is included as diagnostic evidence only, not as policy authority.

| Authority | Exact source | What it settles | What it does not settle |
|---|---|---|---|
| T1 candidate-admission.v2 | `cab6a51e9018330012c77d495ddcc9b0955a9e8f:docs/agent-runs/run-20261005-h3-b05-model-benchmark-protocol/candidate-admission.json` (`schema=h3-b05-model-selection-candidate-admission.v2`) | Requires `candidate_identity_sha256`, four gate bindings, same frozen identity, same exact purpose, same candidate identity/immutable revision/exact artifact-semantic digest set; all-pass aggregate. | No domain/version prefix, serialization, field ordering, exact composite payload, null/missing rules, or composite hash algorithm.
| Approved benchmark spec | `1a110f8f6a628c7ab3a54f31eea02472be5ca53f:docs/superpowers/specs/2026-10-05-h3-b05-model-selection-benchmark.md` §§3.1–3.2 | Requires each gate result to carry the hash; requires the same frozen hash and exact purpose; defines `space_id` over exactly nine semantic-space fields using repository canonical JSON. | The `space_id` is only the semantic-space digest; the spec does not say it equals or constructs `candidate_identity_sha256`.
| Owner decision | `cab6a51e9018330012c77d495ddcc9b0955a9e8f:docs/decisions/2026-10-05-h3-b05-local-synthetic-model-trust-license-owner-decision.md` | Approves bounded B+D trust evidence and exact local purpose; states trust, license, processor, and manifest gates remain independent; no candidate-specific final 224 admission. | No candidate hash recipe.
| Source-trust/license design | `cab6a51e9018330012c77d495ddcc9b0955a9e8f:docs/superpowers/specs/2026-10-05-h3-b05-public-model-source-trust-license-design.md` | Trust root is candidate-specific and binds identity/artifact evidence/purpose; license disposition binds exact candidate and purpose. | No composite serialization or digest recipe.
| Trust/license implementation plan | `cab6a51e9018330012c77d495ddcc9b0955a9e8f:docs/superpowers/plans/2026-10-05-h3-b05-source-trust-license-implementation-plan.md` | Requires four independent statuses and final aggregation; keeps this work bounded. | No hash construction.
| Exact trust/license schemas and records | Latest integrated interface snapshot `2ed1f144:docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/source-trust-root.schema.json` and `license-disposition.schema.json`; integration evidence `78896e54:docs/agent-runs/run-20261005-h3-b05-trust-license-t2-t3-integration/integration-receipt.json` | Trust-root v1 has nested `candidate_identity.identity_sha256`; license-disposition v1 has candidate and owner-disposition `candidate_identity_sha256` slots. Current candidate state is null/not observed/pending as applicable. | Neither schema derives the hash; both only carry/validate a supplied value. The later integration corrected the earlier license-schema slot gap but did not define composite construction.
| Manifest-v2 design | `2cd4e7393c15b216ce155a7418c955963423d2f3:docs/superpowers/specs/2026-10-05-h3-b05-protected-model-release-manifest-v2-design.md` | Defines distinct content, source-set, release-set, role, semantic-space, and complete-manifest digest scopes. | Does not define `candidate_identity_sha256` as any of those digests or their composite.
| Manifest-v2 implementation plan | `734d85b9bbb7e975af231240488907135fbd2856:docs/superpowers/plans/2026-10-05-h3-b05-protected-model-release-manifest-v2-implementation-plan.md`, especially Task 5 | Requires new versioned admission evidence to bind v2 manifest, raw/set/processor/preprocessing/space/source/release/role/transformation digests; preserves existing `space_id` and v1 semantics. | Does not specify the canonical composite candidate-hash payload, domain/version, or its serialization.
| Manifest-v2 schema freeze | `2f5f89d5a5a22af5f33f422fe2f6c2434bff41b9:docs/agent-runs/run-20261005-h3-b05-manifest-v2-t1-schema/schema-freeze.json`; `schemas/protected-model-release-manifest.v2.json` at the same commit | Freezes required manifest fields and individual digest projection semantics, including sorted UTF-8 bytewise path ordering, transformation null rule, and full-manifest digest excluding only its own field. | Does not define the composite identity hash.
| Manifest-v2 digest implementation | `f3ef3ddfcd536566248bf180ba06343bb070f3c7:experiments/persistent_local_index/model_release_manifest.py` | Implements individual v2 digest helpers and complete-manifest digest. | Implementation behavior is not authority for a missing candidate identity contract.
| Model-space identity | `fe1960b7646e6ed4dfd155eb540fecb244d87169:experiments/persistent_local_index/model_space.py` and benchmark spec §3.2 | Defines `space_id` as SHA-256 of sorted-key compact UTF-8 JSON for exactly `model_identity`, `frozen_revision`, `weights_sha256`, `processor_digest`, `image_preprocessing_digest`, `text_preprocessing_contract`, `embedding_dim`, `dtype`, `normalization`. | No domain/version prefix; does not bind manifest, source/release sets, or purpose. It is not the requested composite hash.
| Candidate register and processor binding | `cab6a51e9018330012c77d495ddcc9b0955a9e8f:docs/agent-runs/run-20261005-h3-b05-224-candidate-admission/candidate-register-entry.json`, `artifact-binding.json`, `processor-binding.json` | Records a model/revision, raw model weight digest, processor/preprocessing fields, semantic space and closed current runtime file list; some processor evidence exists. | No canonical candidate hash. Manifest v2 and source/release digest bindings remain pending in this record.
| Four-gate identity preflight | `197dd9d3bafb22da1d8e72dcf89293136fb62c36:docs/agent-runs/run-20261005-h3-b05-224-four-gate-identity-preflight/preflight.md` | Diagnostic confirms hash and exact bindings were not observed; useful as a locator for unresolved elements. | Its “Cross-gate equality rules” and recommended payload are not adopted authority and were not treated as such here.

## Existing definition

No approved source found in the searched authoritative lineage unambiguously defines the construction of the same-hash composite `candidate_identity_sha256` required by T1. The source contracts agree on a requirement for identity equality, but leave the construction underdetermined.

## Missing semantics

| Question | Existing approved answer |
|---|---|
| Domain/version prefix | None for candidate identity. Manifest schema versions and `space_id`'s nine-field object do not supply a composite candidate-hash domain/version. |
| Canonical serialization | None for candidate identity. Reusable repository canonical JSON exists (UTF-8, sorted keys, compact separators, finite JSON validation), but no authority applies it to a candidate identity payload. |
| Exact component fields | No exact composite list. T1 says exact candidate identity plus closed artifact/semantic digest set; Manifest v2 and Task 5 enumerate related digest fields but do not declare them the candidate identity payload. |
| Ordering | No composite field order rule. Canonical JSON sorts object keys; Manifest v2 independently sorts file records by UTF-8 bytewise relative path. |
| Null/missing | No composite rule. T1 says missing/malformed gate evidence cannot pass. Manifest v2 allows particular explicit nulls under predicates; it does not say how those values enter candidate identity. |
| Digest algorithm | Field suffix and schemas indicate SHA-256 form but the composite hash computation is not specified normatively. |
| Purpose in hash | T1 requires the same exact purpose beside the same hash, and the owner disposition binds both. It does not explicitly require purpose to be an input to the hash. |
| Source/release/processor/preprocessing/semantic-space/manifest digests | T1 requires a closed artifact/semantic digest set but does not enumerate the hash payload. Manifest v2 enumerates the individual digests and Task 5 says new evidence binds them. No existing authority says all these are inputs to the same `candidate_identity_sha256`. |
| Exact trust/license schema compatibility | Later T2/T3 integration added candidate-hash slots to both trust-root and license-disposition records, closing the representation gap. It did not close the derivation gap. |

## Minimal proposal — requires owner/design approval before T4

This proposal is not an adopted contract. It should become an explicit versioned amendment to the T1 candidate-admission contract (and corresponding T4 plan/test obligations) only after approval.

### Alternatives

1. **Reuse `space_id`** — reject. It is intentionally exactly nine semantic-space fields and excludes file-set, manifest, release/source and purpose scope; equality could hide a changed manifest or candidate-admission purpose.
2. **Hash only `full_release_manifest_digest`** — reject. It would bind the closed manifest, but not explicitly domain-separate this cross-gate identifier or bind the admission purpose; it also leaves consumers unclear whether the alias is intended to be the composite identity.
3. **Hash the entire manifest plus gate/trust/license results** — reject. Gate outcomes and owner evidence are results/dispositions that refer back to candidate identity, creating a circular or mutable identity and causing evidence/status changes to change the artifact identity.
4. **Dedicated domain-separated payload of frozen model/release/semantic fields plus exact purpose** — preferred. It reuses already-governed digest inputs, gives one stable cross-gate identity, excludes mutable gate results and owner dispositions, and makes the intended local purpose part of the name being approved.

### Preferred canonical payload

Proposed payload schema id: `h3-b05-candidate-identity.v1`. Require exactly these JSON object members, no unknown members:

```json
{
  "schema_version": "h3-b05-candidate-identity.v1",
  "purpose": "LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION",
  "manifest_schema_version": "protected-model-release-manifest.v2",
  "model_identity": "<manifest model_identity>",
  "frozen_revision": "<40 lowercase hex revision>",
  "raw_weights_content_sha256": "<manifest value; explicit null only when v2 permits it>",
  "weight_set_manifest_digest": "<manifest value>",
  "processor_digest": "<manifest value>",
  "image_preprocessing_digest": "<manifest value>",
  "text_preprocessing_contract": "<manifest value>",
  "embedding_dim": "<manifest integer>",
  "dtype": "<manifest value>",
  "normalization": "<manifest value>",
  "space_id": "<manifest value>",
  "source_file_set_digest": "<manifest value>",
  "release_file_set_digest": "<manifest value>",
  "role_assignment_digest": "<manifest value>",
  "source_release_transformation_sha256": "<transformation manifest SHA-256, or explicit null only under v2 identical-set rule>",
  "full_release_manifest_digest": "<manifest value>"
}
```

Proposed byte and digest rule: validate the closed payload and all cross-field predicates first; serialize it using the existing `model_space.canonical_json` contract (sorted object keys, compact separators, UTF-8, no non-finite numbers); then calculate lowercase hex `SHA-256(ASCII("h3-b05:candidate-identity:v1\0") || canonical_payload_utf8)`. The NUL terminator is literal. This is a proposal, not an instruction for T4. The actual T1 amendment must specify field types and enforce byte-level golden vectors.

Null/missing proposal: every member must be present. Missing, malformed, unknown, or duplicate inputs refuse before hashing. `raw_weights_content_sha256` may be JSON `null` only in the exact Manifest-v2 case that allows it (the release has other than exactly one runtime weight); `source_release_transformation_sha256` may be null only if Manifest v2's source/release projection equality rule permits null transformation. Preserve explicit null in canonical JSON. No other payload member is nullable. The proposed purpose literal is a required non-null member and is included in the digest.

Use the manifest's own ordered and validated component-set digests instead of repeating file record arrays in the identity payload. This binds file membership, path, role, size and bytes through the approved source/release/weight-set/role-assignment digests, while avoiding a second ordering algorithm in this identity layer. Include both `space_id` and its semantic component fields so the verifier can recompute and cross-check the existing semantic-space identity rather than silently trust an inconsistent reference. Include `full_release_manifest_digest` as the exact manifest binding; Manifest v2 defines its own digest projection by omitting only that self-digest field. Do not place `candidate_identity_sha256` into the manifest whose digest is an input: that would be circular. If the manifest schema later adds it, an approved non-circular projection must be specified before use.

Each gate result and owner disposition should carry the same `candidate_identity_sha256`, payload schema id, and purpose. Independently recompute from the exact frozen manifest and require byte-for-byte agreement before accepting any gate result or aggregate PASS. The current T2/T3 records have hash slots, so those records can carry an approved hash once one exists; their slots do not provide its construction. Gate results, evidence references, timestamps, trust-root/license records, and aggregation output remain outside the hash payload.

### Backward impact

- Existing `space_id`, v1 manifest digests, v2 manifest digests, source/release/weight-set digests, and historical candidate register keys remain unchanged and must not be relabeled as `candidate_identity_sha256`.
- Existing gate/trust/license records with null, absent, or unresolved candidate identity cannot be promoted in place. Once a formula is approved and inputs are frozen, emit immutable successor records with the new hash and re-run all four gates.
- Purpose binding changes the identity namespace: any later purpose requires a different hash and fresh owner dispositions/gate records.
- A change to model revision, any included digest, manifest schema/content, source/release transformation, semantic-space input, or purpose changes the candidate identity and invalidates prior gate bindings. Gate verifier implementation/code identity itself remains provenance for the gate result, not a model candidate component.
- T4 remains blocked from deriving a hash or accepting a four-gate aggregate PASS until this proposal or another exact contract is approved and golden serialization vectors exist.

## Reconsideration triggers

Reopen this proposal before T4 if an authoritative, approved source is discovered that explicitly defines the same composite hash; the Manifest v2 digest projection changes; candidate identity is intended to cover additional runtime-affecting files or processor implementation fields not already bound by current digests; purpose should not be identity-bearing; or a future candidate requires an additional source/release transformation or multiple-weight representation. Any of these requires contract-level reconciliation, not a local T4 exception.

## Problems

- `P-H3-B05-CANDIDATE-IDENTITY-CONSTRUCTION-UNSPECIFIED` — T1 requires equality of `candidate_identity_sha256` across all four gate records and owner disposition but the approved authorities found here do not define its canonical construction. T4 must not compute or accept aggregate PASS pending approval of an exact contract.
- `P-H3-B05-CANDIDATE-IDENTITY-MANIFEST-BINDING-UNRESOLVED` — Manifest v2 provides component and complete-manifest digests, but no approved rule says how these bind into the T1 composite candidate identity.

## Durable handoff

Next action: owner/design authority reviews and either approves a versioned T1 candidate-identity amendment based on this proposal or returns an alternate exact payload/serialization for reconciliation. Only after approval should T4 add tests and compute candidate identities. This document itself grants no implementation authority.
