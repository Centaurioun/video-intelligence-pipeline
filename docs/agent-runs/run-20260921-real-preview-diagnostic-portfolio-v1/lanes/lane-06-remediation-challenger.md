# Lane 06 — remediation challenger: real-preview render failure

Run: `run-20260921-real-preview-diagnostic-portfolio-v1`  
Lane: `lane-06-remediation-challenger`  
Base SHA: `a4ca08817dc8c5df07d43166cf6248f746abd681`  
Working branch: `diagnostic/real-preview/lane-06`  
Status: `DIAGNOSTIC_COMPLETE; CANDIDATES_PROPOSED; NO_PRODUCT_FIX`

## Scope and safety boundary

This is an independent remediation challenge, not an authorization to retry the
real source. I used only generated local MP4 files under `/tmp`, the checked-in
preview implementation, and local `/opt/homebrew/bin/ffmpeg`/`ffprobe`. No real
source path, provider, model, network, cloud, or production/export operation
was used. The sealed plan, authorization, and real source were not touched.

The committed failure evidence is
`docs/agent-runs/run-20260921-preview-debug-v1/preview-v2-execution-failure.md`:
the v2 adapter returned `RENDER_FAILED: output_state=missing_or_invalid`; the
prior root-cause checkpoint records the exact real invocation and its parser
error. The source SHA was unchanged in that run. This lane does not upgrade
that evidence into a successful real-preview claim.

## Independent root-cause reproduction

Environment and fixture commands:

```text
$ command -v ffmpeg
/opt/homebrew/bin/ffmpeg
$ ffmpeg -version | head -2
ffmpeg version 9.0.1 ...
$ ffmpeg -hide_banner -loglevel error -f lavfi -i \
    testsrc2=size=160x90:rate=30 -t 3 -c:v libx264 -preset ultrafast \
    -pix_fmt yuv420p -video_track_timescale 600 -an source.mp4
$ ffprobe ... source.mp4
time_base=1/600; duration_ts=1800
```

The exact parser-shape reproduction was:

```text
$ ffmpeg -hide_banner -loglevel error -copyts -i source.mp4 -map 0:0 \
    -ss 600/600 -to 900/600 -c copy -f mp4 rational.mp4
rc=234; output size=0
Invalid duration for option ss: 600/600
Error parsing options for output file .../rational.mp4.
Error opening output files: Invalid argument
```

This independently confirms H1 from the prior root-cause memo: FFmpeg 9.0.1
does not accept literal rational text in the CLI `-ss`/`-to` duration option.
The failure occurs before demux, seek, packet handling, or muxing. Changing only
the spelling to a decimal can avoid this parser error, but does not solve the
interval semantics problem below.

## Candidate matrix (synthetic media only)

The fixture has a `1/600` video timebase, 30 fps, and frames at ticks 0, 20,
40, ... . Requested interval is `[600,900)` (one to 1.5 seconds), or the
non-frame-aligned control `[605,895)`.

### Candidate A — decode/filter trim, then re-encode (current v2 shape)

Command:

```text
ffmpeg -copyts -i source.mp4 -map 0:0 \
  -vf 'trim=start_pts=600:end_pts=900,setpts=PTS-STARTPTS' \
  -c:v libx264 -preset ultrafast -crf 18 -pix_fmt yuv420p \
  -fps_mode passthrough -video_track_timescale 600 -an -f mp4 trim.mp4
```

Observed: rc 0, one video stream, output timebase `1/600`, `duration_ts=300`,
15 frames. This is a viable parser-safe direction for frame-aligned bounds.
For `[605,895)`, the same command also succeeded but emitted 14 frames and
`duration_ts=280`: the filter selects frames whose observed PTS falls in the
interval; it does not manufacture absent boundary frames. Therefore an
implementation that insists `duration_ts == end-start` can reject valid
decode output at non-frame-aligned endpoints. This is a contract decision that
must be made explicitly from observed source PTS, not silently rounded.

### Candidate B — decimal CLI seek plus decode/re-encode

Command:

```text
ffmpeg -copyts -i source.mp4 -map 0:0 -ss 1.0 -to 1.5 \
  -vf setpts=PTS-STARTPTS -c:v libx264 -preset ultrafast -crf 18 \
  -pix_fmt yuv420p -fps_mode passthrough -video_track_timescale 600 \
  -an -f mp4 decimal-ss.mp4
```

Observed: rc 0, `duration_ts=300`, 15 frames. This is syntactically viable,
but is weaker than Candidate A for source-native PTS authority: conversion of
arbitrary `num/den` to decimal introduces a rounding policy, and FFmpeg seek
placement/decoder behavior becomes the authority. It is suitable only if the
contract defines a bounded decimal conversion and independently verifies the
first/last observed PTS; it is not a drop-in fix.

### Candidate C — input-side decimal seek with stream copy (rejected)

Commands used both output-side and input-side `-ss`/`-to` with `-c copy`. The
input-side form:

```text
ffmpeg -ss 1.0 -to 1.5 -i source.mp4 -map 0:0 -c copy -an -f mp4 copy-in.mp4
```

Observed: rc 0, but output timebase changed to `1/19200`, `duration_ts=9600`
and the first reported PTS was zero after muxing. The output-side form emitted
no usable output for this non-keyframe interval. Stream copy is therefore
rejected: success does not establish exact source-PTS membership, and keyframe
boundaries can yield empty or out-of-window output.

### Candidate D — trim without `setpts` (diagnostic variant)

```text
ffmpeg -copyts -i source.mp4 -map 0:0 \
  -vf 'trim=start_pts=600:end_pts=900' \
  -c:v libx264 -preset ultrafast -crf 18 -pix_fmt yuv420p \
  -fps_mode passthrough -video_track_timescale 600 -an -f mp4 trim-raw.mp4
```

Observed: rc 0, 15 frames, output `duration_ts=300`, with first PTS 600 and
last PTS 880. This retains source coordinates in the encoded stream but does
not produce a zero-based preview timeline. It is a possible evidence artifact
only if the preview contract explicitly allows source-coordinate PTS; it is
not interchangeable with Candidate A and should not be selected implicitly.

## Safe remediation approaches

1. **Preferred bounded approach: measured-PTS decode/filter.** Keep the typed
   source interval and use Candidate A, but change output validation from an
   unconditional duration equality to a declared policy based on the measured
   source frame/packet PTS. Require at least one observed frame in the
   half-open interval, record the selected first/last PTS, and distinguish
   `FRAME_ALIGNED` from `BOUNDARY_ROUNDED_TO_OBSERVED_PTS`. If exact duration is
   mandatory, refuse intervals whose endpoints are not representable by the
   output frame/timestamp structure; never pad or invent frames silently.

2. **Alternative: explicit rational-to-decimal policy.** Convert each source
   tick to a decimal using a fixed precision/rounding rule, use decode mode,
   and then independently probe the output and reconcile observed endpoints.
   This is simpler operationally but weaker in exactness and should require a
   new authorization/tool-config digest. It must not use `-c copy`.

3. **Alternative for source-coordinate previews: trim without `setpts`.**
   Preserve source PTS in the preview and carry an explicit timeline mapping
   in the receipt. This avoids pretending a rounded segment is a zero-based
   exact interval, but is more complex for playback/UI consumers and needs a
   revised output contract. It is not a parser fix by itself.

## Rejected or untested alternatives

- **Rejected:** replace `num/den` with decimals while retaining `-c copy`;
  synthetic output demonstrates keyframe/packet-boundary non-authority.
- **Rejected:** retry the same real command or use the real source to compare
  candidates; expressly outside this lane's scope and would not isolate the
  parser issue better than the synthetic reproduction.
- **Untested:** a frame-accurate filtergraph that synthesizes boundary frames
  (e.g. interpolation/duplication). It would change visual evidence and has
  no authorization or contract basis; do not pursue without owner decision.
- **Untested:** a different codec/container or hardware encoder. It changes
  tool/configuration identity and can change timestamp behavior; it is not
  needed to establish the observed root cause.
- **Untested:** PyAV/libav API timestamp seeking. It may offer finer control,
  but introduces a new runtime/dependency and requires a separate evidence and
  authorization design. No package or dependency change is proposed here.

## Recommended next test gate (synthetic only)

Before any newly authorized real operation, add RED/GREEN tests for: literal
rational parser refusal; frame-aligned Candidate A success; non-frame-aligned
interval policy; VFR presentation-order PTS; output timebase and stream count;
source immutability; stale authorization after argv/configuration change; and
stream-copy refusal. The test should assert the exact refusal class and avoid
requiring a nonexistent frame at an arbitrary endpoint.

## Evidence status and limitations

`MEASURED` in this memo means measured on generated local media and local
FFmpeg 9.0.1. The real-source parser failure is reported from the committed
owner-authorized evidence, but this lane did not rerun it. No `VISUALLY_OBSERVED`
or `AUDIO_OBSERVED` evidence exists. No real preview artifact, receipt, QC, or
verifier result was created. No approach is a production/export recommendation.

## Lane state

Changed paths: this memo only. Experimental code: none.  
Head SHA before report commit: `a4ca08817dc8c5df07d43166cf6248f746abd681`.  
Report content commit SHA: `9cf3cdee7880104922fa4408c1ba8b07cdad20cd` (metadata follow-up commit is the final lane head and is reported in the handoff).  
Verdict: `CHALLENGE_COMPLETE; PREFERRED_APPROACH_IS_MEASURED_PTS_DECODE_FILTER; OWNER_DECISION_REQUIRED_FOR_NON_FRAME_ALIGNED_POLICY`.
