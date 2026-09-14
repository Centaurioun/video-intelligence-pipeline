# Lane R13-fr13-no-overlap

## 1. Lane identity

| Item | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R13-fr13-no-overlap` |
| Kind | RED (tests only) |
| Exact base SHA | `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` |
| Branch | `red/R13-fr13-no-overlap` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R13-fr13-no-overlap` |
| Head SHA after commit | `dcc1b68a5c3d36bd5b373ba6dc46c3847e4fc13e` (this memo update is the final commit; final branch head is one commit later) |
| Parent agent | `session-aaf916cd-3124-43f9-801f-f6ee3c6ea4b2` |

Verified at start: `git rev-parse HEAD` → `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`; working tree
clean on `red/R13-fr13-no-overlap`.

## 2. Scope and question answered

I was asked to author the FR-13 RED module only: prove at the exact base SHA that same-track
no-overlap is *not* enforced by construction. I wrote
`tests/gate3/test_fr13_no_overlap_invariant.py`, covering (1) helper bypass through
`EditPlanRevision`, (2) the construction path asserted independently of the optional helper,
(3) same-track cross-`TimelineDomain` comparability, (4) half-open adjacency as an
anti-over-rejection control, (5) different-track overlap as a second control, and (6) the
`new_revision` path. I did **not** edit any production code, did not edit `tests/gate3/test_placement.py`
(root-reserved), did not spawn subagents, and did not use the network. Probes live only in `/tmp`.

## 3. Authority read

Read (base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` for all quotes):

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` (§2 absolute
   rules, §3 environment, §4 RED-lane requirements, §6 memo format).
2. `docs/agent-runs/.../lanes/L08-editorial-plan-relations.md` (§4.3 observed FR-13 behaviour, §6 FR-13
   designs 13a–13g, §9 risks).
3. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` — FR-13 (§4):
   - *Required result (verbatim):* "same-track no-overlap is enforced by construction/validation, not an
     optional helper call."
   - *Acceptance (verbatim):* "overlapping same-track placements cannot produce a valid plan."
   - §2 frozen invariant: "T1 half-open interval/tail rule"; "source media immutable". §6 (verbatim):
     "FR-11 precedes FR-13."
4. `docs/agent-runs/.../root/R-02-cross-fr-rulings.md` — R-02.f.1 (FR-13 owns
   `schemas/gate3/timeline_placement.json`), R-02.h ("This ruling applies to every other FR-11/FR-13 plan
   path that reads `export_eligible`"). Note: R-02.a serializes FR-08/FR-09, not FR-11/FR-13; the binding
   FR-11 → FR-13 ordering is contract §6, and the plan.py collision is also recorded in L08 §7.
5. `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md` (scoped rules; TDD RED must fail for the intended
   authority-derived reason; no weakening/skip/xfail).

## 4. Observed facts

All commands run from the lane worktree.

- `src/gate3/placement.py:13-19` — `check_no_overlap` is the only no-overlap logic; it groups by `track`
  and raises `ValueError("overlap")` when `b.timeline_start_ticks < a.timeline_end_ticks`.
- `grep -rn "check_no_overlap" src tests scripts` (observed) → definition at `src/gate3/placement.py:13`
  and exactly one call site: `tests/gate3/test_placement.py:10`. No production caller.
- `src/gate3/plan.py:9-18` — `EditPlanRevision.__post_init__` converts containers, validates
  `plan_scope`, refinement flags, decision types and human/fixture authority. It never inspects
  `placements` beyond `tuple(...)`; it never calls `check_no_overlap`.
- `src/gate3/placement.py:7-11` — `TimelinePlacement.__post_init__` validates required refs,
  `order_index`, positive interval and the initial playback/transition/endpoint scope; never another
  placement, never the domain comparability of a sibling.
- Baseline (pre-add) full suite: `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`
  → `Ran 79 tests ... OK (skipped=1)`.

Probe `PYTHONPATH=src python3 /tmp/r13_probe.py` (observed verbatim output):

```
overlapping same-track plan constructed : True
  p1.end > p2.start                    : True
  real_authority_eligible/export_eligible: True True
  plan.digest                          : 07c5a7db57988e99
  placement count                      : 2
new_revision laundered overlap         : 2 2 supersedes ok: True
cross-domain non-overlapping plan     : ACCEPTED (domains never compared)
cross-domain raw-overlap plan         : ACCEPTED
helper on cross-domain raw overlap    : ValueError overlap
helper on adjacent same-domain [0,100)/[100,200): ACCEPTED (T1 ok)
```

Load-bearing reading: `[0,100)` and `[50,150)` on track `V1` construct a REAL plan reporting
`export_eligible=True`, and `new_revision` builds revision 2 with the same overlapping set. Note the
sixth line: even the helper is never consulted by the plan path — `cross-domain raw-overlap plan :
ACCEPTED`. `check_no_overlap` itself only rejects that cross-domain pair when it is called directly
(last-but-one line).

## 5. Analysis

OBSERVED (not inferred):

1. The FR-13 acceptance clause is violated at the base SHA. `EditPlanRevision` accepts an overlapping
   same-track placement set and yields a REAL, `export_eligible=True`, digest-bearing plan.
2. The invariant is helper-dependent. The helper is unreachable from the production construction path;
   the only caller in the repository is a pre-existing test. Removing the helper call from a caller
   therefore cannot change production behaviour — the invariant has no production enforcement site.
3. `new_revision` (`src/gate3/plan.py:31`) is a second construction entry point with the same gap; it
   forwards `placements` unchanged, so it launders an overlapping set past the (absent) check.
4. Cross-domain comparability is unaddressed *and* unaddressed independently of the helper: both the
   non-overlapping pair (`ACCEPTED`, i.e. raw ticks silently treated as comparable) and the
   raw-overlapping pair (`ACCEPTED`, i.e. the helper is not even consulted) are admitted. Because the
   plan path never calls the helper, neither construction case distinguishes "no overlap" from "not
   comparable".
5. `TimelineDomain` equality is structural (`domain_id`, `time_base`), so two declared domains with the
   same `time_base` are distinct objects; nothing in the placement or plan path compares domain
   identity, `time_base`, or seconds extents.

INFERRED (labelled):

6. Any GREEN that only validates the placement *list* passed to `EditPlanRevision` while leaving
   `new_revision` forwarding it will be caught by `test_new_revision_rejects_overlapping_placements`.
7. A GREEN that compares `TimelineDomain.time_base` numbers only (rather than domain identity) will be
   caught by `test_same_track_different_domain_ids_are_not_interchangeable`.

## 6. Deliverable detail — RED designs and observed failures

Module: `tests/gate3/test_fr13_no_overlap_invariant.py` (new file, class `Fr13NoOverlapInvariant`).
Shared fixtures: `DOMAIN_MILLI = TimelineDomain("tl_ms", TimeBase(1,1000))`,
`DOMAIN_MILLI_OTHER = TimelineDomain("tl_ms_other", TimeBase(1,1000))`,
`DOMAIN_TICKS_90K = TimelineDomain("tl_90k", TimeBase(1,90000))`, `REFINEMENT` (gate3 refinement shape,
`evidence_class=MEASURED`, `time_domain=source_pts`), `human_decision()` (human principal, no
`fixture_scope`), `mk_placement(pid, track, start, end, domain, order)`, `mk_plan(...)` with
`plan_scope="REAL"`.

Command:
`cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_fr13_no_overlap_invariant -v`
Observed: `Ran 10 tests ... FAILED (failures=6)`.

RED (observed failing for the intended reason):

| # | Test function | Exact setup | Exact assertion | Observed failure text |
| --- | --- | --- | --- | --- |
| 13R-a | `test_overlapping_same_track_placements_cannot_form_plan` | `p1=mk_placement("p1","V1",0,100)`, `p2=mk_placement("p2","V1",50,150,order=2)`; `mk_plan([p1,p2])`; `check_no_overlap` never called | line 67 `with self.assertRaises(ValueError): mk_plan([p1,p2])` | `AssertionError: ValueError not raised` |
| 13R-b | `test_invariant_applies_without_helper_call` | same pair; asserts both entry paths | line 80 `assertRaises(ValueError)` around `mk_plan` **then** line 82 around `check_no_overlap([p1,p2])` | `AssertionError: ValueError not raised` (line 80; the plan path passes first, so the helper assertion is never reached — the failure itself demonstrates helper-bypass) |
| 13R-c | `test_same_track_different_domains_without_numeric_overlap_reject` | `a=mk_placement("a","V1",0,1000,domain=DOMAIN_MILLI)`, `b=mk_placement("b","V1",2000,3000,domain=DOMAIN_TICKS_90K,order=2)` | line 96 `assertRaises(ValueError)` around `mk_plan([a,b])` | `AssertionError: ValueError not raised` (raw ticks silently compared across domains; probe: `cross-domain non-overlapping plan : ACCEPTED (domains never compared)`) |
| 13R-d | `test_same_track_different_domains_with_numeric_overlap_reject` | same as 13R-c but `b = [500,1500)` on `DOMAIN_TICKS_90K` | line 109 `assertRaises(ValueError)` around `mk_plan([a,b])` | `AssertionError: ValueError not raised` (probe: `cross-domain raw-overlap plan : ACCEPTED`) |
| 13R-e | `test_same_track_different_domain_ids_are_not_interchangeable` | `a=mk_placement("a","V1",0,1000,domain=DOMAIN_MILLI)`, `b=mk_placement("b","V1",500,1500,domain=DOMAIN_MILLI_OTHER,order=2)` (equal `time_base`, different `domain_id`) | line 122 `assertRaises(ValueError)` around `mk_plan([a,b])` | `AssertionError: ValueError not raised` |
| 13R-f | `test_new_revision_rejects_overlapping_placements` | `base=mk_plan([mk_placement("p1","V1",0,100)])`; `new_revision(base, placements=[base.placements[0], mk_placement("p2","V1",50,150,order=2)], pinned_refinements={"r":REFINEMENT}, pinned_decisions={"r":human_decision()})` | line 152 `assertRaises(ValueError)` | `AssertionError: ValueError not raised` (probe: `new_revision laundered overlap : 2 2`) |

ALREADY_PASSES at the base SHA (positive controls; explicitly **not** RED evidence, must not regress):

| Test function | Why it passes today | Role |
| --- | --- | --- |
| `test_half_open_adjacent_placements_are_accepted` | `[0,100)`/`[100,200)` — helper's `b.start < a.end` is false, and the plan path accepts | T1 anti-over-rejection control |
| `test_different_tracks_may_overlap` | identical intervals on `V1`/`V2`; grouping is by track | second anti-over-rejection control |
| `test_helper_still_detects_genuine_overlap` | pre-existing `check_no_overlap` behaviour | guards against GREEN neutering the helper |
| `test_new_revision_accepts_a_legal_revision` | legal non-overlapping revision; `rev.supersedes == base.digest` | guards against over-rejection on the `new_revision` path |

Rest-of-suite impact (observed): with the module removed, `discover -s tests/gate3 -p 'test_*.py'` →
`Ran 79 tests ... OK (skipped=1)` (identical to baseline). With the module present → `Ran 89 tests ...
FAILED (failures=6, skipped=1)`: +10 tests, +6 intended failures, no collateral failure.

## 7. Owned paths actually changed

- `tests/gate3/test_fr13_no_overlap_invariant.py` (new)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R13-fr13-no-overlap.md` (this memo)

No other path was written; no production file, no root-reserved test, no schema, no scratch artifact in
the repo.

## 8. Candidate-B mapping

Not in scope for this lane. L08 §8 records the contract §5 matrix result for FR-13 as
**"Candidate B contribution: none"**, so no B artifact is ADAPT/DIRECT here; the B M-8 mutation battery
is TEST_ONLY and is not consumed by this module.

## 9. Risks / NOT_OBSERVED

- **Open ambiguity — cross-domain contract shape (13R-c/13R-d/13R-e).** The lane packet offers two
  admissible readings: "either they require a validated conversion or they fail closed." My tests assert
  the fail-closed reading (`ValueError` at construction) for a same-track pair in different domains. If
  the FR-13 GREEN instead implements a validated-conversion path that *accepts* the pair, it will have to
  change my assertion from `assertRaises` to a conversion-proof assertion, and the contract authority for
  which shape is normative is **not established by the documents I read** — the contract FR-13 text speaks
  only of same-track no-overlap, and R-02.f.2 permits only additive-optional schema deltas, not a new
  conversion API. I record this as a question, not a settled requirement; it does not weaken 13R-a/13R-b/
  13R-f, which are squarely inside the acceptance clause.
- **Open question — granularity of the invariant's home.** Whether the fix belongs in
  `TimelinePlacement.__post_init__` (pairwise, needs a sibling context it does not have),
  `EditPlanRevision.__post_init__` (aggregate), or a new exported aggregate validator consumed by both
  `EditPlanRevision` and `new_revision` is a GREEN design choice. My tests only require that direct
  construction and `new_revision` both fail closed; they do not name the function.
- **NOT_OBSERVED:** `schemas/gate3/timeline_placement.json` conformance changes (the schema has no
  no-overlap expressible constraint, so the GREEN likely needs a runtime predicate, not a schema edit);
  end-to-end chain coverage (L08 design 13g would extend root-reserved `tests/gate3/test_m3_end_to_end.py`,
  which this lane must not edit); any real-media, render, or target-Mac behaviour.
- Not observed whether concurrent FR-11 GREEN changes `EditPlanRevision.__post_init__` before FR-13 lands;
  per contract §6/R-02.h the FR-13 GREEN must rebase onto the accepted FR-11 interface. My tests use only
  the current public constructor signature and `plan_scope="REAL"` with a human decision, so they remain
  valid across the FR-11 immutability/`export_eligible` changes — but if FR-11 makes `EditPlanRevision`
  reject this refinement/decision shape for a *different* reason (e.g. binding-eligibility or supersession
  identity), a GREEN would have to keep the FR-13 rejection distinguishable. None of the 6 failures today
  is an FR-11 reason: all six are `ValueError not raised` from the absent overlap/domain check.

## 10. Handoff

- Status: **RED COMPLETE** — module authored, head SHA `dcc1b68a5c3d36bd5b373ba6dc46c3847e4fc13e`, RED observed at the exact base SHA
  `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`, memo committed on `red/R13-fr13-no-overlap`.
- Focused RED: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr13_no_overlap_invariant -v` →
  `Ran 10 tests ... FAILED (failures=6)`; 6 RED, 4 `ALREADY_PASSES` positive controls.
- Helper-bypass RED reproduced: **YES** — an overlapping same-track pair `[0,100)`/`[50,150)` on `V1`
  constructs a REAL plan with `export_eligible=True`, with `check_no_overlap` never called; `new_revision`
  reproduces it identically.
- Rest of suite unaffected: 79 tests `OK (skipped=1)` without the module; 89 tests total with it and no
  failure outside the 6 intended ones.
- Verdict: **FR-13 remains RED / `STATIC_REPAIR_REQUIRED`.** Recommended next action: a GREEN lane on
  FR-11's accepted `plan.py` interface that adds an aggregate same-track no-overlap + domain-comparability
  validation enforced from both `EditPlanRevision` and `new_revision`, then this module plus
  `tests/gate3/test_placement.py` must be green.
- Blockers: none for this lane. Ambiguities carried to the root: the cross-domain contract shape (§9,
  item 1) and the invariant's home (§9, item 2).
