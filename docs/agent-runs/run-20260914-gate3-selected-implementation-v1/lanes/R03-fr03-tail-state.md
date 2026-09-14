# Lane R03-fr03-tail-state

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R03-fr03-tail-state` |
| Kind | RED (tests only) |
| FR | FR-03 (MAJOR) — tail uncertainty and derivation state |
| Base SHA | `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` |
| Branch | `red/R03-fr03-tail-state` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R03-fr03-tail-state` |
| Content commit (RED module + this memo) | `5808abb18c824e06c3057d4d091df2a180303898` |
| Head SHA (lane tip) | this file's provenance-edit commit — exact SHA in the chat handoff; base + content commit above are immutable anchors |
| Writable paths (packet-assigned, exactly two) | `tests/gate3/test_fr03_tail_state.py`, this memo |

## 2. Scope and question answered

I was asked to author authority-derived RED tests for FR-03 only: prove that a derived
(not observed) tail refinement silently carries binding exactness today, that the record
loses `extent_state`, emits no uncertainty/assertion state and keeps no measurement
reference, that last-frame extent is not kept distinct from interval duration (T5), and
that a tail without admissible measured end-boundary evidence must not be binding-eligible
— while locking the already-correct refusal of genuinely `UNCERTAIN` containers and the
positive control for admissible measured evidence. I wrote tests only, in one new module.
I did **not** edit production code, the refinement schema, any root-reserved existing test,
any fixture, or any other lane path; I did not delegate, use the network, or touch real/
protected media. I did not run `scripts/run-gate3-suite.sh` because it writes
`docs/gate3/evidence/**` and `docs/gate3/run-manifest.json`, outside my two writable paths.

## 3. Authority read

Read in the packet-mandated order, all at base SHA `1ef3d1c8`:

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md`
   (whole file; §2 absolute rules, §4 RED requirements, §6 memo format).
2. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L01-temporal-source-authority.md`
   — §4.3, §5 items 10–12, §6 FR-03 block, §7. Used as a lead only; every claim re-verified
   against the source bytes at the base SHA.
3. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` — §2 frozen invariants,
   §4 FR-03, §6 dependency constraints, §8 test discipline.
4. `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` — §T1 and §T5 only.
5. `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md`, `schemas/gate3/AGENTS.md`.

Verbatim binding acceptance (contract §4, base `1ef3d1c8`):

> ### FR-03 — Tail uncertainty and derivation state
> **Severity:** MAJOR
> **Affected:** `temporal.py`, `refinement.py`, refinement schema/tests.
> **Required result:** explicit tail marker, measured derivation, uncertainty/assertion
> state and measurement references remain distinct from last-frame extent.
> **Acceptance:** tail records cannot silently upgrade to binding exactness without
> admissible measured end-boundary evidence.

Verbatim T1 (spec, base `1ef3d1c8`):

> - the refinement records an explicit **`end_is_stream_tail = true`** marker with the **interval end
>   boundary** marked `UNCERTAIN`; and
> - such an interval is **not binding-eligible** until a **measured end boundary** is recorded.
>
> A measured extent is admissible only when it is derived deterministically from container facts
> (`duration_ts` / `nb_frames` consistent with the enumerated PTS sequence), and it must be recorded with
> its derivation and marked **derived-not-observed**.

Verbatim T5 (spec, base `1ef3d1c8`):

> **FROZEN.** For a source interval, **`duration = end_pts − start_pts`** in exact rational seconds. The
> last included frame's own display extent is **not** added; where that extent is knowable it is recorded
> separately as `last_frame_extent` and is `UNCERTAIN` at a stream tail (see T1).

## 4. Observed facts

Synthetic fixture for every fact below (4 frames, `stts` deltas `(13,12,13,12)` from
`sample_deltas_from_pts((0,13,25,38),12)`, `media_timescale=25`, `build_mp4` without
`declared_duration`): `pts_ticks=(0,13,25,38)`, `duration_ts=50`, `nb_frames=4`,
`duration_consistency='MATCH'`, `stream_index=0`, `tail_duration_ticks=12`.
Requested interval `[13,50)`: `13` is a PTS member, `50` is not (no next-frame PTS).

Probe: `PYTHONPATH=src python3 /tmp/r03probe/probe.py` (throwaway, `/tmp` only).

1. `src/gate3/temporal.py:33-50` — `tail_end()` already returns
   `TailEnd(end_ticks=50, end_is_stream_tail=True, extent_state='DERIVED_NOT_OBSERVED',
   binding_eligible=True, derivation='duration_ts - last_pts')` for these facts, and
   `TailEnd(None, True, "UNCERTAIN", False, None)` when `duration_consistency != "MATCH"`
   (`temporal.py:44`). Observed.
2. `src/gate3/refinement.py:12-34` — `recompute_tail()` already computes
   `return True, {"derivation": computed.derivation, "extent_state": computed.extent_state,
   "measured_source_digest": md}` (`refinement.py:34`). Observed.
3. `src/gate3/refinement.py:49-50` — `ok,detail=recompute_tail(...)`; on `ok` the `detail`
   carrying `extent_state` + `measured_source_digest` is discarded and the emitted record
   (`refinement.py:55-63`) contains only `end_is_stream_tail`, `method.derivation` and the
   caller digest. Observed on the produced record:
   `extent_state? None`, `uncertainty? None in? False`, `last_frame_extent? None in? False`.
4. `src/gate3/refinement.py:65-69` — `is_binding_eligible()` for a tail checks only
   `end_is_stream_tail` and `method.derivation == TAIL_DERIVATION`; a record with **no**
   `extent_state` and **no** measurement reference returns `True`. Observed: crafted
   evidence-free tail record → `binding? True`; produced admissible tail record → `True`.
5. `schemas/gate3/refinement.json:70-72` admits top-level `uncertainty` (array, not required)
   but has no `extent_state` or `last_frame_extent` property; `additionalProperties: false`
   (`refinement.json:3`) means any new top-level field is FR-10's to add (root ruling R-03.2).
   Observed by reading the schema.
6. Refusals already correct: absent `container_path` →
   `{'blocked': 'TAIL_REQUIRES_MEASURED_CONTAINER'}`; `MISMATCH` container →
   `{'blocked': 'TAIL_NOT_BINDING_ELIGIBLE', 'extent_state': 'UNCERTAIN'}`. Observed via probe.
7. Baseline suite before my change: `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`
   → `Ran 79 tests ... OK (skipped=1)`. Observed.

## 5. Analysis

1. **FR-03-G1 — extent/derivation state dropped.** `tail_end` (`temporal.py:46`) and
   `recompute_tail` (`refinement.py:34`) both produce `extent_state='DERIVED_NOT_OBSERVED'`;
   `refine()` never emits it. The record cannot distinguish a derived tail boundary from an
   observed one. OBSERVED (fact 3).
2. **FR-03-G2 — no uncertainty/assertion state.** The schema admits `uncertainty`
   (`refinement.json:70`) and T1 requires the interval end boundary be marked `UNCERTAIN`;
   `refine()` emits no `uncertainty` key at all, so the tail reads as exact. OBSERVED (fact 3).
3. **FR-03-G3 — no measurement reference.** The `measured_source_digest` and derivation that
   `recompute_tail` computed are dropped; no persisted reference links the record to the
   admissible measured end-boundary evidence that licensed the tail. OBSERVED (facts 2–3).
4. **FR-03-G4 — binding gate admits derivation-only tails.** `is_binding_eligible()`
   (`refinement.py:65-69`) grants binding eligibility to a tail whose only evidence is a
   constant derivation string, directly violating the FR-03 acceptance clause. OBSERVED (fact 4).
5. **FR-03-G5 — T5 `last_frame_extent` absent.** No separate last-frame-extent field exists,
   so the derived tail boundary (`end_ticks=50`, the container `duration_ts`) and the interval
   duration (`50-13=37`) can be conflated with the last included frame's own extent (`12`).
   OBSERVED (fact 3).
6. **Non-regression, already correct.** `UNCERTAIN` containers are refused at
   `temporal.py:44` and `refinement.py:30-31`; absent/inadmissible evidence is refused. Locked
   by controls, must not regress under GREEN. OBSERVED (fact 6).
7. **INFER (out of scope):** `evidence.py:18` `may_consume_for_binding()` carries the same
   "derivation string is enough" gap. `evidence.py` is **not** in FR-03's affected list
   (FR-01/FR-06 own it), so I did not assert on it; flagged for the root.
8. **INFER (out of scope):** `verify.py:15-19` re-derives the tail from the same facts it
   checks, so its `AGREE` is not independent observed end-boundary evidence (verify.py is
   FR-06/FR-14 scope). Not asserted here.
9. **INFER:** minimal GREEN for FR-03 is confined to `src/gate3/refinement.py` (carry the
   already-computed evidence into the record and require it in the binding gate) plus the
   schema fields listed in §9, which FR-10 must own.

## 6. Deliverable detail

New module `tests/gate3/test_fr03_tail_state.py` (8 tests: 5 RED, 3 controls). Fixture
helpers are deterministic and local (`build_mp4` + `scratch_dir`); no network/media.

RED command and observed result:

```
cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_fr03_tail_state -v
...
Ran 8 tests in 0.004s
FAILED (failures=5)
```

| # | Test | Authority | Observed at base SHA |
| --- | --- | --- | --- |
| R1 | `DerivedTailState.test_derived_tail_record_carries_explicit_extent_state` | FR-03 required result; T1 derived-not-observed | FAIL |
| R2 | `DerivedTailState.test_derived_tail_record_carries_explicit_tail_uncertainty_state` | FR-03 uncertainty/assertion state; T1 UNCERTAIN end boundary | FAIL |
| R3 | `DerivedTailState.test_derived_tail_record_carries_measurement_reference` | FR-03 measurement references; T1 recorded derivation | FAIL |
| R4 | `DerivedTailState.test_last_frame_extent_remains_distinct_from_interval_duration` | T5 duration vs last-frame extent | FAIL |
| R5 | `DerivedTailState.test_tail_record_without_admissible_measured_evidence_cannot_bind` | FR-03 acceptance | FAIL |
| C1 | `TailControls.test_admissible_derived_tail_stays_binding_eligible_and_satisfies_t1` | FR-03 positive control; T1 tail rule | `ALREADY_PASSES` (ok) |
| C2 | `TailControls.test_absent_tail_measurement_evidence_is_refused` | FR-03 acceptance | `ALREADY_PASSES` (ok) |
| C3 | `TailControls.test_uncertain_tail_container_is_refused` | T1 UNCERTAIN refusal non-regression | `ALREADY_PASSES` (ok) |

Exact observed failure text (verbatim `AssertionError:` lines):

R1:
```
AssertionError: None != 'DERIVED_NOT_OBSERVED' : FR-03: refined tail record drops the derivation state; the interval end boundary cannot be distinguished from an observed boundary. extent_state=None record keys=['attempt_id', 'end_is_stream_tail', 'end_ticks', 'endpoint_semantics', 'evidence_class', 'frame_ordinal_basis', 'method', 'method_kind', 'precision', 'produced_by_gate3_refinement_attempt', 'refinement_id', 'replay_availability', 'source_content_digest', 'source_revision_id', 'start_ticks', 'stream_index', 'time_base', 'time_domain', 'validation_results']
```

R2:
```
AssertionError: 'uncertainty' not found in {'refinement_id': 'ref_fbce7847cec35ff7', 'attempt_id': 'a', 'source_revision_id': 'r', 'source_content_digest': '85c2eeb3b7603974eaa9c76ce6523f549478f35a10a3c314669a39a1f77a0726', 'stream_index': 0, 'evidence_class': 'MEASURED', 'time_domain': 'source_pts', 'precision': 'source-pts', 'start_ticks': 13, 'end_ticks': 50, 'endpoint_semantics': 'half_open', 'end_is_stream_tail': True, 'time_base': {'num': 1, 'den': 25}, 'method': {'tool': {'name': 'gate3', 'version': '0.1'}, 'derivation': 'pts_start_tick->duration_ts_tail_end', 'retained_enumeration': True}, 'validation_results': [{'check': 'T7_vfr_classification', 'vfr': 'false', 'measured_reference_period': '38/3', 'governing_basis': 'measured_span', 'declared_rate_deviation': None}], 'method_kind': 'deterministic', 'replay_availability': 'replayable', 'frame_ordinal_basis': None, 'produced_by_gate3_refinement_attempt': True} : FR-03: derived tail emits no uncertainty/assertion state, so it reads as a measured end boundary. record keys=[...]
```

R3:
```
AssertionError: [] is not true : FR-03: derived tail keeps no measurement reference to the admissible measured end-boundary evidence it used (named-bytes digest + container-fact basis + derivation); record keys=[...]
```

R4:
```
AssertionError: 'last_frame_extent' not found in {...} : T5 requires the last included frame's own display extent to be recorded separately as last_frame_extent (UNCERTAIN at a stream tail); it is absent, so the derived tail boundary can be misread as the interval duration. record keys=[...]
```

R5:
```
AssertionError: True is not false : FR-03 acceptance violated: a tail record with no admissible measured end-boundary evidence marker (no extent_state, no measurement reference) silently became binding-eligible; derivation='pts_start_tick->duration_ts_tail_end'
```

Note on R5's input: the crafted record is the exact evidence surface the pre-fix `refine()`
emits for this fixture (marker + `TAIL_DERIVATION` + caller digest, nothing else); the test
first asserts it carries no `extent_state` and no measurement reference, then asserts the
binding gate refuses it. It is not a straw man.

Rest-of-suite non-regression:

```
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 87 tests in 0.081s
FAILED (failures=5, skipped=1)
```
All 5 failures are in `tests.gate3.test_fr03_tail_state` (the 5 RED tests). Running every
other module (38 modules) gives `modules=38 run=79 failures=0 errors=0 skipped=1` — byte-for-byte
the same result as the pre-change baseline (fact 7). No other lane/suite test is affected.

## 7. Owned paths actually changed

- `tests/gate3/test_fr03_tail_state.py` (created) — the FR-03 RED module.
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R03-fr03-tail-state.md` (created) — this memo.

Nothing else. `src/**`, `schemas/**`, other tests, fixtures and `docs/gate3/**` untouched.

## 8. Candidate-B mapping

Not in scope. The contract §5 adoption matrix has no FR-03 row; no Candidate-B artifact is
consumed or tested here. My tests exercise only Candidate A's canonical path
(`gate3.refinement.refine` / `is_binding_eligible` / `gate3.temporal.tail_end`). Mapping: N/A.

## 9. Risks / NOT_OBSERVED

1. **Schema fields FR-03 needs (for FR-10, root ruling R-03.2 — I did not edit the schema):**
   - top-level `extent_state`: string, at least `DERIVED_NOT_OBSERVED` | `UNCERTAIN`;
   - top-level `last_frame_extent`: nullable integer and/or `UNCERTAIN` state marker (T5 names this field);
   - normative item shape for the existing top-level `uncertainty` array (state/assertion state
     + scope/evidence reference), conditionally required when `end_is_stream_tail` is true;
   - measurement reference: recommended inside the already-unconstrained `method` object
     (e.g. `method.tail_measurement = {derivation, extent_state, measured_source_digest,
     container_facts{nb_frames,duration_ts,duration_consistency}}`), which needs **no** schema
     change; a new top-level `tail_measurement_ref` instead would require FR-10 to add it
     because `refinement.json:3` sets `additionalProperties: false`. My RED helper accepts
     either placement.
2. The RED helpers deliberately accept several equivalent encodings (state keys
   `state|assertion_state|evidence_state|extent_state|uncertainty_state|status|kind`; a
   measurement reference located anywhere below the record root as a non-root object). GREEN
   must satisfy the semantics, not one literal spelling. If GREEN chooses an encoding outside
   these, it is a contract question for the root, not a licence to weaken the test.
3. `may_consume_for_binding` (`evidence.py:18`) and the circular tail check
   (`verify.py:15-19`) are the same class of gap but belong to FR-01/FR-06/FR-14; they are
   **NOT** asserted here and remain open.
4. `scripts/run-gate3-suite.sh` was **NOT** run by this lane (it writes `docs/gate3/**`, outside
   my two writable paths). GREEN must run it and report `bash scripts/run-gate3-suite.sh`
   output per contract §5.
5. No network, provider, model, real-media or protected-archive access was used; no timestamp,
   digest or measurement was fabricated. All fixture bytes are synthetic and generated
   in-process into a `scratch_dir`.

## 10. Handoff

- **Status:** RED complete, committed. Lane tip is the provenance-edit commit that
  substitutes the content-commit SHA into §1; content commit adds the single RED module and
  this memo.
- **Verdict:** `RED_PROVEN` for FR-03. 5 authority-derived RED tests observed failing on
  `1ef3d1c8` for the intended reasons (dropped `extent_state`; no tail `uncertainty`;
  no measurement reference; no distinct `last_frame_extent`; evidence-free tail admitted as
  binding-eligible). 3 controls `ALREADY_PASSES` and are locked (admissible derived tail still
  binds and satisfies T1; absent evidence refused; `UNCERTAIN` container refused).
- **No regressions:** 38 non-FR-03 modules = 79 tests, 0 failures, 1 skip (unchanged).
- **Blockers:** none.
- **Recommended next action:** spawn the FR-03 GREEN lane on this base to carry the
  already-computed `extent_state`/`measured_source_digest`/container facts into the emitted
  record, emit the tail `uncertainty` item, add `last_frame_extent` (UNCERTAIN) and require
  admissible measured end-boundary evidence in `is_binding_eligible`; hand the §9 field list
  to FR-10 and leave `evidence.py`/`verify.py` to FR-01/FR-06/FR-14.
