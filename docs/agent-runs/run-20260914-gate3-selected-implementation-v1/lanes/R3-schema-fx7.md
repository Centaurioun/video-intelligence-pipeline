# Lane R3-schema-fx7

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R3-schema-fx7` |
| Kind | **GREEN** (RED authored in the same lane, then minimal GREEN — owner-authorized bounded remediation) |
| Finding | **FX-7** — `const` comparison admits `0` where `false` is required |
| Branch | `rem/R3-schema-fx7` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R3-schema-fx7` |
| Contract-stated base SHA | `8a224ac` (`8a224acdbbfc0665104b3b916e20697a162206fd`) |
| Actual lane HEAD on entry | `0596a792fa36009be7366fa98a73ccb543cebbd3` — **one commit BEHIND the stated base** |
| Base SHA used | `8a224acdbbfc0665104b3b916e20697a162206fd` (see §4.0) |
| Deliverable commit (code + RED module) | `210b3aebe5f4cdcf6a4d5577324ace8ac4ee462e` — "green(gate3-fx7): strict JSON identity for schema_subset const (R3)" |
| Memo commit | this commit (the commit that adds this file) |
| Network / subagents | none used; no nested delegation |

## 2. Scope and question answered

I was asked to close **FX-7**: `src/gate3/schema_subset.py` compared `const` with Python
`!=`, where `0 == False` and `1 == True`, so an A.1 record declaring `binding_eligible: 0`
validated with **zero errors** against `schemas/gate3/ingress_candidate.json`, and an A.11
fixture declaring `production_eligible: 0` / `real_authority_eligible: 0` likewise validated.
I authored a new RED module `tests/gate3/test_fx07_const_identity.py`, observed it failing on
the frozen code, then applied the minimal type-aware `const` fix in `schema_subset.py`, and
re-ran the new module, the FR-10/FR-12/FR-06 focused set, `test_schemas`, the full Gate-3
suite, the authoritative runner, and the five static checks.

I did **not** edit any schema file, `tests/gate3/test_schemas.py`,
`tests/gate3/test_fr10_appendix_a_conformance.py`, or any other root-reserved test; I did not
touch `enum`/`type`/`minItems`/`minLength`/`minimum`/`allOf` behaviour; I did not change the
canonical-contract blob surface; I did not commit the untracked `docs/gate3/` runner
byproduct (§9). Writable paths used: exactly the three assigned.

## 3. Authority read

| Source | Section / lines | Binding content |
| --- | --- | --- |
| `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` | §2, §3, §5, §6, §7 | scope/README rules; `PYTHONPATH=src` is the only valid signal; GREEN lane must re-run RED then the full suite + runner; §6 memo format |
| `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` | §2 (frozen invariants), §8 (test discipline) | read per contract §1; frozen invariants untouched |
| `schemas/gate3/ingress_candidate.json` (frozen, base `8a224ac`) | 32, 42 | `"binding_eligible": {"const":false}` and `"asserts_policy_authorization": {"const":false}` |
| `schemas/gate3/fixture_attestation.json` (frozen) | 10, 11 | `"production_eligible": {"const":false}`, `"real_authority_eligible": {"const":false}` |
| `schemas/gate3/refinement.json` (frozen) | 26 | `"produced_by_gate3_refinement_attempt": {"const":true}` |
| `docs/.../certification-round-1/lane-b-probes/probe6_schema.py` | 25-43 | exploit demonstration: case (d) `binding_eligible: 0` and case (e) `production_eligible: 0` + `real_authority_eligible: 0` |
| `docs/.../ledger.md` §18 (added by `8a224ac`) | write-collision map | `src/gate3/schema_subset.py` (+ test) → **R3**; Wave 1 = R1 ∥ R2 ∥ R3, fully file-disjoint |
| `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md` | all | TDD compulsory; no weakening; adversarial authority cases required |

Binding acceptance sentence (lane packet, FX-7): *"make the `const` comparison **type-aware** —
a `bool` const must only match a `bool` instance, and numeric consts must not be matched by
booleans (i.e. preserve strict JSON identity semantics: `True`/`False` are not `1`/`0`)."*

## 4. Observed facts

### 4.0 Base-SHA discrepancy (observed, then resolved)

`git rev-parse HEAD` on entry returned `0596a792fa36009be7366fa98a73ccb543cebbd3`, **not** the
packet's `8a224ac`. Evidence: `git merge-base --is-ancestor 8a224ac HEAD` → `NO`;
`git merge-base --is-ancestor HEAD 8a224ac` → `YES`; `git rev-list --count 8a224ac..HEAD` → `0`;
`git rev-list --count HEAD..8a224ac` → `1`. The single missing commit `8a224ac` changes **only**
`docs/agent-runs/.../ledger.md` (`--stat`: 1 file changed, 15 insertions) — the main-agent-owned
write-collision map that assigns this lane its paths.

Action: advanced the lane branch by **non-destructive fast-forward** (`git merge --ff-only 8a224ac`,
result `Updating 0596a79..8a224ac`, no conflicts, no local work at risk) so the lane base is the
contract-stated SHA. No reset/rebase/clean/force was used. All work below is against
`8a224ac`.

### 4.1 Defect reproduced on the frozen code (pre-fix probe)

`PYTHONPATH=src python3` against `8a224ac`:

```
const false vs 0    -> []
const false vs 0.0  -> []
const true  vs 1    -> []
const 1     vs True -> []
const 0     vs False-> []
const false vs 1    -> ['$: expected const False, got 1']
const true  vs 0    -> ['$: expected const True, got 0']
const 1     vs 1.0  -> []
py identity: 0==False True | 1==True True | False in [0] True
```

Root cause: `src/gate3/schema_subset.py:23` (pre-fix)
`if "const" in schema and inst != schema["const"]: ...`

### 4.2 RED observed — exact command and outcome

Command: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx07_const_identity` (and
`-v`). Outcome: `Ran 40 tests ... FAILED (failures=17)`. All 17 are the **intended
authority-derived reason** (a validator that returned `[]` for an authority-invalid record);
none is an import error, typo, or missing helper.

Verbatim reconstruction against the pre-fix production module (unmodified RED module +
`git show HEAD~1:src/gate3/schema_subset.py` overlaid at `PYTHONPATH=/tmp/fx07_prefix`):

```
FAIL: test_A1_binding_eligible_rejects_integer_zero
AssertionError: [] is not true : A.1 pins binding_eligible to const false; integer 0 was admitted as False
FAIL: test_A1_binding_eligible_rejects_float_zero
AssertionError: [] is not true : A.1 pins binding_eligible to const false; float 0.0 was admitted as False
FAIL: test_A1_asserts_policy_authorization_rejects_integer_zero
AssertionError: [] is not true : A.1 pins asserts_policy_authorization to const false; integer 0 was admitted
FAIL: test_A11_production_eligible_rejects_integer_zero
AssertionError: [] is not true : A.11 pins production_eligible to const false; integer 0 was admitted
FAIL: test_A11_real_authority_eligible_rejects_integer_zero
AssertionError: [] is not true : A.11 pins real_authority_eligible to const false; integer 0 was admitted
FAIL: test_A11_eligible_pins_reject_zero_together
AssertionError: 0 not greater than or equal to 2 : A.11 pins both eligibility fields to const false; two 0s must yield two errors
FAIL: test_A3_produced_by_gate3_refinement_attempt_rejects_integer_one
AssertionError: [] is not true : A.3 pins produced_by_gate3_refinement_attempt to const true; integer 1 was admitted
FAIL: test_A3_produced_by_gate3_refinement_attempt_rejects_float_one
AssertionError: [] is not true : A.3 pins produced_by_gate3_refinement_attempt to const true; float 1.0 was admitted
FAIL: test_bool_const_false_rejects_zero
AssertionError: [] is not true : const false must not match the number 0
FAIL: test_bool_const_true_rejects_one
AssertionError: [] is not true : const true must not match the number 1
FAIL: test_numeric_const_one_rejects_true
AssertionError: [] is not true : const 1 must not match the boolean true
FAIL: test_numeric_const_zero_rejects_false
AssertionError: [] is not true : const 0 must not match the boolean false
... (+5 nested/array/error-text cases)
Ran 40 tests in 0.002s
FAILED (failures=17)
```

The other 23 tests (positive controls + other-keyword guards) **passed pre-fix**, so they are
reported as `ALREADY_PASSES` and are not counted as RED evidence.

### 4.3 GREEN and regression outcomes (post-fix, `210b3ae`)

| Command | Result |
| --- | --- |
| `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx07_const_identity` | `Ran 40 tests ... OK` |
| `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx07_const_identity tests.gate3.test_schemas tests.gate3.test_fr10_appendix_a_conformance tests.gate3.test_fr12_match_comparability tests.gate3.test_fr06_verifier_attestation` | `Ran 139 tests in 0.546s / OK` |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | `Ran 379 tests ... OK` |
| `bash scripts/run-gate3-suite.sh` | exit `0`; `"modules_executed": 55`, `"modules_expected": 55`, `"suite_completed": true`, `"failures": []` |
| `python3 docs/.../root/checks/gate3_static_checks.py --repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 --check properties,scope,blob,verify,suite` | `[properties] PASS`, `[scope] PASS`, `[blob] PASS`, `[verify] PASS`, `[suite] PASS`, `OVERALL: PASS`, exit `0`; `[verify]` reports `agreement = 'AGREE'`, 4/4 checks PASS |

`test_schemas` and the FR-10 Appendix-A conformance module (including A.13's 18 assertions)
are **green and unmodified**. No test was deleted, skipped, xfailed, loosened, or rewritten.

### 4.4 The one skipped test (explained, not introduced)

The first full-suite run reported `OK (skipped=1)`. Source:
`tests/gate3/test_suite_budget.py:8` — `if not p.exists(): self.skipTest('authoritative
runner not executed in this workspace')`, where `p` is the authoritative manifest
`docs/gate3/run-manifest.json`. At that moment the runner had not yet been executed in this
worktree, so the manifest was absent. After `scripts/run-gate3-suite.sh` ran (producing
`docs/gate3/run-manifest.json`), the same discovery reports `Ran 379 tests ... OK` with **no
skip** (re-run twice, both `OK`). Pre-existing, environment-conditional, unrelated to FX-7.

## 5. Analysis

1. **OBSERVED** — The defect is exactly the one described: the `const` keyword used Python
   equality, collapsing the JSON boolean/number distinction in **both** directions
   (bool const ← number instance, and numeric const ← boolean instance).
2. **OBSERVED** — All five frozen `const` pins named in the packet are affected: A.1
   `binding_eligible`, A.1 `asserts_policy_authorization`, A.11 `production_eligible`,
   A.11 `real_authority_eligible` (all `const false`), and A.3
   `produced_by_gate3_refinement_attempt` (`const true`).
3. **OBSERVED** — `refinement.json:26` **does** declare a `true` const
   (`produced_by_gate3_refinement_attempt`), so the packet's "if any schema declares one"
   branch is live and is covered by
   `test_A3_produced_by_gate3_refinement_attempt_rejects_integer_one`.
4. **INFER (high confidence) / verified by suite** — The fix cannot break a legitimate
   producer: every real producer emits a genuine Python `bool`
   (`ingress.py:146` `record["binding_eligible"]=False`; `attestation.py:4`
   `"production_eligible":False,"real_authority_eligible":False`;
   `refinement.py:253` `"produced_by_gate3_refinement_attempt":True`). The 379-test suite and
   the runner's 55/55 modules confirm this empirically.
5. **OBSERVED (out of scope, residual)** — The adjacent `enum` branch
   (`schema_subset.py:33`, post-fix) still uses Python `in`, which has the same identity
   defect (`False in [0]` → `True`). It is **not reachable** in the frozen schema set: I
   enumerated every `enum` in `schemas/gate3/*.json` and all 25 are lists of **strings**
   (no boolean or numeric enum members). Left unchanged because the packet bounds FX-7 to
   `const` and requires every other keyword's behaviour to be preserved. Recommended as a
   separate, lower-severity finding for a future wave if a numeric/boolean enum is ever added.
6. **OBSERVED (out of scope, adjacent producer-layer residual)** — `src/gate3/ingress.py:123`
   tests `if raw.get("asserts_policy_authorization"):` (truthiness, not identity). A caller
   supplying `asserts_policy_authorization: 0` therefore does **not** trip
   `CANDIDATE_MAY_NOT_ASSERT_POLICY`, and the `0` is passed through into the emitted record
   (`A1_OPTIONAL_FIELDS` includes the key). Probe:

   ```
   disposition: DOWNGRADED
   record asserts_policy_authorization: 0
   schema errors on emitted record: ['$.asserts_policy_authorization: expected const False, got 0']
   ```

   After FX-7 the **schema layer now rejects** that record — a defence-in-depth gain — but the
   producer layer still admits the non-conforming value into the record. `src/gate3/ingress.py`
   is **not** an R3 writable path, so I did not modify it. Reported for the root to route
   (e.g. to the wave-2 predicate/QC lanes). This is a *narrowing* of accepted input at the
   schema boundary, not a weakening.

## 6. Deliverable detail

**RED design** — `tests/gate3/test_fx07_const_identity.py`, 40 tests in 4 classes:

1. `TestFx07ConstIdentityIsStrictInRealSchemas` (7 tests, all RED) — real frozen-schema
   negatives built from minimal authority-admitted payloads plus exactly one delta:
   A.1 `binding_eligible` ∈ {`0`, `0.0`}, A.1 `asserts_policy_authorization` = `0`,
   A.11 `production_eligible` = `0`, A.11 `real_authority_eligible` = `0`, both A.11 pins
   together (asserts ≥ 2 distinct errors), A.3
   `produced_by_gate3_refinement_attempt` ∈ {`1`, `1.0`}.
2. `TestFx07ConstIdentityKeywordSemantics` (10 tests, all RED) — the keyword matrix in both
   directions: `{false}` vs `0`/`0.0`, `{true}` vs `1`/`1.0`, `{1}` vs `True`, `{0}` vs
   `False`, `{false}` vs `True`, `{true}` vs `False`, error-text diagnosis, nested
   `properties` pin, and `const` inside `items`.
3. `TestFx07LegitimateConstsStillValidate` (12 tests, `ALREADY_PASSES`) — A.1/A.2/A.3/A.8/A.11
   authority-admitted payloads with genuine `False`/`True` and every string const; `null`
   const; and the explicit **non**-over-tightening guard that JSON numbers still compare
   mathematically (`1` ↔ `1.0` admissible both ways).
4. `TestFx07OtherKeywordsUnchanged` (11 tests, `ALREADY_PASSES`) — `type` still excludes
   `bool` from `integer`/`number` and excludes ints from `boolean`; `type` short-circuits
   before `const`; string `enum`; `minimum` ignores booleans; `minLength`/`minItems`;
   `allOf` `if`/`then` routing.

**GREEN change** — one helper plus one line in `src/gate3/schema_subset.py`, nothing else:

```python
def _const_match(inst,const):
    """Strict JSON identity for `const`. JSON (and JSON Schema) keep booleans and
    numbers distinct, but Python equates False==0 and True==1. A bool on EITHER
    side therefore requires a bool on both; numbers still compare mathematically
    so 1 and 1.0 remain the same JSON value."""
    if isinstance(inst,bool) or isinstance(const,bool):
        return isinstance(inst,bool) and isinstance(const,bool) and inst is const
    return inst==const
```

```python
-    if "const" in schema and inst != schema["const"]: errors.append(...)
+    if "const" in schema and not _const_match(inst,schema["const"]): errors.append(...)
```

Diff scope: `src/gate3/schema_subset.py` — 11 lines changed (1 modified, 10 added); no other
production file touched. The strictness is applied to **both** directions via the
`isinstance(inst,bool) or isinstance(const,bool)` gate, and pure numeric pairs fall through to
`==` so JSON numeric identity (`1` == `1.0`) is preserved.

Before/after: `40 tests FAILED (failures=17)` → `Ran 40 tests ... OK`; focused set
`139 OK`; full suite `379 OK`; runner exit `0` with `"failures": []`; static checks
`OVERALL: PASS`.

## 7. Owned paths actually changed

| Path | Change |
| --- | --- |
| `src/gate3/schema_subset.py` | GREEN fix: `_const_match` helper + type-aware `const` branch |
| `tests/gate3/test_fx07_const_identity.py` | NEW RED regression module (40 tests) |
| `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R3-schema-fx7.md` | this memo |

No other path was staged or committed. `docs/gate3/` (runner byproduct) was deliberately left
untracked — see §9.

## 8. Candidate-B mapping

Not in scope for FX-7. No Candidate-B code, test, or artifact was consulted or adopted; the
fix is an original minimal edit to Candidate A's validator. Classification: **REJECT**
(not applicable) for this lane.

## 9. Risks / NOT_OBSERVED

- **NOT_OBSERVED** — whether any *out-of-repo* / downstream consumer depends on the loose
  comparison. Within this repository the answer is no (§4.3/§5.4), but external consumers were
  not inspected (no network, no other worktrees beyond read-only sibling listing).
- **NOT_OBSERVED** — the packet's `enum`-adjacent concern was not tested for reachability
  beyond enumerating the frozen schema set; the enumeration shows no boolean/numeric enum
  member today, but a future schema edit could re-open it (§5.5).
- **OBSERVED, unresolved by design** — `ingress.py:123` truthiness bypass (§5.6); outside R3's
  writable paths, so intentionally left for the root to route.
- **Untracked byproduct** — `docs/gate3/` (`run-manifest.json`, `evidence/lease-evidence.json`,
  `evidence/staging-set.json`) is created by the mandated `scripts/run-gate3-suite.sh`. It is
  **not tracked at the base SHA** (`git ls-tree -r HEAD | grep -c '^docs/gate3/'` → `0`) and is
  present in 12 sibling lane worktrees, i.e. it is the runner's standard side-effect, not a
  scratch file I introduced. It is outside my writable set and was **not** committed. The root
  may wish to gitignore it.
- **Base-SHA discrepancy** (§4.0) — resolved by fast-forward; recorded for the root's ledger.
- No blocker. All acceptance commands exit 0 / PASS.

## 10. Handoff

**Status:** COMPLETE. **Verdict:** FX-7 closed — RED observed (17/40 failing pre-fix, all for
the intended reason), minimal GREEN applied, all required regression surfaces green.

- Base SHA used: `8a224acdbbfc0665104b3b916e20697a162206fd` (lane entered at `0596a79`, one
  commit behind the packet base; fast-forwarded — root should confirm this is acceptable).
- Deliverable commit (`210b3aebe5f4cdcf6a4d5577324ace8ac4ee462e`): `src/gate3/schema_subset.py`
  + `tests/gate3/test_fx07_const_identity.py`.
- Memo commit: this commit.
- Evidence: `379 OK` full suite; runner exit `0`, 55/55 modules, `"failures": []`; static checks
  `OVERALL: PASS` (properties/scope/blob/verify/suite all PASS).
- **Newly-surfaced authority-invalid record: NONE that is legitimate.** Every record that now
  fails is authority-invalid and *should* fail. No schema, fixture, or runtime producer record
  regressed: all producers emit real Python `bool`s, and no test was relaxed.
- **Blockers:** none. **Recommended next action:** root routes §5.6 (`ingress.py:123`) and §5.5
  (`enum` identity, latent) to an appropriate wave; consider gitignoring `docs/gate3/`.
