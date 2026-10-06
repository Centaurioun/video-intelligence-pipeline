# B05 v2 design independent review 001

**Run:** `B-AUX-B05-VERSIONED-AUTHORITY-PACKAGE-20261006`
**Lane:** `B05-V2-DESIGN-REVIEW-001`
**Worker mode:** `PEER_THREAD`
**Requested routing:** `gpt-6-luna`, reasoning `medium`
**Observed routing:** `NOT_OBSERVED`
**Candidate:** `1d464ae8bd9640e06ba48bfd1116834a17c43341`
**Candidate tree:** `2b6356939ee55b6f508c3c9a849f7b0d494c89db`
**Owner decision/base:** `94626d7bc79194230703adcd9e806fe29bf8a4b2`
**Disposition:** `NEEDS_REVISION`
**Severity summary:** Critical 0; Important 2; Minor 1.

## Scope and method

Reviewed the exact candidate spec `docs/superpowers/specs/2026-10-06-h3-b05-identity-processor-binding-v2-design.md`, writer receipt `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/design-writer-receipt.json`, and controlling owner decision `docs/decisions/2026-10-06-b05-identity-processor-owner-decision.md`. Read the referenced Manifest-v2 design and plan at `2cd4e7393c15b216ce155a7418c955963423d2f3` and `734d85b9bbb7e975af231240488907135fbd2856`, and the T1/T2/T3, F4R, and Gen3 evidence refs listed by the spec. All cited object IDs resolved in the repository object database; these historical refs are not ancestors of the candidate commit, which is consistent with their role as evidence refs rather than candidate ancestry. Confirmed `space_id` algorithm against `experiments/persistent_local_index/model_space.py::semantic_space_id` at the candidate. No design file, test, schema, decision, main, or controller ref was edited. No candidate-224 identity/admission work was performed.

## Findings

### Important — Processor and gate nested types are not a complete normative schema

**Evidence:** Spec §§2.1 and 4.1–4.2 (spec lines 34–45, 88–123); owner decision §§7, 9–13. The processor root and component key inventories are closed, but the field-level type table is not. For example, §4.2 says “All strings are exact observed/configured values, nonempty where identified” without identifying the fields; “Counts/dimensions/lengths are integers … and have specified positive or nonnegative bounds” does not state those bounds; and `effective_defaults` is called a required closed map without enumerating its keys and value types. The required boolean/string/enum/null types across `tokenizer_contract`, `image_contract`, `feature_interface`, and `runtime_compatibility` are likewise not assigned field-by-field. Separately, §2.1 says each gate has a “distinct checks schema” but defines neither the four exact key sets/types nor the required check-to-evidence/refusal mapping.

**Impact:** An implementation cannot derive a deterministic closed schema and conformance validator solely from this specification. Generic type language allows competing interpretations, despite the owner decision authorizing strict exact-type/null validation and the specification claiming exact field types.

**Required correction:** Add normative nested field/type/enum/null/bounds rules for each processor object, the full `effective_defaults` key inventory, and each gate's `checks` object, or cite exact versioned schemas by immutable path and digest and state that they are normative. Keep unresolved observation separate from schema shape.

### Important — T1–T5 interface and compatibility deltas do not identify the interfaces being versioned

**Evidence:** Spec §5 (lines 131–141), §1 (lines 7–11), and §8 (lines 173–179); owner decision “Authority to produce the versioned package” and “T4/T5 execution authority” (decision lines 321–367). The table states intended behavior for each surface, but does not identify the current T1/T2/T3/T4/T5 interface artifacts, exact successor interface/schema identifiers, dispatch points, or the compatibility impact for existing readers/writers/callers. T1 gate checks, T4 preflight/verifier inputs, and T5 input/output/status interface are especially underspecified. The statement “Keep T4 a single serial node unless a separate owner-authorized plan changes the dependency model” is not tied to the controlling decision, which authorizes package/support work and reserves only canonical H3-B05/T5 dispatch for its owning controller.

**Impact:** The versioning and v1-compatibility assertions are not sufficient to define or review a coherent T1–T5 authority package or establish that current v1 dispatch remains unchanged. The serial-node constraint may be valid planning guidance, but its authority and layer are unclear in this design.

**Required correction:** Give each surface its exact current contract/interface references and v2 successor identifier, define the consumed/produced record and refusal/status interface, state reader/writer compatibility behavior, and source any execution-DAG constraint to the controlling plan/authority. Preserve the explicit ban on B-AUX dispatching canonical T5.

### Minor — Writer receipt does not bind the final reviewed spec revision

**Evidence:** Writer receipt `candidate_subject` (receipt lines 76–80) binds `2cba2e1dd0045da2239973af8a93af1a53c1d0ba` / tree `e9d3e7d632a3f4b16ae49d13383e3f60a43a8fc8` and describes it as the initial spec/receipt commit before receipt finalization. The reviewed candidate is `1d464ae8bd9640e06ba48bfd1116834a17c43341` / tree `2b6356939ee55b6f508c3c9a849f7b0d494c89db`, which is a later receipt update. The spec itself correctly names owner decision SHA `94626d7bc79194230703adcd9e806fe29bf8a4b2` in §10.

**Impact:** The writer receipt alone does not bind the exact final reviewed artifact set; consumers must recover the final commit from branch history.

**Required correction:** Add final candidate SHA/tree (or an explicit finalization record binding them) to the writer receipt. This is a provenance repair and does not alter the design.

## Requirement coverage

- **Field sets/types:** Subject, trust, license, final identity, owner attestation, gate and aggregation top-level fields are enumerated in §2.1. Processor root/component/manifest projection fields are enumerated in §4.1. The exact nested processor and per-gate check types are incomplete (Important finding above). Trust/license v2 top-level fields are explicit and their nested semantics point back to v1 contracts; preserve-v1 requirement is explicit in §§1, 2.1, 5, and 8.
- **Five synthetic vectors:** Required in §3.2 and §8 for subject, trust, license, final identity, and processor binding, with bytes, parsed payload, canonical bytes, domain/preimage, digest, and field explanation. Candidate-224 computation is explicitly prohibited in §3.2 and §7.
- **Identity graph/cycles:** §§2 and 2.2 establish subject → trust/license → final identity → owner attestation → four gates → aggregation; owner attestation, gate outcomes, timestamps, and aggregation are excluded from final identity. T3 v1 stays immutable and T3 v2 is separated in §2.1 and §5. No cycle found.
- **Subject and `space_id`:** §4.3 recomputes from the exact nine SemanticSpace fields before subject hashing. This matches the owner decision §3 and repository `semantic_space_id` (sorted compact UTF-8 JSON, SHA-256). `processor_binding_digest`, Manifest `processor_digest`, image preprocessing, and `space_id` remain distinct. Single raw semantic weight identity is required; multi-weight/set-digest substitute is refused (§4.3).
- **Processor closure/evidence/Manifest mapping:** §4.1 closes the listed payload, component keys, absent/present unions, inventories and use state; requires authenticated same-execution evidence and exact selected Manifest component equality. It correctly refuses missing revision/digest and disallows aliases/aggregation. Authentication envelope mechanism/key provenance and complete dynamic/native closure remain explicitly deferred to an independently governed verifier-support contract (§4.1, §9); until then present components cannot satisfy v1 `CLOSURE_COMPLETE`. This is already the owner-directed fail-closed condition in decision §10, not a new owner decision.
- **Conditional fields/resampling:** §4.2 covers rescale, normalize, resize, crop, pad, padding and defaults. Disabled resize, current unresolved resampling vocabulary, and absent defaults fail closed; no library defaults are assumed. Decision §13 already authorizes a successor representation to admit resize only on specified existing local evidence, exact source/runtime mapping, and independent review. The spec’s phrase “later owner-authorized” is more restrictive than necessary but safe; the conditional owner authority should be stated accurately in a revision.
- **Parsing/canonicalization/number handling:** §§3.1–3.2 require strict UTF-8/no BOM, duplicate-key rejection at all depths, finite values, exact type validation, closed fields, Unicode-preserving compact sorted-key JSON, preserved array order, domain-separated SHA-256, and exact preimage/vector requirements. This aligns with owner decision §7 and explicitly adds raw-byte protections beyond repository object-level helpers.
- **Four independent gates/T5:** §§2.1–2.2 and 5 require four distinct gate IDs and identical identity/purpose bindings; aggregation rejects missing/duplicate/mismatched gates; T5 only admits on all four PASS plus valid exact-purpose attestation and cross-links, otherwise `NOT_ADMITTED`. T5 remains operationally locked pending owning H3-B05 controller dispatch. Gate-specific checks schemas need the exact definitions described above.
- **F4R / cross-area boundaries:** §6 correctly confines F4R to accepted Manifest-v2 publication-integrity evidence for its exact four-path scope, Gen3 to historical processor evidence, and denies implication across gates. §§1 and 5 deny B-AUX canonical dispatch; decision §§321–367 reserve that dispatch to the owning Remaining-Work controller.
- **T1–T5 and v1 compatibility:** v2 support deltas are present in §5; v1 immutability/dispatch is asserted in §§1 and 8. The exact interfaces/caller compatibility map is absent (Important finding above).
- **Acceptance/refusal cases:** §§7–8 cover malformed bytes, duplicate keys, unknown fields, type/null errors, wrong `space_id`, weight substitutions, cross-record mismatch, cycles, gate equality/omission, processor closure, Manifest mapping, resampling, immutable successor, F4R/Gen3 misuse, future versions and candidate-224 non-computation.
- **Stale refs:** Owner SHA `94626d7bc79194230703adcd9e806fe29bf8a4b2` is the reviewed base. The evidence SHAs enumerated in §10 resolve as commit objects; their non-ancestry to the candidate is not itself a stale-ref defect, because §10 labels them as historical evidence refs. The writer receipt’s final-candidate binding is the separate Minor finding above.
- **Scope:** The spec stays within B-AUX contract/schema/verifier-support authority, preserves `NOT_OWNED` canonical H3-B05 execution, and does not compute identity/admission or dispatch T4/T5. No scope expansion identified.

## Verification limits

This is a design review, not exact content/path verification or implementation verification. I did not run tests, calculate a candidate identity, evaluate gates, perform T4/T5, or claim candidate acceptance or canonical execution readiness. `git diff --check`, reviewer receipt JSON parsing, reviewer-artifact path validation, and a secret check apply only to the two reviewer artifacts on this review branch.
