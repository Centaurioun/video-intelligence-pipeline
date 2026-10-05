# Execution ledger — B-AUX T4 publication protocol reconciliation

Plan: `docs/superpowers/plans/2026-10-06-baux-manifest-v2-t4-publication-protocol-reconciliation-plan.md`

## Pre-flight

- Task 1 produces authority refs consumed by Tasks 2–4: consistent.
- Task 2 produces publication state-machine/test oracle consumed by Task 3: consistent.
- Task 3 produces T4R/F4R execution authority consumed by Task 4: consistent.
- No product/shared-authority write interface is consumed by this plan.

## Task 1

Status: complete.

Validation:
- future T4R implementation base = exact F3 `547bffd0bb819bf31ad23b592ac7dac985ef0525`;
- all listed T4 repair/checkpoint candidates = diagnostic-only / not accepted / not execution base;
- final failed candidate `c3c35bdf197524032963f12d18f13e58b5b92173` explicitly present;
- original implementation-plan branch still at `734d85b9bbb7e975af231240488907135fbd2856`;
- original approved design commit still `2cd4e7393c15b216ce155a7418c955963423d2f3`.

Ruling: `11d392b7e152c792670abf1fcac4d0258bf70108` is recorded only as an intermediate repair checkpoint observed as the exact repair3 base, because no stronger creation receipt was found on the B-AUX coordination ref. Cost if wrong: provenance strength is understated, never overstated; execution-base eligibility is unchanged.

## Task 2

Status: complete.

Validation:
- all nine required future T4R publication tests present;
- old and new PUBLICATION_RACE_OR_PARTIAL_COMMIT oracles both preserved;
- atomic no-replace rename is the commit point;
- post-commit rollback requirement = false;
- PUBLISHED_DIAGNOSTIC_FAILURE is distinct from pre-commit refusal;
- final-path existence does not imply admission;
- verify-only remains no-write.

## Task 3

Status: complete.

Validation:
- T4R supersedes only T4 publication transaction semantics;
- exact F3 is the sole implementation base;
- exact four-path write domain preserved;
- worker mode = PEER_THREAD, Luna Medium;
- failed T4 candidates are diagnostic-only and forbidden as execution bases;
- T5 dependency rebound to F4R and remains LOCKED_PENDING_F4R;
- protected/provider/Gate/Atlas/main actions remain forbidden.
