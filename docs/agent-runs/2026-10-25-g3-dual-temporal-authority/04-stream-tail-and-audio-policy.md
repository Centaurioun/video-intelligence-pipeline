# Lane C — G-4 stream tail and `VIDEO_ONLY_DROP_AUDIO_V1` audio policy

- Run: `2026-10-25-g3-dual-temporal-authority`
- Lane: `lane-c-tail`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-dual-temporal`
- Branch: `design/g3-dual-temporal-authority-20261025`
- Base SHA: `4144733cc3de04e928bff0c862693474a0a04c11`
- Mode: local-only design analysis; no repo source/tests modified; no commits; ffmpeg/ffprobe local versions only (`ffmpeg 9.0.2`, `ffprobe 9.0.2`).
- Mission constraints honoured: no following-PTS invention, no nominal-FPS terminal frame, no audio rendering subsystem proposal.

Evidence classes used below follow `AGENTS.md:6`: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is an availability status, not a class.

---

## 1) G-4 occurrence inventory (every occurrence)

`G-4` as the documented gap (4 literal sites; the `reference-pack` hit is an unrelated `.mp4` MIME line, excluded):

| Site | What it says |
|---|---|
| `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-pilot-input-spec.md:306` | Canonical definition: interval end is "the first following observed presentation PTS", so the last frame of a stream has no admissible interval; `STREAM_TAIL_NOT_SUPPORTED` refuses it in preview; a shot ending exactly on the final frame is not previewable. |
| `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-pilot-input-spec.md:112` | Table row: "Terminal/EOF interval" = `NOT_OBSERVED` for all four CFR/VFR × audio axes, citing `real_preview_verifier.py:388`. |
| `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-pilot-input-spec.md:149` | Refusal-code table: "Terminal interval on this FVS version | plain `"STREAM_TAIL_NOT_SUPPORTED"` | `real_preview_verifier.py:388`". |
| `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-synthetic-execution.md:179-180` | Executed synthetic evidence: the code refuses rather than inventing an end tick; "documented in the pilot spec G-4". |
| `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-synthetic-execution.md:290` | Restates the rule as a documented tail limitation, pilot spec G-4. |

Every `STREAM_TAIL_NOT_SUPPORTED` string in the tree (10 occurrences total):

| Site | Kind |
|---|---|
| `src/vip_fvs/real_preview_verifier.py:388` | **The only production-code occurrence.** `raise ValueError("STREAM_TAIL_NOT_SUPPORTED")` in the sealed-authority branch, reached when `following = [value for value in independent_pts if value > start]` is empty (`:384-388`). |
| `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py:341` | Test name `test_verifier_refuses_stream_tail_without_explicit_tail_support`. |
| `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py:357` | `pytest.raises(ValueError, match="STREAM_TAIL_NOT_SUPPORTED")` — the refusal is **pinned by a test as intended behaviour**, so any tail support is a deliberate contract change, not a bug fix. |
| `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-pilot-input-spec.md:112,149,306` | Design/pilot authority (above). |
| `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-synthetic-execution.md:179,290` | Synthetic execution evidence (above). |
| `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/lanes/v3_cert_c.md:10` | V3 certification: `gate3/refinement.py` "provides named-byte remeasurement and exact tail semantics"; FVS refusal is an allowed V3 disposition. |
| `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/lanes/lane-05-verifier-contract.md:71` | Confirms terminal intervals are intentionally refused. |
| `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/pts-representability.md:62` | Explains refusal: no following PTS establishes the duration. |

**Zero occurrences** in `src/gate3/temporal.py`, `src/gate3/container.py`, `src/gate3/refinement.py`, `src/gate3/verify.py`, `src/gate3/plan.py`, `src/gate3/qc.py`, `src/gate3/receipt.py`. The gap is FVS-boundary-only.

Related `end_is_stream_tail` plumbing (all sites): `src/gate3/temporal.py:35,54`; `src/gate3/refinement.py:258,266,322,446,476,491,551,616`; `src/gate3/authority.py:172`; `src/gate3/verify.py:55,120`.

---

## 2) Available measured facts: observed vs derived vs NOT_OBSERVED

Facts emitted by the byte-level ISO-BMFF parser `parse_iso_bmff_timing_bytes` (`src/gate3/container.py:155-204`) and whether they survive the FVS temporal binding `VerifiedSourceTemporalBinding` (`src/vip_fvs/source_snapshot.py:54-94`):

| Fact | Source / producer line | Class | Survives FVS binding? |
|---|---|---|---|
| `source_bytes_sha256` | `container.py:201` (hash of the bytes actually parsed) | MEASURED | **Yes** (`source_snapshot.py:64,608-620`) |
| `media_timescale` (mdhd timescale) | `container.py:173,190` via `_parse_mdhd` `:87-88` | MEASURED (header field) | **Yes**, as `timebase_den` (`source_snapshot.py:620-621`) |
| `pts_ticks` (presentation order, from stts DTS + ctts offsets, sorted) | `container.py:174-185,195` | MEASURED | **Yes** (`source_snapshot.py:76,618`) |
| `dts_ticks` (decode order) | `container.py:175,195` | MEASURED | **Yes** (`source_snapshot.py:77,619`) |
| `nb_frames` = `len(pts)` | `container.py:197` | DERIVED from the stts enumeration (not a separate header count) | **NO — dropped** |
| `duration_ts` = mdhd duration (media timescale) | `container.py:173,190` | MEASURED header field, but *declared*, not observed presentation | **NO — dropped** |
| `duration_consistency` = `"MATCH" if dur==presentation[-1]+tail else "MISMATCH"` | `container.py:187,190` | DERIVED (recomputed equality) | **NO — dropped** |
| `tail_duration_ticks` = last stts delta `deltas[-1]` | `container.py:187,197` | DERIVED from sample table | **NO — dropped** (read at `source_snapshot.py:587`, validated `:592-594`, used only for VFR at `:601-603`, then omitted from the evidence body `:608-620`) |
| `composition_offsets`, `has_b_frames`, `pts_equals_dts` | `container.py:196` | MEASURED/DERIVED | Partially: only the booleans `declared_reordering`/`declared_vfr` (`source_snapshot.py:78-79,621-622`) |
| `media_time_offset` / `presentation_origin_ticks` (elst) | `container.py:188-189,198` | MEASURED (edit list) | **NO — dropped** |
| `selected_stream_index`, `stream_count`, `stream_handler`, `stream_identity_derivation` | `container.py:198-200` | MEASURED | `selected_stream_index` + `stream_count` yes (`source_snapshot.py:64-66`); identity derivation **NO** |
| ffprobe source-stream `duration_ts` | `real_preview_verifier.py:135-152` `_probe_source` | would be MEASURED by external tool, **discarded** — `_probe_source` returns only `(stream_index, time_base)` | n/a (never carried) |
| ffprobe last packet `pts`+`duration` | not read anywhere in `src/` | **NOT_OBSERVED** | n/a |
| ffprobe `format.duration` | `real_preview_verifier.py:446-448` reads `-show_format` for the *output* probe but only consumes `streams`; source format duration unused | **NOT_OBSERVED** for source tail | n/a |
| Output `duration_ts` | `real_preview_verifier.py:455-460` from ffprobe output probe | MEASURED (output only) | n/a — output, not source tail |

The frozen test fixture `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py:40-71` demonstrates the drop precisely: the parse dict carries `duration_ts: 240`, `duration_consistency: "MISMATCH"`, `nb_frames: 4`, `tail_duration_ticks: 80`, while the expected binding at `:73-85` contains **none** of them.

**Empirical spot-check (local, generated media; NOT protected/real archive).** Generated `testsrc2` 10 fps × 5 frames + AAC audio, muxed with `-video_track_timescale 90000`:

Measured output for the source file:

```
ffprobe -v error -select_streams v:0 -show_entries stream=time_base,duration_ts,nb_frames -of default=nw=1 src_with_audio.mp4
  time_base=1/90000
  duration_ts=45000
  nb_frames=5
ffprobe -v error -select_streams v:0 -show_entries packet=pts,duration -of csv=p=0 src_with_audio.mp4 | tail -2
  27000,9000
  36000,9000        # last packet: pts=36000, duration=9000 -> end-exclusive 45000
```

Repo parser on the same bytes (`parse_iso_bmff_timing(..., selected_stream_index=0)`):

```
media_timescale=90000  duration_ts=45000  duration_consistency=MATCH  nb_frames=5
pts_ticks=(0,9000,18000,27000,36000)  dts_ticks=same  tail_duration_ticks=9000
stream_index=0  stream_count=2  stream_handler=vide  has_b_frames=0
duration_ts - last_pts = 9000  == tail_duration_ticks == 9000
```

**Divergence probe (decisive).** Copying the same file and editing only the `mdhd` duration field `45000 -> 54000` in `/tmp`:

```
repo parser:  duration_ts=54000  duration_consistency=MISMATCH
tail_end(...) -> TailEnd(end_ticks=None, end_is_stream_tail=True,
                          extent_state='UNCERTAIN', binding_eligible=False)
ffprobe:      duration_ts=45000  nb_frames=5      # ffprobe masks the mdhd edit
```

So ffprobe's stream `duration_ts` is **not** a read of the declared `mdhd` duration (it is recomputed from sample tables here). ffprobe duration alone therefore cannot substitute for the parser's mdhd+stts recomputation, and it can *hide* exactly the inconsistency the frozen tail rule refuses on.

Also measured: the preview render command's hard-coded `-an` collapses `stream_count` from 2 (video+AAC) to 1 (video only) in the output — consistent with §6.

---

## 3) Minimal sufficient end-of-stream evidence set + exact arithmetic rules

The final frame interval is representable as a half-open source-PTS interval `[start, duration_ts)` **without a following PTS tick and without nominal FPS**. Minimum admissible evidence (all on the selected video trak, from the exact bytes):

1. **Byte identity** — `source_bytes_sha256` of the measured bytes equals the bound snapshot/source digest (`container.py:201`; `refinement.py:83-84` `SOURCE_DIGEST_DOES_NOT_MATCH_NAMED_BYTES`).
2. **Exact unit** — `media_timescale` an exact positive `int`; source timebase `== (1, media_timescale)` (`container.py:190`; `refinement.py:100-107`).
3. **Full enumeration** — `pts_ticks` a non-empty sequence of exact `int`s, non-decreasing; `nb_frames == len(pts_ticks)` exactly (`container.py:197`; `temporal.py:42`; `refinement.py:244-247`). A *contiguous sub-sequence* table is admissible for mid-stream intervals (`refinement.py:108-116`) but **not** for a tail, because `tail_end` compares against `len(table.ticks)` (`temporal.py:42`).
4. **Declared extent strictly after the last enumerated PTS** — `duration_ts` exact `int` with `duration_ts > pts_ticks[-1]` (`temporal.py:45`; `container.py:190`; artifact form `container.py:246`).
5. **Recomputation agreement (the load-bearing equality)** — `duration_consistency == "MATCH"`, defined exactly as
   `duration_ts == pts_ticks[-1] + tail_duration_ticks`, where `tail_duration_ticks = stts[-1]` (last sample delta) and `tail_duration_ticks > 0` (`container.py:187,190,197`; `temporal.py:44`; `source_snapshot.py:587,592-594`; artifact form `container.py:248-258`).
   "tail == last stts delta" is therefore not an independent observation — it is the definition of the tail term; the *check* is the duration equality, and the independent variable is `mdhd.duration`.
6. **Origin alignment** — `presentation_origin_ticks == 0` (single non-negative `elst` media_time consumed, `container.py:188-189,198`; enforced `refinement.py:118-121` `EDIT_LIST_ORIGIN_NOT_APPLIED`), so `duration_ts` and `pts_ticks` share one origin.
7. **Requested end equals the recomputed end** — `end_ticks == duration_ts` (`refinement.py:134` `TAIL_RECOMPUTED_END_DIFFERS`; `verify.py:59` `tail_match`), and `start ∈ pts_ticks` (`refinement.py:232`/`verify.py:59`).

Resulting arithmetic (all integer, same timescale `ts`):

```
end_ticks   = duration_ts                                   # half-open, exclusive
duration    = duration_ts - start_ticks                     # exact ticks
duration_s  = Rational(duration_ts - start_ticks, ts)       # exact rational, no float
extent_state = "DERIVED_NOT_OBSERVED"   derivation = "duration_ts - last_pts"   (temporal.py:46)
last_frame_extent = None / UNCERTAIN    derivation = "unobservable at a stream tail: no next presentation PTS"
                                                             (refinement.py:624-633)
```

Optional corroboration only (class `MATCHED`, never a substitute): ffprobe `-show_entries packet=pts,duration` last packet satisfying `last_pts + last_packet_duration == duration_ts`. For ISO-BMFF this is not independent of the parser (both read `stts`), and the divergence probe above shows ffprobe can disagree with the `mdhd` declaration; therefore agreement is corroboration, and **disagreement is a refusal**, not a tie-break.

Explicitly **not** admissible: `last_pts + nominal_frame_duration`; `last_pts + round(1/fps × ts)`; any synthesized following tick; a container with no `duration_ts`; a `last_delta`-only extent when no `mdhd` duration exists (`temporal.py:47-49` exists but is not reachable from the tail binding path — see §5 guard).

**Uncertain / non-binding conditions and the frozen refusal behaviour**

| Condition | Frozen behaviour |
|---|---|
| `duration_consistency != "MATCH"` | `TailEnd(None, True, "UNCERTAIN", False)` (`temporal.py:44`) → `TAIL_NOT_BINDING_ELIGIBLE` (`refinement.py:131-132`) |
| `duration_ts <= last_pts` | `ValueError("duration_ts does not extend beyond the last PTS")` (`temporal.py:45`) → `TAIL_FACTS_INCONSISTENT` (`refinement.py:129-130`) |
| `nb_frames != len(ticks)` | `ValueError("nb_frames is inconsistent with enumerated PTS")` (`temporal.py:42`) → `TAIL_FACTS_INCONSISTENT` |
| missing `nb_frames`/`duration_ts` | `ValueError("container facts must include nb_frames and duration_ts")` (`temporal.py:41`); `_tail_state` pre-blocks with `TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS` (`refinement.py:125-126`) |
| tail requested with no measured container | `TAIL_REQUIRES_MEASURED_CONTAINER` (`refinement.py:534`) |
| requested end ≠ recomputed end | `TAIL_RECOMPUTED_END_DIFFERS` (`refinement.py:134`) |
| no following PTS in the FVS verifier | `STREAM_TAIL_NOT_SUPPORTED` (`real_preview_verifier.py:388`) |

Honest classification: the end coordinate is `DERIVED_NOT_OBSERVED` (a declared container extent that the sample table corroborates), and the *final frame's own display extent* stays `UNCERTAIN` because no next presentation PTS exists to observe it. That is the correct safe representation; claiming the last frame extent as `MEASURED` would be fabrication.

---

## 4) Tail-end call-path trace

| # | Caller | Facts passed | Line |
|---|---|---|---|
| 1 | `refine()` decides tail = `not table.is_boundary_member(end)` (source_pts) / `end==retained` (source_frame) | requested interval only | `src/gate3/refinement.py:521-531` |
| 2 | `refine()` requires a measured container for any tail | — | `src/gate3/refinement.py:534` |
| 3 | `refine()` → `_tail_state(table, facts, compare_end=end)` | `facts` from `_resolve_byte_authority` (byte-verified container parse) | `src/gate3/refinement.py:562` |
| 4 | `_tail_state` → `_container_facts_binding(facts)` | `{nb_frames, duration_ts, duration_consistency}` **only** | `src/gate3/refinement.py:52-54, 124` |
| 5 | `_tail_state` → `tail_end(table, container_facts=container_facts)` | the three container facts; `last_delta_ticks` and `rate_regime` are **never** passed | `src/gate3/refinement.py:128` |
| 6 | `_tail_state` compares recomputed vs requested | `compare_end` | `src/gate3/refinement.py:133-134` |
| 7 | `recompute_tail()` public API → `_tail_state` | same | `src/gate3/refinement.py:140-150` |
| 8 | Gate-3 independent verifier re-derives from bytes | builds `PtsTable` + `{nb_frames,duration_ts,duration_consistency}` from `m` | `src/gate3/verify.py:34-36, 55-60` |
| 9 | `verify.py` records `derived_tail_end_ticks` / `tail_matches_measured_tail` | comparison result | `src/gate3/verify.py:61,104-105,120` |
| 10 | `SourceSnapshotStore.bind_temporal_authority` | measures full parse, **reads `tail_duration_ticks` at `:587`, validates `>0` at `:592-594`, uses it only to build `durations` for VFR at `:601-603`, then drops it** | `src/vip_fvs/source_snapshot.py:547-641` |
| 11 | `VerifiedSourceTemporalBinding.as_evidence()` | omits `duration_ts`, `nb_frames`, `duration_consistency`, `tail_duration_ticks`, `presentation_origin_ticks` | `src/vip_fvs/source_snapshot.py:54-94` |
| 12 | `real_preview_verifier._probe_source` | returns **only** `(stream_index, time_base)`; `duration_ts`/`nb_frames` discarded | `src/vip_fvs/real_preview_verifier.py:135-152` |
| 13 | `real_preview_verifier` tail branch | `following=[value for value in independent_pts if value > start]`; if empty → refuses; never calls `tail_end`, never reads `duration_ts` from the evidence payload | `src/vip_fvs/real_preview_verifier.py:384-388` |

**Why the current path fails.** The Gate-3 tail path (steps 1-9) is complete and byte-bound. The FVS path (steps 10-13) never receives the three facts it needs: the temporal binding deliberately strips them (#11), the ffprobe probe helper throws away the analogous facts (#12), and the verifier refuses before attempting a duration-based end (#13). `_evidence_facts` returns the whole evidence payload (`real_preview_verifier.py:90-133`), so the data *could* be read from a persisted evidence artifact — but nothing requires it, nothing validates it, and the refusal branch is unconditional.

---

## 5) Verdict — missing-algorithm vs missing-plumbing

**Hypothesis stated:** G-4 is a `MISSING_PLUMBING` (evidence-carriage) gap, not a `MISSING_ALGORITHM` gap — the frozen `tail_end` already implements exactly the required rule, and the facts are already measured upstream.

**Verdict: CONFIRMED — `MISSING_PLUMBING`.** Decisive citations:

1. The algorithm exists and already forbids invention. `src/gate3/temporal.py:37-50`:
   - `:39-46` duration basis: `nb=container_facts.get("nb_frames"); dur=container_facts.get("duration_ts")`; `:41` raise if absent; `:42` `if nb!=len(table.ticks): raise ValueError(...)`; `:44` `if consistency is not None and consistency!="MATCH": return TailEnd(None,True,"UNCERTAIN",False,None)`; `:45` `if dur<=last: raise ...`; `:46` `return TailEnd(dur,True,"DERIVED_NOT_OBSERVED",True,"duration_ts - last_pts")` — a half-open end that is the measured media extent, **not** a following tick.
   - `:50` no facts → `TailEnd(None,True,"UNCERTAIN",False,None)` — the safe refusal default.
   - The only `last_pts + delta` construction is `:47-49`, gated on `rate_regime=="uniform"`, and **unreachable from the tail binding path** because `_tail_state` (`refinement.py:128`) passes only `container_facts`. It is nevertheless a public-API hazard (§9 R-2).
2. The identical equality checks I derived are already the frozen implementation: `nb_frames == len(ticks)` (`temporal.py:42`), `duration_ts > last_pts` (`:45`), `duration_consistency == "MATCH"` (`:44`), with `MATCH` computed as `dur == presentation[-1] + stts[-1]` (`container.py:187,190`).
3. Gate-3 already re-derives the tail independently and compares: `src/gate3/verify.py:55-60` builds `facts={...}` from a fresh byte parse and sets `tail_match=derived_tail==end and derived_tail is not None`.
4. Refinement already produces a byte-bound, digest-bound tail record with the correct uncertainty declaration: `refinement.py:562-563, 618-633` (`extent_state=DERIVED_NOT_OBSERVED`, `tail_measurement_ref=C2_tail_measurement_reference:<digest>`, `last_frame_extent` explicitly `UNCERTAIN`).
5. The facts are measured then discarded at the FVS boundary: `source_snapshot.py:587,592-594` measure/validate `tail_duration_ticks`; the evidence body `:608-620` and dataclass `:54-77` omit it and `duration_ts`/`nb_frames`/`duration_consistency`. This is the plumbing break.
6. The verifier's refusal is unconditional, so no amount of upstream evidence can reach it: `real_preview_verifier.py:384-388`, with the capability further narrowed by `_probe_source` returning only `(stream_index, time_base)` (`:135-152`).

**Repair shape (design only, not implemented here):** three disjoint plumbing changes — (a) extend `VerifiedSourceTemporalBinding` + `as_evidence()` + `verify_temporal_authority` required-field set (`source_snapshot.py:54-94,642-677`) with `duration_ts`, `nb_frames`, `duration_consistency`, `tail_duration_ticks` and a digest-covered placeholder for them; (b) have the FVS verifier accept and validate those facts (or re-read them from the byte-bound evidence artifact) instead of discarding them; (c) replace the unconditional refusal at `:388` with `tail_end(...)`-equivalent recomputation plus the equality checks from §3, keeping the existing `STREAM_TAIL_NOT_SUPPORTED` for the genuinely unmeasurable case. No new algorithm, no synthesized tick. The performance-price of (a) can be removed by separately allowing a `last_delta`-only `DERIVED_NOT_OBSERVED` tail, but that is *not* recommended — it is the "invent a following tick" failure mode, even under a uniform regime.

---

## 6) Audio policy as-is facts

Current policy token: `VIDEO_ONLY_DROP_AUDIO_V1`, default on `composition_digest(...)` (`src/vip_fvs/local_preview.py:105`) and on `PreviewAuthorization.audio_policy` (`:266`). It is the **only** accepted value: `local_preview.py:107-108` (`composition_digest`) and `:300-301` (v2 authorization validation) both raise `ValueError("unsupported audio_policy")`.

What the policy actually guarantees:

| Question | Answer | Evidence |
|---|---|---|
| Does it drop audio, or merely declare it? | It **actually drops** it: every render argv hard-codes `-an` — single placement `local_preview.py:209`, multi-placement segments `:219`, concat pass `:222`, renderer segment pass `:740`, concat `:746`, single-render path `:941`. The ffprobe spot-check confirms the output loses the audio stream (`stream_count` 2 -> 1; output probe sees 1 video stream). | as cited |
| Is the policy digest-bound? | Yes for `composition_digest`: `audio_policy` is in the composition preimage (`local_preview.py:150`), recomputed by the verifier (`real_preview_verifier.py:288-293`) → `COMPOSITION_DIGEST_MISMATCH` on drift. Yes for a **v2** authorization: `audio_policy` is in `compute_digest`'s extension preimage (`local_preview.py:344-363`, field at `:362`). **No for a v1 authorization**: `_preimage()` (`local_preview.py:323-336`) omits `audio_policy`, so a v1 authorization digest does not bind the policy. | as cited |
| Is audio absence measured/asserted anywhere? | **No.** The output probe filters to `codec_type=="video"` and only counts video streams (`real_preview_verifier.py:447-452`), so audio streams are invisible; QC's `OUTPUT_STREAM_NOT_OBSERVED` checks `measured_output_streams != 1` on that video-only count (`real_preview_qc.py:48-51`); the receipt carries no audio field at all (`real_preview_receipt.py:22` `_FIELDS`; the `authorization` map is `{authorization_id, authorization_digest, policy_identity, scope}` at `:123`, no `audio_policy`). | as cited |
| Is "audio dropped" declared `NOT_OBSERVED`? | Yes, explicitly: `real_preview_qc.py:27-29` lists `"audio observation"` in `NOT_OBSERVED`; `real_preview_receipt.py:332` repeats it in the fixture receipt's `NOT_OBSERVED`; `real_preview_receipt.py:24` `_FORBIDDEN` includes `audio_claim`. Current source-audio presence is only ever a probe fact (video stream count), never an audio inventory. | as cited |

Summary: *bytes are dropped by construction; absence is not measured, and no audio claim is permitted.* The current state is a policy declaration enforced by argv, not a measured A/V contract — acceptable only because the output is explicitly non-production and audio-free.

---

## 7) Minimum future audio-bearing non-production preview requirements (design only; no subsystem now)

**Hard prohibition:** do not implement a new audio rendering subsystem (no mix/resample/normalize/duck/encode-path invention, no ASR, no audio analysis) before owner approval of this policy. The items below are *measurement and policy* requirements for a later authorized implementation.

**Measurement requirements (all on the exact source bytes, class `MEASURED`; mirrors the video rules):**

1. Audio stream selection identity: every `soun` trak enumerated; selected audio `stream_index` by explicit ordinal or sole-audio-trak rule; `stream_count` and the identity derivation (`sole_timing_bearing_audio_trak` / `explicitly_selected_trak_ordinal`) recorded — currently only video selection exists (`container.py:140-154`, `:198-200`).
2. Per-selected-audio-stream timing: `mdhd.timescale`, `duration_ts`, `stts` sample count/deltas, last-delta `tail_duration_ticks`, `elst` origin, and the same `duration_consistency` recomputation as video.
3. Audio codec facts: sample entry fourcc (e.g. `mp4a`/`Opus`), declared sample rate, channel count — derived from the sample entry, recorded as NOT_OBSERVED if the parser cannot measure them (today there is **no** audio descriptor parsing at all).
4. Source audio inventory: count of audio traks and their stream indices — currently `NOT_OBSERVED`.
5. Output audio facts from the ffprobe probe: output audio stream count, codec, timebase, `duration_ts` — the probe currently discards everything non-video (`real_preview_verifier.py:447-452`).
6. A/V alignment evidence: exact integer start/end ticks for the mapped audio span in the same timeline domain, and a declared evidence class (`MATCHED` only if a stated exact rule holds, e.g. same edit-list origin and zero offset; otherwise `NOT_OBSERVED`). A/V *sync* must stay `NOT_OBSERVED` until a measured rule is defined; it must never be asserted from codec/timestamps alone.

**Policy requirements:**

7. New explicit token (e.g. `AUDIO_BEARING_NON_PRODUCTION_V1`) accepted only when `scope == "NON_PRODUCTION_PREVIEW"` and `production_eligible`/`export_eligible` remain `False`; keep `VIDEO_ONLY_DROP_AUDIO_V1` as the default/only value for non-audio runs.
8. Bind the token in **both** digest preimages: composition (`local_preview.py:150`) and authorization (`local_preview.py:344-363`), and retroactively close the v1 gap at `:323-336` (or require v2 for audio-bearing runs).
9. Remove `-an` only through a declared, digest-covered mapping (`-map 0:<audio_index>` + declared audio encoder identity), and add the audio options to `tool_config_digest` (`local_preview.py:198-223`) so the audio configuration is part of the authorization digest.
10. Audio encoder/muxer identity: the existing ffmpeg binary digest (`id`-injected tool identity, `local_preview.py:172-180`) is necessary but not sufficient; the selected audio encoder name/version must be recorded or declared NOT_OBSERVED.
11. Receipt: add `audio_policy`, per-source audio facts, measured output audio stream count and output audio timing, plus a new QC reason-code family (below). The forbidden `audio_claim` token (`real_preview_receipt.py:24`) must be replaced by a defined, bounded claim class — `AUDIO_OBSERVED` already exists in `AGENTS.md:6` — otherwise the receipt cannot honestly record the audio it created.

---

## 8) Refusal codes proposed

Frozen codes that already cover the tail (do not rename): `TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS` (`refinement.py:126`), `TAIL_FACTS_INCONSISTENT` (`:130`), `TAIL_NOT_BINDING_ELIGIBLE` (`:132`), `TAIL_RECOMPUTED_END_DIFFERS` (`:134`), `TAIL_REQUIRES_MEASURED_CONTAINER` (`:534`), `STREAM_TAIL_NOT_SUPPORTED` (`real_preview_verifier.py:388`, keep for the unmeasurable case).

Proposed new stable codes, FVS verifier tail branch:

- `STREAM_TAIL_EVIDENCE_MISSING_DURATION_TS` — no byte-bound `duration_ts` for the selected video stream.
- `STREAM_TAIL_EVIDENCE_MISSING_NB_FRAMES` — no exact `nb_frames`, or it is not an exact integer.
- `STREAM_TAIL_FRAME_COUNT_MISMATCH` — `nb_frames != len(pts_ticks)`.
- `STREAM_TAIL_DURATION_CONSISTENCY_MISMATCH` — recomputed `duration_ts != last_pts + tail_delta` (`duration_consistency != "MATCH"`); maps to the frozen `UNCERTAIN` state.
- `STREAM_TAIL_DURATION_NOT_AFTER_LAST_PTS` — `duration_ts <= pts_ticks[-1]`.
- `STREAM_TAIL_END_NOT_RECOMPUTED` — requested `end_pts != duration_ts` (the FVS analogue of `TAIL_RECOMPUTED_END_DIFFERS`).
- `STREAM_TAIL_ORIGIN_NOT_APPLIED` — non-zero `elst` origin makes the duration tick non-comparable with the PTS domain (analogue of `EDIT_LIST_ORIGIN_NOT_APPLIED`).
- `STREAM_TAIL_NOMINAL_FPS_DERIVATION_FORBIDDEN` — any caller attempting `last_pts + nominal_period` / the `last_delta_ticks` route as a tail basis (guard for the `temporal.py:47-49` public-API hazard).

Proposed audio-policy codes (future audio-bearing work, listed for completeness, not implemented): `AUDIO_POLICY_NOT_DECLARED`, `AUDIO_POLICY_NOT_BOUND_IN_AUTHORIZATION`, `AUDIO_STREAM_NOT_OBSERVED`, `AUDIO_TIMING_NOT_OBSERVED`, `AUDIO_SYNC_NOT_OBSERVED`, `AUDIO_CODEC_FACTS_NOT_OBSERVED`, `AUDIO_ENCODER_IDENTITY_NOT_OBSERVED`.

---

## 9) Owner approval items / non-goals

**Owner approval items (design authority, not implementation authority):**

- **A-1:** Approve the minimal tail evidence set in §3 and the `DERIVED_NOT_OBSERVED` classification of the terminal interval end (with `last_frame_extent` permanently `UNCERTAIN` at a stream tail).
- **A-2:** Approve the three-part plumbing repair in §5 (binding carries the four facts; verifier validates them; refusal only when unmeasurable), and the corresponding test change at `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py:341-357` (the refusal is currently pinned as intended behaviour).
- **A-3:** Approve whether `duration_ts` alone (mdhd declared) is admissible for the FVS tail, or whether a second measurement route (e.g. ffprobe last-packet corroboration) must also agree. This analysis recommends: parser recomputation is sufficient for ISO-BMFF; corroboration is optional and disagreement refuses.
- **A-4:** Approve the audio-bearing policy token and its required receipt/QC field set (§7) before any implementation; approve replacing the forbidden `audio_claim` with the bounded `AUDIO_OBSERVED` class.
- **A-5:** Approve closing the v1-authorization digest gap for `audio_policy`, or mandate v2 authorizations for any audio-bearing preview.

**Non-goals / explicitly out of scope for this lane:**

- No change to `src/` or `tests/`; no commits; no push; no production/export/render.
- No new audio rendering subsystem, mixer, resampler, encoder pipeline, ASR, or audio analysis.
- No invention of a following PTS tick, no nominal-FPS terminal frame, no fallback tail from `avg_frame_rate`/`r_frame_rate`.
- No claim that the final frame's display extent is `MEASURED`.
- No new subsystem for non-ISO-BMFF containers; a source without a measured `mdhd`/sample-table extent stays `STREAM_TAIL_NOT_SUPPORTED`.
- No reliance on ffprobe duration as the tail basis (empirically shown to mask `mdhd` edits).
- No touching of `reference-pack/`, `external/`, protected archives, providers, or network.

**Open risks carried forward:** R-1 contiguous-subsequence PTS tables cannot bind a tail (§3 item 3) while mid-stream intervals can — needs an explicit contract decision; R-2 the public `tail_end(last_delta_ticks=...)` route synthesizes a following tick and must be guarded (§8 last code); R-3 no direct unit test exercises `temporal.tail_end` today (only indirect FVS/integration coverage), so the algorithm's refusal branches are under-pinned.
