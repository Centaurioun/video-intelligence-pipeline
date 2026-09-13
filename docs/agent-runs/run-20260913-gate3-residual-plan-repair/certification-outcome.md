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
