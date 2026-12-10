# R232 Pilot Lifecycle Consolidation Report

## Disposition

`READY_FOR_R232_CONSOLIDATED_LIFECYCLE_REVIEW`

R232 consolidates the supervised synthetic phase lifecycle around one authority-bound `PilotRunBudget`, strengthens immutable snapshot and runtime identity checks, adds operation-boundary authority revalidation, and exercises a supervised model-free lifecycle and consumed-attempt refusal. The verified R228/R230/R231 and adjacent retrieval suites pass. This is synthetic/model-free evidence only; no model or media was loaded or accessed.

The R223 receipt-first startup contract is not yet composed end-to-end into the R231 phase lifecycle. Both currently use the same deterministic `ModelFreeRuntimeFactory` primitive, but R223 requires a `VerifiedPilotAuthority`, R223 candidate binding and qualification receipt, direct-modality profile pair, and `VerifiedPilotPreconstruction`; R231 phase execution uses `PilotBuildAuthority`/`PilotRetrievalAuthority` and a synthetic fixture profile pair. R232 did not bridge these distinct authority and profile contracts or create a third runtime-construction path. This integration finding remains open for Architect review. The live runtime reconstruction gap remains `NOT_IMPLEMENTED`.

Fresh review of the first R232 candidate found that an identical second window bind could reuse the same BUILD authority for a second full workload. The budget now treats window reservation as one-shot, and a regression test attempts a second build under the same authority and confirms refusal before the second index root is created. A fresh review of implementation candidate `83aab4b6eb2a2147665c0983d6d8c86adc4b8e81` (tree `3e947d5d9b0960393328b774344823ec76908201`) confirmed the correction and found no other material source/test findings. The reviewer did not run tests.

## Changes

- Start the single `PilotRunBudget` when BUILD authority is verified, and reuse it through retrieval authority verification, index construction, snapshot authentication, runtime construction, and query retrieval. Account for signed window limits and expose limits/window counts in the budget snapshot.
- Remove the duplicate index-local timer/state. Check runtime and authority before and after material lifecycle stages, including encoding and ranking; latch authority changes and expiration as terminal refusals.
- Make `AuthenticatedPilotIndexSnapshot` immutable and bind the sealed runtime to the exact build authority, retrieval authority, snapshot digest, and shared budget. Reject arbitrary objects with matching descriptive attributes before encoder invocation.
- Extend attempt reservation evidence with the evidence-root digest.
- Add a supervised child-process model-free lifecycle and consumed-attempt replay refusal, plus a timeout case preserving partial output and terminal reservation state.
- Amend the Lead Controller Continuity Protocol with the Owner's permanent delegated authority and bounded-attempt requirements. This documentation amendment is separately checkpointed.

## Verification

- Focused index and supervised lifecycle suite after one-shot build correction: `17 passed`.
- R228/R231 initial focused suite: `55 passed`.
- Final broader pilot and video retrieval suite after the one-shot reservation correction: `196 passed in 2.88s`.
- `git diff --check`: passed.
- The model-free tests use test-owned signing/status fixtures and synthetic profiles. They do not establish production trust, real model behavior, real-media retrieval quality, or actual runtime reconstruction.

## Scope and evidence limits

No actual-model inference, model loading, real/protected media access, provider request, model download, production activation, Gate promotion, or canonical-main integration occurred. The pre-existing protected model/encoder/qualification files were not edited. Source-native timing protections and immutable source policy remain unchanged.

See the accompanying `R232_LIFECYCLE_CONSOLIDATION_RECEIPT.md` for exact candidate and checkpoint evidence.
