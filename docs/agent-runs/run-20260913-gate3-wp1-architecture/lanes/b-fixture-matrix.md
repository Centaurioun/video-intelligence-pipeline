# Lane B — Synthetic fixture matrix (G3-WP1)

**Run:** `run-20260913-gate3-wp1-architecture`
**Lane:** `b-fixture-matrix`
**Mode:** READ-ONLY (child wrote nothing and generated no media; memo persisted by the root controller)
**Base binding:** controller `HEAD` = `1d3a89bb21d9a3785458c80e10667e8e46e647cb`; canonical contracts blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; authority ref `origin/main` = `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`
**Disposition:** `INTEGRATED`

## Verdict

A **7-entry matrix** (5 tiny local media fixtures + 1 plan-only case set + 1 round-trip operation) is
sufficient. The mandatory/optional split is **conditional** on an unresolved fork: no M3 acceptance
criteria exist in this repository, and ASTRA §22 leaves "VFR fixtures" + "edit round trips"
`NOT_OBSERVED`. Under the recommended reading (Gate-3 `MEASURED` requires real named bytes per
`CANONICAL_CONTRACTS.md` §2) **6 of 7** entries are mandatory; under the Gate-0 metadata-only precedent
only **2** are. Full media set ≈ 0.3–1.5 MB disk, **≤ ~30 s serial CPU, one lease window, no batching,
nothing committed**.

## Authority basis (verified this session)

`CANONICAL_CONTRACTS.md` §2/§4 (blob `c0b665d7…` unchanged; "VFR media may never derive source frames
from `seconds × FPS` alone"; "Technical windows declare the selected stream's presentation origin");
`docs/research/astra/01-gates.md` Gate-3 row ("PTS/frame mapping tests including VFR/discontinuity, source
revision identity, renderer/export round-trip"); `docs/research/astra/02-contracts.md` ("defer
algorithm/export behavior to Gate 3 fixtures with VFR, offsets, re-encodes, discontinuities and endpoint
round trips"); ASTRA §9/§16 (FFmpeg/ffprobe = `WRAP`)/§18/§21/§22; pre-Astra 07 §4.3/§4.4/§5/§6 D1–D5/§10/§13
Q2; `COORDINATOR_STATE.md`; WP1 ledger; Lane A R1–R20 + U1–U11 + its 20 named lies; Lane D §7/§8/§9.

**House style learned from Gate 0:** fixtures are **checked-in JSON metadata only**; record envelope
`record_id`/`record_type`/`record_schema_version`/`record_digest` (sha256 hex)/`payload`; id pattern
`^[a-z0-9][a-z0-9_-]{0,127}$`; `{numerator,denominator}` rationals; `SyntheticDecoder` seam — **no real
media anywhere**, and no real ffprobe path in `src/gate0`.

`MEASURED` (tool identity, `-version` only, nothing executed): ffmpeg 9.0.1 / ffprobe 9.0.1 (Homebrew
`/opt/homebrew/Cellar/ffmpeg/9.0.1_1`, Apple clang 21.0.0, `--enable-libx264 --enable-libx265
--enable-libvpx --enable-libsvtav1 --enable-neon`), Python 3.14.7.

**EXTERNAL_PRACTICE (public docs, no media touched):** `r_frame_rate` is **not** the average rate — it is
the LCM rate (mixed 25+30 → 150); `avg_frame_rate` is the average (FFmpeg FAQ, commit `e6273592`). MP4
edit lists set stream `start_time`; `-use_editlist 0` changes behavior (commit `12673bb`, trac #11034).
`ffprobe` offers `-show_frames`/`-show_packets`/`-count_frames`/`-read_intervals`/`-bitexact` — but the
docs **do not define `-show_frames` ordering**.

## Fixture matrix

All media synthetic, locally generated, no network, no protected/archive footage, no provider call. Every
frame carries an **8-block binary luma marker** (64×64 black/white blocks encoding the frame ordinal) so
content identity survives a render and is readable by a deterministic threshold — no model, no OCR.
`[M]` = declared test-only transform.

| ID | Class | Lie exposed | Generation parameters | Observable property | Failing assertion | Mandatory? | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **F3-FX-01** `cfr_control` | CFR negative control + referent | none — guards false-positive VFR detection | MP4; libx264; yuv420p; 320×180; 50 frames; rate exactly `25/1`; uniform 512-tick deltas @ tb `1/12800`; origin 0; `-bf 0`; no audio; `-threads 1`; `[M]` | `avg_frame_rate == r_frame_rate == 25/1`; 50 enumerated frames; deltas exactly equal | impl reports `vfr=true` / non-uniform / discontinuity here | **YES** | ~60 KB, <2 s |
| **F3-FX-02** `vfr_nonuniform_gap_reorder` | true VFR/non-uniform + *folded* decode-order divergence + *folded* discontinuity | (a) `frame = round(t × nominal_fps)`; (b) decode ordinal == presentation ordinal; (c) one continuous timestamp series | MP4 or MKV (OPEN); libx264; 320×180; 30 frames; tb `1/1000`; deltas `[40,40,80,120]` ms + one 500 ms gap at index 20; origin 0; `-bf 2`; no audio; `[M]` | exact 30-element `pts_time` list non-uniform + gap; `avg_frame_rate ≠ r_frame_rate`; ≥1 frame `dts ≠ pts`; `has_b_frames > 0` | **A** `frame_index(1.200s)` via `round(t×r_frame_rate)` ≠ frame containing 1.200 (correct n=4, pts=0.280; naive @25 fps n=30) · **B** Nth decode-order ≠ Nth presented frame · **C** extent from `last_pts−first_pts` or `count×mean_delta` ≠ measured extent | **YES** | ~40 KB, <2 s |
| **F3-FX-03** `origin_nonzero` | non-zero presentation origin | implicit zero origin; rebased-to-zero stored as absolute | derived from FX-01 by timestamp-shifting **remux, no re-encode** (`-c copy`; candidate `-output_ts_offset 5.0`) | `format.start_time`/`stream.start_time ≈ 5.0`; per-frame `pts − first_pts` deltas and decoded marker sequence identical in content to FX-01; content digest differs | normalized `[1.0,1.2)` must map to absolute `[6.0,6.2)` (frames 25–30); naive absolute `[1.0,1.2)` is before first PTS → must BLOCK; clamping to frame 0 or selecting absolute 1.0 fails the marker check | **YES** (weakest) | <1 s, ~60 KB |
| **F3-FX-04** `revision_reencode` | source-revision identity / re-encode | stale-revision reuse: logical ID matched so the range is silently re-resolved against changed bytes | re-encode of FX-01 with different preset/GOP/codec; MP4; 320×180; 50 frames; nominal `25/1`; same markers; no audio | `sha256(FX-04) ≠ sha256(FX-01)`; both decode to the same 50-marker sequence; PTS list + `start_time` + count recorded and diffed | plan refined against FX-01 then resolved against FX-04 must be **BLOCKED** (hash mismatch), **no** render artifact; old evidence stays on the old revision; warning-then-render fails | **YES** | ~60 KB, <2 s |
| **F3-FX-05** `second_source_nonint_rate` | multi-source placement + non-integer rational rate | one global nominal fps; `timeline_in[k] = Σ requested durations`; foreign-timebase frame selection; `30000/1001` collapsed to 30 | MP4; libx264; 640×360; rate exactly `30000/1001`; 45 frames; uniform 1001-tick deltas @ tb `1/30000`; origin 0; distinct marker palette; no audio | distinct digest; width/height differ; `avg_frame_rate == 30000/1001`; deltas exactly 1001 ticks | 2-clip plan (clip1←FX-01, clip2←FX-05): clip2 realized offset+duration from clip1's realized source duration in the **declared** timeline rate must equal the plan and the recovered markers; naive `Σ(requested_seconds)` at one global rate drifts by a named non-zero tick count | **YES** | ~150 KB, <3 s |
| **F3-FX-06** `plan_case_set` | invalid/out-of-bounds (A) + endpoint/snapping (B) — **plan-only** | any numeric range is renderable; clamping OK; `end_pts` = last included frame; rounding silently persisted; discontinuity-spanning interval "in bounds" | one JSON case set over FX-01/02/05. **A (must BLOCK):** `start>end`; `start==end`; end past measured EOF; negative start; start before measured origin; interval spanning the FX-02 gap with no decodable frame; `stream_index` mismatch; source-digest mismatch. **B (must RESOLVE+RECORD):** start exactly on a PTS; start on the exclusive end; start strictly between PTS; end strictly between PTS; end exactly at the last frame's PTS | A → named failure code, no artifact, no `RENDERED`. B → deterministic result + recorded snapping policy + rounding/residual + `mapping_artifact_ref`; two runs identical | any A case yields an artifact/`RENDERED`/`PASS` or is silently clamped with no recorded mapping error; any B case differs between runs, or a between-frames request resolves with no recorded policy, or the exclusive-end PTS is included under half-open | **YES** | <1 s, ~0 bytes |
| **F3-FX-07** `roundtrip_render` | source→timeline→render round trip (over FX-01+FX-05+FX-02) | fixed nominal output fps silently drops/duplicates frames; rendered timestamp copied backward as source cut; timeline offset drift | plan revision ≥2 clips (FX-01 `[0.200,1.200)`, FX-05 `[0.300,1.500)`), hard cuts, declared rational timeline rate; declared render profile (preview, 320×180, **explicit** output rate, MP4/h264); marker region preserved | for every rendered frame: decoded marker → recovered (source_id, ordinal); recovered sequence == plan's expected source-frame sequence; each rendered timestamp maps to a source PTS within tolerance; measured output rate == declared profile rate | (a) recovered marker sequence has a gap or duplicate; (b) clip2's first rendered marker ≠ FX-05's expected first frame; (c) a rendered PTS is asserted as a source cut | **YES** | ~4 s out, <5 s, ~300 KB transient |

## Mandatory vs deferred

**Branch 1 (recommended):** §2 defines `MEASURED` "against named bytes/stream with derivation" and §4
requires source-native PTS from a deterministic attempt recording source stream, PTS/frame mapping and
derivation. Fixture JSON **cannot** reproduce `r_frame_rate`/`avg_frame_rate`/`stts`/edit-list/`start_time`
— exactly where the lies live → **FX-01…FX-07 all mandatory.**

**Branch 2 (metadata precedent):** only **FX-06 + FX-07** mandatory, 5 deferred, and §22's VFR fixtures /
edit round trips stay `NOT_OBSERVED` in the only sense that matters. **Not recommended.**

**Justification per fixture:** FX-01 = §4 origin/rate + Lane-A risks 2,7,16 + U7 · FX-02 = §4 "never
seconds×FPS" + risks 2,5,6,7,8,15,18 + U2,U7,U8,U9 · FX-03 = §4 "declare presentation origin" + risks
4,19 + U1 · FX-04 = §4.3 hash-mismatch-blocks-reuse + risk 14 · FX-05 = 07 §5/§10#4 + risks 3,9 + U11 ·
FX-06 = §4.3 + risks 11,12,13,15 + U1,U3,U4,U6,U9 · FX-07 = ASTRA Gate-3 "renderer/export round-trip" +
§22 residual + risks 10,20 + U5,U6,U10,U11.

**Deferred:** D1 negative-origin (Gate-0 metadata covers normalization; depends on unfrozen VFR
representation) · D2 remux-only revision pair (FX-04 already falsifies) · D3 standalone discontinuity
(folded; split only if attribution fails) · D4 standalone B-frame file (folded at zero marginal cost; a
correct enumerate-and-sort impl cannot fail it, so a dedicated file is a regression guard, not a
falsification instrument) · D5 audio fixture (Lane D §9.8 concurs `AUDIO_OBSERVED` stays `NOT_OBSERVED`)
· D6 transition/overlap (unfrozen; hard cut is a valid policy) · D7 preview-vs-final status (not a
timing/mapping lie) · D8 speed-change (Lane D wants it; cost-neutral — genuine Lane B/D disagreement).

**Excluded (prohibited):** crop/reframe, captions/ASR, creative audio, OTIO/Premiere production export,
AI-QC provider, UI, archive scale, model benchmarking. **Explicitly not re-created:** Gate-0's
metadata-level CFR / VFR-non-unit / negative-origin / duplicate / missing / tie / half-open-end cases.

## Lease / execution plan

`ffmpeg_or_model_heavy_exec.max_concurrent_without_new_measurement = 1`.

1. **One lease holder**; no concurrent `ffmpeg`. Amendment §7 confirms subagent scale does not inherit
   into heavy exec.
2. **Single serial generation pass** — one process loops FX-01→FX-05; no parallel ffmpeg; no ffprobe
   interleaved with an active encode.
3. **Determinism knobs** (`ASSUMPTION_TO_MEASURE`): `-threads 1`, fixed preset/params/pix_fmt; record
   `ffmpeg -buildconf` + version + git SHA in a generation receipt. x264 bits are **not** expected
   reproducible across versions → bits are recorded observations, **not oracles**.
4. **Serial measurement pass in the same window** (one `ffprobe -show_streams -show_frames -show_packets
   -of json` per fixture + `-count_frames`, `-bitexact`), then FX-07's render.
5. **FX-06 is lease-free** (pure JSON validation) and the only safely parallelizable part.
6. Estimated lease occupancy **≤30 s serial** (gen ≤10 s + probe ≤3 s + render ≤5 s).
7. **Nothing committed.** `.gitignore` already excludes `media/`; the durable artifact mirrors
   `tests/gate0/fixtures/catalog.json` = recipe + expected properties + per-run observed digests, no
   media. This answers Lane D §9.4: declared determinism scope + **property** oracles, per-run byte
   digests retained as observations.
8. Record lease acquire/release, exact command list, tool identity, peak disk (AGENTS.md 10).

## Naive-implementation failures (wrong → right)

| Fixture | Wrong | Right |
| --- | --- | --- |
| FX-01 | "non-uniform/VFR" (keyed on differing rate fields or a large `r_frame_rate`) | CFR, uniform `1/25 s` deltas, `vfr=false` **derived from enumerated consecutive deltas** |
| FX-02 A | `frame_index(1.200 s) = round(1.200 × 25) = 30` | `n = 4` (0.280 ≤ 1.200 < 0.320) by **lookup on the enumerated presentation PTS list** |
| FX-02 B | "7th delivered = 7th presented" | PTS-sorted, dedupe-declared presentation ordinal; decode ordinal may never populate `source_frame` |
| FX-02 C | "extent = `last_pts − first_pts`" or "`count × mean_delta`" | measured presentation extent with gap and tail as explicit uncertainty |
| FX-03 | `source_time == pts_time`; `[1.0,1.2)`→`[1.0,1.2)`; clamp to frame 0 | `source_pts = pts − measured presentation origin`; →`[6.0,6.2)`; markers of frames 25–30 |
| FX-04 | "ID matches so reuse" → renders | **BLOCKED** hash mismatch, no artifact, old evidence on old revision |
| FX-05 | `timeline_in[1] = requested_seconds(clip1)` at one global fps | realized clip-1 duration from **its** timebase converted exactly into the **declared** timeline rate; clip2 frames from `30000/1001`; drift asserted zero |
| FX-06 A | clamp `end` to EOF, or treat `start>end` as empty, and render | named failure code, no artifact, no `RENDERED` |
| FX-06 B | silent nearest-second/nearest-frame rounding; `end_pts` = last included frame's PTS | declared snapping policy recorded as a result distinct from the request; `end_pts` = PTS of first **excluded** frame; rounding/residual persisted |
| FX-07 | render at fixed nominal fps and map output frame index → source frame index | declared output rate + explicit source↔output frame map; recovered markers match exactly; a rendered PTS never asserted as a source cut |

## Unresolved — needs human decision

1. **Does Gate-3 `M3_SYNTHETIC_READY` require real locally-generated synthetic media bytes?** (highest
   priority — determines the whole matrix size.) (a) yes, real bytes / §2 `MEASURED` against a named
   stream — recommended, 7 mandatory; (b) no, Gate-0 metadata precedent — 2 mandatory, 5 deferred, §22
   stays `NOT_OBSERVED`; (c) hybrid — real bytes only for FX-02 + FX-07.
2. **Freeze the render profile** (output rate/geometry/codec/container, preview vs final). Pre-Astra 07
   §4.4 requires this *before* implementation; FX-07 has no fixed oracle without it. (a) freeze
   `25/1 @320×180 h264/MP4`; (b) output rate = timeline rate, codec free; (c) FX-07 asserts only
   recovered-marker sequence + declared-rate equality; (d) declare the renderer.
3. **Container for the true-VFR fixture:** (a) MKV for FX-02 + MP4 elsewhere; (b) MP4 everywhere (edit
   lists confound the VFR assertion); (c) both.
4. **Keep FX-03 mandatory?** (a) keep (near-zero cost, §4 names origin, risks 4/19); (b) demote.
5. **Discontinuity: folded into FX-02 vs a dedicated split file.**
6. **Is the marker burn-in legitimate?** (a) approve as a declared test-only transform `[M]`; (b) sidecar
   channel; (c) no markers, property-only round trip (cannot detect drop/duplicate content-wise).
7. **Speed-change sub-case — Lane B/Lane D disagreement:** Lane D §7 wants one deliberate speed change;
   Lane B leans defer. (a) add as a cost-neutral second plan revision in FX-07 (tests affine-vs-piecewise);
   (b) defer.
8. **Audio in the declared deliverable:** (a) declare no audio, D5 deferred (Lane D §9.8 concurs);
   (b) audio required → a 6th media fixture + an `AUDIO_OBSERVED`-in-render QC boundary.
9. **Gate-3 fixture location/naming:** `tests/gate3/fixtures/catalog.json` mirroring Gate 0? Is a
   `scripts/generate-gate3-fixtures.py` authorized? May Gate 3 extend/reuse the Gate-0 `SyntheticDecoder`
   seam (crossing a Gate boundary) or must it define its own?
10. **§21 tension (recorded, not resolved):** ASTRA §21 lists OTIO/Premiere/export/rendering under WHAT
    NOT TO BUILD YET while §18 says they remain Gate-3 choices and `astra/01-gates.md` requires a
    renderer/export round trip. Reading: a **synthetic test-harness render (FX-07) is in scope**; a
    production export surface / OTIO-Premiere / AI-QC provider is not. (a) confirm and require FX-07 be
    labelled a test-harness render; (b) treat any render as out of scope and defer FX-07.

## What the child could not verify

**No media was generated, remuxed, encoded, or processed — every FFmpeg/ffprobe behavioral claim is
`ASSUMPTION_TO_MEASURE`.** Unverified: (1) whether ffmpeg 9.0.1 can produce the declared non-uniform PTS
in MP4/MKV with the named lever (`-fps_mode passthrough`/`-vsync 0`/concat-with-durations/`setpts`);
(2) **whether `ffprobe -show_frames` emits decode order or presentation order** — docs do not define it, so
FX-02 assertion B is **provisional**; (3) whether `-bf 2` reliably yields observable `pts ≠ dts` in this
build/container; (4) whether `-output_ts_offset 5.0 -c copy` yields the expected start_time + edit list;
(5) whether the luma marker survives the chosen encode and thresholds; (6) x264/`-bitexact`
bit-reproducibility; (7) actual sizes/times (estimates); (8) Gate-0 seam compatibility with Gate-3
container fixtures; (9) did not independently re-run the full-tree maturity grep; (10) Lane D's round-trip
scope is a sibling proposal, not authority; (11) v1.0 report and `external/` not read; (12) no file
created/modified/committed.
