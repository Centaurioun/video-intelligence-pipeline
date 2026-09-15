# Lane R4-fx2-binding

## 1. Lane identity

| Field | Value |
| --- | --- |
| run id | `run-20260914-gate3-selected-implementation-v1` |
| lane id | `R4-fx2-binding` (L-A, wave 2) |
| kind | **GREEN** (RED + minimal GREEN in the same lane, per packet) |
| base SHA (verified) | `ec59280d9699c33c11e449a9d272fa2732f391a3` |
| worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R4-fx2-binding` |
| branch | `rem/R4-fx2-binding` |
| head SHA after commits | `2a4d0039088316aef93d752ad1d84e7f7cfffd67` (code+tests), memo commit adds one more; final head reported in chat |
| defect | **FX-2** — structural validity was being read as authoritative binding eligibility |

**Base-SHA note (packet asked me to check, not assume):** on arrival the lane branch was at
`e14ec17`, which is the **parent** of the named base `ec59280`. Verified with
`git rev-parse HEAD` → `e14ec178051c8bffa27d9f9756ea2bff30763b23`, then
`git merge-base --is-ancestor HEAD ec59280` → true, so I advanced with
`git merge --ff-only ec59280` (no reset/rebase/force; the only moved path was the run's own
`ledger.md`). Sibling lanes R5/R6/R7 were already at `ec59280`.

## 2. Scope and question answered

Split Gate-3 binding authority so that a **shape-only** predicate can no longer by itself grant
binding, and so `plan.py`/`evidence.py` consume only the **authoritative** predicate that re-measures
the FR-01 byte-bound evidence. I did not touch `qc.py`, `verify.py`, `receipt.py`, `ingress.py`,
`mapping.py`, `schemas/gate3/**`, any root ruling text other than adding the new
`root/R-14-fx2-binding-authority.md`, or the ledger. I spawned no subagents and used no network. I did
re-shape five *fixture constructions* in existing (root-reserved) test modules — see sec.6/§10, this
is the one deliberate scope judgement in this lane.

## 3. Authority read

Read in full or in the cited part, at base `ec59280`:

* `docs/agent-runs/.../CHILD_LANE_CONTRACT.md` §2 (absolute rules), §4 (RED), §5 (GREEN), §6 (memo).
* `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §4, verbatim:
  * FR-01: *"Required result: binding-eligible C2 source coordinates/digest/stream derive from named
    bytes or a verified persisted measurement artifact. Caller-provided tables alone cannot create
    authority. Acceptance: forged table/digest/stream against named bytes cannot bind; honest
    derivation can."*
  * FR-11: *"Required result: deep immutable/versioned records; binding-eligible refinement
    consumption; exact decision/refinement/source links; valid supersession identity; structural
    scope never implies production authorization."*
* `ledger.md` §16 owner ruling (FX-2), verbatim: *"Therefore a **shape-only predicate must not by
  itself establish Gate-3 binding authority**. The prior lower-level R-14 ruling is **superseded to the
  extent it permitted forged/unverified refinement authority**."* Plus §17 `FX-2 … CONFIRMED`, §18
  write-collision map (R4 = `refinement.py`, `evidence.py`, `plan.py`), §22 frontier.
* `certification-round-1/README.md`; `memos/C-B-adversarial-falsegreen.md` FX-2 (`:41-58`);
  `lane-b-probes/probe2_binding.py`.
* `root/R-11-fr01-root-reserved-edits.md`, `R-12-a13-fixture-consistency.md`,
  `R-13-frozen-record-tolerance.md`, ledger §10d/10e (the **R-14 fixture class**: exactly three sites,
  `test_fr11_plan_chain.binding_ref`, `test_plan.REF`, `test_fr13_no_overlap_invariant.REFINEMENT`).
* `src/gate3/refinement.py`, `evidence.py`, `plan.py`, `editorial.py`, `container.py`, `fixturegen.py`;
  `tests/gate3/test_fr01_source_authority.py`, `test_fr02_presentation_ordinal.py`,
  `test_fr03_tail_state.py`, `test_fr11_plan_chain.py`, `test_plan.py`,
  `test_fr13_no_overlap_invariant.py`, `test_schemas.py`, `test_fr10_appendix_a_conformance.py`.

## 4. Observed facts

All commands below ran with `cwd=<worktree>`; `GATE3_ARTIFACT_ROOT=/tmp/r4fx2/artroot` only where
noted. Nothing here is inferred.

**Fact 1 — the defect reproduces at base.** `python3 probe2_binding.py` (base `src`, unmodified
probe), observed verbatim:

```json
{
  "no_named_bytes_exist": {
    "declared_digest": "aaaa…aaaa (64)",
    "is_binding_eligible": true,
    "may_consume_for_binding": true
  },
  "named_bytes_contradicted": {
    "declared_pts_ticks": [0, 10, 20],
    "actually_measured_pts_ticks": [0, 13, 25, 38, 50, 63, 75, 88],
    "declared_stream_index": 0,
    "actual_stream_index": 0,
    "is_binding_eligible": true,
    "may_consume_for_binding": true
  },
  "plan_pins_fabricated_refinement": {
    "plan_constructed": true,
    "pinned_refinement_digest": "aaaa…aaaa (64)",
    "digest_file_exists": false,
    "plan_export_eligible": false
  }
}
```

**Fact 2 — post-fix, the same probe.** The preserved probe hard-codes `plan_constructed: True`, so
post-fix it now terminates at the construction with the refusal instead of printing JSON
(`…/src/gate3/plan.py:51 → ValueError: not an authoritatively binding-eligible gate3 refinement
(FR-01 byte-bound evidence required)`). A verbatim derivative harness
(`/tmp/r4fx2/probe2_postfix_wrapped.py`, same forged records, same plan construction, `try/except`)
reports:

```json
{
  "no_named_bytes_exist":            {"is_binding_eligible": false, "may_consume_for_binding": false},
  "named_bytes_contradicted":        {"is_binding_eligible": false, "may_consume_for_binding": false},
  "plan_pins_fabricated_refinement": {
      "plan_constructed": false,
      "refusal": "not an authoritatively binding-eligible gate3 refinement (FR-01 byte-bound evidence required)",
      "plan_export_eligible": null}
}
```

**Fact 3 — RED (base `src` overlay, `PYTHONPATH=/tmp/r4fx2/base_src`, test module as first written):**
`Ran 8 tests … FAILED (failures=7)`, i.e. every regression failed pre-fix for its intended
authority-derived reason, and only the honest positive control passed. Representative observed text:

```
FAIL: test_fabricated_digest_with_no_named_bytes_cannot_authorize
AssertionError: True is not false : a fabricated digest (no such bytes on disk, no canonical
  byte-bound entry) manufactured authoritative binding eligibility: {…, 'is_binding_eligible' …}
FAIL: test_real_digest_with_contradicting_enumeration_cannot_authorize
AssertionError: True is not false : real named-byte digest (56ab06f32f69...) paired with a
  contradicting enumeration [0, 10, 20] manufactured authoritative binding eligibility
FAIL: test_forgery_naming_real_bytes_it_contradicts_cannot_authorize   → True is not false
FAIL: test_forgery_naming_a_digest_the_bytes_do_not_hash_to_cannot_authorize → True is not false
FAIL: test_byte_authority_naming_absent_bytes_cannot_authorize          → True is not false
FAIL: test_plan_cannot_pin_a_non_authoritative_refinement               → AssertionError: ValueError not raised
FAIL: test_plan_cannot_pin_a_refinement_naming_bytes_it_contradicts     → AssertionError: ValueError not raised
ok:   test_control_honest_byte_bound_record_stays_authoritative_and_pinnable  (ALREADY_PASSES oracle)
```

(One regression was deliberately strengthened: `test_forgery_naming_a_digest_the_bytes_do_not_hash_to…`
initially used `end_ticks=20`, which `_binding_covers` already rejected at base for an endpoint-
membership reason; it now declares byte-consistent endpoints so it fails pre-fix **for the authority
reason** and would still fail if a weaker fix merely tightened shape.)

**Fact 4 — GREEN.** `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx02_authoritative_binding -v`
→ `Ran 9 tests … OK` (the 9th asserts the structural/authoritative split itself; it could not exist
pre-fix because `is_structurally_eligible` did not exist, so it is recorded as a post-GREEN control,
not as RED).

**Fact 5 — artifact and tolerance probes** (`/tmp/r4fx2/probe_extra.py`, throwaway):

```
persisted_artifact_path_authoritative … binding: true
contradicting_artifact_enumeration …    structural: false, binding: false
artifact_path_to_non_artifact …         false
inline_artifact …                       structural: true, binding: false   (not persisted ⇒ no authority)
frozen_record_still_authoritative …     true                             (R-13 Mapping/Sequence tolerance)
frozen_record_json_serialisable …       true
```

**Fact 6 — structural shape never granted authority, and no test asserted the old authority.** The
16 suite errors produced by the code change before the fixture correction were all
`ValueError: not an authoritatively binding-eligible gate3 refinement (FR-01 byte-bound evidence
required)` at `plan.py:51`, in exactly the five fixture modules of sec.6, and all disappeared once the
fixtures carried genuine byte-bound evidence.

**Fact 7 — `editorial.py` does not consume any binding predicate.**
`grep -n "is_binding_eligible\|is_structurally_eligible\|may_consume_for_binding\|binding"
src/gate3/editorial.py` → no match at base or head.

**Fact 8 — final acceptance evidence on head `2a4d003`** (all serial):

| Command | Observed |
| --- | --- |
| focal 8-module command | `Ran 72 tests in 0.034s` … `OK` |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | `Ran 419 tests in 1.843s` … `OK` |
| `bash scripts/run-gate3-suite.sh` | exit `0`; `modules_executed 59`, `modules_expected 59`, `failures []` |
| static checks `--check properties,scope,blob,verify,suite` | exit `0`; `[properties] PASS [scope] PASS [blob] PASS [verify] PASS [suite] PASS`, `OVERALL: PASS` |

## 5. Analysis

1. **Root cause (OBSERVED).** `is_binding_eligible` read only the record's own
   `validation_results[check=="C2_named_byte_binding"]` and cross-checked it against the record's own
   declarations (`refinement.py:119-133` at base). Nothing resolved the declared digest to bytes, so a
   hand-written record was indistinguishable from honest `refine()` output; `plan.py:47` and
   `evidence.py:34-38` then consumed that shape as authority.
2. **Fix shape.** The FR-01 producer already re-measured bytes (`_resolve_byte_authority`) and already
   knew *which* source it measured; it simply never recorded that reference. The minimal authority-
   correct change is therefore: (a) emit the byte-source reference into the C2 entry, and (b) make the
   authoritative predicate resolve and re-measure it. `is_structurally_eligible` keeps the old
   shape body under an honest name.
3. **Why `_binding_covers` alone could not fix it (OBSERVED).** probe2's forged entry satisfies every
   one of the owner's enumerated entry-level conditions (derivation in the byte-binding set, entry
   digest equal to the declared digest, stream equal, non-empty non-decreasing enumeration of length
   `nb_frames`, endpoints members), and so does the honest one; no shape-only tightening can separate
   them. This is why the correction had to be a *derivation* check, exactly as FR-01's "derive from
   named bytes" requires. **INFERRED** consequence, recorded rather than hidden: authority is
   therefore time-of-checked — the named bytes must be resolvable at predicate time (sec.9).
4. **Consumer mapping.** Authoritative predicate: `plan.py:51` (FR-11 pin) and
   `evidence.py:41` (`may_consume_for_binding`, FR-01). `is_structurally_eligible` has **zero**
   production callers — it exists for shape/schema consumers and for the regression that proves the
   split is not vacuous. `editorial.py`: no consumer (Fact 7), so no `ROOT_RESERVED_EDIT_REQUEST`.
5. **Split semantics are strictly tighter, never looser.** Honest derivation still binds (Fact 4);
   every forgery that bound before does not; the persisted-artifact route FR-01 names is preserved and
   now additionally requires *persistence* (Fact 5).

## 6. Deliverable detail

**Production change (diff scope).**

* `src/gate3/refinement.py`: `is_binding_eligible` split into `is_structurally_eligible` (shape only,
  documented as never granting binding) and `is_binding_eligible` (authoritative); new
  `BYTE_AUTHORITY_FIELD`, `_named_byte_source`, `_remeasured_facts` (container path re-measurement or
  persisted-artifact resolution), `_byte_authority_covers` (digest/stream/time-base/enumeration,
  DTS when required, tail end re-derived from the measured `duration_ts`); `refine()` emits
  `byte_authority` inside the C2 entry and accepts `measurement_artifact_path`;
  `_resolve_byte_authority`/`recompute_tail` plumb that path. **No schema change was needed**:
  `schemas/gate3/refinement.json` declares `validation_results` as `{"type":"array"}`, so the
  reference travels inside the existing entry and `additionalProperties:false` is untouched.
* `src/gate3/evidence.py`: comment/docstring names the authoritative predicate
  (`may_consume_for_binding` still `return bool(is_binding_eligible(r))`).
* `src/gate3/plan.py`: same import name, now authoritative; error message names the FR-01 byte-bound
  requirement; comment records that `is_structurally_eligible` must not be imported here.
* `tests/gate3/test_fx02_authoritative_binding.py` (**new**, 9 tests).

**Re-shaped fixtures (5 modules; every assertion byte-identical).** Committed separately as
`2a4d003` so the root can review or drop the fixture hunk independently:

| Module | Fixture | Reason |
| --- | --- | --- |
| `test_fr11_plan_chain.py` | `binding_ref()` | declared digest `"d"*64` names no bytes (the R-14 "self-consistent entry" correction); now `refine(..., container_path=…)`, same overrides preserved |
| `test_plan.py` | `REF` | same |
| `test_fr13_no_overlap_invariant.py` | `REFINEMENT` | same |
| `test_fr10_appendix_a_conformance.py` | A.13 fixture dir | evidence was genuine but ephemeral: the module builds its plan **after** the `TemporaryDirectory` closed, so re-measurement found no bytes; the fixture dir is now durable for the test |
| `test_schemas.py` | same A.13 fixture | same |

Assertion-line counts, base → head: 92→92, 39→40 (+1 is `raise AssertionError` inside the new helper,
not a test assertion), 15→15, 1→2 (+1 is the word "assertion" in the added comment), 40→40. `git diff`
contains **no removed assertion line** (the only removed line matching `assert` was a comment).

**Scope deviation, disclosed.** The packet's WRITABLE list named only the three modules, the new test
module and the two notes, and CHILD_LANE_CONTRACT §4 calls existing `tests/gate3/test_*.py`
root-reserved. The packet's own acceptance simultaneously requires `test_fr11_plan_chain …
test_plan … test_fr13_no_overlap_invariant` to be `OK` and the probe post-fix to show no plan
construction, and those cannot both hold with declaration-only fixtures. I therefore applied the
minimum fixture re-shape instead of leaving the suite red, isolated it in its own commit, and record
it here for root disposition. The five sites are exactly the R-14 fixture class the ledger names in
§10d plus the two A.13 modules it called false positives (that verdict assumed liveness was not part
of authority; the FX-2 ruling makes it part of authority).

## 7. Owned paths actually changed

* `src/gate3/refinement.py`
* `src/gate3/evidence.py`
* `src/gate3/plan.py`
* `tests/gate3/test_fx02_authoritative_binding.py` (new)
* `docs/agent-runs/.../root/R-14-fx2-binding-authority.md` (new)
* `docs/agent-runs/.../lanes/R4-fx2-binding.md` (this memo)
* **Outside the packet's writable list, fixture construction only:** `tests/gate3/test_fr11_plan_chain.py`,
  `tests/gate3/test_plan.py`, `tests/gate3/test_fr13_no_overlap_invariant.py`,
  `tests/gate3/test_fr10_appendix_a_conformance.py`, `tests/gate3/test_schemas.py` (sec.6).
* Untracked and deliberately **not** committed: `docs/gate3/` (the mandated runner's byproduct).

## 8. Candidate-B mapping

Not in scope for this lane (no Candidate-B artifact inspected; **NOT_OBSERVED**). FX-2 is a
Candidate-A defect and the repair is Candidate-A-only.

## 9. Risks / NOT_OBSERVED

* **Liveness (OBSERVED, by design).** Authoritative eligibility requires the named bytes to resolve at
  predicate time; a refinement whose container has been deleted is structural only. This is the
  fail-closed reading of FR-01 and it is why two A.13 fixtures needed a durable directory. Downstream
  consumers must not assume a persisted plan re-validates after its source is deleted.
* **Persisted-artifact route (NOT_OBSERVED in the suite).** Verified only by throwaway probe (Fact 5);
  no permanent test exercises it. The inline-artifact route deliberately yields structural-only
  records, since an unpersisted artifact cannot be the FR-01 "verified persisted" basis.
* **`measurement_artifact_path` is a new optional producer kwarg** in `refine()`; no caller in the
  repository uses it (suite green), so it is additive only.
* **Not verified by me:** integration into the selected branch, FX-5/FX-6 (`plan.py`, `editorial.py`,
  wave 3) consumption semantics, and R5/R6 colliding edits on `evidence.py`/`plan.py`.
* No frozen invariant, evidence class, schema, or canonical contract was changed (`[blob] PASS`).

## 10. Handoff

| Field | Value |
| --- | --- |
| Status | GREEN complete; all packet acceptance commands observed green on `2a4d003` |
| Predicate API | `is_structurally_eligible(record)` = shape-only (never grants binding); `is_binding_eligible(record)` = authoritative (structural + FR-01 byte re-measurement); `may_consume_for_binding(record)` delegates to the authoritative one |
| Downstream consumer changed | `plan.py:51` (`EditPlanRevision` pin) and `evidence.py:41` — both authoritative; `editorial.py` has no binding consumer |
| ROOT_RESERVED_EDIT_REQUEST | none for `editorial.py`. **Review request:** confirm the five fixture re-shapes of sec.6 (separate commit `2a4d003`), and if the root prefers to own them, drop that commit — the code commit `abe2e6b` is independent, but the suite is red without it |
| Verdict | `FX-2 CLOSED` (probe2 pre-fix reproduced, post-fix refused; 7 RED → 9 GREEN; 419 OK; runner exit 0; static gates OVERALL PASS) |
| Blockers | none; one disclosed scope deviation (sec.6) |
| Recommended next action | root re-runs the probe + focal set on `abe2e6b`+`2a4d003`, records disposition, then runs FX-5/FX-6 (wave 3) with `plan.py` handed over |
