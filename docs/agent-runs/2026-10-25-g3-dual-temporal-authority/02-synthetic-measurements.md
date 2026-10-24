# G3 dual-temporal authority — synthetic timing measurements (Path A vs Path B)

**Evidence class: `MEASURED`** — local synthetic media only. Nothing here qualifies a real-archive,
provider, production-render, or Gate-promotion claim, and no real/protected media was touched.

- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-dual-temporal`
- Branch: `design/g3-dual-temporal-authority-20261025`, base SHA `4144733cc3de04e928bff0c862693474a0a04c11`
- Date of measurement: 2026-10-25 (Europe/Istanbul)
- Machine toolchain (measured): `ffprobe version 9.0.2`, `ffmpeg version 9.0.2`,
  Python `3.14.9` from `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`
  (pytest 8.3.3, numpy 2.5.3). Nothing was installed.
- Generated media: 10 files, **395,283 bytes total**, under `/tmp/g3-measure-scratch/`
  (outside the git worktree; **not** committed).
- Raw structured records: [`measurements/`](measurements/) — one JSON per case plus `_index.json`.

The two paths measured:

| Path | What it is | Exact invocation |
|---|---|---|
| **PATH A** | `ffprobe` probe JSON, per-frame presentation PTS with alias precedence `best_effort_timestamp → pts → pkt_pts`, mirroring `src/vip_fvs/real_source_service.py:310-345` (`_frame_presentation_pts`); broad inventory helper `_observed_pts` at `:250-308` | `ffprobe -v error -of json -show_streams -show_format -show_frames -show_packets <file>` |
| **PATH B** | Repo ISO-BMFF parser | `sys.path.insert(0, "<worktree>/src")`; `from gate3.container import parse_iso_bmff_timing`; called first without a selector, then with the ffprobe video stream index |

All timing comparisons use exact Python integers; timebase equality uses `fractions.Fraction`.
No float seconds are ever compared. An independent ISO-BMFF reader (no repo code) reparsed
`stts`/`ctts`/`elst` byte-for-byte so PATH B's composition-offset expansion could be audited.

---

## 1. Generated cases and exact generation commands

All files are 160x120, low bitrate, ~2 s, generated from `testsrc2` (fully synthetic). Commands
are exactly reproducible with ffmpeg 9.0.2; note that 9.x rejects the old `-vsync` option, so
`-fps_mode cfr|vfr` is used.

| Case | File | Bytes | sha256 (16 hex) | Exact command |
|---|---|---|---|---|
| 1 CFR, no B-frames | `case1_cfr_nob.mp4` | 37307 | `97ec1712d5e97607` | `ffmpeg -y -v error -f lavfi -i testsrc2=size=160x120:rate=30:duration=2 -c:v libx264 -bf 0 -g 30 -pix_fmt yuv420p -fps_mode cfr case1_cfr_nob.mp4` |
| 2 VFR (30 fps then 15 fps) | `case2_vfr.mp4` | 31909 | `b147ff1279868077` | `ffmpeg -y -v error -f lavfi -i testsrc2=size=160x120:rate=30:duration=1 -f lavfi -i testsrc2=size=160x120:rate=15:duration=1 -filter_complex "[0:v][1:v]concat=n=2:v=1:a=0[v]" -map "[v]" -c:v libx264 -bf 0 -fps_mode vfr -pix_fmt yuv420p case2_vfr.mp4` |
| 3 B-frames (bframes=2, b-pyramid) | `case3_bframes.mp4` | 38157 | `34d476d1dc83f404` | `ffmpeg -y -v error -f lavfi -i testsrc2=size=160x120:rate=30:duration=2 -c:v libx264 -bf 2 -x264-params bframes=2:b-pyramid=normal -g 30 -pix_fmt yuv420p case3_bframes.mp4` |
| 4 Positive ctts (bframes=3, b-pyramid) | `case4_positive_ctts.mp4` | 36743 | `62a6c6eb40824b0c` | `ffmpeg -y -v error -f lavfi -i testsrc2=size=160x120:rate=30:duration=2 -c:v libx264 -bf 3 -x264-params bframes=3:b-pyramid=normal -g 30 -pix_fmt yuv420p case4_positive_ctts.mp4` |
| 5a Stream-copy trim, `make_zero` | `case5a_elst_trim.mp4` | 37307 | `2bc8d42184f5d09d` | `ffmpeg -y -v error -ss 0.5 -i case1_cfr_nob.mp4 -c copy -avoid_negative_ts make_zero case5a_elst_trim.mp4` |
| 5b Stream-copy trim, no flag | `case5b_elst_trim_noflag.mp4` | 37307 | `5ba23472d6bf6115` | `ffmpeg -y -v error -ss 0.5 -i case1_cfr_nob.mp4 -c copy case5b_elst_trim_noflag.mp4` |
| 5c Negative ctts | `case5c_negctts.mp4` | 34181 | `f16f188fce56d6c5` | `ffmpeg -y -v error -f lavfi -i testsrc2=size=160x120:rate=30:duration=2 -c:v libx264 -bf 3 -x264-params bframes=3:b-pyramid=normal -pix_fmt yuv420p -movflags +negative_cts_offsets case5c_negctts.mp4` |
| 6a/6b Terminal interval | reuses `case1` / `case3` bytes | — | — | same bytes as cases 1 and 3 |
| 7 Two video streams | `case7_two_video.mp4` | 57867 | `a55ddf0ed2b0eb83` | `ffmpeg -y -v error -f lavfi -i testsrc2=size=160x120:rate=20:duration=2 -map 0:v -map 0:v -c:v libx264 -bf 0 -pix_fmt yuv420p case7_two_video.mp4` |
| 8a Track timescale 1000 | `case8a_ts1000.mp4` | 34497 | `9febb2a285b59f24` | `ffmpeg -y -v error -f lavfi -i testsrc2=size=160x120:rate=30:duration=2 -c:v libx264 -bf 3 -x264-params bframes=3:b-pyramid=normal -pix_fmt yuv420p -video_track_timescale 1000 case8a_ts1000.mp4` |
| 8b MPEG-TS (non-ISO-BMFF) | `case8b_mpegts.ts` | 50008 | `2dab1ac45191464d` | `ffmpeg -y -v error -f lavfi -i testsrc2=size=160x120:rate=30:duration=2 -c:v libx264 -bf 0 -pix_fmt yuv420p -f mpegts case8b_mpegts.ts` |

Raw container facts independently re-read from the bytes (not from ffprobe):

| Case | video traks | `stts` shape | `ctts` | `elst` (segment_duration, media_time) |
|---|---|---|---|---|
| 1 | 1 | uniform 512 | absent | `(2000, 0)` |
| 2 | 1 | mixed | absent | `(2000000, 0)` |
| 3 | 1 | uniform 512 | v0, 43 runs, 60 samples, offsets `{512,1024,1536,2048}` | `(2000, 1024)` |
| 4 | 1 | uniform 512 | v0, 58 runs, 60 samples, offsets `{0,512,1024,1536,2048,2560}` | `(2000, 1024)` |
| 5a | 1 | uniform 512 | absent | `(30720, 0)` |
| 5b | 1 | uniform 512 | absent | `(23040, 7680)` |
| 5c | 1 | uniform 512 | **v1** (signed), 57 runs, 60 samples, offsets `{-1024,-512,0,512,1024,1536}` | `(2000, 0)` |
| 7 | 2 | uniform 512 each | absent | both `(2000, 0)` |
| 8a | 1 | uniform 512 (ticks 1/1000) | v0, 58 runs, offsets `{0,33,34,66,67,100,133,134,166,167}` | `(2000, 67)` |
| 8b | n/a (no moov) | n/a | n/a | absent (MPEG-TS) |

---

## 2. PATH A — what ffprobe 9.0.2 actually returns

### 2.1 JSON layout (compatibility observation)

For the **exact commanded invocation** (both `-show_frames` and `-show_packets`), ffprobe 9.0.2
returns top-level keys `["format", "packets_and_frames", "streams"]` — a *single merged* array
whose entries carry `"type": "frame"` or `"type": "packet"`. It does **not** emit the legacy
separate `frames` / `packets` arrays. Those keys appear only when one of the two flags is used
alone (verified: `-show_frames` alone → `["frames"]`, 60 entries; `-show_packets` alone →
`["packets"]`, 60 entries).

This was exercised against the repo's own extractors with the real payloads
(`_frame_presentation_pts`, `_observed_pts` from `src/vip_fvs/real_source_service.py`):

| Layout handed to PATH A | `len(_frame_presentation_pts(...))` | `len(_observed_pts(...))` |
|---|---|---|
| merged `packets_and_frames` (what the exact command produces) | **0 for all 10 files** | **0 for all 10 files** |
| reconstructed legacy `frames`+`packets` arrays | 60 / 45 / 60 / 60 / 60 / 45 / 60 / 40+40 / 60 / 60 | same, except case5b: **60** (packets add the 15 elst-trimmed timestamps that the 45 frames do not) |

The presentation values below are therefore measured from the merged array with the
PATH A alias precedence (frame entries → `best_effort_timestamp`; every observed file uses
`best_effort_timestamp`, no nulls). This is the *intended* PATH A semantic; the repo's current
reader gets an empty tuple from it on this toolchain.

Second layout fact: **frame records carry no `dts`** in ffprobe 9.0.2 — every frame's `dts` is
null; decode timestamps exist only on packet records. So any PATH A dts comparison must use
`packets[*].dts`, not `frames[*].dts`.

### 2.2 Per-case PATH A facts (selected stream)

| Case | time_base | frames | first PTS | last PTS | distinct PTS deltas | PTS order | packet dts first…last | packet durations |
|---|---|---|---|---|---|---|---|---|
| 1 | `1/15360` | 60 | 0 | 30208 | `{512}` | non-decreasing | 0 … 30208 | `{512}` |
| 2 | `1/1000000` | 45 | 0 | 1933333 | `{33333,33334,66666,66667}` | non-decreasing | 0 … 1933333 | `{33333,33334,66666,66667}` |
| 3 | `1/15360` | 60 | 0 | 30208 | `{512}` | non-decreasing | **-1024** … 29184 | `{512}` |
| 4 | `1/15360` | 60 | 0 | 30208 | `{512}` | non-decreasing | **-1024** … 29184 | `{512}` |
| 5a | `1/15360` | 60 | 0 | 30208 | `{512}` | non-decreasing | 0 … 30208 | `{512}` |
| 5b | `1/15360` | **45** | 0 | 22528 | `{512}` | non-decreasing | **-7680** … 22528 | `{512}` |
| 5c | `1/15360` | 60 | 0 | 30208 | `{512}` | non-decreasing | **-1024** … 29184 | `{512}` |
| 6a/6b | same bytes as 1 / 3 | | | | | | | |
| 7 (stream 0) | `1/10240` | 40 | 0 | 19968 | `{512}` | non-decreasing | 0 … 19968 | `{512}` |
| 7 (stream 1) | `1/10240` | 40 | 0 | 19968 | `{512}` | non-decreasing | 0 … 19968 | `{512}` |
| 8a | `1/1000` | 60 | 0 | 1967 | `{33,34}` | non-decreasing | **-67** … 1900 | `{33,34}` |
| 8b | `1/90000` | 60 | 126000 | 303000 | `{3000}` | non-decreasing | 126000 … 303000 | `{3000}` |

ffprobe `start_time`/`start_pts`: `0` for all ISO-BMFF cases; `1.400000` (126000 ticks at 1/90000)
for the MPEG-TS file. Frames are emitted in **presentation order** in every case (including
B-frame and negative-ctts files), while packets are in **decode order** (packet dts non-decreasing,
pts reordered).

---

## 3. PATH B — `parse_iso_bmff_timing` observed results

| Case | selector | media_timescale | nb_frames | duration_ts | duration_consistency | tail | origin | stream_index / count | has_b_frames | pts==dts | derivation |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | none | 15360 | 60 | 30720 | MATCH | 512 | 0 | 0/1 | 0 | yes | `iso-bmff: mdhd.timescale + stts + elst` |
| 2 | none | 1000000 | 45 | 2000000 | MATCH | 66667 | 0 | 0/1 | 0 | yes | same |
| 3 | none | 15360 | 60 | 30720 | **MISMATCH** | 512 | **1024** | 0/1 | 1 | no | `+ ctts composition offsets` |
| 4 | none | 15360 | 60 | 30720 | **MISMATCH** | 512 | **1024** | 0/1 | 1 | no | `+ ctts composition offsets` |
| 5a | none | 15360 | 60 | 30720 | MATCH | 512 | 0 | 0/1 | 0 | yes | `+ elst` |
| 5b | none | 15360 | **60** | **30720** | MATCH | 512 | **7680** | 0/1 | 0 | yes | `+ elst` |
| 5c | none | 15360 | 60 | 30720 | MATCH | 512 | 0 | 0/1 | 1 | no | `+ ctts composition offsets` |
| 6a | none | (case 1 values) | | | | | | | | | |
| 6b | none | (case 3 values) | | | | | | | | | |
| 7 | **required** (0 or 1) | 10240 | 40 | 20480 | MATCH | 512 | 0 | 0/2 and 1/2 | 0 | yes | `+ elst` |
| 8a | none | 1000 | 60 | 2000 | **MISMATCH** | 33 | **67** | 0/1 | 1 | no | `+ ctts composition offsets` |
| 8b | any | — | — | — | — | — | — | — | — | — | **ERROR `invalid box`** for selectors `None,0,1,2,3` |

Error strings observed verbatim:

- case 7 without selector: `ambiguous container: 2 timing-bearing video traks require an explicit selected stream selector`
- case 8b (MPEG-TS), every selector: `invalid box`

PATH B composition offsets match the independent ISO `ctts` pair expansion **exactly** in all
11 parseable stream cases (`case3/4/5c/8a` offsets identical), including ctts version 1 with
negative offsets; an independent `stts+ctts` reconstruction equals `pts_ticks` exactly in every
case. So the offset expansion itself is not a defect on these files.

---

## 4. Required comparisons (a)–(f), per case, exact integers

Legend: `f` = ffprobe frame presentation PTS, `Pb` = PATH B `pts_ticks`, `Pd` = PATH B `dts_ticks`,
`origin` = PATH B `presentation_origin_ticks`.

### (a) ffprobe PTS vs PATH B `pts_ticks`

| Case | Equal raw? | Equal after `f + origin`? | Equal after any other uniform offset? |
|---|---|---|---|
| 1, 2, 5a, 5c, 7 (both streams) | **yes, exact multiset and sequence** | n/a (origin 0) | no offset needed |
| 3, 4, 6b, 8a | no | **yes, exactly for all 60 frames** | only this one; `Pb = f + origin` |
| 5b | no (45 vs 60 frames) | no | exact suffix relation: `Pb[15:] - 7680 == f` |
| 8b | PATH B N/A | — | — |

### (b) ffprobe DTS vs PATH B `dts_ticks`

| Case | Relation |
|---|---|
| 1, 2, 5a, 6a, 7 | `Pd == sorted(packet_dts)` exactly (origin 0) |
| 3, 4, 6b | `Pd == sorted(packet_dts) + 1024`; stored packet dts start at **-1024**, PATH B starts at 0 |
| 5b | `Pd == sorted(packet_dts) + 7680`; stored packet dts start at **-7680** |
| 5c | `Pd == sorted(packet_dts) + 1024` although **origin = 0** (file stores negative dts with `elst media_time 0`; the shift equals `-min(packet_dts)`, not `origin`) |
| 8a | `Pd == sorted(packet_dts) + 67` |
| 8b | PATH B N/A; ffprobe packet dts 126000…303000 |

Frame-list order: ffprobe **frames** are in presentation order; **packets** are in decode order.
PATH B `pts_ticks` are sorted presentation ticks and `dts_ticks` are decode order, so
`d_ffprobe_frame_seq_equals_path_b_pts_order` holds after the origin shift; the reorder evidence
(frames presented at different ticks than decoded) survives only through the packet dts and
`has_b_frames`, because PATH B has already sorted `pts_ticks`.

### (c) timebase exactness

`Fraction(ffprobe stream time_base) == Fraction(1, media_timescale)` — **true in all 10
ISO-BMFF streams**: `1/15360`, `1/1000000` (VFR), `1/10240` (case 7), `1/1000` (case 8a).
MPEG-TS reports `1/90000`; PATH B cannot parse it. No rounding or float conversion was involved.

### (d) presentation order vs PATH B order

ffprobe frame sequence is non-decreasing in PTS in **all** cases (presentation order).
PATH B `pts_ticks` is strictly sorted in every parseable case. After the uniform origin/trim
shift the two sequences are identical (cases 1,2,3,4,5a,5c,6,7,8a). For case 5b they differ in
cardinality (45 vs 60) with the exact suffix relation above. Sorting in PATH B therefore hides
*which* frame carried which PTS, which is why the packet-dts relation in (b) is the only
decode-order cross-check available.

### (e) elst: `presentation_origin_ticks` and whether `pts_ticks` include it

| Case | `elst` (seg, media_time) | PATH B origin | PATH B first pts | ffprobe `start_time` | ffprobe first frame PTS | Does PATH B `pts_ticks` include the media_time shift? |
|---|---|---|---|---|---|---|
| 1 | (2000, 0) | 0 | 0 | 0.000000 | 0 | n/a (no shift) |
| 2 | (2000000, 0) | 0 | 0 | 0.000000 | 0 | n/a |
| 3 | (2000, **1024**) | 1024 | **1024** | 0.000000 | 0 | **NO** — reported separately, not applied |
| 4 | (2000, **1024**) | 1024 | **1024** | 0.000000 | 0 | **NO** |
| 5a | (30720, 0) | 0 | 0 | 0.000000 | 0 | n/a |
| 5b | (23040, **7680**) | 7680 | **0** (raw media timeline) | 0.000000 | 0 | **NO**, and the segment trim is not represented at all |
| 5c | (2000, 0) | 0 | 0 | 0.000000 | 0 | n/a (but see (b): dts shift 1024 unrecorded by elst) |
| 7 | both (2000, 0) | 0 | 0 | 0.000000 | 0 | n/a |
| 8a | (2000, **67**) | 67 | **67** | 0.000000 | 0 | **NO** |
| 8b | none | — | — | 1.400000 | 126000 | PATH B N/A |

Proof: ffprobe's format `start_time` is `0.000000` and its first frame PTS is `0` for every
ISO-BMFF case; PATH B's first PTS equals `origin` exactly in cases 3/4/8a, and equals the raw
media start (0) while the presented first frame is `0` after a 7680-tick trim in case 5b. The
relationship `ffprobe_pts + origin == path_b_pts` holds exactly for cases 3/4/6b/8a (60/60
frames). Conclusion: **PATH B reports an unshited media timeline plus a separate origin field;
ffprobe reports the edited presentation timeline.** Any composed authority must either add
`origin` to PATH B ticks or subtract it from ffprobe ticks — and additionally account for the
`segment_duration` trim, which PATH B does not model at all (case 5b).

### (f) Terminal interval: `last_pts + tail_duration_ticks` vs reported/measured duration

| Case | PATH B last pts | tail | sum | PATH B duration_ts | consistency | ffprobe last frame PTS | last packet dur | sum | ffprobe stream duration_ts |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 30208 | 512 | 30720 | 30720 | MATCH | 30208 | 512 | 30720 | 30720 |
| 2 | 1933333 | 66667 | 2000000 | 2000000 | MATCH | 1933333 | 66667 | 2000000 | 2000000 |
| 3 | 31232 | 512 | **31744** | 30720 | **MISMATCH** | 30208 | 512 | **30720** | 30720 |
| 4 | 31232 | 512 | **31744** | 30720 | **MISMATCH** | 30208 | 512 | **30720** | 30720 |
| 5a | 30208 | 512 | 30720 | 30720 | MATCH | 30208 | 512 | 30720 | 30720 |
| 5b | 30208 | 512 | 30720 | **30720** | MATCH | 22528 | 512 | **23040** | **23040** |
| 5c | 30208 | 512 | 30720 | 30720 | MATCH | 30208 | 512 | 30720 | 30720 |
| 6a | = case 1 | | | | | | | | |
| 6b | = case 3 (MISMATCH) | | | | | | | | |
| 7 | 19968 | 512 | 20480 | 20480 | MATCH | 19968 | 512 | 20480 | 20480 |
| 8a | 2034 | 33 | **2067** | 2000 | **MISMATCH** | 1967 | 33 | **2000** | 2000 |
| 8b | PATH B N/A | | | | | 303000 | 3000 | 306000 | 180000* |

\* MPEG-TS `duration_ts` is the presentation span (180000 ticks = 2 s at 1/90000), not an absolute
end tick; `first_pts 126000 + span 180000 == last_pts 303000 + 3000 == 306000`.

There is no distinct terminal-frame packet duration anywhere: ffprobe reports one packet duration
per stream (`512`, or `{33,34}` for the 1000-timescale case, `3000` for TS). PATH B's
`duration_consistency` is therefore not container truth for reordered streams: it reports
**MISMATCH in cases 3, 4, 6b, 8a** precisely where `pts_ticks` were shifted by `origin` but
`duration_ts` was not.

Additional exact checks recorded in the JSON (g/h): PATH B ctts expansion equals the independent
ISO parse in all cases; independent `stts+ctts` reconstruction equals PATH B `pts_ticks`; and
`(independent pts - origin)` equals the ffprobe frame PTS set in cases 3/4/5c/8a.

---

## 5. Cross-case findings (observed, not proposed)

1. **ffprobe 9.0.2 JSON contract changed**: the exact commanded PATH A invocation yields
   `packets_and_frames`, not `frames`/`packets`. The repo's `_frame_presentation_pts` returns
   `()` and `_observed_pts` returns `()` for every one of the 10 files. This is a toolchain
   compatibility defect on PATH A, not a media property.
2. **PATH A frame records have no `dts`** on this toolchain; dts must come from packets.
   Frames are emitted in presentation order; packets in decode order.
3. **PATH B reconstructs presentation ticks correctly** for these files, including ISO run-length
   `ctts` and signed version-1 offsets with negative composition offsets.
4. **PATH B does not apply `elst`.** `presentation_origin_ticks` is reported separately;
   `pts_ticks`/`dts_ticks` are the unshifted media timeline. `ffprobe_pts + origin == path_b_pts`
   exactly in the four origin>0 cases; `sorted(packet_dts) + shift == path_b_dts`, where the shift
   is `origin` except for the negative-ctts file (`shift = -min(packet_dts) = 1024`, `origin = 0`).
5. **PATH B does not model `elst` segment trimming.** Case 5b: 60 stored frames / 30720 ticks vs
   45 presented frames / 23040 ticks; exact relation `Pb[15:] - 7680 == f`. A composed authority
   must take cardinality/coverage from PATH A (or from the elst) and per-frame decode order from
   PATH B.
6. **PATH B's `duration_consistency` is a false-negative signal for B-frame streams** (MISMATCH in
   4/4 reordered cases where the presentation timeline ends beyond `mdhd` duration).
7. **PATH B fails closed on ambiguity and non-ISO-BMFF**: multi-video needs an explicit selector;
   MPEG-TS fails with `invalid box` for every selector.
8. **Negative composition offsets are producible** on this toolchain with
   `-movflags +negative_cts_offsets` (ctts v1, min offset −1024), so case 5 does not need a
   NOT_OBSERVED for negative ctts.
9. **`elst media_time > 0` is producible two ways**: B-frame muxing (1024, and 67 at timescale
   1000) and stream-copy trim (7680). `-avoid_negative_ts make_zero` forces `media_time = 0`
   (case 5a) — i.e. it *removes* the edit rather than producing a positive media_time.

---

## 6. NOT_OBSERVED

| Item | Status | Why / exact evidence |
|---|---|---|
| Non-integer (fractional) presentation PTS ticks | `NOT_OBSERVED` | ISO-BMFF and MPEG-TS store integer ticks in their stream time_base and ffprobe exposes integer `pts`. VFR (case 2) and the 1/1000 track timescale (case 8a) produced non-uniform **integer** deltas only (`{33333,33334,66666,66667}` and `{33,34}`). No flag/writer combination in ffmpeg 9.0.2 produced a fractional tick. `pts_time` is a decimal *string* derived from the tick, but the tick itself stays integral. |
| PATH A presentation ticks under the exact commanded invocation | `OBSERVED_EMPTY` (compatibility defect) | measured `len(_frame_presentation_pts(...)) == 0` and `len(_observed_pts(...)) == 0` for all 10 files when handed the exact-command payload; non-zero only for a reconstructed legacy layout. |
| A distinct terminal-frame packet duration | `NOT_OBSERVED` | every packet in every file has the same duration within its stream; no last-packet special case exists in ffprobe output. |

---

## 7. Proposed expectations vs observed (kept separate)

The `proposed_expectation` field for each case is stored **separately** in the per-case JSON,
and the realized outcome is in `observed_vs_proposed_expectation`. Summary of where the
proposal was wrong — this is the load-bearing part for the composed authority:

| Case | Proposed expectation | Actual observation |
|---|---|---|
| 5a | stream-copy trim writes `elst media_time > 0` | **wrong**: with `-avoid_negative_ts make_zero` the file has `elst (30720, 0)`, a no-op edit; both paths agree |
| 3/4/6b/8a | both paths agree on presentation ticks | **wrong**: exact uniform offset `origin`; PATH B unshifted, ffprobe edited |
| 5b | PATH B reports the trimmed presentation timeline | **wrong**: PATH B reports all 60 raw frames; ffprobe presents 45 |
| 3/4/6b/8a | PATH B `duration_consistency` confirms the terminal interval | **wrong**: MISMATCH on reorder; ffprobe's terminal interval is exact |
| 8b | PATH B fails with "moov missing" | **wrong text**: it fails with `invalid box` |
| 2 | VFR yields non-uniform stts and both paths agree | **right** |
| 5c | negative ctts may not be producible (`NOT_OBSERVED`) | **right toolchain, wrong pessimism**: produced (v1, −1024) and PATH B accepts it |
| 8a | timebase 1/1000 with non-frame-aligned integer ticks | **right**: `{33,34}` deltas, exact rational timebase equality |

---

## 8. Reproduction

1. Create media outside the repo (as done here: `/tmp/g3-measure-scratch/`) using the exact
   commands in §1. ffmpeg 9.0.2 requires `-fps_mode`, not `-vsync`.
2. PATH A: run the exact `ffprobe` command; with 9.0.2 read `packets_and_frames[*].type ==
   "frame"` (or, for a legacy-equivalent payload, `frames`). Use `best_effort_timestamp → pts →
   pkt_pts`; take dts from packets.
3. PATH B: `sys.path.insert(0, "<worktree>/src")`; `from gate3.container import
   parse_iso_bmff_timing`; call once with no selector, then with the ffprobe stream index. For
   `src.gate3` import style the extra `src` package dir makes `gate3` the import root.
4. Compare integer ticks only; use `fractions.Fraction` for `1/timescale`. The independent
   byte-level `stts/ctts/elst` reader used for auditing is described in each case JSON
   (`independent_iso_parse`).

The measurement harness (`measure_v2.py`, `supplement.py`, `patha_emulate.py`, `cases.json`) and
the generated media live only in `/tmp/g3-measure-scratch/` — outside the worktree — and are
deliberately not committed. Media total 395,283 bytes.

## 9. Limitations

- Synthetic `testsrc2`/libx264/libx265-free content only; libx264 muxing choices (whether the
  mov muxer writes `ctts` v0 vs v1, and `elst media_time`) are ffmpeg-version specific. These
  results are for ffmpeg/ffprobe 9.0.2, not every ffprobe in the wild.
- The ffprobe JSON layout defect in §2.1 is a property of this toolchain version; older ffprobe
  binaries emit the legacy arrays the repo code expects, which is why the emulated legacy layout
  is reported alongside.
- MPEG-TS was measured for PATH A only (PATH B is ISO-BMFF by construction).
- No audio, subtitles, fragmented MP4, edit-list version 1 (`elst` v1), or `elst` with multiple
  entries was exercised.
