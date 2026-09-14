# L08 — Editorial Plan Relations (FR-11, FR-12, FR-13)

## 1 Lane identity

| Item | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `L08-editorial-plan-relations` |
| Mode | READ-ONLY discovery (no production/test/schema edits, no nested delegation, no network) |
| Exact base SHA | `ce4208037ea50c04984562f5e91af4e64a9f2ae2` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L08-editorial-plan-relations` |
| Branch | `disc/L08-editorial-plan-relations` |
| Only writable file | this memo |
| Parent agent | `session-aaf916cd-3124-43f9-801f-f6ee3c6ea4b2` |

Verified at start and before writing: `git rev-parse HEAD` → `ce4208037ea50c04984562f5e91af4e64a9f2ae2`; working tree clean
(no tracked modifications; lane branch checked out in the lane worktree).

Blob hashes inspected (base-immutable references):
`plan.py 337f51bebdf94a24ff610089012ef449a3f0431b`, `relations.py 744759fbaf95128c42f255b3afe62ef3d9061771`,
`placement.py 73c630b9abeb95c08027cb82b5a931d47d4f2446`, `prerevision.py e429162eda952c57938c31c6923e1d6dea465991`,
`editorial.py df86c808738f3d9a7996e67bda221142db540291`.

## 2 Scope / question

FR-11 (MAJOR): are plan/editorial/prerevision records deeply immutable and versioned; can post-construction
mutation alter a prior revision; are decision/refinement/source cross-links exact and validated; is supersession
identity validated; can a synthetic or merely REAL-scoped plan become production-export authorized?

FR-12 (MAJOR): what coordinate-space metadata do relation endpoints carry; can numerically equal intervals from
incompatible domains/streams/revisions become Match/overlap/duplicate relations without a validated mapping?

FR-13 (MAJOR integration invariant): is same-track no-overlap enforced in the construction/validation path itself,
or only via an optional helper a caller can skip?

## 3 Authority read (verbatim acceptance)

`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`:

- **§2 frozen invariant (binding):** "no production eligibility from synthetic or merely REAL-scoped structural records."
- **§2 frozen invariant (binding):** "synthetic human structural testing does not create real editorial authority."
- **FR-11 (§4, line 114-118)** — *Required result:* "deep immutable/versioned records; binding-eligible refinement
  consumption; exact decision/refinement/source links; valid supersession identity; structural scope never implies
  production authorization." *Acceptance:* "post-construction mutation cannot alter prior revision; mismatched
  links/supersession reject; no synthetic/REAL-scoped plan becomes production-export authorized."
- **FR-12 (§4, line 120-124)** — *Required result:* "overlap/duplicate relations require same attributable coordinate
  space or validated mapping." *Acceptance:* "numerically equal incompatible-domain intervals cannot become Match
  relations without proof."
- **FR-13 (§4, line 126-130)** — *Required result:* "same-track no-overlap is enforced by construction/validation, not
  an optional helper call." *Acceptance:* "overlapping same-track placements cannot produce a valid plan."
- **§6 dependencies (binding):** "FR-04 precedes FR-12"; "FR-11 precedes FR-13".
- **§8:** every behaviour-changing repair begins with an authority-derived failing test; tests must not be weakened
  merely to make Candidate A pass.

`reference/FINAL_RECONCILIATION.79b8b526.md` (relevant sections; grep hits at lines 140-143, 301-335):
FR-11 root defect "A plan records are only shallowly immutable, under-check decision→refinement→source revision
identity, accept weak refinement shapes, overstate `export_eligible`, and pre-revision resolution does not prove the
superseded record identity"; FR-12 "raw numeric endpoints can be compared across incompatible
revision/stream/domain/time-base coordinates"; FR-13 "no-overlap exists as a helper rather than an unavoidable
plan/placement validation step".
`reference/MASTER_AUDIT_A.79b8b526.md` A-MAJ-3 (line 124-130), A-MAJ-4 (132-136), A-MIN-1 (164-168), A-MIN-2 (170-174).

## 4 Observed current behaviour (facts + exact commands + probe results)

All commands run from the lane worktree; probes live only in `/tmp` (never in the repo).
Canonical focused command form (repo suite runner uses `PYTHONPATH=src python3 -m unittest tests.gate3.<module>`):
`cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_plan -q`.
`pytest` is not installed in this environment (`python3 -m pytest` → "No module named pytest"); `unittest` is the
in-repo harness.

Pre-probe baseline (base SHA, current GREEN surface):

```
$ cd <worktree> && PYTHONPATH=src:tests python3 -m unittest discover -s tests/gate3 -p 'test_[per]*.py' -t .
Ran 23 tests in 0.014s
OK
```

### 4.1 FR-11 — plan/editorial/prerevision are shallow, not deep, immutable

Code facts:

- `plan.py:6,9-18` — `EditPlanRevision` is `frozen=True`; `__post_init__` (line 10) only converts the *top level*:
  `tuple(placements)`, `tuple(source_revision_ids)`, `dict(pinned_refinements)`, `dict(pinned_decisions)`.
  Inner refinement values stay caller-owned mutable `dict`s and `EditorialDecision.options_considered` stays a
  caller-owned mutable `list` (`editorial.py:5`).
- `plan.py:27-30` — `to_record()` emits `list(self.placements)` and `dict(self.pinned_refinements)` — aliases, not
  deep copies, so mutating the returned record mutates the live revision.
- `plan.py:24-26` — `digest` covers only `refinement_id` and `decision_id` per entry plus placement `repr`s; it
  excludes `plan_scope`, `supersedes` and `derived_from_refs`.
- `plan.py:8,31` — `supersedes` is a free-form `str|None`; `new_revision` derives it from `prev.digest`, but direct
  construction accepts any value and no prior record is consulted.

Probe `PYTHONPATH=src python3 /tmp/l08_probe_fr11.py` (observed):

```
### P1 deep immutability (caller-held objects mutated after construction)
digest_before          : 571a9c252b4063b1b7da78872db70b311045169daaa3bbdcb45da4b8fc20bef5
digest_after           : ba5c90e6f556dadc770f5914c7816e4120893d25912f954c87c9c42d4d76454e
digest_changed         : True
plan_refinement_class  : EDITORIAL_INFERENCE
plan_refinement_domain : semantic_seconds
plan_decision_options  : ['keep', 'INJECTED_AFTER_CONSTRUCTION']
plan_placements        : ['pl1', {'placement_id': 'TAMPERED'}]
### P1b to_record() leaks mutable internals (mutating the record mutates the live plan)
live_plan_class_after_record_edit : VISUALLY_OBSERVED
### P3 weak / non-binding refinement shapes accepted
  is_binding_eligible(ref0)=False
  ACCEPTED by EditPlanRevision: shape 0
  is_binding_eligible(ref1)=False
  ACCEPTED by EditPlanRevision: shape 1
  is_binding_eligible(ref2)=False
  ACCEPTED by EditPlanRevision: shape 2
### P4 supersedes identity unvalidated + digest ignores supersedes
ACCEPTED arbitrary supersedes: ARBITRARY-NOT-A-PRIOR-DIGEST
digest(supersedes=aaaa) == digest(supersedes=bbbb) : True
### P5 production authorization from merely REAL-scoped structural record
REAL plan    : real_authority_eligible=True export_eligible=True
SYNTH plan   : real_authority_eligible=False export_eligible=False
REAL plan to_record export_eligible: True -> no production-authorization field exists
```

Cross-links (`/tmp/l08_probe_fr11.py` P2) — all four mismatches are **accepted**:

```
ACCEPTED : decision.decided_on_refinement != key
ACCEPTED : decision.decided_on_revision mismatch
ACCEPTED : refinement_id mismatch (key 'r' vs ref.refinement_id 'r2')
ACCEPTED : source_revision_ids does not contain refinement.source_revision_id ('revA')
```

Binding eligibility: `refinement.py:65-69` `is_binding_eligible()` is the repo's binding predicate but
`grep -rn is_binding_eligible src tests` shows it is defined in `refinement.py:65` and called only from
`tests/gate3/test_refinement.py:9` — `plan.py:9-18` never calls it and only checks the
`produced_by_gate3_refinement_attempt` flag (`plan.py:14`), so non-binding shapes pass the plan boundary.

Prerevision supersession (`PYTHONPATH=src python3 /tmp/l08_probe_fr11_prerev.py`):

```
record_id        : REC-1
candidate_fields  : {'source_revision_id': 'revB', 'interval_id': 'i1', 'endpoint_semantics': 'half_open',
                     'evidence_assertion_refs': ['NOT-REC-1-AND-NOT-A-REAL-DIGEST', 'drive://occ/1']}
supersedes == prior record identity? False
ACCEPTED direct construction with empty source_revision_id: ResolvedInterval(record_id='rev_x',
    source_revision_id='', supersedes='whatever', ...)
```

`prerevision.py:21-24` checks only that `source_revision_id` is truthy; `supersedes` is never compared with
`record.record_id` (audit A-MIN-2 requires `supersedes == record.record_id`). `ResolvedInterval.__post_init__`
(`prerevision.py:16-17`) validates resolution/interval_ref/endpoint_semantics only.

### 4.2 FR-12 — relation endpoints carry no coordinate-space metadata

Code facts: `relations.py:1-9`. Lines 5-6 compare raw `a["start"]/a["end"]` numerically; lines 7-8 emit
`{"relation": "DUPLICATE"|"OVERLAP", "subjects": [...], "carrier": "match_relation"}`. No key for
`source_revision_id`, `stream_index`, `time_domain`, `time_base`, `domain_id`, or a mapping artifact is read or
written. `mapping.py:8,20-24` (`MappingArtifact`, `may_support_binding`, `validate_hop`) is available and is not
consumed here.

Probe `PYTHONPATH=src python3 /tmp/l08_probe_fr12.py` (observed):

```
### P1 numerically equal intervals from incompatible revision/stream/domain
determination     : RELATIONS_RECORDED
relations         : [{"relation": "DUPLICATE", "subjects": ["a", "b"], "carrier": "match_relation"}]
relation keys     : ['carrier', 'relation', 'subjects'] -> no coordinate-space/stream/revision/domain field
### P2 incompatible-domain intervals that overlap numerically
[{"relation": "OVERLAP", "subjects": ["c", "d"], "carrier": "match_relation"}]
### P3 a record with no coordinate metadata at all still forms a Match relation
[{"relation": "DUPLICATE", "subjects": ["e", "f"], "carrier": "match_relation"}]
```

The `a`/`b` records explicitly declared `source_revision_id` revA/revB, `stream_index` 0/1, `time_domain`
`source_pts`/`source_frame` and time bases `1/90000` vs `1/30000`, and were still declared `DUPLICATE`.
`candidates` echoes the metadata back but no relation consumes it.

### 4.3 FR-13 — no-overlap is an optional helper, not a construction invariant

Code facts: `placement.py:7-11` (`__post_init__`) validates required refs, `order_index`, positive interval, and the
initial playback/transition/endpoint scope — never same-track overlap, and never plan/placement identity
(`plan_id`/`plan_revision` at `placement.py:6` are never cross-checked). `placement.py:13-19` is the only
no-overlap logic; `grep -rn check_no_overlap src tests` shows the sole call site is
`tests/gate3/test_placement.py:10`. `plan.py:9-18` never validates the placements collection and never calls the
helper.

Probe `PYTHONPATH=src python3 /tmp/l08_probe_fr13.py` (observed):

```
### P1 overlapping same-track placements construct without any error
p1: 0 100 | p2: 50 150 | same track: True
  helper (only when the caller calls it): ValueError overlap
### P2 a plan containing the overlapping same-track placements is constructed as VALID (helper never invoked)
placement types      : ['TimelinePlacement', 'TimelinePlacement']
p1.end > p2.start    : True
real_authority_eligible / export_eligible: True / True
no exception raised by EditPlanRevision: True
to_record JSON-serializable  : False -> Object of type TimelinePlacement is not JSON serializable
             (schema gate3.edit_plan_revision requires placements items type 'string')
### P3 helper compares raw ticks across different timeline domains on the same track
different-domain [0,1000)ms vs [1000,2000)s -> NO OVERLAP reported (domains never compared)
different-domain numeric overlap -> ValueError overlap (domain mismatch not distinguished from real overlap)
```

Additional integration fact: with real `TimelinePlacement` objects, `to_record()`'s raw-object placements fail the
normative schema —

```
$ cd <worktree> && PYTHONPATH=src python3 -c "...validate(rec, schemas/gate3/edit_plan_revision.json)..."
schema_errors_with_placement_objects: ["$.placements[0]: expected ['string'], got TimelinePlacement"]
schema_errors_with_string_placements: []
placement schema errors: []
```

## 5 Gap analysis

**FR-11 (all four acceptance clauses fail today).**
1. *Deep immutability:* RED. `frozen=True` is shallow; caller-held refinement dicts, decision option lists and
   placement elements remain aliased and mutate `to_record()`/`digest` after construction (`plan.py:10,28`;
   `editorial.py:5`). `to_record()` also returns internal aliases (`plan.py:28`).
2. *Binding-eligible refinement consumption:* RED. `plan.py:14` accepts any dict carrying
   `produced_by_gate3_refinement_attempt`; `is_binding_eligible` (`refinement.py:65`) is never consulted.
3. *Exact cross-links:* RED. Nothing compares `pinned_decisions[rid].decided_on_refinement` with `rid`,
   `ref["refinement_id"]` with `rid`, or `ref["source_revision_id"]` with `source_revision_ids`
   (`plan.py:13-18`).
4. *Valid supersession identity:* RED, twice.
   (a) `EditPlanRevision(supersedes=...)` accepts arbitrary strings and `new_revision` (`plan.py:31`) is the only
   producer of a real prior digest; no equality check against an actual prior record exists.
   (b) `resolve_prerevision` (`prerevision.py:21-24`) never requires `supersedes == record.record_id`, and
   `ResolvedInterval` accepts an empty `source_revision_id` when constructed directly.
   (c) Revision identity does not even cover ancestry: `digest` (`plan.py:24-26`) omits `supersedes`, so two
   revisions with contradictory supersession claims share one digest.
5. *Structural scope ≠ production authorization:* RED. `plan.py:20-22` defines
   `real_authority_eligible = plan_scope == "REAL"` and `export_eligible = real_authority_eligible`, and
   `plan.py:17` gates "REAL" only on `EditorialDecision.real_authority_eligible` (`editorial.py:13` =
   `principal_kind == "human" and fixture_scope is None`). There is no production-authorization field anywhere in
   `schemas/gate3/edit_plan_revision.json` or the plan API; `grep -rn production_eligible src schemas` shows it only
   as a hard-coded `False` in `attestation.py:4` and `render_adapter.py:6`. So a merely REAL-scoped structural plan
   reports `export_eligible=True`, violating the §2 frozen invariant.

**FR-12.** RED as specified: comparability precondition absent entirely (`relations.py:5-8`); relations carry no
coordinate-space or validated-mapping evidence; a mapping artifact is never required. Note dependency: the
"validated mapping" side must consume FR-04's repaired `mapping.py` interface (§6 "FR-04 precedes FR-12") — this
lane must not assume today's `may_support_binding()`/`validate_hop()` are authoritative, since FR-04 is still open.

**FR-13.** RED as specified: enforcement is an optional helper (`placement.py:13-19`) that neither
`TimelinePlacement.__post_init__` nor `EditPlanRevision` invokes; overlapping same-track placements produce a plan
that even claims `export_eligible=True`. Two secondary construction gaps: no plan↔placement identity check
(`placement.plan_id`/`plan_revision` vs the plan), and `check_no_overlap` compares raw ticks across different
`TimelineDomain`s on the same track (`placement.py:14-19`), so a cross-domain pair can be silently accepted or
falsely rejected. The E2E path (`tests/gate3/test_m3_end_to_end.py:17`) does not exercise overlap at all.

## 6 RED test design (pre-fix, authority-derived)

Throwaway RED probe: `/tmp/l08_red_probe.py`, run as
`cd <worktree> && PYTHONPATH=src python3 /tmp/l08_red_probe.py` → **17 failures / 19 tests** (the 2 passes are the
intended positive controls: `Fr12Relations.test_comparable_intervals_still_classify`,
`Fr13NoOverlap.test_half_open_adjacent_placements_are_accepted`). Each design below must be re-homed into the named
repo test file by the FR owner (this lane writes no tests).

### FR-11
| # | Test file / function | Exact setup | Exact assertion | Pre-fix failure mode |
| --- | --- | --- | --- | --- |
| 11a | `tests/gate3/test_plan.py::T.test_deep_immutability_after_construction` | build `EditPlanRevision("P",1,placements,{"r":ref},{"r":dec},["revA"],plan_scope="REAL")`; snapshot `before=p.to_record()`; then mutate the caller-held `ref["evidence_class"]`, `dec.options_considered.append(...)`, `placements[1]["placement_id"]` | `assertEqual(before, p.to_record())` | content/digest change: `AssertionError: {'pla[38 chars]t': '519c21fd...' != {'pla[38 chars]t': '392728ea...'}` |
| 11b | `test_plan.py::T.test_to_record_does_not_alias_internal_state` | `rec=p.to_record(); rec["pinned_refinements"]["r"]["evidence_class"]="VISUALLY_OBSERVED"` | `assertEqual("MEASURED", p.pinned_refinements["r"]["evidence_class"])` | live plan changed to `VISUALLY_OBSERVED` |
| 11c | `test_plan.py::T.test_rejects_decision_pinned_to_other_refinement` | decision with `decided_on_refinement="OTHER"` pinned under key `"r"` | `assertRaises(ValueError)` | constructs: `AssertionError: ValueError not raised` |
| 11d | `test_plan.py::T.test_rejects_refinement_key_id_mismatch` | `ref["refinement_id"]="r2"` pinned under key `"r"` | `assertRaises(ValueError)` | `ValueError not raised` |
| 11e | `test_plan.py::T.test_rejects_source_link_mismatch` | `source_revision_ids=["SOME_OTHER_REVISION"]` while `ref["source_revision_id"]=="revA"` | `assertRaises(ValueError)` | `ValueError not raised` |
| 11f | `test_plan.py::T.test_rejects_non_binding_refinement_shapes` | two shapes: `{"produced_by_gate3_refinement_attempt": True}` and `{... "evidence_class":"EDITORIAL_INFERENCE","time_domain":"semantic_seconds"}` | `assertFalse(is_binding_eligible(w))` then `assertRaises(ValueError)` on plan construction | both shapes construct |
| 11g | `test_plan.py::T.test_real_scope_alone_does_not_authorize_export` | REAL plan, human decision, no production-authorization evidence | `assertFalse(p.export_eligible)` | `AssertionError: True is not false : merely REAL-scoped structural record claimed production export eligibility` |
| 11h | `test_plan.py::T.test_revision_supersedes_must_name_the_prior_revision` | `EditPlanRevision("P",2,...,supersedes="ARBITRARY-NOT-A-PRIOR-DIGEST",plan_scope="REAL")` | `assertRaises(ValueError)` | `ValueError not raised` (fix may add an explicit prior-revision argument; the observable is a `ValueError`, not a silent construct) |
| 11i | `test_plan.py::T.test_digest_covers_supersession_identity` | otherwise-identical revisions with `supersedes="aaaa"` vs `"bbbb"` | `assertNotEqual(a.digest, b.digest)` | `AssertionError: '449c4c94c0...' == '449c4c94c0...'` |
| 11j | `tests/gate3/test_prerevision.py::T.test_resolve_prerevision_rejects_foreign_supersedes` | `rec=PreRevisionRecord("REC-1","occref","PENDING")`; `resolve_prerevision(rec, source_revision_id="revB", supersedes="NOT-REC-1", interval_ref="i1")` | `assertRaises(ValueError)` | `ValueError not raised` (audit A-MIN-2: require `supersedes == record.record_id` or derive it) |
| 11k | `test_prerevision.py::T.test_resolved_interval_requires_source_revision_id` | `ResolvedInterval("rev_x","","whatever","occ","i1")` | `assertRaises(ValueError)` | `ValueError not raised` |

Optional adjacent coverage for the same FR: `test_editorial.py` — assert an `EditorialDecision` is deeply immutable
(`options_considered` not aliased) and that `fixture_scope`-bearing decisions can never satisfy a REAL plan
(`editorial.py:13`, already partly covered by `test_plan.py::test_fixture_no_real`).

### FR-12
| # | Test file / function | Exact setup | Exact assertion | Pre-fix failure mode |
| --- | --- | --- | --- | --- |
| 12a | `tests/gate3/test_relations.py::T.test_equal_intervals_from_incompatible_domains_are_not_duplicates` | record A `{start:0,end:10,source_revision_id:"revA",stream_index:0,time_domain:"source_pts",time_base:{1,90000}}`; record B identical numbers but `revB`/stream 1/`source_frame`/`{1,30000}` | `assertEqual([], determine_relations([A,B])["relations"])` | `AssertionError: Lists differ: [] != [{'relation': 'DUPLICATE', ...}] : incomparable intervals became Match relations` |
| 12b | `test_relations.py::T.test_overlap_requires_same_coordinate_space` | same as 12a but `start/end` 0-10 vs 5-15 | `assertEqual([], ...["relations"])` | `[] != [{'relation': 'OVERLAP', ...}]` |
| 12c | `test_relations.py::T.test_comparable_intervals_still_classify` (positive control) | same revision/stream/domain/time_base, 0-10 vs 5-15 | `assertEqual("OVERLAP", out["relations"][0]["relation"])` | passes pre-fix; must keep passing post-fix |
| 12d | `test_relations.py::T.test_relation_carries_coordinate_space_proof` | two comparable records | relation contains at least one of `coordinate_space_ref` / `mapping_artifact_ref` / `comparability` | `AssertionError: set() is not true : relation carries no comparable-coordinate-space or validated-mapping proof` |
| 12e (recommended) | `test_relations.py::T.test_incomparable_records_report_no_determination` | 12a pair | `assertEqual("NO_DETERMINATION", out["determination"])` (or the FR-12 owner's named non-comparability token) and no `match_relation` carrier | today `determination == "RELATIONS_RECORDED"` |

### FR-13
| # | Test file / function | Exact setup | Exact assertion | Pre-fix failure mode |
| --- | --- | --- | --- | --- |
| 13a | `tests/gate3/test_plan.py::T.test_overlapping_same_track_placements_cannot_form_plan` | two `TimelinePlacement`s, track `"V1"`, `[0,100)` and `[50,150)` | `assertRaises(ValueError)` around `EditPlanRevision("P",1,[p1,p2],{"r":ref},{"r":human()},["revA"],plan_scope="REAL")` | `AssertionError: ValueError not raised` |
| 13b | `test_plan.py::T.test_invariant_applies_without_helper_call` | same pair; deliberately never call `check_no_overlap` | `assertRaises(ValueError)` on plan construction | `ValueError not raised` (proves the invariant is not helper-dependent) |
| 13c | `tests/gate3/test_placement.py::T.test_half_open_adjacent_placements_are_accepted` (positive control) | `[0,100)` and `[100,200)` same track | construct succeeds | passes pre-fix; guards against over-rejection of boundary touch |
| 13d | `test_plan.py::T.test_same_track_placements_from_different_timeline_domains_reject` | same track `"V1"`, `TimelineDomain("tl",1/1000)` `[0,1000)` and `TimelineDomain("tl2",1/1)` `[2000,3000)` | `assertRaises(ValueError)` (incomparable domains on one track) | `ValueError not raised` |
| 13e (recommended) | `test_plan.py::T.test_plan_rejects_placement_from_other_plan_revision` | placement with `plan_id="OTHER"`/`plan_revision=9` inside plan `"P"` rev 1 | `assertRaises(ValueError)` | constructs today (no identity check in `plan.py:9-18`) |
| 13f (recommended) | `tests/gate3/test_placement.py::T.test_different_tracks_may_overlap` | identical interval on tracks `"V1"`/`"V2"` | construct succeeds | passes pre-fix; must not regress |
| 13g (recommended, E2E) | `tests/gate3/test_m3_end_to_end.py::T.test_chain_rejects_overlapping_plan` | extend the existing chain (`test_m3_end_to_end.py:12-17`) to place two overlapping same-track placements before `EditPlanRevision` | `assertRaises(ValueError)` | chain never exercises overlap today |

## 7 Write-collision file list per FR

| Path | Functions/hunks touched | Owning FRs | Collision rule |
| --- | --- | --- | --- |
| `src/gate3/plan.py` | `EditPlanRevision.__post_init__` (lines 9-18), `real_authority_eligible`/`export_eligible` (20-22), `digest` (24-26), `to_record` (27-30), `new_revision` (31) | **FR-11 AND FR-13** | Same `__post_init__`/`to_record`/`new_revision` hunks. Contract §6: **FR-11 precedes FR-13**; FR-13 must rebase onto the accepted FR-11 interface and add only the aggregate no-overlap/identity validation hook. Never two concurrent writers. |
| `src/gate3/placement.py` | `TimelinePlacement.__post_init__` (7-11), `check_no_overlap` (13-19) | **FR-13 AND FR-15** | FR-13 owns the invariant/aggregate-validator hunk; FR-15 (Task 15) also modifies `placement.py` for render/mapping refs. Serialize FR-13 before FR-15 (contract §6: FR-13 precedes FR-15). |
| `src/gate3/editorial.py` | `EditorialDecision.__post_init__` (6-9), `real_authority_eligible` (13), `to_record` (14-19) | FR-11 only | Free after FR-11; watch FR-10 record-shape expectations. |
| `src/gate3/prerevision.py` | `PreRevisionRecord` (4-12), `ResolvedInterval.__post_init__` (16-17), `resolve_prerevision` (21-24) | FR-11 only | Free after FR-11. |
| `src/gate3/relations.py` | whole module (1-9) | FR-12 only | Free after FR-12; consumes `mapping.py` read-only. |
| `src/gate3/mapping.py` | `MappingArtifact` (8), `validate_hop`/`may_support_binding` (20-24) | **FR-04 (owner) + FR-15** | FR-12 must NOT write here; contract §6 "FR-04 precedes FR-12". If FR-12 needs a mapping-admissibility entry point, request it from the FR-04 owner. |
| `schemas/gate3/edit_plan_revision.json` | full document | FR-10 + FR-11 (+FR-13 if plan validation adds tokens) | Root/schema-owner integration (implementation plan Task 12: "schema changes use root/schema-owner integration"). `placements.items.type=string` is already inconsistent with placement objects (`plan.py:28`). |
| `schemas/gate3/editorial_decision.json`, `prerevision.json` | full document | FR-10 + FR-11 | Same rule. |
| `schemas/gate3/timeline_placement.json` | full document | FR-10 + FR-13 + FR-15 | Same rule. |
| `tests/gate3/test_plan.py` | add FR-11 11a-11i and FR-13 13a/13b/13d/13e | FR-11 + FR-13 | Shared test file: FR-13 test additions land only after FR-11's tests/interface are accepted (serialization). |
| `tests/gate3/test_placement.py` | add 13c/13f | FR-13 + FR-15 | FR-15 also touches placement tests; keep hunks disjoint (add vs modify). |
| `tests/gate3/test_prerevision.py`, `test_editorial.py` | add 11j/11k (+ optional decision immutability) | FR-11 | No collision. |
| `tests/gate3/test_relations.py` | add 12a-12e | FR-12 | No collision. |
| `tests/gate3/test_m3_end_to_end.py` | add 13g | FR-13 + FR-15 | FR-15 owns this file per plan Task 14/15; coordinate via root before editing. |
| `tests/gate3/test_schemas.py` | record-shape/negative matrix additions | FR-10 owner | Do not edit concurrently. |

Sequencing summary: FR-11 ⇒ FR-13 (plan.py, test_plan.py); FR-04 ⇒ FR-12 (mapping.py read interface);
FR-13 ⇒ FR-15 (placement.py); all schema edits through FR-10/root.

## 8 Candidate-B observations

The contract's Candidate-B adoption matrix (§5) and the reconciliation (lines 311, 323, 335) record
"**Candidate B contribution: none**" for FR-11, FR-12 and FR-13. `MASTER_AUDIT_B.79b8b526.md` was grepped for
`plan|relations|placement|overlap`; the only hit is a reference to the implementation plan (line 23). Therefore:
no B artifact, validator, or adversarial matrix is DIRECT/ADAPT for these three FRs; the B M-8 mutation battery
(TEST_ONLY, §5) is an ingress surface and does not apply. Do not port any B plan/relation/placement code.

## 9 Risks / NOT_OBSERVED

- `pytest` is not installed; all observed evidence used `python3 -m unittest` (the in-repo runner's form). Test
  counts quoted above come from `unittest` only.
- Probes are static/unit-level only. No end-to-end gate run, no runtime matrix, no real media, no network
  (`NOT_OBSERVED` for RT-01..RT-04 and target-Mac behaviour).
- The FR-04-repaired `mapping.py` interface does not exist yet; FR-12's "validated mapping" precondition cannot be
  finally pinned until FR-04 lands. FR-12 RED tests above intentionally assert only the comparability precondition
  and a proof-carrying relation, not a specific mapping API.
- RED test 11h (`supersedes` identity) and 12e (non-comparability token name) are the two designs whose exact
  public API/token depends on the FR owner's chosen minimal fix; the authority-derived observable (raise `ValueError`
  / record no determination) is fixed here, the signature is not.
- The `to_record()` placement-type mismatch (`["$.placements[0]: expected ['string'], got TimelinePlacement"]`) also
  touches FR-10's normative record shapes; this lane records it but assigns it to the FR-10/FR-11 boundary.
- No `__pycache__` or other artifact was committed; probe files remain only in `/tmp`.
- Per AGENTS.md model policy this is a Harness (DeepSeek) execution, not a Codex spawn; the Luna-Medium clause is
  recorded in the ledger as NOT APPLICABLE for this run.

## 10 Handoff

- Status: **DISCOVERY COMPLETE (read-only)** — three RED surfaces independently reproduced; no repo file changed
  except this memo.
- Base SHA: `ce4208037ea50c04984562f5e91af4e64a9f2ae2`; branch `disc/L08-editorial-plan-relations`; memo only.
- Verdict: **FR-11, FR-12, FR-13 all `STATIC_REPAIR_REQUIRED` and confirmed RED at the base SHA.**
  FR-11: shallow immutability, no cross-link checks, unvalidated supersession (both plan and prerevision), and
  `export_eligible` granted from a merely REAL-scoped structural record (frozen-invariant violation).
  FR-12: incomparable coordinate domains become `DUPLICATE`/`OVERLAP` Match relations and relations carry no proof.
  FR-13: overlapping same-track placements yield a "valid" REAL, export-eligible plan whenever the optional helper
  is skipped.
- RED designs: 11a-11k, 12a-12e, 13a-13g (see §6); probe `/tmp/l08_red_probe.py` observed 17/19 failing at base SHA
  with positive controls 12c and 13c green.
- Collision-critical: `plan.py` is shared FR-11/FR-13 → serialize FR-11 before FR-13; `placement.py` shared
  FR-13/FR-15 → serialize FR-13 before FR-15; `mapping.py` is FR-04-owned → FR-12 must not write it.
- Blockers: none for this lane. Executing FR-11/FR-12/FR-13 repairs requires the main agent to grant a candidate-write
  lane with the exact path set above.
