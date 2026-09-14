# Lane R12-fr12-match-comparability

## 1. Lane identity

| Item | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R12-fr12-match-comparability` |
| Kind | **RED** (tests only) |
| FR | FR-12 (MAJOR) — typed Match comparability |
| Exact base SHA | `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` |
| Branch | `red/R12-fr12-match-comparability` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R12-fr12-match-comparability` |
| Head SHA after commit | resolve with `git rev-parse HEAD` on branch `red/R12-fr12-match-comparability` (a memo cannot encode the SHA of the commit that contains it; the two-file commit at the branch tip is the lane head) |
| Parent agent | `session-aaf916cd-3124-43f9-801f-f6ee3c6ea4b2` |

Verified at start: `git rev-parse HEAD` → `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`; branch
`red/R12-fr12-match-comparability`; working tree clean before this lane's writes.

## 2. Scope and question answered

FR-12 asks whether numerically equal (or numerically overlapping) intervals drawn from incompatible
coordinate spaces can become Match relations without proof. This lane authored a new RED test module
for that FR and empirically confirmed it fails on the base SHA for the authority-derived reason. It
did **not** touch production code: `src/gate3/relations.py` and `src/gate3/mapping.py` are unmodified,
and no existing test was edited, skipped or xfailed. No schema file was created or edited (relations
has no schema file today — see §9). No subagents, no network.

## 3. Authority read

| File / section | Content used |
| --- | --- |
| `docs/agent-runs/.../CHILD_LANE_CONTRACT.md` §1–§7 | standing rules, RED acceptance, memo format |
| `docs/agent-runs/.../lanes/L08-editorial-plan-relations.md` §4.2, §5 (FR-12), §6 (12a–12e) | discovery evidence + prior RED designs |
| `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §2, §3, §4 (FR-12), §6 | binding acceptance, evidence classes, dependency |
| `docs/agent-runs/.../root/R-03-fr10-sequencing-correction.md` | producer FRs add no schema field |
| `docs/agent-runs/.../reference/FINAL_RECONCILIATION.79b8b526.md` lines 313–327 | FR-12 root defect and remedy |
| `AGENTS.md` §7; `src/gate3/AGENTS.md`; `tests/gate3/AGENTS.md` | typed coordinate domains, TDD/RED rules |

Quote (§4 FR-12, base SHA `1ef3d1c8…`, lines 120–124) — **required result:** "overlap/duplicate
relations require same attributable coordinate space or validated mapping."
**Acceptance:** "numerically equal incompatible-domain intervals cannot become Match relations
without proof."

Quote (§6, line 165): "FR-04 precedes FR-12 and FR-15 mapping use."

Quote (§3, lines 44–48): canonical evidence classes are exactly `MEASURED`, `MATCHED`,
`VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is a state marker, not
an evidence class. FR-12's "Match relations" are therefore assertion-level `MATCHED` claims.

Quote (FINAL_RECONCILIATION lines 317, 321) — **root defect:** "raw numeric endpoints can be compared
across incompatible revision/stream/domain/time-base coordinates." **Remedy:** "require same
attributable coordinate space or an admissible validated mapping before emitting
`DUPLICATE`/`OVERLAP`; otherwise record non-comparability/no determination."

## 4. Observed facts

All commands run from the lane worktree. Python `3.14.7` on darwin/arm64.

F1. Module under test is 9 lines and coordinate-blind (`src/gate3/relations.py:1-9`). Lines 5–6
compare only `a["start"]/a["end"]`; lines 7–8 emit `{"relation","subjects","carrier"}`. No key
`source_revision_id`, `stream_index`, `time_domain`, `time_base`, `domain_id`, or mapping reference
is read or written. `src/gate3/mapping.py:20-24` (`may_support_binding`, `validate_hop`) exists and
is never consumed by `relations.py`.

F2. Baseline suite at the base SHA, before this lane's module:

```
$ cd <worktree> && PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 79 tests in 0.073s
OK (skipped=1)
```

F3. Throwaway probe `/tmp/r12_probe.py` (never in the repo) observed at the base SHA:

```
P1 equal/different-everything: {"relations": [{"relation": "DUPLICATE", "subjects": ["a","b"], "carrier": "match_relation"}], "determination": "RELATIONS_RECORDED"}
P2 overlap/different-everything: {"relations": [{"relation": "OVERLAP", "subjects": ["c","d"], "carrier": "match_relation"}], "determination": "RELATIONS_RECORDED"}
P3 mapped-domain pair (proxy_time vs timeline_time, same rev/stream): DUPLICATE / RELATIONS_RECORDED
P4 different time base (1/90000 vs 1/30000, same rev/stream/domain): DUPLICATE / RELATIONS_RECORDED
P5 comparable overlap (same rev/stream/domain/time_base): OVERLAP / RELATIONS_RECORDED
```

F4. Worktree state: `git status --porcelain` lists only `?? tests/gate3/test_fr12_match_comparability.py`
before the memo was written; `src/gate3/relations.py` and `src/gate3/mapping.py` are byte-identical
to the base SHA.

F5. `schemas/gate3/` contains 13 schema files and **no** relations/match-relation schema:
`edit_plan_revision.json`, `editorial_decision.json`, `fixture_attestation.json`,
`ingress_candidate.json`, `mapping_artifact.json`, `prerevision.json`, `presentation_manifest.json`,
`qc_report.json`, `refinement.json`, `run_manifest.json`, `timeline_placement.json`,
`verifier_attestation.json`. A repo-wide grep for `match_relation` matches only `src/gate3/relations.py`,
this run's L08 memo, and the implementation plan — no schema body.

## 5. Analysis

**OBSERVED.** FR-12 is RED at the base SHA. The comparability precondition is absent entirely:
`determine_relations` treats raw numeric endpoints as globally comparable, so revision, stream,
typed domain and time base are all ignored (F1, F3). Relation records also carry no comparability
proof, so a consumer cannot distinguish a licensed Match from a coincidental numeric collision.
The reconciliation's remedy has two halves — reject non-comparable pairs, and keep genuinely
comparable pairs classifying — and both halves are covered in §6.

**INFERRED (labelled).** Because relations are an assertion-level `MATCHED` carrier, a numeric-only
`DUPLICATE` across `revA`/`revB` is an evidence upgrade that the contract's §2/§3 discipline forbids;
the RED assertions are therefore written against the return value (relation token + subjects +
comparability proof), not against any internal helper.

**OBSERVED compatibility constraint for GREEN (not a defect of this lane).**
`tests/gate3/test_relations.py` (1 test, root-reserved, must keep passing) calls
`determine_relations([{'assertion_id':'a','start':0,'end':10},{'assertion_id':'b','start':5,'end':15}])`
with **no** coordinate metadata and asserts `OVERLAP`. GREEN must therefore either (a) treat records
with entirely absent coordinate metadata as one legacy comparable space, or (b) raise that conflict
to the root rather than editing the root-reserved test. This lane does not decide it; it is flagged.

**OBSERVED dependency state.** FR-04 (mapping authority) is not yet integrated at this base SHA;
`mapping.py` still validates via caller-declared `residual`/`validated_sample`. The positive-control
mapping in this module is built from the *current* public surface
(`MappingArtifact(...).to_record()`), with the admissibility predicate pinned behaviourally
(non-`None` residual, non-empty `validated_sample`, `reconstruction` false). If FR-04 changes that
surface, this RED module must be re-based by its owner — see §9.

## 6. Deliverable detail — RED designs and observed failures

**Module:** `tests/gate3/test_fr12_match_comparability.py` (new, 12 tests).
**Command:** `cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_fr12_match_comparability -v`

**Observed result at base SHA `1ef3d1c8…`:**

```
Ran 12 tests in 0.002s

FAILED (failures=8, errors=2)
```

11 of 12 tests fail/error for the intended reason; 1 passes and is reported as `ALREADY_PASSES`
(test 12l). Synthesised-records fixtures intentionally vary coordinate keys so that equal raw
numbers are the *only* thing shared between subjects.

| # | Test function | Exact setup | Exact assertion | Observed pre-fix text |
| --- | --- | --- | --- | --- |
| 12a | `test_a_equal_intervals_from_different_source_revisions_do_not_match` | `{a:0-10,revA,stream0,source_pts,1/90000}` vs `{b:0-10,revB,stream0,source_pts,1/90000}` | `assertEqual([], out["relations"])` + `determination == "NO_DETERMINATION"` | `AssertionError: Lists differ: [] != [{'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation'}]` |
| 12b | `test_b_equal_intervals_from_different_streams_do_not_match` | same revision `revA`/`revA`, same domain/time base; stream `0` vs `1` | as 12a | `AssertionError: Lists differ: [] != [{'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation'}]` |
| 12c | `test_c_equal_intervals_in_different_source_coordinate_domains_do_not_match` | same rev/stream/time base; `time_domain` `source_pts` vs `source_frame` | as 12a | `AssertionError: Lists differ: [] != [{'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation'}]` |
| 12d | `test_d_equal_intervals_in_different_mapped_domains_do_not_match_without_mapping` | same rev/stream; `time_domain` `proxy_time` vs `timeline_time`, no mapping supplied | as 12a | `AssertionError: Lists differ: [] != [{'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation'}]` |
| 12e | `test_e_equal_intervals_with_different_time_bases_do_not_match` | same rev/stream/domain `source_pts`; `time_base` `(1,90000)` vs `(1,30000)` | as 12a | `AssertionError: Lists differ: [] != [{'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation'}]` |
| 12f | `test_f_overlapping_intervals_from_incompatible_spaces_do_not_match` | `a:0-10 revA/stream0/source_pts/1-90000` vs `b:5-15 revB/stream1/source_frame/1-30000` | `relations == []` and `"OVERLAP"` not among emitted tokens | `AssertionError: Lists differ: [] != [{'relation': 'OVERLAP', 'subjects': ['a', 'b'], 'carrier': 'match_relation'}]` |
| 12g | `test_g_a_mapping_that_is_not_validated_does_not_authorise_a_match` | 12d pair + `mappings=[MappingArtifact(..., validated_sample=(), residual=None).to_record()]` | `assert_no_match(...)` — forged/unvalidated artifact licenses nothing | `TypeError: determine_relations() got an unexpected keyword argument 'mappings'` (missing assumed interface; see §9) |
| 12h | `test_h_incomparable_records_report_no_determination` | 12a pair | `determination == "NO_DETERMINATION"`; `len(candidates) == 2` | `AssertionError: 'NO_DETERMINATION' != 'RELATIONS_RECORDED'` |
| 12j | `test_j_same_coordinate_space_duplicate_still_matches_and_carries_proof` | same rev/stream/domain/time base; `a:0-10`, `b:0-10` | `relation == "DUPLICATE"`, `subjects == ["a","b"]`, `carrier == "match_relation"`, **and** `coordinate_space` proof present | `AssertionError: 'coordinate_space' not found in {'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation'} : relation carries no coordinate-space/mapping proof` |
| 12k | `test_k_same_coordinate_space_overlap_still_matches` | same space; `a:0-10`, `b:5-15` | `relation == "OVERLAP"`; `determination == "RELATIONS_RECORDED"`; candidates retained | `AssertionError: 'OVERLAP' != ['OVERLAP'] : a same-space overlap must keep classifying as exactly one OVERLAP relation` (classified pre-fix; the proof-carrying successor assertion is what GREEN must satisfy) |
| 12i | `test_i_validated_mapping_permits_a_genuinely_mapped_match` (**anti-over-rejection control**) | `a: source_frame 0-10` vs `b: proxy_time 0-10`, same rev/stream; `mappings=[validated frame_to_proxy artifact (residual 0, validated_sample (0,1), reconstruction False)]` | `relation == "DUPLICATE"`, `subjects == ["a","b"]`, proof is the mapping and cites `mapping["mapping_id"]` | `TypeError: determine_relations() got an unexpected keyword argument 'mappings'` |
| 12l | `test_l_same_space_adjacent_intervals_remain_none_detected` | same space; `a:0-10`, `b:10-20` (half-open adjacency, T1) | `relations == []`; `determination != "RELATIONS_RECORDED"` | **ALREADY_PASSES** (green before and after) |

**Failure summary — distinct observed texts (grouped):**

```
AssertionError: Lists differ: [] != [{'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation'}]
AssertionError: Lists differ: [] != [{'relation': 'OVERLAP', 'subjects': ['a', 'b'], 'carrier': 'match_relation'}]
AssertionError: 'NO_DETERMINATION' != 'RELATIONS_RECORDED'
AssertionError: 'coordinate_space' not found in {'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation'} : relation carries no coordinate-space/mapping proof
TypeError: determine_relations() got an unexpected keyword argument 'mappings'
```

These are contract-derived assertion failures (and, for 12g/12i, the absence of the mapping-proof
interface GREEN must add) — not import errors, typos, or missing helpers.

**Full suite including the new module:**

```
$ cd <worktree> && PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 91 tests in 0.074s

FAILED (failures=8, errors=2, skipped=1)
```

All 8 failures + 2 errors come from this lane's new module; the pre-existing 79 tests keep their
base-SHA result (`79 = 91 - 12`). No pre-existing test was modified.

**ALREADY_PASSES cases, reported explicitly:** `test_l_same_space_adjacent_intervals_remain_none_detected`
(12l) only. It is a T1 half-open adjacency guard retained as a must-not-regress control. No other test
in the module passes at the base SHA.

## 7. Owned paths actually changed

Exactly the two assigned writable paths, both created/written by this lane:

- `tests/gate3/test_fr12_match_comparability.py` (new RED module, 12 tests)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R12-fr12-match-comparability.md` (this memo)

No other file was created, edited, or deleted; nothing added under `src/`, `schemas/`, or the
root-reserved test modules.

## 8. Candidate-B mapping

**REJECT** — no Candidate-B artifact applies. The execution contract §5 adoption matrix contains no
FR-12 entry, and FINAL_RECONCILIATION line 327 records "Candidate B contribution: none" for FR-12. The
M-8 mutation battery (TEST_ONLY) is an ingress surface and does not apply. No B code was ported.

## 9. Risks / NOT_OBSERVED

- **`INTERFACE_ASSUMED` (binding on GREEN).** This module assumes:
  1. `determine_relations(records, mappings=None)` — positional `records` unchanged; new optional
     ``mappings`` iterable of validated mapping-artifact records; omitting it must not break existing
     callers.
  2. Each relation record keeps `relation`/`subjects`/`carrier` and gains
     **`coordinate_space`**, which is either a non-empty string naming the single shared attributable
     coordinate space, or a mapping dict carrying a non-empty **`mapping_artifact_ref`**.
  3. Cross-space comparability is licensed only by a mapping referenced from the record with
     `reconstruction` false, non-`None` `residual`, non-empty `validated_sample` (the current
     `gate3.mapping` admissibility surface).
  4. The non-comparability determination token is **`"NO_DETERMINATION"`**.
- **NOT_OBSERVED — relations schema.** There is **no** `schemas/gate3/relations.json` (or any
  match-relation schema) at the base SHA (§4 F5). FR-12 therefore needs no schema edit and adds no
  schema field; per R-03.2 a producer FR adds no schema field unless it proves Appendix A lacks one.
  If the root later wants `coordinate_space` schema-governed, that is a new FR-10-TAIL decision, not
  this lane's. Consequently the new proof field is currently unvalidated by any schema; its shape is
  pinned only by this test module.
- **NOT_OBSERVED / interface risk — FR-04.** FR-04 precedes FR-12 and is not integrated here. The
  positive control constructs a real `MappingArtifact` via today's constructor
  (`src/gate3/mapping.py:6-19`) and `.to_record()`. If FR-04 changes `MappingArtifact`'s signature,
  required fields, or `to_record()` keys, the GREEN lane must re-base this module's
  `validated_mapping()`/`unvalidated_mapping()` helpers to the repaired public surface (the behavioural
  predicate above stays the same). This lane did not consume `validate_hop`/`may_support_binding`
  directly precisely to limit that coupling.
- **NOT_OBSERVED** — no end-to-end gate run, no runtime matrix, no real media, no network; RT-01..RT-04
  remain unobserved for FR-12.
- **NOT_OBSERVED** — `test_g`/`test_i` failures are interface-absence errors (`TypeError` on the
  assumed `mappings` keyword), not the historical wrong-classification failure. The historical RED
  reason is carried by 12a–12f/12h/12j (`DUPLICATE`/`OVERLAP` emitted for incompatible spaces). If
  GREEN adds no `mappings` parameter, those two tests stay failing and GREEN is incomplete — that is
  intentional, not a typo.
- `pytest` is not installed in this environment; all evidence above is `python3 -m unittest`.
- Scratch probe files live only in `/tmp`; no `__pycache__` or other artifact was committed.

## 10. Handoff

- **Status:** RED COMPLETE — new FR-12 RED module authored and empirically failing at the base SHA for
  the intended authority-derived reason. 11 failing/erroring, 1 `ALREADY_PASSES` (12l).
- **Base SHA:** `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`; **branch** `red/R12-fr12-match-comparability`.
- **Head SHA:** branch tip of `red/R12-fr12-match-comparability` (`git rev-parse HEAD`); the lane head is the single two-file commit containing the test module and this memo. Content identifiers that are stable regardless of commit rewriting: `tests/gate3/test_fr12_match_comparability.py` sha256 `6ab8724a884c4f2664760785ce484494fb8d0caa25cdce1edda23ecbc2b5a02d`.
- **Changed paths:** `tests/gate3/test_fr12_match_comparability.py`,
  `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R12-fr12-match-comparability.md`.
- **Verdict:** `RED_CONFIRMED_STATIC_REPAIR_REQUIRED` for FR-12.
- **Blockers:** none for this lane. GREEN must (a) honour the §9 `INTERFACE_ASSUMED` pair
  (`mappings` parameter + `coordinate_space` proof field + `"NO_DETERMINATION"` token), (b) keep the
  existing metadata-free `tests/gate3/test_relations.py` green — resolving that tension is a root
  decision, not a licence to edit the root-reserved test, and (c) re-base the mapping helper if FR-04
  changes the `MappingArtifact` surface.
