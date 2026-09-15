# T-RS — Frozen-control re-shape sweep (test files only)

| Item | Value |
| --- | --- |
| Run id | `run-20260915-gate3-authority-protocol-v1` |
| Lane id | `T-RS` |
| Branch | `authority-lane/T-RS` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1-lanes/T-RS` |
| Base SHA (checked out) | `ea3d34219970aa800e0ab2f8885207c34a2aa91e` |
| Test re-shape HEAD (before memo commit) | `a851cf39f0c8aa484991e6b047cc2f147a1e6315` |
| Final HEAD | the memo commit itself (`docs/agent-runs/.../lanes/T-RS.md`); the tip of `authority-lane/T-RS` after the four commits below. The exact SHA cannot be embedded in the file it commits, and is reported in the lane handoff. |

**Task.** Re-shape three frozen controls that encode authority semantics the APPROVED architecture
deliberately retires, per Global Constraint 21: preserve every still-authority-correct assertion,
convert each retired expectation into an explicit documented negative control. Never delete,
weaken, `skip`, or mark `expectedFailure`.

**Authoritative inputs read (read-only).**
`docs/superpowers/plans/2026-09-15-gate3-evidence-origin-authority-protocol-implementation.md`
(Global Constraints 1–25), `docs/superpowers/specs/2026-09-15-gate3-evidence-origin-authority-protocol-design.md`
(§10 MATCHED / R-9, §14 T8 both-domain / R-6, §20.3 final naming ruling / B55, §20.4 M4),
`src/gate3/evidence.py` (`may_consume_for_pass`, `matched_support_authority`),
`src/gate3/refinement.py` (`is_structurally_eligible`, `_dts_evidence_ok`, `is_binding_eligible`),
`src/gate3/plan.py` (`export_plan_structurally_valid`, `export_eligible`),
`src/gate3/editorial.py` (`principal_authority_evidence`, `real_authority_eligible`).

**Scope.** Exactly three test files + this memo. No production code, no schema/contract/docs-architecture/
docs-gates/scripts edits, no lockfile, no new dependency, no network, no RT-01..RT-04.

---

## Summary of outcomes

| File | Control | Before | After | Assertion statements (base → head) |
| --- | --- | --- | --- | --- |
| `tests/gate3/test_gen2_r2_evidence_qc_identity.py` | `test_honest_matched_support_still_passes` | 1 FAIL | PASS | 49 → 51 |
| `tests/gate3/test_fx05_policy_decision_authority.py` | `test_ref_resolving_to_pinned_real_authority_decision_is_export_eligible` | 1 FAIL | PASS | 9 → 16 |
| `tests/gate3/test_fx02_authoritative_binding.py` | `test_structural_surface_remains_available_but_never_authorizes` | 1 FAIL | PASS | 20 → 20 |

Test-method counts are unchanged in all three modules (14, 6, 9). No test was deleted, renamed,
skipped or marked `expectedFailure`. No assertion was removed by any hunk; the only removals are
the retired positive expectations themselves, each replaced by a strictly stronger body.

---

## 1. `tests/gate3/test_gen2_r2_evidence_qc_identity.py` (Case 1 — R-9 / spec §10, `GEN2-BLK-1`)

Commit: `39504a3c91c8de7536538b0d2deab256d0f42a9c` —
`test(gate3): re-shape Gen-2 MATCHED relabel-only control under R-9 (GEN2-BLK-1)`

**Failure at base (verbatim).** `may_consume_for_pass(matched_a, ...)` returned `False` because the
arm was a pure relabel-only construction: a copy of the byte-bound `MEASURED` record with only
`evidence_class="MATCHED"` changed and no `subject_origins`, no `origin` (`match_relation`), no
`match_relation_ref`, no `mapping_artifact_ref`, no `mapping_evidence_digest`, no `subjects`, no
`relation` — exactly the exploit `src/gate3/evidence.py::matched_support_authority` retires.

**Original assertion (base):**

```python
            matched_a = dict(p.r_a, evidence_class="MATCHED")
            self.assertTrue(may_consume_for_pass(matched_a, p.att, source_content_digest=p.digest_a))
            self.assertEqual(_report(p.att, p.ref, matched_a, digest=p.digest_a).status, "PASS")
```

**Re-shaped assertion (head).** The control keeps its intent — an honest `MATCHED` deterministic
replayable support of the SAME bytes still PASSes — but the arm is now a *genuine* match, built with
the same field names and the same `_origin_resolver` / `_admitted_mapping_digests` convention as
`tests/gate3/test_gen3_matched_authority.py::genuine_matched`:

```python
            resolver = {
                (ORIGIN_NAMED_BYTES, p.o_a["path"]): p.digest_a,
                (ORIGIN_NAMED_BYTES, p.o_b["path"]): p.digest_b,
                (ORIGIN_MATCH_RELATION, "gen2-r2-match-a"): MATCH_ARTIFACT_DIGEST,
            }
            genuine_matched = dict(
                p.r_a,
                evidence_class="MATCHED",
                subject_origins=[
                    {"kind": ORIGIN_NAMED_BYTES, "ref": p.o_a["path"]},
                    {"kind": ORIGIN_NAMED_BYTES, "ref": p.o_b["path"]},
                ],
                origin={"kind": ORIGIN_MATCH_RELATION, "ref": "gen2-r2-match-a"},
                match_relation_ref="gen2-r2-match-a",
                mapping_artifact_ref="gen2-r2-mapping-artifact",
                mapping_evidence_digest=MATCH_ARTIFACT_DIGEST,
                subjects=[p.r_a["refinement_id"], p.r_b["refinement_id"]],
                relation="DUPLICATE",
                _origin_resolver=resolver,
                _admitted_mapping_digests={MATCH_ARTIFACT_DIGEST},
            )
            self.assertTrue(
                may_consume_for_pass(genuine_matched, p.att, source_content_digest=p.digest_a),
                "a genuinely attributable MATCHED support item over the SAME bytes must remain "
                "admissible for a technical PASS (FR-14 positive, R-9 re-shape)",
            )
            self.assertEqual(_report(p.att, p.ref, genuine_matched, digest=p.digest_a).status, "PASS")
```

**New negative regression added (the retained relabel-only construction):**

```python
            relabel_only = dict(p.r_a, evidence_class="MATCHED")
            self.assertFalse(
                may_consume_for_pass(relabel_only, p.att, source_content_digest=p.digest_a),
                "R-9 / spec §10 (GEN2-BLK-1): a byte-bound MEASURED record does not become "
                "authoritative MATCHED evidence by relabelling its evidence_class",
            )
            self.assertEqual(_report(p.att, p.ref, relabel_only, digest=p.digest_a).status, "BLOCKED")
```

**Assertions preserved verbatim in this module.** Every assertion in the other 13 controls of
`TestGen2R2ByteSourceIdentity` is byte-for-byte unchanged (`git diff` touches only the module
docstring, the new `MATCH_ARTIFACT_DIGEST` constant, the two new imports, and this one control).
Within the re-shaped control, the two preserved intents are: (a) the positive arm still asserts
`may_consume_for_pass(...) is True` for a MATCHED replayable support of the same bytes, and (b) the
positive arm still asserts `_report(...).status == "PASS"`. Additive-only: one negative predicate
assertion plus one negative report-status assertion.

**Verbatim before (base SHA, `PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r2_evidence_qc_identity -v`):**

```
======================================================================
FAIL: test_honest_matched_support_still_passes (tests.gate3.test_gen2_r2_evidence_qc_identity.TestGen2R2ByteSourceIdentity.test_honest_matched_support_still_passes)
FR-14 positive: a MATCHED deterministic replayable support of the SAME bytes still PASSes.
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1-lanes/T-RS/tests/gate3/test_gen2_r2_evidence_qc_identity.py", line 381, in test_honest_matched_support_still_passes
    self.assertTrue(may_consume_for_pass(matched_a, p.att, source_content_digest=p.digest_a))
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: False is not true

----------------------------------------------------------------------
Ran 14 tests in 0.370s

FAILED (failures=1)
```

**Verbatim after (HEAD, same command):**

```
test_honest_matched_support_still_passes (tests.gate3.test_gen2_r2_evidence_qc_identity.TestGen2R2ByteSourceIdentity.test_honest_matched_support_still_passes)
FR-14 positive: a MATCHED deterministic replayable support of the SAME bytes still PASSes. ... ok
----------------------------------------------------------------------
Ran 14 tests in 0.374s

OK
```

---

## 2. `tests/gate3/test_fx05_policy_decision_authority.py` (Case 3 — spec §20.3, closing `B55`)

Commit: `b851c887ccf59b49c854740dd7c788fe8e782e53` —
`test(gate3): re-shape FX-05 export-eligibility control under the owner naming ruling (B55)`

**Failure at base (verbatim).** `assertTrue(plan.export_eligible)` failed: under the FINAL naming
ruling `export_eligible` is ACTUAL production/export authority only, and at this maturity real-human
principal authority is `NOT_OBSERVED` (`EditorialDecision.principal_authority_evidence is None`), so
it is `False` for every synthetic/fixture/structural/merely-`REAL`-scoped plan
(`src/gate3/plan.py::export_eligible`).

**Original assertion (base):**

```python
            self.assertTrue(
                plan.export_eligible,
                "a REAL plan carrying a policy_decision_ref that resolves to a pinned, "
                "real-authority, non-fixture decision may be export-eligible")
            self.assertTrue(plan.to_record()["export_eligible"])
```

**Re-shaped assertion (head).** The control's real intent is preserved: the ref still RESOLVES to a
pinned decision; the plan remains STRUCTURALLY export-authorizable; and the tightening is proven NOT
to be a hard-coded `False` by demonstrating the live gate on the named capability boundary.

```python
            # -- resolution assertions preserved: the ref DOES resolve to the pinned decision. --
            decision = plan.pinned_decisions.get("r")
            self.assertIsInstance(decision, EditorialDecision)
            self.assertTrue(
                decision.real_authority_eligible,
                "the pinned decision is still a genuine, non-fixture real-authority decision")
            # -- B55: a bare principal declaration is not actual production/export authority. --
            self.assertIsNone(
                decision.principal_authority_evidence,
                "spec §20.4: no evidence-backed principal-attestation capability exists at this "
                "maturity, so a bare principal string/kind confers no production export authority")
            self.assertFalse(
                plan.export_eligible,
                "spec §20.3 / B55: export_eligible means ACTUAL production/export authority, and "
                "at this maturity it is False for every merely REAL-scoped plan — for the "
                "documented reason that decision.principal_authority_evidence is None")
            self.assertFalse(plan.to_record()["export_eligible"])
            # -- the structural property is the separate, genuinely true surface (§20.3). --
            self.assertTrue(
                plan.export_plan_structurally_valid,
                "the plan remains structurally export-authorizable: the tightening must not "
                "collapse structural validity into the authority projection (spec §20.3)")
            self.assertTrue(plan.to_record()["export_plan_structurally_valid"])
```

**New negative regression added (anti-hard-coding, R-15.b.6).** The negative expectation becomes the
`export_eligible is False` / `principal_authority_evidence is None` pair above; the *falsifiability*
regression is the demonstrable gate — supply the §20.4 capability on a local test double and the
honest export path is reachable again:

```python
            backed_plan = EditPlanRevision(
                "P", 1, list(plan.placements), plan.pinned_refinements,
                {"r": _EvidenceBackedPrincipalDecision(
                    "d", "human", "editor://principal/1", "r", 1, "ACCEPT",
                    "authority-derived rationale", ["keep"])},
                list(plan.source_revision_ids), None, [], "REAL", policy_decision_ref="r")
            self.assertTrue(backed_plan.export_plan_structurally_valid)
            self.assertTrue(
                backed_plan.export_eligible,
                "export_eligible must be gated on the named principal_authority_evidence "
                "capability boundary, not on a literal False: R-15.b.6 requires the honest path "
                "to stay falsifiable")
```

`_EvidenceBackedPrincipalDecision` is a **local test double only** (a plain subclass of
`EditorialDecision` overriding the read-only `principal_authority_evidence` property); no production
principal, registry or attestation subsystem is created or referenced.

**Assertions preserved verbatim in this module.** All 5 other controls are byte-for-byte unchanged:
`test_dangling_policy_decision_ref_is_not_export_eligible`,
`test_fixture_named_policy_decision_ref_is_not_export_eligible`,
`test_decision_id_is_not_a_resolution_key`,
`test_real_scope_without_any_reference_is_not_export_eligible`,
`test_synthetic_fixture_scope_is_never_export_eligible`. The re-shaped control's original
*resolution* assertions are preserved as a group (the ref must name the pinned key and resolve to
that pinned, `real_authority_eligible`, non-fixture decision); only the retired `B55` clause
`plan.export_eligible is True` is converted to an explicit documented negative, and both
`to_record()` projections remain asserted. Test-method count and the control's method name are
preserved (consistent with the T12 precedent of keeping the control's name and documenting the
supersession in the docstring). Module docstring updated to record the §20.3 supersession.

**Verbatim before:**

```
======================================================================
FAIL: test_ref_resolving_to_pinned_real_authority_decision_is_export_eligible (tests.gate3.test_fx05_policy_decision_authority.PolicyDecisionAuthorityT.test_ref_resolving_to_pinned_real_authority_decision_is_export_eligible)
An explicitly authorized REAL plan must still be export-eligible (R-15.b.6).
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1-lanes/T-RS/tests/gate3/test_fx05_policy_decision_authority.py", line 151, in test_ref_resolving_to_pinned_real_authority_decision_is_export_eligible
    self.assertTrue(
    ~~~~~~~~~~~~~~~^
        plan.export_eligible,
        ^^^^^^^^^^^^^^^^^^^^^
        "a REAL plan carrying a policy_decision_ref that resolves to a pinned, "
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        "real-authority, non-fixture decision may be export-eligible")
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: False is not true : a REAL plan carrying a policy_decision_ref that resolves to a pinned, real-authority, non-fixture decision may be export-eligible

----------------------------------------------------------------------
Ran 6 tests in 0.006s

FAILED (failures=1)
```

**Verbatim after:**

```
test_ref_resolving_to_pinned_real_authority_decision_is_export_eligible (tests.gate3.test_fx05_policy_decision_authority.PolicyDecisionAuthorityT.test_ref_resolving_to_pinned_real_authority_decision_is_export_eligible)
RE-SHAPED under the owner's FINAL naming ruling (design spec §20.3, closing `B55`). ... ok
----------------------------------------------------------------------
Ran 6 tests in 0.006s

OK
```

---

## 3. `tests/gate3/test_fx02_authoritative_binding.py` (Case 4 — R-6 / spec §14 both-domain T8)

Commit: `a851cf39f0c8aa484991e6b047cc2f147a1e6315` —
`test(gate3): re-shape FX-02 structural-surface control under R-6 both-domain T8`

**Failure at base (verbatim).** `forged_record()` built a C2 entry without the reorder facts
(`has_b_frames`, `pts_equals_dts`, `dts_evidence_required`, `dts_ticks`). Task 6 (owner ruling R-6 /
spec §14) moved the structural T8 self-consistency predicate `_dts_evidence_ok(record)` out of the
`source_frame`-only branch of `is_structurally_eligible` so it now runs for BOTH binding domains,
and `_dts_evidence_ok` fails closed on absent/ill-typed reorder facts (pre-existing BLOCKER-2
discipline). The forgery was therefore no longer shape-complete, and the control's premise — that a
`source_pts` shape-only declaration needs no reorder facts — encoded the domain-limited reading of
T8 the owner ratified as incorrect.

**Original assertion (base):**

```python
        record = forged_record("ref_nobytes", FABRICATED_DIGEST, FORGED_PTS)
        self.assertTrue(
            is_structurally_eligible(record),
            "the split requires an explicitly structural surface for shape-only consumers; the "
            f"probe2 forgery is shape-complete and must be reported as such: {record!r}")
        self.assertFalse(
            is_binding_eligible(record),
            "the structural surface must never by itself establish binding authority")
```

**Re-shaped assertion (head).** The shared `forged_record()` C2 entry now declares the reorder facts
of the intra-only stream it claims, making the forgery genuinely shape-complete under the
both-domain rule. Both original assertions are preserved (messages clarified):

```python
    entry = {
        ...
        # Owner ruling R-6 (design spec §14, Task 6): the structural T8 self-consistency predicate
        # `_dts_evidence_ok` runs for BOTH binding domains and fails closed on absent/ill-typed
        # reorder facts (the pre-existing BLOCKER-2 discipline: absent facts cannot establish that
        # no DTS evidence is required).  A shape-complete forgery must therefore declare the
        # reorder facts of the intra-only stream it claims, so that `dts_evidence_required` is
        # honestly False and no `dts_ticks` are required.  Previously these facts were omitted,
        # which encoded the domain-limited reading of T8 in `is_structurally_eligible` that the
        # owner ratified as incorrect.
        "has_b_frames": 0,
        "pts_equals_dts": True,
        "dts_evidence_required": False,
    }
```

```python
        # re-shaped under owner ruling R-6: the previous fixture omitted the reorder facts,
        # encoding the domain-limited reading of T8 in `is_structurally_eligible`, which the owner
        # ratified as incorrect.
        record = forged_record("ref_nobytes", FABRICATED_DIGEST, FORGED_PTS)
        self.assertTrue(
            is_structurally_eligible(record),
            "the split requires an explicitly structural surface for shape-only consumers; the "
            f"probe2 forgery is shape-complete under the R-6 both-domain rule: {record!r}")
        self.assertFalse(
            is_binding_eligible(record),
            "the structural surface must never by itself establish binding authority: this forgery "
            "names no real bytes and its digest is fabricated")
```

`dts_ticks` is deliberately left absent: with the declared (and measured) intra-only facts,
`dts_evidence_required(has_b_frames=0, pts_equals_dts=True) is False`, and `_dts_evidence_ok`
returned `True` empirically (verified before landing, and by the module run below).

**New negative regression added.** None was needed for this control: the negative half
(`assertFalse(is_binding_eligible(record))`) was already present and is preserved; the re-shape only
makes the *positive structural* half honestly reachable. No assertion was added, removed, or
weakened in this file (20 → 20 assertion statements; the two message strings were adjusted for
accuracy). No control in this module deliberately relies on the reorder facts being ABSENT, so no
per-control local override was required.

**Shared-helper impact re-verified.** All 7 `forged_record()`-based controls plus the honest control
were re-run and still assert their ORIGINAL intent (table below); every forged record remains
non-binding because of its own named defect (no byte authority / absent bytes / fabricating digest /
contradicting enumeration), not because of missing reorder facts.

### Per-control intent table — `test_fx02_authoritative_binding.py` (9 controls)

| # | Control | Uses `forged_record` | Original intent | HEAD outcome | Intent preserved? |
| --- | --- | --- | --- | --- | --- |
| 1 | `test_fabricated_digest_with_no_named_bytes_cannot_authorize` | yes | fabricated `'a'*64`, no named bytes → no authority | `is_binding_eligible False`, `may_consume_for_binding False` | yes, unchanged |
| 2 | `test_real_digest_with_contradicting_enumeration_cannot_authorize` | yes | real digest + contradicting enumeration → no authority | `False`, `False` | yes, unchanged |
| 3 | `test_forgery_naming_real_bytes_it_contradicts_cannot_authorize` | yes (`container_path`) | naming the real path does not rescue a contradicting enumeration | `False`, `False` | yes, unchanged |
| 4 | `test_forgery_naming_a_digest_the_bytes_do_not_hash_to_cannot_authorize` | yes (`container_path`) | bytes named hash to a different digest → no authority | `False`, `False` | yes, unchanged |
| 5 | `test_byte_authority_naming_absent_bytes_cannot_authorize` | yes (`container_path` absent file) | named byte source does not exist → no authority | `False`, `False` | yes, unchanged |
| 6 | `test_plan_cannot_pin_a_non_authoritative_refinement` | yes | plan pin of fabricated refinement refused | `ValueError` raised | yes, unchanged |
| 7 | `test_plan_cannot_pin_a_refinement_naming_bytes_it_contradicts` | yes (`container_path`) | plan pin of contradiction refused | `ValueError` raised | yes, unchanged |
| 8 | `test_structural_surface_remains_available_but_never_authorizes` | yes | shape-only declaration reachable as structural, never authority | `is_structurally_eligible True`, `is_binding_eligible False` | **re-shaped (R-6)**; both assertions preserved |
| 9 | `test_control_honest_byte_bound_record_stays_authoritative_and_pinnable` | no (honest `refine`) | genuine named-byte derivation stays authoritative & pinnable | `is_binding_eligible True`, `may_consume_for_binding True`, plan constructs, `export_eligible False` | yes, unchanged |

**Verbatim before:**

```
======================================================================
FAIL: test_structural_surface_remains_available_but_never_authorizes (tests.gate3.test_fx02_authoritative_binding.AuthoritativeBindingT.test_structural_surface_remains_available_but_never_authorizes)
A shape-only declaration must be *reachable* as structural and never as authority.
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1-lanes/T-RS/tests/gate3/test_fx02_authoritative_binding.py", line 207, in test_structural_surface_remains_available_but_never_authorizes
    self.assertTrue(
    ~~~~~~~~~~~~~~~^
        is_structurally_eligible(record),
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        "the split requires an explicitly structural surface for shape-only consumers; the "
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        f"probe2 forgery is shape-complete and must be reported as such: {record!r}")
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: False is not true : the split requires an explicitly structural surface for shape-only consumers; the probe2 forgery is shape-complete and must be reported as such: {'refinement_id': 'ref_nobytes', 'attempt_id': 'forged-attempt', 'source_revision_id': 'rev-forged', 'source_content_digest': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'stream_index': 0, 'evidence_class': 'MEASURED', 'time_domain': 'source_pts', 'precision': 'source-pts', 'start_ticks': 0, 'end_ticks': 20, 'endpoint_semantics': 'half_open', 'end_is_stream_tail': False, 'method': {'tool': {'name': 'attacker'}, 'derivation': 'pts_start_tick->pts_end_tick', 'retained_enumeration': True}, 'method_kind': 'deterministic', 'replay_availability': 'replayable', 'validation_results': [{'check': 'C2_named_byte_binding', 'derivation': 'named_bytes_remeasured', 'source_bytes_sha256': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'measured_stream_index': 0, 'media_timescale': 25, 'nb_frames': 3, 'pts_ticks': [0, 10, 20]}], 'uncertainty': [], 'produced_by_gate3_refinement_attempt': True}

----------------------------------------------------------------------
Ran 9 tests in 0.003s

FAILED (failures=1)
```

**Verbatim after:**

```
test_structural_surface_remains_available_but_never_authorizes (tests.gate3.test_fx02_authoritative_binding.AuthoritativeBindingT.test_structural_surface_remains_available_but_never_authorizes)
A shape-only declaration must be *reachable* as structural and never as authority. ... ok
----------------------------------------------------------------------
Ran 9 tests in 0.005s

OK
```

---

## 4. Mandated verification (run at HEAD `a851cf39f0c8aa484991e6b047cc2f147a1e6315`)

All four commands were run from the worktree root. Full `unittest discover` and
`scripts/run-gate3-suite.sh` were NOT run (forbidden in this lane).

**(1)** `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx02_authoritative_binding -v`

```
----------------------------------------------------------------------
Ran 9 tests in 0.004s

OK
```
exit 0.

**(2)** `PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r2_evidence_qc_identity -v`

```
----------------------------------------------------------------------
Ran 14 tests in 0.374s

OK
```
exit 0.

**(3)** `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx05_policy_decision_authority tests.gate3.test_fx06_principal_authority -v`

```
----------------------------------------------------------------------
Ran 12 tests in 0.012s

OK
```
exit 0.

**(4)** `PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_matched_authority tests.gate3.test_fr14_technical_qc_coverage tests.gate3.test_gen3_export_authority tests.gate3.test_fr11_plan_chain tests.gate3.test_editorial tests.gate3.test_fx02_authoritative_binding -v`

```
----------------------------------------------------------------------
Ran 67 tests in 0.378s

OK
```
exit 0.

Total: 9 + 14 + 12 + 67 = 102 test executions, 0 failures, 0 errors.

**Forbidden-token scan** over the three changed files:
`grep -nE "skipTest|expectedFailure|@unittest\.skip|xfail|pytest\.mark"` → `NONE`.

---

## 5. Scope and integrity statement

**No scope widening.** Only the four assigned paths were touched. `git status` at HEAD shows exactly
three modified files (the three test modules), all committed; the only other write is this memo.
`tests/gate3/test_gen2_r6_plan_chain_provenance.py` (lane T13) was NOT touched.

**No production code.** `src/`, `schemas/`, `scripts/`, `config/`, `docs/architecture/`,
`docs/gates/`, `docs/contracts/`, `requirements/` and the lockfile are unchanged. No new dependency,
no network, no provider/model/cloud call, no RT-01..RT-04 execution.

**No weakened assertion.** No assertion was deleted, relaxed, `skip`ped, `expectedFailure`d or
replaced by an assertion-free/always-passing guard. Every re-shape is additive or
strengthening-only: the retired expectation is either replaced by its explicit negation (Cases 1
and 3) or made honestly satisfiable by completing the fixture under the ratified rule (Case 4),
with all still-authority-correct assertions preserved. Assertion statements: 49→51, 9→16, 20→20.
Test-method counts: 14, 6, 9 (unchanged). All four mandated verification commands pass.

**Blockers.** None.
