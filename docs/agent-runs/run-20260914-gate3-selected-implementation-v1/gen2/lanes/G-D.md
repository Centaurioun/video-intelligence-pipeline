# Lane G-D — GREEN writer: FR-03/FR-10 tail-schema publication + FR-15 render placement-id resolution

**Lane:** G-D (GREEN writer, Gate-3 selected-candidate remediation generation 2)
**Branch:** `gen2/G-D`
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/writers/G-D`
**Base SHA:** `6a38c5522ccac6c385bbcd567aa08633c4d94f26` (verified clean at start: `git rev-parse HEAD` == base, `git status --short` empty)
**Head SHA:** see `git rev-parse HEAD` on branch `gen2/G-D`; the memo is committed as the
final commit (its own SHA cannot be embedded without a hash cycle). Parent (base) commit is
`6a38c5522ccac6c385bbcd567aa08633c4d94f26`; this lane adds exactly one commit on top of it.
**Defects closed:** BLOCKER-8 (FR-03 + FR-10, tail schema) — **GREEN**; MAJOR-D (FR-10 + FR-15, placements) — **consumer half GREEN**, producer half (`plan.py`) is Lane G-B's and is **not** in this branch.

---

## 0. Pre-flight discrepancy the root must know about

`tests/gate3/test_gen2_r4_tail_schema_conformance.py` — my assigned "currently RED; make it pass"
module — **does not exist at the base SHA**. Running the mandated command on the untouched base gives:

```
ModuleNotFoundError: No module named 'tests.gate3.test_gen2_r4_tail_schema_conformance'
Ran 1 test in 0.000s
FAILED (errors=1)
```

This is not the `Ran 17 / failures=6` state the task described. The RED module is the predecessor R4
commit `97df8c9` ("gen2(r4): RED tail/schema conformance verification") on branch
`gen2/R4-tail-schema`, whose **parent is exactly my base SHA** (`git log -1 --format='%P' 97df8c9`
= `6a38c5522ccac6c385bbcd567aa08633c4d94f26`). It adds only two files:

| Path | Status |
| --- | --- |
| `tests/gate3/test_gen2_r4_tail_schema_conformance.py` | my owned write path |
| `docs/agent-runs/.../gen2/lanes/R4-tail-schema.md` | R4's own memo, not mine |

**Action taken:** I restored the RED module **verbatim** into my branch with
`git show 97df8c9:tests/gate3/test_gen2_r4_tail_schema_conformance.py` (599 lines, md5
`b77a8d029e26ff9c1c748f09222aa965`) and made **no edit** to it. With it present, the task's stated
base state reproduces exactly: `Ran 17 tests / FAILED (failures=6)`. The RED module is committed
unmodified as part of this lane, so the branch is self-contained and the RED→GREEN transition is
verifiable. I did not take R4's memo (different lane's evidence).

---

## 1. Authority relied on (quoted with file:line)

### BLOCKER-8 — schema is the wrong side

`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-07-fr03-tail-schema-and-a3-clarifications.md`

- **R-07.b** (lines 29-31, table row + ruling):
  > `extent_state` | not declared | **W14 adds an additive optional property** `{"type":"string"}` (no enum, per R-07.a).
  > `last_frame_extent` | not declared | **W14 adds** `{"type":["integer","null"]}` — the T5 name, nullable, and explicitly distinct from interval duration.
  > `tail_measurement_ref` | not declared | **W14 adds** `{"type":"string"}`.
- **R-07.b** (lines 33-35):
  > W14 must keep A.13's `test_required_key_sets_are_exact` green: these are **properties only**, never
  > new `required` keys (R-02.f.2). The contract's FR-03 affected list explicitly includes the refinement
  > schema, so this additive delta is authorized.
- **R-07.a** (lines 14-17):
  > a new schema property carrying a state value must be typed **without `enum` or `const`**
  > (for example `{"type":"string"}`). [...] Adding a token to the frozen set is not permitted, because
  > it would mean editing the normative acceptance test.
- **R-07.a** (lines 10-11) — why: A.13's `test_no_gate3_schema_invents_a_token` walks every
  `const`/`enum` string and requires membership in a **frozen** union that does not include
  `DERIVED_NOT_OBSERVED`/`UNCERTAIN`.

Contract (`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`):
- §4 FR-03 **Affected** (line 68): "`temporal.py`, `refinement.py`, refinement schema/tests."
- §4 FR-10 **Required result** (line 110): "required/optional fields, vocabularies, conditionals and
  record shapes match frozen authority **including repaired record shapes**."
- §6 (line 167): "**FR-10 must reflect repaired record shapes from FR-03**/04/06/08/11/14."

Independent corroboration that this delta was pre-authorized at the root checker layer:
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py:158-160`
```python
SANCTIONED_ADDITIVE = {
    "refinement": {"extent_state", "last_frame_extent", "tail_measurement_ref"},
}
```
and `:492-494` fails any extra declared property outside `EXPECTED_PROPERTIES ∪ SANCTIONED_ADDITIVE`.

### MAJOR-D — the consumer half only; A.6 must not change

`docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`
- **A.6** `edit_plan_revision.json`, **line 7957** (verbatim):
  ```
      "placements": {"type":"array","items":{"type":"string"}},
  ```
  within a body whose `additionalProperties` is `false` and whose `required` is
  `["plan_id","plan_revision","digest","placements","pinned_refinements","pinned_decisions","source_revision_ids","plan_scope"]`
  (lines 7948-7951). Caption line 7944: "Immutable; pins refined intervals **and** live editorial decisions."
- **A.7** `timeline_placement.json` (**lines 7966-7992**) — the record that owns the timeline interval:
  `required` includes `placement_id`, `track`, `timeline_start_ticks`, `timeline_end_ticks`,
  `mapping_artifact_ref`, `timeline_domain` (lines 7969-7972); it is the only Appendix-A body carrying
  those ticks.
- `schemas/gate3/AGENTS.md:8`: "Restore Gate-3 Appendix-A record shapes; do not invent new architecture
  or silently rename frozen fields." `:11`: "Schema changes must have positive and negative conformance tests."

**No ruling analogous to R-07.b authorizes an A.6 change.** I searched the root ruling set and found
none. `schemas/gate3/edit_plan_revision.json` is therefore **byte-for-byte unchanged** by this lane.

The frozen record model (`docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md:347-348`)
makes L3 the plan revision and **L4 the placement** — so the plan record carries L4 *ids*, and the L4
records themselves are the resolvable side. That is exactly the seam repaired below.

---

## 2. Exact schema delta (`schemas/gate3/refinement.json`)

Two-line change; `required` and `additionalProperties` untouched.

**Before** (lines 29-31):
```json
    "uncertainty": {"type":"array"}, "validation_results": {"type":"array"},
    "supersedes": {"type":"string"}, "superseded_by": {"type":"string"}
  }
}
```
**After** (lines 29-34):
```json
    "uncertainty": {"type":"array"}, "validation_results": {"type":"array"},
    "supersedes": {"type":"string"}, "superseded_by": {"type":"string"},
    "extent_state": {"type":"string"},
    "last_frame_extent": {"type":["integer","null"]},
    "tail_measurement_ref": {"type":"string"}
  }
}
```

Exact node typing matches R-07.b verbatim; no `enum`, no `const` (R-07.a); not added to `required`
(R-02.f.2 / A.13). No other property added, removed or renamed. This is exactly the map the static
checker's `SANCTIONED_ADDITIVE` already anticipated.

---

## 3. Exact `src/gate3/render_adapter.py` change

`_checked_placement` (lines 25-38) is **unmodified** — the admission predicate is not weakened. All
new code is additive resolution in front of it.

**3a. New module constant (after line 15), replacing nothing:**
```python
PLACEMENT_RECORD_KWARGS=("placement_records","resolved_placements","timeline_placements","placements")
```

**3b. New module helpers inserted after `_checked_placement` (before `render_synthetic`):**
`_placement_record_id(record)` (id from an A.7 mapping or the `TimelinePlacement` model, `None` when
unidentifiable — never raises); `_placement_records_index(records)` (id → record, refuses an ambiguous
duplicate id); `_timeline_segment(record)` (projects an L4 record onto the renderer's checked
segment shape: `placement_id` + A.7 `timeline_start_ticks`/`timeline_end_ticks`, plus
`source_interval` when the record declares one and `source_interval_ref` as the cross-link; returns
`None` when unidentifiable so the caller fails closed with the canonical shape error).

**3c. `SyntheticRenderAdapter.render` — before (old lines 102-109):**
```python
    def render(self,plan,**kwargs):
        """Render a plan. Production scope is REFUSED; a synthetic plan renders deterministically."""
        _require(isinstance(plan,dict),"unrecognized plan shape")
        _require(plan.get("plan_scope") not in PRODUCTION_SCOPES,
                 "production-scoped plan is refused by the synthetic adapter")
        placements=plan.get("placements")
        _require(isinstance(placements,list) and placements,"plan must carry at least one placement")
        for segment in placements:_checked_placement(segment)
```
**after (new lines 164-178):** the same three `_require` checks plus
`placements=self._plan_placements(plan,kwargs)`. The production-scope refusal, the plan-shape check
and the non-empty-placement check are all preserved verbatim.

**3d. New `SyntheticRenderAdapter._plan_placements` / `_resolve_placement_ref`** (new lines 214-249):
`_plan_placements` keeps the identical `isinstance(placements,list) and placements` guard, then for
each element: a `dict` is checked in place exactly as before via `_checked_placement`; a `str` is
resolved through the record index. `_resolve_placement_ref` raises
`ValueError("unrecognized placement shape")` when an id resolves to nothing, or when the resolved
record is not an identifiable placement — so a string id never becomes a bypass of admission.

**3e. `resolve_output_frame`** (new lines 266-277): `source_interval` now falls back to the timeline
interval when the segment carries no measured source ticks (an id-resolved A.7 segment has none),
and the result additionally carries `source_interval_ref` as the cross-link to the pinned refinement.
The returned `timeline_interval`, `placement_id` and the contradicting-mapping refusal are unchanged.

**Net effect:** the A.6-conformant form (`placements` = placement-id strings + the L4 records supplied
alongside) now renders by resolution; the checked dict-record form works unchanged.

---

## 4. Verbatim base RED (after restoring the RED module, before any fix)

Command: `PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r4_tail_schema_conformance -v`

```
FAIL: test_derived_tail_record_conforms_to_the_normative_refinement_schema
FAIL: test_ill_typed_tail_state_values_are_rejected
FAIL: test_source_frame_tail_record_also_conforms
FAIL: test_tail_state_is_declared_after_the_repair_as_typed_optional_properties
FAIL: test_real_chain_plan_with_L4_placement_records_conforms_to_A6
FAIL: test_render_consumer_accepts_the_A6_conformant_plan
...
Ran 17 tests in 0.011s

FAILED (failures=6)
```

Representative assertion bodies (verbatim, abridged to the assertion):

- BLOCKER-8: `AssertionError: 'extent_state' not found in {...refinement properties...} : FR-03/FR-10 + R-07.b: 'extent_state' is not a declared property of schemas/gate3/refinement.json, so the producer's tail record is schema-invalid. R-07.b requires 'extent_state' to admit the JSON types ['string'].`
- MAJOR-D producer: `AssertionError: Lists differ: [] != [TimelinePlacement(placement_id='p1', plan_id='R4B_PLAN', ...)] : FR-10 + A.6 (normative Appendix A.6 body line 7957: "placements": {"type":"array","items":{"type":"string"}}): EditPlanRevision.to_record() passes whatever was pinned through verbatim (plan.py:84), so the real chain persists a non-string placement element that its own normative schema rejects.`
- MAJOR-D consumer: `ValueError: unrecognized placement shape` raised at
  `src/gate3/render_adapter.py:109 -> :32` then
  `AssertionError: FR-15 required result: the synthetic render step must consume the A.6-conformant plan ('placements' = placement-id strings) by resolving each id to its L4 timeline-placement record, which owns the timeline ticks. render_adapter.py:107-109 currently requires dict segments and refuses the A.6 form`.

Baseline full suite **with** the RED module present: `Ran 503 tests / FAILED (failures=6, skipped=1)`.

---

## 5. GREEN results

**Gen2 module** — `PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r4_tail_schema_conformance -v`
```
Ran 17 tests in 0.011s

FAILED (failures=1)
```
16/17 pass. The single remaining failure is `test_real_chain_plan_with_L4_placement_records_conforms_to_A6`,
which asserts on `EditPlanRevision.to_record()` in `src/gate3/plan.py:84` — **Lane G-B's file, explicitly
forbidden to me.** See §8.

**Full suite** — `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`
```
Ran 503 tests in 2.712s

FAILED (failures=1, skipped=1)
EXIT=1
```
Compared with the baseline `failures=6`: **5 defects closed, 0 new failures, 0 tests removed or
skipped, total count unchanged at 503.** The 1 residual failure is the G-B-owned case above.

**Static checks** — mandated command:
```
python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py \
  --repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 --check schemas,blob,properties
```
```
[schemas] PASS
  all 12 schemas conform structurally to Appendix A

[blob] PASS
  MATCH  docs/architecture/CANONICAL_CONTRACTS.md: blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b size=9755 sha256=87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa

[properties] PASS
  all 12 schemas declare exactly the Appendix-A property sets (plus sanctioned additive deltas)

OVERALL: PASS
EXIT=0
```
All three mandated checks PASS, including the fine `properties` gate that would flag an unsanctioned
additive property.

**Pinned pre-existing modules, individually re-run (all OK):**

| Module | Result |
| --- | --- |
| `test_fr10_appendix_a_conformance` | Ran 58 / OK |
| `test_schemas` | Ran 18 / OK |
| `test_fr03_tail_state` | Ran 8 / OK |
| `test_fr15_full_chain` | Ran 17 / OK |
| `test_render_roundtrip` | Ran 1 / OK |
| `test_m3_end_to_end` | Ran 1 / OK |
| `test_fr11_plan_chain` | Ran 23 / OK |
| `test_fr13_no_overlap_invariant` | Ran 10 / OK |

---

## 6. Broken pre-existing tests: NONE

**No pre-existing test is broken by this lane.** Baseline failures = 6, post-change failures = 1, and
the residual 1 belongs to the gen2 module's G-B-owned producer case (§8), not to a pre-existing module.

For completeness against the task's named ground (`test_fr10_appendix_a_conformance.py:104/:110/:152/:194/:202`,
`test_schemas.py:104/:110/:152/:194/:202`, all of `test_fr03_tail_state.py`,
`test_fr15_full_chain.py:142-313/:496/:524`, `test_render_roundtrip.py`, `test_m3_end_to_end.py`):
every one of them passes. The specific mechanisms are:

- `:104` `test_all_twelve_exist_parse_and_close_unknown_fields` — `additionalProperties` remains
  literally `False`; predicates are (a) **not** exercised because nothing changed. (b) n/a.
- `:110` `test_required_key_sets_are_exact` — the three fields were added as `properties` only; the
  `required` array is byte-identical. (a) **encoded the closed defect** in the sense that this test is
  precisely the guard R-07.b required be kept green; it is a correct constraint, not over-rejection. (b) n/a.
- `:152`, `:194` `test_no_gate3_schema_invents_a_token` — new nodes carry no `const`/`enum`, so the
  frozen vocabulary union is untouched (R-07.a). (a) n/a; (b) no over-rejection.
- `:202` `test_canonical_vocabularies_are_not_extended_or_contradicted` — no canonical field node was
  modified. (a) n/a.
- FR-15 `:246` `test_r7_unrecognized_placement_shape_is_rejected` — still raises `ValueError`
  (verified directly, §7). (a) n/a.
- `:313` / `:496` dict-record render forms — still render (verified directly, §7). (a) n/a.
- `test_m3_end_to_end.py`, `test_fr03_tail_state.py`, `test_render_roundtrip.py` — OK unchanged.

**Judgement summary:** zero (a)-class (closed-defect-encoding) pre-existing failures and zero
(b)-class (genuine over-rejection) pre-existing failures. Nothing needed to be reported as broken.

---

## 7. Anti-loosening negative evidence (produced after the schema change)

Directly executed against the working tree (not restated from the test module):

1. **Declared nodes are exactly as ruled** — `extent_state: {'type': 'string'}`,
   `last_frame_extent: {'type': ['integer', 'null']}`, `tail_measurement_ref: {'type': 'string'}`.
2. **None of the three is in `required`** (`True`), and **`additionalProperties is False`** (`True`).
3. **No `enum`/`const` pinning** on any of the three (test `test_tail_state_tokens_are_not_pinned_in_schema_vocabulary` green; `DERIVED_NOT_OBSERVED`/`UNCERTAIN` absent from every pinned token).
4. **A genuinely unknown extra property is STILL rejected:**
   `v(dict(rec, genuinely_unknown_probe="x"), doc)` →
   `["$: additional property 'genuinely_unknown_probe' not admitted"]`
5. **Ill-typed values are still rejected** (the type oracle has teeth, it is not permissive typing):
   - `extent_state=7` → `["$.extent_state: expected ['string'], got int"]`
   - `last_frame_extent='UNCERTAIN'` → `["$.last_frame_extent: expected ['integer', 'null'], got str"]`
   - `tail_measurement_ref=None` → `["$.tail_measurement_ref: expected ['string'], got NoneType"]`
6. **Dropping the three fields cannot silently pass.** The stripped record is still schema-valid
   (`[]` — they are optional by design) but `is_binding_eligible(stripped)` is **`False`** while the
   full tail record is `True`. `_tail_evidence_ok` (refinement.py:166-169) consumes
   `extent_state`/`tail_measurement_ref`, so the fields are load-bearing for binding and cannot be
   deleted to satisfy the schema.
7. **Renderer admission was not weakened** (direct probe of all refusal paths):

   | Probe | Result |
   | --- | --- |
   | A.6 id + records | **resolves** → `[{placement_id p1, timeline 0..50, source_interval_ref 'ref'}]` |
   | A.6 id, no records | REFUSED `unrecognized placement shape` |
   | A.6 unknown id | REFUSED `unrecognized placement shape` |
   | production-scoped plan | REFUSED `production-scoped plan is refused by the synthetic adapter` |
   | empty placements | REFUSED `plan must carry at least one placement` |
   | legacy non-dict element | REFUSED `unrecognized placement shape` |
   | degenerate interval | REFUSED `inverted or degenerate placement interval is refused` |
   | dict segment form | **still works** |

---

## 8. Interface required from Lane G-B's `plan.py` projection (NOT implemented here)

`src/gate3/plan.py` is forbidden to me, so `test_real_chain_plan_with_L4_placement_records_conforms_to_A6`
stays RED on this branch. I need exactly this from G-B:

1. **`EditPlanRevision.to_record()` (plan.py:84) must project `placements` to placement-id STRINGS**,
   i.e. each element of `record["placements"]` is the L4 record's `placement_id` (a `str`), so the
   persisted record satisfies A.6 line 7957. The projection must apply to **both** element forms the
   real chain pins: `TimelinePlacement` instances (as in `test_gen2_r4_tail_schema_conformance.py:459`)
   and plain mappings (as in `test_fr11_plan_chain.py:141-142`).
2. **`EditPlanRevision.placements` (the internal attribute) must KEEP the full L4 records.** FR-13
   no-overlap is enforced in `__post_init__` via `validate_placement_set(self.placements)` (plan.py:43),
   and `placement_interval()` (`placement.py:23-32`) returns `None` for a bare id string. Projecting the
   *internal* attribute to strings would make FR-13 vacuous — exactly what
   `test_FR13_no_overlap_is_not_forfeited_by_the_A6_projection` guards. So the projection belongs in
   `to_record()` output only, not in `__post_init__`/`digest`.
3. **A resolvable record source for consumers.** `SyntheticRenderAdapter.render` resolves ids via the
   keyword `PLACEMENT_RECORD_KWARGS = ("placement_records","resolved_placements","timeline_placements","placements")`.
   G-B (or the integration call site) must pass the L4 records under one of those names **alongside**
   the projected record. My consumer accepts a `TimelinePlacement` (read via attributes) or an A.7
   mapping (read via keys); no other change is needed on my side.

### ⚠ Cross-lane conflict the root must adjudicate (found while mapping the blast radius)

A naive `to_record()["placements"]` → strings projection **breaks two ROOT-RESERVED pre-existing tests
that I may not edit and that G-B may not edit either**:

- `tests/gate3/test_fr11_plan_chain.py:231` — `record["placements"][0]["placement_id"] = "TAMPERED"`
  with `:233` `self.assertEqual("p1", plan.placements[0]["placement_id"])`. Its fixture
  (`test_fr11_plan_chain.py:141-142`) pins **plain dicts** `{"placement_id","track"}`. After a string
  projection `record["placements"][0]` is a `str`, so `["placement_id"]` raises `TypeError`.
- `tests/gate3/test_fr13_no_overlap_invariant.py:148/:155` — `[p.placement_id for p in plan.placements]`
  and `sorted(p.track for p in plan.placements)` require the **internal** attribute to stay records
  (consistent with item 2 above, and satisfiable if G-B projects only in `to_record()`).

Item 2 is satisfiable; `test_fr11_plan_chain.py:231` is **not** satisfiable by any `to_record()`-only
projection, because that test asserts the *record* element is a mapping. Since both that test and the
gen2 test are authority-grounded, the root must resolve it — the options are (i) rule that A.6
`placements` ids are carried in a *separate* recorded field while `to_record()["placements"]` keeps
records (which would require an additive A.6 change I am not authorized to make), or (ii) authorize a
root-reserved edit to `test_fr11_plan_chain.py:231`. **I did not attempt either; this is a root
decision, reported, not worked around.**

---

## 9. NOT_OBSERVED / limits

- **`effective child model/reasoning identity` — NOT_OBSERVED.** I cannot observe or verify the
  effective model/reasoning identity of this lane from inside the session; no runtime/config/metadata
  surface exposing it was available to me. Root `AGENTS.md:21` requires VERIFIED EFFECTIVE
  `gpt-5.6-luna` with reasoning `medium`; I neither verify nor contradict that here — the limitation is
  recorded rather than guessed.
- **MAJOR-D is not fully closed by this lane.** Consumer half GREEN; producer half
  (`plan.py::to_record()`) is G-B's, and G-B additionally needs the adjudication in §8 before its
  projection can be GREEN without breaking `test_fr11_plan_chain.py:231`.
- **Integrity of the RED module is R4's, not mine.** I restored it byte-identical from `97df8c9` and
  edited nothing; I did not independently re-derive its assertions.
- I did not run the `blob`-affecting repository verifier, the secret audit, or any push — out of my
  write scope and assigned surface. No network, provider, model, protected/archive or real media was
  used; all fixtures are local synthetic ISO-BMFF built by `fixturegen`.
- No pre-existing test was modified, skipped, xfailed or loosened, and no test file other than my
  owned gen2 module was touched. `plan.py`, `refinement.py`, `receipt.py`, `evidence.py`, `qc.py`,
  `scripts/**` and `schemas/gate3/edit_plan_revision.json` are untouched.

---

## 10. Changed paths (this lane)

| Path | Change |
| --- | --- |
| `schemas/gate3/refinement.json` | +3 additive optional properties (R-07.b) |
| `src/gate3/render_adapter.py` | A.6 placement-id resolution (v1) + adversarial-review repair (v2) |
| `tests/gate3/test_gen2_r4_tail_schema_conformance.py` | restored verbatim from `97df8c9`, then +143 lines of new regression tests (nothing removed/altered) |
| `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/G-D.md` | this memo |

---

# FOLLOW-UP: adversarial review repair

An independent adversarial review of the committed `render_adapter.py` (SHA `171d8fa`) found a **real
gap** in the v1 resolver. **I reproduced all three findings before changing anything**, confirmed them
as valid, and repaired them. Full admission control now gates the A.6 id seam.

## F-1. Reproduced findings (verbatim against `171d8fa`, before the repair)

```
PLACEMENT_RECORD_KWARGS = ('placement_records','resolved_placements','timeline_placements','placements')

=== FINDING 1: 'placements' kwarg aliases the id list -> id resolves to itself ===
  REFUSED: unrecognized placement shape
  _placement_record_id('p1') -> p1
  _timeline_segment('p1')    -> None

=== FINDING 2: A.7-INCOMPLETE fabricated record resolves and RENDERS ===
  *** RENDERED from a non-A.7 object ***
  segments: [{'placement_id': 'p1', 'timeline_start_ticks': 0, 'timeline_end_ticks': 1}]
  resolve_output_frame(0): {... 'timeline_interval': (0, 1), 'source_interval_ref': None ...}

=== FINDING 3: no plan cross-bind ===
  *** RENDERED with plan_id='SOME_OTHER_PLAN' plan_revision=99 contradicting plan PL/1 ***
  resolve_output_frame(0): {... 'timeline_interval': (0, 50), 'source_interval_ref': 'ref' ...}
```

**Verdict: CONFIRMED, all three.** Findings 2 and 3 are the serious ones — a caller could manufacture
a rendered timeline interval for an A.6 id the plan never pinned to it, and could render a record
belonging to a *different* plan. That is false render authority through the A.6 seam and it defeated
FR-15's attributable reverse mapping. The v1 resolver was a convenience projection, not admission.

## F-2. Repair (`src/gate3/render_adapter.py`)

1. **Keyword narrowed** — `PLACEMENT_RECORD_KWARGS=("placement_records","resolved_placements","timeline_placements")`.
   The ambiguous `"placements"` (the plan's own A.6 id list) is **removed**.
   **→ FINAL SUPPORTED KEYWORDS: `placement_records`, `resolved_placements`, `timeline_placements`.**
   This is the G-B handshake surface; all three were exercised in the positive controls.
2. **A.7 admission on resolution** — new `_a7_placement_record(record)` (with `_a7_field` for key/attribute
   symmetry) admits a record only when it carries the full A.7 identity: `placement_id`, `plan_id`,
   `source_interval_ref`, `editorial_decision_ref`, `track`, `mapping_artifact_ref` as **non-empty
   strings**; `plan_revision` and `order_index` as **exact ints via `isinstance(v,int) and not
   isinstance(v,bool)`**; exact-int ticks with `end > start`; and an **identifiable `timeline_domain`**
   (checked through `placement.py::timeline_domain_identity`, so an unidentifiable domain is refused).
   `_timeline_segment` now derives from that admission and returns `None` — hence the canonical
   `unrecognized placement shape` refusal — for anything else. A `TimelinePlacement` instance is
   accepted on the same terms via its attributes.
   New constants: `A7_STRING_REFS`, `A7_REQUIRED_FIELDS`.
3. **Plan cross-bind** — new `_plan_cross_bind(plan,identity)` requires the resolved record's `plan_id`
   and `plan_revision` to equal the plan record's, refusing contradictions
   (`resolved placement belongs to a different plan` / `... different plan revision`).
   **"Only when present" handling:** the comparison is applied **only when the plan record declares the
   key** (`plan.get("plan_id") is not None`). This is not a guess: the production record
   (`EditPlanRevision.to_record()`, plan.py:84) **always** emits `plan_id`/`plan_revision`, so the
   cross-bind is *always* active on the real chain. It is conditional purely so a partial plan record is
   not over-rejected on a key it legitimately omits; a *present* key with a wrong type is still refused
   (`plan record's plan_id must be a non-empty string` / `plan_revision must be an integer`).
   Pinned by `test_plan_identity_is_compared_only_when_the_plan_record_declares_it` and reported here
   as the instruction required.
4. **Import added:** `from gate3.placement import timeline_domain_identity` (FR-13/R-13 §9.1 domain identity).
   Nothing else in the module changed; `_checked_placement` (the inline dict-segment admission) is
   still untouched, so the frozen inline form behaves exactly as before.

### Repair evidence (direct probes)

| Probe | Result |
| --- | --- |
| `placements=<id list>` (F-1) | **REFUSED** `unrecognized placement shape` |
| minimal `{pid,start,end}` (F-2) | **REFUSED** `unrecognized placement shape` |
| each of 8 A.7 fields deleted in turn | **all REFUSED** `unrecognized placement shape` |
| `plan_id='OTHER'` vs plan `PL` (F-3) | **REFUSED** `resolved placement belongs to a different plan` |
| `plan_revision=99` vs plan `1` (F-3) | **REFUSED** `resolved placement belongs to a different plan revision` |
| `plan_revision=True` (bool trap) | **REFUSED** `unrecognized placement shape` |
| full A.7 mapping | **RENDERS** → `timeline_interval (0,50)`, `source_interval_ref 'ref'` |
| `TimelinePlacement` instance | **RENDERS** → same |
| `resolved_placements=` / `timeline_placements=` | **RENDER** → same (all 3 keywords work) |
| no records / unknown id / duplicate id | **REFUSED** (unchanged) |
| production scope / empty placements | **REFUSED** (unchanged) |
| inline dict-segment form | **RENDERS** (unchanged) |

## F-3. New permanent regressions (additive only)

Added `class R4BResolverAuthorityTests` (5 tests) to `tests/gate3/test_gen2_r4_tail_schema_conformance.py`,
plus module-level helper `_a7_mapping(...)` and `_RECORD_KWARGS`:

- `test_ambiguous_placements_keyword_is_refused_as_a_record_source` — F-1.
- `test_A7_incomplete_record_cannot_be_resolved_into_a_rendered_interval` — F-2, including the exact
  minimal object from the review **and** a sub-test deleting each of the 8 A.7 identity fields in turn.
- `test_record_contradicting_the_plan_identity_is_refused` — F-3, for both `plan_id` and `plan_revision`.
- `test_genuine_A7_record_and_placement_model_still_resolve` — **positive control** (full A.7 mapping
  *and* a real `TimelinePlacement`), so the repair cannot be gamed by blanket refusal.
- `test_plan_identity_is_compared_only_when_the_plan_record_declares_it` — documents the "only when
  present" cross-bind semantics above.

**Baseline integrity proven mechanically:** `diff` of the committed module against the frozen RED
baseline `97df8c9` (sha256 `f7d264054c4f014ec3afa622d4e3804e7a84ab9aba2b9915ad34b59f6f8b6d0b`) shows
**0 removed/changed lines** and 143 added lines — every existing assertion is intact, none weakened,
deleted or rewritten.

## F-4. Re-measurement after the repair

| Check | Result |
| --- | --- |
| gen2 module | `Ran 22 / FAILED (failures=1)` — 17 → 22 tests (5 new), same single residual |
| full suite | `Ran 508 / FAILED (failures=1, skipped=1)` (`503` → `508`, failures unchanged at 1) |
| static `--check schemas,blob,properties` | `[schemas] PASS / [blob] PASS / [properties] PASS / OVERALL: PASS` |

**Residual failure (unchanged, G-B-owned):** `test_real_chain_plan_with_L4_placement_records_conforms_to_A6`
asserts on `src/gate3/plan.py:84 to_record()` — forbidden to me. BLOCKED_ON(G-B).

**Broken pre-existing tests: NONE — proven.** All pinned modules re-run green after the repair:
`test_fr10_appendix_a_conformance` 58 OK, `test_schemas` 18 OK, `test_fr03_tail_state` 8 OK,
`test_fr15_full_chain` 17 OK, `test_render_roundtrip` 1 OK, `test_m3_end_to_end` 1 OK,
`test_fr11_plan_chain` 23 OK, `test_fr13_no_overlap_invariant` 10 OK. No (a)/(b) judgement needed.

**`schemas/gate3/edit_plan_revision.json` byte-identical** — sha256
`91b805a4939ef8d83910ba60c22ad33dc78855e6488b4f3942d8703108fc71fe` on both this head and the base
commit. `schemas/gate3/refinement.json` is unchanged by this follow-up.

## F-5. Updated NOT_OBSERVED / limits

- The v1 resolver's weakness was real and is now closed; I do **not** claim the resolver is proven
  complete against arbitrary adversarial input beyond the three reviewed findings and the controls
  recorded above. No fuzzing or exhaustive input-space enumeration was performed.
- `effective child model/reasoning identity` remains **NOT_OBSERVED** (no runtime/config/metadata
  surface exposed it to me).
- The §8 G-B interface is **amended** by F-2: pass records under `placement_records`,
  `resolved_placements`, or `timeline_placements` — **not** `placements` — and each record must be a
  full A.7 `timeline_placement` (mapping or `TimelinePlacement`) whose `plan_id`/`plan_revision` match
  the plan record. The §8 adjudication request on `test_fr11_plan_chain.py:231` still stands unchanged.
