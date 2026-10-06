# Processor Binding Digest v2: Bounded Design Repair Proposal

**Task:** `B-AUX-B05-PROCESSOR-BINDING-DESIGN-REPAIR-20261006-G01`
**Status:** `NON-AUTHORITATIVE SUCCESSOR PROPOSAL; ALL OWNER CHOICES PENDING`
**Supersedes for review only:** the design claims in v1 that PB-01 through PB-03 have been repaired. The historical v1 memo, schema, and checklist remain unchanged.
**T1 processor gate:** `STILL_VERIFIED`
**Future candidate-identity processor binding:** `INCOMPLETE`

## Purpose and authority boundary

This memo and `schema.proposal.v2-baux-20261006-g01.json` are a bounded response to PB-01, PB-02, and PB-03 from the independent review at `67c72848ce75da70c90b46b6ae0813e7ad5bd977`. They propose a closed processor/runtime subject input. They do not adopt a digest, change any approved schema, amend T1/T2/T3/T4/T5, compute a candidate digest, admit candidate 224, or authorize implementation or tests. Every field placement, closure rule, fallback, null rule, canonicalization rule, and version choice below awaits owner/design approval.

The exact Gen3 anchor remains `e58dc66c70e878f43bda18c3e6ab70b964d28a0d`. It is sufficient for the already-approved T1 PROCESSOR_BINDING evidence gate, so that gate remains `STILL_VERIFIED`. The same evidence lacks a complete authenticated implementation closure for future candidate identity; that separate status remains `INCOMPLETE`. Neither status implies the other.

## PB-01 disposition: implementation closure and runtime mapping

### Proposed component closure rule

For each component in schema `implementation_closure.components`, a `PRESENT` record denotes a proposed component boundary with: stable logical ID; package/distribution or repository component name; exact version and revision; unique execution ID tied to the Gen3 run; use state; and a closed artifact list. Each artifact entry identifies the loaded Python source/bytecode, extension, shared library, or runtime executable by observed loaded name, kind, and SHA-256 of exact bytes. Evidence metadata must link this list to the exact Gen3 execution (the list itself alone cannot prove that relationship).

The required proposed inventory is explicit:

- `repository_adapter`, `preprocessing`, and `normalization`: exact repository-side files implementing adapter dispatch, image/text preprocessing, and postprocessing/normalization. Paths and Git blob IDs are evidence locators; exact content hashes are identity inputs.
- `transformers_processor`, `transformers_image_processor`, and `transformers_tokenizer`: separately enumerate dynamically dispatched Python modules and any loaded native helpers used by those paths.
- `tokenizers` and `sentencepiece`: each gets a closure when loaded or used. A package being installed is not proof it was used; execution instrumentation must distinguish used, loaded, and merely present.
- `pillow`: include Python transform code and all loaded native image codec/transform libraries that participate in the operation.
- `numpy`: explicitly in scope when ndarray creation, layout conversion, dtype conversion, or a NumPy-mediated route contributes to the tensors. Record the exact NumPy Python/native files. Mark `NOT_APPLICABLE` only with execution-bound evidence that NumPy was not installed/loaded or no candidate-affecting NumPy operation occurred.
- `torch`: include the Python tensor-conversion path and loaded native libraries/kernels on the conversion seam. This proposal binds conversion behavior and runtime implementation, not output smoke observations.
- `torchvision`: explicitly record `NOT_APPLICABLE` with evidence when absent/not loaded/not used, as Gen3 reports absent. If installed and used in a later execution, it requires a full closure.

Closure is complete only if instrumentation captures Python imports plus native loader state (including transitive shared-library dependencies and runtime executables) for the execution, maps each loaded artifact to hashed bytes, identifies dynamically selected implementation paths, and records the observation under the same run/execution identifier. An unresolved import, extension, native dependency, dynamic dispatch target, or unreadable/mutable artifact makes closure incomplete. Current repository files or a package name/version alone cannot be asserted to be the bytes loaded by Gen3.

### Fail-closed version fallback

Normative proposal: if an owner-approved component boundary cannot prove complete loaded-artifact closure, its exact package/runtime version **and** distribution/build identity become identity-bearing, tied to the recorded execution. If those exact values cannot be authenticated to the execution, fail closed: no binding value is admissible. A major/minor line or compatibility observation from one Gen3 run is never evidence of patch or native compatibility. Version-only fallback is itself pending owner approval and cannot be used to certify 224 under this task. Closure and exact-version records must not be mixed to silently excuse gaps.

For absent or unused optional components, use explicit `NOT_APPLICABLE` only with a reason and execution evidence reference; do not use empty values, omitted fields, or null. A component installed but proven unused is not the same claim as absent, and the evidence must preserve that distinction.

### Manifest-v2 projection and no double counting

The Manifest-v2 `runtime_processor_tokenizer_implementation` projection is a distinct subject-level field group with `name`, `version`, `revision`, and `implementation_digest`. Proposal: select the canonical processor/tokenizer runtime implementation record represented by the closed component inventory, require exact equality of those four values with the Manifest-v2 projection, and verify that the projection is covered by the exact Manifest-v2 manifest digest. If Manifest-v2's single projection cannot faithfully identify the selected component, the owner must decide a versioned mapping before any use; do not concatenate or alias several components into this one record.

`processor_binding_digest` remains a separate proposed subject identity input that binds calls and execution implementation. `processor_digest` remains the existing six-file name/content projection (`config.json`, `preprocessor_config.json`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, `spiece.model`). `image_preprocessing_digest` remains SHA-256 of exact `preprocessor_config.json` bytes. Require independent recomputation/equality checks for both existing projections against their existing governing sources; include their values as references in the proposed binding payload only. Do not redefine, alias, or count either projection as an implementation closure digest.

### Gen3 evidence sufficiency

Gen3 records execution behavior, classes, versions, processor asset projections, call arguments, and preprocessing code identity. It does not record the complete loaded Python/native artifact set for all components above nor an authenticated `runtime_processor_tokenizer_implementation` tuple. No present evidence therefore establishes this proposal's complete closure. Whether immutable package artifacts can reconstruct and authenticate those bytes without model execution is unresolved. No reconstruction, digest computation, or candidate-specific admission work is authorized here.

## PB-02 disposition: null, inapplicability, defaults, and strict parsing

The successor schema adds conditional rules for enabled/disabled resize, crop, padding, rescale, normalization, and tokenizer truncation. It also defines the interpretation for fields whose domain needs an explicit `NOT_APPLICABLE` value. This JSON Schema is only a feasible structural layer; prose rules below govern the raw parse and effective-argument semantics.

- **Effective value:** a concrete value actually passed or resolved from an explicit, recorded library/config default before invocation. Defaults must be materialized, never silently omitted from the binding payload.
- **`null`:** permitted only for a nullable call argument whose operation is explicitly disabled and for which the schema's conditional says null represents no effective argument. It is never a synonym for a library default, unknown, missing evidence, or an absent component.
- **`NOT_APPLICABLE`:** a stable enum/string where the field's JSON type is not nullable (for example, disabled resampling or an unused optional package). It means the behavior/argument/component does not apply and requires the corresponding disabled/no-use predicate and evidence. It does not mean unknown.
- **Enabled behavior:** requires the effective argument value. For example, `do_center_crop=true` requires a concrete `crop_size`; `do_pad=true` requires `pad_size`; `do_resize=true` requires effective size/resample; `truncation=true` requires effective `max_length`. A missing field is invalid.

The schema's conditional constraints cannot by themselves validate all semantic implications or raw JSON lexical properties. Before schema validation and before calling repository `canonical_json`, a conforming future implementation must parse UTF-8 JSON with an object-pairs hook that rejects duplicate member names at every nesting level; reject `NaN`, `Infinity`, and `-Infinity` during parsing; reject any non-finite numeric value; validate the closed schema and conditional invariants; materialize the approved effective defaults; then serialize with the approved canonical JSON routine. `canonical_json` sorts/compacts/encodes; it is not the duplicate-key or non-finite input gate. All of this remains a proposal pending implementation authority.

## PB-03 disposition: subject placement and cross-checks

Proposed subject-level mapping, exactly matching the G03 candidate memo at `e3a6612e2c7d99749350c49f8d75b45a6dbc2bfa`: `subject_identity.processor_binding_digest` is a distinct subject input. The processor payload must be cross-checked against (1) Manifest-v2 `runtime_processor_tokenizer_implementation` name/version/revision/digest tuple; (2) Manifest-v2 `processor_digest` and `image_preprocessing_digest` projections, without redefining either; (3) T1 processor evidence and its exact Gen3 execution anchor; and (4) SemanticSpace fields that own dimension, output dtype, and final normalization algorithm/settings. The processor binding may identify raw tensor interface details and normalization implementation code, but it must not duplicate SemanticSpace output fields as a second source of truth. Observed shapes, finiteness, nonzero checks, tolerances, and repeatability remain candidate-specific evidence outside the identity payload.

The equality checks are proposed validation predicates, not an assertion that the referenced authorities currently accept the fields. In particular, the G03 memo is still a candidate and review-pending. Its purpose/final identity/T3 split remains proposed and unresolved; this processor proposal cannot claim adoption of G03 or close its independent identity/T3 boundary. The G03 proposal does not itself authorize processor-digest computation.

## Digest proposal and boundaries

The prior v1 suggestion of sorted compact UTF-8 JSON and a domain-separated SHA-256 may be retained only as a decision item. The v2 schema does not authorize use of any digest formula. If later approved, strict parsing, duplicate rejection, finite-number validation, all cross-record equality checks, exact component closure/fallback checks, and conditional validation must precede canonical serialization. Do not compute a digest or golden vector as part of this task.

No candidate-224 identity or processor digest/admission was computed; no T4/T5 dispatched; no model/provider/cloud/external-evidence/protected-media activity occurred; no approved or original files were changed; no coordination ref was mutated.

## Minimum residual owner-decision packet

1. Approve/revise the exact payload and subject-level placement, including whether a processor binding digest is a distinct input and how it relates to the separate runtime projection.
2. Approve/revise component boundaries, loaded Python/native capture method, execution linkage, artifact closure criteria, and disposition of NumPy and every conversion dependency.
3. Approve/revise exact-version fail-closed fallback and what execution-authentication evidence it requires; explicitly reject any inference from a single compatibility observation.
4. Approve/revise conditional null/`NOT_APPLICABLE`/effective-default semantics and the strict raw JSON parser plus canonical serialization order.
5. Decide where `runtime_processor_tokenizer_implementation` is carried and how its exact tuple is selected/equaled without aliasing the distinct processor and image-preprocessing projections.
6. Resolve the future implementation-evidence sufficiency route without treating Gen3's T1 result as future identity closure.
7. Separately review/adopt or reject G03 and settle its purpose/final identity/T3 split; no answer to this processor packet implies that decision.
8. If adopting any contract, issue coordinated, versioned authority and separate implementation/evidence/execution task packets before code, tests, digesting, T4, or T5.
