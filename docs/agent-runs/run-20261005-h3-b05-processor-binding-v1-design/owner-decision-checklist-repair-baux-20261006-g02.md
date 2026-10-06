# Owner Decision Checklist — Processor Binding v3 Repair Proposal

**Task:** `B-AUX-B05-PROCESSOR-BINDING-DESIGN-REPAIR-20261006-G02`  
**Status:** non-authoritative; pending owner/versioned authority  
**T1 PROCESSOR_BINDING:** `STILL_VERIFIED`  
**Future candidate identity binding:** `INCOMPLETE`

## PB-01a — rescaling and strict parse

- [ ] Approve enabled rescaling requiring a numeric effective factor and disabled rescaling requiring explicit `NOT_APPLICABLE`.
- [ ] Specify the strict UTF-8 parser invariant rejecting duplicate keys at every nesting level and NaN/Infinity before schema validation/canonicalization.
- [ ] Specify finite-number rejection for every numeric leaf before canonicalization.

## PB-01b — closure and fallback

- [ ] Define authenticated evidence that links exact version, distribution/build identity, artifacts/use state, and reason to the same exact execution.
- [ ] Approve closure-complete criteria and treatment of unresolved Python/native/dynamic dependencies.
- [ ] Decide whether exact-version fallback is permitted at all; if so, define its authenticated evidence and fail-closed rules. Major/minor and one-run compatibility are insufficient.
- [ ] Preserve explicit incompleteness reason and distinguish complete closure from fallback.

## PB-01c — Manifest projection

- [ ] Select exactly one inventory component through a versioned, deterministic mapping to Manifest-v2 `runtime_processor_tokenizer_implementation`.
- [ ] Approve exact equality for name, version, revision, and implementation digest; prohibit aggregation/concatenation.
- [ ] Decide any authority change for null/unobserved Manifest revision or implementation digest. Current proposal fails closed.

## PB-02 — conditional fields

- [ ] Approve disabled padding (`false`/`do_not_pad`) requiring `pad_to_multiple_of=null`.
- [ ] Approve enabled padding permitting a positive integer effective multiple or explicit null/no multiple constraint.
- [ ] Specify and version the resampling vocabulary/representation. Until then, enabled resize is blocked; no value is inferred here.
- [ ] Approve effective-value, explicit-default, null, and `NOT_APPLICABLE` semantics for all conditional branches.

## PB-03 — identity boundary

- [ ] Separately review/adopt/reject the provisional subject-level processor binding placement with G03/G04.
- [ ] Keep processor binding, Manifest runtime projection, processor asset projections, SemanticSpace, and candidate observations distinct unless versioned authority says otherwise.
- [ ] Preserve T1 `STILL_VERIFIED` independently from future candidate identity binding `INCOMPLETE`; Gen3 does not establish implementation closure.

## Authority and execution gates

- [ ] Approve payload, canonicalization and any digest formula in versioned authority.
- [ ] Issue separate authority/task packets for implementation, tests, evidence reconstruction, or digesting.
- [ ] Do not infer permission for candidate admission, T4, or T5 from this proposal.
