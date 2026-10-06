# H3-B05 Candidate Identity and Processor Binding v2 Design

**Status:** Owner-authorized versioned design specification; implementation and independent acceptance remain outstanding.
**Authority:** `docs/decisions/2026-10-06-b05-identity-processor-owner-decision.md` (base commit `94626d7bc79194230703adcd9e806fe29bf8a4b2`).
**Scope:** B-AUX-owned T1/T2/T3/T4/T5 contract, schema, and verifier support for the exact local-synthetic candidate-admission purpose.  224-specific identity construction/admission, canonical H3-B05 execution dispatch, Atlas/main mutation, and Gate promotion are outside this specification.

## 1. Normative boundary and versioning

This document specifies v2 successors for identity and predecessor evidence contracts. It preserves every existing v1 schema, record, verifier, plan, and historical result byte-for-byte. A v2 reader MUST dispatch on an exact version literal; it MUST NOT reinterpret v1 as v2 or silently upgrade records. New contract support requires separately versioned T1/T2/T3/T4/T5 artifacts and independent review plus exact verification before operational use.

The sole permitted purpose is the exact literal `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION`. B-AUX owns these adjacent contract/support changes only. `RESP-20261006-C-BAUX-0004` remains `NOT_OWNED` for canonical H3-B05 execution. This specification grants no candidate execution, T4/T5 dispatch, or T5 admission authority.

Normative requirements below derive from the owner decision. Historical T1/T2/T3, Manifest-v2, F4R, and processor Gen3 artifacts provide compatibility/evidence context only. The schema and verifier successors must label observed facts separately from policy and must encode unknown required inputs as `NOT_OBSERVED`; unknown is never a value to hash.

## 2. Identity graph and dependency order

The graph contains these distinct immutable payloads/records:

1. `subject_identity_v2`: exact technical/model/representation subject, including `processor_binding_digest` and semantic-space fields.
2. `trust_root_record_v2`: subject-bound and exact-purpose-bound trust record, without final identity or owner attestation.
3. `license_disposition_record_v2`: subject-bound and exact-purpose-bound substantive license evidence/disposition, without final identity or owner attestation.
4. `admission_candidate_identity_v2`: subject digest + exact purpose + exact full trust-record digest + exact full license-record digest.
5. `owner_attestation_v2`: separate post-identity attestation, bound to final identity and purpose and referencing the exact license record digest; excluded from identity digest.
6. Four independent gate results: `PROCESSOR_BINDING`, `MANIFEST_V2`, `SOURCE_TRUST`, `LICENSE_USE`; then a non-identity aggregation result.

Construction order is strict: validate and freeze subject inputs → recompute and verify `space_id` → hash subject → finalize and digest trust/license records → hash final identity → create owner attestation → independently evaluate four gates → aggregate. Trust/license correction, subject change, purpose change, or any digest-bound evidence change creates immutable successor records and a new final identity; it never edits a record in place. Gate results, aggregation, verifier/execution timestamps, and owner attestation are not final-identity inputs.

### 2.1 Closed payload field contract

All objects are JSON objects with closed key sets (`additionalProperties=false` semantics at every nested object). The following field inventory is normative; no extension fields are permitted without a new schema version.

| Object | Required fields and exact types | Null / value rules |
|---|---|---|
| Subject v2 | `schema` string=`b05-candidate-subject.v2`; `model_identity` nonempty string; `immutable_revision` lowercase 40-hex string; `manifest_v2_digest` lowercase 64-hex; `raw_weights_content_sha256` lowercase 64-hex; `semantic_weight_identity_sha256` lowercase 64-hex; `processor_binding_digest` lowercase 64-hex; `image_preprocessing_digest` lowercase 64-hex; `semantic_space` closed object; `space_id` lowercase 64-hex; `role_assignment` closed object; `full_release_manifest_digest` lowercase 64-hex | Every digest is required and non-null. `raw_weights_content_sha256` is the single approved semantic raw-weight identity. No weight-set digest substitutes for it. |
| `semantic_space` | Exactly the established nine-field projection: `model_identity` string; `frozen_revision` string; `weights_sha256` lowercase 64-hex; `processor_digest` lowercase 64-hex; `image_preprocessing_digest` lowercase 64-hex; `text_preprocessing_contract` string; `embedding_dim` positive integer; `dtype` string; `normalization` string | All required and non-null. These names and their canonical values match `experiments/persistent_local_index/model_space.py::SemanticSpace`. For B05's one-file case, `weights_sha256` is the raw weight-content digest as required by the Manifest-v2 design. This nine-field projection is not extended with `processor_binding_digest`; that is a separate subject field. |
| `role_assignment` | `runtime_weight`, `runtime_processor_tokenizer_asset`, `auxiliary_evidence`: arrays of nonempty relative-path strings | All required; paths unique across roles; no nulls. Exact closed-set/file rules remain those of Manifest-v2. |
| Trust root v2 | Exact closed top-level keys: `schema`, `schema_version`, `trust_model`, `purpose`, `decision_id`, `immutable_record_id`, `owner_decision_ref`, `owner_identity`, `decision_timestamp_utc`, `platform`, `repository`, `model_identity`, `immutable_revision`, `subject_identity_sha256`, `closed_file_list_digest`, `artifact_digest`, `semantic_digest`, `digest_interpretation`, `evidence_references`, `acquisition_receipt`, `trust_assumptions`, `non_claims`, `supplemental_evidence`, `authority`, `review_state`, `revocation_triggers`, `supersedes`, `superseded_by`; exact version literals `h3-b05-source-trust-root-record.v2` and integer `2` | Retain the nested v1 field types, enum values, closedness, and conditional null semantics for every unchanged field. Replace the v1 `candidate_identity` object with required non-null `subject_identity_sha256` lowercase 64-hex. No final candidate identity or owner-attestation record. Nulls remain only where the referenced v1 nested schema expressly allows null, including historical evidence states; a `NOT_OBSERVED`/`UNRESOLVED` required gate fact cannot PASS. |
| License disposition v2 | Exact closed top-level keys: `schema`, `record_id`, `candidate`, `subject_identity_sha256`, `purpose`, `record_metadata`, `supersession`, `components`, `known_restrictions`, `required_notices`, `training_data_rule`, `authority_boundary`; exact schema literal `h3-b05-license-disposition-record.v2` | Retain v1 nested field types, enums, conditional null semantics, and substantive restriction/notice/training-data/authority rules. `candidate` retains only `model_identity` and `immutable_revision`; final identity is bound by the separate `subject_identity_sha256`. Remove v1 `owner_disposition` entirely. No `candidate_identity_sha256` anywhere in this record. `unknown_alone_blocks=false` for training-data provenance; known applicable prohibitions and unfulfilled applicable notices block. |
| Final identity v2 | `schema`=`b05-admission-candidate-identity.v2`; `subject_identity_sha256` 64-hex; `purpose` exact enum; `trust_root_record_sha256` 64-hex; `license_disposition_record_sha256` 64-hex | Exactly these fields. No nulls, gate outcomes, timestamps, verifier/aggregation outcome, owner attestation, or extra context. |
| Owner attestation v2 | `schema`=`b05-owner-attestation.v2`; `record_id` nonempty string; `candidate_identity_sha256` 64-hex; `purpose` exact enum; `license_disposition_record_sha256` 64-hex; `owner_decision_ref` closed repository-evidence reference; `owner_identity` closed object; `status` enum `APPROVED_FOR_EXACT_LOCAL_PURPOSE`, `DECLINED`, `PENDING`, `REVOKED`, `UNRESOLVED`; `decision_timestamp_utc` RFC3339 UTC string or null only while status is non-final; `supersession` closed object | All listed fields required. Null timestamp is legal only for `PENDING` or `UNRESOLVED`; approval/decline/revocation require timestamp and authority reference. Attestation is not identity-hashed. |
| Gate result v2 | `schema`=`b05-admission-gate-result.v2`; `gate_id` exact one of four gate IDs; `status` enum `PASS`, `FAIL`, `NOT_OBSERVED`, `UNRESOLVED`; `candidate_identity_sha256` 64-hex; `purpose` exact enum; `evidence_record_sha256` 64-hex; `checks` closed object; `evaluated_at_utc` RFC3339 UTC string | All required/non-null. Each gate ID has a distinct checks schema; `PASS` requires every applicable required check true and no unresolved required evidence. Four results are separate records; no gate substitutes for another. |
| Aggregation v2 | `schema`=`b05-admission-aggregation.v2`; `candidate_identity_sha256` 64-hex; `purpose` exact enum; `gate_result_digests` closed exact four-key object of 64-hex digests; `owner_attestation_sha256` 64-hex; `status` enum `ADMITTED`, `NOT_ADMITTED`; `evaluated_at_utc` RFC3339 UTC string | All required/non-null. `ADMITTED` iff all four referenced gate results independently PASS and bind the same final identity/purpose, all record edges validate, and owner attestation is valid and approved for that exact purpose. Else `NOT_ADMITTED`. |

The T2 v2 nested definitions are copied exactly from `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/source-trust-root.schema.json` at T2 ref `007049681d9fb24133f9a1d8bd626eef58829053`, except for the listed version, schema, and subject-binding edits. The T3 v2 nested definitions are copied exactly from `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/license-disposition.schema.json` at T3 ref `67a0a405c436395f9d38e767479d8b8bce3044e2`, except for the listed version, candidate-binding, and owner-split edits. Every v2 schema must inline those definitions and remain recursively closed; a `$ref` may target only a definition in the same versioned schema package. The owner-attestation v2 schema separately enumerates its `owner_identity`, authority/evidence references, and supersession members. Gate-specific `checks` objects are each enumerated in the successor T1 schema. No free-form object or string may stand in for a typed reference. Exact instance-level evidence values for candidate 224 are `NOT_OBSERVED` until independently acquired/verified under separate authority.

### 2.2 Equality and cycle rules

Verifier MUST enforce:

- trust and license `subject_identity_sha256` equal the computed subject digest;
- trust and license `purpose` equal the final identity purpose exactly;
- final identity predecessor digests equal SHA-256 digests of the complete canonical trust/license record payloads, including every field in the adopted v2 schema;
- final identity `subject_identity_sha256`, purpose, and both predecessor digests equal their verified source objects exactly;
- owner attestation candidate digest, purpose, and license digest equal the final identity values exactly;
- all four gate result candidate digests and purpose values exactly equal the final identity values;
- aggregation references exactly one result of each gate ID, with no duplicate/missing gate, and every referenced digest matches the result bytes;
- any mismatch, unresolved required value, malformed input, or unsupported version yields fail-closed `NOT_ADMITTED` and a typed refusal, never a best-effort repair.

## 3. Strict parsing, canonical JSON, and digest domains

### 3.1 Raw bytes and validation order

Every identity/evidence JSON byte stream is first decoded as strict UTF-8 (no BOM, no replacement decoding). Before object construction, a parser MUST reject duplicate object member names recursively, malformed UTF-8/JSON, `NaN`, `Infinity`, `-Infinity`, and all non-finite numeric values. It then validates exact JSON types (including boolean distinct from integer), closed schemas, version literal, conditional null semantics, and cross-record invariants. Unknown fields are rejected. The verifier MUST NOT pass raw untrusted bytes directly through an ordinary JSON parser that discards duplicate-key evidence.

Only fully validated objects may be canonicalized. Canonical output is UTF-8 JSON with Unicode preserved (`ensure_ascii=false`), object keys sorted lexicographically by Unicode code point, arrays preserved in declared order (unordered set-like path arrays must be independently validated and sorted by their governing contract before they enter identity), separators `,` and `:` with no whitespace, JSON booleans/null lower-case, finite numbers only, and no trailing LF. No Unicode normalization is applied to arbitrary strings. Where path collision checks require NFC/casefold, they are an independent Manifest-v2 filesystem rule and do not rewrite identity strings.

This follows compatible repository conventions in `src/gate0/canonical_json.py` (`sort_keys`, compact separators, UTF-8, no non-finite values, no line terminator for `canonical_bytes`) but adds strict raw-input duplicate-key and byte-decoding checks before object materialization. Current helper validation after a Python object exists cannot detect duplicate source keys.

### 3.2 Domain-separated formulas

For each closed payload `P`, let `C(P)` be the exact canonical bytes above, `D` the exact ASCII domain string below, and `H(x)=lowercase_hex(SHA-256(x))`. Digest is `H(ASCII(D) || 0x00 || C(P))`. The domain bytes include no BOM, whitespace, or newline. The digest field itself is not part of its payload. Record digests cover the complete record payload; no projection or omitted field is permitted.

| Digest | Exact domain string | Payload |
|---|---|---|
| Subject | `h3-b05:subject-identity:v2` | `subject_identity_v2` |
| Trust record | `h3-b05:trust-root-record:v2` | complete trust-root record v2, excluding external digest envelope only |
| License record | `h3-b05:license-disposition-record:v2` | complete license disposition record v2, excluding external digest envelope only |
| Final identity | `h3-b05:admission-candidate-identity:v2` | exact five-field final identity object above |
| Owner attestation | `h3-b05:owner-attestation-record:v2` | complete owner attestation record v2 |
| Gate result | `h3-b05:admission-gate-result:v2` | complete gate result record v2 |
| Aggregation | `h3-b05:admission-aggregation:v2` | complete aggregation record v2 |
| Processor binding | `h3-b05:processor-binding:v1` | exact closed processor-binding payload in §4.1 |

The final identity value is named `candidate_identity_sha256`. Its own payload does not carry this value. Each standalone evidence record digest is stored in its external reference/envelope and is not recursively inserted into the payload it hashes. Golden vectors MUST publish: input JSON bytes; parsed typed payload; exact canonical bytes in hex and UTF-8; domain bytes; concatenated preimage hex; expected lowercase SHA-256; and a per-field explanation. Required vectors cover subject, trust, license, final identity, and processor binding. Values must be synthetic fixtures; never publish or calculate the candidate-224 digest in this design task.

## 4. Processor binding v1, included by subject v2

### 4.1 Exact payload closure

The processor payload schema literal is `h3-b05-processor-binding.v1`, and the domain is `h3-b05:processor-binding:v1`. The root is closed and requires exactly:

- `schema_version`;
- `model_binding`: `model_identity`, `immutable_revision`;
- `asset_digest_refs`: `processor_digest`, `image_preprocessing_digest` (cross-check references only; neither digest is redefined);
- `processor_load_policy`: `local_files_only`, `trust_remote_code`;
- `classes`: `configured_processor`, `runtime_processor`, `configured_image_processor`, `runtime_image_processor`, `configured_tokenizer`, `runtime_tokenizer`;
- `tokenizer_contract`: `backend`, `model_max_length`, `padding`, `padding_side`, `truncation`, `max_length`, `add_special_tokens`, `stride`, `is_split_into_words`, `pad_to_multiple_of`, `return_tensors`, `return_token_type_ids`, `return_attention_mask`, `return_overflowing_tokens`, `return_special_tokens_mask`, `return_offsets_mapping`, `return_length`, `effective_defaults`;
- `image_contract`: `do_convert_rgb`, `do_resize`, `size`, `resample`, `default_to_square`, `do_center_crop`, `crop_size`, `do_rescale`, `rescale_factor`, `do_normalize`, `image_mean`, `image_std`, `do_pad`, `pad_size`, `input_data_format`, `data_format`, `disable_grouping`, `return_tensors`, `effective_defaults`, `resample_vocabulary_status`;
- `feature_interface`: `text_method`, `text_input_keys`, `image_method`, `image_input_keys`, `tensor_framework`;
- `runtime_compatibility`: `python`, `transformers`, `torch`, `pillow`, `tokenizers`, `sentencepiece`, `torchvision`;
- `implementation_closure`: `components`, `manifest_runtime_projection`.

`components` has exactly these component keys: `repository_adapter`, `preprocessing`, `normalization`, `transformers_processor`, `transformers_image_processor`, `transformers_tokenizer`, `tokenizers`, `sentencepiece`, `pillow`, `numpy`, `torch`, `torchvision`. Each component record has explicit `presence`, `package_identity`, `exact_version`, `distribution_build_identity`, `implementation_digest`, `closure_status`, `artifact_inventory`, `execution_evidence`, `use_state`, and `incomplete_reason`. Exact unions/conditional rules are:

- absent component: `presence=ABSENT`; package/version/build/digest null; empty inventory; `closure_status=NOT_APPLICABLE`; execution evidence null; `use_state=NOT_USED`; incomplete reason null;
- present component: all package, exact-version, build, evidence and use fields required; `use_state=USED`; every artifact inventory entry is a closed tuple of `relative_path`, `byte_size` (nonnegative integer), and lowercase SHA-256; duplicate inventory paths forbidden;
- admissible v1 present component requires `closure_status=CLOSURE_COMPLETE`, nonempty exact artifact inventory and authenticated execution evidence. `EXACT_VERSION_FALLBACK_INCOMPLETE` always refuses v1 identity/admission, even if version strings match. It remains a representable diagnostic state only, never an admissible branch;
- `execution_evidence` is a structured authenticated same-execution envelope binding execution identity, package/component identity, exact version, distribution/build identity, complete artifact inventory/digests, and observed use/load state. An unauthenticated reference string or post-hoc assertion is not sufficient. Authentication mechanism and trust key/root must be provided by an independently governed verifier contract; absent verifier support => fail closed, not inferred trust.

`manifest_runtime_projection` is exactly one selected Manifest-v2 inventory component, represented as `selected_component_id`, `name`, `version`, `revision`, `implementation_digest`. Mapping is deterministic and selects exactly one inventory component for Manifest-v2 `runtime_processor_tokenizer_implementation`; require byte-for-byte string/value equality of component name/package identity, exact version, revision, and implementation digest. No aggregation, concatenation, aliases, or substitution. If authoritative Manifest revision or implementation digest is null, missing, or `NOT_OBSERVED`, processor gate and identity construction refuse. No value is invented.

These payload fields keep `processor_binding_digest`, Manifest-v2 `processor_digest`, `image_preprocessing_digest`, SemanticSpace, Manifest runtime projection, and candidate output observations distinct. No aliases are permitted. Processor digest occupies subject identity only by the owner-approved `processor_binding_digest` field.

### 4.2 Processor field types and conditionals

- All strings are exact observed/configured values, nonempty where identified; versions are exact strings, not ranges. Revisions/digests use lowercase full SHA forms where the source contract defines them.
- Counts/dimensions/lengths are integers excluding booleans and have specified positive or nonnegative bounds. Arrays have exact declared order or explicit sorted order; unique input-key arrays are unique.
- Every numeric scalar/array entry is finite. `do_rescale=false` requires `rescale_factor="NOT_APPLICABLE"`; `true` requires finite JSON number (integer or decimal) observed as effective value.
- `do_normalize=false` requires both `image_mean` and `image_std` exactly `"NOT_APPLICABLE"`; `true` requires finite channel arrays of the governed length and each std > 0.
- `do_resize=false` requires `size=null`, `resample="NOT_APPLICABLE"`. `do_resize=true` is inadmissible in this v1 contract unless a later owner-authorized and independently reviewed successor defines exact source literal and resolved runtime meaning. Current existing evidence does not establish an admissible resampling vocabulary; therefore enabled resize is rejected. Never assume PIL/Transformers defaults.
- `do_center_crop=false` requires `crop_size=null`; true requires explicit positive dimensions. `do_pad=false` requires `pad_size=null`; true requires explicit positive dimensions.
- `padding` is exactly one of `true`, `false`, `longest`, `max_length`, `do_not_pad`; `padding_side` is `left|right`. Disabled padding requires `pad_to_multiple_of=null`. Enabled padding permits a positive integer effective multiple or explicit null meaning no multiple constraint. No omitted/null/default ambiguity is allowed.
- Explicit, defaulted, null, and `NOT_APPLICABLE` values remain distinguishable. `effective_defaults` is a required closed map of each consumed effective default to its exact source (`EXPLICIT_ARGUMENT` or `OBSERVED_LIBRARY_DEFAULT`), raw configured value, and resolved runtime value. Unknown defaults refuse.

### 4.3 Subject semantic-space recomputation and weights

`space_id` is transitively part of subject and final identity. The subject carries the exact nine `semantic_space` fields in §2.1 and recorded `space_id`. The verifier recomputes it as SHA-256 of the UTF-8 encoding of compact sorted-key JSON for that exact nine-field object, using the existing `SemanticSpace` algorithm; then it requires equality with the recorded value before subject hashing. For the one-file B05 subject, the `weights_sha256` field MUST equal `raw_weights_content_sha256`. `processor_digest` and `image_preprocessing_digest` remain distinct semantic-space fields; the new `processor_binding_digest` is an additional subject field and is not substituted for either. No free-floating `space_id` is acceptable.

The currently accepted semantic raw-weight identity is mandatory for v1. Exactly one semantic weight artifact is supported. Multi-weight subject or any attempt to replace raw semantic weight identity with `weight_set_manifest_digest` is refused. A future multi-weight contract must version both SemanticSpace and subject identity with new cross-checks/vectors.

## 5. T1/T2/T3/T4/T5 support deltas

| Surface | v2 support contract |
|---|---|
| T1 | Version admission/gate contract to v2. Retain approved benchmark-selection/policy meanings and independent four-gate status. Every gate result carries exact final identity and purpose. Add duplicate-key/raw UTF-8/type/canonical/hash/cross-record validators. T1 historical `PROCESSOR_BINDING=STILL_VERIFIED` evidence remains precisely scoped and does not imply v2 candidate processor closure. |
| T2 | Add trust-root record v2 as a closed immutable successor. Preserve substantive v1 trust model `B_PLUS_D`, evidence coverage and non-claims; add required subject digest and exact purpose. Digest complete canonical v2 record under trust domain. Exclude final identity and owner attestation. Revoke/correct only by immutable successor links. |
| T3 | Preserve v1 schema/record unchanged. Add separate license evidence/disposition record v2 and exact-purpose owner attestation v2. License record includes substantive evidence, restriction/notice/training-data rules and authority boundary but no final identity/owner attestation. Owner attestation follows final identity and references exact license record digest. Hash complete license record bytes. |
| T4 | Version the preflight/test matrix and verifier interfaces to validate strict parsing, all cross-record links, processor closure, and four independent gate outputs. Keep T4 a single serial node unless a separate owner-authorized plan changes the dependency model. The T4 implementation/test preflight artifacts are inputs to future work, not execution authorization in this task. |
| T5 | Version T5 preflight/plan interface to consume exact subject/final identity, exact-purpose owner attestation, all four gate results, and validated digests/equality links. `PASS` only when construction succeeds, all gates PASS, owner attestation approved, and every cross-record check succeeds. Every other state is fail-closed `NOT_ADMITTED`. T5 remains operationally locked pending separate owning H3-B05 controller dispatch after independent review and exact verification. |

Purpose is directly present in final identity and exact-purpose predecessor trust/license records, then indirectly affects final identity through their digests. Purpose must equal exact literal in owner attestation and all four gate records. Same subject under another purpose retains subject identity but produces different predecessor records and a different final identity.

## 6. Manifest-v2, F4R, and evidence boundaries

Manifest-v2 remains the authority for exact artifact release inventory, role assignment, file-set digests, and publication-integrity semantics. Its v2 implementation uses its own established JSON parser/canonical projections; those digest domains are not aliases for this identity graph. The processor mapping in §4 is an exact equality bridge only. `F4R_VERIFIED` continues to mean accepted Manifest-v2 publication-integrity evidence for its exact four-path scope; it is not processor-binding closure, trust/license PASS, candidate identity, T5 admission, or a basis to widen paths.

Processor Gen3 is historical processor-gate evidence. It does not by itself define `processor_binding_digest`, authenticate the full closure required here, or assert current local runtime state. Exact processor revision, implementation digest, package/build identity, and execution linkage are `NOT_OBSERVED` unless a future assigned verifier observes them from authorized local bytes. No network, download, provider call, or protected/archive media is part of this design.

## 7. Refusal semantics and adversarial acceptance matrix

Verifier returns a structured refusal code and status `NOT_ADMITTED`; it performs no identity/admission computation after any required input fails validation. It must not repair data, coerce types, fill defaults absent approved evidence, drop unknown fields, or continue with partial predecessor material.

| Case | Expected result |
|---|---|
| Invalid UTF-8, BOM, malformed JSON, duplicate key at any depth, NaN/Infinity, non-finite exponent/number | Reject before schema/canonicalization; `NOT_ADMITTED`. |
| Unknown root or nested field, wrong schema literal/version, missing required key, bool used as integer, integer/string where number type disallowed | Reject closed schema; no digest output. |
| Required value null or `NOT_OBSERVED`; ambiguous default; invalid null/status combination | Reject input; do not hash sentinel as evidence. |
| Recomputed `space_id` differs from recorded value or semantic fields mismatch model/revision/weight digest | Reject subject; no final identity. |
| Missing/raw weight-set substitute/multiple semantic weights | Reject v1 subject; do not alias set digest. |
| Trust or license purpose/subject mismatch; missing predecessor digest; digest computed from projection only | Reject cross-record graph. |
| v1 license record treated as v2, embedded owner field present in v2 license record, or owner attestation included in final identity | Reject version/closure/cycle violation. |
| Owner attestation created before final identity, wrong purpose/identity/license digest, or invalid status/timestamp/authority pairing | Reject; owner gate not PASS. |
| Any gate binds another final identity/purpose, duplicate gate ID, missing gate, gate omission, or PASS with unresolved evidence | Reject aggregation; `NOT_ADMITTED`. |
| Processor present component lacks authenticated same-execution evidence, exact closure, full artifact inventory, exact version/build, or loaded/used state | `PROCESSOR_BINDING=FAIL` or `NOT_OBSERVED`; reject candidate identity/admission as required. |
| `EXACT_VERSION_FALLBACK_INCOMPLETE`, major/minor match, one-run success, patch similarity, or native-library plausibility offered as closure | Refuse v1; do not infer compatibility. |
| Manifest mapping selects zero or >1 component; alias/aggregation; any tuple mismatch; Manifest revision/digest null/unobserved | Reject processor binding and subject construction. |
| Enabled resize with current unresolved semantics; disabled resize with non-null size or non-`NOT_APPLICABLE` resample | Reject processor payload. |
| Disabled rescale without `NOT_APPLICABLE`; enabled non-finite factor; disabled padding with non-null multiple; enabled padding with nonpositive multiple | Reject processor payload. |
| Correction mutates prior trust/license/attestation/gate record bytes or changes digest without successor and new identity | Reject immutable-successor chain. |
| F4R used as trust/license or admission proof; Gen3 used as processor formula; any one gate treated as implying another | Reject scope/authority misuse. |
| Candidate 224 fields absent or any identity/admission request during design/support phase | Record `NOT_OBSERVED`; do not calculate or admit. |

## 8. Golden-vector and compatibility requirements

The implementation successor must include deterministic, entirely synthetic golden vectors for subject, trust root, license disposition, final identity, and processor binding, with the complete byte/preimage evidence listed in §3.2. It must additionally test changed-byte successor invalidation, changed-purpose final-identity change, same subject/same evidence repeatability, duplicate keys, Unicode-preserving serialization, object-key reorder invariance, array-order sensitivity, strict finite numbers, conditional null rules, cross-record equality, single-component Manifest mapping, single-weight refusal, and T5 fail-closed aggregation.

Compatibility tests must prove all v1 artifacts remain byte-identical and v1 dispatch behavior is unchanged. V2 readers reject unsupported future versions. No v2 result is silently down-converted to v1.

## 9. Explicit `NOT_OBSERVED` inputs and residual contracts

At this design boundary the following must remain explicit `NOT_OBSERVED` until a future assigned, authorized implementation observes them: candidate-224 identity digest; exact local package/component distribution/build inventory and authenticated execution envelope; exact implementation digests where Manifest sources are null; actual runtime effective processor defaults; enabled-resize exact source value and resolved runtime meaning; candidate-specific trust/license successor records and owner attestation; all four v2 gate results; T5 aggregate result. Do not infer these from G03/G04 proposals, Gen3 history, F4R, model names, package-version similarity, or current public documentation.

The processor same-execution authentication envelope's signature/key trust mechanism, identity-key provenance, and complete dynamic/native dependency discovery procedure require a separately specified verifier-support contract before implementation can claim authenticated closure. Until then, present processor components cannot satisfy v1 `CLOSURE_COMPLETE`. This is a deliberate fail-closed prerequisite, not permission to invent an authentication method.

## 10. Consumed authority and evidence references

The exact owner decision is controlling. Proposal/review/evidence lineage consumed for reconciliation:

- Owner decision commit/base: `94626d7bc79194230703adcd9e806fe29bf8a4b2`.
- G03 identity proposal subject: `2f7e09b960ab4932753d289cb00e65aac2cbc4b3`; G04 candidate terminal: `b1597a9091139c548bc187e786efea10156f2ae4`; G04 identity review terminal: `e4e781bbff8b15942d2729d2aeb12c38c3a0c800` (APPROVE of owner packet only).
- Processor v4 G03 repair terminal: `d7ea191dd38f683024fc45b2a31acd0229a44a21`; G04 independent review terminal: `040595638e31cb026cff6bf49e3b29ee1dba4b13` (APPROVE of proposal quality only).
- Current B-AUX Goal as pinned in base: `.orchestration/area-control/goals/B-AUX-GOAL.md`.
- Approved trust/license policy authority: `e94e1125630836ada8ef219305da47f9e6ba8b27`; T1 policy implementation/evidence ref `cab6a51e9018330012c77d495ddcc9b0955a9e8f`.
- T2 implementation/evidence ref `007049681d9fb24133f9a1d8bd626eef58829053`; T3 implementation/evidence ref `67a0a405c436395f9d38e767479d8b8bce3044e2` (v1 historical only).
- Manifest-v2 design/ref in implementation plan: `2cd4e7393c15b216ce155a7418c955963423d2f3`; plan `734d85b9bbb7e975af231240488907135fbd2856`.
- Accepted F4R evidence: `5545fc1ce4ebfddcde3b8c7f0dfd44a5fd01eccb`.
- Processor Gen3 evidence: `e58dc66c70e878f43bda18c3e6ab70b964d28a0d`.
- Existing repository canonical JSON implementations inspected at pinned base: `src/gate0/canonical_json.py`, `src/gate0/identity.py`, `src/gate3/authority.py`, `src/gate3/runmanifest.py`.

These version references identify evidence consumed; they do not independently adopt a schema or grant execution authority. If a later contract revision changes a consumed contract/path fingerprint after this spec base, mark dependent in-flight implementation `STALE_IN_FLIGHT` and reconcile before proceeding.

## 11. Acceptance and non-claims

This specification is accepted as the design basis only after an independent architecture review and exact content/path verification. That acceptance does not mean implementation is complete, inputs are observed, candidate identity exists, any gate passes, or T5 admits. Do not claim review, verification, or acceptance in this writer task. Preserve v1 history and the operationally locked T5 boundary.
