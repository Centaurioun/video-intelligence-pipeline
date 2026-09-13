# Gate-3 residual plan repair — certification outcome

**Run id:** `run-20260913-gate3-residual-plan-repair`
**Frozen plan SHA certified:** `1e61853f6e23e4cf3d0a36306e2ea5bb15b74b47`
**Plan blob:** `6391dcaea72a7cb6c6de41feb65ac3402ac31955` (identical at `1e61853` and at HEAD)
**Certification wave:** one owner-authorized 3-lane independent read-only wave
**Goal-3 maturity token:** `M1_CONTRACTED` (unchanged; no promotion claimed or performed)

## PLAN_VERDICT = `G3_PLAN_NEEDS_WORK`

The residual repair is **INCOMPLETE**. The repaired plan is **not executable as written**: M2 and M3 are
both unsatisfiable. Per the owner's section 17, this task performed **no further repair**, launched **no
further certification wave**, did **not** bind `G3_PLAN_EXECUTION_SHA`, and did **not** start
implementation.

---

## 1. Lane verdicts

| Lane | Agent id | Scope | Verdict |
| --- | --- | --- | --- |
| A | `294d4711-4563-4da9-9118-fd8406555ca6` | Executability (RED/GREEN reachability, ordering, gates, runner, file map, counts) | **NEEDS_CORRECTION** |
| B | *(pending — see section 5)* | Contract/evidence fidelity | PENDING |
| C | *(pending — see section 5)* | Residual closure, regressions, O-rulings, false-FIX claims | PENDING |

Lane A was read-only, confirmed the frozen SHA and plan blob, and **executed** the plan's own modules
assembled into a throwaway tree with Python 3.14.7. Its run matrix: **34/38 modules green**; failing were
`test_mapping`, `test_schemas`, `test_m3_revision`, `test_suite_budget`. The plan's own authoritative runner
exited 1.

**Model/reasoning policy.** No per-spawn model selector is exposed on the subagent surface and no
repository-local default was discoverable, so effective child model/reasoning is **NOT VERIFIED**. Recorded
as a policy limitation, not as compliance.

---

## 2. VERIFIED BLOCKING findings (controller-confirmed)

Each was independently re-verified by the controller against the frozen text; each is reproduced verbatim
from the lane report and carries its source, severity, affected surface, why it blocks execution, and the
smallest likely future repair surface.

### BLK-A1 — Task 12 GREEN unreachable (the MAT-10 repair contradicted Task 12's own tests)

- **Source:** lane A. **Controller verification:** CONFIRMED. `src/gate3/mapping.py` now raises
  `"a mapping artifact requires a producer_attempt_id"` (plan L1600), while all four Step-1 constructors
  (L1515, L1522, L1529, L1536) omit it.
- **Severity:** BLOCKING.
- **Affected:** Task 12; the M2 milestone (Task 12 is inside Tasks 1–29).
- **Why it blocks:** 4 ERRORs; Task 12 Step 4's claimed `OK (4 tests)` (L1652) is unreachable, so the M2
  exit criterion ("every module for Tasks 1–29 passes") cannot be satisfied.
- **Smallest likely future repair surface:** add `producer_attempt_id` to the four Task-12 test
  constructors (or give it a default and enforce it only where A.8 requires it).

### BLK-A2 — Task 26 GREEN unreachable, three independent causes (Appendix A.13)

- **Source:** lane A. **Controller verification:** CONFIRMED, including the list-vs-set assertion and the
  missing constructor arguments.
- **Severity:** BLOCKING.
- **Affected:** Task 26 / Appendix A.13; the M2 milestone.
- **Why it blocks:** (a) L6918 `self.assertEqual(doc["required"], set(EXPECTED_REQUIRED["qc_report"]))`
  compares a JSON array (Python `list`) to a `set` — can never pass. (b) L6992–L6996 constructs
  `MappingArtifact` without `artifact_type`, `params`, `validated_sample`, `residual` — `TypeError`. (c) Behind
  (b): `MappingArtifact.to_record()` emits `validated_sample` as a **tuple**, but A.8 (L6649) declares
  `{"type":"array","items":{"type":"integer"}}` and the plan's own `schema_subset._type_ok` requires
  `isinstance(value, list)`. Lane A verified by repairing a throwaway copy that fixing (a)+(b) leaves (c)
  failing, and all three yield 17/17.
- **Smallest likely future repair surface:** fix the assertion to compare `set(doc["required"])`; supply the
  four constructor arguments in the conformance test; make `to_record()` emit a `list` for
  `validated_sample`.

### BLK-A3 — Task 33 GREEN unreachable (timing parsed after its scratch directory is deleted)

- **Source:** lane A. **Controller verification:** CONFIRMED. L5203
  `ma, mb = parse_iso_bmff_timing(a["path"]), parse_iso_bmff_timing(b["path"])` executes **after** the
  `with scratch_dir("t33_1") as d:` block (L5198) has exited.
- **Severity:** BLOCKING.
- **Affected:** Task 33; the M3 milestone.
- **Why it blocks:** `FileNotFoundError` on the already-deleted media, so Step 4's claimed `OK (2 tests)`
  (L5233) is unreachable. It passes only when `GATE3_ARTIFACT_ROOT` is set (which is why it can look green in
  a leased run). Contrast Task 31 (L4883), which parses inside its `with`.
- **Smallest likely future repair surface:** move the two `parse_iso_bmff_timing` calls inside the
  `with scratch_dir(...)` block.

### BLK-A4 — Task 29's guard contradicts Task 30's own source, breaking the M3 runner

- **Source:** lane A. **Controller verification:** CONFIRMED. `test_contract_compat` forbids the literals
  `"import gate0"`, `"from gate0"`, `"import gate1"`, `"import gate2"` in `src/gate3/*.py` (L4532), while
  Task 30's `src/gate3/verify.py` contains exactly those strings at L4726–4727 inside
  `_check_gate_ownership` (a deliberate guard that SCANS for such imports).
- **Severity:** BLOCKING.
- **Affected:** Tasks 29 and 30; the M3 milestone and the authoritative runner.
- **Why it blocks:** Task 29's own Step 4 passes (verify.py does not exist yet), but the M3 runner re-runs
  it with verify.py present → `AssertionError: 'import gate0' unexpectedly found`, and
  `scripts/run-gate3-suite.sh` exits 1. Lane A reproduced both directions.
- **Smallest likely future repair surface:** make Task 29's guard match an actual IMPORT statement
  (AST-based, or anchored to line starts) rather than a bare substring, or have Task 30 build the literal
  in a way that is not a plain source substring.

**Consequence:** M2 cannot certify (BLK-A1 and BLK-A2 are inside Tasks 1–29) and M3 cannot certify
(BLK-A3 and BLK-A4 fail the authoritative runner). **Residual count: 4 BLOCKING.**

---

## 3. VERIFIED MATERIAL findings (controller-confirmed)

| # | Finding | Controller verification |
| --- | --- | --- |
| MAT-A1 | Five Step-2 REDs name an impossible `FileNotFoundError` (T29 L4550, T32 L5156, T33 L5222, T34 L5284, T36 L5576, T38 L6162) because the same task's Step 1 writes that module. Residual of ledger MAT-15: the R-7 framing is honest, but the named exception is unreachable | CONFIRMED |
| MAT-A2 | §1's Source table omits `src/gate3/schema_subset.py` (Task 1) and `src/gate3/runmanifest.py` (Task 38) | CONFIRMED — 0 occurrences in the table |
| MAT-A3 | §1 asserts "**39 modules**" but lists 38, and 38 exist | CONFIRMED (L109) |
| MAT-A4 | Appendix C's shared-files row still says `temporal.py` is "appended by Tasks 5–7 and 9" (Task 8 also modifies it) and repeats the phantom `pts.py` (3, 9) pair, although the repair ledger claims MAT-18 closed | CONFIRMED (L7080) |
| MAT-A5 | Appendix C claims `classify_vfr` has "all 10 unpack sites"; there are 11 (all 4-target) | CONFIRMED (L7082) |
| MAT-A6 | `scripts/run-gate3-suite.sh` prints "phase B: leased serial suite" but acquires **no** lease, exports **no** `GATE3_ARTIFACT_ROOT`, and never compares elapsed time to 300. The only ceiling-measuring module (`test_suite_budget`) is excluded from it, so the M3 exit's resource evidence comes from a manual run and the authoritative runner measures nothing | CONFIRMED |
| MAT-A7 | Appendix A.13's footer claims `OK (16 tests)` while A.13 defines **17** distinct test methods, and Task 26's Step 4 separately claims 17 | CONFIRMED (L7020 vs L4088) |
| MAT-A8 | `src/gate3/temporal.py` annotates `tb: TimeBase` without importing `TimeBase` (runtime-safe only via PEP 563 `from __future__ import annotations`) | CONFIRMED as reported; benign at runtime |

### Controller note on its own validation blind spot

The repair's deterministic validation passed **0 failures** while these two blocking defects (BLK-A1,
BLK-A2) sat inside Tasks 12 and 26. The cause is a **real gap in the repair's validation method**: it
verified per-task test COUNTS from the text and executed a *selected* set of ten modules, but never
assembled and executed the **complete** module set. Counts and syntax cannot detect a producer/consumer
contradiction introduced by a repair to one task (MAT-10) against another task's existing tests.

**Standing rule for the next repair:** the deterministic validation must assemble and execute **every**
module the plan declares, and the authoritative runner must be run end to end — a plan-text scan and a
per-task count check are not sufficient evidence of executability.

---

## 4. What the lanes did confirm as healthy

Lane A independently confirmed: execution order is clean (the ONLY forward reference is Task 30 →
`gate3.container`, exactly the declared R-15 override); the M2 exit module list is exactly the 29
Tasks 1–29 modules with `test_fixturegen` present (BLK-5 genuinely closed); all 13 ```json blocks parse;
74/77 ```python blocks parse with the 3 failures all classified as labelled excerpts and **0 broken
bodies**; no `hashlib`-without-import; no placeholder text; all other per-task test counts equal their
distinct runnable test names; both immutability blobs verified
(`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, `351a03d896d1b0171b6c66b3e6713d4791e62de3`); `media/` is
gitignored and untracked.

The repair therefore closed a genuine majority of the residual set (BLK-1…BLK-7 and most of MAT-1…MAT-26
are confirmed fixed), but **not all of it**.

---

## 5. Lanes B and C

Lanes B and C were still running when this record was persisted. Their verdicts and any additional
findings will be appended verbatim by a later ledger-only commit. **The verdict does not depend on them**:
section 17 triggers on any single verified blocking finding, and four are already verified.

## 6. NOT_OBSERVED

- No execution inside the real repository: `src/gate3/`, `tests/gate3/` and `schemas/gate3/` are absent at
  the frozen SHA, and every lane is read-only. All lane-A runs used a throwaway tree assembled from the
  plan's own fenced blocks; results could differ where the plan's prose (rather than a code block) supplies
  a file.
- Effective child model/reasoning identity is not verifiable for any lane.
- `ffmpeg`/`ffprobe` are not exercised by any plan code path; Gate-0's suite was not run.

## 7. Non-claims

This record does **not** claim the repaired plan is unusable, and does **not** claim any authority-envelope
violation. It records that the plan is **not yet executable** and that the repair's own validation method
had a blind spot. Gate-3 maturity remains **`M1_CONTRACTED`**; no promotion is claimed or performed, no
implementation run ledger exists, and `G3_PLAN_EXECUTION_SHA` is **NOT BOUND**.

---

# APPENDIX — lane B (contract/evidence fidelity), appended verbatim

**Lane id:** `d6a9c96a-5114-45a7-82fc-01c4e124408e`
**Frozen SHA confirmed:** YES — HEAD `b70ce2fa…`, frozen `1e61853f…` is an ancestor, plan blob
`6391dcaea72a7cb6c6de41feb65ac3402ac31955` identical. Read-only: nothing written to the repo.
**Method:** extracted all 77 python blocks + the 12 Appendix-A JSON bodies into `/tmp/laneB/tree` and
executed the plan's own modules/tests there (Python 3.14.7). 33 of 39 modules run: 30 green; RED were
`test_mapping` (4 errors), `test_schemas` (1 failure + 1 error), `test_m3_revision` (1 error).
**LANE_VERDICT: NEEDS_CORRECTION** (4 blocking, 7 material).

## Lane B CLEAN areas (independently confirmed)

Vocabulary fidelity CLEAN (0 violations across all 12 bodies; runtime ingress rejects out-of-vocabulary
`evidence_class`/`producer_kind`; `NOT_OBSERVED` is never a class). T7 persistence CLEAN (measured-span
primary, declared rate accepted only within one tick, deviation persisted on the record via
`validation_results`). T1 tail CLEAN on the specified requirements (MISMATCH cannot bind; validated tail
representable in C2 with `TAIL_DERIVATION`; no fake frame). T9-vs-T7 CLEAN on the rule and both fixtures.
C2 binding CLEAN for domain gating. **O-6 subject binding CLEAN — lane B could NOT construct a bypass**,
including with a real verifier attestation, a different record, a wrong measured digest, and an omitted
digest (fail-closed). QC CLEAN and fail-closed. Schema/runtime agreement: A.7, A.8, A.9, A.10, A.12 CLEAN
and validated. Maturity/non-claims CLEAN. Scope/prohibitions CLEAN. Immutability CLEAN. Ceilings CLEAN.

## Lane B blocking findings

### BLK-B1 — Task 37's receipt script calls the REMOVED kwarg (M3 receipt path unreachable)

- **Severity:** BLOCKING. **Controller verification: CONFIRMED.**
- **Evidence:** plan L5967 `verifier_attestation=attestation,` in `scripts/make-gate3-receipt.py`, while
  `build_receipt` (L5829–L5839) takes `verifier_report` / `subject_ref` / `source_content_digest` and has
  **no** `verifier_attestation` parameter. Executed: `TypeError: build_receipt() got an unexpected keyword
  argument 'verifier_attestation'`. The script also omits `verifier_report=` / `subject_ref=` /
  `source_content_digest=`, so a mere rename would still trip `VERIFIER_REPORT_INVALID`. Task 38 Step 5 runs
  this script on the M3 exit path.
- **Affected:** Tasks 37 and 38; the M3 milestone.
- **Also stale:** §2's interface block (L251) still advertises `verifier_attestation=None`, and Appendix D
  (L7217) records this exact defect as "Migrated" while describing the superseded signature.
- **This is a REGRESSION INTRODUCED BY THE O-7 REPAIR:** the implementation and its tests were updated but
  the script call site and the §2 interface were not. It is the *same defect class* as the original
  blocking finding (a Task 37 call site using a removed kwarg) — the repair repeated the error it was
  fixing. Recorded plainly so the next repair checks EVERY call site of a changed signature.
- **Smallest likely future repair surface:** update the script to pass
  `verifier_report=report, subject_ref=..., source_content_digest=...`, and align §2.

### BLK-B2 / BLK-B3 / BLK-B4 — duplicates of BLK-A1, BLK-A2, BLK-A3

Lane B independently reproduced the Task 12 `producer_attempt_id` ERRORs, the Task 26 / A.13
`MappingArtifact` + list-vs-set defects, and the Task 33 post-`scratch_dir` `FileNotFoundError`. These are
the same defects as BLK-A1, BLK-A2 and BLK-A3; recorded as duplicates, not as new findings.

## Lane B material findings (controller-verified)

| # | Finding | Verification |
| --- | --- | --- |
| M1 | **§2's interface constant contradicts Task 9 and ruling O-3**: L163 says `DISCONTINUITY_GAP_MULTIPLE = 4` while L1272 (the implementation) says `3` and the Task 9 test asserts 3. With 4, the approved 6-tick gap fixture (3.79×) is NOT detected and Task 17's `DISCONTINUITY_SPANNED` test fails | **CONFIRMED** — an inconsistency introduced when the implementation was changed to 3 and the interface was not |
| M2 | `refine()` can emit a binding-eligible C2 that A.3 rejects: L2574 checks only the 5-token Gate-3-local `PRECISION_TOKENS`, while A.3 pins `precision` to `["source-pts","source-frame"]` | CONFIRMED |
| M3 | Ingress admits records missing A.1-required keys (`origin_description`, `stream_index`, `evidence_assertion_refs`, `producer_attempt_id`), contradicting L171–172 | CONFIRMED (BLK-6 residual) |
| M4 | `ResolvedInterval.to_candidate_fields()` emits `supersedes` and `occurrence_ref`, neither an A.1 property under `additionalProperties:false`, and omits every A.1 required key — contradicting its own docstring and O-9's claim | **CONFIRMED** (L1793–1794) |
| M5 | The receipt never OPENS `verifier_report_ref`/`container_measurement_ref`; it gates on truthiness only and hashes the caller's in-memory dict. Lane B manufactured `m3_would_be_claimable=True` with both refs pointing at non-existent files | CONFIRMED |
| M6 | `_tail_is_validated` is a pure shape test: a caller-fabricated `tail` dict with no container facts yields a binding-eligible tail at an arbitrary `end_ticks` | CONFIRMED |
| M7 | The authoritative runner never executes `test_suite_budget` (the only ceiling-observing module), and `make-gate3-receipt.py` hardcodes `lease_evidence={"resource_failure": None}` (L5961) instead of reading the persisted `lease-evidence.json`, so the RESOURCE_FAILURE gate is satisfied by a literal rather than by observation. The Task 38 test that asserts the runner "contains test_suite_budget" passes only because the string appears in the `grep -v` EXCLUSION | CONFIRMED (L5961) |

## Lane B NOT_OBSERVED

No implementation exists at the frozen revision, so every runtime judgement is execution of code
extracted from the plan into `/tmp`, not a repository run. `test_suite_budget` was not executed (it
recursively runs the suite under a nested lease), so whole-suite wall-clock/disk conformance and observed
concurrency at suite scale are NOT_OBSERVED. A.2/A.4/A.6 runtime→schema conformance is exercised by no
plan test; A.5/A.11 are produced as dicts but never schema-validated. `test_contract_compat` was not
executed (needs repo cwd + git); both asserted blobs were verified directly instead. Gate-0's suite cannot
be executed in this worktree. Effective child model/reasoning identity is not verifiable from this
session. The plan's Appendix D Generation-2/3 "FIXED" claims cannot be re-observed from any persisted
reviewer transcript.

---

## Updated union after lane B

**VERIFIED BLOCKING: 5** — BLK-A1, BLK-A2, BLK-A3, BLK-A4, BLK-B1.
**VERIFIED MATERIAL: 15** — MAT-A1…MAT-A8 plus M1–M7 above (M3 overlaps an A-finding; deduplicated).

`PLAN_VERDICT = G3_PLAN_NEEDS_WORK` is unchanged and now more strongly supported. Lane C was still
running when this appendix was persisted; its verdict will be appended by a later ledger-only commit.

---

# APPENDIX — lane C (residual closure, adversarial), appended verbatim

**Lane id:** `ef5a6076-b638-4152-8318-21bd95b025db`
**Frozen SHA confirmed:** YES — HEAD `b70ce2f` is one ledger-only commit later; the plan file is
byte-identical at both (`6391dcaea72a7cb6c6de41feb65ac3402ac31955`). Strictly read-only; code extracted to
`/tmp` and executed, never in the repo.
**Execution summary:** 218 tests ran in the throwaway tree. Genuine plan-caused failures: `test_mapping`
4 ERROR, `test_schemas` 1 FAIL + 1 ERROR, `test_m3_revision` 1 ERROR.
**LANE_VERDICT: NEEDS_CORRECTION.**

## Lane C confirms the repair genuinely fixed most of the residual set

**BLK dispositions:** BLK-1 FIXED (L4411 imports `RECIPES`); BLK-2 FIXED (L5113–L5114 bind `d`; no
`tmp.name` outside Appendix D history); BLK-3 FIXED — recomputed byte-exactly (writer payload =
version/flags, entry_count +4, `>IiHH` segment_duration +8, media_time +12; parser reads `elst[0] + 12`;
executed: `origin_nonzero` measures 125, `origin_state` MEASURED); BLK-4 FIXED (keyword-only call);
BLK-5 FIXED (M2 list names 29 modules including `test_fixturegen`); BLK-6 FIXED per O-1 (executed
`test_ingress` 15/15); BLK-7 FIXED per O-2 (executed `test_placement` 8/8).

**MAT dispositions:** FIXED — 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 16, 20, 21, 22, 23, 24, 25, and 13 per
owner ruling O-3. **NOT_FIXED / partial:** 15, 17, 18, 19, 26 (details below).

**O-rulings:** O-1, O-2, O-4, O-5, O-6, O-8, O-10 APPLIED_EXACTLY. **O-3** applied in Task 9 (L1272 = 3)
but §2 L163 says 4. **O-7 DEVIATES.** **O-9 DEVIATES.**

## Lane C blocking findings

| # | Finding | Controller verification |
| --- | --- | --- |
| **NB-1** | Task 37 Step 5 / Task 38 Step 5 cannot run: `scripts/make-gate3-receipt.py` L5967 passes `verifier_attestation=attestation` → `TypeError`; no `verifier_report`/`subject_ref`/`source_content_digest` passed either; §2 L245–258 still declares `verifier_attestation=None` | CONFIRMED (same as BLK-B1) |
| **NB-2** | Task 12's four own tests ERROR: L1515/L1525/L1536/L1546 omit `producer_attempt_id`; L1600 now raises. Claimed `OK (4 tests)` unreachable. M2 task | CONFIRMED (same as BLK-A1) |
| **NB-3** | **Appendix A.13 L6918 `self.assertEqual(doc["required"], set(EXPECTED_REQUIRED["qc_report"]))` compares a JSON list to a set → always FAIL.** Lane C notes this is **pre-existing and never previously reported** by any certification. A.13 is the normative Task 26 module → M2 cannot certify. (L6866 shows the correct `set(doc["required"])` pattern) | **CONFIRMED — NEW, not previously reported** |
| **NB-4** | A.13's repair-added L6992 `MappingArtifact(...)` omits the required positional `artifact_type`, `params`, `validated_sample`, `residual` → `TypeError`. **This is the test the repair itself added for MAT-23/§12F** | CONFIRMED |
| **NB-5** | §2 L163 `DISCONTINUITY_GAP_MULTIPLE = 4` (added by this repair) contradicts Task 9 L1272 `= 3` and L1233's assertion; the plan's own calibration only holds at 3 (6-tick gap = 3.79×; multiple 4 would miss it) | CONFIRMED |
| **NB-6** | Task 33 L5203 parses generated files outside the `scratch_dir` `with` (L5197–L5199) → `FileNotFoundError` under the task's own Step 4 command; passes only inside Task 38's routed root | CONFIRMED (same as BLK-A3) |

## Lane C regressions introduced by this repair

- **Two malformed markdown fences in Task 15: L2122 and L2287 are ``` ```- [ ] **Step N…** ``` — the
  closing fence is glued to prose.** `grep -c '^```[^a-z ]'` = **2 in the repaired plan, 0 in the
  pre-repair plan.** Under CommonMark these fences never close, breaking the plan's code-block structure.
  **CONFIRMED — a structural regression introduced by the repair's own splices.**
- §5 item 3's `PtsTable` consumer list was "corrected" to include Task 8, which has no `PtsTable`.

## Lane C false-FIXED claims in this repair's ledger

- MAT-5 "FIXED": only the A.10-shape half is; the fabrication half is open (bypass below).
- MAT-15, MAT-18, MAT-19 "FIXED": the frozen text does not support any of the three.
- MAT-17, MAT-26 "FIXED": partial only.
- The repair ledger's §6 checks D/G/I ("0 failures", "every claimed count equals its distinct names",
  "17/17 probes incl. receipt-from-report") are contradicted: A.13 counts 17 vs claimed 16, the receipt
  script raises `TypeError`, and the glued fences were missed.
- Appendix D L7217 ("Task 37 still passed the removed `verifier_attestation=` kwarg … Migrated to
  `verifier_report_ref` …") is false at this blob, and L7156/L7261 describe `build_receipt` as taking the
  superseded `verifier_attestation` record.

## Lane C self-contradictions and stale references

§2 L163 (4) vs Task 9 L1272/L1233 (3); §2 L251 vs Task 37 L5834; Task 26 L4088 ("17") vs A.13 L7020
("16"); §1 L109 ("39 modules") vs its 38-item list; Task 13's `to_candidate_fields` docstring vs the keys
A.1 rejects; six Step-2 `FileNotFoundError` lines vs the R-7 prose beneath them; Appendix C L7080
("Task 9 modifies `pts.py`") vs Task 9's `Files:` line. Stale: §2's `build_receipt` block and new L163;
Appendix D L7156/L7217/L7261; Appendix C L7080/L7081/L7084; §5 item 3's Task 8; §1's source table missing
`schema_subset.py` and `runmanifest.py`.

## Lane C bypass attempt (adversarial, executed)

Minted a full-shape **forged** verifier attestation without ever running the verifier, using the plan's own
extracted `evidence.py`, with `named_input_digest` = sha256 of attacker-chosen bytes and
`subject_assertion_refs` = the target refinement id: `is_verifier_produced=True`,
`attestation_covers=True`, `may_consume_for_pass=True`. Second bypass: Task 37's own positive test passes
with a hand-written `REPORT`/`ATTESTATION` literal (10/10 green), so `m3_would_be_claimable` remains
reachable from literals. **The gate is structural only.** (Lane B reached the same conclusion from the
receipt side; lane B's O-6 subject-binding check passed because it did not attempt to forge the
attestation itself.)

## Lane C material findings (new)

- `docs/gate3/run-manifest.json` is declared as created (§1 L123, Task 38 L6014) but `build_run_manifest(...,
  out_dir=str(artifact_root))` L6108 writes only inside a `tempfile.TemporaryDirectory()` that is deleted —
  **no path writes the declared artifact** (same for `docs/gate3/evidence/`).
- Task 15's glued fences L2122/L2287 break the code-block structure.
- `ResolvedInterval.to_candidate_fields()` (L1793–L1794) emits two keys A.1 rejects.
- §6.2 M11 lists only two production deliverables; O-10's `runmanifest.py` is a third, unlisted.
- §2's `PtsTable` contract omits `covering_tick`/`ordinal_of` (defined in Task 3).

## Lane C NOT_OBSERVED

Effective child model/reasoning identity (no surface). The repair's private validation scripts are not in
the repository, so its "17/17 probes" cannot be re-observed — only contradicted by the above. Runtime
behaviour of Task 38's `run-gate3-suite.sh` as a whole was not executed (requires the full tree); only its
per-module content was read and parsed.

---

# FINAL UNION — all three lanes

**Lane verdicts:** A `294d4711` NEEDS_CORRECTION; B `d6a9c96a` NEEDS_CORRECTION; C `ef5a6076`
NEEDS_CORRECTION. **Unanimous.**

**VERIFIED BLOCKING: 6** — BLK-A1/B2 (Task 12 tests vs the MAT-10 enforcement), BLK-A2/B3 (Task 26/A.13:
list-vs-set, `MappingArtifact` args, tuple-vs-array), BLK-A3/B4 (Task 33 post-`scratch_dir` parse),
BLK-A4 (Task 29 guard vs Task 30's `verify.py`), **BLK-B1 (Task 37 script passes the removed kwarg — a
regression the O-7 repair introduced)**, **NB-3 (A.13's list-vs-set assertion — pre-existing, never
previously reported by any certification)**.

**VERIFIED MATERIAL: 20+**, including the §2 constant contradiction (4 vs 3), the receipt never opening
the refs it gates on, the fabricated-tail-dict gap, the declared-but-never-written run manifest, Task 15's
two glued markdown fences, and the incomplete Appendix C corrections.

**FALSE-FIXED claims in this repair's own ledger:** MAT-5, MAT-15, MAT-17 (partial), MAT-18, MAT-19,
MAT-26 (partial), plus §6's validation claims D/G/I.

**PLAN_VERDICT = `G3_PLAN_NEEDS_WORK`.** Per the owner's section 17, this task performed no further repair,
launched no further certification wave, did not bind `G3_PLAN_EXECUTION_SHA`, and did not start
implementation.

## Honest summary of net progress

The repair **genuinely closed** BLK-1…BLK-7 and at least 16 of the MAT items, and three lanes independently
confirmed the vocabulary, T7-persistence, A.7/A.8/A.9/A.10/A.12, maturity, scope, immutability and ceiling
surfaces as CLEAN. But it **introduced at least five new blocking regressions of exactly the
"declared-green test cannot pass" class this certification exists to catch**, two of its own Appendix C/D
"FIXED" records are not supported by the frozen text, and Task 37's real receipt path is dead. The plan is
**not certifiable** at blob `6391dcaea72a7cb6c6de41feb65ac3402ac31955`.

**The recurring root cause across both failed generations is the same:** the repair validated the plan as
TEXT (counts, syntax, a selected module subset) instead of as a SYSTEM (every module assembled and
executed, the authoritative runner run end to end, and every call site of every changed signature
re-checked). Lane C's finding that two markdown fences were broken by the repair's own splices — invisible
to a text scan — is the same failure mode as BLK-B1.
