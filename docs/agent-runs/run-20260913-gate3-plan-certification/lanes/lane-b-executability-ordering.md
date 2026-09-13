# Lane B — certification of executability, ordering and milestone gates

**Lane id:** `040c1f9a-5d93-4e00-bd27-8a5e3181eeba`
**Run:** `run-20260913-gate3-plan-certification`
**Frozen SHA:** `7d39003b87b908704b3da5422f01761850c809ac` — CONFIRMED (`git rev-parse HEAD` == frozen; `src/gate3`, `tests/gate3`, `schemas/gate3` all absent)
**Artifact:** `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` (6221 lines)
**Read-only:** YES — no file created, modified or deleted; no repository script executed
**Verdict:** **NEEDS_CORRECTION**

The report below is reproduced verbatim as delivered by the lane.

---

LANE: B
FROZEN_SHA_CONFIRMED: 7d39003b87b908704b3da5422f01761850c809ac | YES
  (git rev-parse HEAD == frozen; src/gate3, tests/gate3, schemas/gate3 all absent)

EXECUTION_ORDER:
  declared_overrides: [R-15 only] — Appendix B L5991-5996 "Execution-order override (binding; see ruling
    R-15)" and Appendix C R-15 L6055-6062 "Task 31 executes before Task 30; this is the only execution-order
    override in the plan." Stated normatively, twice, and sufficient: the sole module-level forward
    reference is Task 30 -> gate3.container (Task 31), imported lazily at verify.py L3882.
  undeclared_forward_references: NONE. (Task 28's undefined `RECIPES` is a missing-import defect against an
    EARLIER task, not an ordering break.)

RED_REACHABILITY_VIOLATIONS:
  T29 Step2 (L3769) "one or more assertions fail until all earlier tasks are complete" — unreachable:
    contract blob == c0b665d… (git hash-object verified), proposal == 351a03d… (verified), the 6 forbidden
    tokens occur only in the test file itself (L3745), .gitignore:26 already has `media/`,
    `git check-ignore -q media/probe.bin` exits 0, `git ls-files media` empty. Step3 adds no code → Step2 ≡ Step4 → PASS.
  T32 Step2 (L4343) "FileNotFoundError: tests/gate3/test_m3_discriminating_vfr.py" — impossible; Step1 wrote
    that file. Actual failure: `NameError: name 'tmp' is not defined` (L4302).
  T33 Step2 (L4409) FileNotFoundError of its own Step-1 file — impossible; both tests would PASS.
  T34 Step2 (L4471) same FileNotFoundError claim for its own Step-1 file — impossible.
  T36 Step2 (L4751) "FAIL until all M2 joins are consistent" — Step3 is "No production change" → Step2 ≡ Step4 → PASS.
  T38 Step2 (L5205) "ModuleNotFoundError: No module named 'gate3.lease' (before Task 25)" — unreachable at
    Task 38; the fallback "child-run must still fail until every other task's tests are green" is false.
  (T32/33/34 prose honestly invokes R-7; only their literal `Expected: FAIL` lines are wrong. T36 has no honest label.)

GREEN_REACHABILITY_VIOLATIONS:
  T28: L3655 `self.assertIn(f["recipe"], RECIPES, f["id"])` — `RECIPES` never imported (test_catalog.py imports
    only `unittest, json, pathlib`, L3630) → NameError → "OK (3 tests)" unreachable; module has 4 tests, not 3.
    Appendix D N-2 (L6192) claims it "imports only gate3.fixturegen"; it imports nothing from gate3.
    test_catalog is in the M2 exit list → M2 can never certify.
  T31: L4233 `media_time_offset = struct.unpack_from(">i", raw, elst[0] + 8)[0]` reads elst's
    segment_duration, not media_time. Writer L3482 packs entry_count then `>IiHH`(segment_duration=0,
    media_time=125,…): s+4=entry_count, s+8=segment_duration, s+12=media_time. struct check: plan's offset → 0,
    correct → 125. Fails L4082 and the origin probe L4138 → "OK (9 tests)" unreachable; halts at T31 Step4 under R-15.
  T32: L4302 `generate_fixture("vfr_nonuniform", tmp.name, …)` — `tmp` undefined (Step1 binds `d`, L4300) →
    setUp NameError → all 4 tests ERROR. Appendix D N-3 (L6193) claims "FIXED — tmp.name → d"; grep shows
    L4302 is the only occurrence — the claimed fix is absent.
  T30: Step4 claims 7 tests (L4025); the "relevant cases" block's 4th name duplicates the Step-1 method
    (L3845 vs L3996) → 6 distinct methods → "OK (6 tests)".
  T34: test_nonzero_origin_is_measured_from_container_bytes fails via the same elst defect.

MILESTONE_GATES:
  T29 M2 exit (L3794-3806) lists 28 modules; Tasks 1–29 create 29 — `tests.gate3.test_fixturegen` (T27) is
    missing. With G-1 (test_catalog) the M2 exit gate is unsatisfiable as written. UNSATISFIABLE GATE: M2.
  T38 authority: authoritative runner = scripts/run-gate3-suite.sh (L5210-5228, R-3), explicitly excluding
    test_suite_budget + test_lease (L5113/5223) — correct; receipt cites it (T37 DEFAULT_SUITE L5022; T38 Step5
    L5248); no self-discovering normative command remains. Budget test can pass with its 2 self-exclusions
    (`total == len(modules)`, L5169). Silent drops: (a) test_fixturegen from the M2 list; (b) run-gate3-suite.sh
    excludes test_lease but never runs it — step A lives only inside test_suite_budget (L5119-5125), so the
    receipt's recorded suite command omits it; (c) T38's measured budget excludes test_lease + test_suite_budget
    runtimes although R-14 (L6131) says the ceilings are for the COMPLETE serial suite.

RESOURCE_CEILINGS:
  wall clock: MEASURED — Lease own monotonic acquire/release (L3208-3212, 3222-3237); T38 asserts
    observed_wall_clock_seconds < 300 (L5170) and bounds each child by remaining = 300 − elapsed_seconds
    (L5144-5152). Cumulative-vs-per-child is CORRECT.
  disk: MEASURED — directory_mib() walks the FS (L3180-3188), sample_disk() records peak (L3220), T38 watches
    GATE3_ARTIFACT_ROOT (L5132-5140, 5159). Sampled per-module, so a cumulative sampled peak, not instantaneous.
  artifact root: single — GATE3_ARTIFACT_ROOT read by scratch_dir (L3436-3440), set once in T38 child env (L5135).
  concurrency=1: ASSERTED but NOT measured — evidence() emits the constant MAX_CONCURRENCY (L3255); T38's
    assertEqual(ev["concurrency"], 1) (L5161) is trivially true; run-gate3-suite.sh acquires no lease (L5216-5228).
  COMPLETE-suite 300 s/256 MiB: asserted (R-14) but measured only over the non-excluded subset; the authoritative runner measures neither.

FILES_MAP_VIOLATIONS:
  created-but-not-declared: scripts/make-gate3-receipt.py (T37 Files L4774), scripts/run-gate3-suite.sh
    (T38 Files L5101), docs/gate3/evidence/ (T38 Step5 L5249); §1 L98-101 lists only scripts/verify-gate3.py and
    docs/gate3/implementation-receipt.md.
  §1 tests bullet (L92) does not cover test_smoke/test_schemas/test_catalog/test_contract_compat/test_m3_*/test_suite_budget.
  declared-but-never-created: NONE.
  same-file pair mis-disclosed: temporal.py created T4, modified T5,6,7,**8**,9; Appendix C L6014 says "5–7 and 9"
    (omits T8) and attributes a pts.py edit to T9, whose Files line (L1027) touches only temporal.py.

SCHEMA_TASK_AGREEMENT:
  A.1 MISMATCH both directions — required-but-never-produced: conditional time_base_or_rate (L5454-5457) and
      mapping_artifact_ref (L5458-5460); T15 derives only observation_group_key/binding_eligible (L1808-1811) and
      its own ADMITTED source_pts test (L1663-1665) has neither (BASE L1645-1656, grep 0). produced-but-not-admitted:
      record = dict(raw) (L1803) carries `method` (L1665) but A.1 has no `method` property under
      additionalProperties:false (L5422) → rejected.
  A.2 OK for PreRevisionRecord; resolve_prerevision output (L1512-1521, revision_resolution="RESOLVED") is not
      admitted by A.2 and no schema covers the resolved record.
  A.3 required-set/type OK (incl. nullable frame_ordinal_basis); refine emits proxy_time/rendered-output
      (L1967-1971) outside A.3's enums (L5496-5497) → produced-but-not-admitted.
  A.4 OK · A.5 OK · A.6 OK.
  A.7 MISMATCH — schema requires `timeline_domain` (L5594); T23 field is `domain` (L2834, test L2772); no serializer renames it.
  A.8 shape OK but producer_attempt_id optional at runtime (L1385; unchecked in __post_init__ L1391-1401) while
      A.8 requires minLength 1 (L5628); m1–m4 (L1320-1343) omit it.
  A.9 OK — to_record() emits exactly the 6 required keys + derived verifier_attestation_ref (L3039-3051) matching the allOf (L5666-5671).
  A.10 constructor OK; consumer MISMATCH — is_verifier_produced (L2192-2210) checks only 9 provenance fields, so
      records missing A.10-required subject_assertion_refs and NOT_OBSERVED pass. T18 (L2100-2112, also missing
      observed_result), T24 (L2896-2908) and T37 (L4787-4800) literals are not A.10-valid yet yield QC PASS and
      m3_would_be_claimable=True (T37 L4851-4859).
  A.11 OK.
  A.12 REQUIRED-BUT-NEVER-PRODUCED — no task creates/emits a run_manifest record (grep: only L96, 5726-5786).

NEW_BLOCKING_FINDINGS:
  B1 T31 elst offset bug (L4233) → T31 Step4 fails 2/9 and halts execution under R-15.
  B2 T28 undefined RECIPES (L3655) → Step4 fails; T29's M2 exit can never be green.
  B3 T32 tmp.name (L4302) → Step4 fails; Appendix D N-3's claimed fix is absent.
  B4 T29 M2 exit command omits test_fixturegen (28 of 29 modules).
  B5 A.1 ↔ T15 source_pts contradiction — the plan's own ADMITTED test record violates the normative schema.

NEW_MATERIAL_FINDINGS:
  M1 T30 count 7 vs 6 (duplicate method name L3845/L3996).
  M2 REDs unreachable as stated in T29/32/33/34/36/38 (incl. FileNotFoundError for files Step1 just wrote).
  M3 concurrency==1 is a constant, not a measurement; run-gate3-suite.sh enforces nothing.
  M4 "COMPLETE serial suite" ceilings exclude test_lease + test_suite_budget; the authoritative runner measures neither.
  M5 run-gate3-suite.sh excludes test_lease without executing it (step A lives only in test_suite_budget).
  M6 A.12 has no producer; A.7 key-name mismatch; A.8 producer_attempt_id unenforced.
  M7 is_verifier_produced weaker than A.10.
  M8 §1 omits scripts/make-gate3-receipt.py, scripts/run-gate3-suite.sh, docs/gate3/evidence/.
  M9 Appendix C L6014 shared-files row wrong (omits T8, invents pts.py T9); Appendix C L6017's
     "test_catalog imports only gate3.fixturegen" is false.

NOT_OBSERVED:
  No test was executed — no implementation exists (mandated). All verdicts are static re-derivation plus
  struct/git/filesystem checks. Python 3.14.7 / ffmpeg 9.0.1 availability (plan §0.1) unverified; the approved
  design spec's internal requirements beyond the plan's citations unverified. No files were created, edited, or deleted.

LANE_VERDICT: NEEDS_CORRECTION

---

## Controller note

Lane B is the only lane that found BLK-3 (the `elst` offset defect). The controller re-derived it
byte-exactly using the plan's own writer layout and **confirms** it: `elst[0]+8` yields `0`
(segment_duration), while the correct `elst[0]+12` yields `125` (media_time). This finding is upheld in full
and is one of the two most consequential blocking defects, because under ruling R-15 it halts execution at
Task 31, before the M3 evidence chain can begin.
