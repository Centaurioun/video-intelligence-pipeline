# L01 — Temporal Source Authority (FR-01, FR-02, FR-03) — Read-Only Discovery Lane

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `L01-temporal-source-authority` |
| Base SHA | `ce4208037ea50c04984562f5e91af4e64a9f2ae2` |
| Branch | `disc/L01-temporal-source-authority` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L01-temporal-source-authority` |
| Mode | READ-ONLY discovery. Only writable file: this memo. No production/test/schema edit, no delegation, no network. |
| Probe location | `/tmp/l01probe/` (throwaway, outside repo). Repo `git status --porcelain` = 0 entries after probing. |

## 2. Scope / question

FR-01 (BLOCKER), FR-02 (BLOCKER), FR-03 (MAJOR): determine how caller-authored PTS
tables/digests/streams can currently create binding-eligible C2 source coordinates,
whether `source_frame` is a true retained presentation-order ordinal with duplicates
retained, whether the selected video stream is explicit, what happens on `ctts`/
edit-list/ambiguous multi-timing-track input, and whether tail uncertainty/derivation
state survives into C2 output. Required deliverable: per-FR RED test design empirically
proven to fail on the pre-fix bytes.

## 3. Authority read

Files read (in mandated order): `<worktree>/AGENTS.md`;
`<worktree>/src/gate3/AGENTS.md`;
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` (whole file);
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/reference/FINAL_RECONCILIATION.79b8b526.md`
(§5 register L119–148, §6 retain map, §7 FR-01/02/03 L181–215, §9 fresh-repair
requirements, §10 Phase P1). Contract §2 T1/T2/T8 and §8 test discipline are binding.

Binding acceptance sentences, verbatim from
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §4:

- **FR-01** (L57–58):
  > **Required result:** binding-eligible C2 source coordinates/digest/stream derive from named bytes or a verified persisted measurement artifact. Caller-provided tables alone cannot create authority.
  > **Acceptance:** forged table/digest/stream against named bytes cannot bind; honest derivation can.
- **FR-02** (L63–64):
  > **Required result:** source-PTS and source-frame are separate; source-frame is retained presentation ordinal; selected video stream is explicit; unsupported `ctts`, edit-list origin mapping, or ambiguous timing tracks fail closed unless deterministic support is implemented.
  > **Acceptance:** duplicate PTS retain distinct ordinals; decode order cannot masquerade as source-frame; unsupported timing cannot become binding.
- **FR-03** (L69–70):
  > **Required result:** explicit tail marker, measured derivation, uncertainty/assertion state and measurement references remain distinct from last-frame extent.
  > **Acceptance:** tail records cannot silently upgrade to binding exactness without admissible measured end-boundary evidence.

Frozen invariant T2 (§2 L22): `source_frame` = 0-based retained presentation-order
ordinal, duplicates retained. T5 (§2 L25): `duration=end-start`, last-frame extent
separate. T8 (§2 L28): DTS evidence with B-frames or PTS!=DTS.

## 4. Observed current behavior

Commands (all from the worktree root):
`PYTHONPATH=src python3 /tmp/l01probe/<probe>.py` and
`PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`.
Baseline suite: `Ran 79 tests ... OK (skipped=1)` — the pre-fix bytes are green, so any
RED below is a genuine authority gap, not a broken baseline.

### 4.1 FR-01 — caller-authored authority is emitted as MEASURED and binding-eligible

`refine()` (`src/gate3/refinement.py:36-63`) takes `table:PtsTable` (L36), `stream_index:int`
(L37-38) and `source_content_digest:str` (L37) from the caller. In the non-tail path
there is **no** container read and **no** cross-check: `container_path` is only touched
by the tail branch `recompute_tail(...)` (L48-51). The returned record declares
`evidence_class:"MEASURED"` (L56) and `produced_by_gate3_refinement_attempt:True` (L63).
The digest is not even a function of the bytes — it is
`sha256(f"{attempt_id}:{source_revision_id}:{stream_index}:{start}:{end}:{time_domain}")`
(L54) and only used to form `refinement_id`. `source_content_digest` is copied through
verbatim (L56).

`is_binding_eligible()` (L65-69) validates only self-declared flags
(`produced_by_gate3_refinement_attempt`, `evidence_class=="MEASURED"`, domain, tail
derivation, `retained_enumeration`). `may_consume_for_binding()` in
`src/gate3/evidence.py:18` likewise checks only those flags and **no attestation**.

Observed (probe `p_fr01.py`): forged table `(0,7,14,21,28)` on a container whose named
bytes enumerate `(0,13,25,38,50,63,75,88)`, digest `"f"*64`, `stream_index=7`:

```
REFINE RESULT (forged):
  blocked?  None
  digest   = ffffff...ffff
  stream   = 7
  evidence_class = MEASURED
  is_binding_eligible            = True
  may_consume_for_binding(forged)= True
  verifier agreement             = DISAGREE   <-- only caught later, if a verifier is run
  attestation_covers(r, forged_digest) = False
```

So the defect is real and confirmed: a record can hold binding eligibility for the full
gap between construction and independent verification, and `may_consume_for_binding`
never consults the verifier. (The existing B2-style historical regression
`tests/gate3/test_verify.py:20-21` only proves the *verifier* disagrees; it does not
prove the record was not binding-eligible.)

### 4.2 FR-02 — PTS ticks *are* `source_frame`; stream is implicit; `ctts` is invisible

- `container.py:26-30,44-49` computes PTS from `stts` deltas only, i.e. **decode**
  intervals relabelled as presentation PTS. `DERIVATION` (L4) claims
  `iso-bmff: mdhd.timescale + stts + elst`; `ctts` is never parsed
  (`grep -rn "ctts" src/gate3` → no hits; `dts_evidence_required` in
  `src/gate3/ordinal.py:10` is dead code with no caller).
- `refinement.py:57` writes `start_ticks`/`end_ticks` straight from the caller table for
  `time_domain="source_frame"` too, and L62 merely *labels* the record
  `{"ordering":"presentation","dedupe_policy":"RETENTION"}`. `FrameOrdinalBasis`
  (`ordinal.py:3-9`) is never invoked by `refine()` or `verify.py`. `verify.py:7-21`
  re-derives from the same `parse_iso_bmff_timing`, so a `ctts`-blind claim is
  **confirmed** (`AGREE`) rather than rejected.
- Stream selection is implicit: `container.py:38-44` collects all timing-bearing `trak`s
  but consumes only `timing[0]`, recording
  `stream_identity_derivation:"first_timing_bearing_trak_in_moov_order"` (L51).
  `refine()` takes `stream_index` as a bare caller assertion
  (`refinement.py:41` checks only that it is a non-negative non-bool int).
- Edit-list origin is parsed but unused: `_parse_elst` (`container.py:31-34`) returns
  `media_time`, surfaced as `media_time_offset`/`presentation_origin_ticks` (L50-51),
  but `refine()` emits no origin field and the verifier never checks it.

Observed synthetic probes (all built from `fixturegen` box helpers, `/tmp` only):

| Probe | Synthetic input | Observed |
| --- | --- | --- |
| `p_fr02.py` [A] | `stts` deltas `(40,40,40,40)`, `ctts` offsets `(0,80,0,0)` → true presentation PTS `(0,120,40,80)` | container reports `(0,40,80,120)`; `refine(time_domain="source_frame")` returns non-blocked, `frame_ordinal_basis={'ordering':'presentation','dedupe_policy':'RETENTION'}`, `is_binding_eligible=True`; verifier `agreement=AGREE` |
| `p_fr02.py` [B] | `stts` deltas `(5,0,5,5)` → 4 samples, PTS `(0,5,5,10)` | `nb_frames=4` but `ordinal_of(5)==1`; no injective tick→retained-ordinal mapping |
| `p_fr02.py` [C] | two timing-bearing `trak` (ts 1000 vs 48000, different deltas) | `stream_count=2`, silently uses `stream_index=0`, no ambiguity refusal |
| `p_fr02d.py` | `elst.media_time=125`, media PTS `(0,13,25,38)` | `refine((0,25))` → `start_ticks=0`, `is_binding_eligible=True`; origin 125 neither applied nor refused |

### 4.3 FR-03 — derivation state is computed then discarded

`temporal.tail_end()` (`temporal.py:37-50`) distinguishes `"UNCERTAIN"` (L44, L50) from
`"DERIVED_NOT_OBSERVED"` (L46, L49), but `refine()` (`refinement.py:36-63`) emits only
`end_is_stream_tail` and a `method.derivation` string; it drops `extent_state`, never
emits the schema's `uncertainty` property (present at
`schemas/gate3/refinement.json` properties, and **not** in its `required` list), and
preserves no measurement reference. `may_consume_for_binding` (`evidence.py:18`) then
returns True for that record.

Observed (`p_fr03b.py`; `duration_ts=50`, consistency `MATCH`):
`tail_end -> TailEnd(end_ticks=50, end_is_stream_tail=True,
extent_state='DERIVED_NOT_OBSERVED', binding_eligible=True, derivation='duration_ts - last_pts')`,
while the refined record has `'uncertainty' in r == False`, `extent_state` absent,
"measurement refs preserved? []", `is_binding_eligible=True`,
`may_consume_for_binding=True`, and verifier `agreement=AGREE`
(`tail_matches_measured_tail=True` — recomputed by the same derive-then-compare code, so
it is not independent evidence of an *observed* end boundary). The genuinely
`UNCERTAIN` container case is already refused (`refine` returns
`TAIL_NOT_BINDING_ELIGIBLE`, `refinement.py:30-31`), so the live gap is exactly the
derived-not-observed case silently reading as binding exactness.

## 5. Gap analysis per FR

1. **FR-01-G1** No byte-binding gate at construction. `refine()` must either re-derive
   from named bytes (`container_path`) or from a persisted measurement artifact whose
   own identity is byte-bound+verified (digest + timescale + enumerated PTS + stream),
   and refuse otherwise.
2. **FR-01-G2** Digest is caller-asserted and not even byte-derived (`refinement.py:54-56`);
   `is_binding_eligible`/`may_consume_for_binding` never compare it to the named bytes.
3. **FR-01-G3** `may_consume_for_binding` (`evidence.py:18`) grants pre-verification
   binding authority; the only byte cross-check lives in `verify.py:12-21` and is
   optional at that call site.
4. **FR-01-G4** Stream index is a caller assertion (`refinement.py:41`) with no
   selected-stream identity derivation.
5. **FR-02-G1** `stts`-only parsing (`container.py:26-30`) makes decode order
   indistinguishable from presentation order; `ctts`/composition offsets are unparsed,
   so B-frame reorder silently masquerades as presentation PTS (T8 violation).
6. **FR-02-G2** `source_frame` and `source_pts` are not separate coordinate
   representations: both pass through the caller's tick values
   (`refinement.py:57`, L62 is labelling only).
7. **FR-02-G3** Duplicate presentation PTS have no distinct retained ordinals;
   `PtsTable.ordinal_of` (L21-22) is non-injective and duplicate ticks are never
   tracked in the container measurement (T2 violation).
8. **FR-02-G4** Selected video stream is not explicit; ambiguous multi-timing-track
   containers are silently resolved by `first_timing_bearing_trak_in_moov_order`
   (`container.py:38-44,51`).
9. **FR-02-G5** Edit-list origin (`media_time_offset`/`presentation_origin_ticks`) is
   measured (L50-51) but neither applied to coordinates nor refused, so binding
   coordinates are media-domain while the container asserts a presentation origin.
10. **FR-03-G1** `extent_state` (`DERIVED_NOT_OBSERVED`) is dropped by `refine()`;
    the record cannot distinguish measured end boundary from derived tail extent.
11. **FR-03-G2** No `uncertainty`/assertion state or measurement reference is emitted,
    although the schema admits `uncertainty`; last-frame extent vs interval end is not
    disambiguated in the record.
12. **FR-03-G3** The verifier's tail check is circular (`verify.py:15-19`): it
    recomputes the same derivation from the same facts and reports `AGREE`, adding no
    independent measured end-boundary evidence.

## 6. RED test design per FR (with OBSERVED pre-fix failure text)

All probes live in `/tmp/l01probe/` (throwaway). Run command template:
`cd <worktree> && PYTHONPATH=src python3 /tmp/l01probe/<file>`.
Suggested landing paths (see §7) are proposals only — this lane wrote nothing.

### FR-01 — `tests/gate3/test_refinement.py`

`test_forged_caller_table_digest_stream_cannot_bind`: generate `cfr_4s_shape`; build
`PtsTable(TimeBase(1,25),(0,7,14,21,28))`; call `refine(..., source_content_digest="f"*64, stream_index=7)`;
assert `is_binding_eligible(r)` is False. **OBSERVED** (`red_fr01.py`, exit 1):

```
AssertionError: True is not false : forged caller table/digest/stream produced a
binding-eligible record: digest=ffffff...ffff stream=7 ticks=(0, 7, 14, 21, 28)
Ran 2 tests in 0.002s
FAILED (failures=2)
```

`test_honest_digest_with_forged_pts_table_cannot_bind`: same, but the digest is the
**honest** `o['sha256']` and only the PTS table/interval are forged — the discriminating
case that a digest-only byte binding would wrongly pass. **OBSERVED**:

```
AssertionError: True is not false : honest byte digest + forged PTS table still produced
a binding-eligible record: ticks=(0, 7, 14, 21, 28) digest=56ab06f32f6975e7...fef88a
```

Pair with `tests/gate3/test_evidence.py`: `may_consume_for_binding` must be False for a
record whose declared digest/stream/PTS disagree with the named bytes
(currently returns True — probe `p_fr01.py`). Honest control remains
`tests/gate3/test_refinement.py::test_binding` (must stay green under GREEN).

### FR-02 — `tests/gate3/test_container_timing.py`, `test_ordinal.py`, `test_pts.py`

`test_ctts_composition_offsets_must_not_be_read_as_presentation_pts`: synthetic
`stts=(40,40,40,40)` + `ctts=(0,80,0,0)` at timescale 1000; assert
`parse_iso_bmff_timing(...)['pts_ticks'] == (0,120,40,80)`. **OBSERVED** (`red_fr02.py`, exit 1):

```
AssertionError: Tuples differ: (0, 40, 80, 120) != (0, 120, 40, 80)
... : composition offsets ignored: container reports decode-order (0, 40, 80, 120) as
presentation PTS; derivation string is 'iso-bmff: mdhd.timescale + stts + elst'
Ran 3 tests in 0.002s
FAILED (failures=3)
```

`test_duplicate_pts_retain_distinct_presentation_ordinals`: `stts=(5,0,5,5)`, PTS
`(0,5,5,10)`; assert `[t.ordinal_of(x) for x in (0,5,5,10)] == [0,1,2,3]`. **OBSERVED**:

```
AssertionError: Lists differ: [0, 1, 1, 3] != [0, 1, 2, 3]
... : tick->ordinal lookup is not injective: duplicate presentation tick 5 collapses to
a single ordinal index, so retained ordinals 2 and 3 are indistinguishable
```

`test_ambiguous_multiple_timing_tracks_must_fail_closed`: two timing-bearing `trak`
(ts 1000 deltas `(500,500,500)`; ts 48000 deltas `(1001,1001,1001)`); assert
`parse_iso_bmff_timing` refuses (or requires an explicit selected-stream assertion).
**OBSERVED**:

```
AssertionError: silently selected track 0 of 2 timing tracks via
'first_timing_bearing_trak_in_moov_order' without an explicit selected-stream assertion
```

`tests/gate3/test_m3_origin_and_rate.py`: synthetic `elst.media_time=125`, media PTS
`(0,13,25,38)`; assert `refine(..., container_path=...)['start_ticks'] == 125`
(origin applied) or a deterministic blocker is returned. **OBSERVED** (`red_fr02_elst.py`):

```
AssertionError: 0 != 125 : binding-eligible source_pts record reports raw media tick 0
while the named bytes declare presentation_origin_ticks=125; the edit-list origin
mapping is neither applied nor refused. origin keys emitted: []
Ran 1 test in 0.002s
FAILED (failures=1)
```

> NOTE: an earlier, weaker version of this probe asserted only
> `start_ticks != 0` and **passed** (exit 0) because the record was blocked. It was
> discarded as non-RED and redesigned into the exact-value assertion above.

### FR-03 — `tests/gate3/test_temporal_tail.py`, `test_refinement.py`

Fixture: `build_mp4(media_timescale=25, sample_deltas=sample_deltas_from_pts((0,13,25,38),12))`
→ media PTS `(0,13,25,38)`, `duration_ts=50`, consistency `MATCH`; request end 50
(the derived tail boundary, not a PTS member).

`test_derived_tail_cannot_silently_hold_binding_eligibility`: assert
`is_binding_eligible(r)` is False while no admissible measured end-boundary evidence
marker exists. **OBSERVED** (`red_fr03.py`, exit 1):

```
AssertionError: True is not false : derived tail extent became binding-eligible with no
admissible measured end-boundary evidence marker: end_is_stream_tail=True
extent_state=None uncertainty=None derivation='pts_start_tick->duration_ts_tail_end'
```

`test_tail_record_preserves_derivation_and_uncertainty_state`: assert `extent_state ==
"DERIVED_NOT_OBSERVED"`, `'uncertainty' in r`, and a preserved measurement reference.
**OBSERVED**:

```
AssertionError: None != 'DERIVED_NOT_OBSERVED' : tail output drops the derivation state;
keys present: ['attempt_id','end_is_stream_tail','end_ticks','endpoint_semantics',
'evidence_class','frame_ordinal_basis','method','method_kind','precision',
'produced_by_gate3_refinement_attempt','refinement_id','replay_availability',
'source_content_digest','source_revision_id','start_ticks','stream_index','time_base',
'time_domain','validation_results']
Ran 2 tests in 0.007s
FAILED (failures=2)
```

**RED count: 8 tests across 4 probe files, all observed failing (exit 1) on
`ce42080`; 0 proposed REDs already passed.** Regression control to keep green:
`tests/gate3/test_temporal_tail.py::test_tail`, `test_mismatch`,
`tests/gate3/test_refinement.py::test_binding`, `tests/gate3/test_verify.py::test_agree`.

## 7. Write-collision file list

Paths FR-01/FR-02/FR-03 must modify to satisfy the contract's §4 "Affected" lists:

| Path | FR-01 | FR-02 | FR-03 | Shared with |
| --- | --- | --- | --- | --- |
| `src/gate3/refinement.py` | ✔ | ✔ | ✔ | all three; FR-11 (`plan.py` consumes binding-eligible refs), FR-15 |
| `src/gate3/container.py` | ✔ | ✔ | — | FR-01+FR-02; also feeds FR-07/FR-08/FR-09/FR-15 measurement/receipt/discriminating paths (`discriminating.py:12,15`; `scripts/make-gate3-receipt.py:19`) |
| `src/gate3/pts.py` | ✔ | ✔ | — | FR-01+FR-02; `ordinal.py` and `discriminating.py:19` (`ordinal_of`) |
| `src/gate3/evidence.py` | ✔ | — | — | FR-06, FR-14 |
| `src/gate3/verify.py` | ✔ | ✔ | — | FR-06 (`verify.py` is FR-06's primary file), FR-14 |
| `src/gate3/ordinal.py` | — | ✔ | — | FR-02 sole owner |
| `src/gate3/temporal.py` | — | — | ✔ | FR-03; T1/T5/T7/T9 consumers (`discriminating.py`, FR-15) |
| `schemas/gate3/refinement.json` | ✔ | ✔ | ✔ | all three; **FR-10** owns normative schema restoration and must absorb the new shapes |
| `src/gate3/fixturegen.py` | — | ✔ | — | FR-02 (recipes/catalog); FR-10 conformance, FR-15 render fixtures |
| `tests/gate3/fixtures/catalog.json` | — | ✔ | — | FR-02; FR-10 |
| `tests/gate3/test_refinement.py` | ✔ | ✔ | ✔ | all three — single shared test file |
| `tests/gate3/test_container_timing.py` | ✔ | ✔ | — | FR-01+FR-02 |
| `tests/gate3/test_pts.py` | ✔ | ✔ | — | FR-01+FR-02 |
| `tests/gate3/test_ordinal.py` | — | ✔ | — | FR-02 |
| `tests/gate3/test_temporal_tail.py` | — | — | ✔ | FR-03 |
| `tests/gate3/test_verify.py` | ✔ | ✔ | — | FR-01/02; FR-06, FR-14 |
| `tests/gate3/test_evidence.py` | ✔ | — | — | FR-01; FR-06, FR-14 |
| `tests/gate3/test_m3_origin_and_rate.py` | — | ✔ | — | FR-02 |
| `tests/gate3/test_temporal_vfr.py`, `test_temporal_discontinuity.py`, `test_temporal_duration.py`, `test_temporal_precision.py`, `test_m3_discriminating_vfr.py`, `test_m3_revision.py` | — | — | (regression watch only) | T7/T9/T4/T6 owners; must stay green |

Serialization implication: FR-01, FR-02 and FR-03 cannot be written concurrently —
`src/gate3/refinement.py`, `schemas/gate3/refinement.json` and
`tests/gate3/test_refinement.py` are shared by all three, and `container.py`/`pts.py`/
`verify.py` are shared by FR-01+FR-02. FR-06 also owns `verify.py`+`evidence.py`, FR-10
owns all `schemas/gate3/*.json`, and FR-11/FR-15 consume the refinement record shape, so
the contract's ordering (FR-01 → FR-02 → FR-03, FR-10 last to restore normative shapes)
must be honoured rather than parallelised.

## 8. Candidate-B observations

Per §5 adoption matrix and reconciliation L203, B's contribution is posture/tests only:
fail-closed `ctts`, fail-closed edit-list origin, ambiguous-multi-timing-track refusal,
all **ADAPT** into the canonical selected-stream path; B's narrow parser must **not**
become a second stream authority (L203) and B's B2 path stays **REJECT**. FR-03:
"Candidate B contribution: none" (L215). No B source is present in this worktree
(`git log` tops out at the selected-base bootstrap), so B work is available only as the
reconciliation's described posture; implemented probes here are A-native synthetic.

## 9. Risks / NOT_OBSERVED

- **NOT_OBSERVED**: real/protected archive media, provider/model execution, production
  export, target-Mac runtime, FFmpeg/ffprobe oracle comparison (`ffprobe` not invoked —
  no-network + out-of-scope; probes use in-repo synthetic byte builders only).
- **NOT_OBSERVED**: whether the repair lanes will choose "apply edit-list origin" vs
  "refuse non-zero origin"; both satisfy FR-02's "unless deterministic support is
  implemented" clause, and the RED is written to accept either (value or blocker).
- **Risk**: the `elst` RED presumes presentation-domain semantics for `source_pts` when
  `presentation_origin_ticks != 0`. If the maintainers rule that `source_pts` is
  intentionally media-domain, the equivalent obligation becomes an explicit
  origin-domain assertion/refusal field in the record; today *neither* exists, so the
  gap is real either way.
- **Risk**: adding a mandatory byte-binding gate to `refine()` changes the signature/
  semantics consumed by `tests/gate3/test_verify.py`, `test_receipt.py`,
  `test_m3_end_to_end.py` and `scripts/make-gate3-receipt.py` (all currently call
  `refine()` **without** `container_path`), so FR-01 GREEN requires updating those
  callers in the same owned-path set, plus FR-10 schema restoration.
- **Risk**: `tests/gate3/test_contract_compat.py` and the suite-budget test may pin the
  canonical contract blob / test counts; new RED tests must be reconciled there
  (FR-10/FR-08 boundaries), not by weakening tests.
- No production, test, schema or fixture byte was modified by this lane
  (`git status --porcelain` empty before memo write).

## 10. Handoff

- **Status**: discovery complete, read-only. Memo committed on
  `disc/L01-temporal-source-authority` from base `ce42080`.
- **Verdict**: all three FRs confirmed as live pre-fix gaps.
  FR-01 forged caller table/digest/stream yields `is_binding_eligible=True` and
  `may_consume_for_binding=True`; FR-02 `ctts` decode order is reported and
  verified as presentation PTS, duplicate ordinals collapse, multi-track silently
  selects track 0, edit-list origin is ignored; FR-03 `DERIVED_NOT_OBSERVED` tail
  becomes binding-eligible with no uncertainty/derivation/measurement state.
- **RED evidence**: 8 designed tests, 8 observed failing on `ce42080` (exit 1 each);
  probe sources at `/tmp/l01probe/{red_fr01,red_fr02,red_fr02_elst,red_fr03}.py`
  (ephemeral — reproduce from the excerpts in §6).
- **Next for root**: sequence FR-01 → FR-02 → FR-03 as one writer lane per the §7
  collision map; land the §6 REDs first (RED_PROVEN), then minimal GREEN; hand
  `refinement.json` shape changes to FR-10 and `verify.py`/`evidence.py` changes to
  FR-06/FR-14 owners. No blockers to report.
