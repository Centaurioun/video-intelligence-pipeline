# Root Ruling R-03 — FR-10 is a TWO-PHASE FR (corrects R-02.d and R-02.f.3)

**Owner:** Gate-3 root controller (Root Epoch 1)
**Supersedes:** R-02.d, and R-02.f.3's claim that no producer FR waits on FR-10.
**Status:** BINDING on all lanes of this run.

## Why this correction exists

L04 (FR-10 discovery) raised a sequencing tension and the root verified it against primary authority
rather than accepting either the contract's §6 list or the lane's recommendation on trust:

- `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §6 says *"FR-10 must reflect repaired record shapes from
  FR-03/04/06/08/11/14"* — read alone, that puts FR-10 strictly last.
- L04 reported that the final reconciliation's P2 ordering puts FR-10 **before** FR-06/08/11/14, and
  that the frozen Appendix-A schema bodies **already declare** the properties those FRs need.

The root read Appendix A directly and confirmed L04's claim:

| Field FR-06/FR-08/FR-11/FR-14 need | Frozen Appendix-A location | Present in Appendix A? |
| --- | --- | --- |
| `tool_and_runtime_identity` | A.10 `properties` (line 8079) | **yes**, already declared |
| `residual` | A.10 `properties` (line 8078) | **yes**, already declared |
| `expected_total_tests` | A.10 `properties` (line 8080) | **yes**, already declared |
| `observations` | A.10 `properties` (line 8074) | **yes**, already declared |
| `invocation_provenance.rank` / `.score` | A.1 `properties` (lines 7830-7831) | **yes**, already declared |

Appendix A is explicitly *"the exact content Task 26 must produce"* and governs wherever Task 26's
shorthand is thinner (line 7763-7765). Therefore **restoring A.1–A.12 into `schemas/gate3/*.json` is
FR-10's required result, not an invention** — FR-10's own contract text says the schemas must
"match frozen authority". And because the frozen bodies already carry the downstream fields,
restoring them first removes the mutual blocking L05 and L09 both hit.

R-02.d was wrong. Corrected below.

## R-03.1 — FR-10 phase 1 (FRONT): normative restoration, runs in P2

Immediately after FR-05, one FR-10-FRONT lane restores the twelve `schemas/gate3/*.json` files to the
**verbatim** Appendix A.1–A.12 bodies, and:

1. replaces the 3-test `tests/gate3/test_schemas.py` with the normative 18-test A.13 module
   (this is the one sanctioned exception to the root-reserved rule, performed by the FR-10 owner);
2. extends `src/gate3/schema_subset.py` with the keyword support the normative bodies require —
   at minimum `minItems` (A.8 `parents` needs it), plus any other keyword L04's 37-discrepancy
   inventory proves is required by A.1–A.12;
3. runs A.13 and the full suite, and reports **every producer whose emitted record no longer
   conforms** to its restored schema, with exact evidence.

Point 3 is the important one. A verbatim restoration may legitimately break a Candidate-A producer
whose record shape drifted (for example `refinement.py` emits `frame_ordinal_basis`, and
`mapping.py` omits `params`). Such a producer is **not** FR-10's to fix. Each becomes a bounded
follow-up owned by the FR that owns the file, and the FR-10-FRONT lane reports them rather than
widening the schema or weakening the test.

## R-03.2 — Producer FRs do not need to edit schemas

Because A.1–A.12 already declare the required properties, producer FRs (FR-01/02/03, FR-04, FR-05,
FR-06, FR-08, FR-09, FR-11, FR-13, FR-14, FR-15) should need **no** schema edit at all. R-02.f.1's
per-FR schema ownership is superseded for everything Appendix A already covers.

If a producer FR proves with concrete evidence that Appendix A genuinely lacks a field it must emit,
it raises the gap to the root. The root then decides between (a) a bounded additive optional property
under R-02.f.2's constraints, or (b) an `NOT_OBSERVED`/stop condition. No lane decides this alone.

## R-03.3 — FR-10 phase 2 (TAIL): reconciliation after producers land

After FR-03, FR-04, FR-06, FR-08, FR-11 and FR-14 are integrated, a second FR-10-TAIL lane:

1. audits the union of any producer schema deltas against A.1–A.12 and the canonical vocabularies;
2. completes any genuinely-new record shape the contract's §4 entries require;
3. confirms `test_required_key_sets_are_exact` still holds (the root measured all 12 sets exact at
   base — restoration must keep them exact);
4. confirms the canonical shared-contract blob `docs/architecture/CONTAINER...`-independent
   `docs/architecture/CANONICAL_CONTRACTS.md` remains
   `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (9755 bytes; L04 verified by three independent
   computations);
5. hands the reconciled SHA to FR-07 closure and Task 16.

## R-03.4 — Unchanged from R-02

- **R-02.f.2 still binds any residual schema delta:** additive optional properties only; the
  `required` array stays exactly Appendix A's. A.13's `test_required_key_sets_are_exact` asserts set
  equality, and the root measured all 12 already exact.
- **R-02.f.2's pattern justification stands:** the frozen bodies themselves use optional-property +
  runtime-predicate enforcement (`observations` is not in A.10's `required` yet
  `gate3.evidence.is_verifier_produced` demands it).
- **R-02.a, R-02.b, R-02.c, R-02.e, R-02.g, R-02.h are unaffected.**

## R-03.5 — Contract §6 is not violated

§6's sentence about FR-10 remains satisfied: the TAIL phase is exactly "FR-10 reflects repaired record
shapes from FR-03/04/06/08/11/14". §6 never says FR-10 may not *also* restore frozen authority
earlier; and FR-10's §4 required result — schemas "match frozen authority" — positively requires it.
Both phases are inside FR-10's authorized affected list (`schemas/gate3/*.json`,
`src/gate3/schema_subset.py`, schema/contract tests). No wider authority is needed.
