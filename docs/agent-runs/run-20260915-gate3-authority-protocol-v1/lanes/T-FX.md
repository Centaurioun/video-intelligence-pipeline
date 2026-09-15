# T-FX — Final bounded fixture re-authoring (test files only)

| Field | Value |
| --- | --- |
| Run id | `run-20260915-gate3-authority-protocol-v1` |
| Lane id | `T-FX` |
| Branch | `authority-lane/T-FX` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1-lanes/T-FX` |
| Base SHA | `9cba23084ca897874544890972a5b53941311605` |
| Problem-B commit | `1c64c99` — `test(gate3): declare the genuine MATCHED record's own evidence identity (Task 11 recompute-over-declaration)` |
| Problem-A commit | `1914b9d` — `test(gate3): re-author plan fixtures for the mandatory (refinement_id, evidence_digest) pin (Task 13 Step 5)` |
| Final HEAD | the tip of `authority-lane/T-FX` = the commit adding this memo; a file cannot contain its own commit SHA, so the exact value is reported in the lane handoff. Its parent is `1914b9d` (Problem A); `1914b9d`'s parent is `1c64c99` (Problem B) |
| Plan authority | **Global Constraints** (~15-45), **Task 13 Step 5** (~3009-3016), **Task 11** (~2428-2595) of `docs/superpowers/plans/2026-09-15-gate3-evidence-origin-authority-protocol-implementation.md` |
| Spec authority | §15.5/§15.6 (declared ≠ recomputed), §16 (plan pinning), §13.2 (closed enumerated QC support set) |

## 0. Status

`DONE`. The suite is green except for the two failures in `tests/gate3/test_fr15_full_chain.py`,
which is **root-reserved for Task 25** and outside this lane's write set. No assertion was deleted
or weakened; no `skipTest`/`@unittest.skip`/`expectedFailure`/`xfail` was added; no assertion-free
or always-passing guard was introduced. **No production, schema, contract, architecture/gate docs,
or runner script was touched** (verified: `git diff --name-only <base>..<head> -- src schemas
scripts docs/architecture docs/gates docs/superpowers tests/gate3/test_fr15_full_chain.py` is empty;
the seven changed paths are all inside the assigned write set).

## 1. Root causes (re-verified, not re-litigated)

* **Problem A (25 errors in the target set; 27 suite-wide incl. 2 in root-reserved `fr15`).**
  Task 13 / spec §16 made the plan pin a **pair** `(refinement_id, evidence_digest)`.
  `EditPlanRevision.__post_init__` (`src/gate3/plan.py:101-108`) now raises
  `ValueError: an authority-pinned refinement requires a pinned evidence_digest` whenever
  `pinned_refinements` is non-empty and no matching `pinned_evidence_digests` entry is declared.
  Verified verbatim:
  ```
    File "<string>", line 15, in __init__
    File ".../src/gate3/plan.py", line 106, in __post_init__
      raise ValueError("an authority-pinned refinement requires a pinned evidence_digest")
  ValueError: an authority-pinned refinement requires a pinned evidence_digest
  ```
* **Problem B (1 failure).** `may_consume_for_binding_origin` (`src/gate3/qc.py:43-83`) now
  **recomputes** the consumed item's evidence identity from its own projection and treats a
  declared `evidence_digest` as a *check*, not an assertion (spec §15.5/§15.6). The control's
  `genuine_matched = dict(p.r_a, evidence_class="MATCHED", ...)` inherited `p.r_a`'s
  **refinement** identity while switching to the **MATCHED** record kind, so the recomputation
  under `RECORD_KIND_MATCHED` disagreed with the inherited declaration and the item was refused.
  Verified: `r_a["evidence_digest"] == authority.evidence_digest(RECORD_KIND_REFINEMENT, r_a)`
  is `True`, i.e. the inherited value was a genuine *refinement* identity being used for a
  *MATCHED* record.

## 2. Problem B fix — `tests/gate3/test_gen2_r2_evidence_qc_identity.py`

Commit `1c64c99`.

| Item | Original construction | Re-authored construction |
| --- | --- | --- |
| Import | `from gate3.authority import ORIGIN_MATCH_RELATION, ORIGIN_NAMED_BYTES` | `from gate3.authority import (ORIGIN_MATCH_RELATION, ORIGIN_NAMED_BYTES, RECORD_KIND_MATCHED, evidence_digest)` |
| `test_honest_matched_support_still_passes` positive arm | `genuine_matched = dict(p.r_a, evidence_class="MATCHED", …, _origin_resolver=resolver, _admitted_mapping_digests={MATCH_ARTIFACT_DIGEST})` — inherited `evidence_digest` = `p.r_a`'s **refinement** identity | same dict, then, **after every field is set**: `genuine_matched["evidence_digest"] = evidence_digest(RECORD_KIND_MATCHED, genuine_matched)` |

The explicit declaration was chosen over deleting the inherited key, because it exercises the
declared-equals-recomputed check rather than bypassing it (`authority.evidence_digest` ignores
`_`-prefixed test-only keys, since `matched_support_evidence_projection` projects only
`_MATCHED_EVIDENCE_FIELDS`).

**Assertions preserved (both arms kept, neither weakened):**

1. `may_consume_for_pass(genuine_matched, p.att, source_content_digest=p.digest_a)` is `True`
   (genuine positive, same bytes).
2. `_report(p.att, p.ref, genuine_matched, digest=p.digest_a).status == "PASS"`.
3. R-9 relabel-only NEGATIVE arm **unchanged**:
   `relabel_only = dict(p.r_a, evidence_class="MATCHED")` →
   `may_consume_for_pass(...)` is `False` **and** `_report(...).status == "BLOCKED"`.
   (It still refuses for the same two independent reasons: its declared refinement identity
   ≠ the recomputed MATCHED identity, and it carries no attributable match artifact.)

**Other `evidence_class`-change site in the file (reported, not changed):**
`test_cross_source_matched_support_cannot_pass` builds
`matched_b = dict(p.r_b, evidence_class="MATCHED")` and asserts `BLOCKED`. That is already a
negative control for a *different* byte source; it remains refused (declared refinement identity
≠ recomputed MATCHED identity, and cross-source). No inherited-identity control in this file is
left unfixed; this is the only other site and it is a negative by design. All 14 tests in the
module pass.

## 3. Problem A — per-file re-authoring

Commit `1914b9d`. **Every pinned digest below was independently verified to be the authoritative
producer's genuine recomputation** — i.e. `record["evidence_digest"] ==
authority.evidence_digest(RECORD_KIND_REFINEMENT, record)` is `True` for each record used in a
pin. Records come from `gate3.refinement.refine`; the fixtures override only `refinement_id`
and/or `source_revision_id`, neither of which is in `_REFINEMENT_EVIDENCE_FIELDS`, so the
declared identity stays honest (checked explicitly for all six modules).

| File | Site | Original construction | Re-authored construction |
| --- | --- | --- | --- |
| `test_fr13_no_overlap_invariant.py` | `mk_plan(...)` | `EditPlanRevision(plan_id, plan_revision, placements, {"r": REFINEMENT}, {"r": human_decision()}, ["revA"], plan_scope="REAL", **kw)` | `kw.setdefault("pinned_evidence_digests", {"r": REFINEMENT["evidence_digest"]})` before the same call |
| `test_fr13_no_overlap_invariant.py` | `test_new_revision_rejects_overlapping_placements` | `new_revision(base, placements=…, pinned_refinements={"r": REFINEMENT}, pinned_decisions={"r": human_decision()})` | `…, pinned_evidence_digests={"r": REFINEMENT["evidence_digest"]})` |
| `test_fr13_no_overlap_invariant.py` | `test_new_revision_accepts_a_legal_revision` | same `new_revision(...)` without a pin | same, with `pinned_evidence_digests={"r": REFINEMENT["evidence_digest"]}` |
| `test_fx02_authoritative_binding.py` | `test_control_honest_byte_bound_record_stays_authoritative_and_pinnable` | `EditPlanRevision("PLAN_HONEST", 1, ["p1"], pinned_refinements={record["refinement_id"]: record}, …, plan_scope="SYNTHETIC_FIXTURE")` | added `pinned_evidence_digests={record["refinement_id"]: record["evidence_digest"]}` |
| `test_fx02_authoritative_binding.py` | `test_plan_cannot_pin_a_non_authoritative_refinement`; `test_plan_cannot_pin_a_refinement_naming_bytes_it_contradicts` | `EditPlanRevision("PLAN_ATTACK", 1, ["p1"], pinned_refinements={"ref_…": forged_record(...)}, …)` | **LEFT UNCHANGED BY DESIGN** — the `forged_record` forgery has no `evidence_digest` and must not become binding-eligible; `is_binding_eligible` refuses at `plan.py:73`, *before* the §16 pin check, so no pin is needed and no digest was fabricated. `assertRaises(ValueError)` preserved |
| `test_fx05_policy_decision_authority.py` | new `_pin(record)` helper | — | `return {record["refinement_id"]: record["evidence_digest"]}` |
| `test_fx05_policy_decision_authority.py` | `_plan(...)` | `{"r": self._byte_bound_refinement(directory)}` inline, no pin | `refinement = self._byte_bound_refinement(directory)`; `{"r": refinement}`; `pinned_evidence_digests=self._pin(refinement)` |
| `test_fx05_policy_decision_authority.py` | `test_ref_resolving_to_pinned_real_authority_decision_is_export_eligible` (`backed_plan`) | `EditPlanRevision("P", 1, list(plan.placements), plan.pinned_refinements, {…}, list(plan.source_revision_ids), None, [], "REAL", policy_decision_ref="r")` | added `pinned_evidence_digests=dict(plan.pinned_evidence_digests)` (carries the resolved plan's own pin forward) |
| `test_fx05_policy_decision_authority.py` | `test_synthetic_fixture_scope_is_never_export_eligible` | `{"r": self._byte_bound_refinement(d)}, {"r": decision}, … "SYNTHETIC_FIXTURE", policy_decision_ref="r"` | hoisted `refinement = self._byte_bound_refinement(d)`; added `pinned_evidence_digests=self._pin(refinement)` |
| `test_fx06_principal_authority.py` | `build_plan(...)` | `refinements = {refinement_id: binding_ref(refinement_id=refinement_id)}`; no pin | `refinement = binding_ref(refinement_id=refinement_id)`; `refinements = {refinement_id: refinement}`; `pinned_evidence_digests={refinement_id: refinement["evidence_digest"]}` |
| `test_gen2_r4_tail_schema_conformance.py` | `R4BPlanPlacementConformance._plan(...)` | `EditPlanRevision("R4B_PLAN", 1, places, pinned_refinements={rid: dict(refinement)}, pinned_decisions={rid: decision}, source_revision_ids=["r4b-rev"], plan_scope="SYNTHETIC_FIXTURE")` | added `pinned_evidence_digests={refinement["refinement_id"]: refinement["evidence_digest"]}` |
| `test_gen2_r7_integration_seams.py` | `_fr15_render_and_qc(chain)` | `EditPlanRevision("R7_PLAN", 1, ["p1"], pinned_refinements={…: chain["refinement"]}, …, plan_scope="SYNTHETIC_FIXTURE")` | added `pinned_evidence_digests={chain["refinement"]["refinement_id"]: chain["refinement"]["evidence_digest"]}` |
| `test_gen2_r7_integration_seams.py` | `test_minor4_real_scope_rule_fires_on_a_genuinely_binding_refinement` | `EditPlanRevision("PLAN_R", 1, ["p1"], pinned_refinements={record["refinement_id"]: record}, …, plan_scope="REAL")` | added `pinned_evidence_digests={record["refinement_id"]: record["evidence_digest"]}` — **inert** for the assertion: the REAL-scope synthetic-principal rule raises first; the fixture now also carries an honest pin |
| `test_gen2_r7_integration_seams.py` | `test_minor4_frozen_case_is_masked_by_the_fr01_binding_gate` | `EditPlanRevision("PLAN_R", 1, ["p1"], pinned_refinements={"r1": self._bare_refinement()}, …, plan_scope="REAL")` | **LEFT UNCHANGED BY DESIGN** — `_bare_refinement()` is a declaration-only record with no `evidence_digest`; the control deliberately asserts the FR-01 gate message (`assertIn("FR-01 byte-bound evidence required", …)` and `assertNotIn("real plan requires real human", …)`). That refusal precedes the §16 pin check, so no pin is needed and no digest was fabricated |

### 3.1 Assertions preserved, per file

* `test_fr13_no_overlap_invariant.py` (10 tests): overlapping same-track plan rejected
  (`assertRaises`); helper-bypass path rejected (2 × `assertRaises`); cross-domain without numeric
  overlap rejected; cross-domain with numeric overlap rejected; distinct domain ids rejected;
  half-open adjacency accepted (`["p1","p2"]` ids); different tracks may overlap
  (`["V1","V2"]`); helper still detects genuine overlap; `new_revision` rejects overlap; legal
  revision accepted with `plan_revision == 2` **and** `base.digest == rev.supersedes`.
  The revision-digest assertion is unaffected: `EditPlanRevision.digest` already projects
  `(refinement_id, evidence_digest)` from `pinned_refinements`, and the new pin map does not enter
  the digest preimage. No plan digest changed value.
* `test_fx02_authoritative_binding.py`: honest record stays `is_binding_eligible` and
  `may_consume_for_binding`; plan constructs; `export_eligible is False`;
  `real_authority_eligible is False`; all five forgery/`assert_cannot_authorize` negatives and the
  structural-surface control unchanged.
* `test_fx05_policy_decision_authority.py`: all three dangling refs each assert
  `export_eligible is False` **and** `to_record()["export_eligible"] is False`; all five
  fixture-prefixed refs refused; `decision_id` is not a resolution key; the re-shaped positive
  control keeps every resolution assertion (`pinned_decisions.get("r")` is an
  `EditorialDecision`, `real_authority_eligible` True, `principal_authority_evidence is None`,
  `export_eligible`/`to_record()["export_eligible"]` False,
  `export_plan_structurally_valid`/`to_record()[…]` True, and `backed_plan` structurally valid
  **and** export-eligible — the anti-hard-coding live-gate proof); REAL scope without a reference;
  SYNTHETIC_FIXTURE never export-eligible.
* `test_fx06_principal_authority.py`: fixture-addressed principal has no real authority;
  REAL-scope plan raises `ValueError` and the message is asserted to contain
  `"real plan requires real human"` (still true — `plan.py` evaluates the principal predicate
  *before* the §16 evidence-pin check inside the same loop); every fixture prefix ineligible at
  both levels; genuine non-fixture human stays real-authority and REAL-constructible;
  `fixture_scope` alone still denies; synthetic-human fixture decision stays valid for a
  SYNTHETIC_FIXTURE plan.
* `test_gen2_r4_tail_schema_conformance.py` (`R4BPlanPlacementConformance`, 7 tests): A.6
  string-placement plan validates; L4 records project to placement ids and the record validates;
  render consumer accepts the A.6 form (mapping hop, resolved interval `(0, 50)`, `placement_id`);
  render consumer still refuses an unresolvable placement; checked dict-segment form still
  accepted; A.6 element type not loosened (schema shape + offending-dict rejection + required-key
  set); FR-13 no-overlap not forfeited by the A.6 projection.
* `test_gen2_r7_integration_seams.py`: the Demo-1 full chain still reaches a positively claimable
  receipt (only the plan construction changed); MINOR-4 FR-01-gate attribution assertions
  (`assertIn`/`assertNotIn`) and the REAL-scope-rule message assertion both unchanged.

No site required re-deriving a plan digest or a record-equality value; no assertion had to be
re-shaped, and none was dropped.

## 4. Verbatim before / after test output

### 4.1 Before (base SHA `9cba230` — re-measured locally)

Target set (the seven assigned modules):

```
======================================================================
FAIL: test_honest_matched_support_still_passes (tests.gate3.test_gen2_r2_evidence_qc_identity.TestGen2R2ByteSourceIdentity.test_honest_matched_support_still_passes)
FR-14 positive: a MATCHED deterministic replayable support of the SAME bytes still PASSes.
----------------------------------------------------------------------
Traceback (most recent call last):
  File ".../tests/gate3/test_gen2_r2_evidence_qc_identity.py", line 429, in test_honest_matched_support_still_passes
    self.assertEqual(_report(p.att, p.ref, genuine_matched, digest=p.digest_a).status, "PASS")
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 'BLOCKED' != 'PASS'
- BLOCKED
+ PASS

======================================================================
ERROR: test_different_tracks_may_overlap (tests.gate3.test_fr13_no_overlap_invariant.Fr13NoOverlapInvariant.test_different_tracks_may_overlap)
----------------------------------------------------------------------
Traceback (most recent call last):
  ...
  File "<string>", line 15, in __init__
  File ".../src/gate3/plan.py", line 106, in __post_init__
    raise ValueError("an authority-pinned refinement requires a pinned evidence_digest")
ValueError: an authority-pinned refinement requires a pinned evidence_digest

----------------------------------------------------------------------
Ran 82 tests in 0.668s

FAILED (failures=1, errors=25, expected failures=2)
```

Root-reserved module:

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr15_full_chain
Ran 17 tests in 0.086s

FAILED (errors=2)
```

Full suite at the base SHA, as reported in the lane brief (85 = 25 target + 2 root-reserved +
… i.e. not re-run here to respect the "exactly once, at the end" instruction):

```
Ran 847 tests ... FAILED (failures=1, errors=27)
```

### 4.2 After (HEAD `1914b9d` + memo)

Batch 1 — the seven assigned modules, `-v` (the mandated command):

```
Ran 82 tests in 0.676s

OK (expected failures=2)
```

Batch 2 — the authority gate modules, `-v` (the mandated command):

```
Ran 34 tests in 0.005s

OK
```

Full suite, `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`
(the single permitted full discovery, as the integration proof):

```
Ran 847 tests in 5.007s

FAILED (errors=2, skipped=1, expected failures=2)
```

`(expected failures=2)` are the two pre-existing `@unittest.expectedFailure` controls in
`tests/gate3/test_gen2_r7_integration_seams.py` (lines 478 and 627); they were present at the
base SHA and were not added or touched by this lane. The `skipped=1` is the pre-existing
conditional skip in `tests/gate3/test_suite_budget.py::T::test_persisted_evidence_if_present`
(`'authoritative runner not executed in this workspace'`), also present at the base SHA and
outside this lane's write set.

## 5. Residual failure list (suite-wide, after this lane)

| Module | Test | Disposition |
| --- | --- | --- |
| `tests/gate3/test_fr15_full_chain.py` | `FullChainTests.test_c1_full_task36_chain_fixture_to_receipt` | **ROOT-RESERVED (Task 25)** — same §16 pin cause; not in this lane's write set |
| `tests/gate3/test_fr15_full_chain.py` | `FullChainTests.test_c2_chain_evidence_remains_synthetic` | **ROOT-RESERVED (Task 25)** — same §16 pin cause; not in this lane's write set |

No other module fails. No failure exists outside the root-reserved file.

## 6. Explicit statements

* **No assertion weakened or deleted.** No line containing `assert` was modified except in added
  explanatory comments; every failing module's assertions are byte-preserved.
* **No skip / expected-failure escape.** No `skipTest`, `@unittest.skip`, `expectedFailure`,
  `xfail`, assertion-free branch, or always-passing guard was added anywhere. The two
  `expectedFailure` markers and the one conditional `skipTest` in the suite are pre-existing and
  untouched.
* **No production code.** Zero files under `src/`, `schemas/`, `scripts/`,
  `docs/architecture/`, `docs/gates/`, or `docs/superpowers/` were modified.
* **No scope widening.** Only the seven assigned test files plus this memo were changed.
  `tests/gate3/test_fr15_full_chain.py` was not touched (read-only inspection only).
* **No fabricated digests.** Every pin added uses a digest taken from the authoritative producer
  (`gate3.refinement.refine`); each was independently verified as
  `record["evidence_digest"] == authority.evidence_digest(RECORD_KIND_REFINEMENT, record)`. The
  one non-producer record (the `fx02` `forged_record` forgery) was deliberately left unpinned so
  it remains non-binding-eligible, rather than being given a fabricated digest.
* **No blocker.**

## 7. Environment / commands

* Python 3.14 (`python3`), run from the lane worktree root with `PYTHONPATH=src`.
* `scripts/run-gate3-suite.sh` was **never** invoked. RT-01–RT-04 were **never** invoked.
* No network, provider, model, or cloud call was made. No dependency or lockfile change.
