# Lane C -- contract, schema and structural integrity

- **Frozen SHA:** `d80e8734b1ab364eb5f900ccfcf0c530443b2948` (branch `controller/gate3/portfolio-v1`).
  Verified with `git rev-parse HEAD`; working tree clean apart from a pre-existing untracked `.agents/`
  (not created by this lane). No checkout / commit / stash / reset / push was performed.
- **Effective model/reasoning:** **`deepseek-v4-flash` / reasoning `high`**, per the explicit
  human override of `AGENTS.md` §21 for this wave. I do **not** claim `gpt-5.6-luna` compliance.
  Honest limitation: I can read the exposed model id and effort setting, but I cannot independently
  attest the runtime's internal effort routing.
- **Verdict: FAIL** -- the M-8 closure claim I was told to confirm is **falsified by executable
  evidence**, and the plan's Appendix D count-closure assertion is false for Task 6. Every other
  re-checked finding (M-1, M-2, M-3, M-4, M-5, M-6, M-7) is **CLOSED by independent runtime
  probes**. **No VERIFIED BLOCKING defect was found in this lane's scope**; the failing items are
  graded VERIFIED MATERIAL below.
- **M-4 / M-5 / M-6 / M-7 / M-8 verdicts:**
  M-4 CLOSED | M-5 CLOSED | M-6 CLOSED (as stated; two fail-closed residuals noted) |
  M-7 CLOSED | **M-8 PARTIALLY CLOSED / NOT CLOSED as stated**.
- **M-1 / M-2 / M-3 verdicts:** M-1 CLOSED, M-2 CLOSED, M-3 CLOSED.

## Method and materialization

I read `/tmp/g3ev/rehearse.py` and `/tmp/g3ev/full_rehearsal.py` for the extraction *convention*
only, then wrote my **own** materializer (`/tmp/certC2/mat.py`) and my **own** probes. I did not run
any prior lane's script (`/tmp/g3v2/*`, `/tmp/certB2/*`, `/tmp/g3ev/adversarial.py`).

- Tree: **`/tmp/certC2-tx42ifva`** (`/tmp/certC2/ROOT`), built by `python3 /tmp/certC2/rehearse_full.py`
  with **Task 31 before Task 30** (R-15), 38 tasks, 12 Appendix-A schemas, A.13 → `test_schemas.py`,
  `.gitignore`, `git init` + commit so the contract guard's git checks are live.
- An **independent** JSON-Schema validator was written for this lane (`/tmp/certC2/iv.py`) so that a
  "validates against A.x" claim is never accepted on the plan's own `schema_subset.validate` alone.
  Every schema-conformance result below was produced by **both** validators.
- Baseline: per-module loop -> **PER-MODULE GREEN 38/38**; authoritative runner
  `bash scripts/run-gate3-suite.sh` -> **rc=0**, `modules_executed=38`, `modules_expected=38`,
  `failures=[]`, `resource_failure=null`, `observed_wall_clock_seconds=1.719`,
  `observed_peak_disk_mib=0.0959`; `unittest discover` -> **Ran 249 tests, OK**.
- All verifier/receipt probes ran with `cwd` = tree root (`gate3.verify` resolves `src/gate3` and
  `docs/...` relative to CWD).

## 1. M-4 -- A.8 method/exactness (CLOSED)

Command: `cd $ROOT && PYTHONPATH=$ROOT/src:$ROOT python3 /tmp/certC2/probe_m4.py`

Observed (abridged):

```
A.8 method enum   : ['identity', 'affine', 'frame_list', 'piecewise']
A.8 exactness enum: ['exact', 'quantized', 'unverified']
A.8 exactness required?: False
EXACT set-equal to A.8 method   : True
EXACT set-equal to A.8 exactness: True
[1] 96 real MappingArtifact projections: json.dumps OK + A.8 valid + exactness emitted -> failures: 0
[2] method='exact' rejected as method: method must be one of ('identity','affine','frame_list','piecewise')
[2] method='quantized' rejected as method: ...
[2] method='unverified' rejected as method: ...
[3] exactness='identity' rejected as exactness: exactness must be one of ('exact','quantized','unverified')
[4] overlap between the two vocabularies: NONE (disjoint)
[5] negative-control problems: NONE
```

- `METHOD_TOKENS` is **set-equal** to A.8's real `method` enum; `EXACTNESS_TOKENS` is **set-equal** to
  A.8's real `exactness` enum; the two vocabularies are **disjoint**.
- The 96-case cross product of `method × residual ∈ {None,0,1,-1} × validated_sample ∈ {(),(0,),(0,13,25)} × reconstruction`
  all **JSON-serialise**, all **validate against the real A.8** (plan validator *and* independent
  validator, 0 errors), and **every** projection emits an `exactness` key from its own vocabulary.
- Negative controls hold: all three exactness tokens are rejected as `method`; all four method tokens
  (plus `nonsense`) are rejected as `explicit exactness`. So a real `MappingArtifact` cannot emit a
  record A.8 rejects through either channel.
- Both serialisation **and** A.8 validation are genuinely exercised in-plan:
  `tests/gate3/test_schemas.py::test_representative_RUNTIME_records_conform_to_their_schemas`
  validates `MappingArtifact(...).to_record()` against `schemas/gate3/mapping_artifact.json`
  (plan lines 8331-8391) and passes (18/18 in `test_schemas`).
- Adversarial boundary cases that reach A.8: empty `mapping_id` and empty `validated_sample` are
  A.8-admissible (A.8 sets no `minLength`/`minItems` there); that is A.8's own laxity, not a producer
  escape. `digest`/`parents`/`retention`/`availability`/`producer_attempt_id`/`hop`/`artifact_type`
  are enforced at the producer.

## 2. M-5 -- A.6 JSON-serialisability with a real decision (CLOSED)

Command: `cd $ROOT && PYTHONPATH=$ROOT/src:$ROOT python3 /tmp/certC2/probe_m5_m6_m7.py`

Observed:

```
live decision type          : EditorialDecision
pinned_decisions value type : dict
live EditorialDecision left anywhere in record? False
json.dumps(record)          : OK  (1452 bytes)
A.6 plan validator          : OK
A.6 independent validator   : OK
A.4 nested decision valid   : OK
nested decision keys        : ['decided_on_refinement','decided_on_revision','decision_class',
                               'decision_id','fixture_scope','options_considered','principal_kind',
                               'principal_ref','rationale']
negative control (raw object): TypeError as expected -> Object of type EditorialDecision is not JSON serializable
```

- A real `EditPlanRevision` built with a real `EditorialDecision("d1","SYNTHETIC_HUMAN",..., fixture_scope="SYNTHETIC_FIXTURE")`
  projects `pinned_decisions["ref_1"]` to a **dict**, `json.dumps` succeeds, and the record validates
  against the **real A.6** under both validators; the nested value also validates against the **real A.4**.
- The negative control proves the probe can detect the original defect: the pre-fix shape (the live
  object itself) raises `TypeError: Object of type EditorialDecision is not JSON serializable`.
- Note (non-blocking): A.6 types `pinned_decisions` as bare `{"type":"object"}`, so schema validity
  alone cannot detect a regression here — only `json.dumps` can. The plan's test and my probe both do
  the `json.dumps` check.

## 3. M-6 -- stream identity (CLOSED as stated; two fail-closed residuals)

Command: `cd $ROOT && PYTHONPATH=$ROOT/src:$ROOT python3 /tmp/certC2/probe_m5_m6_m7.py`

Observed:

```
measurement stream_index    : 0
measurement stream_count    : 1
stream_identity_derivation  : first_timing_bearing_trak_in_moov_order
refine(stream_index=0)      : True {'derivation': 'duration_ts - last_pts', ...}
refine(stream_index=99)     : False {'blocked': 'TAIL_STREAM_INDEX_MISMATCH', 'declared': 99, 'measured': 0}
verifier agreement          : DISAGREE
observed claimed/measured   : 99 0
stream_identity_matches     : False
mandatory_checks_passed     : False [... "MANDATORY_CHECK_NOT_PASS: source_stream_and_tail_identity='FAIL'" ...]
mandatory check names       : ['canonical_contract_blob_unchanged','gate3_does_not_import_other_gates',
                               'independent_re_derivation','source_stream_and_tail_identity']
```

Persisted measurement (`docs/gate3/evidence/container-measurement.json`) carries
`"stream_index": 0, "stream_count": 1`.

- The container measurement **records stream identity** (`stream_index`, `stream_count`,
  `stream_identity_derivation`) from the parsed `moov` (plan lines 5845-5851).
- The refinement **requires the measured stream to equal the requested `stream_index`**
  (`TAIL_STREAM_INDEX_MISMATCH`, plan lines 2835-2837).
- The verifier **compares** it (`claimed_stream_index`/`measured_stream_index`/`stream_identity_matches`,
  plan lines 5308-5310; `ok = ... and obs["stream_identity_matches"]`, line 5328-5329) and the result is
  a **MANDATORY** check (`MANDATORY_VERIFIER_CHECKS` line 5258-5265, emitted at 5422-5429); a FAIL
  makes `mandatory_checks_passed` False and blocks the receipt.
- A bogus index is **never silently reinterpreted as stream 0**: the measurement still reports `0` and
  the comparison is `False` — the claim is *rejected*, not rewritten.
- Fail-closed residuals (non-blocking, and independently corroborated by Lane B items 1d-ii/6b/6c):
  (a) on the **non-tail** path `refine` performs no measurement, so a requested `stream_index=99` is
  emitted verbatim with `is_binding_eligible=True` (I reproduced this:
  `stream_index emitted: 99`, `binding_eligible: True`, `end_is_stream_tail: False`; no production code
  consumes `is_binding_eligible`, and the verifier rejects such a record);
  (b) `stream_count` is recorded and propagated but is **never used as a bound** anywhere — the only
  admissible measured identity is the hard-coded `0` ("first timing-bearing trak"), so a genuinely
  multi-stream container with `stream_index>0` can never be verified. This fails **closed**.

## 4. M-7 -- ownership guard (CLOSED)

Commands: `cd $ROOT && PYTHONPATH=$ROOT/src python3 -c ...` (see probe), plus the fail-closed
self-check demonstration from a directory with no Gate-3 tree.

Observed:

```
cwd: /private/tmp/certC2-tx42ifva
real scan: 29 problem= None
offenders: []
_check_gate_ownership: PASS []

nested tree files/problem   : 2 None -> offenders: ['evil.py: import gate1']
EMPTY dir files/problem     : [] GATE3_SOURCE_SCAN_EMPTY: /tmp/.../empty
  -> fails closed?          : True
MISSING dir problem         : GATE3_SOURCE_ROOT_MISSING: /tmp/.../absent
missing-root self-check: FAIL ['GATE3_SOURCE_ROOT_MISSING: src/gate3']
empty-root self-check  : FAIL ['GATE3_SOURCE_SCAN_EMPTY: src/gate3']
verify._check_gate_ownership uses scan_gate_sources: True
verify.py mentions gate_source_files(): False
```

- The scan is **RECURSIVE** (`base.rglob("*.py")`, line 5078) and a **nested subpackage containing
  `import gate1` is detected** (`evil.py: import gate1`), while a string that merely mentions
  `import gate0` is correctly ignored (AST-based, not substring).
- It **FAILS CLOSED**: a missing root returns `GATE3_SOURCE_ROOT_MISSING`, an empty directory returns
  `GATE3_SOURCE_SCAN_EMPTY`; both make the verifier's own check report `FAIL`, never PASS.
- The verifier's self-check (`verify._check_gate_ownership`, lines 5374-5387) calls the **fail-closed
  entry point** `scan_gate_sources()` and treats a non-`None` problem as a mandatory failure. The
  non-fail-closed accessor `gate_source_files()` (line 5084) is **not referenced** by the verifier or by
  Task 29's test (which now uses `scan_gate_sources()` at lines 4935 and 4998).
- The empty-directory branch has **no dedicated plan test** (`test_a_missing_source_tree_fails_closed_...`
  covers only the missing root), but the behaviour is correct — verified directly above.

## 5. M-8 -- A.1 ingress enums (NOT CLOSED as stated; the three named fields ARE closed)

Command: `cd $ROOT && PYTHONPATH=$ROOT/src:$ROOT python3 /tmp/certC2/probe_m8.py`

The three **named** fields behave exactly as the plan claims:

```
--- assertion_status='BOGUS'          disposition=REJECTED ['ASSERTION_STATUS_OUTSIDE_CANONICAL_SET'] record=None
--- assertion_status='ACTIVE '        disposition=REJECTED ['ASSERTION_STATUS_OUTSIDE_CANONICAL_SET'] record=None
--- refinement_eligibility='MAYBE'    disposition=REJECTED ['REFINEMENT_ELIGIBILITY_OUTSIDE_CANONICAL_SET'] record=None
--- provider_status='TIMEOUT'         disposition=REJECTED ['PROVIDER_STATUS_OUTSIDE_CANONICAL_SET'] record=None
--- both named fields absent          disposition=REJECTED ['MISSING_ASSERTION_STATUS','MISSING_REFINEMENT_ELIGIBILITY']
```

So an out-of-vocabulary `assertion_status` / `refinement_eligibility` / `provider_status` is **never
silently rewritten into a different valid claim** — the candidate is rejected outright, and no
`original_claim` surface exists for a rejected candidate at all (only ADMITTED/DOWNGRADED records carry
`original_claim`, which does preserve the raw claim verbatim — verified for the downgrade path).

**But the general claim is false.** An **ADMITTED** normalized record can carry fields whose values the
real A.1 schema rejects. Reproduced with the real `validate_candidate` and the real
`schemas/gate3/ingress_candidate.json`:

```
--- method.method_kind = 'bogus' (semantic_seconds, no downgrade trigger)
    disposition=ADMITTED reason_codes=[] downgrades=[]
    record A.1 valid? plan=["$.invocation_provenance.method_kind: 'bogus' not in enum
                                  ['deterministic','model_scored','human_judged']"]
                      indep=same
--- start='1', end='5' (strings, A.1 requires integer)
    disposition=ADMITTED
    indep=["$.start: expected ['integer'], got str", "$.end: expected ['integer'], got str"]
--- evidence_assertion_refs=[1,2] (non-string items)
    disposition=ADMITTED
    indep=["$.evidence_assertion_refs[0]: expected ['string'], got int", ...]

### RESULT: ADMITTED records that A.1 REJECTS
    ADMITTED-BUT-INVALID: method.method_kind = 'bogus'
    ADMITTED-BUT-INVALID: start='1', end='5'
    ADMITTED-BUT-INVALID: evidence_assertion_refs=[1,2]
```

Also reproduced on the DOWNGRADED path (A.1-invalid record emitted, not just admitted):
`method.rank='high'` -> `$.invocation_provenance.rank: expected ['integer','null'], got str`;
`method.score='top'` -> type error; `time_base_or_rate={'num':'1','den':25}` ->
`$.time_base_or_rate.num: expected ['integer'], got str`.

Root cause: `reject_predicate` enforces vocabularies for the three named fields and `time_domain` /
`evidence_class` / `producer_kind`, but it never type/enum-checks `invocation_provenance.method_kind`,
`rank`, `score`, `start`/`end`, `time_base_or_rate.{num,den}` or `evidence_assertion_refs` items; the
ADMITTED record is assembled by key-filtering (line 2458-2459) and **never validated against A.1**.
The plan's own test helper `assert_a1_admissible` (lines 2104-2113) checks only key presence and the two
conditional requirements — despite the name of
`test_every_admitted_record_satisfies_the_A1_enum_vocabularies` — and A.13's representative admitted
record (line 8344-8352) carries **no `method`**, so it never produces an `invocation_provenance` and the
gap is invisible to the suite. This directly falsifies the ledger's §17 matrix row
"invalid canonical enums | cannot produce ADMITTED A.1-invalid record" and the M-8 comment at plan
line 2260 ("an A.1-invalid value [was] emitted as ADMITTED").

Severity: **VERIFIED MATERIAL**, not blocking M3 claimability — `validate_candidate` has **no production
consumer** in the materialized tree (grep: only `tests/gate3/test_ingress.py` and `test_schemas.py`
call it; `prerevision.py` mentions it only in a docstring). This is the same finding, independently
reached, as Lane B's "M-8 not fully closed" (`cert-b-adversarial.md` lines 165-173).

## 6. M-1 / M-2 / M-3 (all CLOSED)

**M-1 -- `scripts/verify-gate3.py` has a real producing block.** The block exists at plan lines
5453-5505 (44 lines of real argparse + `run_verification` + non-zero exit). Exercised end to end:

```
$ PYTHONPATH=src python3 scripts/verify-gate3.py --evidence-dir docs/gate3/evidence \
      --container /tmp/certC2/media/a.mp4 --subjects-json /tmp/certC2/subjects.json
{"agreement": "AGREE", "mandatory_check_failures": [], "mandatory_checks_passed": true, ...}
EXIT=0

$ ... (no --subjects-json)
{"agreement": null, "mandatory_check_failures":
   ["MISSING_MANDATORY_CHECK: independent_re_derivation",
    "MISSING_MANDATORY_CHECK: source_stream_and_tail_identity"],
 "mandatory_checks_passed": false, ...}
```
It is **not** an "always 0" stub. A generalised orphan check over every task's `Files:` line and every
fenced block found **zero** declared-but-unproduced paths (`src/gate3/contract_guard.py` appears only in
the historical Appendix D rows that record its removal).

**M-2 -- `docs/gate3/implementation-receipt.md` has a real producing operation.** `render_receipt_markdown`
inside `scripts/make-gate3-receipt.py` (plan lines 7211-7240) writes the declared durable path from the
**observed** receipt. Run: `PYTHONPATH=src python3 scripts/make-gate3-receipt.py --candidate-sha REHEARSAL --passed 249`
-> **rc=0**, `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []`,
`agreement: "AGREE"`, `discriminating_vfr_verified: true`; the file was written (1504 B) with the four
required sections (`Scope and boundary`, `Observed checks`, `Reproducibility`, `NOT_OBSERVED`) and states
`Maturity: **M1_CONTRACTED**` and that promotion was not performed. Shape matches
`docs/gate0/implementation-receipt.md`.

**M-3 -- Task 30's claimed test count equals its methods.** Task 30's Step 4 claims
"`OK` (5 tests: the three entry-point/report cases, the fabricated-tail case and the bogus-stream-index
case)" (plan line 5512); the module defines exactly 5 `def test_` methods and runs `test_verify(5)`.

## 7. A.1-A.12 producer coverage matrix

Every producer below was **constructed for real** and its output checked with `json.dumps` + the plan's
validator + my independent validator (probe `/tmp/certC2/probe_coverage.py`).

| schema | runtime producer the plan names | exists? | validates? | schema-conformance test in-plan |
| --- | --- | --- | --- | --- |
| A.1 `ingress_candidate` | `gate3.ingress.validate_candidate` | yes | yes | A.13 `test_schemas` (validates only A.1's admitted subset) |
| A.2 `prerevision` | `gate3.prerevision.PreRevisionRecord.to_record` | yes | yes | A.13 `test_schemas` |
| A.3 `refinement` | `gate3.refinement.refine` | yes | yes | A.13 `test_schemas` |
| A.4 `editorial_decision` | `gate3.editorial.EditorialDecision.to_record` | yes | yes | A.13 `test_schemas` |
| A.5 `presentation_manifest` | `gate3.presentation.build_presentation_manifest` | yes | yes | **none** (non-blocking) |
| A.6 `edit_plan_revision` | `gate3.plan.EditPlanRevision.to_record` | yes | yes | A.13 `test_schemas` |
| A.7 `timeline_placement` | `gate3.placement.TimelinePlacement.to_record` | yes | yes | A.13 `test_schemas` |
| A.8 `mapping_artifact` | `gate3.mapping.MappingArtifact.to_record` | yes | yes | A.13 `test_schemas` |
| A.9 `qc_report` | `gate3.qc.QCReport.to_record` | yes | yes | A.13 `test_schemas` |
| A.10 `verifier_attestation` | `gate3.verify.build_verifier_attestation_from_re_derivation` | yes | yes | `src/gate3/receipt.py:113` (production) |
| A.11 `fixture_attestation` | `gate3.attestation.build_fixture_attestation` | yes | yes | **none** (non-blocking) |
| A.12 `run_manifest` | `gate3.runmanifest.build_run_manifest` | yes | yes | `test_suite_budget.py:64-65` |

**No schema has a missing producer. No producer emits a non-validating record.** Two schemas (A.5, A.11)
are never validated against their own normative body by any planned check — I validated both by probe and
they pass.

## 8. Document structural integrity (plan as data)

Probe: `python3 /tmp/certC2/probe_struct.py` (+ `probe_claims.py`, `probe_orphans.py`).

```
lines: 8683
fenced blocks: 135
fence pairing problems: 0
json blocks: 13 unparseable: 0
tables: 9 cell-count problems: 0 orphan rows: 1
placeholder-ish lines: 13
```

- **Fences:** 135 blocks / 270 markers, every block opened and closed; no unterminated fence, no fence
  glued to text on the same line, no fence indented >3 spaces, no closing fence carrying an info string.
  (The one fence at line 44 is a bare ``` ``` ``` demo block in §0.1, correctly opened and closed.)
- **Tables:** 9 well-formed tables, zero cell-count mismatches against their header. The single
  "orphan row" hit (L8313) is a **false positive** — `| G3_LOCAL_TOKENS | CROSS_GATE_TOKENS)` is a
  continuation line inside the A.13 Python block, not a table row.
- **JSON:** all 13 fenced JSON blocks parse (12 schema bodies A.1-A.12 + the Task 28 fixture catalog).
- **Placeholders:** all 13 `TODO/TBD/FIXME/PLACEHOLDER` hits are self-referential (the plan documenting
  the absence of placeholders at L7651/L8475, and A.13's own `for bad in ("TBD","TODO","FIXME")` guard at
  L8272). **No genuine placeholder text in normative content.**
  Parameterised command templates do exist and are intentional: `<module>` (L45, declared as the
  "canonical test command form"), `<fixture.mp4>` (L5503), `<observed>` (L7617).
- **Task numbering:** exactly 38 headings, no gap, no duplicate, max 38 (Appendix B's claim holds).
- **Declared artifacts:** 0 declared-but-unproduced paths.

**Structural violation found -- Task 6 Step 3/4 (L950-L966).** Task 6's declared test module writes
**5** `def test_` methods (L842-L891) but Step 4 demands `OK` (**7** tests, L971). The two missing
methods live in an **unlabelled, class-body-indented** fenced block (L952-L966) whose insertion point
is stated only in prose ("The Task 6 test gains the deviation case, and every existing unpack is updated
to the 4-tuple"). Reproduced consequence: materializing that block the literal way (append to the end of
the module) **compiles and reports `Ran 5 tests ... OK`** — the two T7 deviation-recording tests are
defined inside the trailing `if __name__ == "__main__":` block *after* `unittest.main()` runs, so they
are **silently never registered**. The pre-existing convention in `/tmp/g3ev/rehearse.py` drops the block
entirely (`target is None`) and likewise yields 5. Only an explicit splice *inside* `class TestVfr`
before the `__main__` guard produces 7 (my materializer records this as
`T6 L952 insert-before-main:tests/gate3/test_temporal_vfr.py`). This also makes Appendix D's
"counts" row (L8671: "all per-task counts re-scanned so that **claimed ≥ written** holds for all 38
tasks") **false for Task 6** under the labelled-artifact reading (5 written vs 7 claimed), and it
defeats the Step-4 acceptance signal for the safety-critical normative T7 deviation rule.

**Structural violation found -- Appendix C line 8472 counts are not reproducible.** The "recomputed
mechanically from the final task bodies" row claims `refine(...)` has "**all 9 call sites** (6 in Task
17, 1 each in Tasks 30, 36 and the Task 37 script)" and that `classify_vfr` has "**all 11 unpack
sites**". Mechanical recount over the frozen text: direct `refine(` call sites = **8** (T17 L2622,
L2683 incl. the `_refine` wrapper; T31 L5645, L5716; T33 L6256; T36 L6547; T37 L6698, L7179) — Task 30
has **0** (`from gate3.refinement import refine` at L5142 is an **unused import**); `classify_vfr`
unpack sites = **10** (L853, 864, 870, 878, 885, 955, 963, 2897, 5930, 6053), all with 4 targets. The
underlying property (every call site passes the three required params; every unpack uses 4 targets) is
confirmed by the green suite, but the *numbers* in a normative appendix are wrong.

**Structural violation found -- §2 declares a runtime symbol that does not exist.** §2's interface
contract (L174) declares `DISPOSITIONS = ("ADMITTED","REJECTED","DOWNGRADED")` in `ingress.py`;
`gate3.ingress.DISPOSITIONS` does **not** exist at runtime, no task's implementation block creates it,
and no test references it (it occurs exactly once in the whole plan). The same probe shows §2's
`build_receipt` contract (L263-268) **omits two real parameters**, `control_container_path` and
`fixture_container_path`, which exist only in Task 37's implementation (L7016-L7017, passed to
`verify_discriminating_report(control_path=..., fixture_path=...)` at L7047) and are passed by **no
caller anywhere in the plan** (grep: 3 occurrences total, all inside `receipt.py`). §2 also omits
`build_fixture_attestation`'s real `not_observed=()` keyword (L208-209 vs line 3287-3289).

## 9. Changed-interface closure

| removed interface | live occurrences | line numbers / classification |
| --- | --- | --- |
| `recompute_tail(..., container_measurement: dict \| None, ...)` | **none** | live signature is `recompute_tail(table, end, *, source_content_digest, stream_index, container_path)` (L2796-2797) |
| `container_measurement=container_measurement` | **none** | literal string absent from the whole document |
| `discriminating_vfr_passed: bool \| None` | **none** | zero occurrences; replaced by measured `discriminating_vfr_verified` (strict gate `is not True`, L6155) |
| `discriminating_vfr_passed is True` | **none** | zero occurrences |
| `find_forbidden_gate_imports(gate_source_files())` | **none** | verifier uses `scan_gate_sources()` (L5380); `gate_source_files` occurs only as its own definition (L5084) |

Deliberate negative controls (correct, not defects): `refine(..., tail={...})` inside
`assertRaises(TypeError)` (L2729-2732); `refine(..., container_measurement={...})` inside
`assertRaises(TypeError)` (L2740-2742, L5716-5719); `build_receipt(..., verifier_attestation=...)` /
`verifier_report=...` inside `assertRaises(TypeError)` (L6832, L6862).

Historical/prose retention, correctly labelled: Appendix D's M-1 row (L8553-L8554) and Appendix C's
row (L8472) name the *superseded* shapes (`verifier_agreement`/`verifier_independent`/…,
`record_wall_clock`/`record_peak_disk_mib`) explicitly as removed. §2's L190 still says a non-PTS-member
end is "admitted only via validated `tail` facts" — the word `tail` there names a parameter that no
longer exists (non-blocking stale wording; the mechanism is now `container_path` measurement).

Runtime confirmation of the closure: `inspect.signature(build_receipt)` contains **none** of
`verifier_agreement`, `verifier_independent`, `verifier_attestation_id`, `verifier_entry_point_id`,
`named_input_digest`, `verifier_attestation`, `discriminating_vfr_passed`.

## 10. Every prior material finding, re-checked

| # | Claim | Verdict | Decisive observed evidence |
| --- | --- | --- | --- |
| M-1 | `scripts/verify-gate3.py` has a real producing block | **CLOSED** | 44-line script materialized, runs, exit 0 on hold / exit 1 with `MISSING_MANDATORY_CHECK` otherwise |
| M-2 | `implementation-receipt.md` has a real producing operation | **CLOSED** | `make-gate3-receipt.py` rc=0, 1504 B md with all four required sections |
| M-3 | Task 30's claimed test count == distinct methods | **CLOSED** | claim 5, written 5, `Ran 5` |
| M-4 | A.8 method vocabulary exact + `exactness` separate + projection serialises/validates | **CLOSED** | 96/96 projections json+A.8 valid; both cross-vocabulary rejections fire |
| M-5 | A.6 projection JSON-serialisable, no live objects | **CLOSED** | `json.dumps` OK, nested value is a dict, A.6+A.4 valid; raw-object control raises TypeError |
| M-6 | stream identity recorded/required/compared/mandatory, no silent reinterpretation | **CLOSED** | `TAIL_STREAM_INDEX_MISMATCH`, `stream_identity_matches=False`, mandatory check FAIL, measured index stays 0 |
| M-7 | guard recursive + fail-closed + verifier uses it | **CLOSED** | nested `import gate1` detected; missing and empty roots both mandatory FAIL |
| M-8 | ADMITTED record can never carry an A.1-invalid canonical value (incl. adjacent fields) | **NOT CLOSED** | 3 ADMITTED-but-A.1-invalid records reproduced (`invocation_provenance.method_kind`, `start`/`end`, `evidence_assertion_refs` items) |

## Blockers

**VERIFIED MATERIAL -- M-8 is not closed for adjacent constrained A.1 fields.**
`gate3.ingress.validate_candidate` returns `disposition="ADMITTED"` with records the real
`schemas/gate3/ingress_candidate.json` rejects: `invocation_provenance.method_kind="bogus"` (enum),
`start`/`end` as strings (type), `evidence_assertion_refs=[1,2]` (item type); and on the DOWNGRADED path
`invocation_provenance.rank="high"`, `score="top"`, `time_base_or_rate.num="1"`. The plan's own
§17-matrix row and the M-8 comment claim the opposite. Mitigation that keeps this material rather than
blocking: the function has no production consumer in the tree, and the verifier/receipt chain does not
read it.

**VERIFIED MATERIAL -- Task 6's declared test count is unreachable by a literal materialization.**
The two T7 deviation-recording tests (L952-L966) are unlabelled and indented as class methods with no
insertion instruction; appending them (the natural reading) compiles and silently runs **5** tests while
Step 4 demands **7**, so the deviation-recording coverage the M4/Generation-1 repair added can vanish
with a green suite. Appendix D L8671's "claimed >= written holds for all 38 tasks" is false for Task 6
under the labelled-artifact reading.

**VERIFIED MATERIAL -- §2 interface contract drifts from the runtime.**
`ingress.DISPOSITIONS` is declared (L174) and never implemented (AttributeError at runtime);
`build_receipt`'s two real parameters `control_container_path`/`fixture_container_path` are absent from
the declared contract (L263-268) and are passed by **no caller anywhere**, so the digest-binding branch
they gate is dead in the whole plan (this is the structural face of Lane B's B2 blocker #2).

**No VERIFIED BLOCKING defect was found by this lane.** The full 38-module suite is green, the
authoritative runner is rc=0 with `failures=[]`, and all 12 schemas' real producers validate.

## Non-blocking observations

1. Appendix C L8472's mechanically-recomputed counts are wrong (8 direct `refine(` sites, not "9 … 6 in
   Task 17, 1 each in Tasks 30/36/37"; 10 `classify_vfr` unpack sites, not 11). Task 30 imports `refine`
   and never calls it (unused import, L5142).
2. §2 L190 still refers to validated "`tail` facts" as an admission channel; the parameter no longer exists.
3. `gate_source_files()` (L5084) is a defined-but-unreferenced non-fail-closed accessor; keeping it as a
   documented trap is defensible, but nothing uses it.
4. `stream_count` is measured and propagated but never used as a bound (M-6 residual, fails closed).
5. A.5 `presentation_manifest` and A.11 `fixture_attestation` have real, validating producers but **no**
   planned check validates them against their own schema bodies (A.13 covers 8; receipt covers A.10;
   `test_suite_budget` covers A.12).
6. The empty-directory branch of `scan_gate_sources` (`GATE3_SOURCE_SCAN_EMPTY`) has no dedicated plan
   test — only the missing-root branch is tested.
7. `test_no_canonical_status_namespace_is_extended` (L4922-4926) still uses a **non-recursive**
   `pathlib.Path("src/gate3").glob("*.py")` while the ownership guard beside it was made recursive —
   the same defect class M-7 fixed, in a different check.
8. The plan's `--passed <observed>` (L7617) and `--container <fixture.mp4>` (L5503) are unsubstituted
   command templates in normative steps; the accepted example `--passed 41` (L7267) does not match the
   real suite size (249 tests / 38 modules).
9. A.6 types `pinned_decisions` as bare `{"type":"object"}`, so M-5's class of defect is detectable only
   by `json.dumps`, never by A.6 validation.

## NOT_OBSERVED

- **Real media, real archive, provider/cloud/model execution, protected media:** not available and not
  authorized; all evidence here is synthetic and in-process.
- **Any implementation outside the plan-derived `/tmp` tree:** the repository contains no `src/gate3`,
  `tests/gate3`, `schemas/gate3` or `docs/gate3`, so the artifact's runtime semantics *are* the
  materialization; a different extraction convention can in principle change which code runs (see the
  Task 6 finding, where it demonstrably does).
- **Whether a naive/extractive implementer would in practice misplace Task 6's snippet:** I observed the
  *consequence* of the literal reading, not the behaviour of any human or agent implementer.
- **Independent attestation of the runtime's reasoning-effort routing:** not verifiable from inside the
  child; the recorded model/effort is what the harness exposes.
- **Whether Appendix D's historical rows ever existed in an earlier revision with the shapes they
  describe:** only the frozen text was inspected; I did not read repository history.
