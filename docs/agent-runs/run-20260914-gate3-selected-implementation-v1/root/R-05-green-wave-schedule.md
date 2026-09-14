# Root Ruling R-05 — GREEN wave schedule and write-ownership plan

**Owner:** Gate-3 root controller (Root Epoch 1)
**Status:** BINDING planning artifact. This is the dependency-safe GREEN frontier schedule.
**Constraint source:** lane L12's collision matrix (63 paths → 29 contended / 34 free; recommended
max 4 concurrent writers) plus root rulings R-02, R-03, R-04.

## Design decision — merge the P1 temporal triple into ONE writer

`src/gate3/refinement.py` is shared by FR-01, FR-02 and FR-03, and `container.py`/`pts.py` are
shared by FR-01/FR-02. Scheduling them as three serial writers would cost three full review cycles on
one file for one coherent change. The contract's dependency order (`FR-01 → FR-02 → FR-03`) is about
*correctness of the delivered change*, not about process boundaries. So W2 below carries FR-01, FR-02
and FR-03 as **one** writer lane with one coherent `refinement.py` change and one review.

RED evidence stays separate: R01, R02 and R03 each own their own test module, and all three RED
modules must be green before W2 is accepted.

## Schedule

Each wave is dependency-safe and write-disjoint. `after` names the waves whose integrated SHA the
lane must branch from.

| Wave | FR(s) | Owned writable paths | after | Can run concurrently with |
| --- | --- | --- | --- | --- |
| **W1** | FR-10 front (normative restoration) | `schemas/gate3/*.json` (all 12), `src/gate3/schema_subset.py`, `tests/gate3/test_schemas.py` | RED freeze | — (single writer by construction) |
| **W2** | FR-01 + FR-02 + FR-03 | `src/gate3/refinement.py`, `container.py`, `pts.py`, `ordinal.py`, `temporal.py`, `fixturegen.py`, byte-binding parts of `evidence.py` | W1 | W3, W4 |
| **W3** | FR-05 | `src/gate3/ingress.py` | W1 | W2, W4 |
| **W4** | FR-11 | `src/gate3/plan.py`, `editorial.py`, `prerevision.py` | W1 | W2, W3 |
| **W5** | FR-04 | `src/gate3/mapping.py` | W2 | W6 |
| **W6** | FR-08 | `src/gate3/runmanifest.py`, `scripts/run-gate3-suite.sh` | W1 | W5 |
| **W7** | FR-09 | `src/gate3/lease.py` (+ root-applied resource hunk in `receipt.py`) | W6 | — |
| **W8** | FR-06 | `src/gate3/verify.py`, `evidence.py` (verifier parts), `attestation.py`, `scripts/verify-gate3.py` | W2 | W9 |
| **W9** | FR-12 | `src/gate3/relations.py` | W5 | W8 |
| **W10** | FR-14 | `src/gate3/qc.py`, `evidence.py` (QC consumption parts) | W8 | W11 |
| **W11** | FR-13 | `src/gate3/placement.py`, `plan.py` (validation path) | W4 | W10 |
| **W12** | FR-07-A | `src/gate3/receipt.py`, `scripts/make-gate3-receipt.py` | W7, W8 | — |
| **W13** | FR-15 | `src/gate3/render_adapter.py`, `mapping.py`, `placement.py`, `qc.py`, `receipt.py` | W5, W8, W10, W11, W12 | — |
| **W14** | FR-10 tail + FR-07-B | `schemas/gate3/*.json` reconciliation; receipt final closure | W10, W13 | — |

Serialization edges that must never be violated (all are single-file contentions):

- `refinement.py`: W2 only (one writer, three FRs).
- `evidence.py`: W2 → W8 → W10.
- `receipt.py`: W7 (resource hunk) → W12 → W13.
- `mapping.py`: W5 → W13. `placement.py`: W11 → W13. `qc.py`: W10 → W13. `plan.py`: W4 → W11.
- `scripts/run-gate3-suite.sh`: W6 only, then root.
- `schemas/gate3/*.json`: W1 only, then W14 only.

## Max-concurrency justification

The largest ready set is {W2, W3, W4} at 3 concurrent writers, then {W5, W6} / {W8, W9} / {W10, W11}
at 2. This is at or below L12's recommended ceiling of 4 and respects every real dependency edge.
Concurrency is deliberately *lower* than the RED wave because GREEN writers edit shared production
files, which is exactly where overlap causes integration failures.

## Root-reserved integration work (not delegated)

Per ledger decision D2 and R-02.c, the root applies these itself:

1. **FR-01 caller updates** in `tests/gate3/test_verify.py`, `test_receipt.py`, `test_m3_end_to_end.py`
   and `scripts/make-gate3-receipt.py` (add the byte-bound measurement artifact / container path),
   preserving every existing assertion.
2. **`tests/gate3/test_refinement.py`**: supply a byte-bound input while preserving
   `assertTrue(is_binding_eligible(r))` unchanged.
3. **`scripts/make-gate3-receipt.py`** and **`scripts/run-gate3-suite.sh`** hunks not owned by a lane.
4. `tests/gate3/test_schemas.py` replacement at W1 (the single sanctioned exception, executed by the
   W1 lane because FR-10 owns that file).

## Green-acceptance rule (applies to every wave)

A GREEN wave is accepted only when the root independently re-runs, on the integration SHA:

1. **all** FR-scoped RED modules for the FR(s) it claims, now green;
2. the full suite `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` → exit 0;
3. `bash scripts/run-gate3-suite.sh` → exit 0;
4. `root/checks/gate3_static_checks.py --check scope,blob,schemas,inventory` → PASS (no scope
   widening, canonical blob unchanged, schemas still Appendix-A exact, inventory consistent).

A lane's self-report is never acceptance. Reviews run on the exact frozen candidate SHA, and unrelated
READY waves continue while a candidate is under review.
