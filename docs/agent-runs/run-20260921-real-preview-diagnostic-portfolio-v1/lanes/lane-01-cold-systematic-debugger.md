# Lane 01 — cold systematic debugger report

## Identity and scope

- run: `run-20260921-real-preview-diagnostic-portfolio-v1`
- lane: `lane-01-cold-systematic-debugger`
- branch: `diagnostic/real-preview/lane-01`
- immutable base: `a4ca08817dc8c5df07d43166cf6248f746abd681`
- scope: committed records plus local generated/synthetic media only
- prohibited and not accessed: `/Users/yusuf/Movies/kolaj-1-uzun.mp4`, provider/network/model operations, canonical main, production paths

This is a read-only implementation investigation. No authoritative implementation was changed.

## Failure under investigation

The committed acceptance records report a REAL non-production preview refusal:

`RENDER_FAILED: output_state=missing_or_invalid`

The first failure record (`docs/agent-runs/run-20260921-real-source-fvs-acceptance/preview-execution-failure.md`) says the old stream-copy command was `-ss 35110/600 -to 35120/600 -c copy`; its preserved diagnostic records FFmpeg return code 234 and parser stderr `Invalid duration for option ss: 35110/600`. The v2 record (`docs/agent-runs/run-20260921-preview-debug-v1/preview-v2-execution-failure.md`) says the changed decode/trim/re-encode authorization was invoked once and again failed closed with the stable output-state message, with no output, verifier, QC, or receipt.

## Authority and boundary trace

At this base, `src/vip_fvs/local_preview.py` constructs the v2 argv as:

```text
ffmpeg -v error -nostdin -copyts -i <source> -map 0:<stream>
  -vf trim=start_pts=<start>:end_pts=<end>,setpts=PTS-STARTPTS
  -c:v libx264 -preset ultrafast -crf 18 -pix_fmt yuv420p
  -fps_mode passthrough -video_track_timescale <source_timebase_den>
  -an -f mp4 <temporary-output>
```

The adapter checks subprocess return code and temporary-file existence/size before probing output. It then independently probes for exactly one video stream, expected output timebase, and `duration_ts == end-start`. Therefore `output_state=missing_or_invalid` can only be emitted at the render boundary when FFmpeg returns zero while the temp path is absent/zero/over the byte cap; it is not the output-probe failure branch. The stable message deliberately omits stderr in the committed v2 failure record, so that record alone cannot distinguish those states.

## Synthetic reproduction

Environment identity observed locally:

```text
ffmpeg version 9.0.1 (Homebrew; Apple clang 21.0.0)
```

Generated fixture command (local `lavfi` test source, no external input):

```text
ffmpeg -v error -f lavfi -i testsrc=size=320x240:rate=30 -t 4 \
  -c:v libx264 -pix_fmt yuv420p -video_track_timescale 600 /tmp/.../src.mp4
```

Probe showed `time_base=1/600`, `duration_ts=2400`, and 120 frames. Running the current v2-shaped command for an interval with no frame timestamp in the half-open interval:

```text
ffmpeg -v error -nostdin -copyts -i /tmp/.../src.mp4 -map 0:0 \
  -vf 'trim=start_pts=110:end_pts=120,setpts=PTS-STARTPTS' \
  -c:v libx264 -preset ultrafast -crf 18 -pix_fmt yuv420p \
  -fps_mode passthrough -video_track_timescale 600 -an -f mp4 /tmp/.../out.mp4
```

Result: return code `0`; output was a 261-byte MP4 with no streams when probed. This is important: decode/trim can successfully create a header-only artifact when no decoded frame lies in the requested PTS interval. In the adapter this would pass only the positive-size check and then fail independently as `OUTPUT_PROBE_FAILED` (rather than `output_state=missing_or_invalid`), but it demonstrates a second semantic failure mode of the current exact-PTS approach.

For a control interval containing frames, the same command with `trim=start_pts=768:end_pts=2304` produced a 10,352-byte MP4 with one video stream and `duration_ts=1536` at `1/15360`. This falsifies the hypothesis that the v2 argv is universally unable to render; the behavior depends on decoded frame coverage and source timing.

## Hypotheses

### H1 — literal rational `num/den` syntax caused the original failure

**CONFIRMED for the v1 failure, not the v2 failure.** The committed root-cause memo records exact FFmpeg stderr for `-ss 35110/600` and synthetic reproduction for `-ss 1/3`: FFmpeg 9.0.1 rejects that text in this option context. The old command therefore fails before demuxing or muxing. This does not explain the later v2 output-state message because v2 no longer emits `-ss`/`-to` rationals.

Evidence class: `MEASURED` (committed stderr and synthetic command return code).

### H2 — output-side stream-copy/keyframe selection cannot satisfy arbitrary source-PTS intervals

**CONFIRMED for v1 command shape.** The committed root-cause memo and its synthetic controls show that `-ss/-to -c copy` is unsuitable for a non-keyframe half-open interval. This is a separate blocker even after rational syntax is converted to decimals.

Evidence class: `MEASURED`, with the keyframe observation retained as `VISUALLY_OBSERVED` only where the record labels it diagnostic context.

### H3 — v2 decode/trim may select no frames for the authorized interval

**CONFIRMED as a general synthetic behavior; unresolved as the exact production v2 cause.** The generated 1/600-timebase fixture produced a successful 261-byte header-only MP4 for `110..120`, where no frame PTS falls in the interval. The real authorized interval is `35110..35120` at `1/600`; the committed evidence does not include the source frame PTS list, and the source was not accessed under this lane, so exact production frame coverage is `NOT_OBSERVED`.

Evidence class: synthetic `MEASURED`; production state `NOT_OBSERVED`.

### H4 — v2 failed because FFmpeg returned nonzero and the adapter discarded stderr

**UNRESOLVED.** `output_state=missing_or_invalid` is compatible with a nonzero return only if the implementation reached the zero/invalid branch? In this implementation, nonzero would use `_failure_detail(...)`, so the exact v2 stable message strongly suggests code zero plus missing/invalid temp output. However, the v2 record does not preserve return code, stderr digest, argv, temp path state, or byte count. No production rerun is authorized for this lane. Synthetic controls cannot distinguish the real input/container cause.

Evidence class: `NOT_OBSERVED` for production subprocess details.

### H5 — tool identity or authorization mismatch was the cause

**FALSIFIED as the primary render cause.** The v2 authorization preflight binds tool digests and a changed configuration digest; the v2 execution record says authorization was validated before invocation. A mismatch would be refused before rendering as `TOOL_IDENTITY_MISMATCH` or `TOOL_CONFIG_MISMATCH`, not as `RENDER_FAILED`.

Evidence class: `MATCHED` (authorization and implementation control flow).

## Candidate ideas (not fixes or recommendations)

1. Preserve bounded subprocess diagnostics (return code, stderr digest, capped excerpt, temp existence/size) in an internal failure artifact while retaining the stable refusal code.
2. Treat “no frame selected” as an explicit measured timing outcome rather than allowing a header-only MP4 to proceed to generic output QC.
3. Reconcile the exact-PTS contract with frame sampling: an interval shorter than the source frame spacing may have no representable decoded frame, so exact output duration cannot be inferred merely from `trim`.
4. Validate the real source's frame PTS coverage in a separately authorized diagnostic before selecting an implementation path. Do not move, widen, pad, or regenerate the sealed interval based on this memo.

## Limitations and non-claims

- No real source bytes, source probe, alternate command, retry, or production path were accessed.
- The exact v2 FFmpeg return code, stderr, temp path state, and output byte count are unavailable in committed records.
- Synthetic media demonstrates boundary behavior but cannot establish the real file's frame cadence, codec/container behavior, or filesystem condition.
- This report does not authorize implementation changes, authorization regeneration, real-media execution, export, or production promotion.

## Lane completion metadata

- report status: `LANE_COMPLETE`
- disposition: `DIAGNOSTIC_ONLY`
- base SHA: `a4ca08817dc8c5df07d43166cf6248f746abd681`
- head SHA: recorded after commit
