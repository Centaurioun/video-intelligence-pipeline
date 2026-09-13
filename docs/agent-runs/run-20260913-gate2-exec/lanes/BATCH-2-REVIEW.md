# BATCH-2-REVIEW — Gate-2 Execution Batch 2 (Tasks 5–8)

**Status:** COMPLETE — read-only independent review
**Final verdict:** `BATCH_BLOCKED` (3 numbered blockers, all in Task 6)
**All bytes below are read from committed objects via `git show <sha>:<path>` inside the pinned range.**

---

## 0. MANDATORY LANE PREFLIGHT TUPLE (command-verified)

| Field | Value | Verification command |
| --- | --- | --- |
| `repository_root` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd` |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `git rev-parse --show-toplevel` |
| `branch` | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` |
| `base_sha` | `a3978de49cf73170717c08fb57579bd4e80b7048` | `git rev-parse a3978de4…` → resolved |
| `head_sha` (**observed worktree HEAD**) | `4414466d34c5256cf084308e5ba41ca0f745b9ee` | `git rev-parse HEAD` |
| `head_sha` (**pinned review candidate**) | `d4d34defe0087dbf4017d30c3386f79aa9a2988a` | `git rev-parse d4d34def…` → resolved; `git merge-base --is-ancestor d4d34def HEAD` → **ancestor (0)** |
| `write_mode` | `REVIEW_ONLY` | one lane memo written; no repo file modified, no commit |
| `allowed_write_paths` | `docs/agent-runs/run-20260913-gate2-exec/lanes/BATCH-2-REVIEW.md` | this file only |

**HEAD-drift note (evidence, not a blocker):** the worktree HEAD is **8 commits ahead** of the pinned candidate
(`git log --oneline d4d34def..HEAD` → `07ff21e` Task 9 … `1e965c2` Task 16). Every observation in this memo is
pinned to `d4d34def` and was obtained with `git show d4d34def:<path>` / `git archive d4d34def`, never from the
working tree. The candidate is a true ancestor of the observed HEAD, so the pinned range is a real historical slice.

Authority blobs re-verified by content address, not by name:

```
$ git rev-parse a4a8e3300a20412397b378b79cbdc613a3cce76b  -> a4a8e3300a20412397b378b79cbdc613a3cce76b  (200685 bytes)
$ git rev-parse 0fee9ae94c1640e665edd98ac11305838fd099ec  -> 0fee9ae94c1640e665edd98ac11305838fd099ec  ( 97252 bytes)
$ git rev-parse d4d34def:docs/superpowers/plans/2026-09-13-gate2-m2-m3-synthetic-reliability-scaffolding.md -> a4a8e330…  ✓
$ git rev-parse d4d34def:docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md -> 0fee9ae9…  ✓
```

Both authority documents are **unchanged** in the range (see item 1).

---

## 1. Diff shape — **PASS**

```
$ git diff --name-status a3978de4 d4d34def
A  src/gate2/branch_closure.py
A  src/gate2/faults.py
A  src/gate2/model.py
A  src/gate2/workload.py
A  tests/gate2/integration/test_fault_coverage.py
A  tests/gate2/unit/test_faults.py
A  tests/gate2/unit/test_model.py
A  tests/gate2/unit/test_workload.py
```

`8 files changed, 916 insertions(+)` — **additions only, zero deletions, zero modifications.**

Boundary confirmations (all empty output = clean):

```
$ git diff --name-only a3978de4 d4d34def | grep -vE '^(src|tests)/gate2/'
   (empty) — every changed path is under src/gate2/ or tests/gate2/
$ git diff --name-only a3978de4 d4d34def -- src/gate0
   (empty) — no Gate-0 path changed
$ git diff --name-only a3978de4 d4d34def -- docs/architecture
   (empty) — no architecture file changed
$ git diff --name-only a3978de4 d4d34def -- docs/superpowers docs/gates config schemas requirements
   (empty) — authority docs, Gate-2 config/schema/lock untouched
```

Per-commit scope is exactly one implementation file + one test file each:

```
350b02e Task 5 -> A src/gate2/workload.py, A tests/gate2/unit/test_workload.py
1bf5e5e Task 6 -> A src/gate2/model.py,    A tests/gate2/unit/test_model.py
88cc567 Task 7 -> A src/gate2/faults.py,   A tests/gate2/unit/test_faults.py
d4d34de Task 8 -> A src/gate2/branch_closure.py, A tests/gate2/integration/test_fault_coverage.py
```

No other Gate's file changed. Paths are within the plan's declared `Files:` lists (plan §Task 5 line 1118–1119,
§Task 6 1339–1341, §Task 7 1731–1733, §Task 8 2062–2064). **PASS.**

---

## 2. Determinism — **PASS**

`gate2.workload.generate` is a pure function of the declared seed. All four implementation files are
**byte-identical to the delivered plan's Step-3 code blocks** (verified programmatically against `/tmp/PLAN.md`),
so no undocumented implementation drift exists.

| Check | Command / observation | Result |
| --- | --- | --- |
| same spec → same fixture digest | `generate(spec()).fixture_digest == generate(spec()).fixture_digest` | `True` (`d609a50c190274e9…`) |
| different seed → different digest | `generate(spec(seed=7))` vs `generate(spec(seed=8))` | `True` (`d609a50c…` vs `da7f6609…`) |
| `to_dict` stable across calls | `generate(spec()).to_dict() == generate(spec()).to_dict()` | `True` |
| `uses_wall_clock` | `SyntheticFixture.uses_wall_clock: bool = False` (model.py/workload.py L80) | `False` |
| no wall-clock in fixture bytes | `to_dict()` leaf keys are exactly `spec{7 DIMENSIONS}`, `scaling_law`, `uses_wall_clock`, `jobs[].job_index`, `jobs[].stages[].{stage_index,cost_units,artifact_digest}` | no clock, no PID, no temp path |
| cross-process, hash-seed independent | `PYTHONHASHSEED∈{0,1,42,12345}` on the same interpreter call | byte-identical fixture digest, idempotency key, `attempt_id`, projection digest and payload digest on all four runs |

`digest_json` delegates to `gate0.identity.digest_bytes(canonical_bytes(value))` (`src/gate0/identity.py` L27–28),
and `opaque_id` hashes `canonical_bytes(seed)` (L43–48) — both pure, no UUID/clock/`os.environ`.

> **Note on the prompt's premise:** `DIMENSIONS` (`workload.py` L15–23) deliberately excludes `seed`. The seed
> therefore reaches the digest only *through* the generated artifact bytes. This is sound, and the mutation test
> confirms the coupling is real: replacing `stage.artifact_digest` with a constant (`M15`) makes the same/different-seed
> assertions fail. **PASS.**

---

## 3. Concurrency ceiling — **PASS_WITH_COMMENT**

`workload.py` L25, L43–52:

```python
MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT = 1
...
if self.concurrency > MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT:
    raise WorkloadError(
        "concurrency above the resource-policy ceiling requires a new accepted measurement"
    )
```

`generate` calls `spec.validate()` as its first statement (L109), and the only fixture-producing entry point is
`generate`. No code path in the range can **generate or measure** a concurrency greater than 1. The test
`test_concurrency_above_the_resource_ceiling_is_rejected` is load-bearing (mutant `M4`, which deletes the ceiling
check, is caught by it). **The core requirement PASSES.**

**Comment C-1 (implementation-level, non-blocking).** Two construction gaps remain:

```
$ WorkloadSpec(jobs=1, stages=1, artifact_bytes=8, cost_units=1, fault_position=0, seed=1, concurrency=5)
  -> SUCCEEDED; .to_dict()["concurrency"] == 5        # frozen dataclass has no __post_init__
$ WorkloadSpec(..., concurrency=0).validate()          -> no error
$ WorkloadSpec(..., concurrency=-3).validate()         -> no error
```

`validate()` checks only `> ceiling`; it never enforces `concurrency >= 1`, and direct construction bypasses
validation entirely. No *measurement* is possible above 1 today, so this is not a blocker, but the invariant
"no object can represent concurrency > 1" is not structurally enforced. **Minimal correction:** add
`__post_init__` that calls `self.validate()`, and add `if self.concurrency < 1: raise WorkloadError(...)`.

---

## 4. Identity semantics (AR-5A) — **PASS** (code correct; test guard missing — see Blocker 3)

`model.py` L29–42 — the key derives from **exactly the five declared parts**:

```python
joined = b"".join(
    len(part.encode("utf-8")).to_bytes(8, "big") + part.encode("utf-8")
    for part in (self.run_id, self.stage, self.input_digest,
                 self.config_digest, self.tool_environment_digest)
)
return digest_bytes(joined)
```

Verified by direct computation:

| Assertion | Result |
| --- | --- |
| `idempotency_key` **equal** when only `target_set_digest` differs (`"d"*64` vs `"e"*64`) | `True` — exclusion confirmed |
| key `== digest_bytes(<5-part length-prefixed join>)` | `True` |
| key `== digest_bytes(<6-part join including target set>)` | `False` — exclusion confirmed |

**Documented reason cites `AR-5A`** (L33–35): *"the approved decision AR-5A leaves the idempotency-key formula
unchanged and compares the target set separately in retry eligibility."* This matches design §21.2
`AR-5A = IDEMPOTENCY_KEY_FORMULA_NOT_CHANGED`.

`Attempt.to_dict` (L85–98) retains all three DEP-3 fields, explicitly contrasting the parked Gate-0 defect:

```python
"""Gate-2 serialization retains every field (contrast the parked Gate-0 DEP-3)."""
...
"error_class": self.error_class,
"sealed": self.sealed,
"target_set_digest": self.job.target_set_digest,
```

Verified: `to_dict()["target_set_digest"] == "d"*64`, `["error_class"] == "TRANSIENT_IO"`, `["sealed"] is True`.

**Retry predicate requires an unchanged target set** (L73–83): `and self.job.target_set_digest == previous.job.target_set_digest`.
This is load-bearing — mutating the line away (`M9`) is caught by `test_retry_where_the_target_set_changed_is_illegal`.
Also correct: one un-chained retry (`previous.retry_of is None`), both sides `TRANSIENT_IO`, `previous.sealed`.
**PASS** — but see Blocker 3: **no test asserts the key's exclusion**, so `AR-5A` is unprotected against regression.

---

## 5. Parked markers — **PASS**

All `DEP-2` / `DEP-4` / `DEP-10` occurrences in the range:

```
src/gate2/model.py:69    collected + ("UPSTREAM_PARKED_DEP-2",)
src/gate2/model.py:175   "markers": ["UPSTREAM_PARKED_DEP-4"],
src/gate2/model.py:205   as DEP-10 and is not repaired here.            # detect_referential_divergence docstring
src/gate2/faults.py:159  markers=("UPSTREAM_PARKED_DEP-10",)
tests/gate2/unit/test_model.py:72   assertIn("UPSTREAM_PARKED_DEP-2", …)
tests/gate2/unit/test_model.py:124  assertIn("UPSTREAM_PARKED_DEP-4", …)
tests/gate2/unit/test_faults.py:96  assertIn("UPSTREAM_PARKED_DEP-10", result.markers)
```

Every occurrence is either an `UPSTREAM_PARKED_*` marker or, for `DEP-10`, a **synthetic predicate**
(`detect_referential_divergence`) whose docstring states it *"is parked as DEP-10 and is not repaired here."*
Nothing is presented as repairing Gate-0. Cross-checked against the approved design's dependency table:
`DEP-2`/`DEP-4`/`DEP-10` all exist and carry `PARKED_*` dispositions (design §15 lines 797, 799, 805 and §21.2
lines 1035, 1037, 1043). `DEP-3` appears once, only as a **contrast** ("the parked Gate-0 DEP-3"), never as repaired.
**PASS.**

---

## 6. Recovery predicates — **BLOCKER** (see Blocker 1 and Blocker 2)

Design §7 (lines 371–376) defines the six approved predicates. `model.py` L183–197 implements them.
Mechanically it works for R-3 and R-4; the set as a whole does **not** implement the approved predicates.

### 6a. R-5 is a literal tautology — always `True`, can never fail

`model.py` L195:

```python
r5 = rebuild_projection(ledger)["projection_digest"] == rebuild_projection(ledger)["projection_digest"]
```

The same expression is compared to itself. Falsification attempt — 144 ledger variants swept over
`planned ∈ {0,1,2,3}` × `stage_status ∈ {SUCCEEDED,FAILED,PARTIAL,CANCELLED,BLOCKED,PLANNED}` ×
`error_class ∈ {None,TRANSIENT_IO,POLICY_DENIED}` × `sealed ∈ {True,False}`:

```
R-5 ever False across 144 ledgers: False        # None — no input can make it fail
```

Design R-5 is *"A fresh read-only replay returns `EQUAL`, and the ordering decision vector is byte-identical
across independent processes for unchanged bytes."* The implementation neither records a prior projection digest
nor replays from persisted records; it compares a freshly computed value with itself. **R-5 is unmeasured while
being reported as holding.** The clean-ledger test passes precisely because of this tautology.

### 6b. R-2 and R-6 do not implement the design's R-2/R-6

| Predicate | Design §7 definition | Implementation (`model.py`) | Assessment |
| --- | --- | --- | --- |
| R-1 | exactly one terminal transition per `(run_id, attempt_id, stage)` | `r1 = len(pairs) == len(set(pairs))` (L187) | faithful |
| R-2 | every `SUCCEEDED` attempt's **referenced artifacts exist and re-hash to their recorded digests**, or are exactly rebuildable | `r2 = all(a.sealed for a in terminal)` (L188) | **wrong property** — tests attempt-record sealing, never artifact existence or re-hashing. `JobLedger` holds no artifact-digest registry at all. |
| R-3 | fault present as an **output row**, never absent | `r3 = all(a.error_class is not None for a in faults)` (L193) | faithful proxy; boundary behaviour verified |
| R-4 | `planned == succeeded + failed + omitted + quarantined` | `ledger.conservation_holds()` (L194) | conservation faithful; status vocabulary differs (`PARTIAL/CANCELLED/BLOCKED` instead of `quarantined`) |
| R-5 | fresh read-only replay `EQUAL`; decision vector byte-identical across processes | `x == x` (L195) | **tautology** |
| R-6 | every retention/rollback transition legal under the closed transition map | `r6 = not ledger.inconsistent_artifacts()` (L196) | **wrong property** — a caller-*declared* `inconsistent` set, not transition legality. The real closed map lives in `faults._LEGAL_RETENTION`, disconnected from `recovery_predicates`. |

**Aggravating fact:** under the model's only public constructor, `Attempt.for_job` (L59–71), `sealed` is never
set and always takes the default `True`. Therefore R-2 is **constant-`True` for every ledger the model can actually
build** — it only becomes falsifiable by hand-constructing `Attempt(..., sealed=False)`.

### 6c. Boundary behaviour that does work (verified)

```
clean ledger (planned=1, SUCCEEDED)              -> {'R-1': True, 'R-2': True, 'R-3': True, 'R-4': True, 'R-5': True, 'R-6': True}
conservation break (planned=3, one SUCCEEDED)    -> R-4 False      ✓
fault row lacking its error record (FAILED, None)-> R-3 False      ✓
fault row carrying its error record (TRANSIENT_IO)-> R-3 True      ✓
duplicate (run_id, attempt_id, stage)            -> R-1 False      ✓   (falsifiable in principle, untested)
declared inconsistent artifact                   -> R-6 False      ✓   (falsifiable in principle, untested)
```

The four predicates can each be replaced with the constant `True` and **the entire 92-test suite stays green**
(mutants `M10` R-2, `M11` R-1, `M12` R-6; R-5 is already constant). Four of six approved predicates are therefore
unfalsified by the committed tests, and two of those four are additionally mis-mapped.

**No other predicate in the set is tautological.** **BLOCKER.**

---

## 7. Fault registers — **PASS_WITH_COMMENT**

Register facts, verified programmatically:

```
HARNESSED         = a e f h i j k m   (8)
NOT_YET_HARNESSED = b c               (2)
UNREACHABLE_TODAY = d g l             (3)
pairwise disjoint : True True True
union == all 13   : True   (13)
_BUILDERS == HARNESSED exactly : True
```

`inject` refuses every non-harnessed class instead of returning a pass:

```
b: InjectionError OK   c: InjectionError OK   d: InjectionError OK   g: InjectionError OK   l: InjectionError OK
```

All 8 harnessed classes are injectable with their representative payload, deterministic and repeatable
(identical `to_dict()` across calls, and across separate processes — see item 2). The module-level guard is present
and true:

```python
# faults.py L173
assert set(_BUILDERS) == set(HARNESSED), "builder registry must match HARNESSED exactly"
```

**Comment C-2 (non-blocking, but a falsified sub-claim).** The review premise *"no harnessed class can report
`false_success`"* is **false as literally stated**. `H_INTERRUPTED_RECOVERY` is in `HARNESSED`, and
`faults.py` L127–130 returns `false_success = not visible`, so:

```
inject(H, {"recovery_swallowed": True}) -> disposition=ACCEPTED detected=False mutated=True false_success=True
```

The committed test `tests/gate2/unit/test_faults.py::test_a_swallowed_recovery_failure_is_a_false_success` **asserts
exactly this**. The integration guard `test_no_harnessed_class_reports_false_success` passes only because
`REPRESENTATIVE_PAYLOADS[H] = {"recovery_swallowed": False}` — one payload per class. The honest reading is that H
*reports* the false success (`detected == false_success`), so nothing is silently counted as a pass; but the guard's
name and the review claim overstate coverage. **Recommended:** rename the guard to
`test_representative_payloads_report_no_false_success` and add an explicit assertion that any `false_success=True`
result also has `detected=True` (i.e. is never silent).

**Comment C-3 (non-blocking).** Class **A**'s injector is payload-independent — `_a` (L110–112) ignores its payload
and returns a constant `BLOCKED_PREREQUISITE/detected=True/mutated=False`. It cannot distinguish a faulted manifest
from a healthy one, so A is "harnessed" without being discriminating. Design §4 requires the observable
*"Exit `20`, `status=BLOCKED_PREREQUISITE`, reasoned; manifest bytes unchanged"* **and** the silent-corruption
signature *"any appended transition for a stage that never ran"*; the second limb is unimplemented.

**Comment C-4 (non-blocking robustness).** Because `FaultClass(str, Enum)` hashes as its string value,
`inject("a", {})` succeeds and returns an `InjectionResult` whose `fault_class` is the bare `str` (`"a"`), so
`result.to_dict()` then raises `AttributeError`. `inject("b", {})` raises `AttributeError: 'str' object has no
attribute 'value'` from the error f-string rather than `InjectionError`; `inject("zzz", {})` raises `KeyError`.
Callers are typed but the guard is not total. **Minimal correction:** coerce with
`fault_class = FaultClass(fault_class)` at the top of `inject`.

---

## 8. No wall-clock / no nondeterminism — **PASS**

Token scan over the two mandated modules (regex `sleep|alarm|\btime\b|thread|Thread|signal|datetime|\bdate\b|random|uuid|os\.environ|getpid|tempfile|mkdtemp|monotonic|perf_counter`):

```
src/gate2/faults.py        -> only L4 docstring prose: "threads, no signals, no wall-clock reads."
src/gate2/branch_closure.py-> (no matches)
```

The same scan over `workload.py`/`model.py` finds only docstring prose ("never sleep … not wall-clock time").
Imports across all four new modules are stdlib-only (`hashlib`, `random`, `dataclasses`, `enum`, `typing`) plus
`gate0.identity` and `gate2.faults` — no `subprocess`, `socket`, `threading`, `signal`, `datetime`, `uuid`, or `os`.

Injection results depend only on the payload: every builder is a closed function of `payload` plus the module
constant `_LEGAL_RETENTION`; the only other payload-derived field is `payload_digest = digest_json(dict(payload))`.
Confirmed repeatable in-process and byte-identical across processes with varying `PYTHONHASHSEED`. **PASS.**

---

## 9. Substance over shape — test falsification

**Test inventory correction.** The range contains **54** tests, not 45:

| File | Tests |
| --- | --- |
| `tests/gate2/unit/test_workload.py` | 9 |
| `tests/gate2/unit/test_model.py` | 20 |
| `tests/gate2/unit/test_faults.py` | 19 |
| `tests/gate2/integration/test_fault_coverage.py` | 6 |
| **range total** | **54** |

Full `tests/gate2` suite at the candidate: `Ran 92 tests … OK` (matches plan §Task 8 Step 5, which predicts 92).

### Mutation matrix (implementation mutated in a `/tmp` scratch copy; full suite re-run each time)

| # | Mutation (implementation wrong in a specific way) | Caught by | Verdict |
| --- | --- | --- | --- |
| M1 | `idempotency_key` **includes** `target_set_digest` (violates `AR-5A`) | — **92/92 still pass** | **survives — AR-5A untested** |
| M2 | `generate()` ignores the declared seed (`Random(0)`) | `test_different_seed_changes_the_digest` | caught |
| M3 | `fixture_digest` covers only the spec, dropping job/artifact content | `test_different_seed_changes_the_digest` | caught |
| M4 | `validate()` no longer enforces the concurrency ceiling | `test_concurrency_above_the_resource_ceiling_is_rejected` | caught |
| M5 | `_i` (corrupt-at-rest) always reports `detected=True` | — **92/92 still pass** | **survives — no negative case** |
| M6 | `_k` (identity drift) always reports `detected=True` | — **92/92 still pass** | **survives — no no-drift case** |
| M7 | `_e` (repeated key) always reports the repeat branch | — **92/92 still pass** | **survives — no first-submission case** |
| M8 | `conservation_holds()` always `True` | `test_unaccounted_residual_…`, `test_r4_fails_…` | caught (2) |
| M9 | `is_legal_retry_of` drops the unchanged-target-set requirement | `test_retry_where_the_target_set_changed_is_illegal` | caught |
| M10 | **R-2 replaced by constant `True`** | — **92/92 still pass** | **survives — R-2 unfalsified** |
| M11 | **R-1 replaced by constant `True`** | — **92/92 still pass** | **survives — R-1 unfalsified** |
| M12 | **R-6 replaced by constant `True`** | — **92/92 still pass** | **survives — R-6 unfalsified** |
| M13 | module-level registry `assert` deleted | — (behaviour-neutral) | survives; guard is untested and vanishes under `python -O` |
| M14 | `to_dict` omits the `jobs` key entirely | `test_different_seed_changes_the_digest` | caught |
| M15 | per-stage `artifact_digest` replaced by a constant | `test_different_seed_changes_the_digest` | caught |
| M16 | `uses_wall_clock` default flipped to `True` | `test_cost_is_synthetic_and_never_wall_clock` | caught |
| M17 | per-stage `cost_units` no longer scaled by `stage_index` | — **92/92 still pass** | **survives — scaling untested** |

**Nine mutants survive**, four of them (M1, M10, M11, M12) against requirements this review is specifically
asked to certify. Note that **every** workload-determinism mutant that is caught (M2, M3, M14, M15) is caught by
**one single test**, `test_different_seed_changes_the_digest` — the workload suite has a single load-bearing oracle
for digest content.

### Weak tests, with reasons

| Test | Why it is weak |
| --- | --- |
| `test_to_dict_is_stable` (`test_workload.py:52`) | Asserts `f(generate(spec())) == g(generate(spec()))` — two calls of a pure function. Passes for any deterministic `to_dict`, including one returning `{}`. No content assertion. |
| `test_cost_is_synthetic_and_never_wall_clock` | The `uses_wall_clock` half asserts a hard-coded dataclass default that nothing ever sets; only the `cost_units == 7` half has substance. |
| `test_different_seed_changes_the_digest` | The sole oracle for digest content; no test pins an exact digest, and it does not independently verify the digest depends on artifact bytes (this is only incidentally true via the seed coupling). |
| `test_error_class_and_sealed_survive_serialization` (`test_model.py:36`) | Uses `assertIn("sealed", row)` — presence of the key, not its value. A `to_dict` emitting `"sealed": None` passes. |
| `test_duplicate_work_is_detected` (`test_model.py:76`) | Both "duplicate" attempts come from `Attempt.for_job(job(), …)`, which is deterministic, so both carry the **same** `attempt_id`. The fixture is two identical records, not two distinct attempts of one logical job — it does not exercise the intended scenario. |
| `test_projection_rebuild_is_deterministic` (`test_model.py:113`) | `assertEqual(rebuild_projection(l), rebuild_projection(l))` — again a self-comparison of a pure function; only detects embedded nondeterminism. |
| `test_all_six_recovery_predicates_hold_for_a_clean_ledger` (`test_model.py:126`) | `assertTrue(all(predicates.values()))` on a clean ledger is satisfied by the R-5 tautology and by constant-`True` R-1/R-2/R-6. It cannot detect that four of six predicates are unfalsifiable, and it is the only test that touches R-2, R-5 and R-6 at all. |
| `test_structurally_unreachable_classes_are_recorded` / `test_live_injection_classes_are_not_structurally_excluded` (`test_faults.py:30,35`) | Restate the contents of the module constants rather than test a derived property; they cannot fail while `UNREACHABLE_TODAY`/`NOT_YET_HARNESSED` contain those literals. |
| `test_no_harnessed_class_reports_false_success` (`test_fault_coverage.py:34`) | Name claims a universal property; it only samples one representative payload per class, and is contradicted by `test_a_swallowed_recovery_failure_is_a_false_success` for class H. |
| `test_injection_is_repeatable` (`test_faults.py:113`) | Two calls of a pure function for one class only; the integration test covers the other seven. Redundant rather than load-bearing. |
| `test_rebuild_does_not_mutate_retained_records` (`test_model.py:117`) | `rebuild_projection` structurally cannot mutate the ledger; the assertion cannot fail for a plausible implementation. |
| `test_corrupt_at_rest_is_detected` / `test_identity_drift_is_detected` / `test_repeated_idempotency_key_reports_no_mutation` | Only the fault-present direction is asserted; no clean/negative case exists, which is why M5/M6/M7 survive. |

**No test in the range is wholly tautological in the strict sense** except the R-5 predicate they cover, and
`test_all_six_recovery_predicates_hold_for_a_clean_ledger` is tautological *for R-5*. The material problem is not
that tests are vacuous but that **the negative direction is missing** for exactly the requirements under review.

---

## 10. Prohibitions and maturity — **PASS**

Scan of all eight range files (regex over `requests|urllib|httpx|socket|http(s)://|subprocess|pip install|Popen|openai|anthropic|gemini|deepseek|twelvelabs|provider|model_weight|torch|ffmpeg|media|\.mp4|\.wav|adopt|mechanism`):

```
src/gate2/workload.py:3        "They never read media, never call a"
tests/gate2/unit/test_workload.py:1  "Deterministic synthetic workloads; no media, no Gate-0 stage bodies."
   (no other match anywhere in the range)
```

Imports are stdlib + `gate0.identity` + `gate2.faults` only. **No network, no installs, no provider or model work,
no media, no mechanism adoption** in the range.

Maturity-claim scan (regex `SCAFFOLDED|SYNTHETIC_READY|OUTCOME_GATED|READY|CONTRACTED|maturity|MEASURED`):
**no matches in any of the eight files.** The only `M2`/`M3`-shaped token in the range is
`branch_closure.py:4` — *"This is criterion M2-8's machine-readable artifact"* — which is a **plan criterion
identifier**, not a maturity claim: plan §Task 8 heading is `Task 8: Fault coverage, repeatability and the
branch-closure register (M2-3, M2-8)` and plan line 4005–4010 maps criterion ids to
`"M2-3": "fault_protocol_repeatable"`, `"M2-8": "branch_closure_recorded"`. The maturity levels proper
(`M1_CONTRACTED`, `M2_SCAFFOLDED`, `M3_SYNTHETIC_READY`, `M4_OUTCOME_GATED_READY`) are **not claimed** in this range.
**PASS.**

---

## Per-item verdicts

| # | Item | Verdict |
| --- | --- | --- |
| 1 | Diff shape / authorized paths | **PASS** |
| 2 | Determinism (`generate`, `to_dict`, no wall-clock/PID/temp) | **PASS** |
| 3 | Concurrency ceiling | **PASS** (comment C-1) |
| 4 | Identity semantics `AR-5A` | **PASS** (code) — test guard missing (Blocker 3) |
| 5 | Parked markers `DEP-2`/`DEP-4`/`DEP-10` | **PASS** |
| 6 | Recovery predicates `R-1`–`R-6` | **BLOCKER** (Blockers 1 and 2) |
| 7 | Fault registers, inject refusal, registry assertion | **PASS** (comments C-2, C-3, C-4) |
| 8 | No wall-clock / nondeterminism in `faults` + `branch_closure` | **PASS** |
| 9 | Test substance / falsifiability | **BLOCKER** (Blocker 3) |
| 10 | Prohibitions and maturity | **PASS** |

Task-level verdicts: **Task 5 PASS · Task 6 BLOCKER · Task 7 PASS_WITH_COMMENTS · Task 8 PASS_WITH_COMMENTS.**

---

## FINAL VERDICT: `BATCH_BLOCKED`

All three blockers are confined to **Task 6** (`src/gate2/model.py` + `tests/gate2/unit/test_model.py`).
Tasks 5, 7 and 8 may proceed independently.

### Blocker 1 — `R-5` is a tautology and can never fail

- **Evidence:** `src/gate2/model.py:195`
  `r5 = rebuild_projection(ledger)["projection_digest"] == rebuild_projection(ledger)["projection_digest"]`;
  swept 144 ledger variants — `R-5` is `True` for every one. Committed verbatim from the delivered plan (plan
  line 1694 is byte-identical, and the whole file matches the plan's Step-3 block).
- **Why it blocks:** design §7 R-5 requires *"a fresh read-only replay returns `EQUAL`"*. The implementation
  compares a value with itself, so a ledger with arbitrarily broken recovery is reported as satisfying R-5. This
  is the exact "tautological predicate" the review must reject.
- **Exact minimal correction (implementation-level; not a design change):** give `JobLedger` a persisted
  projection digest written when the projection was last materialized (e.g. `projection_digest_at_write`), and make
  R-5 compare that recorded value against a fresh `rebuild_projection(ledger)["projection_digest"]`. Where the model
  cannot honestly express the cross-process limb, R-5 must be reported as `None`/`NOT_EXPRESSIBLE` rather than
  defaulting to `True`. Add a falsification test that mutates a retained record after the projection digest is
  recorded and asserts `R-5 is False`.
- **Plan impact:** the delivered plan's Task 6 Step-3 code block carries the same defective line, so the plan code
  block should be corrected in lockstep — but the approved **design** §7 R-5 is already correct and falsifiable, so
  no approved-design change is required.

### Blocker 2 — `R-2` and `R-6` do not implement the approved predicates

- **Evidence:** `src/gate2/model.py:188` `r2 = all(a.sealed for a in terminal)` versus design §7 R-2
  ("every `SUCCEEDED` attempt's referenced artifacts exist and re-hash to their recorded digests"); and
  `model.py:196` `r6 = not ledger.inconsistent_artifacts()` versus design §7 R-6 ("every retention/rollback
  transition taken is legal under the closed transition map"). `JobLedger` carries no artifact-digest registry and
  no transition history, so neither property is measurable in the model as built. Aggravating: `sealed` defaults to
  `True` and is never set by the only public constructor `Attempt.for_job`, so **R-2 is a constant `True` for every
  ledger the model can actually construct**.
- **Why it blocks:** the deliverable is titled "job/attempt/projection model with `R-1`–`R-6`". Two of the six
  predicates certify a different property than the one approved, so the model's recovery claim is not the
  design's recovery claim.
- **Exact minimal correction (implementation-level):** (a) add a retained artifact-digest registry to the model
  (`declare_artifact(name, digest)` / `rehash()`), and compute R-2 as "every referenced artifact of a `SUCCEEDED`
  attempt is present and re-hashes to its recorded digest"; (b) drive R-6 from the closed retention map already
  present at `faults._LEGAL_RETENTION` by recording the taken chain and rejecting illegal skips, instead of the
  caller-declared `inconsistent` set. Mirror both edits in the plan's Task 6 Step-3 code block.
- **Plan impact:** implementation-level; the approved design §7 R-2/R-6 semantics already specify both properties.

### Blocker 3 — the suite does not falsify the predicate family or the `AR-5A` exclusion

- **Evidence (surviving mutants over the full 92-test suite):**
  `M1` `AR-5A` idempotency-key violation → **92/92 pass**; `M10` R-2 → `True` → **pass**; `M11` R-1 → `True` →
  **pass**; `M12` R-6 → `True` → **pass**; `M5`/`M6`/`M7` always-detect injectors → **pass**; `M17` cost scaling
  removed → **pass**. Four of the six approved recovery predicates and the `AR-5A` invariant can be broken with the
  suite fully green.
- **Why it blocks:** item 6 explicitly requires reporting any predicate that could never fail, and item 4 requires
  the `AR-5A` exclusion to be verified. A reliability-measurement deliverable whose predicates have no negative
  test cannot distinguish a working model from a stubbed one.
- **Exact minimal correction (implementation-level, test-only):** add
  (i) `test_idempotency_key_excludes_target_set_digest` (assert the key is unchanged when only `target_set_digest`
  differs, and that it differs when any of the five declared parts changes);
  (ii) a falsification test per predicate — R-1 (duplicate `(run_id, attempt_id, stage)` → `False`),
  R-2 (missing or mismatching artifact digest → `False`), R-5 (stale recorded projection digest → `False`),
  R-6 (illegal retention skip → `False`);
  (iii) negative-direction tests for `_i` (well-formed payload → not detected), `_k` (equal digests → not
  detected), `_e` (first submission → not detected); and
  (iv) a build-time check asserting `set(_BUILDERS) == set(HARNESSED)` from the test, so the invariant survives
  `python -O`.
- **Plan impact:** implementation-level; adds tests and the small model surface required by Blocker 2.

### Non-blocking comments (do not gate the batch)

- **C-1** `WorkloadSpec` has no `__post_init__`; `concurrency=5` constructs and serializes, and `validate()` accepts
  `concurrency <= 0`. Enforce `>= 1` and validate on construction (item 3).
- **C-2** `test_no_harnessed_class_reports_false_success` overstates coverage: harnessed class `H` returns
  `false_success=True` for `{"recovery_swallowed": True}` (a committed unit test asserts it). Rename the guard and
  assert that any `false_success=True` result also has `detected=True` (item 7).
- **C-3** Class `A`'s injector is payload-independent and cannot discriminate a faulted manifest from a healthy
  one; design §4's silent-corruption limb is unimplemented (item 7).
- **C-4** `inject` accepts bare strings because `FaultClass` is a `str`-mixin Enum: `inject("a", {})` returns a
  result whose `to_dict()` raises `AttributeError`, and `inject("b", {})` raises `AttributeError` rather than
  `InjectionError`. Coerce with `FaultClass(fault_class)` (item 7).
- **C-5** `branch_closure_register()` emits `"cross_reference": None` on all 13 rows; if M2-8 is meant to be
  machine-linkable, that field currently links nothing (item 7 / Task 8) — acceptable as delivered since the plan's
  code block specifies it.

---

## Appendix — commands used (all read-only)

`pwd`, `git rev-parse --abbrev-ref HEAD|HEAD|<sha>`, `git worktree list`, `git status --porcelain`,
`git diff --name-status|--name-only|--stat`, `git log --oneline`, `git diff-tree --no-commit-id --name-status -r`,
`git merge-base --is-ancestor`, `git cat-file -s`, `git show <sha>:<path>`, `git archive d4d34def | tar -x -C /tmp/g2rev`.

Tests and mutation runs were executed **only** in the scratch copy `/tmp/g2rev` (`PYTHONPATH=src python3 -m unittest
discover -s tests/gate2 -t .`), never inside the worktree. No repository file was modified; no git mutation was
performed; no network access and no package installation occurred.
