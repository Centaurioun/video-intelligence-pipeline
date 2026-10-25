# Six-Cycle Iterative Refinement — G-12 receipt/report reconciliation

Instance: `VIP-WBS-G2-G12-RECEIPT-REPORT-RECONCILIATION-20261025`
Date: 2026-10-25
Scope: the reconciliation record, the corrected narrative report, and the new
report↔receipt check. This record is not a promotion and changes no product behavior.

## Cycle 1 — Evidence accuracy and explicit NOT_OBSERVED

**Draft:** the discrepancy matrix initially covered only the §3B/§4 numeric cells
reported by the independent verification lane (C2 / D-1).

**Refinement:** re-deriving every report number from the carriers surfaced five
additional accuracy problems outside §3B/§4: payload ratio `819×` → `2,048×`;
fixture-cost range `~181–186 ms` → `170.379–178.025 ms`; bound margin `>160×` →
`>168×`; test count `828 (815 + 13 new)` → `829 (815 + 14 new)`; and §10
`72 × 64 KiB per run ≈ 1.5 MiB` → `4.5 MiB` total across three repetitions. Two
claims are evidence-class overreach and are now marked so: the §3A
"private preview invocations" fixture-digest claim is `NOT_OBSERVED` in the
committed bundle, and the §5 TDD RED narration is not verifiable from git
history. The disk-decomposition equation is correct but its parenthetical
`(3 × 48 fsynced records)` is wrong (6,399 B is one journal).

**Result:** a 35-row matrix (M-01…M-35) that classifies every item as
transcription, arithmetic, count/precision, evidence-class, or verified-correct,
each with its exact carrier/receipt source. Nothing is asserted as measured that
the bundle does not contain.

## Cycle 2 — Requirement coverage

**Draft:** the first plan delivered a corrected report and a matrix.

**Refinement:** the Goal requires digest verification, independent recomputation,
preservation of historical original results, a reproducible check, negative
validations, review, and six-cycle refinement. The first plan had no assertion
that the superseded tables stay present and no completeness assertion on the
matrix itself.

**Result:** the new test now verifies manifest sha256/bytes (28/28), receipt
digests, recomputed values vs `report-values.json`, the corrected table cells,
the preserved superseded tables (so audit history cannot be silently erased), the
absence of stale headline claims, matrix completeness (35 rows), and the
`829 = 815 + 14` count. Two negative validations are included: a reverted cell is
rejected, and a tampered evidence copy fails the manifest check.

## Cycle 3 — Architectural and authority consistency

**Draft:** the reconciliation record initially proposed editing the WBS checkbox
directly.

**Refinement:** the Goal forbids editing the canonical WBS, and
`STATE_MAINTENANCE_PROTOCOL.md` says the execution controller must not
self-attest global state.

**Result:** all proposed WBS/handoff/gap-register changes are given as exact text
in §10 of the record and were not applied. The change set is documentation plus
one test inside the existing `tests/gate2` suite — no product code, no new
dependency, no carrier/receipt/preregistration/decision edit, no Gate movement,
no evidence promotion, no archive/provider/model/production access.

## Cycle 4 — Wall-clock and token economy

**Draft:** the first approach would have hand-transcribed corrected values into
the report, the record, and the test expectations independently.

**Refinement:** three independent hand-copies are a direct invitation to the same
defect this Goal is fixing. The carrier-authoritative values are generated once
into `report-values.json` from the receipts; the test recomputes them from the
carriers and then parses the report, so a typo in any one artifact fails CI.

**Result:** one small JSON artifact, one deterministic test, one report edit, one
record; the suite completes in seconds and the bundle is unchanged in size.

## Cycle 5 — Adversarial reliability and independent verification

**Draft:** self-review of the corrected report.

**Refinement:** an independent recompute lane recomputed all per-repetition
values, medians, throughputs, latency aggregates, payload arithmetic, and the
test counts directly from the committed bundle at base `078fd6f4b`, without
seeing this lane's conclusions. It independently confirmed 28/28 manifest files,
46/46 receipt carrier rows, every mismatch, the uncommitted-third-generation root
cause, `829 passed`, and 14 new tests, and added the useful detail that each
repetition's busy time sums 25 stage latencies (24 completed + 1 replay), which
is why the receipt throughputs reproduce exactly.

**Result:** `lanes/independent-recompute.md` records the independent result.
Negative validation plus the independent lane plus a green full suite provide the
verification evidence; none of it is certification or promotion.

## Cycle 6 — Handoff usability and exact next actions

**Draft:** prose conclusions without an actionable owner list.

**Refinement:** a WBS-owning controller needs copy-pasteable changes and exact
paths, and a future reader needs to know what remains open.

**Result:** §10 of the record gives exact replacement text for the WBS status
line, the G2.1.3 checkbox, the G-12 gap-register row, and the current-state
handoff; §11 lists open items (G-13, D-2, the unverifiable TDD RED phase, and the
rule that a re-run needs a new bundle and a new receipt-bound report update). The
report's erratum banner points to the record in one line.

## Net effect

The narrative report is now generated from — and CI-checked against — the frozen
carriers, the wrong values remain visible as explicitly superseded history, the
root cause (an uncommitted third evidence generation transcribed into the report)
is recorded, and recurrence is prevented by a deterministic test with negative
validations. All measurements remain local synthetic apparatus observations; no
archive, provider, model, production, or Gate conclusion was added.
