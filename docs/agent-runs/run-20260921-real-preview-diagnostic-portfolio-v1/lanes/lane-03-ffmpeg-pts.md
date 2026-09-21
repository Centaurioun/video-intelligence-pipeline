# Lane 03 — FFmpeg / PTS / encoder / muxer semantics

## Identity and scope

- Run: `run-20260921-real-preview-diagnostic-portfolio-v1`
- Lane: `lane-03-ffmpeg-pts`
- Executor: Codex; effective model/reasoning: `gpt-5.6-luna / medium`
- Worktree: `/Users/yusuf/.codex/worktrees/real-preview-lane-03/video-intelligence-pipeline`
- Branch: `diagnostic/real-preview/lane-03`
- Base SHA: `a4ca08817dc8c5df07d43166cf6248f746abd681`
- Write mode: `REVIEW_ONLY`; only this lane memo is changed.
- Media scope: generated local media only (`/tmp/lane03-ffmpeg-5830`); no real archive path, provider, cloud, network, model download, or canonical-main mutation.

This lane characterizes the corrected source-PTS cut/decode/re-encode shape and failure modes. It is diagnostic evidence, not an implementation authorization or a claim about the unavailable/untested real source.

## Contracts/evidence read

Read `docs/INDEX.md`, `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`, `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, `tests/vip_fvs/integration/test_exact_interval_generated_media.py`, `src/vip_fvs/local_preview.py`, `src/vip_fvs/real_source_probe.py`, and the project PTS/timebase contracts referenced by them. The existing preview configuration specifies the following shape (with measured source values substituted at runtime):

```text
ffmpeg -v error -nostdin -copyts -i <source> -map 0:<stream>
  -vf trim=start_pts=<start_pts>:end_pts=<end_pts>,setpts=PTS-STARTPTS
  -c:v libx264 -preset ultrafast -crf 18 -pix_fmt yuv420p
  -fps_mode passthrough -video_track_timescale=<source_timebase_den>
  -an -f mp4 <temporary_output>
```

The local integration test uses a generated 60 fps source with track timescale 600, retains `[10,20)` ticks, and expects one output frame, output timebase `1/600`, duration `10` ticks, and first output PTS `0`.

## Tools and synthetic fixtures

Runtime versions measured:

```text
ffmpeg 9.0.1 (Homebrew, libx264/libx265 enabled)
ffprobe 9.0.1
```

All commands used `/opt/homebrew/bin/ffmpeg` and `/opt/homebrew/bin/ffprobe`, `-nostdin`, local generated files, and no shell execution by the application under test. The main fixture was:

```bash
ffmpeg -v error -y -f lavfi -i testsrc=size=160x90:rate=60 \
  -frames:v 24 -c:v libx264 -g 12 -bf 2 -pix_fmt yuv420p \
  -video_track_timescale 600 /tmp/lane03-ffmpeg-5830/cfr60.mp4
```

The source probe showed integer presentation PTS `0,10,20,...,230`, timebase `1/600`, 24 frames, and 60 fps. A B-frame source at 10 fps/timescale 1000 was also generated; its presentation and packet decode timestamps were observed as equal in this short fixture, so it does not establish general B-frame ordering behavior.

## Measured experiment results (`MEASURED`)

### 1. Corrected source-PTS trim and re-encode

Command pattern (source fixture has timebase `1/600`):

```bash
ffmpeg -v error -nostdin -y -copyts -i cfr60.mp4 -map 0:0 \
  -vf 'trim=start_pts=10:end_pts=20,setpts=PTS-STARTPTS' \
  -c:v libx264 -preset ultrafast -crf 18 -pix_fmt yuv420p \
  -fps_mode passthrough -video_track_timescale 600 -an output.mp4
```

Observed output: H.264/yuv420p, one frame, first PTS `0`, timebase `1/600`, `duration_ts=10`, `nb_frames=1`. The corresponding seconds-based trim (`start=0.016666667:end=0.033333333`) produced the same result for this CFR fixture, but this equivalence is not evidence for VFR safety.

Without `setpts=PTS-STARTPTS`, the same source-PTS selection produced one frame with output PTS `10`, timebase `1/600`, and `duration_ts=10`. Therefore `setpts` is the explicit normalization step; it does not select the interval.

Without `-copyts`, this short fixture still selected the same frame because its source starts at zero. That is not a proof that dropping `-copyts` is safe for non-zero-origin or discontinuous source timestamps.

### 2. Output timebase / MP4 timescale

For the same one-frame cut (`[10,20)` source ticks), output measurements were:

| `-video_track_timescale` | output `time_base` | `duration_ts` | frames |
|---:|---|---:|---:|
| omitted | `1/15360` | `256` | 1 |
| `600` | `1/600` | `10` | 1 |
| `1000` | `1/1000` | `17` | 1 |

The omitted/default muxer timescale therefore changes the integer output duration representation. Supplying the measured source denominator makes the receipt's integer duration comparable to the source-timebase contract, but the output duration is still encoder/muxer-derived and must be probed independently.

### 3. HEVC-to-H.264 conversion

Generated source:

```bash
ffmpeg -v error -y -f lavfi -i testsrc2=size=160x90:rate=24 \
  -frames:v 24 -c:v libx265 -preset ultrafast -x265-params log-level=error \
  -pix_fmt yuv420p -video_track_timescale 240 hevc.mp4
```

The same measured-PTS cut shape with `-c:v libx264`, `-fps_mode passthrough`, and `-video_track_timescale 240` yielded H.264 (`avc1`), yuv420p, timebase `1/240`, one output frame, PTS `0`, duration `10` ticks. Thus a decoder-compatible H.264 preview can be produced from generated HEVC input while retaining a measured output timebase; this does not validate hardware/software decode performance or any real HEVC source.

### 4. CFR versus VFR

A VFR fixture was generated by selecting source frames with PTS `0,20,50,90` ticks at timebase `1/600`. Cutting `[20,90)` with `setpts` gave:

| output mode | output frame PTS | `duration_ts` | `nb_frames` |
|---|---|---:|---:|
| `-fps_mode passthrough` | `0,30` | 40 | 2 |
| `-fps_mode cfr` | `0,10,20,30` | 40 | 4 |

`passthrough` retained the irregular spacing between the two selected frames after origin normalization. `cfr` inserted/regularized frames to the nominal 60 fps cadence. For source-native timing evidence, `fps_mode passthrough` is the compatible mode in this experiment; forcing CFR changes the frame sequence and must not be silently used for exact VFR cuts.

### 5. Boundary and zero-frame conditions

For the CFR source with PTS through 230:

| trim interval (source ticks) | file | ffprobe stream result |
|---|---:|---|
| `[0,1)` | 5044 bytes | one H.264 frame, output PTS 0, `duration_ts=10` |
| `[10,10)` | 261 bytes | valid MP4 header/format, **zero streams** |
| `[20,20)` | 261 bytes | valid MP4 header/format, **zero streams** |
| `[20,21)` | 5136 bytes | one H.264 frame, output PTS 0, `duration_ts=10` |
| `[230,240)` | 5244 bytes | one H.264 frame, output PTS 0, `duration_ts=10` |
| `[240,241)` | 261 bytes | valid MP4 header/format, **zero streams** |

The zero-frame result is not a subprocess failure in this invocation: FFmpeg exits successfully and writes a small MP4 containing `moov`/format metadata but no streams. A verifier that checks only file existence or container parseability would accept this as a false preview. The output must require one measured video stream and at least one measured frame; zero-frame output must be a fail-closed refusal/QC block.

For one-frame outputs, duration follows the retained frame/timing context rather than simply the requested numeric interval: `[0,1)` and `[20,21)` both emitted `duration_ts=10` because the source frame cadence is 10 ticks. Consequently, expected duration must be established from measured retained PTS and the encoder/muxer result, not assumed solely from semantic window width.

## Candidate implementation implications (recommendations, not applied fixes)

1. Keep source interval endpoints typed as measured integer source PTS plus source timebase. `trim=start_pts/end_pts` must receive ticks, not seconds and not `seconds × nominal FPS`.
2. Keep `-copyts` in the input path and `setpts=PTS-STARTPTS` after trim when the preview is intentionally normalized to output origin zero. Record both source endpoints and output timing separately.
3. Keep `-fps_mode passthrough` for source-native/VFR timing. Treat any CFR conversion as an explicit, separately labeled derivative and do not claim frame/PTS preservation for it.
4. Set `-video_track_timescale` from the measured source timebase denominator only when the policy requires integer output ticks in that scale; always probe output `time_base`, `start_pts`, `duration_ts`, frame count, and frame PTS after encoding.
5. Use a temporary output and require `nb_streams == 1`, video codec identity, at least one frame, and independently measured output timing before publishing a preview artifact. A 261-byte header-only MP4 is not a valid preview.
6. Treat `end_pts <= start_pts`, no source PTS member in the selected half-open interval, source-tail ambiguity, and decoder/filter/muxer nonzero exit as distinct fail-closed reason codes. Do not “repair” an empty selection by broadening the interval.
7. For HEVC input, H.264 output is a normal transcode candidate, but codec conversion and output timing are separate observations; do not infer successful decode/compatibility from source metadata alone.

## Limitations / `NOT_OBSERVED`

- No real source was accessed; real archive PTS origin, B-frame composition offsets, edit lists, negative timestamps, discontinuities, rotation, audio, or variable timebase behavior are `NOT_OBSERVED`.
- The B-frame fixture was too short/simple to establish a presentation-versus-DTS reorder case. The observed equality in that fixture must not be generalized.
- No hardware decoder, videotoolbox path, provider, model, cloud egress, or large-file performance result was measured.
- The experiments do not establish that all FFmpeg 9.x builds or other muxers produce byte-identical duration metadata. They establish behavior of the local `/opt/homebrew/bin/ffmpeg` 9.0.1 build only.
- No source mutation race, output-size limit, timeout, or disk-full case was exercised here.

## Final verdict

`MEASURED`: the approved corrected command shape produces a one-frame H.264 MP4 for a valid synthetic PTS interval, normalizes output PTS to zero with `setpts`, preserves irregular VFR spacing with `fps_mode=passthrough`, and exposes a critical empty-selection hazard: FFmpeg can successfully emit a parseable header-only MP4 with zero streams. Any real-preview verifier must reject that state based on measured stream/frame evidence. Real-media behavior remains `NOT_OBSERVED`.

