# Processor Binding Digest v4: Bounded Design Repair Proposal

**Task:** `B-AUX-B05-PROCESSOR-BINDING-DESIGN-REPAIR-20261006-G03`
**Status:** `NON-AUTHORITATIVE SUCCESSOR PROPOSAL; OWNER CHOICES PENDING`
**Worker mode:** `PEER_THREAD`
**Routing:** requested `gpt-6-luna` / `medium`; observed `NOT_OBSERVED` / `NOT_OBSERVED`
**Historical proposals:** v1, v2, and v3 remain unchanged. This v4 supersedes their design claims for this review cycle only.
**T1 PROCESSOR_BINDING:** `STILL_VERIFIED`
**Future candidate identity processor binding:** `INCOMPLETE`

## Purpose and authority boundary

This memo, its companion `schema.proposal.v4-baux-20261006-g03.json`, and checklist are non-authoritative design artifacts responding to independent review `ac25979c9251f555d7d18a38ad58f79b7c5c7771`. They do not adopt payload placement, schema, canonicalization, digest formula, component closure, fallback, or implementation. They do not amend approved schemas or T1/T2/T3/T4/T5, authorize tests, compute a digest, decide admission, or settle identity semantics. All decisions remain with the applicable owners and versioned authorities.

The Gen3 evidence anchor `e58dc66c70e878f43bda18c3e6ab70b964d28a0d` supports the already approved T1 `PROCESSOR_BINDING` gate, which remains `STILL_VERIFIED`. It does not establish complete implementation closure for a future candidate identity; that separate candidate identity binding remains `INCOMPLETE`. Gen3's single-run compatibility observation is not evidence of patch, native, or build compatibility.

## PB-01a — rescaling

The successor schema has mutually exclusive conditional branches: when `do_rescale=true`, `rescale_factor` must be a JSON number; when false, it must be the explicit string `NOT_APPLICABLE`. JSON Schema's `number` type does not reject every non-finite value in every parser/validator combination, so this structural rule is not sufficient. A future strict UTF-8 parser must reject `NaN`, `Infinity`, and `-Infinity` at parse time and reject every non-finite numeric value before validation or canonical serialization. This invariant applies to all numeric leaves, including channel values and factors.

## PB-01b — closure, exact-version fallback, and evidence linkage

Each `PRESENT` component record now structurally requires exact `package_name`, `exact_version`, `distribution_build_identity`, `execution_id`, and `execution_evidence_ref`, alongside its artifact inventory and use state. `closure_status` distinguishes `CLOSURE_COMPLETE` from `EXACT_VERSION_FALLBACK_INCOMPLETE`. Complete closure requires a nonempty artifact list and excludes an incompleteness reason. Fallback requires an explicit nonempty `incompleteness_reason`; it retains exact version/build fields and a same-execution evidence reference.

A record is admissible only if its evidence reference is authenticated and links the exact version, distribution/build identity, artifact list (if any), and use observation to that same exact execution. A free-form reference string is only a structural locator, not authentication. Without authenticated linkage, neither closure nor fallback is admissible. Exact-version fallback is a proposed fail-closed option, not approved authority; it cannot be inferred from major/minor equality or one-run compatibility. It does not convert incomplete closure into complete closure. Existing Gen3 material does not establish this future binding.

For optional components, `NOT_APPLICABLE` continues to require a closed reason and execution evidence reference. The distinction among not installed/not loaded, installed but not loaded, and no candidate-affecting operation must be preserved. No empty or omitted component stands for absence.

## PB-01c — deterministic Manifest-v2 component mapping

The proposed `manifest_runtime_projection` now requires `selected_component_id`, chosen from the fixed component keys in the inventory. This is the deterministic selector: exactly one component record is selected; components must not be aggregated or concatenated. The selected component must be `PRESENT`, and its `package_name`, `exact_version`, `revision`, and authenticated implementation digest source must match the Manifest-v2 `runtime_processor_tokenizer_implementation` `name`, `version`, `revision`, and `implementation_digest` exactly. This cross-record equality is a semantic invariant for any future implementation, beyond the selector's schema enum.

Manifest-v2 allows `revision` and `implementation_digest` to be null. This proposal explicitly fails closed when either required source field is null or unobserved. No substitute, empty string, alias, or inferred value is admissible unless separate versioned authority changes that rule. The proposed schema's nonempty revision/digest fields describe the desired binding payload; they do not override null source authority. The selector and mapping rule remain pending owner approval and do not resolve the provisional G03/G04 identity design.

## PB-02 — conditional semantics and executable unresolved resampling gate

The successor schema removes the duplicate disabled-padding branch and tautological `padding` conditional. `padding` values `false` and `do_not_pad` require `pad_to_multiple_of=null`. Enabled padding (`true`, `longest`, or `max_length`) requires the field and permits either a positive integer (an effective multiple) or `null` (explicitly no multiple constraint). A missing value is invalid; `null` is not an implicit default. This resolves the structural branch semantics without claiming a library default.

`resample_vocabulary_status` remains fixed at `UNRESOLVED_BLOCKED_PENDING_OWNER_AUTHORITY`. The schema now conditionally rejects every instance with `do_resize=true` while that status applies, regardless of the `resample` value or type. Its disabled branch continues to require `size=null` and `resample=NOT_APPLICABLE`, so the transport field does not whitelist any resampling value. No vocabulary is invented. A future enabled-resize path can only become admissible after separately versioned owner authority and a corresponding successor proposal revise the status and constraints.

All other enabled/disabled operation branches retain their v2 conditional constraints. Effective values must be materialized from explicit arguments or approved, recorded defaults; `null` is allowed only where the disabled branch explicitly makes it inapplicable; `NOT_APPLICABLE` is not unknown or missing evidence.

Before any future schema validation or call to repository `canonical_json`, strict UTF-8 parsing must reject duplicate object member names at every nesting level and reject `NaN`/`Infinity`/`-Infinity`. Then reject all non-finite numbers, validate the closed schema and semantic cross-record invariants, materialize only approved effective defaults, authenticate execution evidence, check the Manifest mapping and all projections, and only then canonicalize. `canonical_json` is not the raw-input safety gate. The JSON Schema remains proposal-only and cannot encode authentication, finite parsing across runtimes, or cross-record equality by itself.

## PB-03 — provisional placement and distinct projections

The proposal retains the v2 subject-level `subject_identity.processor_binding_digest` placement and distinct processor-binding, `processor_digest`, `image_preprocessing_digest`, Manifest runtime projection, SemanticSpace, and candidate-observation roles only as a provisional option. G03/G04 subject mapping and projection equality checks remain review/adoption-bound; no placement, equivalence, or identity semantics are selected here. No aggregation of component records into the Manifest singular projection is allowed by this proposal.

`processor_digest` remains the existing six-file name/content projection and `image_preprocessing_digest` remains the exact `preprocessor_config.json` byte projection. Neither is implementation closure. SemanticSpace remains the proposed owner for dimension, output dtype, and final normalization settings. Candidate-specific output behavior remains evidence outside identity. These are descriptions of current/proposed boundaries, not amendments to their authorities.

## Finding dispositions

| Finding | Disposition in this successor | Residual boundary |
|---|---|---|
| PB-RECEIPT-01 | Addressed: whitespace cleaned and exact base-to-candidate diff check recorded. | Only the complete successor range is claimed. |
| PB-RECEIPT-02 | Addressed: subject SHA/tree and pre-receipt push observation are distinct; no self-attestation of final receipt commit. | Controller records final receipt-updated tip/tree after push. |
| PB-02-RESAMPLE-GATE | Addressed: unresolved state rejects enabled resize; disabled state requires null size and NOT_APPLICABLE resample. | No vocabulary is invented. |
|---|---|---|
| PB-01a | Addressed structurally: enabled requires number; disabled explicit `NOT_APPLICABLE`; strict finite-number parse invariant stated. | JSON Schema alone cannot guarantee finite-number rejection. |
| PB-01b | Addressed structurally: explicit closure status, exact version/build identity, same-execution evidence reference, incomplete reason, and exact-version fallback branch. | Evidence authentication and fallback admissibility require owner/versioned authority; unauthenticated linkage fails closed. |
| PB-01c | Addressed structurally: deterministic `selected_component_id`, single-record mapping and exact tuple equality rule; null/unobserved Manifest revision/digest fails closed. | Selection/mapping remains owner decision; Manifest authority change would need separate versioning. |
| PB-02 | Addressed: duplicate/tautological padding conditions removed; enabled/disabled multiple semantics explicit; unresolved resize block is executable in schema. | Resampling vocabulary remains unresolved pending owner authority. |
| PB-03 | Preserved as provisional only; T1 and future identity remain distinct. | G03/G04 placement and equality checks remain subject to their own review/adoption. |

## Remaining owner decisions

1. Approve/revise payload contents, subject-level placement, distinct projections, and digest/canonicalization choices.
2. Define and version the authenticated execution evidence mechanism and artifact closure criteria, including dynamic/native dependencies.
3. Decide whether exact-version/build fallback is ever admissible and under what authenticated evidence; no compatibility inference is accepted here.
4. Select exactly one inventory component for Manifest runtime projection and issue authority for exact mapping; decide how null source fields are governed, with current proposal failing closed.
5. Specify and version the resampling vocabulary and representation before enabled resize can be admissible.
6. Separately review/adopt/reject G03/G04 placement and projection equality proposals.
7. Issue distinct implementation, tests, evidence reconstruction, digesting, and any T4/T5 task packets only after authority decisions.

No implementation plan or tests are included or authorized. The `jsonschema` Python module is unavailable in the selected environment; schema meta-validation was not run. JSON syntax parsing and targeted structural checks are recorded in the terminal receipt.

## Forbidden-action attestation

No candidate identity or processor-binding digest was computed; no admission decision or T4/T5 dispatch occurred; no model execution/download, provider/cloud call, external evidence retrieval, or protected-media activity occurred. No canonical main, Atlas, contract registry, or area coordination ref was mutated. Historical v1/v2 files and approved schemas/product/test code were not edited.
