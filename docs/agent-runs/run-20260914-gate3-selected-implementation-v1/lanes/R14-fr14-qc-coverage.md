# Lane R14-fr14-qc-coverage

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run | `run-20260914-gate3-selected-implementation-v1` |
| Lane | `R14-fr14-qc-coverage` |
| Kind | RED (tests only) |
| Base SHA | `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` (verified `git rev-parse HEAD`; tree clean at start apart from this lane's future file) |
| Branch | `red/R14-fr14-qc-coverage` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R14-fr14-qc-coverage` |
| Head SHA after commit | RED-module + memo commit `91f665cab7cc81a778c488c0b4c5069faa06e0a1`; the branch tip carrying this final memo text is the lane head reported in the handoff pointer (a commit cannot name its own SHA) — see §10 |
| FR scope | FR-14 (MAJOR) — complete technical-QC verifier coverage |

## 2. Scope and question answered

I was asked to author, at the exact base SHA, a single new RED module proving that technical QC
today can reach `PASS` while consuming unverified deterministic support, and to write it against
R-02.b's binding additive interface (`support_records` + `source_content_digest`) so the FR-14 GREEN
writer is bound to the per-item `may_consume_for_pass` rule rather than a weaker fallback. I also
authored the R-02.b-mandated positive controls (fully verified support CAN PASS; retained
whole-report conditions) and the frozen-rule non-regression controls (editorial always `BLOCKED`,
fabricated attestation `BLOCKED`, synthetic `EDITORIAL_INFERENCE` under technical raises,
synthetic-human/structural records create no real editorial authority).

I did **not** edit any production file, any existing test, or `schemas/gate3/qc_report.json`
(FR-10-owned per R-03.2). I spawned no subagents and made no network access. No repair was designed
or applied — this lane proves RED only.

## 3. Authority read

All quotes taken at base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`.

`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:132-136` (FR-14), VERBATIM:

> ### FR-14 — Complete technical-QC verifier coverage
> **Severity:** MAJOR
> **Affected:** `qc.py`, `evidence.py`, verifier/QC schema/tests.
> **Required result:** every deterministic support item consumed for technical PASS is independently admissibly verified.
> **Acceptance:** one verified plus one unverified support cannot PASS; fully verified support can; synthetic editorial authority remains blocked.

Same contract `:38-40` (frozen invariants), VERBATIM fragments:

> technical and editorial QC remain distinct;
> synthetic human structural testing does not create real editorial authority;
> no production eligibility from synthetic or merely REAL-scoped structural records.

Same contract `:169` (dependency): "FR-06 and FR-10 precede FR-14."

`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-02-cross-fr-rulings.md`
R-02.b (lines 38-76) — BINDING on this lane. VERBATIM interface items:

> 1. `QCReport` gains an optional mapping of consumed support records,
>    `support_records: dict[str, dict] = field(default_factory=dict)`, keyed by the same refs used in
>    `supporting_evidence_refs`. Existing positional/keyword construction stays valid.
> 2. `QCReport` gains an optional `source_content_digest: str | None = None`.
> 3. `QCReport.status` for `qc_scope == "technical"` must return `BLOCKED` unless **for every** ref in
>    `supporting_evidence_refs`:
>    - a record exists in `support_records`, **and**
>    - `may_consume_for_pass(record, verifier_attestation, source_content_digest=<digest>)` is `True`.
>    The digest passed is the explicit `source_content_digest` when supplied, otherwise the
>    attestation's `named_input_digest`. An explicit digest that disagrees with the attestation's
>    `named_input_digest` is itself a blocking condition.
> 4. The existing whole-report conditions ... are retained **unchanged**.
> 5. The existing set-intersection coverage test is **replaced** by the per-item rule ...

R-02.b prohibition (lines 70-72), VERBATIM: "A writer must not satisfy the FR-14 RED by loosening
`may_consume_for_pass`, by treating a missing `support_records` entry as verified, or by keeping the
intersection test as a fallback path."

Also read: `CHILD_LANE_CONTRACT.md` (§2 rules, §3 environment, §4 RED acceptance, §6 memo format);
`tests/gate3/AGENTS.md`; `root/R-03-fr10-sequencing-correction.md` R-03.2 (producer FRs need no
schema edit); L09 discovery memo §4-§7 (`lanes/L09-qc-verifier-coverage.md`); `src/gate3/qc.py`,
`src/gate3/evidence.py`, `src/gate3/verify.py`, `src/gate3/refinement.py`, `src/gate3/editorial.py`,
`src/gate3/attestation.py`, `tests/gate3/test_verify.py`, `tests/gate3/test_qc.py`,
`tests/gate3/test_evidence.py`.

## 4. Observed facts

Each fact is a command observation at base SHA `1ef3d1c8`, not a recollection.

**F1 — the coverage test is a set intersection.** `sed -n '19p' src/gate3/qc.py`:

```
        if not set(self.verifier_attestation["subject_assertion_refs"]) & set(self.supporting_evidence_refs):return "BLOCKED"
```

One member of `supporting_evidence_refs` that intersects `subject_assertion_refs` satisfies the whole
guard; the remaining refs are never examined.

**F2 — the correct per-item predicate exists with zero callers.** Command:
`grep -rn "may_consume_for_pass\|attestation_covers" src/ scripts/` produced exactly:

```
src/gate3/evidence.py:16:def attestation_covers(a,r,source_content_digest):
src/gate3/evidence.py:19:def may_consume_for_pass(r,a,*,source_content_digest=None):
src/gate3/evidence.py:20:    return bool(r.get("evidence_class") in ("MEASURED","MATCHED") and method_kind_of(r)=="deterministic" and r.get("replay_availability")=="replayable" and attestation_covers(a,r,source_content_digest) and a["agreement"]=="AGREE" and a["independent_of_producer"] is True)
```

No call site exists anywhere in `src/` or `scripts/`. The only additional match was a stale compiled
`src/gate3/__pycache__/evidence.cpython-314.pyc` binary, which is build residue, not a caller.
**`may_consume_for_pass` is unwired today.**

**F3 — `QCReport` does not declare the R-02.b interface.** `test_r02b_additive_interface_is_declared`
observed:

```
AssertionError: 'support_records' not found in {'verifier_attestation_ref', 'supporting_evidence_refs', 'verifier_attestation', 'checks', 'report_id', 'artifact_id', 'qc_scope'}
```

So at base there is no place to hand QC a support record or a source digest — the R-02.b interface is
genuinely additive and absent.

**F4 — RED command and counts.** `cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_fr14_technical_qc_coverage -v`:

```
Ran 14 tests in 0.127s
FAILED (failures=11)
```

7 of 14 test methods fail; the 11 failure entries arise because two methods are parameterised with
`subTest` (volume dilution: 2; per-item admissibility: 4).

**F5 — the rest of the suite is unaffected.** `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`:

```
Ran 93 tests in 0.212s
FAILED (failures=11, skipped=1)
```

Every `FAIL:` line belongs to `tests.gate3.test_fr14_technical_qc_coverage`; the other 79 tests are
unchanged and green (the single skip is `test_suite_budget.test_persisted_evidence_if_present`,
authoritative-runner evidence absent — pre-existing). Baseline before this module: 79 tests green.

**F6 — the failure is the unconsulted predicate, not a weak oracle.** The RED tests assert the frozen
predicate's value *before* asserting the status, and those earlier assertions passed at base: the
verified refinement record satisfies `may_consume_for_pass(r, att, source_content_digest=o["sha256"])`
(`True`), while the uncovered / inadmissible records satisfy it `False`. The subsequent status
assertion is what fails. The oracle is non-vacuous on exactly the same records.

## 5. Analysis

1. **OBSERVED, primary gap.** `QCReport.status` (`qc.py:13-21`) implements `∃` (one intersecting
   subject) where FR-14's required result needs `∀` (every consumed support independently
   admissibly verified). This is the live defect L09 named at `qc.py:19`; re-measured here.
2. **OBSERVED.** The mechanism is not a missing capability: `evidence.py:19`
   `may_consume_for_pass` and `evidence.py:16` `attestation_covers` already encode the exact
   per-item admissibility rule (evidence class, deterministic method, replayable, subject covered,
   digest-bound, `AGREE`, independent) and have zero production callers (F2).
3. **OBSERVED.** The only structural obstacle is the interface: `supporting_evidence_refs[i]` is a
   bare string, so QC has no record object to hand to the predicate (F3). R-02.b removes that
   obstacle by mandating `support_records` + `source_content_digest`.
4. **INFERRED (labelled).** Because the current guard is an intersection, adding a per-item rule
   cannot regress any report that is `PASS` today *with records for every consumed ref*; the
   tightening only blocks reports whose support set contains an uncovered/inadmissible member. The
   positive-control tests pin this: fully verified support remains `PASS` with either an explicit
   digest or the attestation's `named_input_digest` default.
5. **OBSERVED, non-regression.** The FR-14 acceptance clause "synthetic editorial authority remains
   blocked" already holds at base and is locked, not repaired: editorial scope is unconditionally
   `BLOCKED` (`qc.py:15`); a fabricated `{agreement, independent_of_producer}` attestation fails
   `is_verifier_produced` (`evidence.py:7-14`) and yields `BLOCKED`; a technical check carrying
   `EDITORIAL_INFERENCE` raises `ValueError` (`qc.py:11`); `EditorialDecision(...,
   "SYNTHETIC_HUMAN", fixture_scope="SYNTHETIC_FIXTURE").real_authority_eligible is False`
   (`editorial.py:13`); `build_fixture_attestation(...)` returns
   `production_eligible=False, real_authority_eligible=False` (`attestation.py:4`).
6. **OBSERVED, retained-order control.** A non-`PASS` check short-circuits to `REVISE` (`qc.py:16-17`)
   before any attestation/coverage logic; R-02.b item 4 retains this, and the control pins it.
7. **INFERRED (labelled).** Any GREEN that (a) keeps the intersection as a fallback, (b) treats a
   missing `support_records` entry as verified, or (c) loosens `may_consume_for_pass`, leaves at
   least one RED method failing — the module was written so each prohibited shortcut has a dedicated
   counter-case.

## 6. Deliverable detail (RED designs and observed failures)

New module: `tests/gate3/test_fr14_technical_qc_coverage.py` (14 test methods, class
`TestFR14TechnicalQCCoverage`). Fixture chain is real and local: `generate_fixture("cfr_4s_shape")`
→ `parse_iso_bmff_timing` → `PtsTable(TimeBase(1, media_timescale), pts_ticks)` → `refine(...,
time_domain="source_pts", precision="source-pts", source_content_digest=o["sha256"], stream_index=0)`
→ `run_verification(evidence_dir=d, subjects=[...], container_path=o["path"])`; the helper asserts
`attestation["agreement"] == "AGREE"` and `independent_of_producer is True` before any QC assertion.

**Construction shim (stated openly).** `_qc(**kwargs)` forwards the R-02.b fields
(`support_records`, `source_content_digest`) only when `QCReport` declares them
(`dataclasses.fields`). At base they are dropped and every RED assertion then fails for the
functional reason. This is a backwards-compatible-constructor shim, not conditional assertion logic:
the assertions are identical pre/post GREEN, the records are genuinely supplied and exercised once
GREEN adds the fields, and the shim cannot mask a defective GREEN (a GREEN that ignores the records
leaves the RED red). The interface requirement itself is separately and explicitly RED-tested by
`test_r02b_additive_interface_is_declared`.

### RED designs (fail at base; must pass at GREEN)

| # | Test method | Synthetic setup | Assertion | Observed failure at base |
| --- | --- | --- | --- | --- |
| D1 | `test_r02b_additive_interface_is_declared` | `dataclasses.fields(QCReport)`; construct `QCReport(report_id,artifact_id,"technical")` | `support_records` and `source_content_digest` are declared; defaults `{}` / `None`; old construction valid | `AssertionError: 'support_records' not found in {...}` (interface absent) |
| D2 | `test_one_verified_plus_one_unverified_support_cannot_pass` | genuine `AGREE` attestation over `refine((0,50))`; `supporting_evidence_refs=[verified, "support_unverified_0001"]`; records for both; explicit digest = `o["sha256"]` | predicate `True` for verified / `False` for unverified (asserted first); `status != "PASS"`; `status == "BLOCKED"`; `to_record()["edit_qc_status"] != "PASS"` | `AssertionError: 'PASS' == 'PASS'` |
| D3 | `test_support_coverage_is_per_item_not_majority` | as D2 with `N` unverified refs, `N ∈ {5, 50}`, records present for all, explicit digest | per `subTest`: `status != "PASS"`; `status == "BLOCKED"` | `AssertionError: 'PASS' == 'PASS'` at both `n_unverified=5` and `n_unverified=50` |
| D4 | `test_support_covered_by_one_subject_but_without_record_blocks` | old-interface construction; `[verified, "support_unverified_0001"]`, no `support_records` at all | `status != "PASS"`; `status == "BLOCKED"` | `AssertionError: 'PASS' == 'PASS'` |
| D5 | `test_missing_support_record_blocks` | `supporting_evidence_refs=[verified, "support_missing_0001"]`, `support_records={verified: r}` (entry absent) | `status != "PASS"`; `status == "BLOCKED"` | `AssertionError: 'PASS' == 'PASS'` |
| D6 | `test_per_item_admissibility_blocks_even_when_attestation_covers_subject` | covered ref (`refinement_id` ∈ `subject_assertion_refs`) whose record is inadmissible, 4 `subTest` branches: `evidence_class="VISUALLY_OBSERVED"`; `method_kind="model_scored"`; `replay_availability="not_replayable"`; `replay_availability=None` | predicate `False` per branch (asserted first); `status != "PASS"`; `status == "BLOCKED"` | `AssertionError: 'PASS' == 'PASS'` in all four branches |
| D7 | `test_explicit_source_content_digest_must_agree_with_attestation` | fully covered single support; explicit `source_content_digest="0"*64` vs attestation `named_input_digest=o["sha256"]` | `status != "PASS"`; `status == "BLOCKED"`; digests differ | `AssertionError: 'PASS' == 'PASS'` |

### Positive / non-regression controls (ALREADY_PASSES at base; must stay green at GREEN)

| Test method | What it pins | Base result |
| --- | --- | --- |
| `test_fully_verified_support_can_pass` | two genuine subjects `(0,50)`/`(25,50)` verified together, all refs have admissible records; `PASS` with an explicit digest and with the attestation-digest default | `ok` (ALREADY_PASSES) |
| `test_matched_deterministic_replayable_support_is_admissible` | frozen predicate admits `MATCHED`, so a `MATCHED` deterministic replayable support must not be over-blocked; `status == "PASS"` | `ok` (ALREADY_PASSES) |
| `test_failed_check_still_reports_revise` | retained whole-report ordering: a `FAIL` check yields `REVISE` | `ok` (ALREADY_PASSES) |
| `test_editorial_scope_report_is_blocked` | `qc_scope="editorial"` always `BLOCKED` | `ok` (ALREADY_PASSES) |
| `test_fabricated_attestation_cannot_pass` | caller-authored `{agreement, independent_of_producer, subject_assertion_refs, named_input_digest}` yields `BLOCKED`; no `verifier_attestation_ref` emitted | `ok` (ALREADY_PASSES) |
| `test_synthetic_editorial_inference_check_under_technical_raises` | `EDITORIAL_INFERENCE` check under technical raises `ValueError` | `ok` (ALREADY_PASSES) |
| `test_synthetic_editorial_authority_remains_blocked` | `SYNTHETIC_HUMAN` + `SYNTHETIC_FIXTURE` decision not `real_authority_eligible`; fixture attestation not `production_eligible` / not `real_authority_eligible` | `ok` (ALREADY_PASSES) |

### Exact observed failure text (verbatim excerpts)

```
FAIL: test_one_verified_plus_one_unverified_support_cannot_pass
  File ".../test_fr14_technical_qc_coverage.py", line 136, in test_one_verified_plus_one_unverified_support_cannot_pass
    self.assertNotEqual(rep.status, "PASS")
AssertionError: 'PASS' == 'PASS'

FAIL: test_support_coverage_is_per_item_not_majority (...) (n_unverified=5)
AssertionError: 'PASS' == 'PASS'
FAIL: test_support_coverage_is_per_item_not_majority (...) (n_unverified=50)
AssertionError: 'PASS' == 'PASS'

FAIL: test_missing_support_record_blocks
AssertionError: 'PASS' == 'PASS'

FAIL: test_per_item_admissibility_blocks_even_when_attestation_covers_subject (...) (inadmissible='not-measured-or-matched')
AssertionError: 'PASS' == 'PASS'
  [same for 'non-deterministic-method', 'not-replayable', 'replay-availability-absent']

FAIL: test_explicit_source_content_digest_must_agree_with_attestation
AssertionError: 'PASS' == 'PASS'

FAIL: test_r02b_additive_interface_is_declared
AssertionError: 'support_records' not found in {'verifier_attestation_ref', 'supporting_evidence_refs', 'verifier_attestation', 'checks', 'report_id', 'artifact_id', 'qc_scope'}
```

## 7. Owned paths actually changed

- `tests/gate3/test_fr14_technical_qc_coverage.py` — CREATED (RED module).
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R14-fr14-qc-coverage.md` — this memo.

No other path was written. No production, schema, existing-test, or scratch file exists in the repo
from this lane (all throwaway run output was kept under `/tmp`).

## 8. Candidate-B mapping

Not in scope for this RED lane. Per contract §5 and R-02.e, no Candidate-B artifact bears on the
`qc.py` intersection-versus-coverage defect, and `src/gate3_challenger_b/**` /
`tests/gate3_challenger_b/**` are forbidden. No B source was inspected (**NOT_OBSERVED**).

## 9. Risks / NOT_OBSERVED

- **R-1 (interface shim):** `_qc()` is a feature-detecting constructor shim, deliberately disclosed in
  the module docstring and §6. It preserves the functional RED and cannot mask a defective GREEN
  (§6). A reviewer who prefers a raw constructor call can replace `_qc(...)` with `QCReport(...)`;
  that only changes the base-SHA failure from `AssertionError: 'PASS' == 'PASS'` to
  `TypeError: unexpected keyword argument`, which is a strictly weaker RED signal.
- **R-2 (no end-to-end reach):** the full Task-36 chain does not reach technical QC at base
  (`test_m3_end_to_end.py` constructs no `QCReport`; FR-15 owns that chain). These are unit REDs over
  a *real* fixture → real refinement → real verifier attestation, not synthetic dicts. E2E RED is
  blocked until FR-15 lands — consistent with L09 R-1.
- **R-3 (schema boundary):** `schemas/gate3/qc_report.json` at base declares `additionalProperties:
  false` and exactly `report_id, artifact_id, qc_scope, edit_qc_status, checks,
  supporting_evidence_refs, verifier_attestation_ref`; it declares **neither** `support_records` nor
  `source_content_digest` (observed by reading the file). R-02.b mandates the runtime fields but does
  not require `to_record()` to emit them. If FR-14's GREEN emits either field in `to_record()`, the
  persisted record will not validate against the current schema; that schema delta is FR-10-owned
  (R-03.2) and this lane must not edit it. **NOT VERIFIED:** whether the frozen Appendix A.9 body
  already declares these two properties — I did not read the Appendix A body (out of this lane's
  read scope), and `grep -rn "support_records" docs/` returned no match, so I cannot confirm the
  parent packet's claim that A.9 already declares them. Flagging for FR-10/root.
- **NOT_OBSERVED:** any GREEN/repair (this lane is RED only); runtime certification RT-01–RT-04;
  protected/archive media; provider/model inference; real human editorial QC; production
  render/export; Candidate-B source; `scripts/run-gate3-suite.sh` execution (it would fail on this
  RED module's intended failures until GREEN, so it was not run).
- **NOT_OBSERVED:** whether FR-06 lands a changed attestation shape before FR-14 GREEN; the tests
  depend only on the frozen `verify.py` attestation keys already exercised by `test_verify.py`.

## 10. Handoff

| Field | Value |
| --- | --- |
| Status | RED authored, empirically failing at base for the intended reason, committed |
| Verdict | **FR-14 RED PROVEN** at `1ef3d1c8`: 7 test methods fail with `AssertionError: 'PASS' == 'PASS'` / interface-absent; 7 controls already green |
| RED command | `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr14_technical_qc_coverage -v` → `Ran 14 tests ... FAILED (failures=11)` |
| Suite command | `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` → `Ran 93 tests ... FAILED (failures=11, skipped=1)`; all failures confined to the new module |
| Unwired predicate | `may_consume_for_pass` (`evidence.py:19`) and `attestation_covers` (`evidence.py:16`) have zero callers in `src/`/`scripts/` (F2) |
| GREEN obligation | implement R-02.b exactly: additive `support_records`/`source_content_digest`; per-item `may_consume_for_pass` coverage for every `supporting_evidence_refs` member; explicit digest disagreement blocking; retain all existing whole-report conditions; do not keep the intersection as a fallback |
| Changed paths | `tests/gate3/test_fr14_technical_qc_coverage.py`; this memo |
| Head SHA | RED artifact commit `91f665cab7cc81a778c488c0b4c5069faa06e0a1` (RED module + memo); branch tip `red/R14-fr14-qc-coverage` = head reported in the lane handoff pointer |
| Blockers | None. One flag for FR-10: `qc_report.json` does not declare the two new properties (R-3). |
