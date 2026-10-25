# IT-2 RED evidence — snapshot VFR predicate is decode-order-based

Lane: Gate-3 temporal binding wave 3, task **Task D / IT-2** (`task-2`).
Status: **evidence captured; dependent behavior change remains PENDING A-3 (not implemented).**

## 1. Provenance

| Item | Value |
| --- | --- |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-temporal-binding-wave3` |
| Branch | `implementation/g3-temporal-binding-wave3-20261025` |
| Base SHA | `5439bfcc0624d3cb0ceba81bd54e923f0fe95075` |
| HEAD at capture | `5439bfcc0624d3cb0ceba81bd54e923f0fe95075` |
| Capture time (UTC) | 2026-10-25T08:03:19Z (Europe/Istanbul 11:03:19 +03:00) |
| New test file | `tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py` |
| Test file sha256 | `3b4aab6e922cfa1fac96e171ffdbe192a2809f6edceefa88f8490b16e94e40e3` |
| Runner | `PYTHONPATH=src:experiments:scripts ../../.venv/bin/python -m pytest ... -q -p no:cacheprovider` |
| Media | synthetic ISO-BMFF bytes only, `gate3.fixturegen.build_mp4`; no ffmpeg/network/model/real media |
| Writes by this lane | exactly the two files in the shared-task write scope; **`src/**` untouched** |

Working-tree caveat (recorded, not caused by this lane): the shared worktree also
carries an unrelated concurrent edit to `src/vip_fvs/source_snapshot.py` (A-9
strict-V1 `elst` guard: adds `presentation_origin_ticks` fact validation and
`EDIT_LIST_ORIGIN_NOT_APPLIED` for nonzero origin). The VFR predicate itself is
unchanged (`source_snapshot.py:606-607`). All fixtures here use
`media_time_offset=0`, so that concurrent edit cannot affect this evidence.

## 2. Governing authority actually read

Root G design
`docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md`
**§3.5 "VFR rule"** (line 161):

> No predicate in this spec infers, reconstructs or validates a frame position from a
> nominal frame rate. Variable-frame-rate sources are handled solely by their
> **measured presentation ticks** and validated timebase. `seconds × nominal FPS` is
> forbidden everywhere in the Root-G closure. Reordering (B-frames) is handled by
> **presentation-order fields only; decode-order values are never endpoint authority.**

`docs/architecture/CANONICAL_CONTRACTS.md` **§4 "Typed interval envelope"**
(lines 102-105):

> Technical windows declare the selected stream's **presentation origin**. Source
> PTS/frame claims identify stream/time base; proxy, timeline, and rendered
> coordinates require a retained mapping artifact. **VFR media may never derive
> source frames from `seconds × FPS` alone.**

## 3. Current implementation under test

`src/vip_fvs/source_snapshot.py` `SourceSnapshotStore.bind_temporal_authority`
(lines 606-609 at HEAD):

```python
durations = tuple(b - a for a, b in zip(dts, dts[1:])) + (tail,)
observed_vfr = len(set(durations)) > 1
observed_reordering = pts != dts
if declared_vfr != observed_vfr:
    raise _error("SNAPSHOT_VFR_DECLARATION_MISMATCH")
```

`dts` is the parser's decode-order enumeration; `tail` is the last `stts` delta.
Because `stts` deltas *are* the decode-order sample deltas, this predicate is
exactly `len(set(sample_deltas)) > 1` and is **blind to `ctts` composition offsets**,
i.e. blind to presentation tick spacing.

Parser facts used: `src/gate3/container.py:155-201` `parse_iso_bmff_timing_bytes`
returns `pts_ticks` (sorted presentation order), `dts_ticks` (decode order),
`composition_offsets`, `tail_duration_ticks`, `duration_ts`, `nb_frames`.

## 4. Fixtures and exact measured integers (MEASURED)

All fixtures: `media_timescale=1000`, 4 samples, `media_time_offset=0`.

### Case (i) — decode basis says CFR, presentation basis says VFR

`build_mp4(media_timescale=1000, sample_deltas=(40,40,40,40), ctts_offsets=(0,80,20,-60))`

- `dts_ticks = (0, 40, 80, 120)`
- `pts_ticks = (0, 60, 100, 120)`
- `composition_offsets = (0, 80, 20, -60)`
- `tail_duration_ticks = 40`, `duration_ts = 160`, `duration_consistency = "MATCH"`
- `has_b_frames = 1`, `nb_frames = 4`
- decode-basis interval set `(40, 40, 40, 40)` ⇒ **CFR**
- presentation-basis interval set `(60, 40, 20, 40)` ⇒ **VFR**

### Case (ii) — decode basis says VFR, presentation basis says CFR

`build_mp4(media_timescale=1000, sample_deltas=(30,50,40,40), ctts_offsets=(0,50,-40,0))`

- `dts_ticks = (0, 30, 80, 120)`
- `pts_ticks = (0, 40, 80, 120)`
- `composition_offsets = (0, 50, -40, 0)`
- `tail_duration_ticks = 40`, `duration_ts = 160`, `duration_consistency = "MATCH"`
- `has_b_frames = 1`, `nb_frames = 4`
- decode-basis interval set `(30, 50, 40, 40)` ⇒ **VFR**
- presentation-basis interval set `(40, 40, 40, 40)` ⇒ **CFR**

### Agreement controls (no `ctts`) — both bases agree

- CFR: `sample_deltas=(40,40,40,40)` → dts = pts = `(0,40,80,120)`, both interval
  sets `(40,40,40,40)` ⇒ CFR; `has_b_frames=0`.
- VFR: `sample_deltas=(30,50,40,40)` → dts = pts = `(0,30,80,120)`, both interval
  sets `(30,50,40,40)` ⇒ VFR; `has_b_frames=0`.

## 5. How each basis is derived (exact integer arithmetic only)

- decode basis: `tuple(b - a for a, b in zip(dts_ticks, dts_ticks[1:])) + (tail_duration_ticks,)`
  — exactly the current implementation.
- presentation basis: `tuple(b - a for a, b in zip(pts_ticks, pts_ticks[1:])) + (tail_duration_ticks,)`
  where `pts_ticks` is the parser's retained, sorted presentation enumeration.
  **Presentation tail derivation:** `tail_duration_ticks` is the measured last `stts`
  delta, i.e. the duration of the sample that terminates the stream. It is
  admissible as the presentation tail only because the parser independently
  corroborates the mapping span in the same measurement:
  `pts_ticks[-1] + tail_duration_ticks == duration_ts` (`duration_consistency ==
  "MATCH"`), asserted in the measurement tests for every fixture. If `duration_ts`
  were **absent**, the presentation tail would be **NOT_OBSERVED** and the
  presentation-basis interval set could not be formed; the parser always emits an
  integer `duration_ts` for these fixtures, so this case does not arise here.
- `VFR = len(set(intervals)) > 1`. No seconds, no nominal/declared FPS, no floats,
  no `nb_frames`/`duration`-derived rate.

Evidence classes: fixture integers, interval sets and binding outcomes are
**MEASURED** (executed deterministic code, integers only). The presentation-tail
admissibility argument is **EDITORIAL_INFERENCE** corroborated by the measured
`duration_consistency == "MATCH"` equality. The contract-violation judgement is
**EDITORIAL_INFERENCE** from §2 texts. Anything not executed here is
**NOT_OBSERVED**.

## 6. Observed current `bind_temporal_authority` behavior (MEASURED)

Probe output (throwaway inline script; fixtures identical to the committed tests):

```text
case_i_decode_cfr_presentation_vfr: declared_vfr=False -> ACCEPTED (binding.declared_vfr=False)
case_i_decode_cfr_presentation_vfr: declared_vfr=True -> REFUSED SNAPSHOT_VFR_DECLARATION_MISMATCH
case_ii_decode_vfr_presentation_cfr: declared_vfr=False -> REFUSED SNAPSHOT_VFR_DECLARATION_MISMATCH
case_ii_decode_vfr_presentation_cfr: declared_vfr=True -> ACCEPTED (binding.declared_vfr=True)
```

(`declared_reordering=True` in every call, matching `pts != dts` for both divergent
fixtures.)

So the current binding admits exactly the declaration that agrees with **decode
order** and refuses the declaration that agrees with **presentation order**, in both
directions.

## 7. Why this is a contract violation

Root G §3.5 says VFR is determined "solely by their measured presentation ticks" and
"decode-order values are never endpoint authority"; CANONICAL_CONTRACTS §4 requires
source-frame/VFR claims to rest on presentation origin. The v1 binding instead gates
the VFR declaration on decode-order tick spacing, so a decode-order-only declaration
is admitted as VFR authority and a presentation-true VFR declaration is refused.
The two measured directions are not hypothetical refinements: they are real
integer divergences produced by ordinary `ctts` B-frame reordering with a single
`media_timescale`, so any post-fix classification change is observable at the public
binding API. Since VFR flags propagate to downstream temporal claims, admitting a
decode-basis verdict publishes a presentation-wrong VFR classification under
`schema_version: 1`.

## 8. Committed test file

`tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py`
(self-contained; `tmp_path` fixtures + `gate3.fixturegen.build_mp4`; no src edits,
no monkeypatching of production behavior, no ffmpeg dependency).

Green measurement/control tests (6):

- `test_case_i_decode_basis_cfr_presentation_basis_vfr_exact_integers`
- `test_case_ii_decode_basis_vfr_presentation_basis_cfr_exact_integers`
- `test_control_plain_cfr_bases_agree_and_binding_accepts_cfr`
- `test_control_plain_vfr_bases_agree`
- `test_control_agreeing_declarations_bind_and_persist_declaration[cfr]`
- `test_control_agreeing_declarations_bind_and_persist_declaration[vfr]`

RED-capture tests (2), both marked
`@pytest.mark.xfail(strict=True, reason="A-3/IT-2 PENDING: v1 snapshot VFR predicate is decode-order-based; presentation-basis VFR cannot ship in schema_version 1")`:

- `test_presentation_basis_vfr_must_govern_when_decode_basis_is_cfr`
  — measured `decode CFR / presentation VFR`; asserts `declared_vfr=False` is
  refused with `SNAPSHOT_VFR_DECLARATION_MISMATCH` and `declared_vfr=True` binds
  with `binding.declared_vfr is True`. Today: chooses `False`, so **xfail**.
- `test_presentation_basis_cfr_must_govern_when_decode_basis_is_vfr`
  — measured `decode VFR / presentation CFR`; asserts `declared_vfr=True` is
  refused and `declared_vfr=False` binds with `binding.declared_vfr is False`.
  Today: chooses `True`, so **xfail**.

## 9. Exact pytest output (captured run)

Command:

```text
PYTHONPATH=src:experiments:scripts ../../.venv/bin/python -m pytest \
  tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py -q -p no:cacheprovider
```

Output:

```text
......xx                                                                 [100%]
6 passed, 2 xfailed in 0.09s
```

Exit code 0 — the suite stays green while the corrected expectation is recorded as
RED capture.

### Tripwire verification (both directions)

A throwaway `/tmp` pytest plugin (not committed, not in the repo) emulated the
post-A-3 presentation-basis public behavior and was injected with `-p`; the same
command then reported:

```text
......FF                                                                 [100%]
_______ test_presentation_basis_vfr_must_govern_when_decode_basis_is_cfr _______
[XPASS(strict)] A-3/IT-2 PENDING: v1 snapshot VFR predicate is decode-order-based; presentation-basis VFR cannot ship in schema_version 1
_______ test_presentation_basis_cfr_must_govern_when_decode_basis_is_vfr _______
[XPASS(strict)] A-3/IT-2 PENDING: v1 snapshot VFR predicate is decode-order-based; presentation-basis VFR cannot ship in schema_version 1
2 failed, 6 passed in 0.02s
```

So: current source → `2 xfailed` (green suite); behavior change → `XPASS(strict)`
failures, i.e. the suite turns RED exactly when the predicate is changed, as
intended. The six measurement/control tests pass unchanged in both runs.

## 10. Handoff / pending state

- The behavior change (VFR classification from measured presentation ticks in
  `bind_temporal_authority`, and the corresponding schema/contract decision for
  `schema_version: 1`) is **PENDING A-3** and is **not** implemented by this lane.
- `src/**` was not edited; no existing test was edited; no git commit/checkout/reset
  was performed.
- Open question for A-3: whether the presentation tail must be derived from
  `duration_ts` directly (fail-closed if absent) or from the corroborated
  `tail_duration_ticks` mapping used here; and whether `SNAPSHOT_VFR_DECLARATION_MISMATCH`
  remains the refusal code for the presentation basis or needs a new code for
  schema-version-gated refusal.
