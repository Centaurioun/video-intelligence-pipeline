OWNER_DECISION_B05_IDENTITY_PROCESSOR_V2_ADOPTION

Continue the CURRENT B-AUX Goal.

This message supplies the requested owner architecture decision.

Do NOT reopen the approved bounded trust/license policy.
Do NOT treat B-AUX as the owner of canonical H3-B05 execution.

Fresh repository evidence records B-AUX response
RESP-20261006-C-BAUX-0004 with disposition NOT_OWNED for canonical H3-B05.
That ownership boundary is preserved.

## Owner decision — identity graph

ADOPT the reviewed G03 Alternative A as the architecture direction, subject to
the exact refinements below and fresh independent review of the resulting
versioned authority package.

Reviewed proposal subject:

2f7e09b960ab4932753d289cb00e65aac2cbc4b3

Reviewed owner-packet artifact:

9bbfd7baef4c17b4d0191b08bff4b18645a097fd

### 1. Subject versus final identity

Approve the two-layer graph:

A. intrinsic/pre-admission subject identity
B. final admission candidate identity

The subject identity identifies the exact technical/model/representation
subject.

The final candidate identity identifies the exact bounded admission subject +
its immutable admission evidence context.

Do not collapse these two identities.

### 2. Purpose treatment

APPROVE G03 purpose treatment.

Exact purpose:

LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION

is identity-affecting for the FINAL admission candidate identity.

It must be:

- directly present in the final admission identity;
- present/equal in the trust and license predecessor records as specified by
  their approved v2 contracts;
- exactly equal in the owner attestation;
- exactly equal in all four independent gate results.

The same intrinsic subject evaluated for another purpose may therefore have the
same subject identity but a different final admission identity.

This is intentional.

### 3. space_id treatment

APPROVE the G03 transitive treatment with an additional mandatory recomputation
check.

`space_id` belongs to the subject identity and is therefore transitively
identity-affecting for the final admission identity.

However, semantic-space component fields remain authoritative inputs.

The verifier must:

1. recompute space_id from the exact governed semantic-space fields;
2. require equality with the recorded space_id;
3. fail closed on mismatch.

Do not permit a free-floating space_id to substitute for its governed semantic
fields.

### 4. T3 v2 split

APPROVE a versioned T3 v2 split.

The current v1 record remains immutable historical evidence.

Create two distinct records:

A. license evidence/disposition record v2
B. exact-purpose owner attestation v2

The license evidence/disposition record:

- binds subject_identity_sha256;
- binds exact purpose;
- contains the substantive evidence/disposition/license content;
- contains no final candidate_identity_sha256;
- contains no embedded owner attestation;
- has an exact digest over its complete canonical record bytes.

The owner attestation:

- is created only after final candidate identity exists;
- binds candidate_identity_sha256;
- binds exact purpose;
- references the exact license-disposition-record digest;
- references owner decision/authority evidence;
- is NOT included in the final candidate identity digest.

This resolves the current embedded-owner circularity.

Do not reinterpret or mutate T3 v1.

### 5. Trust record

Use the same non-circular predecessor pattern for trust:

- trust-root record v2 binds subject identity + exact purpose;
- its exact complete canonical record digest is an input to final admission
  identity;
- it contains no final identity self-reference.

Corrections create immutable successor records and therefore a new final
admission identity.

### 6. Final admission identity

The final candidate identity v2 must contain exactly the governed identity
inputs defined by the accepted versioned contract, including at minimum:

- subject_identity_sha256;
- exact purpose;
- trust_root_record_sha256;
- license_disposition_record_sha256.

It must NOT contain:

- gate outcomes;
- timestamps from execution history;
- verifier outcomes;
- owner attestation itself;
- aggregation result.

Those bind to the identity but are not hashed into it.

Use domain-separated versioned canonical hashing.

### 7. Canonicalization

Authorize a strict versioned canonicalization contract.

Before canonical JSON:

- strict UTF-8;
- reject duplicate object keys at every level;
- reject NaN / Infinity / -Infinity;
- reject every non-finite numeric value;
- reject unknown fields under closed schemas;
- validate exact types and null semantics.

Only then canonicalize and hash.

Use repository canonical-json conventions where compatible, but do not silently
assume they provide the raw-input safety checks above.

Produce golden vectors for subject identity, trust record, license record,
final identity and processor binding.

## Owner decision — processor binding

Approve the reviewed Processor Binding v4 direction, subject to these exact
choices.

Reviewed proposal subject:

a39c0fa746b60e3410c50a42b3e988255421dde6

Reviewed disposition:

APPROVE

### 8. Placement

processor_binding_digest is a SUBJECT-IDENTITY input.

Keep it distinct from:

- Manifest-v2 processor_digest;
- image_preprocessing_digest;
- SemanticSpace;
- Manifest runtime projection;
- candidate output observations.

No aliases between those digests.

### 9. Closure

For processor-binding v1:

ONLY `CLOSURE_COMPLETE` is admissible.

`EXACT_VERSION_FALLBACK_INCOMPLETE` is NOT admissible for candidate identity or
admission in v1.

Do not infer compatibility from:

- major/minor version equality;
- one successful run;
- patch similarity;
- native-library plausibility.

A later version may reconsider fallback using new authority.

### 10. Authenticated execution linkage

Every PRESENT implementation component must bind authenticated same-execution
evidence covering:

- package/component identity;
- exact version;
- distribution/build identity;
- exact artifact inventory/digests;
- use/load state;
- execution identity.

A free-form evidence-reference string is not sufficient authentication.

If exact closure cannot be established from already-authorized evidence, fail
closed.

### 11. Manifest-v2 component mapping

Approve deterministic single-component mapping.

Exactly ONE inventory component is selected for
Manifest-v2 `runtime_processor_tokenizer_implementation`.

Require exact equality for:

- name/package identity;
- exact version;
- revision;
- implementation digest.

No aggregation.
No concatenation.
No alias substitution.

If the authoritative Manifest source has null/unobserved revision or
implementation digest, fail closed.

Do not invent the missing value.

### 12. Conditional processor fields

Approve:

- disabled rescale => explicit NOT_APPLICABLE factor;
- enabled rescale => finite numeric effective factor;
- disabled padding => pad_to_multiple_of=null;
- enabled padding => positive integer effective multiple OR explicit null
  meaning no multiple constraint;
- explicit/default/null/NOT_APPLICABLE semantics must be closed and versioned.

### 13. Resampling

Do NOT invent a resampling vocabulary.

For the current local-synthetic candidate, a successor contract may admit
enabled resize only if the exact resampling semantics can be reconstructed from
already-authorized, already-present local evidence without download, network
egress, provider calls, or new model acquisition.

The versioned representation must bind the exact observed source value and its
resolved runtime meaning unambiguously.

Require an independently reviewed deterministic mapping.

If this cannot be established from existing authorized evidence:

fail closed and keep enabled resize inadmissible.

Do not substitute an assumed PIL/Transformers default.

### 14. Weight boundary

Keep v1 SINGLE-WEIGHT only.

The approved semantic raw-weight identity remains required.

Do not substitute a generic weight-set digest.

Multi-weight support requires a future explicitly versioned semantic-space and
subject-identity contract.

## Four independent gates

Preserve four independent gates:

- PROCESSOR_BINDING
- MANIFEST_V2
- SOURCE_TRUST
- LICENSE_USE

Every gate result must bind identical:

- final candidate_identity_sha256;
- exact purpose.

No gate implies another.

F4R remains only accepted Manifest-v2 publication-integrity evidence.

Processor Gen3 remains historical processor evidence and does not itself define
the future processor_binding_digest.

## Authority to produce the versioned package

I AUTHORIZE B-AUX to now:

1. record this owner decision durably;
2. produce the coherent versioned T1/T2/T3/T4/T5 contract/schema/verifier
   authority package implementing these decisions;
3. use writing-plans after the approved design is frozen;
4. implement and test the VERSIONED CONTRACT/SCHEMA/VERIFIER SUPPORT needed to
   realize this owner decision, where that work is within B-AUX's authorized
   design/support ownership;
5. use TDD for behavior changes;
6. independently review and exactly verify the resulting authority/support
   package;
7. produce a durable handoff to the Remaining-Work Atlas owner/controller.

Preserve all v1 historical artifacts unchanged.

Do not mutate canonical Atlas/main.

## T4/T5 execution authority

I conditionally authorize bounded LOCAL-SYNTHETIC T4 and T5 execution, but ONLY
by the correctly owning/assigned Remaining-Work H3-B05 execution controller
after all of the following are true:

- this owner decision has been converted into accepted versioned contracts;
- independent review = APPROVE;
- exact verification = VERIFIED_PASS;
- exact candidate identity inputs are available;
- no required field is inferred or unobserved;
- all activity uses already-present authorized local bytes only;
- no download/network/provider/protected-media activity is required.

B-AUX itself must NOT dispatch canonical H3-B05/T5 merely from this message.

The Remaining-Work controller must consume the durable B-AUX handoff and own
that dispatch.

T5 admission may PASS only if:

- exact identity construction succeeds;
- all four independent gates PASS;
- exact-purpose owner attestation is valid;
- all required cross-record digest/equality checks pass.

Otherwise T5 remains fail-closed NOT_ADMITTED.

## Boundary

No model download.
No new model acquisition.
No provider/cloud call.
No protected/archive media.
No production deployment.
No redistribution.
No Gate promotion.
No canonical-main mutation.
No destructive Git.
No force push.

Continue automatically through the versioned authority/support package and
independent gates until either:

- durable READY_FOR_REMAINING_WORK_H3_B05_HANDOFF,
- a genuinely new architecture decision,
- or an external evidence blocker.

Do not ask the owner again for implementation details already resolved above.