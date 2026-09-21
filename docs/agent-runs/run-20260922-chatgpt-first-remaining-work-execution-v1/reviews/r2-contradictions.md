# R2 Contradiction Ledger — Lane B ↔ Lane D

## Scope

This ledger compares the frozen B and D lanes against the same canonical-main FVS evidence and records both resolved and unresolved contradictions.

## C-01 — FVS role in Gate-1 versus Gate-3

**Status: RESOLVED / NO CONTRADICTION.**

Lane B: FVS `PARTIALLY_INFORMS` Gate-1 prerequisite context but does not satisfy the missing Gate-0 terminal validity-bearing receipt.

Lane D: individual FVS assertions can `SATISFY` bounded Gate-3 editing/QC properties for the one named FVS run.

These statements address different contracts.

The same milestone can demonstrate source identity, source-native refinement, immutability and bounded preview/QC mechanics while still failing to answer Gate-0's diagnostic retrieval-vs-metadata-baseline question. Therefore:

- `FVS -> Gate0 prerequisite = DOES NOT SATISFY`;
- `FVS -> Gate1 context/workflow precedent = PARTIALLY INFORMS`;
- `FVS -> selected bounded Gate3/FVS assertions = SATISFIES` where D explicitly scopes the assertion;
- `FVS -> Gate3 certification/promotion = DOES NOT SATISFY`.

## C-02 — Human ACCEPT versus "technical preview success"

**Status: RESOLVED / NO CONTRADICTION.**

D records a real human ACCEPT from the separate acceptance lineage as `EDITORIAL_INFERENCE`.

Current-main handoff language says technical preview success does not itself imply visual/audio observation or an editorial decision. D does not infer the ACCEPT from TechnicalQC PASS; it cites a separate human-decision artifact that predates plan construction.

Therefore the two statements are compatible.

## C-03 — Promotion semantics

**Status: CONSISTENT.**

B:
- no Gate-1 winner;
- no Gate-1 promotion;
- real Gate-1 execution remains blocked.

D:
- no Gate-3 promotion;
- M3 is evidence-supported observation only;
- FVS PASS does not self-promote.

No cross-lane promotion leak found.

## C-04 — Evidence classes

**Status: ONE INTERNAL B CONTRADICTION; NO B↔D CONTRADICTION.**

D consistently preserves `MEASURED`, `MATCHED`, `EDITORIAL_INFERENCE`, external-only `VISUALLY_OBSERVED`, absent `AUDIO_OBSERVED`, and availability state `NOT_OBSERVED`.

B's prose does the same, but B's evidence template writes `evidence_class: NOT_OBSERVED`. This is `R2-B-01` and must be corrected before B enters synthesis as accepted preparation.

D does not repeat this defect.

## C-05 — Owner sequencing

**Status: CONSISTENT.**

Gate-1 real benchmark:
1. accepted terminal validity-bearing Gate-0 result/receipt;
2. owner-approved real Gate-1 preregistration/execution;
3. measured result;
4. later human decision on broader study/promotion-like action.

Gate-3 future work:
- F-1...F-5 repair epoch requires explicit owner reopening under current controller state;
- protected/archive execution and production/export have independent owner gates;
- maturity/promotion remains a separate ruling.

Neither lane makes the other Gate's owner decision a prerequisite. No incompatible ordering found.

## C-06 — Production/protected-media boundary

**Status: CONSISTENT.**

B does not treat FVS as production or benchmark evidence. D preserves `production_eligible=false`, `export_eligible=false`, no protected/archive campaign, and no archive-wide claim.

## C-07 — Current main / divergent Gate-local code

**Status: CONSISTENT.**

B correctly treats Gate-1 synthetic candidate code as divergent Gate-local evidence rather than current-main implementation.

D correctly treats current-main FVS code as canonical main evidence while preserving the separate Gate-3 selected historical candidate identity.

No lane collapses candidate branch existence into canonical acceptance.
