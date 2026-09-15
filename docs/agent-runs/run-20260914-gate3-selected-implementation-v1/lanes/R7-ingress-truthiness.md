# Lane R7-ingress-truthiness

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R7-ingress-truthiness` |
| Kind | **GREEN** (RED authored in the same lane, then minimal GREEN — owner-authorized bounded remediation, generation 1, lane L-D) |
| Finding | **FX-8** — producer-layer truthiness admits `asserts_policy_authorization: 0` |
| Branch | `rem/R7-ingress-truthiness` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R7-ingress-truthiness` |
| Contract-stated base SHA | `ec59280` |
| Actual lane HEAD on entry | `e14ec178051c8bffa27d9f9756ea2bff30763b23` — the **direct parent** of the stated base (packet one commit stale, as warned) |
| Advance performed | `git merge --ff-only ec59280` → fast-forward `e14ec17..ec59280`, 1 file (`ledger.md`), no reset/rebase/force |
| Base SHA used | `ec59280d9699c33c11e449a9d272fa2732f391a3` |
| RED commit | `eba5c255beb052efebfd09d6d6d2a3303844446e` |
| GREEN (deliverable) commit | `c22420e6ebe8e1d443ff703a79912e707327f5bd` |
| Memo commit | this commit (the commit that adds this file) |
| Network / subagents | none used; no nested delegation |

## 2. Scope and question answered

I was asked to close the producer-layer residual that lane R3 (FX-7) recorded in its memo §5.6 and
routed to the root: `src/gate3/ingress.py:123` rejected `asserts_policy_authorization` by Python
**truthiness**, so a caller sending `0` (or `0.0`, `""`, `[]`, `{}`, `None`) was **not** rejected with
`CANDIDATE_MAY_NOT_ASSERT_POLICY` and the non-boolean value reached the emitted A.1 record. R3's
type-aware schema fix now catches that record downstream, but "downstream rejects it" is not a
producer fix — `validate_candidate` was still returning `ADMITTED` with a record it knew was
A.1-invalid.

I reproduced the defect independently with a `/tmp` probe, authored a new permanent regression module
`tests/gate3/test_fx08_ingress_boolean_identity.py`, observed it failing on the base SHA for the
intended authority reason, applied a minimal producer-seam fix, and re-ran the focused set, the full
suite, the authoritative runner and the five static checks.

I did **not**: refactor the latent `enum` identity residual R3 documented (all 25 frozen enums are
string-only, so it is not exploitable); touch `schema_subset.py`, any schema file, or any
root-reserved test; change T1–T11 or any evidence class; widen scope beyond the three assigned
writable paths. Scratch probe stayed in `/tmp`.

## 3. Authority read

| Source | Section / lines | Binding content (VERBATIM where quoted) |
| --- | --- | --- |
| `docs/agent-runs/.../CHILD_LANE_CONTRACT.md` base `ec59280` | §2 | "**Never weaken evidence.** Do not delete, skip, xfail, or loosen an existing test or assertion." |
| `docs/agent-runs/.../CHILD_LANE_CONTRACT.md` base `ec59280` | §5 | "Re-run the integrated RED module first and confirm it still fails for the intended reason." / "Implement the minimal change that satisfies the FR's required result and acceptance clause." |
| `docs/agent-runs/.../CHILD_LANE_CONTRACT.md` base `ec59280` | §6 | The required memo structure reproduced above. |
| `schemas/gate3/ingress_candidate.json` (frozen) | line 42 | `"asserts_policy_authorization": {"const":false}` — the **only** admissible value is the JSON boolean `false`; the member is OPTIONAL (absent from `required`, lines 5–9). |
| `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` base `ec59280` | §4 FR-05 | "**Affected:** `ingress.py`, ingress schema/tests." / "**Required result:** preserve A's canonical ingress model; ... malformed scalar/container forms reject deterministically without exceptions." / "**Acceptance:** original M-8 attacks, bool endpoints, and list/dict enum-shaped inputs produce deterministic dispositions and never `TypeError`." |
| same | §2 | Frozen invariants include "technical and editorial QC remain distinct" and "no production eligibility from synthetic or merely REAL-scoped structural records" — the authority reason this field may never be asserted by an ingress candidate. |
| `docs/agent-runs/.../lanes/R3-schema-fx7.md` base `8a224ac` | §5.6 | "`src/gate3/ingress.py:123` tests `if raw.get("asserts_policy_authorization"):` (truthiness, not identity). A caller supplying `asserts_policy_authorization: 0` therefore does **not** trip `CANDIDATE_MAY_NOT_ASSERT_POLICY`, and the `0` is passed through into the emitted record". |
| lane packet (owner, generation 1) | — | "Boolean-authority fields must require **actual boolean identity/typing**, not Python truthiness or `==` coercion"; "`True` must be rejected with `CANDIDATE_MAY_NOT_ASSERT_POLICY`"; "Treat a **non-boolean** value as invalid too — decide and document whether non-boolean types get `CANDIDATE_MAY_NOT_ASSERT_POLICY` or a distinct type code, and justify it from the authority". |

## 4. Observed facts

### 4.0 Base-SHA reconciliation

```
$ git rev-parse HEAD                       # on entry
e14ec178051c8bffa27d9f9756ea2bff30763b23
$ git merge-base --is-ancestor e14ec17 ec59280 && echo YES
YES
$ git log --oneline -1 ec59280
ec59280 docs(gate3-selected): resume -- admin phase transition, resolved 379/359 discrepancy, ...
$ git status --porcelain                   # empty (clean) before advancing
$ git merge --ff-only ec59280
Updating e14ec17..ec59280
Fast-forward
 docs/agent-runs/.../ledger.md | 35 ++++++++++++++++++++++
$ git rev-parse HEAD
ec59280d9699c33c11e449a9d272fa2732f391a3
```

### 4.1 Pre-fix probe — defect REPRODUCED (base `ec59280`, before any edit)

Command: `PYTHONPATH=src python3 /tmp/r7_ingress_truthiness_probe.py` (probe body: a minimal
`semantic_seconds` A.1 payload that is `ADMITTED` with no downgrades, plus exactly one
`asserts_policy_authorization` delta; the emitted record is then run through `schema_subset.validate`
against the frozen A.1 schema).

```
baseline (field ABSENT) disposition: ADMITTED
------------------------------------------------------------------------------
          ABSENT | raw=  None |   ADMITTED | reasons=[] | key_in_record=False record_value=None
  False  (legit) | raw= False |   ADMITTED | reasons=[] | key_in_record=True record_value=False
            True | raw=  True |   REJECTED | reasons=['CANDIDATE_MAY_NOT_ASSERT_POLICY'] | key_in_record=False
               0 | raw=     0 |   ADMITTED | reasons=[] | key_in_record=True record_value=0
                 |   schema errors on emitted record: ['$.asserts_policy_authorization: expected const False, got 0']
             0.0 | raw=   0.0 |   ADMITTED | reasons=[] | key_in_record=True record_value=0.0
                 |   schema errors on emitted record: ['$.asserts_policy_authorization: expected const False, got 0.0']
               1 | raw=     1 |   REJECTED | reasons=['CANDIDATE_MAY_NOT_ASSERT_POLICY'] | key_in_record=False
              "" | raw=    '' |   ADMITTED | reasons=[] | key_in_record=True record_value=''
                 |   schema errors on emitted record: ["$.asserts_policy_authorization: expected const False, got ''"]
         "false" | raw='false' |   REJECTED | reasons=['CANDIDATE_MAY_NOT_ASSERT_POLICY'] | key_in_record=False
              [] | raw=    [] |   ADMITTED | reasons=[] | key_in_record=True record_value=[]
                 |   schema errors on emitted record: ['$.asserts_policy_authorization: expected const False, got []']
              {} | raw=    {} |   ADMITTED | reasons=[] | key_in_record=True record_value={}
                 |   schema errors on emitted record: ['$.asserts_policy_authorization: expected const False, got {}']
            None | raw=  None |   ADMITTED | reasons=[] | key_in_record=True record_value=None
                 |   schema errors on emitted record: ['$.asserts_policy_authorization: expected const False, got None']
```

Every falsy-but-non-boolean value is `ADMITTED`, the non-boolean value lands in the emitted record via
`A1_OPTIONAL_FIELDS` (`ingress.py:25`), and the emitted record is A.1-invalid. Nothing was edited
before this output was captured.

### 4.2 RED observed on base `ec59280` (fix not yet written)

Command: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx08_ingress_boolean_identity -v`

```
Ran 17 tests in 0.004s
FAILED (failures=32)
```

Representative observed failure text (one per falsy value class):

```
AssertionError: 'ADMITTED' != 'REJECTED'
- ADMITTED
+ REJECTED
 : asserts_policy_authorization=0 was ADMITTED; A.1 admits only boolean false
```

```
AssertionError: 'ADMITTED' != 'REJECTED'
 : asserts_policy_authorization=[] was ADMITTED; A.1 admits only boolean false
```

```
AssertionError: Lists differ: ['$.asserts_policy_authorization: expected const False, got None'] != []
 : producer ADMITTED a record A.1 rejects
```

```
AssertionError: 'ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN' not found in ['CANDIDATE_MAY_NOT_ASSERT_POLICY']
```

Counting the 17 tests by class: 6 falsy per-value regressions FAILED (`0`, `0.0`, `""`, `[]`, `{}`,
`None`); 5 truthy-non-boolean tests FAILED on the code mismatch (`1`, `1.0`, `"false"`, plus two
subTest aggregates); 2 "never reaches a record" tests FAILED (6 subTests each); the `True`-policy
tests and all positive controls already passed (`ALREADY_PASSES`, not counted as RED).

### 4.3 Post-fix probe (head `c22420e`)

```
          ABSENT | raw=  None |   ADMITTED | reasons=[] | key_in_record=False
  False  (legit) | raw= False |   ADMITTED | reasons=[] | key_in_record=True record_value=False
            True | raw=  True |   REJECTED | reasons=['CANDIDATE_MAY_NOT_ASSERT_POLICY']
               0 | raw=     0 |   REJECTED | reasons=['ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN']
             0.0 | raw=   0.0 |   REJECTED | reasons=['ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN']
               1 | raw=     1 |   REJECTED | reasons=['ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN']
              "" | raw=    '' |   REJECTED | reasons=['ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN']
         "false" | raw='false' |   REJECTED | reasons=['ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN']
              [] | raw=    [] |   REJECTED | reasons=['ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN']
              {} | raw=    {} |   REJECTED | reasons=['ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN']
            None | raw=  None |   REJECTED | reasons=['ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN']
```

No rejected case emits a record (`key_in_record=False` everywhere on REJECTED). Both honest cases
(absent, `False`) remain `ADMITTED` and their records validate against frozen A.1 with zero errors.

### 4.4 Real-producer check — no real producer emits the field

```
$ grep -rn "asserts_policy_authorization" src/ schemas/ scripts/
src/gate3/ingress.py:25:  ... ("...","asserts_policy_authorization","provider_status","input_coverage")
src/gate3/ingress.py:130:    if "asserts_policy_authorization" in raw:
src/gate3/ingress.py:131:        asserted=raw["asserts_policy_authorization"]
schemas/gate3/ingress_candidate.json:42:    "asserts_policy_authorization": {"const":false}
```

That is the complete set of hits in the product surface. `ingress.py:25` is the admitted-key list and
`:130–131` is the new reject logic. No module under `src/gate3/` **sets** the field: the only A.1
record producer is `ingress.validate_candidate`, and every other module's `binding_eligible` hit
(`refinement.py:213`, `evidence.py:37`, `plan.py:47`, `verify.py:38`, `temporal.py:35`) belongs to the
A.3 refinement record, not to A.1. The field is therefore never emitted by real code; it is an
OPTIONAL member a caller may only send as `false`. Both honest paths (absent, and explicit `False`)
were proven `ADMITTED` and A.1-valid in §4.3 and in the module's positive controls.

### 4.5 Final acceptance evidence

| Command | Observed |
| --- | --- |
| `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx08_ingress_boolean_identity` | `Ran 17 tests ... OK` |
| `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx08_ingress_boolean_identity tests.gate3.test_fr05_ingress_constrained tests.gate3.test_fr05_invocation_provenance tests.gate3.test_ingress tests.gate3.test_schemas tests.gate3.test_fr10_appendix_a_conformance tests.gate3.test_fx07_const_identity` | `Ran 164 tests in 0.419s` / `OK` |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | `Ran 427 tests in 1.956s` / `OK` (no skip once the runner has executed; a first pass before the runner reports the pre-existing conditional `test_suite_budget` skip) |
| `bash scripts/run-gate3-suite.sh` | exit `0`; `modules_executed=59`, `modules_expected=59`, `failures=[]` |
| `python3 docs/agent-runs/.../root/checks/gate3_static_checks.py --repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 --check properties,scope,blob,verify,suite` | `[properties] PASS`, `[scope] PASS` (integrated paths checked: 95), `[blob] PASS`, `[verify] PASS` (`agreement='AGREE'`, 4/4 checks PASS), `[suite] PASS` → `OVERALL: PASS`, exit `0` at head `c22420e` |

## 5. Analysis

1. **OBSERVED** — The defect is exactly as R3 recorded it. `ingress.py:123` used Python truthiness,
   which is not the A.1 contract for a `{"const": false}` member. Six distinct falsy-but-non-boolean
   values were admitted and carried into the record (§4.1).
2. **OBSERVED** — The producer seam was reachable *before* R3 too but produced no visible symptom,
   because `schema_subset`'s `const` check was also coercive: `0 == False`. R3 made the schema layer
   type-aware, which converted a silent bad record into a downstream schema failure and thereby made
   the producer seam observable. The schema fix is defence in depth; it is not the producer fix.
3. **INFER (high confidence), confirmed by suite** — Fixing the producer can only *narrow* accepted
   input: the admitted set for this member changes from "any falsy value, plus rejection of truthy
   values" to "exactly the boolean `False`". Narrowing cannot make a previously-`ADMITTED` honest
   candidate reject unless that candidate was already emitting an A.1-invalid record. The 427-test
   suite and the 59/59-module runner confirm no regression empirically.
4. **INFER (labelled)** — `const: false` in JSON Schema draft 2020-12 is type-aware: `0`, `0.0`,
   `""`, `[]`, `{}` and `null` are not equal to `false`. The field's *admissible value* is therefore
   boolean `false`; the schema does not separately declare `"type": "boolean"`.

### 5.1 Disposition chosen for non-boolean values, and its justification

**Chosen:** a non-boolean value gets the **distinct type code**
`ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN`; a genuine boolean `True` keeps the frozen
`CANDIDATE_MAY_NOT_ASSERT_POLICY`.

Justification, anchored on A.1 `asserts_policy_authorization: {"const": false}`
(`schemas/gate3/ingress_candidate.json:42`):

- The only value A.1 admits is the boolean `false`. Two different things can violate that pin:
  (a) a value of the wrong JSON type (`0`, `0.0`, `""`, `[]`, `{}`, `None`) — outside the boolean
  domain the pin fixes; and (b) a value of the right type with the forbidden content (`true`).
- The frozen code `CANDIDATE_MAY_NOT_ASSERT_POLICY` states a *policy* proposition: the candidate is
  asserting policy authorization it may not hold. That reading is exactly right for `true` — and the
  packet requires `True` keep it — but it is a false diagnosis for `0`: a caller sending `0` is not
  asserting authorization, it is sending a value outside the member's only admissible type. Labelling
  a type error as a policy assertion would degrade the reason code as a triage surface.
- There is **no** frozen reason-code registry: `grep -rn "CANDIDATE_MAY_NOT_ASSERT_POLICY"` finds the
  code only in `ingress.py` and the implementation plan's code listing; no schema, verifier or
  receipt enumerates reason codes, and the static checks do not validate them. The distinction
  therefore introduces no contract surface that must be kept in sync, and the packet explicitly
  sanctions it.
- Either choice rejects the same set; this one additionally keeps each code's meaning true. Rejection
  itself is what the authority requires, and both codes are non-empty rejections that emit no record.

**Alternative rejected:** returning `CANDIDATE_MAY_NOT_ASSERT_POLICY` for everything that is not
exactly `False`. Simpler, but it would report a genuine type violation (`None`, `[]`) as a policy
assertion — a weaker, less honest producer signal for the same behaviour.

## 6. Deliverable detail

### 6.1 Change made (minimal, one seam)

`src/gate3/ingress.py`, `reject_predicate`, formerly line 123:

```diff
-    if raw.get("asserts_policy_authorization"): reasons.append("CANDIDATE_MAY_NOT_ASSERT_POLICY")
+    if "asserts_policy_authorization" in raw:
+        asserted=raw["asserts_policy_authorization"]
+        if not isinstance(asserted,bool): reasons.append("ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN")
+        elif asserted: reasons.append("CANDIDATE_MAY_NOT_ASSERT_POLICY")
```

Behaviour table after the change:

| `asserts_policy_authorization` | Disposition | Reason code |
| --- | --- | --- |
| absent | ADMITTED | — (member is OPTIONAL; A.1 `required` omits it) |
| `False` | ADMITTED | — (record carries boolean `false`; A.1-valid) |
| `True` | REJECTED | `CANDIDATE_MAY_NOT_ASSERT_POLICY` |
| `0`, `0.0`, `1`, `1.0`, `""`, `"false"`, `[]`, `[0]`, `{}`, `{"x":0}`, `None` | REJECTED | `ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN` |

`isinstance(asserted, bool)` is checked before the value test, so the `bool ⊂ int` subclass relation
cannot let a numeric value masquerade as a boolean. Nothing else in the function changed; the returned
reasons are still `sorted(set(reasons))`, so the new code participates in the existing deterministic
ordering.

### 6.2 New permanent regression module

`tests/gate3/test_fx08_ingress_boolean_identity.py` — 17 tests in 5 classes:

1. `TestFx08HonestBaselineIsAdmitted` (3) — field absent `ADMITTED` and key not in record; boolean
   `False` `ADMITTED` with `self.assertIs(record[...], False)`; both records `validate()` clean
   against frozen A.1. All `ALREADY_PASSES` pre-fix (these are the positive controls).
2. `TestFx08FalsyNonBooleanIsRejected` (6) — one named test per falsy-but-non-boolean value
   (`0`, `0.0`, `""`, `[]`, `{}`, `None`); each asserts `REJECTED`, the type code present, the policy
   code absent, and `record is None`. All 6 RED pre-fix, GREEN post-fix.
3. `TestFx08TruthyNonBooleanIsRejected` (4) — `1`, `1.0`, `"false"`, plus a 10-value `subTest`
   aggregate over `FALSY_NON_BOOLEAN + TRUTHY_NON_BOOLEAN`. RED pre-fix (code mismatch for the truthy
   values, disposition mismatch for the falsy ones), GREEN post-fix.
4. `TestFx08BooleanTrueIsAPolicyAssertion` (2) — `True` rejected with `CANDIDATE_MAY_NOT_ASSERT_POLICY`
   and not the type code; the reason-code list is exactly the one policy code. `ALREADY_PASSES`.
5. `TestFx08NoNonBooleanValueEverReachesARecord` (2) — producer/schema agreement invariant: every
   `ADMITTED` record from the value matrix validates against frozen A.1, and no non-boolean value
   appears in any record. RED pre-fix (6 subTests each), GREEN post-fix.

Pre-fix: `Ran 17 tests ... FAILED (failures=32)`. Post-fix: `Ran 17 tests ... OK`.
No existing test was edited, deleted, skipped, or loosened; the module is new.

## 7. Owned paths actually changed

- `src/gate3/ingress.py` (modified — one reject predicate)
- `tests/gate3/test_fx08_ingress_boolean_identity.py` (new)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R7-ingress-truthiness.md` (this memo, new)

Exactly the three assigned writable paths. `schema_subset.py` untouched; the latent `enum` residual
left as R3 documented it.

## 8. Candidate-B mapping

Not in scope for this lane. No Candidate-B code was consulted, adapted, or added; no
`src/gate3_challenger_b/**` or `tests/gate3_challenger_b/**` path was created.

## 9. Risks / NOT_OBSERVED

- **NOT_OBSERVED** — Whether any *out-of-repo* caller (a future producer outside `src/gate3/`) sends
  this member. In-repo, no producer emits it (§4.4); the repo is the observed surface. An
  out-of-repo caller that previously sent `0` and had its record silently rejected downstream by A.1
  now receives a deterministic producer `REJECTED` with a type code instead — a *more* informative
  outcome, not a new false rejection of an honest candidate.
- **INFER** — The type-vs-content split of the two reason codes rests on reading the boolean domain
  from A.1 `{"const": false}`. A.1 does not spell `"type": "boolean"`; §5.1 labels this inference
  explicitly. The *rejection set* does not depend on the inference — only the code choice does.
- **Residual left untouched (deliberate)** — the `enum` branch in `schema_subset.py` still uses Python
  `in`, the same identity defect. R3 enumerated all 25 frozen enums as string-only lists, so it is
  latent and unreachable. The packet bounds this lane away from it; recorded here so it stays a
  conscious residual.
- **Housekeeping** — the authoritative runner writes untracked `docs/gate3/**` byproduct. It stays
  uncommitted; the static `scope` check classifies it as generated/local-only.

## 10. Handoff

- **Status:** COMPLETE — RED observed on base `ec59280`, minimal GREEN committed, all acceptance
  commands green.
- **Verdict:** FX-8 producer-layer truthiness closed; no test weakened; no schema or
  `schema_subset.py` edit; no scope widening.
- **Blockers:** none.
- **Recommended next action:** root independently re-runs the module, the focused set, the runner and
  the five static checks at `c22420e` (or the memo head) and records the disposition. The two
  `const`-identity residuals (this producer seam and the latent `enum` branch) are now: this one
  fixed; `enum` still latent and deliberately untouched. Note also `_downgrade_predicate`
  (`ingress.py:126–135`) still uses truthiness for the OPTIONAL `time_base_or_rate` presence test —
  out of this packet's scope and not routed here, recorded as an observation for the root.
