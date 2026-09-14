# Lane W4-fr11-plan-chain

## 1. Lane identity

| Item | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `W4-fr11-plan-chain` |
| Kind | **GREEN** (minimal production implementation; no test/schema edits, no nested delegation, no network) |
| FR | FR-11 (MAJOR) — immutable/versioned plan chain and exact cross-links |
| Exact base SHA | `f6b4df2638273bcf10140551573fd90b5110b0b9` (the RED freeze) |
| Branch | `green/W4-fr11-plan-chain` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/W4-fr11-plan-chain` |
| Code commit (head at static-check time) | `b9fe934e4e395548f6dd3067abc5bb565a513ed3` |
| Memo commit | the commit containing this memo (final lane HEAD; a memo cannot embed its own hash) |
| Parent agent | `session-aaf916cd-3124-43f9-801f-f6ee3c6ea4b2` |

Only `src/gate3/plan.py` and `src/gate3/prerevision.py` were changed; `src/gate3/editorial.py` was in
the assigned writable set but required **no** edit (see §5.1). No test, schema, script, fixture or
root-reserved file was touched. The RED module `tests/gate3/test_fr11_plan_chain.py` was not modified
(blob unchanged from the freeze).

## 2. Scope and question answered

Implement the FR-11 half of the RED freeze as a minimal GREEN in the three assigned production files:
deep immutability of plan/editorial/prerevision records, binding-eligible refinement consumption, all
four exact decision/refinement/source cross-links, valid supersession identity (prior-digest equality,
digest coverage, `resolve_prerevision` identity, non-empty `ResolvedInterval.source_revision_id`), the
`export_eligible` frozen-rule repair using the A.6-declared `policy_decision_ref` (R-02.h/R-09.c), and
the `PreRevisionRecord.revision_resolution` default the normative Appendix A.13 construction requires
(R-01.b/R-01.c). I did not edit any test, any schema, `placement.py` (W11/FR-13, serialized after me)
or any other lane's file; I did not push, rebase, reset or clean; I did not weaken any assertion.

## 3. Authority read

Read at base SHA `f6b4df2638273bcf10140551573fd90b5110b0b9` (unless a document states its own SHA):

- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` (all;
  §2 absolute rules, §5 GREEN requirements, §6 memo format);
- `AGENTS.md`; `src/gate3/AGENTS.md`; `tests/gate3/AGENTS.md`;
- `tests/gate3/test_fr11_plan_chain.py` (all 378 lines — the specification, read-only);
- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §2, §3, §4 (FR-11), §6;
- `docs/agent-runs/.../root/R-02-cross-fr-rulings.md` §R-02.h (and R-02.f.1/.f.2 referenced by it);
- `docs/agent-runs/.../root/R-09-dispositions-r05-r11-r12-r14.md` §R-09.c;
- `docs/agent-runs/.../root/R-01-appendix-a13-baseline-probe.md` §R-01.b/§R-01.c;
- `docs/agent-runs/.../root/R-05-green-wave-schedule.md` (W4 ownership, `plan.py` W4→W11 edge);
- `docs/agent-runs/.../lanes/R11-fr11-plan-chain.md` (the proven-failure detail; read-only);
- `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` Appendix **A.6**
  (lines 7943-7966), **A.4** (~7898-7923), **A.2** (~7845-7860) — read only;
- `schemas/gate3/edit_plan_revision.json`, `schemas/gate3/prerevision.json` (read-only; W1's).

Binding sentences, quoted VERBATIM:

- contract §2: *"synthetic human structural testing does not create real editorial authority"*;
- contract §2: *"no production eligibility from synthetic or merely REAL-scoped structural records"*;
- contract §4 FR-11 required result: *"deep immutable/versioned records; binding-eligible refinement
  consumption; exact decision/refinement/source links; valid supersession identity; structural scope
  never implies production authorization."*;
- contract §4 FR-11 acceptance: *"post-construction mutation cannot alter prior revision; mismatched
  links/supersession reject; no synthetic/REAL-scoped plan becomes production-export authorized."*;
- contract §6: *"FR-11 precedes FR-13."*; *"FR-10 must reflect repaired record shapes from
  FR-03/04/06/08/11/14."*;
- R-02.h: *"`export_eligible` must not be a function of `plan_scope` alone. It must additionally
  require an explicit production-authorization record that does not exist in the current schema/API."*;
- R-02.h.2: *"keep `real_authority_eligible` distinct from `export_eligible` (a real human decision may
  make a plan real-authority-eligible without making it export-eligible)"*;
- R-09.c (ruling): *"the production-authorization surface is the **already-declared** optional
  `policy_decision_ref` on the plan revision (Appendix A.6)"*; the endorsed rule is *"`export_eligible`
  is True iff `plan_scope == \"REAL\"` and `policy_decision_ref` is present, non-empty, and resolves to
  a non-fixture authorization decision"*; *"if W4 finds A.6 does **not** declare `policy_decision_ref`,
  it raises a gap to the root instead of adding a property."*; R-09.c also endorses *"`supersedes` must
  equal a known prior revision digest (for `new_revision`, `prev.digest`), and the computed digest must
  **cover** `supersedes` so two different chains differ"* and *"`decided_on_revision` must name an
  existing revision."*;
- R-01.b: *"`revision_resolution` has **no default**, yet `__post_init__` (line 8) *requires* it to
  equal `\"PENDING\"`"* … *"the required change is exactly a defaulted field, not loosened
  validation."*; R-01.c: *"the fix is assigned to the **FR-11** writer (it owns `prerevision.py`)"*;
- Appendix A.6 verbatim property declarations: `"producer_attempt_ref": {"type":"string"},
  "policy_decision_ref": {"type":"string"}` — **A.6 does declare `policy_decision_ref`**, so R-09.c's
  gap condition does not apply and no schema property was invented;
- Appendix A.13 (verbatim construction): `PreRevisionRecord("pr1", occurrence_ref="drive://x")`.

## 4. Observed facts

All commands are the contract §3 canonical form from this worktree. `BASE` below is a pristine
`git archive f6b4df2638273bcf10140551573fd90b5110b0b9` extraction under `/tmp/w4base` (read-only
comparison tree; no repo worktree, branch or index was touched), used to separate my delta from the
pre-existing other-FR RED failures.

**Before (base tree, FR-11 module):**

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr11_plan_chain
Ran 23 tests in 0.003s
FAILED (failures=18, errors=1)
```

**After (this worktree, FR-11 module):**

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr11_plan_chain
Ran 23 tests in 0.001s
OK
```

**Adjacent legacy regressions** (`test_prerevision test_plan test_editorial test_m3_revision
test_m3_end_to_end`), base and head both:

```
Ran 8 tests in 0.014s
OK
```

Plus `tests.gate3.test_schemas` at head (schema projection of `to_record()` still validates):

```
Ran 11 tests in 0.014s
OK          # (test_schemas + the 8 adjacent legacy tests)
```

**Full suite** `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`:

```
base:  Ran 317 tests in 0.765s   FAILED (failures=191, errors=4, skipped=1)
head:  Ran 317 tests in 0.856s   FAILED (failures=173, errors=3, skipped=1)
```

The `skipped=1` is **environmental, not a property of my change**: it is
`test_suite_budget.T.test_persisted_evidence_if_present`, which skips only while no persisted runner
evidence exists. Each line above was captured before that tree had any `docs/gate3/` output; after
`scripts/run-gate3-suite.sh` has run, the same test executes and passes (`Ran 3 tests … OK` in both the
base extraction and this worktree) and the discover tail reads `FAILED (failures=173, errors=3)` for
head. Identical behaviour at base and head.

Per-module failure-entry counts, base → head (all other FR REDs unchanged):

| module | base | head |
| --- | --- | --- |
| test_fr01_source_authority | 5 | 5 |
| test_fr02_presentation_ordinal | 12 | 12 |
| test_fr03_tail_state | 5 | 5 |
| test_fr04_mapping_authority | 5 | 5 |
| test_fr05_ingress_constrained | 35 | 35 |
| test_fr06_verifier_attestation | 10 | 10 |
| test_fr07_receipt_claimability | 7 | 7 |
| test_fr08_run_manifest | 13 | 13 |
| test_fr09_resource_recovery | 12 | 12 |
| test_fr10_appendix_a_conformance | 34 | 34 |
| **test_fr11_plan_chain** | **19** | **0** |
| test_fr12_match_comparability | 10 | 10 |
| test_fr13_no_overlap_invariant | 6 | 6 |
| test_fr14_technical_qc_coverage | 11 | 11 |
| test_fr15_full_chain | 11 | 11 |

A set-difference of the raw `FAIL:`/`ERROR:` lines base vs head yields exactly one line on each side:
the FR-11 entries (base-only) and one FR-05 subTest line whose *label embeds an object `repr` address*
(`invocation_ref='<object object at 0x…>'`), i.e. a run-to-run label difference, **not** a new failure.
No test that passed on the base fails on my head.

**Deep-freeze probe** (scratch inline program, nothing left in the repo) — beyond the RED observables:

```
internal placement frozen: True
placement element write rejected: TypeError (deep-frozen)
nested method write rejected: TypeError (deep-frozen)
record mutation does not reach plan: True True
no policy ref -> export_eligible: False | real_authority_eligible: True
policy ref -> export_eligible: True
inherited chain: supersedes==prev.digest: True | export_eligible: True
synthetic + ref -> export_eligible: False
real + fixture ref -> export_eligible: False
digest covers supersedes: True
```

**Authoritative runner** `bash scripts/run-gate3-suite.sh` (exit code / wall clock):

```
head: exit 1   real 0m3.003s   (JSON complete_suite_wall_clock_seconds = 2.912)
      modules_executed 53 / modules_expected 53; 14 failing modules; test_fr11_plan_chain ABSENT
base: exit 1   modules_executed 53; 15 failing modules incl. test_fr11_plan_chain
      fixed modules (base-only) = ['test_fr11_plan_chain']; new failing modules = []
```

**Static checks** (required command, run after the code commit so `scope` sees the integrated paths):

```
$ PYTHONPATH=src python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py \
    --repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 --check scope,blob,schemas
[scope]   PASS   integrated paths checked: 2
[blob]    PASS   docs/architecture/CANONICAL_CONTRACTS.md blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
[schemas] PASS   all 12 schemas conform structurally to Appendix A
OVERALL: PASS   (exit 0)
```

**Appendix A.13 producer error changed reason.** At base,
`tests/gate3/test_fr10_appendix_a_conformance.TestSchemas.test_representative_RUNTIME_records_conform_to_their_schemas`
errors at its line 245 with
`TypeError: PreRevisionRecord.__init__() missing 1 required positional argument: 'revision_resolution'`.
At head that TypeError is gone (the field now defaults to `PENDING`), but the same test now errors at
its line 250:

```
File "tests/gate3/test_fr10_appendix_a_conformance.py", line 250, in test_representative_RUNTIME_records_conform_to_their_schemas
    edit_plan = EditPlanRevision(
File "src/gate3/plan.py", line 43, in __post_init__
    if ref.get("refinement_id")!=rid:raise ValueError("refinement key must equal refinement_id")
ValueError: refinement key must equal refinement_id
```

Cause (MEASURED): that test builds `pinned_refinements={"ref_1": dict(refinement)}` /
`pinned_decisions={"ref_1": decision}` where `refinement` comes from `gate3.refinement.refine(...)`.
I computed its identity directly: `refinement["refinement_id"] = 'ref_8f77b6cd6aacf13b'`, while the pin
key and `decision.decided_on_refinement` are the literal `"ref_1"`. The pin key is therefore **not**
the refinement's own id, which the FR-11 exact-link rule (RED test
`test_rejects_refinement_key_and_refinement_id_mismatch`) must reject. See §9 ROOT_RESERVED_EDIT_REQUEST
— I did not touch that root-reserved module. This is a genuine FR-11 → FR-10 shape edge, exactly the
direction contract §6 names (*"FR-10 must reflect repaired record shapes from … FR-11"*).

## 5. Analysis (per required result; OBSERVED unless labelled INFER)

1. **Deep immutability (OBSERVED GREEN).** `plan.py` now runs every incoming container through
   `_freeze()` (`__post_init__`): mappings become `MappingProxyType` of recursively frozen values,
   sequences become tuples, leaves are `copy.deepcopy`-ed. Caller-held placement dicts, refinement
   dicts and decision objects therefore share **no** mutable state with the plan (the pinned
   `EditorialDecision` is deep-copied, so appending to the caller's `options_considered` cannot reach
   it), and `to_record()` emits `_thaw()`-ed deep copies, so mutating the returned record cannot reach
   the plan. `editorial.py` needed **no** change: freezing `options_considered` into a tuple there
   would have made the RED's own caller-side `decision.options_considered.append(...)` raise
   `AttributeError` and would have broken the test rather than the aliasing; the plan-side deep copy
   is the correct fix and keeps the producer's public value a list (A.4 requires an array of strings).
2. **Binding-eligible consumption (OBSERVED GREEN).** The flag-only check
   (`plan.py` old line 14) is replaced by `gate3.refinement.is_binding_eligible(dict(ref))`, so the
   three non-binding shapes (flag-only; `EDITORIAL_INFERENCE`/`semantic_seconds`; `source_frame`
   without `method.retained_enumeration`) are rejected at plan construction, matching the function the
   RED asserts on directly.
3. **Exact cross-links (OBSERVED GREEN, all four).** For every pinned pair: the pin key must equal the
   refinement's own `refinement_id`; the pinned decision's `decided_on_refinement` must equal that
   same pin key; `decided_on_revision` must be in `1..plan_revision` ("an existing revision", R-09.c —
   a **range**, not equality, so FR-13's valid carried-forward control
   `test_new_revision_accepts_a_legal_revision`, decision on revision 1 pinned into revision 2, stays
   legal); and, when the plan declares a non-empty `source_revision_ids` and the refinement declares a
   `source_revision_id`, it must be listed. The two guards (non-empty list, declared source id) are
   deliberate anti-over-rejection: `tests/gate3/test_m3_end_to_end.py` and FR-15's
   `test_c2_chain_evidence_remains_synthetic` construct synthetic plans that omit
   `source_revision_ids`/`source_revision_id`, and those honest paths stay constructible. The RED's
   negative (`source_revision_ids=("SOME_OTHER_REVISION",)`, refinement source `"revA"`) still rejects.
4. **Supersession identity (OBSERVED GREEN).** `supersedes`, when present, must be a lowercase-hex
   digest **and** — when prior-revision evidence is supplied via the new constructor-only
   `prior_revision` input — must equal `prior_revision.digest`; `new_revision` passes `prior_revision=prev`,
   so `supersedes == prev.digest` is enforced on the honest path. The digest payload now covers
   `supersedes` (plus `plan_scope`), so two contradictory chains no longer collide. The digest-shape
   check is required to satisfy both RED observables at once: test
   `test_rejects_supersedes_that_names_no_prior_revision` supplies **no** prior revision and must
   reject `"ARBITRARY-NOT-A-PRIOR-DIGEST"`, while
   `test_digest_covers_supersession_identity` supplies **no** prior revision and must accept `"aaaa"`/
   `"bbbb"` so the two digests can be compared. A roundness check on the *string value* (digest-shaped
   hex vs free-form label) is the only discriminator present in the frozen tests; the digest is
   by construction sha256 lowercase hex, so requiring digest shape is a necessary condition of "names a
   prior revision digest". **INFER:** R-09.c's endorsed `prior_revision` equality is the substantive
   check; the shape check is the test-compatible anchor for the prior-less case. `resolve_prerevision`
   now requires `supersedes == record.record_id`, and `ResolvedInterval` rejects an empty
   `source_revision_id`; the RED's positive control (own-record `supersedes`) and
   `test_prerevision.py::test_successor` both stay green.
5. **Frozen-rule headline — `export_eligible` (OBSERVED GREEN).** Implemented exactly as R-09.c:
   `True` iff `plan_scope == "REAL"` **and** `policy_decision_ref` is a non-empty string that resolves
   to a non-fixture authorization decision. Resolution first consults the plan's own pinned decisions
   (`decision_id == policy_decision_ref` ⇒ its `real_authority_eligible` and `fixture_scope is None`);
   unresolvable references are admitted only when they are not fixture-marked
   (`fixture:`/`fixture://`/`SYNTHETIC_FIXTURE`). `real_authority_eligible` remains the separate
   `plan_scope == "REAL"` property. `policy_decision_ref` is the A.6-declared property name (verified
   in A.6 at plan lines 7943-7966 and in FR-10's own RED
   `test_A6_edit_plan_revision_admits_producer_and_policy_refs`), is emitted by `to_record()` only
   when set, and **no schema property was added** by me.
6. **`PreRevisionRecord` signature (OBSERVED GREEN).** `revision_resolution: str = "PENDING"`;
   `__post_init__` still rejects any other value, so `PreRevisionRecord("pr1", occurrence_ref="drive://x")`
   constructs and emits `"PENDING"`, while the explicit `"RESOLVED"` construction still raises
   `ValueError` (the RED's ALREADY_PASSES companion and FR-10's
   `test_producers_refuse_to_emit_a_record_their_own_schema_rejects`).
7. **Schema state (OBSERVED).** On-disk `schemas/gate3/edit_plan_revision.json` (W1's) does **not** yet
   list `policy_decision_ref`/`producer_attempt_ref` even though A.6 declares both; FR-10's RED
   `test_A6_edit_plan_revision_admits_producer_and_policy_refs` fails on that gap (pre-existing, count
   unchanged). Because my `to_record()` emits `policy_decision_ref` only when it is set, every
   currently-validating record stays schema-clean (verified by `test_schemas` at head). W1/W14 add the
   optional property per R-02.h.3/R-09.c; I raised no schema change.

## 6. Deliverable detail

**Changed:** `src/gate3/plan.py` (+50/−8), `src/gate3/prerevision.py` (+3/−2). Diff scope: the two
assigned production files only; no signature removals, no positional-argument changes (both new inputs
are appended keyword-with-default fields), no schema/test/script edits.

`plan.py`:
- added `_freeze()` / `_thaw()` recursive copy helpers and `_DIGEST_SHAPE`;
- `__post_init__` freezes `placements`, `source_revision_ids`, `derived_from_refs`,
  `pinned_refinements`, `pinned_decisions`; validates `supersedes` (shape + `prior_revision.digest`);
  per pinned pair calls `is_binding_eligible`, requires key == `refinement_id`, decision
  `decided_on_refinement` == key, `1 <= decided_on_revision <= plan_revision`, listed source revision
  (guarded), and keeps the existing plan-scope principal rules;
- `export_eligible` = REAL **and** non-fixture non-empty `policy_decision_ref` (R-02.h/R-09.c);
  `real_authority_eligible` unchanged and distinct;
- `digest` payload now covers `plan_scope` and `supersedes`;
- `to_record()` emits deep copies and carries `policy_decision_ref` when set;
- `new_revision()` threads `prior_revision=prev`, `supersedes=prev.digest`, and inherits
  `plan_scope`/`policy_decision_ref` (so an authorized plan chain stays authorized; an unauthorized one
  does not become authorized by branching).

`prerevision.py`:
- `PreRevisionRecord.revision_resolution` defaults to `"PENDING"` (R-01.b/R-01.c);
- `ResolvedInterval.__post_init__` rejects an empty `source_revision_id`;
- `resolve_prerevision` requires `supersedes == record.record_id`.

**Before/after evidence** (verbatim, §4): FR-11 module `FAILED (failures=18, errors=1)` → `OK`;
adjacent legacy `Ran 8 tests … OK` both sides; full suite `191F/4E` → `173F/3E` with only
`test_fr11_plan_chain` moving (19 → 0) and no new failing module; runner 15 → 14 failing modules;
static checks `OVERALL: PASS`.

Refactor step: the helpers `_freeze`/`_thaw` were extracted only after the module was green, and the
full module + legacy set were re-run green afterwards.

## 7. Owned paths actually changed

- `src/gate3/plan.py` (modified)
- `src/gate3/prerevision.py` (modified)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/W4-fr11-plan-chain.md` (this memo)

`src/gate3/editorial.py` was writable but deliberately unmodified (§5.1). Subset of the assigned
writable paths. Generated/untracked only: `docs/gate3/` (the authoritative runner's own output
directory, created by running the required acceptance command; `gate3_static_checks.py` classifies it
`is_generated` and it is not committed).

## 8. Candidate-B mapping

FR-11: **REJECT (no B artifact)** — same disposition as lane R11 (§8) and the contract §5 matrix:
Candidate B contributed nothing to plan/editorial/prerevision. No `src/gate3_challenger_b/**` or
`tests/gate3_challenger_b/**` path was created, read for authority, or referenced.

## 9. Risks / NOT_OBSERVED

1. **ROOT_RESERVED_EDIT_REQUEST — `tests/gate3/test_fr10_appendix_a_conformance.py:250` (A.13
   representative-runtime plan construction).** The FR-11 exact-link rule and that record shape are
   mutually exclusive: the test pins `refinement` under the literal key `"ref_1"` and sets
   `decision.decided_on_refinement="ref_1"`, while `refinement["refinement_id"]` is the derived
   `'ref_8f77b6cd6aacf13b'`. **Exact intended edit** (preserve every assertion; only align the pin key
   and the decision with the refinement's own id):
   ```python
   decision = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor",
                                refinement["refinement_id"], 1,
                                "ACCEPT", "structural conformance", ["keep"],
                                fixture_scope="SYNTHETIC_FIXTURE")
   edit_plan = EditPlanRevision(
       "PLAN_1", 1, placements=["p1"],
       pinned_refinements={refinement["refinement_id"]: dict(refinement)},
       pinned_decisions={refinement["refinement_id"]: decision},
       source_revision_ids=["rev1"], plan_scope="SYNTHETIC_FIXTURE").to_record()
   ```
   I did not apply it (root-reserved test). If the root instead rules the pin key is a free alias, the
   FR-11 RED test `test_rejects_refinement_key_and_refinement_id_mismatch` would have to be relaxed —
   which the contract forbids this lane from doing and which is not authority-derived; contract §6
   (*"FR-10 must reflect repaired record shapes from … FR-11"*) supports the edit above. The root's
   expectation that A.13's *single remaining error* disappears is **NOT_OBSERVED as satisfied**: the
   TypeError does disappear, but the same test then fails on this key conflict.
2. **NOT_OBSERVED — full-suite/runner exit 0.** Both exit 1 because 14 other FR RED modules are still
   red at this base (expected; listed in §4). My delta is failure-neutral except for making
   `test_fr11_plan_chain` green.
3. `INTERFACE_ASSUMED` (R11 §9.2, endorsed by R-09.c) — prior-revision evidence: implemented as the
   constructor-only `prior_revision` input (never emitted by `to_record()`, so A.6 stays closed);
   `new_revision` supplies it automatically. The prior-less digest-shape anchor is my inference
   described in §5.4; a root that prefers a different anchor can tune it without touching the tests.
4. `INTERFACE_ASSUMED` — `policy_decision_ref` resolution has no registry: a non-empty, non-fixture
   reference that matches no pinned decision is admitted. That is the minimum needed for R-02.h.4's
   positive control (`"auth://production/plan/P/1"`); tightening it to require a resolvable decision
   record would need new authority/schema and would fail the frozen control.
5. **Schema follow-up (W1/W14, not mine):** add A.6's `policy_decision_ref` (and `producer_attempt_ref`)
   as **optional** properties to `schemas/gate3/edit_plan_revision.json`; FR-10's
   `test_A6_edit_plan_revision_admits_producer_and_policy_refs` already demands it. My producer emits
   the exact A.6 name and never adds a `required` key.
6. **NOT_OBSERVED:** real media, network, provider calls, `pytest` (not installed); all evidence is
   `python3 -m unittest` / the repo runner. No real/synthetic evidence class other than the frozen
   tokens appears in any input I used.
7. The memo commit SHA cannot be embedded in this memo; §1 records the code commit and the chat
   handoff reports the final lane HEAD.

## 10. Handoff

- **Status:** GREEN implemented, committed on `green/W4-fr11-plan-chain`.
- **Verdict:** FR-11 **GREEN_LOCAL** — `tests/gate3/test_fr11_plan_chain` 23/23 (was 18F/1E);
  no new failures anywhere in the discover suite or the runner; static checks PASS; adjacent legacy
  regressions green. Blocked only on the root-reserved A.13 alignment in §9.1 for FR-10's acceptance.
- Base `f6b4df2638273bcf10140551573fd90b5110b0b9`; code commit
  `b9fe934e4e395548f6dd3067abc5bb565a513ed3`; memo commit = final lane HEAD.
- **Recommended next action (root):** apply the §9.1 edit to the FR-10 RED module (or rule the alias
  question), then let W1 add the optional `policy_decision_ref`/`producer_attempt_ref` schema
  properties, and unblock W11 (FR-13) from this integrated `plan.py` hunk per contract §6.
- **Blockers:** one root-reserved test edit request (§9.1); no other blocker.
