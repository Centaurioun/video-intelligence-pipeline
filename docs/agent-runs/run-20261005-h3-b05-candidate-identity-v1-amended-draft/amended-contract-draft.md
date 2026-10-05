# H3-B05 Candidate Identity v1 — Amended Contract Draft

**Task:** `H3-B05-CANDIDATE-IDENTITY-V1-AMENDED-CONTRACT-DRAFT`
**Status:** `DRAFT_BLOCKED_ON_UNRESOLVED_ARCHITECTURE`
**Authority:** design proposal for owner review only; not an approved contract
**Implementation:** none; T4 remains unauthorized by this task
**Candidate 224:** no identity was computed or checked

## Intent and identity boundary

`h3-b05-candidate-identity.v1` names the frozen candidate artifact, semantic-space inputs, and runtime bindings listed below. It is deliberately independent of the purpose for which that candidate is considered. This proposal does not adopt or amend T1; owner approval and a versioned T1 amendment are required before implementation or admission.

The exact current purpose is `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION`. It MUST be carried and exactly checked separately on every gate result, the trust record, license disposition, owner disposition, and aggregate request. All those records MUST bind to the same candidate identity and same exact purpose. Purpose-specific trust, license, and owner decisions remain independent admission conditions.

## Closed hash payload

The payload is exactly the following object, with no additional properties and no omitted properties:

| Field | Proposed value/constraint |
|---|---|
| `schema_version` | Exact string `h3-b05-candidate-identity.v1` |
| `manifest_schema_version` | Exact string `protected-model-release-manifest.v2` |
| `model_identity` | Nonempty manifest model identity |
| `frozen_revision` | Lowercase 40-character hexadecimal revision |
| `raw_weights_content_sha256` | Required non-null lowercase SHA-256; one-runtime-weight identity only |
| `weight_set_manifest_digest` | Required lowercase SHA-256, independently verified under Manifest-v2 |
| `processor_digest` | Required lowercase SHA-256, independently verified under Manifest-v2 |
| `image_preprocessing_digest` | Required lowercase SHA-256, independently verified under Manifest-v2 |
| `text_preprocessing_contract` | Exact governed nonempty value; vocabulary/contract reference must be fixed before adoption |
| `embedding_dim` | Positive integer; booleans are not integers for this validation |
| `dtype` | Exact governed nonempty value; vocabulary/contract reference must be fixed before adoption |
| `normalization` | Exact governed nonempty value; vocabulary/contract reference must be fixed before adoption |
| `source_file_set_digest` | Required lowercase SHA-256, independently verified under Manifest-v2 |
| `release_file_set_digest` | Required lowercase SHA-256, independently verified under Manifest-v2 |
| `role_assignment_digest` | Required lowercase SHA-256, independently verified under Manifest-v2 |
| `processor_binding_digest` | Required observed lowercase SHA-256; construction is an external required dependency (see below) |

The schema proposal supplies structural closure and primitive constraints. It does not assert that independently supplied digests are authentic or mutually consistent; the verifier must check those against the exact Manifest-v2 and processor-binding evidence before serialization.

## Explicit exclusions

The following MUST NOT be members of this hash payload: `purpose`; `space_id`; `full_release_manifest_digest`; `source_release_transformation_manifest_sha256`; selection authority; artifact provenance; source-root identity; protected release path; publication generation; network policy; trust or license result; owner decision; gate status; timestamps; and evidence references.

These fields remain subject to their own records, gates, and Manifest-v2 checks. Exclusion from candidate identity does not waive those checks.

## Semantic-space cross-check

Before identity serialization, recompute `space_id` from exactly these nine semantic fields using the existing repository `canonical_json` behavior and SHA-256: `model_identity`, `frozen_revision`, `raw_weights_content_sha256` as the semantic `weights_sha256`, `processor_digest`, `image_preprocessing_digest`, `text_preprocessing_contract`, `embedding_dim`, `dtype`, and `normalization`. Require exact equality with the separately observed/manifest `space_id`. A supplied `space_id` is not trusted when this recomputation disagrees. `space_id` is a validation input/reference only and is excluded from the candidate-identity payload.

## Multi-weight rule

For v1, `raw_weights_content_sha256` MUST be non-null. If Manifest-v2 provides null because the release has other than exactly one runtime-weight file, identity construction and admission MUST fail closed with `MULTI_WEIGHT_SEMANTIC_IDENTITY_UNSUPPORTED`. `weight_set_manifest_digest` MUST NOT substitute for `SemanticSpace.weights_sha256`. Multi-weight release representation under Manifest-v2 remains possible, but its semantic identity is not defined for candidate admission by this proposal.

## Processor binding dependency

`processor_binding_digest` is required and non-null in this payload. Its digest projection and byte-level formula are not defined here. The current independent review identifies unbound candidate-affecting processor implementation, invocation, and runtime details, including processor/image-processor/tokenizer identities and revisions, invocation arguments, preprocessing implementation identity, and relevant runtime/library versions.

**`PROCESSOR_BINDING_DIGEST_CONTRACT = EXTERNAL_REQUIRED_DEPENDENCY`.** A separately approved, closed, versioned processor-binding contract MUST define its exact fields, canonical serialization, digest domain, evidence source, and required treatment of runtime/library versions. This packet does not infer a formula from existing evidence or invent extra payload fields. Until that dependency is approved and complete evidence is available, no complete candidate identity can be constructed or admitted.

## Serialization and digest bytes (proposed)

After all validation succeeds, serialize the exact closed object using the existing repository `canonical_json` contract: recursively sorted object keys; compact separators `,` and `:`; UTF-8 encoding; `ensure_ascii=false`; no non-finite numbers; all required members present. Input parsing/construction MUST reject duplicate keys before object validation; schema validation over an already-collapsed map cannot detect duplicates. Unknown and missing members MUST be rejected. Explicit null is not permitted in any v1 payload member.

The exact digest input bytes are:

```text
ASCII("h3-b05:candidate-identity:v1") || 0x00 || canonical_payload_utf8
```

`0x00` is one literal zero byte immediately after the final ASCII `1`; it is not the two printable characters backslash and zero. There are no spaces, quotes, newline, or other bytes around the prefix or delimiter. `canonical_payload_utf8` is the UTF-8 encoding of the canonical JSON object, with no BOM or trailing newline. The proposed output `candidate_identity_sha256` is the lowercase hexadecimal SHA-256 of exactly those concatenated bytes. This rule is normative only if adopted by the owner; no digest or golden vector is produced in this design task.

## Required validation order

Before any hash operation, a future implementation MUST:

1. Require exact schema version and exact Manifest-v2 schema version; reject unknown/missing keys and duplicate input keys.
2. Validate nonempty model identity, lowercase 40-hex frozen revision, lowercase 64-hex digest syntax for every digest field, and non-null raw weight digest.
3. Require a positive integer `embedding_dim` (excluding booleans) and exact governed dtype, normalization, and text-preprocessing values.
4. Require an observed, valid processor-binding digest and complete evidence conforming to the separately approved external dependency.
5. Independently verify Manifest-v2 source, release, weight-set, processor, image-preprocessing, and role-assignment digest projections against their source records and bytes.
6. Recompute the nine-field semantic `space_id` and require equality with the separately observed value.
7. Only then construct the closed payload, serialize it, and compute the digest. Any failed or unobserved prerequisite means no partial hash and no admission.

The exact refusal-code vocabulary beyond the explicit multi-weight refusal above remains a T1/T4 amendment item; this draft does not create implementation behavior.

## Mutability semantics

Identity SHOULD change when the model revision changes; runtime weight bytes or weight-set membership change; runtime processor/tokenizer bytes or preprocessing bytes change; any of the nine semantic inputs change; closed source/release artifact membership, bytes, or roles change; or the approved processor runtime/call-contract digest changes.

Identity SHOULD NOT change solely because publication generation, protected path, source inode/path, authority record, evidence timestamp, trust/license/owner outcome, or purpose changes. Such facts remain separately checked and recorded. A purpose change requires new gate, trust, license, owner, and aggregate bindings but does not by itself rename the immutable artifact identity.

## Alternatives preserved as rejected

- **Use `space_id`: rejected.** It covers the nine semantic-space fields but omits closed source/release membership and role bindings required for candidate identity.
- **Use `full_release_manifest_digest`: rejected.** The complete manifest digest also moves with mutable authority, provenance, path, publication, generation, and network-policy metadata; scoped component digests are better identity inputs.
- **Hash the entire manifest: rejected.** It imports operational and provenance fields into artifact identity and adds mutable fields with unsuitable identity semantics.
- **Hash gate/trust/license outcomes or the owner decision: rejected.** Those are results about the candidate, are mutable/revocable, and would create circular or status-dependent identity.
- **Put purpose in the hash: rejected.** Purpose is a separate exact authorization binding. Including it would assign different artifact identities to the same frozen bytes/runtime merely because intended use differs.

## Adoption boundary

This is a proposal, not an approval. The owner-decision checklist names the blockers and decisions required. Until those are resolved in approved versioned contracts, T4 MUST NOT compute or accept candidate identity under this draft, and no conclusion about candidate 224 is made.
