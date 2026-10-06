# Independent Review: Processor Binding v2 Successor Proposal

**Task:** `B-AUX-B05-PROCESSOR-BINDING-DESIGN-REVIEW-20261006-G02`
**Worker mode:** `PEER_THREAD`
**Routing:** requested `gpt-6-luna` / `medium`; observed `NOT_OBSERVED` / `NOT_OBSERVED`
**Disposition:** `NEEDS_CHANGES` — bounded amendments are required before the proposal is ready for owner decision.

## Scope and provenance

The task packet was read from B-AUX coordination ref `5dd2f0f80359b030c6a37fc8098e9ff6c8d2ff04`. The exact review base is `51eadb4f5dfb25f66394e09cba39832faa357b15` / tree `b7f52563458c4723f1edf22ac3f47176e1528d99`. The subject repair proposal is `1c78c1c278cdefa2a9280d7f63fdaea87f59d4f2` / tree `d46ae7c407d688072aba9ffdbfeadb33ba2dd4fc`.

Reviewed the repair memo, checklist, and v2 schema at the subject commit; v1 design/schema/Gen3 coverage map at `4af4c90d47eac0531191c11c76516c2590d70e37`; prior PB-01/PB-02/PB-03 review at `a5e6b2846c80c567f6e10c865b91feb6f4f9cc58`; processor repair reconciliation at coordination ref `5dd2f0f80359b030c6a37fc8098e9ff6c8d2ff04`; G03 proposal at `e3a6612e2c7d99749350c49f8d75b45a6dbc2bfa` and its review reconciliation; G04 amended identity owner packet/review at `2f7e09b960ab4932753d289cb00e65aac2cbc4b3` and `9bbfd7ba`; and the Gen3 evidence anchor `e58dc66c70e878f43bda18c3e6ab70b964d28a0d`. The v2 JSON parses successfully as JSON. No candidate, approved schema, test, or authority file was changed.

## Findings

### [P1] Enabled rescaling accepts the explicit inapplicable marker

`image_contract.rescale_factor` permits either a number or `NOT_APPLICABLE`, but `allOf` constrains only the disabled case (`do_rescale=false`). Thus a schema-valid payload can say `do_rescale=true` and `rescale_factor="NOT_APPLICABLE"`, contrary to the memo's rule that enabled behavior requires its effective argument. `channelValues` and `rescale_factor` also accept non-finite numbers at the schema layer; the strict parser prose correctly requires rejecting them before canonicalization, but this constraint needs to be part of the required future validation contract.

**Required amendment:** add the enabled rescale implication requiring a finite numeric factor, and state the corresponding cross-field validation as an invariant alongside the schema. Keep disabled-state `NOT_APPLICABLE` explicit.

### [P1] Incomplete closure and version fallback are not auditable from the schema

For `closure_complete=false`, `fallback_identity` is any nonempty string. The schema does not require that it contain the exact version plus distribution/build identity, nor that those values be authenticated to the same execution. `execution_id` is an unconstrained string and there is no execution-evidence reference on the component record; the prose's required binding between artifact list, loaded bytes, and exact execution is therefore not represented. An incomplete closure can still carry an empty `artifacts` list without making the missing closure reason explicit. These gaps weaken the memo's fail-closed claim: a generic fallback string could satisfy the structure without establishing the claimed identity.

**Required amendment:** make fallback fields explicit and closed (including exact version and distribution/build identity), require an execution-linked evidence reference and a reason for incomplete closure, and state that unauthenticated fallback means no admissible binding. Preserve the distinction between closure evidence and exact-version fallback; neither one-run compatibility observation nor major/minor equality is sufficient.

### [P1] Manifest runtime projection lacks a deterministic record-selection interface

The memo appropriately treats Manifest-v2 `runtime_processor_tokenizer_implementation` as a separate projection with exact `name`, `version`, `revision`, and `implementation_digest` equality checks. However, it leaves the “canonical processor/tokenizer runtime implementation record” selection as an owner decision without defining a selector or proving how one inventory component maps to that tuple. The schema holds the tuple separately from the component inventory and does not identify the selected record. Also, the frozen Manifest-v2 schema at `a0d0977c` permits `revision` and `implementation_digest` to be null, while the proposed binding projection requires nonempty revision and a SHA-256 digest; the memo does not explicitly state that either null source value makes binding inadmissible. Consequently, implementations could choose different components or aggregate meanings while both claiming equality, or disagree on the disposition of a null authority value. The G03/G04 identity proposals do not resolve this processor-runtime mapping and remain review/adoption-bound.

**Required amendment:** specify a deterministic mapping identifier/selection rule from the closed component inventory to the exact four-field projection, explicitly fail closed if required Manifest-v2 fields are null, or mark the mapping as unresolved and prohibit use until separately versioned authority defines it. Do not concatenate multiple components into the singular Manifest projection.

### [P2] Some conditional rules are redundant or leave semantic constraints implicit

The tokenizer `padding` conditional at `allOf/2` restates the same enum already imposed by the field and has no effect. The paired `pad_to_multiple_of` conditions are duplicate constraints for disabled padding; enabled padding permits either a positive integer or null without prose clarifying which effective argument cases make null valid. The schema also permits arbitrary strings for enabled `resample`, though the packet calls for closed enums and this behavior appears to have a bounded vocabulary. These do not negate the useful newly added resize/crop/pad/truncation/normalization constraints, but they leave room for distinct accepted payloads.

**Required amendment:** remove tautological conditions, define the effective-versus-inapplicable rule for `pad_to_multiple_of`, and close `resample` to an agreed enum or numeric representation. Confirm all operation flags have enabled-effective-value and disabled-inapplicable rules.

## Assessment against review requirements

- **PB-01:** Repair materially improves the proposal by enumerating repository code, processor/image processor/tokenizer, Tokenizers, SentencePiece, Pillow, NumPy, Torch, and torchvision, and by requiring Python/native loader capture and execution linkage. Gen3 coverage still correctly states that complete closure is not established. The fallback structure and Manifest projection selection remain insufficiently auditable (findings above).
- **PB-02:** The schema is closed at object boundaries and now relates truncation, resize, crop, padding, rescale, and normalization flags to nullable/explicit absent values. The prose correctly says strict UTF-8 parsing must reject duplicate keys and NaN/Infinity before schema validation/canonicalization, and explicitly does not attribute this to `canonical_json`. Enabled rescale currently violates that stated rule; some conditional semantics remain vague.
- **PB-03:** The proposed `subject_identity.processor_binding_digest` placement is stated and consistently kept separate from `processor_digest`, `image_preprocessing_digest`, Manifest runtime implementation, SemanticSpace fields, and candidate-specific output observations. The memo appropriately treats equality checks as proposed predicates, not current authority. G03 remains provisional; G04's owner packet review does not adopt this processor proposal.
- **T1 and future identity:** The exact Gen3 anchor `e58dc66c70e878f43bda18c3e6ab70b964d28a0d` remains sufficient for the already-approved T1 processor evidence gate (`STILL_VERIFIED`). Future candidate-identity processor binding remains `INCOMPLETE`; Gen3 does not establish missing closure, and no version compatibility can be inferred from its single observed run.

## Disposition

`NEEDS_CHANGES`. The proposal has substantially repaired the framing of PB-01 through PB-03 and preserves the authority boundaries, but the enabled-rescale schema hole, underspecified fail-closed fallback, and non-deterministic Manifest runtime mapping prevent approval as a closed, auditable successor design. This disposition is a peer recommendation only; it does not reject owner adoption or confer authority. The review should be rerun after the bounded amendments.

## Forbidden-action attestations

No candidate-224 identity or processor-binding digest was computed; no candidate admission was made; no T4/T5 dispatch, model execution/download, provider/cloud call, external-evidence retrieval, or protected-media activity occurred. No canonical main, Atlas, contract registry, or area coordination ref was mutated. Only this review memo and the unique task receipt are in the write domain.
