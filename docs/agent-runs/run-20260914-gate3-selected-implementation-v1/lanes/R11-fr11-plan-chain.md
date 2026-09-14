# Lane R11-fr11-plan-chain

## 1. Lane identity

| Item | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R11-fr11-plan-chain` |
| Kind | **RED** (tests only; no production/schema edits, no nested delegation, no network) |
| FR | FR-11 (MAJOR) — immutable/versioned plan chain and exact cross-links |
| Exact base SHA | `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` |
| Branch | `red/R11-fr11-plan-chain` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R11-fr11-plan-chain` |
| Head SHA after the RED-module commit | `3175cc5cb5887f5928e4f3967038b6c0d49fe9de` (contains `tests/gate3/test_fr11_plan_chain.py`) |
| Memo commit | the commit containing this memo; final lane HEAD (a memo cannot embed its own hash — recorded in the chat handoff) |
| Parent agent | `session-aaf916cd-3124-43f9-801f-f6ee3c6ea4b2` |

`git rev-parse HEAD` at start = `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`; working tree clean.
Blob hashes inspected (all read at the base SHA in this worktree; identical to L08's recorded blobs for the
four overlapping files):
`plan.py 337f51bebdf94a24ff610089012ef449a3f0431b`, `editorial.py df86c808738f3d9a7996e67bda221142db540291`,
`prerevision.py e429162eda952c57938c31c6923e1d6dea465991`,
`placement.py 73c630b9abeb95c08027cb82b5a931d47d4f2446`,
`refinement.py 9affa0e57ccbd96a0eba5c6ae7e0f9f51cb578a5`.

## 2. Scope and question answered

FR-11 as a RED lane: prove, with authority-derived failing tests, that plan/editorial/prerevision records are
not deeply immutable, that non-binding refinement shapes cross the plan boundary, that all four
decision/refinement/source cross-links are unvalidated, that supersession identity is unvalidated in both the
plan and the pre-revision path and absent from the digest, that a merely REAL-*scoped* structural plan reports
`export_eligible=True` (frozen-rule violation, R-02.h), and that the `PreRevisionRecord` producer signature
cannot express the normative A.13 construction (R-01.b/R-01.c). Only the FR-11 RED module and this memo were
written. I did not edit production code, schemas, or any root-reserved test module; I did not implement any
repair.

## 3. Authority read

Read at the base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`:

- `AGENTS.md`; `src/gate3/AGENTS.md`; `tests/gate3/AGENTS.md`; `schemas/gate3/AGENTS.md`.
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` (standing rules, §4 RED
  acceptance, §6 memo format).
- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` — §2 frozen invariants, §3 evidence classes,
  §4 FR-11, §5 Candidate-B matrix, §6 dependencies, §8 test discipline.
- `docs/agent-runs/.../lanes/L08-editorial-plan-relations.md` §6 RED designs 11a–11k (observed 17/19 failing).
- `docs/agent-runs/.../root/R-02-cross-fr-rulings.md` **R-02.h** (binds this lane), R-02.d.
- `docs/agent-runs/.../root/R-01-appendix-a13-baseline-probe.md` R-01.b/R-01.c.
- `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` §A.6 (implementation-plan
  lines 7946-7966) — the normative plan-revision shape; §A.13 (lines 8132-8406) via R-01's extraction.
- `schemas/gate3/edit_plan_revision.json`, `schemas/gate3/prerevision.json` (read-only, per R-03.2 not edited).

Binding sentences, quoted VERBATIM (all at the base SHA above):

- contract §2: *"synthetic human structural testing does not create real editorial authority"*;
- contract §2: *"no production eligibility from synthetic or merely REAL-scoped structural records"*;
- contract §4 FR-11 required result: *"deep immutable/versioned records; binding-eligible refinement
  consumption; exact decision/refinement/source links; valid supersession identity; structural scope never
  implies production authorization."*;
- contract §4 FR-11 acceptance: *"post-construction mutation cannot alter prior revision; mismatched
  links/supersession reject; no synthetic/REAL-scoped plan becomes production-export authorized."*;
- contract §6: *"FR-11 precedes FR-13."*;
- R-02.h: *"`export_eligible` must not be a function of `plan_scope` alone. It must additionally require an
  explicit production-authorization record that does not exist in the current schema/API."*;
- R-02.h.3: *"add the corresponding additive-optional property to `edit_plan_revision.json` under R-02.f.2 —
  **optional**, never a new `required` key"*;
- R-02.h.4: *"carry a RED that fails today for the observed reason, whose assertion text is the frozen-rule
  violation, and a positive control proving a plan WITH the authorization record may become
  export-eligible."*;
- R-01.b: *"`revision_resolution` has **no default**, yet `__post_init__` (line 8) *requires* it to equal
  `\"PENDING\"`"*; *"A.13's companion assertion (`RESOLVED` ⇒ `ValueError`) already holds, so the required
  change is exactly a defaulted field, not loosened validation."*;
- R-01.c: *"the fix is assigned to the **FR-11** writer (it owns `prerevision.py`)"*.
- Appendix A.13 (verbatim construction the signature defect denies):
  `PreRevisionRecord("pr1", occurrence_ref="drive://x")`.

## 4. Observed facts (base SHA, this worktree)

Command (canonical form, contract §3):

```
$ cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_fr11_plan_chain -v
Ran 23 tests in 0.004s
FAILED (failures=18, errors=1)
```

Full-suite command (contract §4 requirement):

```
$ cd <worktree> && PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 102 tests in 0.078s
FAILED (failures=18, errors=1, skipped=1)
```

Every failure/error header is in `tests.gate3.test_fr11_plan_chain`;
`... | grep -E '^(FAIL|ERROR):' | grep -v test_fr11_plan_chain | wc -l` → `0`. The pre-existing suite is
therefore **unaffected**: 102 − 23 = 79 tests, all green except the 1 pre-existing skip
(`test_suite_budget.py::test_persisted_evidence_if_present`), matching L08's observed 79-test base.

Code facts observed at the base SHA (read-only):
`src/gate3/plan.py:10` shallow-converts only top-level containers; `plan.py:13-18` checks only
`produced_by_gate3_refinement_attempt`, pins an `EditorialDecision`, and applies plan-scope principal rules —
no cross-link check and no call to `gate3.refinement.is_binding_eligible` (`refinement.py:65`); `plan.py:20-22`
`real_authority_eligible = plan_scope=="REAL"` / `export_eligible = real_authority_eligible`; `plan.py:24-26`
digest covers only `refinement_id`/`decision_id`/placements, omitting `supersedes`; `plan.py:28` emits
`list(...)`/`dict(...)` aliases; `plan.py:8,31` accept any `supersedes`; `prerevision.py:6` declares
`revision_resolution:str` with no default while `prerevision.py:8` requires it to be `"PENDING"`;
`prerevision.py:21-24` never compares `supersedes` with `record.record_id`; `prerevision.py:16-17` does not
require a non-empty `source_revision_id`.

Digest-mutation probes (scratch only, `/tmp`-style inline; nothing left in the repo):

```
# L08 vector (placements ["pl1", {"placement_id":"p2"}], then mutate refinement/decision/placement):
#   post-mutation digest reproduced LITERALLY from L08:
ba5c90e6f556dadc770f5914c7816e4120893d25912f954c87c9c42d4d76454e  (L08: ba5c90e6…)
#   pre-mutation digest in my exact setup: 671761a8e6760b1bee7af048d116cf14bf5ef921c6ed5194e13e19dd377077ad
#   (L08 reported 571a9c25… for its own plan body; the pre-fix value is plan-identity dependent and is
#    recorded as setup-dependent, NOT as a literal reproduction.)
```

## 5. Analysis

1. **Deep immutability (OBSERVED RED).** `frozen=True` is shallow. A caller-held placement dict element,
   refinement dict, or `EditorialDecision.options_considered` list remains aliased by the plan, and mutation
   after construction changes the emitted record and (for placement/refinement identity) the digest.
2. **`to_record()` aliasing (OBSERVED RED).** The returned record's `pinned_refinements` *mapping* is copied
   (injecting a new key does **not** leak — that sub-assertion ALREADY_PASSES), but its *values* and the
   `placements` list *elements* are aliases: mutating the returned record mutates the live plan.
3. **Binding-eligible consumption (OBSERVED RED).** `plan.py:14` accepts a record whose
   `is_binding_eligible()` is `False` in all three shapes probed (flag-only; non-`MEASURED`/non-source-native;
   `source_frame` without retained enumeration).
4. **Exact cross-links (OBSERVED RED, all four).** Decision pinned under the wrong refinement key, refinement
   key↔`refinement_id` mismatch, decision decided on a future/nonexistent revision, and a refinement source
   revision absent from `source_revision_ids` all construct without error.
5. **Supersession identity (OBSERVED RED, four ways).** Arbitrary `supersedes` is accepted (no prior record
   consulted); the digest omits `supersedes`, so `"aaaa"`/`"bbbb"` chains share digest
   `b558799fba4e6aa086e248280d9c3ecfa057a9595a75df58ae407b83f658745b`; `resolve_prerevision` accepts a foreign
   `supersedes`; `ResolvedInterval` accepts an empty `source_revision_id`.
6. **Frozen-rule violation (OBSERVED RED, headline).** A REAL-scoped plan with a real human decision, no
   production-authorization record anywhere, reports `export_eligible=True` in the property and in
   `to_record()` — INFER: any consumer reading `to_record()["export_eligible"]` would treat a structural plan
   as production-export authorized, contradicting contract §2 and FR-11's "structural scope never implies
   production authorization".
7. **`PreRevisionRecord` signature (OBSERVED ERROR).** The normative A.13 construction raises
   `TypeError: PreRevisionRecord.__init__() missing 1 required positional argument: 'revision_resolution'`,
   byte-matching R-01's probe. The companion negative (`revision_resolution="RESOLVED"` ⇒ `ValueError`)
   ALREADY_PASSES and must stay that way (the fix is a default, not loosened validation).
8. **Schema state (INFER from read).** `schemas/gate3/edit_plan_revision.json` currently has no
   authorization property and `additionalProperties:false`, while Appendix A.6 already declares optional
   `producer_attempt_ref` / `policy_decision_ref`. Per R-02.f.1/R-02.h.3 the FR-11 GREEN owner (not this lane)
   adds the additive-optional property; this lane edits no schema (R-03.2).

## 6. Deliverable detail — RED designs and observed failures

Module: `tests/gate3/test_fr11_plan_chain.py` (new, 23 tests). Class `Fr11PlanChain`; per-test helpers
`binding_ref()`, `human_decision()`, `fixture_decision()`, `placement()`, `record_snapshot()`.
Result on the base SHA: **23 tests — 17 intended RED tests failing (18 failure entries; one test reports two
subTest failures), 5 ALREADY_PASSES, 1 required control whose assumed interface is absent (not counted as
RED evidence).**

| # | Test (L08 design) | Setup | Assertion | Observed failure (verbatim) |
| --- | --- | --- | --- | --- |
| 1 | `test_deep_immutability_placement_element_mutation_cannot_alter_prior_revision` (11a) | `placements=[{"placement_id":"p1"},{"placement_id":"p2","track":"V2"}]`; snapshot digest+record; then `placements[1]["placement_id"]="TAMPERED"` | `assertEqual(before_digest, plan.digest)` and `assertEqual(before_record, record_snapshot(plan))` | `AssertionError: '1f24a54f38e4ba2d4c1e38734260926818d4f552e1c390b878754ad3e145a61a' != 'd61bed5bf9af6da3a3bfb21686713612c6eb3df9a4dcf93e2ca47450e0e1c25a'` |
| 2 | `test_deep_immutability_refinement_dict_mutation_cannot_alter_prior_revision` (11a) | caller-held `binding_ref()`; mutate `evidence_class`, `time_domain`, `refinement_id` after construction | same pair | `AssertionError: 'c8057ee42e357627194b0b2da0e215946ca7e306ecb623af2cb369f1175c17b1' != 'ddc9c491afd71549ed07ab3f80c99c9eaeecef15a7c4207d34d5e855cb76e446'` |
| 3 | `test_deep_immutability_decision_options_mutation_cannot_alter_prior_revision` (11a) | caller-held `human_decision(options=["keep"])`; `options_considered.append("INJECTED_AFTER_CONSTRUCTION")` | `assertEqual(before_record, record_snapshot(plan))` | `AssertionError: '{"de[280 chars]keep"], …' != '{"de[280 chars]keep", "INJECTED_AFTER_CONSTRUCTION"], …'` |
| 4 | `test_to_record_does_not_alias_internal_state` (11b) | `rec=plan.to_record()`; mutate `rec["pinned_refinements"]["r"]["evidence_class"]`, inject `rec["pinned_refinements"]["injected"]`, mutate `rec["placements"][0]["placement_id"]` | three sub-assertions | 2 subTest failures: `'MEASURED' != 'VISUALLY_OBSERVED' : to_record() leaks the plan's internal refinement record to its caller`; `'p1' != 'TAMPERED' : to_record() leaks the plan's internal placement element`. The mapping-injection subTest ALREADY_PASSES (container copied). |
| 5 | `test_rejects_refinement_with_produced_flag_only` (11f shape 0) | `{"produced_by_gate3_refinement_attempt": True}` | `assertFalse(is_binding_eligible(ref))` then `assertRaises(ValueError)` on construction | `AssertionError: ValueError not raised` |
| 6 | `test_rejects_refinement_with_non_binding_evidence_class` (11f shape 1) | `evidence_class="EDITORIAL_INFERENCE"`, `time_domain="semantic_seconds"` | same | `AssertionError: ValueError not raised` |
| 7 | `test_rejects_source_frame_refinement_without_retained_enumeration` (11f shape 2) | `time_domain="source_frame"`, `method.retained_enumeration=False` | same | `AssertionError: ValueError not raised` |
| 8 | `test_rejects_decision_pinned_to_another_refinement` (11c) | key `"r"`, decision `decided_on_refinement="OTHER"` | `assertRaises(ValueError)` | `AssertionError: ValueError not raised` |
| 9 | `test_rejects_refinement_key_and_refinement_id_mismatch` (11d) | key `"r"`, `refinement_id="r2"` | `assertRaises(ValueError)` | `AssertionError: ValueError not raised` |
| 10 | `test_rejects_decision_decided_on_another_revision` (11c variant, L08 §4.1 P2) | `plan_revision=1`, decision `decided_on_revision=9` (future/nonexistent) | `assertRaises(ValueError)` | `AssertionError: ValueError not raised` |
| 11 | `test_rejects_refinement_source_revision_not_listed` (11e) | `source_revision_ids=("SOME_OTHER_REVISION",)`, `ref.source_revision_id="revA"` | `assertRaises(ValueError)` | `AssertionError: ValueError not raised` |
| 12 | `test_rejects_supersedes_that_names_no_prior_revision` (11h) | rev 2, `supersedes="ARBITRARY-NOT-A-PRIOR-DIGEST"`, no prior-revision evidence | `assertRaises(ValueError)` | `AssertionError: ValueError not raised` |
| 13 | `test_digest_covers_supersession_identity` (11i) | two otherwise identical rev-2 plans, `supersedes="aaaa"` vs `"bbbb"` | `assertNotEqual(first.digest, second.digest)` | `AssertionError: 'b558799fba4e6aa086e248280d9c3ecfa057a9595a75df58ae407b83f658745b' == 'b558799f…' : revision digest must cover supersession identity: two revisions with contradictory supersedes claims must not share a digest` |
| 14 | `test_resolve_prerevision_rejects_foreign_supersedes` (11j) | `PreRevisionRecord("REC-1","drive://occ/1","PENDING")`; `resolve_prerevision(rec, source_revision_id="revB", supersedes="NOT-REC-1", interval_ref="i1")` | `assertRaises(ValueError)` | `AssertionError: ValueError not raised` |
| 15 | `test_resolved_interval_requires_source_revision_id` (11k) | `ResolvedInterval("rev_x","","whatever","occ","i1")` | `assertRaises(ValueError)` | `AssertionError: ValueError not raised` |
| 16 | `test_real_scoped_structural_plan_is_not_export_authorized` (**11g + R-02.h headline**) | REAL scope, real human decision, no authorization reference | `assertFalse(plan.export_eligible)`; `assertFalse(plan.to_record()["export_eligible"])` | `AssertionError: True is not false : frozen-rule violation (contract §2): 'no production eligibility from synthetic or merely REAL-scoped structural records' — a REAL-scoped structural plan with no explicit production-authorization reference must NOT be export-eligible (plan.py:20-22 makes export_eligible == (plan_scope=='REAL'))` |
| 17 | `test_prerevision_record_defaults_to_pending_resolution` (R-01.b/R-01.c, A.13) | `PreRevisionRecord("pr1", occurrence_ref="drive://x")` | `assertEqual("PENDING", record.revision_resolution)` and record field | `ERROR … TypeError: PreRevisionRecord.__init__() missing 1 required positional argument: 'revision_resolution'` (matches R-01's baseline probe byte-for-byte) |

**ALREADY_PASSES (5; must stay green — reported, not counted as RED):**

| Test | Why it passes pre-fix | Why it must stay |
| --- | --- | --- |
| `test_to_record_does_not_alias_internal_state` subTest `alias='pinned_refinements mapping'` | `dict(self.pinned_refinements)` is a fresh mapping | GREEN must deep-copy values without regressing the container copy |
| `test_prerevision_record_rejects_explicit_resolved_resolution` | `__post_init__` already requires `PENDING` | R-01.b: the fix is a default, not loosened validation |
| `test_control_synthetic_fixture_plan_is_never_export_eligible` | `plan_scope != "REAL"` ⇒ False | contract §2 synthetic clause; R-02.h.5 |
| `test_control_real_authority_eligible_survives_export_tightening` | human decision + `fixture_scope=None` | R-02.h.2: keep `real_authority_eligible` distinct and True |
| `test_control_consistent_chain_constructs_and_digest_is_stable` | `new_revision` chains via `prev.digest`; digest repeated-read stable | prevents over-rejection of honest chains; FR-13 branches from this interface |
| `test_control_prerevision_resolution_naming_its_own_record_succeeds` | `supersedes == record_id` | prevents the tightened supersession rule from rejecting the honest path |

**Required control that cannot execute pre-fix (NOT RED, NOT ALREADY_PASSES):**
`test_control_plan_with_production_authorization_may_be_export_eligible` (R-02.h.4). Observed:

```
AssertionError: no production-authorization interface exists on EditPlanRevision, so an explicitly
authorized REAL plan cannot be constructed or shown export-eligible; assumed inputs:
production_authorization_ref, export_authorization_ref, policy_decision_ref
```

It is interface-probing (first candidate found on `EditPlanRevision` is used), so it becomes the
post-GREEN positive control without naming a frozen keyword; see §9 `INTERFACE_ASSUMED`.

Not covered / deliberately out of this lane's scope: the `to_record()` `placements.items.type=string`
schema mismatch with placement *objects* (L08 §4.3, `["$.placements[0]: expected ['string'], got
TimelinePlacement"]`) belongs to the FR-10/FR-13/FR-15 boundary; my immutability tests use placement *dicts*
and assert no schema conformance. FR-13's same-track no-overlap and plan↔placement identity are not asserted
here (FR-11 precedes FR-13 per contract §6).

## 7. Owned paths actually changed

- `tests/gate3/test_fr11_plan_chain.py` (new; the RED module)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R11-fr11-plan-chain.md` (this memo)

Exactly the two assigned writable paths. No production, schema, fixture, script, or root-reserved test file
was touched. No scratch file remains in the repo (probes were inline/stdin only).

## 8. Candidate-B mapping

FR-11: **REJECT (no B artifact)**. Contract §5 matrix and `FINAL_RECONCILIATION.79b8b526.md` record
"Candidate B contribution: none" for FR-11; L08 §8 found no B plan/editorial/prerevision artifact. The B M-8
mutation battery is TEST_ONLY (an ingress surface, `ingress.py`, FR-05-owned) and contributes nothing to this
module. No B code was ported; `src/gate3_challenger_b/**` and `tests/gate3_challenger_b/**` were not created
or read for authority.

## 9. Risks / NOT_OBSERVED

1. `INTERFACE_ASSUMED` — **production-authorization input.** Does not exist in the current API/schema. Assumed
   interface: an additive-optional plan-revision input named `production_authorization_ref` (alternatives
   accepted by the control: `export_authorization_ref`, or the A.6-declared `policy_decision_ref`), carried
   into `to_record()`, with `export_eligible is True` iff `plan_scope == "REAL"` **and** a non-fixture
   production-authorization reference is present. Record shape/wire format unfrozen; R-02.h.3 requires the
   GREEN owner to add it as an **optional** schema property (A.13 pins the required set). This lane asserts
   only the observable "no authorization ⇒ not export-eligible" plus the interface-probing control.
2. `INTERFACE_ASSUMED` — **prior-revision evidence for `supersedes`.** The RED asserts only
   `ValueError` for an arbitrary `supersedes` with no prior-revision evidence. Assumed GREEN interface: an
   explicit prior-revision argument (e.g. `prior_revision=prev`) whose `digest` must equal `supersedes` and
   whose identity must chain (`plan_id`, `plan_revision == prior+1`), supplied automatically by
   `new_revision`. If GREEN chooses a different shape, test 12's observable is unchanged but the positive
   control in `test_control_consistent_chain_constructs_and_digest_is_stable` must keep `new_revision` working.
3. `INTERFACE_ASSUMED` — **`decided_on_revision` semantics.** Test 10 uses `9` (a future/nonexistent revision
   of a rev-1 plan), which rejects under both plausible readings ("must equal `plan_revision`" or "must name
   an existing prior revision"); a value like `0` would not, and was not used.
4. NOT_OBSERVED: the GREEN repair itself; any runtime/E2E execution; the schema delta (owned by FR-10/FR-11
   GREEN, R-02.f.1/R-02.h.3); the `placements.items.type=string` mismatch; the exact FR-11/FR-13 shared
   `plan.py` hunk shape (FR-13 branches from the integrated FR-11 result).
5. NOT_OBSERVED: `pytest` is not installed; all evidence is `python3 -m unittest` (the repo harness, contract
   §3 form).
6. The lane HEAD SHA after the memo commit cannot be embedded in this memo (self-reference); §1 records the
   module commit SHA and the chat handoff reports the final memo commit.
7. Sub-second/frame-accurate values, real media, provider calls, and network were never used; no evidence
   class other than the repo's frozen tokens appears in the synthetic inputs.

## 10. Handoff

- **Status:** RED module authored, empirically RED at the base SHA, full suite otherwise unaffected.
- **Verdict:** FR-11 `STATIC_REPAIR_REQUIRED` — 17 intended RED tests fail for the authority-derived reasons;
  5 ALREADY_PASSES recorded; 1 required control blocked on the absent authorization interface (INTERFACE_ASSUMED).
- Base `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`; branch `red/R11-fr11-plan-chain`; paths:
  `tests/gate3/test_fr11_plan_chain.py`, `docs/agent-runs/.../lanes/R11-fr11-plan-chain.md`.
- **Recommended next action (root):** integrate this RED module, then spawn the FR-11 GREEN writer for
  `src/gate3/{plan,editorial,prerevision}.py` + the three FR-11-owned schemas (additive-optional only), with
  FR-13 serialized behind it (contract §6). GREEN must not weaken any test in this module, must keep
  `real_authority_eligible` distinct from `export_eligible`, and must not edit `schemas/gate3/*` beyond its
  R-02.f.1 ownership.
- **Blockers:** none for this lane.
