# R6-planchain — RED verification (plan-chain integrity / FR-11 MAJOR-3)

| Field | Value |
| --- | --- |
| Lane id | `R6-planchain` (kind: RED verification, tests only) |
| Run | `run-20260914-gate3-selected-implementation-v1`, remediation generation 2 |
| Branch | `gen2/R6-planchain` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/lanes/R6-planchain` |
| Base SHA (exact) | `6a38c5522ccac6c385bbcd567aa08633c4d94f26` |
| Head SHA (content commit) | `e723e8197b0c956aa58c1d6c1a8a8bdb9832ac9e` (test+memo commit `gen2(r6): RED plan-chain provenance verification`) |
| Backfill commit | this follow-up commit (final lane HEAD; SHA reported in the parent handoff) |
| Verdict | **REPRODUCED** |

Environment check at lane start: `git rev-parse HEAD` = `6a38c5522ccac6c385bbcd567aa08633c4d94f26`,
`git status --short` empty. No network, no providers, no models, no real/protected media: the only
fixture is the in-repo synthetic generator `generate_fixture("cfr_4s_shape", …)`.

**Model-policy limitation (recorded honestly, `NOT_OBSERVED`):** the effective child model /
reasoning-effort identity is not observable from inside this lane's tool surface, so compliance with
AGENTS.md §21 ("Luna Medium") could not be verified by me. This is a policy-observation gap, not a
work-product blocker; the delegating parent owns the model-policy determination.

---

## 1. Verdict and exact minimal reproduction

**VERDICT: `REPRODUCED`.**

Defect anchor: `src/gate3/plan.py:53-54`

```python
53:            source_revision_id=ref.get("source_revision_id")
54:            if source_revision_id and self.source_revision_ids and source_revision_id not in self.source_revision_ids:raise ValueError("refinement source revision must be listed in source_revision_ids")
```

The `self.source_revision_ids and …` conjunct short-circuits when the plan's set is empty, and the
`source_revision_id and …` conjunct short-circuits when the refinement declares no usable id. Both
conjuncts convert a *missing link* into an *exempt link*.

Minimal reproduction (one authoritative `REAL` plan whose binding-eligible refinement declares
`source_revision_id="revA"`, listed set empty, plus the non-empty mismatch as the differential
control). Command and **verbatim** output:

```
$ PYTHONPATH=src python3 - <<'EOF'
import tempfile,shutil
from gate3.fixturegen import generate_fixture
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.editorial import EditorialDecision
from gate3.plan import EditPlanRevision
d=tempfile.mkdtemp(); nb=generate_fixture("cfr_4s_shape",d,out_name="b.mp4"); m=parse_iso_bmff_timing(nb["path"])
t=PtsTable(TimeBase(1,m["media_timescale"]),tuple(m["pts_ticks"]))
r=refine(t,(0,50),attempt_id="a",tool_identity={"name":"x","version":"0.1"},time_domain="source_pts",precision="source-pts",source_revision_id="revA",source_content_digest=nb["sha256"],stream_index=0,container_path=nb["path"])
dec=EditorialDecision("d","human","editor://principal/1",r["refinement_id"],1,"ACCEPT","why",["keep"])
p=EditPlanRevision("P",1,[{"placement_id":"p1","track":"V1"}],{r["refinement_id"]:r},{r["refinement_id"]:dec},source_revision_ids=[],plan_scope="REAL",policy_decision_ref=r["refinement_id"])
print("EMPTY LIST -> CONSTRUCTED  refinement.source_revision_id=%r  plan.source_revision_ids=%r  export_eligible=%r  record.export_eligible=%r"%(r["source_revision_id"],list(p.source_revision_ids),p.export_eligible,p.to_record()["export_eligible"]))
try:
    EditPlanRevision("P",1,[{"placement_id":"p1","track":"V1"}],{r["refinement_id"]:r},{r["refinement_id"]:dec},source_revision_ids=["revB"],plan_scope="REAL",policy_decision_ref=r["refinement_id"])
    print("NON-EMPTY MISMATCH -> CONSTRUCTED (unexpected)")
except ValueError as e:
    print("NON-EMPTY MISMATCH -> ValueError: %s"%e)
shutil.rmtree(d,ignore_errors=True)
EOF
EMPTY LIST -> CONSTRUCTED  refinement.source_revision_id='revA'  plan.source_revision_ids=[]  export_eligible=True  record.export_eligible=True
NON-EMPTY MISMATCH -> ValueError: refinement source revision must be listed in source_revision_ids
```

This is stronger than the adjudication's own reproduction (`ROOT_ADJUDICATION.md:271`, RC1-B B-12,
which used `plan_scope="SYNTHETIC_FIXTURE"`): here the bypass reaches a **`REAL`, production
`export_eligible=True`** plan whose emitted record also reports `export_eligible=True`, while the
pinned refinement's source revision is unlisted. The identical mismatch against the non-empty set
`["revB"]` raises `ValueError`. Differential confirmed at the exact base SHA.

---

## 2. Authority-precedence analysis (verbatim, with file:line)

Read: `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`, `ROOT_ADJUDICATION.md`,
`docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md`, `docs/INDEX.md`,
`docs/architecture/CANONICAL_CONTRACTS.md`, `docs/superpowers/plans/2026-09-14-gate3-selected-candidate-implementation.md`,
`schemas/gate3/edit_plan_revision.json`, `schemas/gate3/refinement.json`,
`schemas/gate3/prerevision.json`, `src/gate3/plan.py`, `src/gate3/prerevision.py`,
`src/gate3/refinement.py`, `src/gate3/editorial.py`.

**A. The required result and its acceptance are not scope-qualified.**
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:117`

> **Required result:** deep immutable/versioned records; binding-eligible refinement consumption;
> exact decision/refinement/source links; valid supersession identity; structural scope never
> implies production authorization.

`:118`

> **Acceptance:** post-construction mutation cannot alter prior revision; mismatched
> links/supersession reject; no synthetic/REAL-scoped plan becomes production-export authorized.

So "an unlisted source revision pinned by a plan" is a *mismatched link* → must reject.

**B. Non-authoritative scope is a recognised, distinct category — not a forbidden one.**
`…CONTRACT.md:39-40` (§2 frozen invariants)

> - synthetic human structural testing does not create real editorial authority;
> - no production eligibility from synthetic or merely REAL-scoped structural records.

This is the text that both (i) makes `REAL` the authoritative scope whose links must be exact, and
(ii) keeps synthetic structural records legal *as non-authoritative records*. `:297` of the
architecture proposal:

> | `L3 edit_plan_revision` (Gate-3-LOCAL) | immutable, versioned intent pinning source revisions,
> refined intervals and **live** decisions | a revision is a new record; N+1 supersedes |

**C. Every binding-eligible pinned refinement necessarily declares a resolved source revision.**
`docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md:158-162`

> **Unresolved-revision input is a distinct pre-revision record shape, not an interval.** An
> interval requires a `source_revision_id` (canonical §4), so an unresolved source is recorded as an
> occurrence ref plus `revision_resolution = PENDING` and **carries no interval**. When the revision
> is later resolved, that **supersedes** the pre-revision record with a new interval-bearing record
> (§1); refinement stays `BLOCKED` until then. An occurrence id must never occupy a
> `source_revision_id` slot.

`src/gate3/plan.py:49-51` pins only binding-eligible records:

> `for rid,ref in self.pinned_refinements.items(): … if not is_binding_eligible(dict(ref)):raise ValueError("not an authoritatively binding-eligible gate3 refinement (FR-01 byte-bound evidence required)")`

`schemas/gate3/refinement.json:4-5,8` lists `source_revision_id` among the **required** fields and
types it `{"type":"string"}`. Therefore the `if source_revision_id` short-circuit has **no
legitimate case to serve**: an unresolved source cannot be pinned, and a pinned binding record
always names its resolved source revision.

**D. The schema does NOT make the plan's array a required-non-empty array.** Exact schema text,
`schemas/gate3/edit_plan_revision.json:4-5,15`:

```json
"required": ["plan_id","plan_revision","digest","placements","pinned_refinements",
             "pinned_decisions","source_revision_ids","plan_scope"],
...
"source_revision_ids": {"type":"array","items":{"type":"string"}},
```

There is **no `minItems`** and no `minLength` on the items. The authority requirement is the *exact
link*, not mere non-emptiness: adding `minItems:1` (or a schema `minLength`) would be an
over-broad fix and would not by itself close the `""`/absent-declaration variants. The fix belongs
in `plan.py`'s cross-link validation.

**E. The legitimate empty-source state is the pre-revision record, not a plan.**
`schemas/gate3/prerevision.json` requires `record_id`, `occurrence_ref`, `revision_resolution:
const PENDING` and types `source_revision_id`/`interval` as `null`; `src/gate3/prerevision.py:6,8-9,11`:

> `class PreRevisionRecord: … source_revision_id:None=None …`
> `if not self.occurrence_ref or self.revision_resolution!="PENDING": raise ValueError("pre-revision record must be pending with occurrence ref")`
> `if self.interval is not None or self.source_revision_id is not None: raise ValueError("pre-revision record carries no interval or revision id")`
> `def refinement_eligible(self): return False`

and `src/gate3/prerevision.py:17,22` require a non-empty resolved id:

> `if not self.source_revision_id or self.revision_resolution!="RESOLVED" …: raise ValueError("invalid resolved interval")`
> `if not source_revision_id: raise ValueError("resolution must name source revision")`

**F. Adjudication finding.** `ROOT_ADJUDICATION.md:271`

> | MAJOR-3 | MAJOR | FR-11: `plan.py:53-54` short-circuits on an empty list, so
> `source_revision_ids=[]` pins a refinement whose `source_revision_id` is unlisted; the non-empty
> mismatch raises `ValueError`. | RC1-B F-11 / B-12 | harness re-execution |

and `:317`

> | FR-11 | MAJOR | MAJOR-3 (empty `source_revision_ids` admits an unlisted source) | **NOT_MET** (MAJOR) |

---

## 3. Determined semantic

**Reject-empty, conditioned on authoritative plan scope** (i.e. reject-only-for-authoritative-scope,
where "authoritative" is the already-frozen `REAL` scope; it is *not*
"allow-empty-but-then-unbinding", and it is *not* an unconditional reject).

1. For an authoritative plan — `plan_scope == "REAL"`, the only scope that can carry real editorial
   authority and the scope the frozen FR-11 negative
   `tests/gate3/test_fr11_plan_chain.py:290 test_rejects_refinement_source_revision_not_listed`
   already binds with a **non-empty** list — an empty/absent `source_revision_ids` must **not**
   satisfy the FR-11 exact source link. When a pinned binding-eligible refinement declares a source
   revision, that id must be present; emptiness is not an exemption (contract `:117-118`).
2. For a non-authoritative structural plan — `plan_scope == "SYNTHETIC_FIXTURE"` — the empty set is
   **admissible and must be preserved**: contract `:39-40` makes synthetic structural records a
   distinct non-authoritative category, and three frozen pre-FR-11 tests construct exactly this
   state (see §4). The empty set never makes such a plan authoritative or export-eligible.
3. The `if source_revision_id` conjunct must also go for `REAL`: an empty-string or absent declared
   id is an *occurrence-id-in-the-slot* state the architecture proposal forbids at `:162`, and
   `refinement.json` requires the field, so an authoritative plan must not consume it.
4. The schema is deliberately **not** the place to change this (no `minItems` — see §2.D).

Residual tension, stated explicitly: a *stricter* reading of contract `:117-118` would enforce the
link on **all** scopes. That reading is not what the frozen test surface encodes: an unconditional
reject breaks three green pre-FR-11 tests (empirically demonstrated in §6), so the
scope-conditioned reading is the one the authority-plus-frozen-surface precedence supports. If the
root prefers the stricter reading, the three collateral tests below must be re-authored by the
owning wave — which is a root-scope decision, not this RED lane's.

---

## 4. Legitimate empty-set states that MUST be preserved (exact list)

| # | State | Why authority allows it | Evidence |
| --- | --- | --- | --- |
| P1 | `PreRevisionRecord` with `source_revision_id=None`, `interval=None`, `revision_resolution="PENDING"` | Unresolved source is recorded as a pre-revision record that "carries no interval"; it is `refinement_eligible == False` and therefore can never reach a plan pin | arch. proposal `:158-162`; `schemas/gate3/prerevision.json`; `src/gate3/prerevision.py:6,8-9,11` |
| P2 | `SYNTHETIC_FIXTURE` structural plan with omitted/empty `source_revision_ids` | Contract `:39-40` makes synthetic structural records a distinct non-authoritative category; the plan is neither real-authority-eligible nor export-eligible. Required by the frozen tests `tests/gate3/test_plan.py:21`, `tests/gate3/test_m3_end_to_end.py:14`, `tests/gate3/test_fr15_full_chain.py::test_c2_chain_evidence_remains_synthetic` (~`:443-450`) | see §6 |
| P3 | `REAL` plan with a **listed** source revision and no `policy_decision_ref` (merely REAL-scoped structural) | Contract `:40`: "no production eligibility from merely REAL-scoped structural records" — constructible but never export-eligible | `tests/gate3/test_fx05_policy_decision_authority.py` |
| P4 | `source_revision_ids` that is a proper **superset** (`["revA","revZ"]`) or contains **duplicates** (`["revA","revA"]`) | Schema declares an array of strings with neither uniqueness nor equality to the refinement set; the requirement is containment | `schemas/gate3/edit_plan_revision.json:15`; control tests C6/C7 |
| P5 | `new_revision` inheriting the prior revision's source set | `src/gate3/plan.py:88` intentionally inherits; an honest successor must stay constructible | control test C9 |

Explicitly **not** legitimate (must reject): empty/absent/`None` set on a `REAL` plan; empty-string or
absent declared `source_revision_id` on a pinned refinement in a `REAL` plan; any blank,
whitespace-only, or mismatched entry.

---

## 5. Files created (exactly two; no other path touched)

- `tests/gate3/test_gen2_r6_plan_chain_provenance.py` (new; 18 tests = 7 intended RED + 11 controls)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/R6-planchain.md` (this memo)

`git status --short` after writing the test module shows only `?? tests/gate3/test_gen2_r6_plan_chain_provenance.py`.
No production file, schema, script, or pre-existing test was modified; nothing was skipped, xfailed,
weakened, or deleted.

---

## 6. Commands and verbatim observed output

### 6.1 The new module (RED)

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r6_plan_chain_provenance -v
…
Ran 18 tests in 0.004s

FAILED (failures=7)
```

The seven intended failures, verbatim excerpt:

```
FAIL: test_red_absent_source_revision_ids_defaults_to_the_empty_set (…R6RedAuthoritativeEmptySourceSet…)
AssertionError: ValueError not raised

FAIL: test_red_real_authority_eligible_plan_admitting_the_empty_set (…R6RedAuthoritativeEmptySourceSet…)
AssertionError: authoritative plan chains must reject an unlisted refinement source revision (contract §4 FR-11 :117-118); plan.py:53-54 admitted source_revision_ids=[] while pinning a refinement whose source_revision_id='revA' is unlisted (plan.real_authority_eligible=True, emitted source_revision_ids=[])

FAIL: test_red_real_export_eligible_plan_with_empty_source_revision_ids_cannot_pin_unlisted_source (…R6RedAuthoritativeEmptySourceSet…)
AssertionError: ValueError not raised

FAIL: test_red_real_plan_with_empty_source_revision_ids_cannot_pin_an_unlisted_source (…R6RedAuthoritativeEmptySourceSet…)
AssertionError: ValueError not raised

FAIL: test_red_real_plan_cannot_pin_a_refinement_with_an_empty_string_source_revision_id (…R6RedFalsySourceRevisionId…)
AssertionError: ValueError not raised

FAIL: test_red_real_plan_cannot_pin_a_refinement_without_a_declared_source_revision_id (…R6RedFalsySourceRevisionId…)
AssertionError: ValueError not raised

FAIL: test_red_real_plan_with_none_source_revision_ids_rejects (…R6RedFalsySourceRevisionId…)
AssertionError: ValueError not raised
```

All **11 `test_control_*` cases passed `ok` on the unfixed base**, including the P2 preservation
control `test_control_synthetic_fixture_structural_plan_may_omit_source_revision_ids`.

### 6.2 Adjacent plan-chain regressions (all green on base)

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr11_plan_chain tests.gate3.test_plan \
    tests.gate3.test_prerevision tests.gate3.test_editorial tests.gate3.test_fr13_no_overlap_invariant \
    tests.gate3.test_fx05_policy_decision_authority tests.gate3.test_fx06_principal_authority \
    tests.gate3.test_fx02_authoritative_binding tests.gate3.test_m3_end_to_end \
    tests.gate3.test_fr15_full_chain tests.gate3.test_fr10_appendix_a_conformance tests.gate3.test_schemas
Ran 154 tests in 0.506s

OK
```

### 6.3 Whole-suite discovery (honest baseline)

```
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 504 tests in 2.558s

FAILED (failures=7, skipped=1)
```

The only seven failures in the whole suite are this module's intended RED cases (name-matched in
§6.1); the one skip is pre-existing and unrelated.

### 6.4 Over-rejection risk of an *unconditional* fix (empirical)

The three frozen tests below omitting `source_revision_ids` were rebuilt exactly and evaluated
against the two candidate predicates:

```
test_plan.py:21:               scope=SYNTHETIC_FIXTURE sources=[] ref_src=['rev']      | unconditional-rule-would-REJECT=True | REAL-only-rule-would-REJECT=False
test_m3_end_to_end.py:14:      scope=SYNTHETIC_FIXTURE sources=[] ref_src=['rev']      | unconditional-rule-would-REJECT=True | REAL-only-rule-would-REJECT=False
test_fr15_full_chain.py:445:   scope=SYNTHETIC_FIXTURE sources=[] ref_src=['fr15_rev'] | unconditional-rule-would-REJECT=True | REAL-only-rule-would-REJECT=False
```

---

## 7. Adversarial variants — result and required disposition

Observed on the base SHA (both scopes tested; `REAL` shown for the authoritative disposition):

| # | Variant | Base-SHA result (`REAL`) | Required disposition | Test |
| --- | --- | --- | --- | --- |
| V1 | `source_revision_ids=[]` (`ref.source_revision_id="revA"`) | **CONSTRUCTED**, `export_eligible=True` | MUST REJECT | RED-1/RED-2/RED-3 |
| V2 | argument omitted (default `[]`) | **CONSTRUCTED** | MUST REJECT | RED-4 |
| V3 | `source_revision_ids=None` | **CONSTRUCTED** (internal set `None`; `to_record()`/`digest` then raise `TypeError` on `list(None)`) | MUST REJECT (schema requires an array) | RED-7 |
| V4 | `source_revision_ids=[""]` | `ValueError` already | preserve (already correct) | C4 |
| V5 | `source_revision_ids=["   "]` (whitespace only) | `ValueError` already | preserve (already correct) | C4 |
| V6 | `source_revision_ids=["revA"]` (listed) | CONSTRUCTED | PRESERVE | C1/C3 |
| V7 | `source_revision_ids=["revA","revA"]` (id duplicated) | CONSTRUCTED | PRESERVE (no uniqueness rule) | C6 |
| V8 | `source_revision_ids=["revA","revZ"]` (superset) | CONSTRUCTED | PRESERVE (containment, not equality) | C6 |
| V9 | `source_revision_ids=["revB"]` (different revision of the same source) | `ValueError` already | preserve (already correct) | C5 |
| V10 | refinement declares `source_revision_id=""`, set `[""]` | **CONSTRUCTED** | MUST REJECT | RED-5 |
| V11 | refinement has **no** `source_revision_id` field, set `[]` | **CONSTRUCTED** | MUST REJECT | RED-6 |
| V12 | `SYNTHETIC_FIXTURE` + empty set | CONSTRUCTED, non-authoritative | PRESERVE (P2) | C2 |

Reference/refinement-id pitfall recorded for the record: listing the **refinement id** rather than
the **source revision id** (e.g. `[refinement_id, refinement_id]` where `refinement_id != "revA"`)
already rejects today — the link is over the source-revision domain, not the refinement key.

Additional key-name variant investigated: `policy_decision_ref` must name the **pinned-decisions
key** (the refinement id), not the `decision_id` — `plan.py:76` resolves by key lookup (R-15.f).
`policy_decision_ref="d"` (a `decision_id`) therefore yields `export_eligible=False`, which is why
the authoritative exploit in §1 uses `policy_decision_ref=r["refinement_id"]`. Not a defect; recorded
to keep the reproduction unambiguous.

---

## 8. PROPOSED GREEN DIRECTION (not performed)

*No production file was touched by this lane. This is a description only.*

**Minimal production change** — `src/gate3/plan.py`, the pinned-refinement loop, replacing the
falsy short-circuits at `:53-54` with an authoritative-scope link check:

```python
source_revision_id = ref.get("source_revision_id")
if self.plan_scope == "REAL":
    # Authoritative plan chain: the exact FR-11 decision/refinement/source link is mandatory.
    # Architecture proposal :158-162: a resolved, pinnable refinement always names a source
    # revision; an occurrence id / empty string must never occupy the slot.
    if not isinstance(source_revision_id, str) or not source_revision_id:
        raise ValueError("authoritative plan requires the refinement's resolved source revision id")
    if source_revision_id not in self.source_revision_ids:
        raise ValueError("refinement source revision must be listed in source_revision_ids")
elif source_revision_id and self.source_revision_ids and source_revision_id not in self.source_revision_ids:
    raise ValueError("refinement source revision must be listed in source_revision_ids")
```

plus an input-shape guard so a non-array `source_revision_ids` cannot be silently carried
(`source_revision_ids=None` currently survives construction and then makes `digest`/`to_record`
raise `TypeError`): validate `isinstance(self.source_revision_ids, (tuple,))` after `_freeze` (or
reject a non-list/tuple argument in `__post_init__` with `ValueError`), and let the REAL branch use
plain membership.

**Files touched by that change:** `src/gate3/plan.py` only. No schema change is proposed (the
schema has no `minItems` by design; see §2.D). No change to `editorial.py` or `prerevision.py` is
needed — the pre-revision state is already the legitimate empty-source shape and already refuses
promotion (`prerevision.py:17,22`).

**Preservation requirements (must stay green):** P1–P5 in §4; in the module the controls
`test_control_prerevision_record_is_the_legitimate_empty_source_state`,
`test_control_unresolved_source_still_cannot_be_promoted_to_a_resolved_interval`,
`test_control_real_plan_listing_its_source_revision_stays_export_authorizable`,
`test_control_real_structural_plan_listing_its_source_revision_stays_non_export`,
`test_control_synthetic_fixture_plan_listing_its_source_revision_is_non_authoritative`,
`test_control_synthetic_fixture_structural_plan_may_omit_source_revision_ids`,
`test_control_nonempty_mismatched_source_revision_ids_still_reject`,
`test_control_blank_and_whitespace_only_lists_still_reject`,
`test_control_superset_and_duplicate_listings_stay_constructible`,
`test_control_fixture_plan_never_exports_even_with_a_resolving_policy_ref`,
`test_control_consistent_revision_chain_with_inherited_sources_stays_constructible`.

**Over-rejection risk (measured):** an **unconditional** reject (dropping the scope condition)
breaks three currently-green frozen tests — `tests/gate3/test_plan.py:21`,
`tests/gate3/test_m3_end_to_end.py:14`,
`tests/gate3/test_fr15_full_chain.py::test_c2_chain_evidence_remains_synthetic` — as measured in
§6.4. This is the single most likely way for a GREEN to regress the suite; the scope condition is
what prevents it. Conversely, conditioning on `export_eligible` (rather than `plan_scope=="REAL"`)
would leave the merely-REAL-scoped structural hole open and contradict the frozen
`test_rejects_refinement_source_revision_not_listed` negative, so `plan_scope` is the right
discriminator.

**Verification the GREEN owner must run:** the new module (7 RED → green), the 11 controls stay
green, and the adjacent 154-test command of §6.2 stays `OK`.

---

## 9. NOT_OBSERVED / open items

- `NOT_OBSERVED`: effective child model and reasoning-effort identity (see the header limitation).
- `NOT_OBSERVED`: any post-fix behavior. This lane must not apply the production change, so every
  GREEN assertion is a *prediction* grounded in the measured base behavior and the controls, not a
  measured run. In particular V3 (`None`) and V10/V11 (falsy declared id) require the proposed
  explicit guards; a fix that only deletes `self.source_revision_ids and` would convert V3 into a
  `TypeError` rather than the required `ValueError`.
- `NOT_OBSERVED`: no runtime harness (`scripts/run-gate3-suite.sh`) run was attempted; the lane is
  static/tests-only, and the request was scoped to the module command.
- Open decision for the root: whether the stricter all-scope reading of contract `:117-118` is
  preferred over the scope-conditioned reading (see §3 residual tension). The lane's controls encode
  the scope-conditioned reading; choosing the stricter reading requires re-authoring the three
  named frozen tests, which is outside this lane's write authority.
