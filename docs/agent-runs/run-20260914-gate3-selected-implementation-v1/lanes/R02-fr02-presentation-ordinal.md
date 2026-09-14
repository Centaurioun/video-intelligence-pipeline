# Lane R02-fr02-presentation-ordinal

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R02-fr02-presentation-ordinal` |
| Kind | RED (tests only) |
| FR | FR-02 (BLOCKER) — presentation-order `source_frame`, selected stream, reorder safety |
| Base SHA | `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` (`docs(gate3-selected): integrate discovery wave 1 memos; issue root rulings R-01..R-03`) |
| Branch | `red/R02-fr02-presentation-ordinal` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R02-fr02-presentation-ordinal` |
| Head SHA after commit | reported in the lane handoff message; this memo is part of that commit, so it cannot contain its own SHA |
| Scope | Write only `tests/gate3/test_fr02_presentation_ordinal.py` + this memo. No delegation, no network, no production/schema/`src` edit. |

## 2. Scope and question answered

I authored the FR-02 RED module and empirically proved, on base SHA `1ef3d1c8`, that the
selected candidate currently (a) collapses duplicate presentation PTS into one ordinal,
(b) reports `stts` decode order as presentation PTS/`source_frame` despite a `ctts`
composition-offset table, (c) never reaches/enforces the T8 DTS-evidence predicate,
(d) silently accepts unsupported `elst` forms and ignores a non-zero `elst` origin while
emitting binding-eligible coordinates, (e) silently resolves two timing-bearing `trak`
boxes to the first in moov order without an explicit selector, and (f) declares the
selected stream through a positional first-wins derivation string instead of an explicit
video-stream identity. I did **not** touch production code, schemas, fixtures,
`tests/gate3/fixtures/catalog.json`, existing test modules, or any other lane's files, and I
did not weaken/skip/xfail anything.

## 3. Authority read

Read in the mandated order, at base `1ef3d1c8`:

1. `<worktree>/AGENTS.md`, `<worktree>/src/gate3/AGENTS.md`, `<worktree>/tests/gate3/AGENTS.md`
   (scope: T1–T11 frozen, TDD mandatory, "Do not weaken, delete, skip, xfail, loosen, or
   rewrite a test merely to make Candidate A pass", Candidate B only per the §5 matrix).
2. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` — whole file; binding sections
   §2 (T2/T8/T9), §3 evidence classes, §4 FR-02, §5 adoption matrix, §8 test discipline.
   Quotes verbatim:
   - T2 (§2): "T2 `source_frame` = 0-based retained presentation-order ordinal, duplicates retained;"
   - T8 (§2): "T8 DTS evidence with B-frames or PTS!=DTS;"
   - T9 (§2): "T9 no refinement across PTS discontinuity;"
   - FR-02 **Required result** (§4): "source-PTS and source-frame are separate; source-frame is retained presentation ordinal; selected video stream is explicit; unsupported `ctts`, edit-list origin mapping, or ambiguous timing tracks fail closed unless deterministic support is implemented."
   - FR-02 **Acceptance** (§4): "duplicate PTS retain distinct ordinals; decode order cannot masquerade as source-frame; unsupported timing cannot become binding."
   - §8: "Every behavior-changing repair begins with an authority-derived failing test." /
     "Tests must not be weakened merely to make Candidate A pass."
   - §5: "fail-closed `ctts` behavior | **ADAPT** | integrate refusal semantics/tests into canonical selected-stream path"; "fail-closed edit-list origin behavior | **ADAPT** | support only when deterministic mapping exists".
3. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/reference/FINAL_RECONCILIATION.79b8b526.md` — FR-02 block (lines 193–203) and the adoption-matrix lines 375–376:
   - root defect: "A uses PTS ticks as `source_frame`, does not preserve true duplicate-retained presentation ordinal identity, and can label cumulative `stts` timing as presentation PTS without `ctts`/DTS evidence. Neither candidate establishes canonical selected video-stream identity."
   - remedy: "separate source-PTS and source-frame coordinate representations. `source_frame` must be 0-based retained presentation ordinal. Bind to an explicitly selected video stream. Until full deterministic composition/reorder support exists, fail closed for `ctts`, unsupported edit-list origin mapping, or ambiguous timing tracks."
   - acceptance: "duplicate PTS retain distinct ordinals; decode-order cannot populate `source_frame`; supported intra-only fixture binds correctly; reordered/unsupported fixture either derives presentation/DTS evidence correctly or returns a deterministic blocker."
   - Candidate B: "adapt its fail-closed `ctts`, edit-list and ambiguous-multitrack posture/tests; do not port its narrow parser as a general stream authority."
4. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L01-temporal-source-authority.md` §4.2 and §6 (already-proven RED designs and observed failure text on `ce42080`).
5. Root steering message (L11-derived, delivered mid-lane): read
   `git show disc/L11-candidate-b-extraction:.../lanes/L11-candidate-b-extraction.md` §A1/A2/A3 from the main repo (`/Users/yusuf/Repos/video-intelligence-pipeline-gate3`), since L11's memo
   is not present in this worktree. Steering constraints honoured: do **not** blanket-refuse
   `edts` (keep `elst` single non-negative media_time measurable and keep
   `media_time_offset` reporting); make the multi-track test assert the explicit-selection
   requirement (B has no selector — `measurement.py:123-133`); assert the T8
   `dts_evidence_required` predicate is actually enforced, not merely defined.

## 4. Observed facts

Command template: `cd <worktree> && PYTHONPATH=src python3 -m unittest ...`. Python 3.14.7.

1. Pre-existing baseline is green: `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` → `Ran 79 tests ... OK (skipped=1)`. Any RED below is an authority gap, not a broken baseline.
2. `src/gate3/container.py:26-30,44-49` — `_parse_stts` reads `stts` only and `parse_iso_bmff_timing` builds `pts_ticks` from cumulative `stts` deltas, i.e. decode order (DTS) is returned as `pts_ticks`. `grep -rn "ctts" src/gate3` → 0 hits.
3. `src/gate3/ordinal.py:10` — `def dts_evidence_required(*,has_b_frames:int,pts_equals_dts:bool)` exists; `grep -rn "dts_evidence_required" src/gate3` → definition only, no caller (dead code; T8 not reachable).
4. `src/gate3/pts.py:21-22` — `ordinal_of` uses `bisect_left` and returns a single `i`, so for `ticks=(0,5,5,10)` both equal-PTS frames collapse onto ordinal 1 (non-injective tick→ordinal).
5. `src/gate3/refinement.py:57,62` — for `time_domain="source_frame"` the record carries `start_ticks`/`end_ticks` straight from the caller's tick values and merely *labels* `frame_ordinal_basis={"ordering":"presentation","dedupe_policy":"RETENTION"}`; no ordinal coordinate is emitted, and the named bytes are not consulted when both requested endpoints are PTS members.
6. `src/gate3/container.py:31-34,50` — `_parse_elst` returns 0 for `entry_count < 1`, reads only the first segment when `entry_count > 1`, and propagates a negative `media_time` verbatim as `media_time_offset`/`presentation_origin_ticks`.
7. `src/gate3/container.py:38-44,50-51` — all timing-bearing `trak`s are collected, only `timing[0]` is consumed, and the record declares `stream_identity_derivation:"first_timing_bearing_trak_in_moov_order"`; `hdlr` is never inspected.
8. `src/gate3/fixturegen.py:37-48` — `build_mp4` emits exactly one `trak`, `_stts` only, no `ctts`, and `_elst` is hard-coded single-segment; `sample_deltas_from_pts` rejects non-increasing PTS. `tests/gate3/fixtures/catalog.json` has 5 recipes. So the FR-02 shapes are not expressible with the current generator.
9. `tests/gate3/test_container_timing.py:15-18` (`T.test_origin`) asserts `parse_iso_bmff_timing(origin_nonzero)['media_time_offset'] == 125` — a blanket `edts` refusal would regress it; my RED deliberately preserves that case (positive control 3).
10. New module run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr02_presentation_ordinal -v` → `Ran 13 tests ... FAILED (failures=12)`; 10 test methods fail, 3 positive controls pass (full log `/tmp/r02_red_full.log`, ephemeral).
11. Full suite with the module: `Ran 92 tests in 0.081s ... FAILED (failures=12, skipped=1)`; all 12 failure entries attribute to `test_fr02_presentation_ordinal` (9 methods + 3 `elst`-form subtests); the other 79 tests remain exactly as green as the baseline. `git status --porcelain` before the memo write: only `?? tests/gate3/test_fr02_presentation_ordinal.py` (no scratch files in the repo; all fixtures land in `scratch_dir`).

## 5. Analysis

Status per FR-02 requirement (OBSERVED = read from a run; INFERRED = reasoning):

1. **Duplicate PTS retain distinct ordinals — GAP.** OBSERVED: the retained *enumeration* already keeps duplicates (`pts_ticks (0,5,5,10)`, `nb_frames 4`, `FrameOrdinalBasis.ordinal_to_tick(1)==5==ordinal_to_tick(2)`), but the *coordinate* path collapses: `refine(time_domain="source_frame", requested=(5,10))` returns a binding-eligible record with `frame_ordinal_basis={"ordering":"presentation","dedupe_policy":"RETENTION"}` and `start_ticks=5`, although `ordinal_of(5)==1` cannot distinguish retained ordinals 1 and 2 (observations 4, 5, 10). The ticket-level defects are therefore (i) no ordinal coordinate in the record and (ii) an ambiguous scalar tick→ordinal resolver still treated as frame authority. INFERRED: a conforming GREEN either (A) refuses/blocks a `source_frame` request whose endpoint tick is retained more than once, or (B) emits retained-ordinal coordinates (`start_ticks`/`end_ticks` = ordinals, e.g. `(0,3)` for the 4-frame span). Both are accepted by `test_duplicate_pts_endpoint_cannot_bind_as_a_collapsed_bare_tick`; `test_source_frame_coordinates_are_retained_ordinals_not_pts_ticks` requires (B) for the unambiguous 4-frame span, because the contract requires source-PTS and source-frame to be *separate representations*, not merely an ambiguous-endpoint refusal.
2. **Decode order cannot masquerade as source-frame — GAP.** OBSERVED: for `stts=(40,40,40,40)` + `ctts v1=(0,80,-40,-40)` (DTS `(0,40,80,120)`, true presentation PTS `(0,120,40,80)`), `parse_iso_bmff_timing` returns `pts_ticks=(0,40,80,120)` and `derivation="iso-bmff: mdhd.timescale + stts + elst"`; `refine(time_domain="source_frame", requested=(0,160))` returns a **binding-eligible** record with `frame_ordinal_basis={"ordering":"presentation",...}` for those named bytes.
3. **Unsupported `ctts` fails closed — GAP.** OBSERVED: no refusal at all; the measurement contains no `ctts`/`composition`/`reorder`/`dts` evidence token (observation 10, ctts_b failure text).
4. **T8 DTS evidence reachable/enforced — GAP.** OBSERVED: the frozen predicate returns the right values in isolation but has no caller; a `PTS != DTS` source binds with zero DTS/reorder evidence (observation 10, dts failure text).
5. **Unsupported edit-list origin fails closed — GAP (narrow form).** OBSERVED: `entry_count=0` → measured with `media_time_offset=0`; `entry_count=2` → measured reading only segment 0 (`125`); `media_time=-1` → measured with `presentation_origin_ticks=-1`. All three are "neither applied nor refused". INFERRED per root steering / L11 A2: refuse only these three non-deterministic forms; a single non-negative `media_time` remains a deterministic mapping and must stay measurable with `media_time_offset` preserved (`test_positive_control_single_nonnegative_edit_list_origin_stays_measurable`).
6. **Non-zero edit-list origin must not bind un-applied/un-refused — GAP.** OBSERVED: `elst.media_time=125`, media PTS `(0,13,25,38)`; `refine(time_domain="source_pts", requested=(0,25))` returns `is_binding_eligible=True` with `start_ticks=0` and no origin field while the named bytes declare `presentation_origin_ticks=125`.
7. **Ambiguous multi-timing-track fails closed — GAP.** OBSERVED: two timing-bearing traks (ts 1000 deltas `(40,40,40)`; ts 48000 deltas `(1001,1001,1001)`) → measured with `stream_index=0`, `stream_count=2`, no refusal.
8. **Selected stream is an explicit *video* stream — GAP.** OBSERVED: a `soun` timing trak in trak 0 followed by a `vide` timing trak in trak 1 → measured with `stream_index=0` (the audio trak) as the video stream; for a sole video trak the record declares the positional first-wins derivation string.
9. **Selected-stream identity convention — GAP (noted, not a RED; INFERRED).** `stream_index` is the `trak` ordinal while `stream_count` counts timing-bearing traks (container.py:50-51); with non-timing traks the two conventions disagree. My `test_non_video_timing_track_is_not_selected_as_the_video_stream` pins the authoritative identity to the **`trak` ordinal in moov order** (`stream_index == 1` for the video trak) while accepting an ambiguity refusal, so GREEN must not silently keep the mixed convention.
10. **Positive control — OK.** An honest single-track CFR fixture (`cfr_4s_shape`) is measurable, digest-consistent and `source_pts`-binding; a `ctts`-free duplicate `stts` fixture retains its 4 frames; a single non-negative `elst` origin stays measurable. These are the regression guards against an over-broad GREEN (especially against blanket `edts`/multi-trak refusal).

## 6. Deliverable detail (RED designs and observed failures)

Module: `tests/gate3/test_fr02_presentation_ordinal.py` (13 test methods: 10 RED, 3 positive controls).
Builder: test-local ISO-BMFF builder, box layout documented in the module docstring (`moov/mvhd/trak/tkhd/edts/elst/mdia/mdhd/hdlr/minf/stbl/stsd/stts/ctts/stsc/stsz/stco`), with `ctts` written as **version 1 signed** offsets (`PTS(i) = DTS(i) + offset(i)`) and `stts` runs merged exactly as the production reader expects. All bytes go to `gate3.fixturegen.scratch_dir`.
Command: `cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_fr02_presentation_ordinal -v` → `Ran 13 tests in 0.006s` / `FAILED (failures=12)`.

RED-1 `test_duplicate_pts_endpoint_cannot_bind_as_a_collapsed_bare_tick` — fixture `stts=(5,0,5,5)` → PTS `(0,5,5,10)`; `refine(source_frame,(5,10))`; assert not (binding-eligible with `start_ticks == 5`). **OBSERVED FAIL**:
`AssertionError: 5 == 5 : tick 5 is retained twice; PtsTable.ordinal_of(5)==1 collapses retained ordinals 1 and 2, so a bare duplicate-tick source_frame coordinate cannot identify a distinct retained ordinal yet bound as a presentation-ordinal record: {... "frame_ordinal_basis": {"dedupe_policy": "RETENTION", "ordering": "presentation"}, ... "start_ticks": 5, ...}`

RED-2 `test_source_frame_coordinates_are_retained_ordinals_not_pts_ticks` — same bytes; request `(0,3)` (retained-ordinal span over 4 frames); require a binding-eligible record whose span is `(0,3)`/`(0,4)` and never the tick span `(0,10)`. **OBSERVED FAIL**:
`AssertionError: False is not true : a source_frame request (0,3) is a valid retained-ordinal span over 4 retained frames, but refine() interpreted it as PTS ticks and returned: {"blocked": "TAIL_RECOMPUTED_END_DIFFERS", "recomputed": 15, "requested": 3}`

RED-3 `test_ctts_decode_order_cannot_be_reported_as_presentation_pts` — `stts=(40,40,40,40)` + `ctts v1=(0,80,-40,-40)`; refuse (message must name ctts/composition/reorder/unsupported) or report `pts_ticks=(0,120,40,80)` and `dts_ticks=(0,40,80,120)`. **OBSERVED FAIL**:
`AssertionError: Tuples differ: (0, 40, 80, 120) != (0, 120, 40, 80) ... : composition offsets ignored: the measurement reports stts decode order (0, 40, 80, 120) as presentation PTS for a source whose ctts offsets (0, 80, -40, -40) make PTS != DTS (true presentation PTS (0, 120, 40, 80))`

RED-4 `test_unsupported_ctts_cannot_be_silently_reinterpreted_as_presentation_order` — same bytes; refuse, else the measurement must declare composition/DTS/reorder evidence. **OBSERVED FAIL**:
`AssertionError: False is not true : the named bytes carry a ctts box, but the measurement declares no composition/DTS/reorder evidence and silently reinterprets decode order as presentation timing: {... "derivation": "iso-bmff: mdhd.timescale + stts + elst", ... "pts_ticks": [0, 40, 80, 120] ...}`

RED-5 `test_dts_evidence_requirement_is_enforced_not_merely_defined` — frozen predicate sanity checks first (`(1,True)→True`, `(0,False)→True`, `(0,True)→False` — these pass), then `refine(source_frame,(0,160))` on the ctts fixture must be refused or carry DTS/reorder evidence. **OBSERVED FAIL**:
`AssertionError: False is not true : T8: this source has PTS != DTS (ctts composition offsets), so DTS/reorder evidence is required, but a binding-eligible presentation-ordinal refinement was emitted with none: {... "end_is_stream_tail": true, "frame_ordinal_basis": {"dedupe_policy": "RETENTION", "ordering": "presentation"}, "time_domain": "source_frame", "start_ticks": 0 ...}`

RED-6 `test_unsupported_edit_list_forms_fail_closed` — three subtests: `entry_count=0`, `entry_count=2`, `media_time=-1`; each must refuse with an `edit|elst|origin|unsupported` reason. **OBSERVED FAIL (all three)**:
`AssertionError: 'measured' != 'refused' ... unsupported edit-list form (empty edit list (entry_count=0)) must fail closed; the measurement silently accepted it and reported: {... "media_time_offset": 0 ...}`
`... (multi-segment edit list (entry_count=2)) ... {... "media_time_offset": 125 ...}`
`... (negative media_time (-1 empty-edit sentinel)) ... {... "media_time_offset": -1, "presentation_origin_ticks": -1 ...}`

RED-7 `test_nonzero_edit_list_origin_neither_applied_nor_refused_cannot_bind` — `elst.media_time=125`; require `media_time_offset==125` (existing reporting preserved), then if the `source_pts` record is binding-eligible the origin must be applied (`presentation_origin_ticks`/`media_time_offset == 125` or `start_ticks == 125`) else it must be refused. **OBSERVED FAIL**:
`AssertionError: False is not true : the named bytes declare presentation_origin_ticks=125, but the binding-eligible record neither applied the edit-list origin nor refused it: {... "start_ticks": 0, "frame_ordinal_basis": null ...}`

RED-8 `test_ambiguous_multiple_timing_tracks_fail_closed` — two video timing traks (ts 1000/`(40,40,40)` and ts 48000/`(1001,1001,1001)`); no explicit selector → must refuse with a `track|stream|selector|ambiguous|multiple` reason. **OBSERVED FAIL**:
`AssertionError: 'measured' != 'refused' ... two timing-bearing traks were silently resolved to the first in moov order without an explicit selected-stream selector: {... "stream_count": 2, "stream_identity_derivation": "first_timing_bearing_trak_in_moov_order", "stream_index": 0 ...}`

RED-9 `test_non_video_timing_track_is_not_selected_as_the_video_stream` — trak 0 `soun` timing, trak 1 `vide` timing; refuse, else the selected stream must be the video trak (`stream_index == 1`). **OBSERVED FAIL**:
`AssertionError: 0 != 1 : trak 0 is an audio (`soun`) timing track; FR-02 requires an explicitly selected *video* stream, but the measurement selected the audio trak as the video stream: {... "stream_count": 2, "stream_index": 0 ...}`

RED-10 `test_selected_stream_identity_is_explicit_not_a_positional_first_wins_default` — sole video timing trak must stay measurable, but the record may not declare `stream_identity_derivation="first_timing_bearing_trak_in_moov_order"`. **OBSERVED FAIL**:
`AssertionError: 'first_timing_bearing_trak_in_moov_order' == 'first_timing_bearing_trak_in_moov_order' : the record declares a positional first-wins stream selection instead of an explicitly selected stream identity: {... "stream_count": 1, "stream_identity_derivation": "first_timing_bearing_trak_in_moov_order" ...}`

ALREADY_PASSES (controls, not RED evidence; must stay green under GREEN):
- `test_positive_control_honest_single_track_cfr_measurement_and_source_pts_binding` — `... ok`
- `test_positive_control_duplicate_pts_enumeration_is_retained_not_deduped` — `... ok`
- `test_positive_control_single_nonnegative_edit_list_origin_stays_measurable` — `... ok`

Full-suite regression evidence: `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` → `Ran 92 tests in 0.081s` / `FAILED (failures=12, skipped=1)`; every `FAIL:` entry is from `test_fr02_presentation_ordinal`; no other module changed state versus the 79-test green baseline.

## 7. Owned paths actually changed

- `tests/gate3/test_fr02_presentation_ordinal.py` (created; the RED module)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R02-fr02-presentation-ordinal.md` (this memo)

Nothing else was written. `git status --porcelain` shows only these two paths (plus this memo before its commit).

## 8. Candidate-B mapping

Per contract §5 and reconciliation L203, B work is available only as posture/tests (no B source exists in this worktree; L11 extracted it):

- fail-closed `ctts` behaviour — **ADAPT**: my RED-3/RED-4/RED-5 assert refusal-or-declared-composition-evidence on the canonical selected-stream path; B's blanket `ValueError` string is not adopted verbatim (GREEN must use A's deterministic blocker idiom, either a `blocked` mapping or a specific exception translated by `refine`/`recompute_tail`).
- fail-closed edit-list origin behaviour — **ADAPT**, narrowed: refuse only `entry_count<1`, `entry_count>1`, `media_time<0`; keep B's blanket `any edts → refuse` **out** because it would regress `tests/gate3/test_container_timing.py::T.test_origin` (positive control 3 guards this).
- ambiguous multi-timing-track fail-closed — **ADAPT**: B's refusal posture ported, but B has **no** selector (`measurement.py:123-133`), so A must add an explicit selected-video-stream selector (GREEN item); `stream_index` must be pinned to one identity convention (my RED-9 pins `trak` ordinal).
- B's narrow parser as general stream authority — **REJECT** (not used anywhere in this module).

## 9. Risks / NOT_OBSERVED

1. **NOT_OBSERVED**: real/protected archive media, FFmpeg/ffprobe oracle comparison (no network/tool invocation), provider/model execution, production export, target-Mac runtime.
2. **GREEN prerequisites (required items, not implementable in this RED lane):**
   - `src/gate3/fixturegen.py`: add `ctts`/reorder, duplicate-`stts`, multi-trak, and empty/multi-segment/negative `elst` support (e.g. optional `ctts_offsets`, handler, and `edit_media_times` parameters plus recipes) — the module's test-local builder is a stopgap, not canonical fixture authority.
   - `tests/gate3/fixtures/catalog.json`: entries for the new recipes (`test_catalog.py` requires each catalog recipe to exist in `RECIPES`). Not owned by this lane.
   - `src/gate3/container.py`: parse/refuse `ctts`, validate `elst` (n, signed `media_time`), add an explicit selected-stream argument and a `vide`-handler constraint, and replace the `first_timing_bearing_trak_in_moov_order` derivation with an explicit selection derivation. **`tests/gate3/test_container_timing.py` is root-reserved — a GREEN lane must extend it mid-flight; I did not edit it.**
   - `src/gate3/refinement.py` (+ `schemas/gate3/refinement.json`, owned by FR-10): separate source-PTS from source-frame coordinates, consume explicit selected-stream identity, apply-or-refuse the non-zero origin, and require DTS/reorder evidence (wire `gate3.ordinal.dts_evidence_required`) before a presentation-ordinal claim can bind.
   - `src/gate3/pts.py`/`ordinal.py`: an occurrence-aware ordinal resolution (or rejection of ambiguous duplicate-tick resolution) so `ordinal_of` cannot silently collapse retained ordinals.
3. **Risk**: RED-2 requires retained-ordinal coordinate interpretation for `source_frame` (accepts end-inclusive `(0,3)` or half-open `(0,4)`). If maintainers instead rule that `source_frame` keeps tick values and only refuses ambiguous endpoints, RED-2 must be revisited by the root rather than weakened silently. This is the only RED whose GREEN design has two defensible shapes.
4. **Risk**: RED-5/RED-4 use a shape-agnostic evidence probe (lower-cased JSON of the record/measurement scanned for `ctts|composition|reorder|dts`). A GREEN that adds a bare marker word without real DTS enumeration would satisfy the probe; independent FR-06/verifier review must judge substance. The probe is deliberately tolerant because the FR-02 refusal shape is not yet frozen.
5. **Risk**: `elst` origin semantics for `source_pts` remain a policy choice (apply vs refuse). My RED accepts either, per the contract's "unless deterministic support is implemented" clause and L01's §9 risk note.
6. No production, schema, fixture or existing-test byte was modified by this lane; no scratch file was left in the repository.

## 10. Handoff

- **Status**: RED complete. Module created, empirically failing on base `1ef3d1c8` for the intended reasons; memo committed on `red/R02-fr02-presentation-ordinal`.
- **Verdict**: `RED_PROVEN` — 10 test methods observed failing (12 failure entries incl. 3 `elst`-form subtests), 3 positive controls `ALREADY_PASSES`; the other 79 suite tests unaffected.
- **Blockers**: none for this lane.
- **Recommended next action for root**: freeze this module as the FR-02 RED surface, then run the FR-02 GREEN lane with `src/gate3/container.py`, `src/gate3/refinement.py`, `src/gate3/pts.py`, `src/gate3/ordinal.py`, `src/gate3/fixturegen.py`, `tests/gate3/fixtures/catalog.json`, and the root-reserved `tests/gate3/test_container_timing.py`/`test_refinement.py` in its owned path set; keep `test_origin` reporting and the three positive controls green, and coordinate the refinement-record shape change with FR-10 (schema) and the verifier checks with FR-06.
