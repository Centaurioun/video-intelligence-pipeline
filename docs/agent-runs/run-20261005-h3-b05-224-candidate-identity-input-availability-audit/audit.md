# H3-B05 224 Candidate Identity Input Availability Audit

**Task:** `H3-B05-224-CANDIDATE-IDENTITY-INPUT-AVAILABILITY-AUDIT`
**Type:** `READ_ONLY_PREPARATORY`
**Status:** `COMPLETE_NO_IDENTITY_COMPUTED`
**Scope:** Exact repository evidence only. No contract change, digest/hash computation, model execution, or external lookup.

## Decision

**Can an approved candidate identity be computed today without inventing any missing current-byte/digest fact? NO.** Two independent barriers apply: (1) the proposed `h3-b05-candidate-identity.v1` payload/serialization is explicitly unapproved and existing approved records do not define the composite hash; (2) candidate-bound current v2 manifest/digest values and complete processor invocation/code binding are unavailable. Historical digests and a semantic `space_id` do not cure either gap.

No implementation candidate SHA is a model candidate identity. In particular, F3's reported commit `f3a63d2b3960bd64eaace1a97950d20e1c956e3e` identifies code; its manifest preflight receipt marks it `REPORTED_NOT_VERIFIED`, not a 224 identity or an exact verified pass.

## Field availability map

Statuses are evidence classifications for the *proposed field value*, not approval of the proposed schema. `HISTORICAL_ONLY` means the exact candidate record retains a prior value but current local bytes/current v2 binding were not established. The proposed contract's own `schema_version` and `purpose` remain unapproved.

| Proposed field | Classification | Exact evidence / gap |
|---|---|---|
| `schema_version` | `BLOCKED_ON_ARCHITECTURE_APPROVAL` | `architecture-gap-proposal.md` explicitly labels `h3-b05-candidate-identity.v1` a proposal requiring approval. No approved composite-identity version. |
| `purpose` | `BLOCKED_ON_ARCHITECTURE_APPROVAL` | Owner decision permits a bounded local-synthetic evidence policy, but does not approve this payload or make the proposed purpose a candidate-hash input. Exact purpose/hash recipe is not approved. |
| `manifest_schema_version` | `INTERFACE_AVAILABLE_VALUE_PENDING` | Frozen Manifest v2 schema is `protected-model-release-manifest.v2` (T1 schema freeze); there is no exact current 224 v2 manifest instance. |
| `model_identity` | `HISTORICAL_ONLY` | Candidate register records `google/siglip-base-patch16-224`; historical exact register ref is commit `cab6a51e9018330012c77d495ddcc9b0955a9e8f`. |
| `frozen_revision` | `HISTORICAL_ONLY` | Register/processor binding record `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`; this does not establish current platform semantics or bytes. |
| `raw_weights_content_sha256` | `HISTORICAL_ONLY` | Historical register/artifact binding records `2c63cb7d…c2af8`; current-byte verification is absent. It is a per-file historical digest, not an approved composite identity. |
| `weight_set_manifest_digest` | `BLOCKED_ON_MANIFEST_T4` | v2 parser interface/helper exists, but no validated candidate v2 manifest has supplied this value. Historical v1 aggregate differed from the single-file semantic-space weight digest. |
| `processor_digest` | `HISTORICAL_ONLY` | Historical value `4806b21b…ea7980` in candidate register and processor binding; processor binding remains `PROCESSOR_BINDING_INCOMPLETE`. |
| `image_preprocessing_digest` | `HISTORICAL_ONLY` | Historical value `d11ccb80…3b14a`; the binding does not bind the invoking code or full call arguments. |
| `text_preprocessing_contract` | `HISTORICAL_ONLY` | Register records `padding=max_length`; historical smoke gives padding side/right and shape `[1,64]`, not full invocation. |
| `embedding_dim` | `HISTORICAL_ONLY` | Register records `768`; old smoke/output contract is historical and not a current-byte manifest binding. |
| `dtype` | `HISTORICAL_ONLY` | Register records `float32`; same limitation. |
| `normalization` | `HISTORICAL_ONLY` | Register records `l2`; same limitation. |
| `space_id` | `HISTORICAL_ONLY` | Register records `3840a0f4…cfe5a`; this is the semantic-space identifier under the nine-field contract, not `candidate_identity_sha256`. |
| `source_file_set_digest` | `BLOCKED_ON_MANIFEST_T4` | Manifest v2 defines the field/projection; no validated current 224 v2 manifest/digest. |
| `release_file_set_digest` | `BLOCKED_ON_MANIFEST_T4` | Same; exact staged/published release is not evidenced. |
| `role_assignment_digest` | `BLOCKED_ON_MANIFEST_T4` | Same; v2 role enum/projection exists, but no current validated manifest instance. |
| `source_release_transformation manifest SHA-256` | `BLOCKED_ON_MANIFEST_T4` | No candidate v2 transformation object/digest. v2 permits null only for identical source/release projections, which has not been established for current bytes. |
| `full_release_manifest_digest` | `BLOCKED_ON_MANIFEST_T4` | v2 projection/helper is defined, but no exact validated 224 manifest exists from which to obtain it. |

`BLOCKED_ON_MANIFEST_T5` applies to the *new versioned candidate-admission evidence object* and its binding of the v2 manifest, digests, verifier identity, and separate selection/license/acquisition authority refs; T5 is not the producer of the underlying file-set digests. `BLOCKED_ON_OWNER_DISPOSITION` applies to a 224-specific trust/license/use disposition and remains open. `NOT_OBSERVED` applies to current-byte revalidation and some processor invocation evidence; `BLOCKED_ON_ARCHITECTURE_APPROVAL` applies to the proposed composite hash recipe. These are separate from the table's field-value classifications.

## Current processor bindings

Exact historical `processor-binding.json` evidence (at `cab6a51e9018330012c77d495ddcc9b0955a9e8f`) records:

- Classes: `SiglipProcessor`, `SiglipImageProcessor`, `SiglipTokenizer`; revision above.
- Processor and image-preprocessing digests above; token limit 64; image size 224×224; RGB, resize, resample value 3, rescale factor `0.00392156862745098`, normalize with mean/std `[0.5,0.5,0.5]`.
- Text evidence: `padding=max_length`, right padding, observed input shape `[1,64]`.
- Runtime/library versions were recorded in that smoke evidence (Python 3.14.7, Transformers 5.17.0 and listed supporting packages); those are historical environment observations.
- Only observed call args were `padding=max_length`, `local_files_only=true`, and `trust_remote_code=false`. Missing: complete text and image invocation kwargs, text truncation value, image overrides, and captured `return_tensors`.
- Image crop is not explicitly recorded. Preprocessing code identity is explicitly `NOT_OBSERVED_IN_SMOKE_RECEIPTS`, including the invoking source path and SHA-256.
- Record status is `PROCESSOR_BINDING_INCOMPLETE`; do not promote the digests to a complete current processor binding.

## Current manifest bindings

There is no exact current 224 Manifest-v2 document in the inspected repository evidence. The T1 freeze at `2f5f89d5a5a22af5f33f422fe2f6c2434bff41b9` freezes the closed v2 schema and individual digest projections. T2 parser code at `a90f9d6b16d170c7f6a2f4c3f7ad01f14afe6673` provides strict JSON parsing (duplicate-key and non-finite rejection), literal v1/v2 dispatch (v2 requires explicit enablement), pinned schema validation, canonical JSON, and projections/helpers for raw weight content, weight-set, role assignment, source-set, release-set, and full-manifest digests. File records use relative path, role, byte size, and SHA-256; projection records are ordered by UTF-8 path bytes. The v2 schema separates source and release sets and roles, requires the six processor/tokenizer paths, and has explicit transformation/null rules. These are parser/schema capabilities, not evidence that any 224 input was read, accepted, staged, or hashed by that implementation.

The historical 224 artifact binding lists **nine** source regular files: seven runtime files (`model.safetensors`, `config.json`, `preprocessor_config.json`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, `spiece.model`) plus `README.md` and `BIG_VISION_LICENSE.txt` as auxiliary evidence. It records no symlinks/hardlink aliases and a closed seven-file runtime set at that historical observation. Manifest v1 could not represent that exact nine-file source while keeping the two auxiliary files non-runtime, and its aggregate weight digest differed from the historical single-file semantic `weights_sha256`. This is historical membership/evidence, not a current local enumeration. Do not assert that the current tree has the same membership or bytes.

## F3: what it verifies and does not establish for 224

F3's reported code commit changes `experiments/persistent_local_index/protected_model_release.py` and its tests, with commit subject “recompute semantic identity for transforms.” Its purpose is a generic implementation milestone within the manifest-v2 verifier sequence. The manifest T4 preflight receipt explicitly marks F3 `REPORTED_NOT_VERIFIED`; exact remote durability plus exact `VERIFIED_PASS` are prerequisite to T4.

Even if F3 is later verified, it can establish only the implementation's tested T3 file-set/transform verification behavior at that exact code candidate. It does **not** establish current 224 file bytes or membership, run the verifier on 224, produce the 224 Manifest-v2 record, prove the processor binding complete, approve a candidate identity formula, establish trust/license owner disposition, or admit/authorize model execution. An implementation SHA is not a model identity digest.

## Manifest T4 and T5 outputs

Per the approved implementation plan at `734d85b9bbb7e975af231240488907135fbd2856`:

- **Manifest T4** (after F3 exact verified pass) is to stage only a complete verified file set into an explicitly opted-in synthetic destination, re-enumerate and digest the staged closed set, refuse existing/racing generations, atomically publish a fresh generation, reopen/reverify published output, and expose a bounded offline CLI with deterministic integrity/refusal output. It must preserve source bytes/metadata and report integrity only, never admission. It produces the evidence from which validated source/release digests and a release verification result can be bound; F4 freezes that capability/result format.
- **Manifest T5** adds versioned candidate-admission evidence binding the v2 manifest schema/digest, raw/set/processor/preprocessing/space/source/release/role/transformation digests, verifier/tool identity, status, and separate selection/license/acquisition authority references. It adds identity regressions and must preserve existing `SemanticSpace`/loader semantics. Without each independent authority, result remains not admitted; F5 freezes the evidence schema/result digest.

These are planned outputs, not present 224 outputs.

## Trust and license bindings

The 2026-10-05 owner decision approves a B+D evidence approach and bounded local-synthetic scope, but explicitly does not approve a 224 trust root, license/use disposition, byte admission, processor, manifest, or final candidate admission. Trust-root and license-disposition design/schema slots can bind candidate identity and exact purpose once available; they do not derive it.

Still required for 224 after an identity hash is legitimately available: immutable successor candidate-specific trust-root and license/use records that bind the approved identity/revision/hash and exact purpose; retain historical acquisition/model-card/Big Vision license evidence as historical inputs; establish current-byte coverage against the approved manifest; record required local source/platform evidence and residual assumptions; review applicable terms/coverage and runtime dependency license inventory as required by the approved policy; complete the owner disposition; and keep acquisition authority separate. The planning records note current platform revision semantics/publisher controls and current applicable license coverage as evidence gaps where relied upon. Unknown training-data terms alone are not an automatic blocker under the owner decision, absent known prohibition or explicit policy. No external lookup or legal conclusion is made here. Trust/license success would not close processor, manifest, or acquisition/selection gates.

## Missing current inputs and first computable point

Missing now: current exact source/release tree enumeration and bytes; validated v2 manifest instance and its component/full digests; complete processor call/code identity; exact approved composite identity schema/payload/canonical serialization/hash construction; exact F3 `VERIFIED_PASS`; and candidate-specific trust/license/owner successor records. A current-byte rehash is expressly outside this task, so this audit does not fill it.

**First legally computable point:** only after an owner-approved versioned candidate-identity definition exists and all its required values are supplied by a validated, frozen 224 Manifest-v2 instance/current-byte verification and complete required processor binding. For the planned implementation path, the earliest eligible inputs arise after T3's exact candidate is accepted (F3 must first be verified, then T3 must produce and verify the candidate-specific closed sets/digests); T4 publication/reverification and F4 establish integrity of the release output, and T5/F5 provides the versioned admission-evidence binding. Do not compute at the current preflight stage. A specific hash operation still requires task authority and must use the approved implementation, not this diagnostic.

## Dependency path

1. Resolve `P-H3-B05-CANDIDATE-IDENTITY-CONSTRUCTION-UNSPECIFIED` through explicit architecture/owner approval of a versioned exact field/type/null/canonicalization/domain-separated digest contract; the current proposal alone grants no authority.
2. Establish remote durability and exact `VERIFIED_PASS` for F3 commit `f3a63d2b3960bd64eaace1a97950d20e1c956e3e`; do not treat its report as PASS.
3. Complete authorized Manifest T4 against an exact 224 source under its boundaries, producing validated v2 source/release membership/digests and fresh synthetic generation verification while preserving source.
4. Complete Manifest T5 versioned evidence binding (including the approved identity construction and independent authorities); freeze the candidate evidence. If the approved identity contract requires any additional processor/code/current-term inputs, resolve those before computation.
5. Only then compute and bind the candidate identity and issue immutable trust/license successors; independently close all gates before any future admission decision.

Steps 2 and 3 are implementation/evidence dependencies; step 1 is the current authority blocker. This task authorizes none of those follow-on executions.

## Problems

- `P-H3-B05-CANDIDATE-IDENTITY-CONSTRUCTION-UNSPECIFIED` — approved authorities require equal `candidate_identity_sha256` bindings but do not define its composite construction; proposed recipe is not approved.
- `P-H3-B05-CANDIDATE-IDENTITY-MANIFEST-BINDING-UNRESOLVED` — current 224 has no validated v2 manifest/component digest set.
- `P-H3-B05-224-CURRENT-BYTES-NOT-OBSERVED` — historical artifact digests/membership are not a current-byte verification.
- `P-H3-B05-224-PROCESSOR-BINDING-INCOMPLETE` — exact call set and preprocessing code identity are absent; record says incomplete.
- `P-T4-DEPENDENCY-F3-UNVERIFIED` — F3 remains reported, not exact verified pass, per preflight receipt.
- `P-H3-B05-224-TRUST-LICENSE-DISPOSITION-PENDING` — policy approach approved; candidate-specific successor records and final disposition remain pending.

## Durable handoff

This audit is the durable handoff. Next action: architecture authority must approve or replace the candidate-identity construction before any computation; separately verify F3 and continue the authorized manifest dependency chain. `PUSH_STATUS` for this report is recorded in `receipt.json` and must be updated only after an authorized non-force checkpoint.
