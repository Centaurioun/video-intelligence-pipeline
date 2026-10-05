# H3-B05 Candidate Identity v1 — Independent Architecture Review

**Task:** `H3-B05-CANDIDATE-IDENTITY-V1-INDEPENDENT-ARCHITECTURE-REVIEW`

**Reviewed proposal:** `docs/agent-runs/run-20261005-h3-b05-candidate-identity-contract-resolution/architecture-gap-proposal.md`

**Proposal HEAD / review base:** `59e8a4795d03b733e67d799215f617bed81c5e93`

**Outcome:** `APPROVE_WITH_AMENDMENTS`
**Authority:** read-only architecture review; this memo is not a contract amendment, implementation instruction, hash acceptance, or authorization to compute a candidate hash.

## Review scope and authority

Compared the proposal with the exact cited T1 candidate-admission.v2 and benchmark specification, the approved local synthetic trust/license owner decision and design, the Manifest-v2 design/schema/implementation plan, the existing `model_space.canonical_json` and `space_id` implementation, the candidate register and processor-binding evidence, and the integrated T2/T3 receipt and interfaces.

The authority confirms a genuine derivation gap. T1 requires four independent gate results and the exact-purpose owner disposition to agree on one frozen `candidate_identity_sha256`, but does not prescribe its construction. The existing `space_id` and Manifest-v2 digests are distinct projections and cannot be silently relabeled as that composite identity. The proposed domain-separated, closed payload is a good direction, but the exact proposal has mutable-manifest and runtime-binding problems that must be amended before it can become a normative T1 contract.

## PURPOSE_BINDING_REVIEW

**Recommendation: keep purpose outside the candidate identity hash and bind it as a separate, mandatory cross-record field.**

The candidate identity should name the immutable model/release/semantic/runtime-input candidate. The exact purpose describes the use being considered. T1 already separately requires the exact purpose on all four gate results and the owner disposition, and requires the disposition to approve that purpose. Trust-root and license/use authority remain candidate-and-purpose-specific and must continue to be evaluated independently. Those checks do not require purpose to be an input to the artifact identity digest.

Putting purpose inside the hash would make the same bytes and runtime contract acquire a different `candidate_identity_sha256` for each intended use. That behavior is coherent for an *admission tuple* identifier, but not necessary for candidate identity, and would reduce reuse of immutable candidate-level processor/manifest evidence. Preserve exact-purpose equality and scope-specific dispositions as separate bindings. A future owner decision may deliberately define a purpose-scoped admission identifier, but that is a distinct naming contract and reconsideration trigger.

## FULL_MANIFEST_DIGEST_REVIEW

**Recommendation: remove `full_release_manifest_digest` from the candidate-identity payload.**

Manifest-v2 defines this digest as canonical JSON over the entire manifest with only its own digest property omitted. Consequently it binds operational/evidence fields as well as artifact fields, including `selection_authority`, `artifact_source_provenance`, `source_root_identity`, `protected_release_path`, `publication_generation`, `network_policy`, and `runtime_processor_tokenizer_implementation`.

As proposed, candidate identity would change if authority references/digests, provenance references, source filesystem path/device/inode/ownership/mode, publication path, publication generation, or network policy changed, even when the exact source/release bytes and semantic/runtime identity remained the same. That is undesirable for a candidate identity: these are release-operation, evidence, or policy envelope facts. Changes to them must still be visible and validated by Manifest-v2 and its gate; excluding them from the identity hash does not waive that verification.

The component digests have more appropriate scopes: source/release set digests bind closed path/role/size/byte records; weight-set and role-assignment digests bind their respective projections; semantic fields bind the embedding space. These inputs may intentionally distinguish different artifact sets. Do not add a whole-manifest digest as a second identity layer over them.

## REDUNDANCY_REVIEW

**`space_id` plus all nine semantic-space fields:** do not include both in the hash payload. Include the nine exact fields and require validators to recompute `space_id` from them using the existing canonical JSON rule, then compare that result to the manifest/register `space_id` before any gate can pass. This removes a second in-payload representation and the extra equality invariant while retaining a required cross-check against the frozen semantic-space identifier. T1/T4 evidence may still carry `space_id` as a derived/reference field.

**`full_release_manifest_digest` plus the component digests:** do not include the full-manifest digest. It is not useful defensive redundancy because its projection includes unrelated mutable fields and creates another equality invariant. Retain the individually scoped digests required by T1 and the Manifest-v2 gate.

## TRANSFORMATION_BINDING_REVIEW

The proposed `source_release_transformation_sha256` can be mapped to the v2 field `source_release_transformation.manifest_sha256`, but the name is not an exact schema-path match and should be renamed if retained anywhere: `source_release_transformation_manifest_sha256`.

That value is the digest of a separate immutable transformation manifest. The enclosing Manifest-v2 object also contains `manifest_ref`, `source_file_set_digest`, and `release_file_set_digest`; it is `null` only when source/release path-role-size-SHA projections are identical. The proposed null predicate is aligned with v2.

Recommendation for identity: keep the transformation digest in manifest/authority and MANIFEST_V2 gate evidence, but exclude it from candidate identity. It describes how the release was derived and can contain attempt/tool/evidence metadata; source and release set digests already bind the actual closed inputs and outputs. If an approved future rule determines a transformation detail changes runtime semantics despite identical declared release records, the projection must be reconsidered before implementation.

## MULTI_WEIGHT_REVIEW

Explicit JSON `null` is deterministic and canonical under the proposed serialization; the multi-weight null rule itself matches Manifest-v2 (null only when the release has other than exactly one runtime-weight file). However, it is **not sufficient to establish an admissible semantic candidate identity** under current authority. The existing nine-field `SemanticSpace` requires `weights_sha256`, and the v2 design explicitly says a multi-file weight set may be represented/digested while semantic admission fails closed until a separately authorized identity projection exists.

Therefore: for the current H3-B05 candidate identity contract, require the one-file raw digest and reject a candidate whose raw digest is null before computing/accepting identity. Do not treat a non-null `weight_set_manifest_digest` as a substitute for `space_id`'s `weights_sha256`. A future multi-weight candidate needs an approved versioned semantic-space projection first. While the raw field is null, canonical serialization is stable but the cross-field semantic identity is undefined for admission.

## DOMAIN_SEPARATION_REVIEW

The proposed construction `SHA256(ASCII("h3-b05:candidate-identity:v1\\0") || canonical_payload_utf8)` is appropriately domain-separated in principle: the namespace/version label and explicit NUL delimiter distinguish this digest purpose from bare canonical-JSON SHA-256 projections. Normative text must specify that `\\0` denotes one literal zero byte, with no textual backslash characters, and must freeze UTF-8 canonical JSON, finite-number/duplicate-key handling, exact payload schema/version, and lowercase SHA-256 output. This review does not create or accept any golden vector.

## Omission and mutability risk assessment

### OMISSION_RISKS

The proposed payload does not include or otherwise directly bind the following runtime-affecting processor contract components required by benchmark §3.1 and reflected in the candidate register/processor-binding evidence:

- processor, image-processor and tokenizer class/identity and exact revision;
- token limit, image dimensions and resize/resample/rescale/normalization settings;
- exact image/text processor invocation arguments;
- preprocessing implementation/code digest;
- runtime/library versions captured for the candidate-specific processor binding;
- Manifest-v2 `runtime_processor_tokenizer_implementation` (`name`, `version`, `revision`, `implementation_digest`).

`processor_digest` binds the six processor asset paths and their bytes; `image_preprocessing_digest` binds the exact preprocessor config bytes; neither proves which executable preprocessing implementation/call contract consumed them. The current processor-binding evidence explicitly reports the preprocessing code identity as `NOT_OBSERVED` and invocation arguments incomplete. The proposal cannot turn that missing evidence into a complete runtime identity.

Amend the T1 contract to require one separately defined, closed `processor_binding_digest` over a versioned canonical projection of the exact candidate-specific processor invocation/runtime contract. Its projection must include the above candidate-affecting settings and implementation identity/digest, and be sourced from complete processor-binding evidence. Do not hash evidence status, evidence refs, smoke outcomes, gate outcomes, or verifier implementation identity into it. Missing implementation or invocation identity means candidate identity cannot be finalized/admitted; it is not permission to omit the field. Whether runtime/library versions belong in the candidate binding or a separately mandatory frozen benchmark-runtime binding must be resolved explicitly in the amendment; they cannot remain unbound while the benchmark requires them frozen.

Also preserve and bind the already-proposed manifest schema version, model identity/revision, source/release/weight/role digests, raw weight digest, preprocessing/semantic fields and any other exact T1-required artifact-set digest. `model_family` is currently a Manifest-v2 constant, but the amendment should either make its const binding explicit or state that the versioned schema makes it derivable and validation enforces it.

### MUTABILITY_RISKS

`full_release_manifest_digest` makes identity change with authority/provenance/root/path/generation/network metadata. `source_release_transformation_manifest_sha256` can likewise change due to transformation-record attempt/tool/provenance facts while input/output sets remain equal. Exclude both from the identity hash; retain and compare their manifest/authority evidence separately.

The source/release file-set digests and role/weight-set digests intentionally change when the exact closed byte/path/role inventory changes. That is appropriate for an artifact/release candidate identity even if a derived semantic vector space could remain the same. The semantic fields independently preserve the existing `space_id` meaning.

## RECOMMENDED_CONTRACT

Approve the proposal direction only after these exact field-level amendments are written as an owner-approved, versioned T1 contract:

1. **Remove `purpose` from `h3-b05-candidate-identity.v1` payload.** Keep the exact purpose mandatory and identical as an adjacent, separately checked field on each gate result and owner disposition; continue purpose-specific trust/license/owner checks.
2. **Remove `full_release_manifest_digest` from the payload.** The manifest gate must still recompute and validate it under Manifest-v2; it is not candidate identity input.
3. **Remove `space_id` from the payload while retaining all nine semantic fields.** Recompute `space_id` from those fields under existing `model_space.canonical_json` and require exact equality with the manifest/register value before candidate identity can be used.
4. **Add required `processor_binding_digest`** as a separately versioned, closed digest projection of the complete candidate-specific processor/runtime invocation contract described under Omission Risks. Resolve explicitly whether frozen runtime/library versions are included there or in another mandatory identity binding. Do not accept an absent/incomplete binding.
5. **Rename `source_release_transformation_sha256` to `source_release_transformation_manifest_sha256` wherever it is recorded.** Keep it in manifest/authority/MANIFEST_V2 gate evidence, but exclude it from candidate identity. Preserve the exact v2 null-if-identical source/release projection rule.
6. **For this contract version, reject `raw_weights_content_sha256: null` for candidate identity/admission.** Multi-weight Manifest-v2 records remain representable, but cannot become candidates until an approved multi-weight semantic-space projection is specified.
7. **Retain individually scoped digest components** for raw weights, weight-set manifest, source file set, release file set, and role assignment, together with `processor_digest`, `image_preprocessing_digest`, semantic fields, manifest schema version and the added processor binding digest. Verify all cross-field equality/predicate rules before serializing.
8. **Do not hash gate/trust/license/owner results, trust-root/license record identities, evidence refs/timestamps, publication data, acquisition/provenance/root/path/network policy, or verifier implementation identity.** Validate and bind these in their separate records/gates. The exact per-purpose owner disposition remains an independent admission condition.
9. **Keep the proposed domain-separated SHA-256 construction** only after literal byte delimiter and canonical JSON behavior are normatively fixed. Golden vectors are future implementation obligations and are not created or accepted in this review.

This yields a purpose-independent identity of the exact artifact, semantic-space and processor/runtime contract, while leaving authority, purpose and operational provenance independently inspectable and revocable.

## REJECTED_ALTERNATIVES

1. **Reuse `space_id` as candidate identity — rejected.** It is expressly limited to the nine semantic-space fields and omits source/release file sets, role assignment and other closed artifact identity. It cannot stand for T1's candidate plus exact artifact/semantic digest set.
2. **Hash only `full_release_manifest_digest` — rejected.** This imports mutable operational/provenance metadata into candidate identity, obscures component scopes, does not independently make purpose a proper separately enforced authorization binding, and still leaves no explicit runtime identity contract beyond whatever mutable fields happen to be in a manifest version.
3. **Hash the entire manifest together with gate/trust/license results — rejected.** This is circular or status-mutable: gate and owner records refer to candidate identity, while their outcomes/references/revocation/status changes must not rename immutable candidate bytes. It also imports publication and evidence-operation metadata.
4. **Dedicated domain-separated payload of frozen model/release/semantic fields plus exact purpose (proposal preferred) — amend, do not accept as written.** Keep the dedicated payload and field-level component binding, but exclude purpose, full-manifest digest, redundant `space_id`, and transformation-record digest; add a complete processor/runtime binding and fail closed for undefined multi-weight semantic identity.

## Reconsideration triggers

Reopen before T1 amendment/T4 if: authoritative approval defines a different candidate-vs-admission identity meaning; purpose is explicitly intended to namespace candidate identity; Manifest-v2 digest projections or runtime implementation fields change; a multi-weight semantic-space projection is approved; same release-set bytes can have different runtime semantics not represented by the proposed processor binding; transformation evidence itself is shown to change runtime behavior despite equal declared sets; or newly identified runtime-affecting model/processor fields are not covered by the closed payload. Any trigger requires contract reconciliation, not a local T4 exception.

## PROBLEMS

- `P-H3-B05-CANDIDATE-IDENTITY-CONSTRUCTION-UNSPECIFIED` — remains open until owner approval of an exact versioned T1 payload and derivation.
- `P-H3-B05-CANDIDATE-IDENTITY-MANIFEST-BINDING-UNRESOLVED` — resolved in this recommendation by excluding the complete mutable manifest digest and retaining the independently scoped component bindings, subject to contract approval.
- `P-H3-B05-CANDIDATE-IDENTITY-PROCESSOR-RUNTIME-OMISSION` — proposed payload fails to bind processor implementation, invocation contract and candidate-affecting runtime identity; requires a complete frozen processor binding and contract field.
- `P-H3-B05-CANDIDATE-IDENTITY-MULTIWEIGHT-SEMANTIC-PROJECTION` — v2 permits a null raw digest for a multi-weight release but existing `space_id` semantics do not define its semantic identity; multi-weight candidate admission remains refused pending separate authority.

## DURABLE_HANDOFF

**Disposition:** `APPROVE_WITH_AMENDMENTS`. This is a recommendation only. Owner/design authority must approve the exact amendments in a versioned T1 contract before T4 derives or accepts any candidate hash. No golden vectors, candidate hash, implementation, contract mutation, or hash acceptance was produced. Existing T2/T3 hash slots can carry a future approved value, but the integrated receipt says null remains unobserved and requires T4 cross-record equality checks; the interfaces do not define derivation or cure the processor-identity evidence gaps.

## Verification notes

- Proposal HEAD equals synchronized review base `59e8a4795d03b733e67d799215f617bed81c5e93`.
- `git fetch --prune origin` completed; active execution branch was equal to its upstream (0 ahead / 0 behind); local `main` equaled `origin/main`.
- Reviewed source refs and field definitions are recorded above. This is a read-only architecture judgment; no product tests were requested or run.
- No golden vector or candidate hash was generated.
