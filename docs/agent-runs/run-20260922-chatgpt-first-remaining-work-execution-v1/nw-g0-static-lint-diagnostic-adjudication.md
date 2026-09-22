# NW-G0 Static-Lint Diagnostic Adjudication — GR-02 / IF-02

Date: 2026-09-22

**Coordinator disposition:** PLAN REVISION PAUSED FOR NARROW ARCHITECTURE/AUTHORITY REVIEW

## Verified subject

- Gate-0 controller: `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Author branch: `chatgpt/gate0-plan-revision-v1@a44f5085b08e467468a4023068fd50144c1981ff`
- Current plan-changing head: `65b6cc6d5b1ce42ad5e353c271d8093b5ff7d7ff`
- Current plan blob: `de45e6c4129b18f8ebff3bba7a3022e920fe6b49`
- Certified Revision-7 design: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`

## Adjudication

### SPL1-GR-02

Classification accepted: `FUTURE_RUNTIME_SUBJECT_NOT_OBSERVED`.

The certified design already provides the lawful future retained home: exact N5 `S8_VERIFIER_EXTRACTION_BYTES` retained byte-exact in S13. The current repository does not contain an authorized byte-exact B1 preimage fixture. Portable tests therefore must not claim B1-SATISFIED positive paths by inventing/regenerating the preimage.

This is a bounded future plan correction once architecture review settles IF-02: portable B1 coverage should remain negative/fail-closed, while B1-SATISFIED N5/row-21/full-package paths remain NOT_OBSERVED or environment-gated until a separately authorized future N5 produces the lawful subject.

### SPL1-IF-02

Classification accepted: `ARCHITECTURE_OR_AUTHORITY_GAP`.

Revision-7 provides no retained N4a primitive/home from which a later repository-only verifier can independently rederive the event-level facts needed for P3a/P3b/P4 / Tier-1 rows 2 and 4. Current S7/S9/S8/S11/S12/S10/ledger surfaces do not contain that primitive, and using predicate results as their own verification input would be self-referential.

Therefore the implementation plan must not invent a new field/artifact/edge/node or weaken the row semantics.

## Required next action

Open one narrow architecture/authority review using Superpowers brainstorming.

The review must compare only bounded options for preserving or redefining later verification of the N4a primitive, with explicit consequences for:
- Revision-7 node/edge/schema changes;
- privacy/retention;
- Tier-1 rows 2 and 4;
- runtime ordering;
- read-only re-verification;
- whether a new owner ruling/spec revision is required.

No implementation-plan edits are authorized until that review produces a recommended design candidate and the owner approves it.

Implementation, build/sign runtime, live Stage-B, provider/model execution, Gate promotion, and canonical-main integration remain unauthorized.
