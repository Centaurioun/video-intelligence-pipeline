# C5 state-matrix
BASE_SHA=15679b9d0d64c99026a57794af009beb74fc696f
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=5

Lane scope: fresh independent adversarial falsification of the claim "the verifier's
outcome state matrix has persisted-root test coverage sufficient to detect a forged PASS if
any branch regresses" (new oracle: `tests/gate1/unit/test_state_matrix.py`; implementation
`src/gate1/verify.py::_recompute_outcome` + the `verify_run` checks). READ-ONLY on the real
worktree; every mutation was applied to a `/tmp/c5/mut_<name>` copy of `src/ schemas/ tests/`
and every probe ran inside that copy with `PYTHONPATH=<copy>/src`. Import origin was asserted
per run (`gate1.verify.__file__ == <copy>/src/gate1/verify.py`). The only in-repo write is
this memo.

Baselines (both on the frozen copy, identical to the worktree):
- `tests/gate1/unit/test_state_matrix.py -q` -> **12 passed** (5 matrix + 5 anti-forgery + 1
  distinctness + 1 vocabulary).
- `tests/gate1 -q` -> **500 passed**.

## MUTATION_RESULTS
| mutation | state-matrix tests failed | oracle detects |
| MANDATED M1 delete `if validity == "INVALID_PROTOCOL": return "NO_CONCLUSION"` (verify.py:478-479) | 3 | YES |
| MANDATED M2 delete `if status in (NOT_RUN, BLOCKED): return "NO_CONCLUSION"` (verify.py:480-481) | 5 | YES |
| MANDATED M3 delete `if status is ExecutionStatus.FAILED: return "FAIL"` (verify.py:485-486) | 3 | YES |
| MANDATED M4 invert the rule (`>=`/`<=` arms swapped, verify.py:484) | 3 | YES |
| MANDATED M4b literal inversion of the `>=` arm only | 3 | YES |
| MANDATED M5 force `_recompute_outcome` to always `return "PASS"` | 9 | YES |
| MANDATED M6 force `validity = "VALID"` unconditionally (verify.py:530) | 3 | YES |
| MANDATED M7 delete the `report` outcome/validity check (verify.py:548-549) | 9 | YES |
| MANDATED M8 delete the `result` validity/outcome check (verify.py:557-558) | **0** | **NO** |
| MANDATED M9 metric over successfully-accounted units only (frozen-denominator violation) | 9 | YES (collateral only, see note) |
| EXTRA X1 delete the frozen-denominator check (verify.py:527-528) | 0 | NO (full suite kills it: 1) |
| EXTRA X2 delete the report-conclusion check (verify.py:550-551) | 0 | NO (full suite kills it: 1) |
| EXTRA X3 rule `>=` -> strict `>` (threshold boundary) | 0 | NO — **invisible to the whole 500-test suite** |
| EXTRA X4 take `outcome` from the producer's `evaluation_report.json` | 9 | YES |
| EXTRA X5 force `validity = "INVALID_PROTOCOL"` unconditionally | 9 | YES |
| EXTRA X6 force `met = True` (decision rule disabled) | 0 | NO (full suite kills it: 2) |
| EXTRA X7 relax the rule by eps=0.4 | 0 | NO (full suite kills it: 2) |
| EXTRA X8 delete only the `result.json` **outcome** half of verify.py:557 | 0 | NO — **invisible to the whole 500-test suite** |

Totals: MUTATIONS=18 (9 mandated + 9 extra) DETECTED=11 UNDETECTED=7. Mandated subset:
9/8/1.

Notes:
- M9 is counted DETECTED, but not by the invariant it violates: filtering `labels` to
  SUCCEEDED units emptied the label set for the FAILED/OMITTED/QUARANTINED cells and
  `_recompute_metric` failed with `INVALID_ARTIFACT_PAYLOAD: frozen_evaluation_inputs.json
  declares no labels` (the report `metric_value` comparison is a second, independent trigger).
  `FROZEN_DENOMINATOR_MISMATCH` (verify.py:528) is never what fires; X1 shows that check has
  zero coverage in the oracle.
- M8's only repo-wide killer is
  `test_framework_verifier.py::test_forged_persisted_aggregate_conclusion_rejected`, which
  forges `result.json.validity` (not `outcome`); X8 shows the outcome half is unguarded
  everywhere.
- Every non-zero "state-matrix tests failed" count includes
  `test_each_state_is_observably_distinct` (it re-walks all five cells); the per-cell failures
  are listed in `## EVIDENCE`.

## FORGED_PASS_RESULTS
Strongest producer forgery = written to both producer documents with the manifest digests
recomputed (outer digests are therefore valid): `evaluation_report.json` and `result.json`
set to `execution_status=SUCCEEDED`, `validity=VALID`, `outcome=PASS`, conclusion = the
PASS prose; `unit_dispositions.jsonl`, `frozen_evaluation_inputs.json`, `frozen_population.json`
untouched. Probe: `/tmp/c5/probe_forge.py`.

| state | forged PASS refused | typed code |
| SUCCEEDED_VALID | n/a — PASS is the legitimate outcome (accepted) | none (verified outcome=PASS) |
| FAILED_VALID | **NO — accepted as PASS** | none (verified outcome=PASS, validity=VALID) |
| NOT_RUN | **NO — accepted as PASS** | none (verified outcome=PASS, validity=VALID) |
| BLOCKED | **NO — accepted as PASS** | none (verified outcome=PASS, validity=VALID) |
| INVALID_PROTOCOL | YES | RECOMPUTATION_MISMATCH: evaluation_report.json outcome |

Single-channel forgeries on the unmutated verifier (all refused in the four non-PASS states,
accepted in SUCCEEDED_VALID because it is genuinely PASS):
- `evaluation_report.json` outcome=PASS only -> `RECOMPUTATION_MISMATCH: evaluation_report.json outcome`
  in FAILED_VALID / NOT_RUN / BLOCKED / INVALID_PROTOCOL.
- `result.json` outcome=PASS only -> `RECOMPUTATION_MISMATCH: result.json outcome` in the same four.
- `result.json` execution_status=SUCCEEDED only -> `RECOMPUTATION_MISMATCH: evaluation_report.json
  execution_status` in FAILED_VALID / NOT_RUN / BLOCKED; accepted in INVALID_PROTOCOL but the
  verifier still recomputes outcome=NO_CONCLUSION (no PASS certified).

So the forged-PASS refusal surface is: single-channel 4/4 legitimate-non-PASS states refused;
**coordinated execution_status+outcome 1/4 refused**. FORGED_PASS_REFUSED=1/5 with
SUCCEEDED_VALID counted as a legitimate (non-refusable) PASS.

Under X8 (result.json outcome half of verify.py:557 removed), a `result.json`-only forged PASS
is accepted **with no error in all five states**, and the full 500-test gate1 suite stays green.

## ORACLE_INDEPENDENCE
- expected_values_derived_from=**independent**. Evidence: the expected `(validity, outcome)`
  pairs are a hand-written literal table (`test_state_matrix.py:38-48`: `(SUCCEEDED,VALID)->PASS`,
  `(FAILED,VALID)->FAIL`, `(NOT_RUN/BLOCKED,VALID)->NO_CONCLUSION`, `(SUCCEEDED,INVALID_PROTOCOL)
  ->NO_CONCLUSION`) asserted at lines 160-161, 178, 215 and 218-222. No expected outcome is
  computed from `_recompute_outcome`.
- `_verify_aligning_outcome` (`test_state_matrix.py:95-141`) *does* read the derived outcome back
  out of the implementation — it sweeps PASS/FAIL/NO_CONCLUSION and returns the first accepted —
  but that value is only used to align the persisted documents; the literal assert above is the
  gate. Empirically not self-satisfying: X4 (outcome taken from the producer) -> 9 failures;
  M5 (always PASS) -> 9 failures; X5 (validity always INVALID_PROTOCOL) -> 9 failures.
- Weak spots (not sufficient to make the oracle self-satisfying, but they weaken the cell):
  1. `test_state_matrix.py:159` `assert report["execution_status"] == status` compares the test's
     own literal to a field `verify_run` merely passes through (`verify.py:561`, gated by
     `verify.py:540`), so it is a tautology.
  2. The SUCCEEDED_VALID cell cannot distinguish "recomputed PASS" from "trusted PASS": under X4
     it is the only non-vocabulary cell that still passes, because the fixture's persisted
     `outcome="PASS"` coincides with the value the mutated verifier trusts.
  3. `test_state_matrix.py:199-201` is vacuous for SUCCEEDED_VALID (the forge writes the same
     bytes as the legitimate state); `line 223` asserts only `>= 4` distinct states while all
     five are in fact distinct; `line 205` pins the refusal *code* but not its `detail`, so the
     oracle cannot say which binding refused.

## STATE_DISTINGUISHABILITY
Recomputed triples (`execution_status`, `validity`, `outcome`) from the probe:

| cell | persisted dispositions | recomputed triple |
| SUCCEEDED_VALID | 2x SUCCEEDED | (SUCCEEDED, VALID, PASS) |
| FAILED_VALID | 2x FAILED (attempt SUCCEEDED) | (FAILED, VALID, FAIL) |
| NOT_RUN | 2x OMITTED (attempt NOT_RUN) | (NOT_RUN, VALID, NO_CONCLUSION) |
| BLOCKED | 2x OMITTED (attempt BLOCKED) | (BLOCKED, VALID, NO_CONCLUSION) |
| INVALID_PROTOCOL | 2x QUARANTINED (attempt SUCCEEDED) | (SUCCEEDED, INVALID_PROTOCOL, NO_CONCLUSION) |

No two states collapse: all five triples are distinct, and no two share all three fields.
NOT_RUN and BLOCKED are distinguishable only by `execution_status` — they intentionally share
`VALID/NO_CONCLUSION`, so they are one outcome-equivalence class with two status labels. The
FAILED_VALID cell is distinguishable from SUCCEEDED_VALID only by the persisted status: its
metric (0.9) meets the rule, so its FAIL is produced entirely by the FAILED short-circuit.
Consequence for coverage: the oracle contains no cell in which the decision rule alone decides
the outcome. Persisting a genuinely rule-decided cell (all units SUCCEEDED, run SUCCEEDED,
mean label 0.4 < threshold 0.5) recomputes to FAIL on the real code (probe
`/tmp/c5/probe_missing_cell.py`) and to PASS under X6; the oracle is 12/12 green either way.

## FALSIFIED_HYPOTHESES
- H1 "deleting any of the three `_recompute_outcome` short-circuit branches is undetected" —
  **rejected**: M1/M2/M3 each fail 3-5 state-matrix tests. This part of the adjudication's
  requirement (L08 M50/M51/M52) is genuinely closed.
- H2 "the oracle pins the decision rule" — **partly falsified**: inversion is caught (M4/M4b,
  3 failures) but disabling it (X6), relaxing it (X7) and the `>=` equality boundary (X3) leave
  the oracle 12/12 green, and X3 is invisible to the whole 500-test suite.
- H3 "every producer outcome/validity binding in `verify_run` is covered by a persisted-root
  case" — **falsified**: M8 leaves all 12 oracle tests green while the baseline verifier's
  `result.json` refusal disappears; X8 leaves 12/12 oracle tests and 500/500 suite tests green
  while `result.json`-only forged PASSes are accepted in all five states.
- H4 "a forged PASS cannot verify in any of the five states" — **falsified** for FAILED_VALID,
  NOT_RUN and BLOCKED via the `execution_status` channel (see FORGED_PASS_RESULTS).
- H5 "the oracle reads its expected outcome out of the implementation (self-satisfying)" —
  **rejected**: expectations are literal and regressions in the trust direction fail 9 tests
  (X4/M5/X5).
- H6 "the frozen-denominator invariant is covered by the state matrix" — **falsified**: X1 is
  12/12 green in the oracle; M9 is only caught collaterally by an empty label set.

## CONFIRMED_DEFECTS
### D1 | SEVERITY=CRITICAL | FILE=src/gate1/verify.py:531
- INVARIANT_AT_RISK: a forged PASS must not verify. `_recompute_outcome(result.get("execution_status"), ...)`
  consumes the run status from the producer-written `result.json` and never binds it to the
  verifier's own accounting summary (`verify.py:515`, `_recompute_outcome` verify.py:472-487).
  `schemas/gate1/result.v1.json:5` states the opposite contract: "The status fields ...
  are recomputed by the verifier rather than trusted." The only status check
  (`verify.py:540`) compares the producer's two documents with each other.
- REPRODUCTION: `/tmp/c5/probe_forge.py` run from a `/tmp/c5/mut0` copy (`PYTHONPATH=/tmp/c5/mut0/src`).
  Build the oracle's own NOT_RUN/BLOCKED/FAILED_VALID root via
  `tests.gate1.unit.test_state_matrix.build/_persist_state`, then rewrite
  `evaluation_report.json` and `result.json` to `execution_status="SUCCEEDED"`,
  `validity="VALID"`, `outcome="PASS"`, PASS conclusion, recomputing both manifest digests
  (`_rewrite`). `verify_run` raises nothing.
- OBSERVED: `ACCEPTED (verifier returned outcome=PASS, validity=VALID)` for FAILED_VALID,
  NOT_RUN and BLOCKED, with `unit_dispositions.jsonl` still persisting FAILED (reason "the
  preregistered quality rule was missed") or OMITTED with NOT_RUN/BLOCKED attempts. Only
  INVALID_PROTOCOL resists (`RECOMPUTATION_MISMATCH: evaluation_report.json outcome`), because
  validity is derived from `summary.quarantined` (`verify.py:530`) rather than trusted.
- EXPECTED: a run root whose every unit was omitted (never run) or whose dispositions record a
  missed quality rule must not certify PASS; the verifier should refuse
  `result.json.execution_status` when it contradicts the accounting, or derive the status it
  passes to `_recompute_outcome` itself.
- SUGGESTED_BOUNDED_FIX: in `verify_run` after `summary = account_units(...)`, derive the run
  status from the accounting (e.g. QUARANTINED -> invalid; all-omitted -> NOT_RUN/BLOCKED
  matching the terminal attempt statuses; any FAILED disposition with a met metric still FAIL;
  otherwise SUCCEEDED) and `_fail("RECOMPUTATION_MISMATCH", "result.json execution_status")` on
  disagreement, passing the derived value to `_recompute_outcome`. Add the corresponding
  persisted-root case to the oracle (see D4).

### D2 | SEVERITY=IMPORTANT | FILE=tests/gate1/unit/test_state_matrix.py:181-197
- INVARIANT_AT_RISK: the oracle claims persisted-root coverage sufficient to detect a forged
  PASS. Its anti-forgery test writes the forged `outcome`/`conclusion` into
  `evaluation_report.json` **and** `result.json` in one atomic edit, so it cannot show which
  binding is load-bearing; the `result.json` outcome binding (`verify.py:557`) has no coverage.
- REPRODUCTION: mutation M8 (delete `verify.py:557-558`) -> `pytest tests/gate1/unit/test_state_matrix.py -q`
  = **12 passed**; full `tests/gate1` = 1 failed (`test_forged_persisted_aggregate_conclusion_rejected`,
  which forges `result.json.validity`, not `outcome`). Mutation X8 (delete only the outcome half
  of line 557) -> oracle **12 passed**, full suite **500 passed**, while the X8 forge probe
  reports `result.json outcome=PASS only -> ACCEPTED` in all five states.
- OBSERVED: baseline refuses a `result.json`-only forged PASS in all four legitimate-non-PASS
  states with `RECOMPUTATION_MISMATCH: result.json outcome`; after X8 nothing in the repository
  (oracle or suite) refuses it.
- EXPECTED: each producer-controlled status channel (report outcome+validity, result
  outcome+validity, execution_status) is forged independently and refused with its own typed
  detail, so removing any single binding fails the oracle.
- SUGGESTED_BOUNDED_FIX: in `test_forged_pass_is_rejected_in_every_non_pass_state`
  (`test_state_matrix.py:164-205`) add per-channel forge variants (report-only, result-only,
  execution_status-only) and assert `caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH`
  plus a `detail` naming the forged artifact, instead of one combined edit.

### D3 | SEVERITY=IMPORTANT | FILE=tests/gate1/unit/test_state_matrix.py:38-48
- INVARIANT_AT_RISK: the oracle must detect a regression of the decision rule that arbitrates
  PASS vs FAIL. Every cell persists `labels={"u1":0.9,"u2":0.9}` against `threshold=0.5,
  comparison=">="`, and the single FAIL cell's FAIL comes from the FAILED short-circuit, so the
  rule's `met` value is never the sole determinant of any asserted outcome.
- REPRODUCTION: X6 (`met = True`, verify.py:484) -> oracle **12 passed**; X7 (relax the rule by
  0.4) -> oracle **12 passed**; X3 (`>=` -> strict `>`) -> oracle **12 passed** and full suite
  **500 passed**. `/tmp/c5/probe_missing_cell.py`: a persisted root with all units SUCCEEDED, run
  SUCCEEDED, `labels={u1:0.4,u2:0.4}`, `threshold=0.5`, `">="` recomputes to `FAIL` on the real
  code and to `PASS` on X6.
- OBSERVED: the rule-decided FAIL cell exists and is correct in the implementation but is absent
  from the oracle, so disabling/relaxing the rule is invisible to it; X3's boundary and X8's
  result binding are invisible to the entire 500-test suite.
- EXPECTED: the persisted-root matrix contains at least one cell where the metric decides the
  outcome in each direction, including the `metric == threshold` boundary for both operators.
- SUGGESTED_BOUNDED_FIX: extend `_persist_state`/`_STATES` with (a) SUCCEEDED + VALID + mean
  metric below threshold -> FAIL, (b) SUCCEEDED + VALID + metric exactly equal to threshold ->
  PASS for `">="`, and (c) the mirrored `"<="` equality cell; keep every other persisted field
  unchanged so the rule is the only determinant.

### D4 | SEVERITY=MINOR | FILE=tests/gate1/unit/test_state_matrix.py:159
- INVARIANT_AT_RISK: every assertion should be able to fail for the reason it names.
  `assert report["execution_status"] == status` compares a literal to a field `verify_run` merely
  passes through (`verified_report["execution_status"] = result.get("execution_status")`,
  `verify.py:561`); `test_state_matrix.py:199-201` re-writes the identical PASS bytes for the
  SUCCEEDED_VALID cell; `line 223` asserts only `>= 4` distinct while all five triples are
  distinct; `line 205` pins the refusal code but not its detail.
- REPRODUCTION: X4 (`outcome` taken from the producer's report) -> 9 failures, but
  `test_persisted_state_matrix_recomputes_and_verifies[SUCCEEDED_VALID]` **passes**, showing that
  the single PASS cell cannot distinguish "recomputed PASS" from "trusted PASS".
- OBSERVED: no mutation is *missed* solely because of these weaknesses (D1-D3 are the blind
  spots), but they reduce the oracle's ability to attribute a regression and to defend the PASS
  cell.
- EXPECTED: assertions fail only when the recomputation is wrong; the PASS cell should also be
  exercised with a forged producer outcome that the verifier must recompute.
- SUGGESTED_BOUNDED_FIX: drop the tautological status assertion (it is already covered by
  `verify.py:540`), pin the refusal `detail` at line 205, assert equality of the full five-triple
  set rather than `>= 4`, and make the SUCCEEDED_VALID forgery case forge a *different* producer
  outcome (e.g. FAIL) to force recomputation.

### D5 | SEVERITY=MINOR | FILE=tests/gate1/unit/test_state_matrix.py:38-48
- INVARIANT_AT_RISK: every binding besides outcome that the verifier uses to describe the run
  (validity, conclusion) should be pinned by a persisted-root case. The matrix is VALID in four
  cells and INVALID_PROTOCOL in one, and the report conclusion is never forged independently.
- REPRODUCTION: X2 (delete the report-conclusion check, verify.py:550-551) -> oracle **12
  passed** (only `test_framework_verifier.py::test_forged_winner_conclusion_is_rejected` kills
  it); M6 (validity forced VALID) is detected through the single QUARANTINED cell only.
- OBSERVED: the oracle cannot detect the loss of the conclusion binding, and its validity
  coverage is a single cell.
- EXPECTED: a report asserting the PASS conclusion while the derived outcome is FAIL/NO_CONCLUSION
  is refused with a typed detail.
- SUGGESTED_BOUNDED_FIX: add a persisted-root case that forges only `evaluation_report.json.conclusion`
  (keeping `outcome` aligned) and one that forges only `validity` between the two documents.

## EVIDENCE
Environment (every run): `PYTHONPATH=<copy>/src /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-j/.venv-gate1/bin/python -m pytest <paths> -q`,
cwd = the `/tmp/c5/mut_*` copy. Import-origin assertion printed per mutation:
`gate1.verify.__file__ == /tmp/c5/mut_<name>/src/gate1/verify.py`; baseline check also used
`python -c "import gate1; print(gate1.__file__)"` -> `/tmp/c5/mut0/src/gate1/__init__.py`.

Probe scripts (all under /tmp, none in-repo):
- `/tmp/c5/run_mutations.py` — copies `src schemas tests` per mutation, applies one literal edit
  to `<copy>/src/gate1/verify.py` (asserting exactly one anchor match), runs the oracle with
  `-rf`, and dumps `/tmp/c5/mutation_results.json`.
- `/tmp/c5/full_suite.py` — same, but runs the whole `tests/gate1`.
- `/tmp/c5/probe_forge.py` — builds the five legitimate roots from the oracle's own helpers,
  then forges each channel; dumps `/tmp/c5/forge_results.json`.
- `/tmp/c5/probe_missing_cell.py` — persists the rule-decided sub-threshold cell and aligns the
  outcome by asking the verifier.

Baseline:
```
$ cd /tmp/c5/mut0 && PYTHONPATH=/tmp/c5/mut0/src .../python -m pytest tests/gate1/unit/test_state_matrix.py -q
............                                                             [100%]
12 passed in 0.32s
$ ... -m pytest tests/gate1 -q
500 passed in 2.05s
```

Mandated mutation failures (node ids):
```
M1_drop_invalid_protocol_branch  3 failed: test_each_state_is_observably_distinct;
   test_forged_pass_is_rejected_in_every_non_pass_state[INVALID_PROTOCOL];
   test_persisted_state_matrix_recomputes_and_verifies[INVALID_PROTOCOL]
M2_drop_not_run_blocked_branch   5 failed: distinct; forged[BLOCKED]; forged[NOT_RUN];
   matrix[BLOCKED]; matrix[NOT_RUN]
M3_drop_failed_branch            3 failed: distinct; forged[FAILED_VALID]; matrix[FAILED_VALID]
M4_invert_rule                   3 failed: distinct; forged[SUCCEEDED_VALID]; matrix[SUCCEEDED_VALID]
M4b_literal_invert_ge_arm_only   3 failed: identical set to M4
M5_always_pass                   9 failed: distinct + forged/matrix for FAILED_VALID, NOT_RUN, BLOCKED, INVALID_PROTOCOL
M6_validity_always_valid         3 failed: distinct; forged[INVALID_PROTOCOL]; matrix[INVALID_PROTOCOL]
M7_drop_report_outcome_check     9 failed: distinct + forged/matrix for FAILED_VALID, NOT_RUN, BLOCKED, INVALID_PROTOCOL
M8_drop_result_outcome_check     0 failed -> 12 passed
M9_metric_only_accounted         9 failed: distinct + forged/matrix for FAILED_VALID, NOT_RUN, BLOCKED, INVALID_PROTOCOL
```
M9 failure detail (collateral, not `FROZEN_DENOMINATOR_MISMATCH`):
`/tmp/c5/mut_M9.../src/gate1/verify.py:442: _fail("INVALID_ARTIFACT_PAYLOAD",
"frozen_evaluation_inputs.json declares no labels")` for FAILED_VALID, while
`matrix[SUCCEEDED_VALID]` passed.

Extra probes + full-suite kill counts (full suite = 500 tests):
```
X1_drop_frozen_denominator_check   oracle 0 failed; suite 1 failed (test_short_label_denominator_is_rejected)
X2_drop_report_conclusion_check    oracle 0 failed; suite 1 failed (test_forged_winner_conclusion_is_rejected)
X3_rule_strict_gt                  oracle 0 failed; suite 0 failed -> 500 passed
X4_trust_producer_outcome          oracle 9 failed
X5_validity_always_invalid         oracle 9 failed (forged/matrix for SUCCEEDED_VALID, FAILED_VALID, NOT_RUN, BLOCKED)
X6_rule_always_met                 oracle 0 failed; suite 2 failed
X7_rule_relaxed_by_eps             oracle 0 failed; suite 2 failed
X8_result_outcome_half_only        oracle 0 failed; suite 0 failed -> 500 passed
```
X6/X7 suite killers: `test_synthetic_roundtrip.py::test_evaluation_revision_does_not_change_sealed_ranking`,
`test_framework_verifier.py::test_both_real_comparison_operators_still_verify`.

Forged-PASS probe output (baseline, `/tmp/c5/probe_forge.py`):
```
-- SUCCEEDED_VALID (legit=('SUCCEEDED','VALID','PASS')): all channels ACCEPTED (legitimate)
-- FAILED_VALID  report-only REFUSED RECOMPUTATION_MISMATCH: evaluation_report.json outcome
                 result-only REFUSED RECOMPUTATION_MISMATCH: result.json outcome
                 status-only REFUSED RECOMPUTATION_MISMATCH: evaluation_report.json execution_status
                 maximal     ACCEPTED (verifier returned outcome=PASS, validity=VALID)
-- NOT_RUN       same three refusals; maximal ACCEPTED (outcome=PASS, validity=VALID)
-- BLOCKED       same three refusals; maximal ACCEPTED (outcome=PASS, validity=VALID)
-- INVALID_PROTOCOL report-only REFUSED (evaluation_report.json outcome)
                 result-only REFUSED (result.json outcome)
                 status-only ACCEPTED but outcome stays NO_CONCLUSION
                 maximal     REFUSED (evaluation_report.json outcome)
```
Under X8 (`/tmp/c5/mut_X8_result_outcome_half_only`), `result.json outcome=PASS only` ->
`ACCEPTED (verifier returned outcome=FAIL|NO_CONCLUSION)` in all five states, with the suite
still 500 passed.

Missing-cell probe:
```
$ cd /tmp/c5/mut0 && ... probe_missing_cell.py
oracle cells: {"SUCCEEDED_VALID":[SUCCEEDED,VALID,PASS], "FAILED_VALID":[FAILED,VALID,FAIL],
 "NOT_RUN":[NOT_RUN,VALID,NO_CONCLUSION], "BLOCKED":[BLOCKED,VALID,NO_CONCLUSION],
 "INVALID_PROTOCOL":[SUCCEEDED,INVALID_PROTOCOL,NO_CONCLUSION]}
labels used by the oracle: {'u1': 0.9, 'u2': 0.9} threshold: 0.5
RULE-DECIDED CELL (SUCCEEDED, VALID, mean_metric=0.4 < 0.5) -> recomputed outcome=FAIL
$ cd /tmp/c5/mut_X6_rule_always_met && ... probe_missing_cell.py
RULE-DECIDED CELL (SUCCEEDED, VALID, mean_metric=0.4 < 0.5) -> recomputed outcome=PASS
```

Read-only confirmation: `git status --porcelain` in the worktree lists only this memo (see
final check below). No file under `src/`, `schemas/`, `tests/`, `scripts/`, `config/`, or `docs/`
was created, modified or deleted by this lane.
