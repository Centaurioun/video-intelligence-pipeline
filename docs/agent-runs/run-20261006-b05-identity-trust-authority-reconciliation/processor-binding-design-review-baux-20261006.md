# Independent Review: Processor Binding Digest v1 Design

**Task:** `B-AUX-B05-PROCESSOR-BINDING-DESIGN-REVIEW-20261006-G01`
**Worker mode:** `PEER_THREAD`
**Routing:** requested `gpt-6-luna` / `medium`; observed `NOT_OBSERVED` / `NOT_OBSERVED`
**Verdict:** `REVIEW=NEEDS_CHANGES`
**Disposition:** bounded design repair required before this packet is ready for owner decision.

## Scope and authority

Reviewed the processor-binding proposal at `4af4c90d47eac0531191c11c76516c2590d70e37` (design, schema proposal, owner checklist, and Gen3 coverage map); the processor/identity reconciliation at the same commit; the amended candidate-identity checklist and independent architecture review; and the current B-AUX evidence reconciliation plus G02/G03 identity task packets from coordination ref `1e1a96cef5dbc44fe9512c86c4cfee30470c1918`. The review task packet was read from coordination ref `15989349cbedb79c5486996a561160c0fe899455`.

The review branch starts at exact base `edde2579e8eb3ccd8954685b267e379afd6a159f`, tree `8d5531678fbbb2ce269605457b5f752e7429d1fb`. The proposal's source commit is an ancestor evidence commit; this branch's base does not contain the proposal files. No proposal, schema, product, or test path was edited.

## Findings

### [P1] Implementation identity fields do not establish complete implementation closure

The prose requires content digests over exact source artifacts and complete file sets for dynamically dispatched Python and native behavior. The schema instead gives `processor_implementation`, `image_processor_implementation`, `tokenizer_implementation`, `pillow_image_transform`, and `torch_tensor_conversion` only SHA-256 string types. It does not define the closed artifact membership, loaded-module discovery/binding rule, package name/version/revision record, native-library boundary, or evidence that the hashed files were the files loaded by this execution. A matching digest string therefore cannot establish the closure claimed by the proposal.

The reconciliation separately identifies Manifest-v2 `runtime_processor_tokenizer_implementation` (`name`, `version`, `revision`, `implementation_digest`) as not fully evidenced. The schema does not map its fields or verification to that record. Nor does it explain whether NumPy's array/conversion behavior is in scope, despite NumPy being present in the frozen runtime evidence and the tensor conversion seam being identity-bearing. The current field set also leaves the exact patch versions outside identity while the required native implementation closure is unresolved; one major/minor observation is not evidence that relevant patch/native changes are behavior-equivalent.

**Required correction:** define an auditable closure for each behavior-bearing component, including how loaded Python and native artifacts are captured and tied to the execution; reconcile the required Manifest-v2 runtime implementation record; account for every candidate-affecting conversion dependency or justify its exclusion; and make exact-version fallback/compatibility behavior normative where digest closure cannot be proved. If this cannot be closed for v1, narrow the claim and make the uncovered component/version an explicit fail-closed condition. Keep new identity placement and policy subject to owner approval.

### [P1] Schema does not encode the proposal's null and duplicate-key invariants

The schema permits `null` for tokenizer `max_length` and `pad_to_multiple_of`, and for image `crop_size` and `pad_size`, but has no conditional predicates tying those nulls to the corresponding disabled/inapplicable behavior. It also does not require non-null values when those operations are enabled. The prose says null is allowed only as a canonical inapplicability representation and duplicate keys must be rejected, but JSON Schema operates on parsed objects and cannot detect duplicate raw JSON members. The existing `model_space.canonical_json` implementation sorts keys, uses compact separators, and emits UTF-8-safe JSON (`ensure_ascii=False`); it does not itself reject duplicate input keys or non-finite numbers (`json.dumps` default behavior permits NaN/Infinity).

**Required correction:** add explicit cross-field validity rules for each nullable argument and specify a strict raw-input parse/validation stage that rejects duplicate keys and non-finite numbers before canonical serialization. Freeze the exact distinction between `null`, `NOT_APPLICABLE`, and an effective default so two implementations cannot accept different payloads for the same digest contract.

### [P2] Placement into the layered candidate identity and runtime cross-checks need an explicit interface

The processor design says its digest is intended as an input to a separately proposed candidate identity, but does not state the exact field and validation relationship when consumed by the current layered-identity design. The G02/G03 packets place processor binding among the subject identity inputs, while the final admission identity additionally binds exact trust/license records and purpose. The processor-binding proposal should specify that its digest is a subject-level input and must be cross-checked against the governing Manifest-v2/runtime and T1 evidence, without implying that this design resolves G03's broader circularity or receives owner approval from it.

**Required correction:** record the intended subject-level field mapping, all equality checks against existing Manifest-v2 and SemanticSpace projections, and the separate evidence references needed to prove the digest's source bytes. Keep the final admission identity, exact-purpose disposition, and gate aggregation under the separate G03/owner decision boundary.

## Assessment against the review questions

- **Payload/schema closure:** top-level objects generally use `additionalProperties: false`, and known members have types. That does not close the behavior-to-artifact mapping described above. Optional implementation/runtime objects have explicit absent forms, but absence of a dependency is not consistently tied to a no-use assertion.
- **T1 versus future identity:** the proposal and reconciliation correctly preserve `PROCESSOR_GATE_STATUS=STILL_VERIFIED` separately from `CANDIDATE_IDENTITY_PROCESSOR_BINDING=INCOMPLETE`. This distinction must remain unchanged. Gen3 evidence satisfies the previously approved T1 processor evidence gate; it does not approve the proposed digest formula or establish the still-missing implementation closure.
- **Version scope:** major/minor plus source digests could be a proposed policy only after artifact closure and compatibility fallback are specified. Existing evidence establishes one runtime observation, not equivalence across patch versions or native variants.
- **Serialization:** domain separation with a literal NUL and the repository's sorted compact UTF-8 JSON convention is coherent as a proposal. The repository function alone is not a strict duplicate-key/non-finite validator; the proposal needs to specify the pre-serialization gate. No digest or golden vector was computed.
- **G02/G03 compatibility:** the processor-binding digest can be a subject identity input as contemplated by the G02/G03 packets. This review does not decide trust/license record ordering, exact-purpose placement, final identity semantics, or owner approval.
- **Evidence sufficiency:** the coverage map correctly marks processor/tokenizer/library implementation digests as unobserved and keeps current candidate sufficiency false. Do not infer that these digests can be reconstructed from current repository files unless their exact bytes are authenticated as the bytes loaded during Gen3.

## Owner-decision readiness and minimum repair packet

The memo is not ready for owner decision in its current form because the central implementation-closure claim and several closed-payload invariants cannot be verified from the schema. A bounded repair should provide:

1. The component-by-component artifact closure and runtime-record mapping, including an explicit decision for native code and NumPy/conversion behavior.
2. Exact null/inapplicability predicates and a strict duplicate-key/non-finite parsing rule preceding use of `canonical_json`.
3. A normative version fallback rule where relevant implementation bytes cannot be captured, plus evidence for any compatibility-line exclusion.
4. The subject-level field mapping and independent cross-checks against Manifest-v2, T1 processor evidence, and SemanticSpace, without deciding the separate final admission identity.

Residual owner decisions remain: approve or replace the closed payload and implementation boundary; approve or replace the version-line policy; decide whether runtime identity is carried here or in a separate mandatory binding; approve the canonicalization/domain formula; and determine whether preserved artifacts can support candidate-specific evidence without rerunning a model. All remain proposals. T1 stays `STILL_VERIFIED`; future candidate identity stays incomplete. Accepted F4R remains exactly within its Manifest-v2 publication-integrity scope. T5 remains locked, candidate 224 remains uncomputed and not admitted, and no T4/T5 action is authorized here.

## Forbidden-action attestations

No candidate-224 processor-binding or identity digest was computed; no admission decision was made; no T4/T5 dispatch, model execution/download, provider/cloud call, external evidence retrieval, protected-media access, or coordination-ref mutation occurred. Only the assigned review memo and unique receipt are changed on this branch.
